# M5-TTS：模型、测试数据与代码来源

2026-12-24　｜　结果为在 CPU 上实际运行所得

**一句话：M5-TTS 没有训练，直接用开源模型推理；比较官方浮点版、第三方量化版和我们补全的全部量化版三个版本，大小从 1400 MB 降到 460 MB，没有测出效果变差。**

## 1 任务

输入一段文字和一段参考录音，用参考录音里的声音把文字念出来（声音克隆）。目的是看量化后模型小多少、效果有没有变差，为端侧部署选版本。

## 2 模型

M5-TTS 由西北工业大学 ASLP 实验室开源，可合成普通话、粤语、四川话和英文。模型名里的“50M”只算主干；加上局部预测、编码器、解码器和文本嵌入表，全部权重约 0.31B。

- **官方浮点版：** 1400 MB，权重全部为 FP32。
- **第三方量化版：** 628 MB。主干、局部预测、文本嵌入表为 8 位；解码器的 Transformer 部分 8 位、卷积用 FP16 存储；克隆要用的编码器和音频嵌入表仍是浮点。
- **全部量化版：** 460 MB。在第三方量化版基础上，由我们把编码器（矩阵乘 8 位，卷积和码本 FP16 存储）和音频嵌入表（8 位）也量化。

只用固定音色、不需要克隆时，可去掉编码器和音频嵌入表，三个版本分别为 1142 MB、370 MB、370 MB。

## 3 方法

三个版本使用同样的句子和参考录音，都在 CPU 上用 ONNX Runtime 推理；只压缩存储的权重，推理时模块之间传递的数据仍是浮点。

评价指标：错字率（用 Paraformer-zh 识别合成语音，再与原文比对）、音色相似度（WavLM-base-plus-sv，与官方评测所用模型不同，只作版本之间的相对比较）、生成速度和首包时延；另戴耳机逐句试听。

## 4 测试数据来源（不训练）

- **自己写的 13 句：** 普通话、粤语、四川话、英文，用于试听和检查明显问题。
- **Seed-TTS-Eval 中文子集 100 句（2040 字）：** 公开测试集，带参考录音，用于普通话错字率和音色相似度。
- **WSC-Eval 四川话 100 句：** 公开测试集（Apache-2.0），用于四川话错字率。

## 5 代码与模型来源

- **官方推理代码：** github.com/ASLP-lab/M5-TTS，直接使用，未改动。
- **官方浮点模型：** Hugging Face 上的 ASLP-lab/M5-TTS-50M-ONNX（Apache-2.0）。
- **第三方量化模型：** Hugging Face 上的 watertang/M5-TTS-50M-ONNX-iOS-Lite（Apache-2.0），由同一版官方模型压缩而来。
- **自己写的：** 三个版本的对比与打分脚本、编码器和音频嵌入表的补量化脚本、服务器离线运行包。

## 6 当前结果

- **普通话错字率（Seed-TTS-Eval 100 句，12-24 用服务器运行包重测）：** 浮点 1.27%，第三方量化 0.88%，全部量化 0.98%；三个版本的音色相似度都约为 0.94。
- **四川话错字率（WSC-Eval 100 句）：** 浮点 9.6%，第三方量化 10.5%，全部量化 10.3%。
- **结论：** 错字率差别都在统计误差以内，没有测出量化后变差；每句只生成一次，不能说量化后更准。
- **速度（CPU）：** 生成 1 秒语音，浮点版要 1.61 秒，第三方量化版 1.18 秒；首包分别为 735 ms、614 ms。

## 7 参考论文与地址

- M5-TTS: A Mini-Scale Multilingual and Multi-Dialect Text-to-Speech Language Model with Multi-Token Prediction，2026：[arxiv.org/abs/2611.10162](https://arxiv.org/abs/2611.10162)
- 官方推理代码：[github.com/ASLP-lab/M5-TTS](https://github.com/ASLP-lab/M5-TTS)
- 官方浮点模型：[huggingface.co/ASLP-lab/M5-TTS-50M-ONNX](https://huggingface.co/ASLP-lab/M5-TTS-50M-ONNX)
- 第三方量化模型：[huggingface.co/watertang/M5-TTS-50M-ONNX-iOS-Lite](https://huggingface.co/watertang/M5-TTS-50M-ONNX-iOS-Lite)
- Seed-TTS-Eval（许可【待确认】）：[github.com/BytedanceSpeech/seed-tts-eval](https://github.com/BytedanceSpeech/seed-tts-eval)
- WSC-Eval（Apache-2.0）：[huggingface.co/datasets/ASLP-lab/WSC-Eval](https://huggingface.co/datasets/ASLP-lab/WSC-Eval)
