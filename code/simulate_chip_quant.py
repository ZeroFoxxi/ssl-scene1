"""在电脑上模拟芯片的压法：先用真实语音校准，再把主要计算的权重和中间数据都定成定点。

权重 8 比特（逐通道），中间数据 8 或 16 比特（逐张量，范围取校准时的最小 / 最大值，运行时不再变）。
只处理 MatMul / Conv / ConvTranspose 的输入输出；归一化、激活函数、采样等仍是浮点，所以是偏乐观的估计。

用法（先跑过 prepare_models.py 和 quantize_encoder.py）：
  python simulate_chip_quant.py capture <官方仓库> <模型目录> <校准句 jsonl>     记录每个模块的真实输入
  python simulate_chip_quant.py build <模型目录> <模块名> <8|16>                 生成 <模型目录>/chip_a8 或 chip_a16
  python simulate_chip_quant.py build <模型目录> backbone 8 20                   个别位置留 16 比特，生成 chip_a8_mixed
      最后一个数是倍数门槛：某处的最大值超过常见值（绝对值的 99% 分位）20 倍，这一处就留 16 比特
校准句 jsonl 每行：text、ref（参考音路径）、ref_text、accent（可空）、lang。
"""
import json
import os
import pickle
import sys
from pathlib import Path

import numpy as np

MODULES = ["backbone", "depth_frame", "codec_decoder_cached", "codec_encoder"]
KEEP = {"backbone": 6, "depth_frame": 6, "codec_decoder_cached": 3, "codec_encoder": 1}      # 每几次调用留一次


def capture(repo, models, tasks):
    from run_compare import load_runtime
    infer_onnx, state = load_runtime(repo)
    m = infer_onnx.M5Onnx(str(Path(models) / "float"), threads=2)
    feeds = {k: [] for k in MODULES}

    class Tap:
        def __init__(self, name, sess):
            self.name, self.sess, self.n = name, sess, 0

        def run(self, out, feed):
            if self.n % KEEP[self.name] == 0:
                feeds[self.name].append({k: np.array(v) for k, v in feed.items()})
            self.n += 1
            return self.sess.run(out, feed)

        def __getattr__(self, k):
            return getattr(self.sess, k)

    taps = {}
    for k in MODULES:
        key = "codec_decoder" if k == "codec_decoder_cached" else k      # 官方脚本里的会话名没有 _cached
        taps[k] = m.sessions[key] = Tap(k, m.sessions[key])
    for i, line in enumerate(open(tasks, encoding="utf-8")):
        t = json.loads(line)
        state["accent"] = t.get("accent") or ""
        for k in MODULES:
            taps[k].n = 0                      # 每句开头的整段提示一定留下
        list(m.generate(t["text"], t["ref"], t["ref_text"], lang=t.get("lang", "Chinese"), seed=1000 + i, stream=True))
        print("校准句", i, t["text"][:12], {k: len(v) for k, v in feeds.items()}, flush=True)
    for k, v in feeds.items():
        pickle.dump(v, open(Path(models) / f"calib_{k}.pkl", "wb"))


def outliers(g, feeds, ratio):
    """找出数值范围被极端值撑大的 MatMul 输入 / 输出（最大绝对值 > ratio × 99% 分位）。"""
    import onnx
    import onnxruntime as ort
    weights = {t.name for t in g.graph.initializer}
    names = list(dict.fromkeys(x for n in g.graph.node if n.op_type == "MatMul"
                               for x in [*n.input, *n.output] if x not in weights))
    m = onnx.ModelProto()
    m.CopyFrom(g)
    have = {o.name for o in m.graph.output}
    m.graph.output.extend(onnx.helper.make_empty_tensor_value_info(x) for x in names if x not in have)
    sess = ort.InferenceSession(m.SerializeToString(), providers=["CPUExecutionProvider"])
    top, sample, rng = dict.fromkeys(names, 0.0), {x: [] for x in names}, np.random.default_rng(0)
    for f in feeds[::2]:
        for x, v in zip(names, sess.run(names, f)):
            v = np.abs(v.reshape(-1))
            top[x] = max(top[x], float(v.max()))
            sample[x].append(v if v.size < 4000 else rng.choice(v, 4000))
    return [x for x in names if top[x] > ratio * np.quantile(np.concatenate(sample[x]), 0.99)]


def build(models, name, bits, ratio=None):
    import onnx
    from onnxruntime.quantization import CalibrationDataReader, CalibrationMethod, QuantFormat, QuantType, quantize_static
    models = Path(models)
    dst = models / (f"chip_a{bits}_mixed" if ratio else f"chip_a{bits}")
    dst.mkdir(exist_ok=True)
    g = onnx.load(models / "float" / f"{name}.onnx")
    alias = {n.output[0]: n.input[0] for n in g.graph.node if n.op_type == "Identity"}       # 去掉共享权重外面的 Identity
    outs = {o.name for o in g.graph.output}

    def root(x):
        while x in alias:
            x = alias[x]
        return x
    keep = [n for n in g.graph.node if n.op_type != "Identity" or n.output[0] in outs]
    for n in keep:
        for i, x in enumerate(n.input):
            n.input[i] = root(x)
    del g.graph.node[:]
    g.graph.node.extend(keep)
    tmp = dst / f"_{name}_{bits}.onnx"
    onnx.save(g, tmp)

    feeds = pickle.load(open(models / f"calib_{name}.pkl", "rb"))
    keep16 = outliers(g, feeds, ratio) if ratio else []
    if ratio:
        print(f"留 16 比特的位置 {len(keep16)} 处：", *keep16, sep="\n  ")

    class Reader(CalibrationDataReader):
        def __init__(self):
            self.it = iter(feeds)

        def get_next(self):
            return next(self.it, None)
    quantize_static(str(tmp), str(dst / f"{name}.onnx"), Reader(), quant_format=QuantFormat.QDQ,
                    op_types_to_quantize=["MatMul", "Conv", "ConvTranspose"], per_channel=True,
                    activation_type=QuantType.QUInt8 if bits == 8 else QuantType.QUInt16, weight_type=QuantType.QInt8,
                    calibrate_method=CalibrationMethod.MinMax,
                    extra_options={"UseQDQContribOps": True, "WeightSymmetric": True, "ActivationSymmetric": False,
                                   "TensorQuantOverrides": {x: [{"quant_type": QuantType.QUInt16}] for x in keep16}})
    tmp.unlink()
    for f in (models / "quant_full").iterdir():       # 其余文件（分词表、8 比特嵌入表等）沿用全部量化版（quantize_encoder.py 生成）
        if f.stem not in MODULES and not (dst / f.name).exists():
            os.link(f, dst / f.name)
    print("完成", dst / f"{name}.onnx", round((dst / f"{name}.onnx").stat().st_size / 1e6, 1), "MB", flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "capture":
        capture(*sys.argv[2:5])
    else:
        build(sys.argv[2], sys.argv[3], int(sys.argv[4]), float(sys.argv[5]) if len(sys.argv) > 5 else None)
