"""同一句换多个随机种子重复合成，看长短 / 停止是否稳定。
用法：python repeat_seeds.py <官方仓库> <模型文件夹> <输出目录> <种子范围，如 0-9> <句子编号...>"""
import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

from run_compare import load_runtime
from sentences import SENTENCES

repo, model_dir, out, n = sys.argv[1:5]
first, last = map(int, n.split("-"))
infer_onnx, state = load_runtime(repo)
model = infer_onnx.M5Onnx(model_dir, threads=1)
wav, ptext = str(Path(repo) / "assets/aslp_default_voice.wav"), "猪携带该疾病，然后通过蚊子传染给人类。"
Path(out).mkdir(parents=True, exist_ok=True)
res = {}
for name, accent, lang, text in SENTENCES:
    if name not in sys.argv[5:]:
        continue
    state["accent"] = accent or ""
    res[name] = []
    for seed in range(first, last + 1):
        pcm = model.infer(text, wav, ptext, lang=lang, seed=seed)
        sf.write(Path(out) / f"{name}_s{seed}.wav", pcm, 24000, subtype="PCM_16")
        # 最长静音（20 ms 一帧，低于峰值 -40 dB）
        e = np.sqrt((pcm[:len(pcm) // 480 * 480].reshape(-1, 480) ** 2).mean(1))
        run = best = 0
        for q in e < np.abs(pcm).max() * 0.01:
            run = run + 1 if q else 0
            best = max(best, run)
        res[name].append(dict(seed=seed, sec=round(len(pcm) / 24000, 2), eos=model.stats["eos"], max_pause=round(best * 0.02, 2)))
        print(name, res[name][-1], flush=True)
json.dump(res, open(Path(out) / f"repeat_{n}_{'_'.join(sys.argv[5:])}.json", "w"), indent=1)
