# M5-TTS 浮点版 / 量化版 ONNX 对比：离线运行包

在不能上网、Python 较旧的 Linux 服务器上直接跑。自带 Python 3.10 和全部依赖，只写自己的文件夹，不改服务器原有环境；只用 CPU，不占显卡。

## 怎么用

1. 下载两个压缩包：
   - 运行包（带模型，约 1.7 GB）：<https://github.com/ZeroFoxxi/ssl-scene1/archive/refs/heads/m5-server-all.zip>
   - M5 官方脚本（5 MB，不用解压）：<https://github.com/ASLP-lab/M5-TTS/archive/7b82cece14214243c444ae857260b60f41c169b7.zip>
2. 传到服务器的同一个文件夹，解压运行包：`unzip -oq ssl-scene1-m5-server-all.zip`。
3. 在服务器上进入这个文件夹，运行：

   ```bash
   bash run.sh
   ```

   浮点、第三方量化、全部量化三个版本各合成 13 句（普通话、粤语、四川话、英文），约 5–10 分钟。结果表在 `out/result.txt`，语音在 `out/float`、`out/quant`、`out/quant_full`。

4. 可选，模拟芯片的量化方式（刻度事先用真实语音定好）：

   ```bash
   bash run.sh chip
   ```

   语音在 `out/chip_a16`（预测头 8 位，其余 16 位）和 `out/chip_a8`（全部 8 位）。

## 服务器要求

x86_64 Linux，glibc 2.27 以上（Ubuntu 18.04 起），内存 8 GB，剩余空间：基础对比 5 GB（含压缩包），加上模拟芯片 7 GB。`run.sh` 会先检查，不满足会停下来说明原因。

为什么自带 Python：第三方量化模型用的 8 位算子 `MatMulNBits`，onnxruntime 1.22 起才支持，对应 Python 3.10 以上；实测 1.19 和 1.20 都会报错。

## 文件

| 位置 | 内容 |
|---|---|
| `run.sh` | 一键运行 |
| `models/` | 两套模型，大于 95 MB 的文件切成了几块，运行时自动拼好并核对校验值；来源和许可证见 `models/来源与许可证.md` |
| `download_models.bat` | 备用：不带模型的运行包（`m5-server-kit` 分支）用它从 Hugging Face 下载模型 |
| `code/` | 补量化编码器、合成对比、模拟芯片的脚本 |
| `refs/` | 校准句和两段参考录音，录音取自 Google FLEURS（CC BY 4.0） |
| `runtime/` | Python 3.10（python-build-standalone）和依赖的 wheel |

模型：官方浮点版 `ASLP-lab/M5-TTS-50M-ONNX`，第三方量化版 `watertang/M5-TTS-50M-ONNX-iOS-Lite`，都是 Apache-2.0。

错字率和音色相似度（各 100 句）没有放进这个包：需要另外下载语音识别和声纹模型。
