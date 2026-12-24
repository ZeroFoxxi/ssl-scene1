"""把各版本的统计汇总成一张表，写到 out/result.txt。"""
import json
import os
import platform
from pathlib import Path

import onnxruntime

mb = lambda *fs: sum(os.path.getsize(f) for f in fs) / 1e6  # noqa: E731
m = Path("models")
raw = [f for f in (m / "quant_raw").iterdir() if f.suffix in (".onnx", ".bin")]
enc = mb(m / "float/codec_encoder.onnx")
aud = mb(m / "float/audio_embeddings.npy")
size = {"float": mb(*[f for f in (m / "float").iterdir() if f.name != "codec_decoder.onnx" and f.suffix in (".onnx", ".npy")], m / "float/tokenizer.json"),
        "quant": mb(*raw) + enc + aud,
        "quant_full": mb(*raw) + mb(m / "quant_full/codec_encoder.onnx") + aud / 4 + 16 * 2051 * 4 / 1e6}       # 音频表按 8 位存
name = {"float": "浮点版（官方）", "quant": "第三方量化版", "quant_full": "全部量化版",
        "chip_a16": "模拟芯片：预测头 8 位，其余 16 位", "chip_a8": "模拟芯片：全部 8 位"}
cpu = next((x.split(":")[1].strip() for x in open("/proc/cpuinfo") if "model name" in x), platform.processor())
out = [f"机器：{cpu}，{os.cpu_count()} 核；onnxruntime {onnxruntime.__version__}", "",
       "版本 | 模型大小 MB | 13 句总时长（秒） | 正常停止 | 生成 1 秒语音的计算时间（秒，中位数）"]
for v in name:
    f = Path(f"out/summary_{v}.json")
    if f.exists():
        r = json.load(open(f, encoding="utf-8"))
        rtf = sorted(x["rtf"] for x in r)[len(r) // 2]
        mbs = f"{size[v]:.0f}" if v in size else "未精简，不比较"
        out.append(f"{name[v]} | {mbs} | {sum(x['seconds'] for x in r):.1f} | {sum(x['stopped'] for x in r)} / {len(r)} | {rtf:.2f}")
Path("out/result.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
print("\n".join(["", *out]))
