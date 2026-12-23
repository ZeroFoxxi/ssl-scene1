"""测试集里某一句换多个随机种子重复合成并识别，看漏字是压缩造成的还是随机的。
用法：python repeat_seedtts.py <官方仓库> <模型文件夹> <meta.lst> <参考音根目录> <输出目录> <第几句> <种子数>"""
import json
import sys
from pathlib import Path

import soundfile as sf

from run_compare import load_runtime

repo, model_dir, meta, root, out, k, n = sys.argv[1:8]
infer_onnx, _ = load_runtime(repo)
model = infer_onnx.M5Onnx(model_dir, threads=2)
out = Path(out)
out.mkdir(parents=True, exist_ok=True)
_, ptext, pwav, text = [l.rstrip("\n").split("|") for l in open(meta, encoding="utf-8") if l.strip()][int(k)][:4]
for s in range(1000, 1000 + int(n)):
    pcm = model.infer(text, str(Path(root) / pwav), ptext, seed=s)
    sf.write(out / f"{int(k):03d}_s{s}.wav", pcm, 24000, subtype="PCM_16")
    print(json.dumps(dict(k=int(k), seed=s, sec=round(len(pcm) / 24000, 2), eos=model.stats["eos"])), flush=True)
