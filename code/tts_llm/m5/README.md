# M5-TTS codec 解码器内存实测

`measure_codec_memory.py`：用 M5 的 codec 权重（Qwen3-TTS-Tokenizer-12Hz 结构）在 PyTorch 里跑四种解码方式，前向钩子记录每个张量，取最大者；并核对 M5 `onnx/cached_codec.py` 的带状态流式解码与整句解码是否一致。

```bash
python -I measure_codec_memory.py <M5-Tokenizer 权重目录> <M5-TTS 仓库目录> m5_codec_mem.json
```

依赖：`qwen_tts`（Qwen3-TTS 官方包）、`safetensors`、`torch`。结果（`m5_codec_mem.json`，元素数 = INT8 字节数）：

| 解码方式 | 帧数 | 最大张量 | MB |
|---|---|---|---|
| 整句一次（10 秒） | 125 | (1, 96, 240054) | 21.98 |
| 分块重算 4 + 25 帧上下文（12-16 估算口径；Qwen3-TTS 开源包只有整句解码） | 29 | (1, 96, 55734) | 5.10 |
| 窗口 4 + 8 帧上下文（M5 window 模式） | 12 | (1, 96, 23094) | 2.11 |
| 带状态，只算新 4 帧（M5 默认 cached） | 4 | (1, 96, 7734) | 0.71 |

带状态解码的状态：21 个卷积状态共 141,472 个数 + Transformer KV 8 层 × 2 × 16 头 × 71 帧 × 64 = 1,163,264 个数（合计 1.24 MB）。与整句解码对比（120 帧）：最大绝对误差 1.4e-5。

`count_vocab.py`：统计 M5 文本词表里只含中文 / 英文 / 标点的 token，估算按字符集无损裁剪嵌入表能省多少（66.6M → 54.1M）。
