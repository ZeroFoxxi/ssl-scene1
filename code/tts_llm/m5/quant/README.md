# M5-TTS：浮点版 vs 量化版 ONNX，Python 完整推理对比

目的：同一批句子分别用浮点（FP32）和量化（8 比特）的 M5 ONNX 模型合成，比较声音差多少。两个模型都是开源的，不训练；第三方缺的编码器和音频表（克隆要用）由 `quantize_encoder.py` 补量化。

## 照着做（Windows / Linux 都一样）

需要 Python 3.10–3.12、git、约 5 GB 磁盘；不需要显卡。每一步在命令行里执行。

1. 装 Python 包

   ```bash
   pip install onnxruntime numpy scipy soundfile "tokenizers<1" huggingface_hub
   ```

   `tokenizers` 要小于 1：1.0.0 去掉了官方代码用到的接口，会报 `no attribute 'get_vocab_size'`。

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

5. （要克隆时）把编码器和音频表也压缩，得到 `models/quant_full/`，用法和前两个文件夹一样

   ```bash
   pip install onnx onnx_ir
   python quantize_encoder.py models
   ```

6. 戴耳机逐句对比同名 wav：有没有读错字、杂音、断句怪、说完停不下来。

要换句子，改 `sentences.py`。只想试一句时，直接用官方脚本，`--model` 换成 `models/float` 或 `models/quant` 即可：

```bash
python M5-TTS/infer_onnx.py --model models/quant --text "你好，今天天气不错。" --prompt-wav M5-TTS/assets/aslp_default_voice.wav --prompt-text "猪携带该疾病，然后通过蚊子传染给人类。" --output test_quant.wav
```

（官方脚本会做数字转写，另需 `pip install WeTextProcessing==1.3.0 pynini==2.1.7`；Windows 上不好装时用 `run_compare.py`，它会自动跳过这一步。）

## 结果（2026-12-23，4 核服务器 CPU）

试听网页：`03_TTS大模型/选型调研/M5量化对比/M5_float_vs_quant.html`

| | 浮点版 | 第三方量化版（编码器用浮点） | 全部量化版（编码器自己补） |
|---|---|---|---|
| 大小，能克隆 | 1400 MB | 628 MB | **460 MB** |
| 大小，固定音色（不含编码器和音频表） | 1142 MB | 370 MB | 370 MB |
| 普通话错字率，100 句 2040 字 | 1.27%（26 字） | 1.62%（33 字） | 0.78%（16 字） |
| 音色相似度 | 0.943 | 0.943 | 0.944 |
| 生成 1 秒语音的计算时间 | 1.61 秒 | 1.18 秒 | 未单独测（生成部分与左列相同） |
| 首包 | 735 ms | 614 ms | 未单独测 |
| 粤语念完后拖长（超过 8 秒），2 句 × 40 个种子 | 15 / 80 | 15 / 80 | 10 / 80 |
| 四川话错字率，WSC-Eval 100 句 | 9.6% | 10.5% | 10.3% |

错字率与浮点之差的 95% 区间：第三方量化版 −0.95～2.28，全部量化版 −1.01～0.00 个百分点。都没有测出变差；每句只生成一次，不能说量化后更准。

粤语拖长的原因见 `../dialect/README.md`：主要是克隆版的问题。需要克隆时，剪掉参考音首尾静音、拖长时换种子重念一次，按现有数据推算约 2%。

## 模型

| | 浮点版 | 量化版 |
|---|---|---|
| 来源 | 官方 `ASLP-lab/M5-TTS-50M-ONNX` | 第三方 `watertang/M5-TTS-50M-ONNX-iOS-Lite`，由左边同一版本压缩而来 |
| 主干 `backbone.onnx` | 121.8 MB，FP32 | 34.4 MB，8 比特 |
| 局部预测 `depth_frame.onnx` | 280.0 MB，FP32 | 75.7 MB，8 比特 |
| 解码器 `codec_decoder_cached.onnx` | 456.5 MB，FP32 | 187.2 MB，Transformer 8 比特，卷积 FP16 存储 |
| 文本嵌入表 | 266.2 MB，FP32 | 67.1 MB，8 比特 |
| 编码器 `codec_encoder.onnx`（只处理参考音） | 190.6 MB，FP32 | 第三方没有；自己补：73.7 MB，MatMul 8 比特，卷积和码本 FP16 存储 |
| 音频嵌入表 | 67.2 MB，FP32 | 第三方没有；自己补：16.9 MB，8 比特（脚本里解开成 npy，数值是量化后的） |

两边三个主要 ONNX 的输入输出名称、形状完全一致，所以官方 `infer_onnx.py` 不用改。存下来的只有权重是 8 比特，模块之间传递的数据仍是浮点；矩阵乘法时 ONNX Runtime 按当时的数据临时把输入转成 8 比特（`accuracy_level=4`），没有事先校准的固定范围，和芯片上的定点计算不同。

## 其余脚本

- `compare_modules.py`：固定输入，逐个模块比浮点和量化的输出（不受随机采样影响）。
- `run_seedtts.py` + `score.py`：Seed-TTS-Eval 中文子集上算错字率（Paraformer-zh）和音色相似度（WavLM-base-plus-sv，与官方所用模型不同，只作两版相对比较）。
- `repeat_seeds.py`：同一句换多个随机种子，看长短和停止是否稳定。
- `repeat_seedtts.py`：测试集里某一句换多个随机种子，看漏字是压缩造成的还是随机的。
- `speed.py`：测实时率和首包（参考音只编码一次，流式输出）。
