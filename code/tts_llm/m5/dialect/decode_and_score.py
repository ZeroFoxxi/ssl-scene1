"""把声音码解成 wav，再用 SenseVoice 识别，算错字率和“念完后拖了多久”。

用法：
  python decode_and_score.py decode <官方仓库> <ONNX 文件夹> <任务 jsonl> <声音码目录> <wav 目录> [第几份 共几份]
  python decode_and_score.py asr <任务 jsonl> <wav 目录> [第几份 共几份]
结果：<wav 目录>/<id>.wav 和 <id>.json（hyp、err、n、sec、last：最后一个字念完的时刻）
"""
import json
import os
import re
import sys
from pathlib import Path

import numpy as np

mode = sys.argv[1]


def share(rows, args):
    part, parts = (int(args[0]), int(args[1])) if len(args) > 1 else (0, 1)
    return [r for i, r in enumerate(rows) if i % parts == part]


def load(p):
    return [json.loads(l) for l in open(p, encoding="utf-8")]


def clean(s, conv):
    s = re.sub(r"<\|[^|]*\|>", "", s)
    return re.sub(r"[^\u3400-\u9fffA-Za-z0-9]", "", conv.convert(s)).lower()


def edits(r, h):
    d = list(range(len(h) + 1))
    for i, a in enumerate(r, 1):
        p, d[0] = d[0], i
        for j, b in enumerate(h, 1):
            p, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, p + (a != b))
    return d[-1]


if mode == "decode":
    import soundfile as sf
    repo, model_dir, tasks, codes_dir, out = sys.argv[2:7]
    sys.path[:0] = [str(Path(__file__).resolve().parent.parent / "quant"), str(Path(repo).resolve())]
    from run_compare import load_runtime
    infer_onnx, _ = load_runtime(repo)
    m = infer_onnx.M5Onnx(model_dir, threads=int(os.environ.get("THREADS", 1)))
    for k in ("backbone", "depth_frame"):
        m.sessions.pop(k)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    refs = {}
    for t in share(load(tasks), sys.argv[7:]):
        f, c = out / f"{t['id']}.wav", Path(codes_dir) / f"{t['id']}.npz"
        if f.exists() or not c.exists():
            continue
        codes = np.load(c)["codes"].astype(np.int64)
        ref = np.empty((0, 16), np.int64)
        if t["ref"]:
            if t["ref"] not in refs:
                refs[t["ref"]] = m.encode_reference(infer_onnx.read_reference(t["ref"]))
            ref = refs[t["ref"]][-25:]                      # 只带最后 2 秒参考音作上文，省时间
        x = np.concatenate([ref, codes])
        m._reset_codec()
        pcm = np.concatenate([m._decode(x[i:i + 32]) for i in range(0, len(x), 32)])[len(ref) * 1920:]
        sf.write(f, pcm[:-2400], 24000, subtype="PCM_16")
        print(f.name, round(len(pcm) / 24000, 1), flush=True)
else:
    import soundfile as sf
    import torch
    from funasr import AutoModel
    from opencc import OpenCC
    torch.set_num_threads(1)
    conv = OpenCC("t2s")
    asr = AutoModel(model="FunAudioLLM/SenseVoiceSmall", hub="hf", disable_update=True, disable_pbar=True, ncpu=1)
    out = Path(sys.argv[3])
    for t in share(load(sys.argv[2]), sys.argv[4:]):
        f = out / f"{t['id']}.wav"
        if not f.exists() or f.with_suffix(".json").exists():
            continue
        r = asr.generate(input=str(f), language="yue" if t["accent"] == "yue" else "zh", use_itn=False, output_timestamp=True)[0]
        ref, hyp = clean(t["text"], conv), clean(r["text"], conv)
        ts = r.get("timestamp") or []
        json.dump(dict(id=t["id"], cond=t["cond"], hyp=hyp, ref=ref, err=edits(ref, hyp), n=len(ref),
                       sec=round(sf.info(f).duration, 2), last=round(ts[-1][1] / 1000, 2) if ts else 0),
                  open(f.with_suffix(".json"), "w", encoding="utf-8"), ensure_ascii=False)
        print(t["id"], edits(ref, hyp), len(ref), hyp, flush=True)
