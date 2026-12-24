# 模型、方法、数据、来源汇总

2026-12-24

## 1 声源定位 · 会议中屏（6 麦线阵，孔径 17.5 cm）

| 模型 | 方法 | 训练数据来源 | 模型代码来源 | 参考论文 |
|---|---|---|---|---|
| 两人版 CRNN（0.29 / 1.10 / 2.16 M） | 各麦相位差 + 能量 → 卷积 + 双向 GRU → 输出新发言人和上一位的方位 | 自己仿真生成 6 万个样本，没有用现成的阵列录音数据集：① 房间：用 [pyroomacoustics](https://github.com/LCAV/pyroomacoustics)（镜像声源法）随机生成 6000 个会议室，RT60 0.2–0.8 s；② 人声：[LibriSpeech](https://huggingface.co/datasets/openslr/librispeech_asr) dev-clean 40 人（参会人、远端扬声器）；③ 噪声：空调（80–1500 Hz 带通噪声）、扩散噪声、传感器噪声，都由程序生成 | 自己用 PyTorch 编写（常见的 CRNN 测向结构），没有用外部代码 | 结构：[SELDnet 2019](https://arxiv.org/abs/1807.00129)；输入：[Chakrabarty 2017](https://arxiv.org/abs/1705.00919) |
| IPDnet2（0.39 / 1.26 M） | 先估计直达声相位差，再与各方位模板匹配得到方位 | 同上；另加逐帧“谁在说话”的标记，由同一仿真程序生成 | 按论文与官方代码 [FN-SSL](https://github.com/Audio-WestlakeU/FN-SSL)（MIT 许可）重写；参数名与官方一致，已装入官方预训练模型核对数值 | [IPDnet2 2025](https://arxiv.org/abs/2509.21900) |

测试：800 个样本（同一仿真程序，另取随机种子），人声为中文 / 英文 TTS 语音，训练时没有见过。

## 2 声源定位 · 耳机 HiFocus Bud（两耳各 2 麦）

| 模型 | 方法 | 训练数据来源 | 模型代码来源 | 参考论文 |
|---|---|---|---|---|
| 小网络 xs（0.22 M，选定） | 取唇动开口时刻前后各 0.5 s 的两耳相位差、电平差等 → 卷积 + 双向 GRU → 360° 方位 | 自己仿真生成 6 万个样本，没有用现成的耳机录音或头相关传递函数数据集：① 头部：用刚性球解析公式（Duda & Martens 1998）算两耳 4 麦的传递函数；② 混响、噪声：程序生成的简化近似（扩散混响尾；按人声平均频谱成形的扩散噪声）；③ 人声：[LibriSpeech](https://huggingface.co/datasets/openslr/librispeech_asr) dev-clean 40 人（目标与 0–2 个干扰说话人） | 自己用 PyTorch 编写，骨架同会议 CRNN，没有用外部代码 | 结构：[SELDnet 2019](https://arxiv.org/abs/1807.00129)；头部模型：[Duda 1998](https://doi.org/10.1121/1.423886)；背景相减：[Nakamura 2009](https://doi.org/10.1109/IROS.2009.5354419) |
| GEVD-MUSIC（对照，不需要训练） | 用开口前的背景声消掉干扰，再扫描方位 | — | 经典方法，自己用 numpy 实现 | [Nakamura 2009](https://doi.org/10.1109/IROS.2009.5354419) |

测试：4 个场景各 500 个样本，人声为 LibriSpeech 另外 20 人，训练时没有见过。

## 3 语音合成 · M5-TTS

| 模型 | 方法 | 数据 | 来源 | 参考论文 |
|---|---|---|---|---|
| M5-TTS（0.31B）；三个版本：官方浮点 1400 MB、第三方量化 628 MB、全部 8 位权重 460 MB | 输入文字和一段参考录音，用录音里的声音念出来。量化：主要权重 8 位、卷积 fp16；第三方没量化的编码器和音频表由我们补上；三个版本用同样的输入对比 | 不训练，只测试：自己写的 13 句；Seed-TTS-Eval 中文 100 句；WSC-Eval 四川话 100 句 | 官方浮点模型与推理代码；第三方量化模型；对比和补量化的脚本自己写 | [M5-TTS 2026](https://arxiv.org/abs/2611.10162) |

注：模型名里的“50M”只算主干，含编码器、解码器、文本嵌入表的全部权重约 0.31B。

## 4 使用

| 名称 | 用在哪里 | 地址 |
|---|---|---|
| LibriSpeech | 声源定位仿真用人声 | [openslr.org/12](https://www.openslr.org/12) |
| pyroomacoustics | 会议室声学仿真 | [github.com/LCAV/pyroomacoustics](https://github.com/LCAV/pyroomacoustics) |
| FN-SSL（IPDnet2 官方代码） | 重写 IPDnet2 并核对数值 | [github.com/Audio-WestlakeU/FN-SSL](https://github.com/Audio-WestlakeU/FN-SSL) |
| PyTorch | 声源定位网络训练 | [pytorch.org](https://pytorch.org) |
| M5-TTS 官方推理代码 | TTS 推理 | [github.com/ASLP-lab/M5-TTS](https://github.com/ASLP-lab/M5-TTS) |
| M5-TTS 官方浮点模型 | TTS 浮点版 | [ASLP-lab/M5-TTS-50M-ONNX](https://huggingface.co/ASLP-lab/M5-TTS-50M-ONNX) |
| M5-TTS 第三方量化模型 | TTS 量化版 | [watertang/M5-TTS-50M-ONNX-iOS-Lite](https://huggingface.co/watertang/M5-TTS-50M-ONNX-iOS-Lite) |
| Seed-TTS-Eval | TTS 普通话测试 | 公开测试集 |
| WSC-Eval | TTS 四川话测试 | 公开测试集 |
| IPDnet2 论文 | 网络结构 | [arXiv 2509.21900](https://arxiv.org/abs/2509.21900) |
| SELDnet 论文（Adavanne 等） | 两人版 CRNN、耳机 xs 的结构参考 | [arXiv 1807.00129](https://arxiv.org/abs/1807.00129) |
| Chakrabarty & Habets 论文 | 两人版 CRNN 的相位差输入参考 | [arXiv 1705.00919](https://arxiv.org/abs/1705.00919) |
| GEVD-MUSIC 论文（Nakamura 等） | 耳机对照方法；xs 的背景相减输入 | [doi.org/10.1109/IROS.2009.5354419](https://doi.org/10.1109/IROS.2009.5354419) |
| 刚性球头部模型论文（Duda & Martens） | 耳机仿真的头部传递函数 | [doi.org/10.1121/1.423886](https://doi.org/10.1121/1.423886) |
| M5-TTS 论文 | TTS 模型 | [arXiv 2611.10162](https://arxiv.org/abs/2611.10162) |
