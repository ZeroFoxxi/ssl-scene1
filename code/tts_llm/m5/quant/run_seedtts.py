"""在 Seed-TTS-Eval 中文集的子集上合成，供算错字率 / 音色相似度。
用法：python run_seedtts.py <官方仓库> <模型文件夹> <meta.lst> <参考音根目录> <输出目录> <起始> <步长> [线程数]
第 k 句随机种子 = k，浮点版和量化版相同。已生成的跳过。"""
import json
import sys
from pathlib import Path

import soundfile as sf

from run_compare import load_runtime

repo, model_dir, meta, root, out, start, step = sys.argv[1:8]
threads = int(sys.argv[8]) if len(sys.argv) > 8 else 1
infer_onnx, _ = load_runtime(repo)
model = infer_onnx.M5Onnx(model_dir, threads=threads)
out = Path(out)
out.mkdir(parents=True, exist_ok=True)
lines = [l.rstrip("\n").split("|") for l in open(meta, encoding="utf-8") if l.strip()]
for k in range(int(start), len(lines), int(step)):
    utt, ptext, pwav, text = lines[k][:4]
    if (out / f"{k:03d}.json").exists():
        continue
    try:
        pcm = model.infer(text, str(Path(root) / pwav), ptext, seed=k)
        sf.write(out / f"{k:03d}.wav", pcm, 24000, subtype="PCM_16")
        info = dict(k=k, text=text, sec=len(pcm) / 24000, eos=model.stats["eos"], frames=model.stats["frames"])
    except Exception as e:      # 记录失败，不静默跳过
        info = dict(k=k, text=text, error=repr(e))
    json.dump(info, open(out / f"{k:03d}.json", "w", encoding="utf-8"), ensure_ascii=False)
    print(k, info.get("sec"), info.get("eos"), info.get("error", ""), flush=True)
