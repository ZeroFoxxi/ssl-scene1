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
| 同上，12-24 用服务器运行包重测（onnxruntime 1.23.2，4 线程） | 1.27%（26 字） | 0.88%（18 字） | 0.98%（20 字） |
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

## 模拟芯片的压法（`simulate_chip_quant.py`）

上面两版只压权重，中间数据的刻度在运行时现算，芯片一般要求事先定好。这里先用 12 句语音（普通话 6、粤语 2、四川话 2、英文 2，含克隆参考音）跑浮点模型，记录每处数据的最大、最小值，再对 MatMul / Conv / ConvTranspose 做 QDQ 静态量化：权重 8 比特逐通道，中间数据 8 或 16 比特逐张量。归一化、激活函数、采样仍是浮点，所以结果偏乐观。

```bash
python simulate_chip_quant.py capture <官方仓库> <模型目录> <校准句 jsonl>
python simulate_chip_quant.py build <模型目录> depth_frame 8
python simulate_chip_quant.py build <模型目录> codec_decoder_cached 16
python simulate_chip_quant.py build <模型目录> codec_encoder 16
python simulate_chip_quant.py build <模型目录> backbone 16
```

把这四个文件放进同一个文件夹，就是下表的“推荐”。普通话 50 句（1006 字）：

| 中间数据 | 错字率 | 全对的句数 | 音色相似度 | 总时长 |
|---|---|---|---|---|
| 浮点（对照） | 1.3% | 42 / 50 | 0.944 | 277 秒 |
| 全部 16 比特 | 1.0% | 45 / 50 | 0.950 | 280 秒 |
| 全部 8 比特 | 99.5% | 0 / 50 | 0.453 | 73 秒 |
| 推荐（预测头 8 比特，其余 16 比特） | 0.9% | 44 / 50 | 0.947 | 272 秒 |

四川话 WSC-Eval 前 50 句（1099 字）：推荐配置错 67 字，浮点版错 70 字。粤语没有在模拟芯片版上测。

- **主干**：136 处中间数据里有 8 处（前 5 层 MLP 的 down_proj 输入 / 输出）的最大值是常见值（绝对值的 99% 分位）的 42～415 倍，8 比特刻度被撑大，模型几乎不出字。只把这 8 处留 16 比特（`build <模型目录> backbone 8 20`），普通话 50 句错 17 字（浮点 13 字），但四川话 50 句错 136 字（浮点 70 字），有几句漏念，所以主干整块用 16 比特；把范围截到 99.99% 分位、全用 8 比特仍然全错。
- **解码器**：8 比特时错字率不变，但信噪比从 27.7 dB 掉到 12.7 dB（`decoder_snr.py`，4 句平均；只压权重的版本是 37.5 dB），所以留 16 比特。
- **编码器**：8 比特时相似度从 0.951 降到 0.930（12 句），只在克隆时用一次，留 16 比特。
- **预测头**：8 比特没有测出变差。
- 没有试 SmoothQuant 等更复杂的校准，也没有做量化感知训练。电脑上的速度不能代表芯片。
