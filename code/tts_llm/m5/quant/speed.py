"""测速度：参考音只编码一次（固定音色的用法），流式输出，机器上不要同时跑别的程序。
用法：python speed.py <官方仓库> <线程数> <模型文件夹...>   首包 = 从开始生成到拿到第一段声音。"""
import sys
import time
from pathlib import Path

import numpy as np

from run_compare import load_runtime
from sentences import SENTENCES

infer_onnx, state = load_runtime(sys.argv[1])
wav, ptext = str(Path(sys.argv[1]) / "assets/aslp_default_voice.wav"), "猪携带该疾病，然后通过蚊子传染给人类。"
models = {}
for d in sys.argv[3:]:
    m = infer_onnx.M5Onnx(d, threads=int(sys.argv[2]))
    codes = m.encode_reference(infer_onnx.read_reference(wav))
    m.encode_reference = lambda audio, c=codes: c.copy()
    del m.sessions["codec_encoder"]
    list(m.generate("你好。", wav, ptext, stream=True))      # 预热
    models[Path(d).name] = m
res = {k: [] for k in models}
for rep in range(3):                                         # 两个版本交替跑，减少机器波动的影响
    for name, _, lang, text in [s for s in SENTENCES if s[0] in ("zh2", "zh6")]:
        for k, m in models.items():
            list(m.generate(text, wav, ptext, lang=lang, seed=rep, stream=True))
            res[k].append((m.stats["rtf"], m.stats["first_pcm_s"]))
for k, v in res.items():
    v = np.array(v)
    print(f"{k}: 实时率中位数 {np.median(v[:, 0]):.3f}（{v[:, 0].min():.3f}–{v[:, 0].max():.3f}），首包中位数 {np.median(v[:, 1]) * 1000:.0f} ms", flush=True)
