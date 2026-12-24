"""同一串声音码分别用浮点和量化的解码器解成波形，算信噪比（越高越接近浮点）。

错字率看不出底噪，所以解码器要单独看这一项。
用法：python decoder_snr.py <官方仓库> <模型目录> <声音码 npz 目录> <版本> [<版本> ...]
npz 由 ../dialect/gen_codes.py 生成，取文件名排序后的前 4 个。
"""
import sys
from pathlib import Path

import numpy as np

from run_compare import load_runtime

repo, models, folder, versions = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4:]
infer_onnx, _ = load_runtime(repo)
codes = [np.load(p)["codes"].astype(np.int64) for p in sorted(folder.glob("*.npz"))[:4]]


def decode(version):
    m = infer_onnx.M5Onnx(str(models / version), threads=2)
    out = []
    for c in codes:
        m._reset_codec()
        out.append(np.concatenate([m._decode(c[i:i + 8]) for i in range(0, len(c), 8)]))
    return out


ref = decode("float")
for v in versions:
    snr = [10 * np.log10((x ** 2).sum() / ((x - y) ** 2).sum()) for x, y in zip(ref, decode(v))]
    print(v, "信噪比 dB", np.round(snr, 1), "平均", round(float(np.mean(snr)), 1), flush=True)
