"""准备浮点版和量化版两个模型文件夹，之后官方 infer_onnx.py 不用改就能分别跑。

用法：python prepare_models.py [输出目录，默认 models]
需要：pip install huggingface_hub numpy
已经手动下载好时（输出目录里有 float/ 和 quant_raw/），不联网，直接补齐。

输出：
  models/float/   官方 FP32 ONNX（ASLP-lab/M5-TTS-50M-ONNX）
  models/quant/   第三方 8 比特 ONNX（watertang/M5-TTS-50M-ONNX-iOS-Lite）+ 缺的文件用官方补齐

量化版缺 4 样，处理办法：
  codec_encoder.onnx      量化版没有 → 用官方 FP32（只在开头处理一次参考音）
  audio_embeddings.npy    量化版没有 → 用官方 FP32（只用于参考音；生成时用的是 depth_frame 里的 8 比特表）
  tokenizer.json          量化版是自定义二进制格式 → 用官方原文件（内容相同，只是分词表）
  text_embeddings.npy     量化版是自定义 8 比特格式 → 解开成 npy，数值就是 8 比特量化后的值
  （codec_decoder.onnx 只有 window 模式才用，官方脚本会检查它在不在，所以也放一份）
"""
import json
import os
import shutil
import sys
from pathlib import Path

import numpy as np

FLOAT_REPO, FLOAT_REV = "ASLP-lab/M5-TTS-50M-ONNX", "6a009494173b36257c1dc8611625956de08b27f3"
QUANT_REPO, QUANT_REV = "watertang/M5-TTS-50M-ONNX-iOS-Lite", "0718f4d85d0ea81d87400e8c31d091ecaaa67b2e"
FROM_FLOAT = ["codec_encoder.onnx", "audio_embeddings.npy", "tokenizer.json", "codec_decoder.onnx", "checksums.json"]


def link(src, dst):
    if dst.exists():
        return
    try:
        os.link(src, dst)      # 同一块盘上用硬链接，不多占空间
    except OSError:
        shutil.copy2(src, dst)


def unpack_text_embeddings(src, dst):
    """M5Q8：4 字节标记 + 3 个 uint32（版本、行、列）+ 每行一个 float32 缩放系数 + int8 权重。"""
    raw = np.memmap(src, np.uint8, mode="r")
    assert bytes(raw[:4]) == b"M5Q8", "不是 M5Q8 格式"
    version, rows, cols = np.frombuffer(raw[4:16].tobytes(), "<u4")
    assert version == 1 and raw.size == 16 + rows * 4 + rows * cols
    scale = np.frombuffer(raw[16:16 + rows * 4].tobytes(), "<f4")
    weight = np.frombuffer(raw[16 + rows * 4:].tobytes(), np.int8).reshape(rows, cols)
    np.save(dst, (weight * scale[:, None]).astype(np.float32))


def build_quant(float_dir, quant_raw, out):
    out.mkdir(parents=True, exist_ok=True)
    for name in ("backbone.onnx", "depth_frame.onnx", "codec_decoder_cached.onnx",
                 "codec_cached.json", "codec_identity.json", "manifest.json"):
        link(quant_raw / name, out / name)
    for name in FROM_FLOAT:
        link(float_dir / name, out / name)
    if not (out / "text_embeddings.npy").exists():
        unpack_text_embeddings(quant_raw / "text_embeddings.qint8.bin", out / "text_embeddings.npy")


if __name__ == "__main__":
    root = Path(sys.argv[1] if len(sys.argv) > 1 else "models")
    fdir, qraw = root / "float", root / "quant_raw"
    if not (fdir / "backbone.onnx").exists() or not (qraw / "backbone.onnx").exists():
        from huggingface_hub import snapshot_download
        snapshot_download(FLOAT_REPO, revision=FLOAT_REV, local_dir=fdir)
        snapshot_download(QUANT_REPO, revision=QUANT_REV, local_dir=qraw)
    link(fdir / "codec_decoder_cached.onnx", fdir / "codec_decoder.onnx")   # 没下载这个文件时占个位：官方脚本只检查它在不在，默认模式不用它
    build_quant(fdir, qraw, root / "quant")
    a = np.load(root / "float/text_embeddings.npy", mmap_mode="r")
    b = np.load(root / "quant/text_embeddings.npy", mmap_mode="r")
    print("文本嵌入表 8 比特误差（相对）：%.3f%%" % (100 * np.linalg.norm(a - b) / np.linalg.norm(a)))
    print("完成：", root / "float", root / "quant", json.loads((root / "quant/manifest.json").read_text())["variant"])
