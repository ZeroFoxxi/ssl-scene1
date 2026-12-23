"""方言稳定性：批量生成“声音码”（只跑主干 + 局部预测，不解码成声音），看模型什么时候停下来。
同一套任务可以用三种程序跑：onnx-float、onnx-quant（官方 infer_onnx.py）、torch（官方 inference.py，克隆版或预设版）。

用法：python gen_codes.py <引擎> <官方仓库> <模型路径> <任务 jsonl> <输出目录> [第几份 共几份]
  引擎 torch 的模型路径写成 "模型文件夹,codec 文件夹"。
任务每行：{"id","cond","text","accent","lang","ref","ref_text","speaker","seed"}；ref 为空表示用预设音色 speaker；可选 "temperature"、"topk"（只对 torch 有效，默认 0.9、10）。
输出：<输出目录>/<id>.npz（codes、eos），已有的跳过。
"""
import contextlib
import io
import json
import os
import sys
import time
import warnings
from pathlib import Path

import numpy as np

warnings.filterwarnings("ignore")
engine, repo, model_dir, tasks, out = sys.argv[1:6]
part, parts = (int(sys.argv[6]), int(sys.argv[7])) if len(sys.argv) > 7 else (0, 1)
sys.path[:0] = [str(Path(__file__).resolve().parent.parent / "quant"), str(Path(repo).resolve())]
out = Path(out)
out.mkdir(parents=True, exist_ok=True)
tasks = [json.loads(l) for l in open(tasks, encoding="utf-8")]
if engine == "torch":                 # 同一句的不同种子要分在同一份里，才能一次批量算
    keys = {}
    for t in tasks:
        t["_g"] = keys.setdefault((t["cond"], t["text"], t["ref"], t["speaker"]), len(keys))
tasks = [t for i, t in enumerate(tasks) if t.get("_g", i) % parts == part and not (out / f"{t['id']}.npz").exists()]
MAX_FRAMES = int(os.environ.get("MAX_FRAMES", 500))   # 500 帧 = 40 秒，官方默认上限

if engine.startswith("onnx"):
    from run_compare import load_runtime
    from text_normalization import normalize_text
    infer_onnx, state = load_runtime(repo)
    model = infer_onnx.M5Onnx(model_dir, threads=1)
    refs = {t["ref"]: model.encode_reference(infer_onnx.read_reference(t["ref"])) for t in tasks}
    for k in [k for k in model.sessions if k.startswith("codec")]:
        del model.sessions[k]
    infer_onnx.read_reference = lambda path, sr=24000: path      # 参考音只编码一次
    model.encode_reference = lambda path: refs[path].copy()

    def fake_decode(codes):
        model.codec_offset += len(codes)
        return np.zeros(len(codes) * 1920, np.float32)
    model._decode = fake_decode

    def run(t):
        state["accent"] = t["accent"] or ""
        text = normalize_text(t["text"], lang=t["lang"], accent=t["accent"])   # 与官方 PyTorch 版一致：粤语转香港繁体
        for _ in model.generate(text, t["ref"], t["ref_text"], lang=t["lang"], seed=t["seed"], max_frames=MAX_FRAMES):
            pass
        return model.generated_codes, model.stats["eos"]
else:
    import torch
    torch.set_num_threads(int(os.environ.get('THREADS', 1)))
    from inference import M5TTS
    m, codec = model_dir.split(",")
    model = M5TTS.from_pretrained(m, codec=codec, device="cpu", attention="sdpa", local_files_only=True)
    gen, net = model.generator, model.generator._model
    if os.environ.get("DTYPE") == "bf16":                        # 官方在 GPU 上用 BF16；新款 CPU 有 AMX，也更快
        net.to(torch.bfloat16)
    from generator import Segment
    from inference import prepare_prompt
    from text_normalization import normalize_text
    from transformers import DynamicCache
    audio_frames = {}

    def prompt_of(t):
        """与官方 M5TTS.infer + Generator.generate 相同的输入，参考音只编码一次。"""
        text = normalize_text(t["text"], lang=t["lang"], accent=t["accent"]).strip()
        with contextlib.redirect_stdout(io.StringIO()):
            if not t["ref"]:
                return gen._tokenize_text_segment(text, t["speaker"], t["accent"], t["lang"], None)
            if t["ref"] not in audio_frames:
                audio_frames[t["ref"]] = gen._tokenize_audio(prepare_prompt(t["ref"], 24000, device=gen.device))
            x, m = gen._tokenize_text_segment(t["ref_text"].strip() + text, 0, t["accent"], t["lang"], None)
        ax, am = audio_frames[t["ref"]]
        return torch.cat([x, ax[:-1]]), torch.cat([m, am[:-1]])       # 去掉参考音末尾的停止帧

    @torch.inference_mode()
    def run_batch(ts):
        """同一句、同一参考音，一次采样 len(ts) 遍；逐帧调用官方 generate_frame，停下来的立即移出。"""
        torch.manual_seed(ts[0]["seed"])
        x, m = prompt_of(ts[0])
        n = len(ts)
        pos = torch.arange(len(x))[None].repeat(n, 1)
        x, m = x[None].repeat(n, 1, 1), m[None].repeat(n, 1, 1)
        cache, alive = DynamicCache(config=net.backbone.config), list(range(n))
        codes, eos = [[] for _ in ts], [False] * n
        for step in range(MAX_FRAMES):
            y = net.generate_frame(x, m, cache, pos, ts[0].get("temperature", 0.9), ts[0].get("topk", 10), need_finish=step > 6, do_sample=True)
            keep = (y != 0).any(1)
            for j, k in enumerate(alive):
                if keep[j]:
                    codes[k].append((y[j] - 1).clamp(0, 2047).numpy())
                else:
                    eos[k] = True
            if not keep.all():
                idx = keep.nonzero()[:, 0]
                alive = [alive[j] for j in idx.tolist()]
                if not alive:
                    break
                cache.batch_select_indices(idx)
                y, pos = y[idx], pos[idx]
            x = torch.cat([y, torch.zeros(len(y), 1, dtype=torch.long)], 1)[:, None]
            m = torch.cat([torch.ones_like(y).bool(), torch.zeros(len(y), 1).bool()], 1)[:, None]
            pos = pos[:, -1:] + 1
        return [(np.stack(c), e) for c, e in zip(codes, eos)]


def save(t, codes, eos):
    tmp = out / f"{t['id']}.tmp.npz"
    np.savez_compressed(tmp, codes=codes.astype(np.int16), eos=bool(eos))
    os.replace(tmp, out / f"{t['id']}.npz")


t0 = time.time()
if engine == "torch":
    groups = {}
    for t in tasks:
        groups.setdefault((t["cond"], t["text"], t["ref"], t["speaker"]), []).append(t)
    for i, ts in enumerate(groups.values()):
        res = run_batch(ts)
        for t, (codes, eos) in zip(ts, res):
            save(t, codes, eos)
        print(f"{i + 1}/{len(groups)} {ts[0]['id']} ×{len(ts)} {[round(len(c) * 0.08, 1) for c, _ in res]} 已用 {time.time() - t0:.0f}s", flush=True)
else:
    for i, t in enumerate(tasks):
        codes, eos = run(t)
        save(t, codes, eos)
        print(f"{i + 1}/{len(tasks)} {t['id']} {len(codes) * 0.08:.2f}s eos={eos} 已用 {time.time() - t0:.0f}s", flush=True)
