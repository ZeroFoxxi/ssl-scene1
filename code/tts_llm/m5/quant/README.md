# M5-TTS：浮点版 vs 量化版 ONNX，Python 完整推理对比

目的：同一批句子分别用浮点（FP32）和量化（8 比特）的 M5 ONNX 模型合成，比较声音差多少。两个模型都是开源的，不训练、不自己量化。

## 照着做（Windows / Linux 都一样）

需要 Python 3.10–3.12、git、约 5 GB 磁盘；不需要显卡。每一步在命令行里执行。

1. 装 Python 包

   ```bash
   pip install onnxruntime numpy scipy soundfile tokenizers huggingface_hub
   ```

2. 下载官方推理代码

   ```bash
   git clone https://github.com/ASLP-lab/M5-TTS.git
   ```

3. 把本目录的脚本放到同一个文件夹，下载两套模型并把量化版缺的文件补齐（约 2.2 GB）

   ```bash
   python prepare_models.py models
   ```

4. 两个版本各合成 13 句，结果在 `out/float/` 和 `out/quant/`，统计在 `out/summary_float_quant.csv`

   ```bash
   python run_compare.py --repo M5-TTS --models models --out out
   ```

5. 戴耳机逐句对比同名 wav：有没有读错字、杂音、断句怪、说完停不下来。

要换句子，改 `sentences.py`。只想试一句时，直接用官方脚本，`--model` 换成 `models/float` 或 `models/quant` 即可：

```bash
python M5-TTS/infer_onnx.py --model models/quant --text "你好，今天天气不错。" --prompt-wav M5-TTS/assets/aslp_default_voice.wav --prompt-text "猪携带该疾病，然后通过蚊子传染给人类。" --output test_quant.wav
```

（官方脚本会做数字转写，另需 `pip install WeTextProcessing==1.3.0 pynini==2.1.7`；Windows 上不好装时用 `run_compare.py`，它会自动跳过这一步。）

## 模型

| | 浮点版 | 量化版 |
|---|---|---|
| 来源 | 官方 `ASLP-lab/M5-TTS-50M-ONNX` | 第三方 `watertang/M5-TTS-50M-ONNX-iOS-Lite`，由左边同一版本压缩而来 |
| 主干 `backbone.onnx` | 121.8 MB，FP32 | 34.4 MB，8 比特 |
| 局部预测 `depth_frame.onnx` | 280.0 MB，FP32 | 75.7 MB，8 比特 |
| 解码器 `codec_decoder_cached.onnx` | 456.5 MB，FP32 | 187.2 MB，Transformer 8 比特，卷积 FP16 存储 |
| 文本嵌入表 | 266.2 MB，FP32 | 67.1 MB，8 比特 |
| 编码器 `codec_encoder.onnx`（只处理参考音） | 190.6 MB，FP32 | 没有，用官方 FP32 补 |

两边三个主要 ONNX 的输入输出名称、形状完全一致，所以官方 `infer_onnx.py` 不用改。中间激活值仍是浮点，只有权重是 8 比特。

## 其余脚本

- `compare_modules.py`：固定输入，逐个模块比浮点和量化的输出（不受随机采样影响）。
- `run_seedtts.py` + `score.py`：Seed-TTS-Eval 中文子集上算错字率（Paraformer-zh）和音色相似度（WavLM-base-plus-sv，与官方所用模型不同，只作两版相对比较）。
- `repeat_seeds.py`：同一句换多个随机种子，看长短和停止是否稳定。
