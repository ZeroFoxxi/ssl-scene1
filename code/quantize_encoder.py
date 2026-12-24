"""补上第三方量化版缺的两块（克隆声音要用），做法和第三方一致：MatMul 权重 8 比特，卷积权重 16 位存储。

用法：python quantize_encoder.py [模型目录，默认 models]（先跑过 prepare_models.py）
输出：models/quant_full/ = models/quant/ + 自己量化的 codec_encoder.onnx 和 audio_embeddings
"""
import os
import sys
from pathlib import Path

import numpy as np
import onnx
from onnx import TensorProto, helper, numpy_helper
from onnxruntime.quantization.matmul_nbits_quantizer import DefaultWeightOnlyQuantConfig, MatMulNBitsQuantizer

root = Path(sys.argv[1] if len(sys.argv) > 1 else "models")
src, dst = root / "quant", root / "quant_full"
dst.mkdir(parents=True, exist_ok=True)
for f in src.iterdir():
    if f.name not in ("codec_encoder.onnx", "audio_embeddings.npy") and not (dst / f.name).exists():
        os.link(f, dst / f.name)

# 参照第三方模型的量化参数
ref = next(n for n in onnx.load(src / "backbone.onnx").graph.node if n.op_type == "MatMulNBits")
attr = {a.name: helper.get_attribute_value(a) for a in ref.attribute}
print("第三方参数", {k: attr.get(k) for k in ("bits", "block_size", "accuracy_level")})
m = onnx.load(root / "float/codec_encoder.onnx")
q = MatMulNBitsQuantizer(m, algo_config=DefaultWeightOnlyQuantConfig(
    block_size=attr["block_size"], is_symmetric=True, bits=8, accuracy_level=attr.get("accuracy_level")))
q.process()
m = q.model.model if hasattr(q.model, "model") else q.model
# 其余大的浮点权重（卷积、码本）存成 16 位，用时转回 32 位
casts = []
for t in m.graph.initializer:
    if t.data_type == TensorProto.FLOAT and int(np.prod(t.dims)) > 4096 and not t.name.endswith(("_scales", "scales")):
        name = t.name
        t.CopyFrom(numpy_helper.from_array(numpy_helper.to_array(t).astype(np.float16), name + "_fp16"))
        casts.append(helper.make_node("Cast", [name + "_fp16"], [name], to=TensorProto.FLOAT, name=name + "_to_fp32"))
nodes = casts + list(m.graph.node)
del m.graph.node[:]
m.graph.node.extend(nodes)
onnx.save(m, dst / "codec_encoder.onnx")

a = np.load(root / "float/audio_embeddings.npy")
scale = np.abs(a).max(-1, keepdims=True) / 127
scale[scale == 0] = 1
w = np.round(a / scale).astype(np.int8)
np.save(dst / "audio_embeddings.npy", (w * scale).astype(np.float32))   # 官方脚本读 npy，数值已是 8 比特量化后的值
enc = os.path.getsize(dst / "codec_encoder.onnx") / 1e6
emb = (w.nbytes + scale.size * 4) / 1e6
print(f"编码器 {os.path.getsize(root / 'float/codec_encoder.onnx') / 1e6:.1f} → {enc:.1f} MB；音频表 {a.nbytes / 1e6:.1f} → {emb:.1f} MB（按 8 比特存），"
      f"误差 {100 * np.linalg.norm(w * scale - a) / np.linalg.norm(a):.2f}%")
