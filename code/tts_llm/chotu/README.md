# Chotu-TTS v0.3 实测脚本

结果见 `03_TTS大模型/选型调研/选型页/chotu.html`。权重从 Hugging Face `KingNish/Chotu-TTS-v0.3` 下载到默认缓存目录。

- `measure_tensors.py`：给 FP32 ONNX 暴露全部中间结果，按“提交 8 + 前瞻 8 个音素”逐包跑一句英文，打印最大的张量和跨调用状态的大小。
- `measure_speed.py`：INT8 ONNX 单线程计时；并对 `en1.wav` / `en2.wav` 做有声帧比例、F0 中位数检查（音频由官方 `OnnxBackend` 生成，音素按 misaki 美式音标手写）。

依赖：onnx、onnxruntime、numpy、librosa、soundfile。
