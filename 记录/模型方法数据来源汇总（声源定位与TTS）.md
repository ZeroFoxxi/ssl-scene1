# 模型、方法、数据、来源汇总

2026-12-24

| 方向 | 模型 | 一句话 |
|---|---|---|
| 声源定位 · 会议中屏 | 两人版 CRNN、IPDnet2 | 6 麦线阵听出新发言人和上一位的方位 |
| 声源定位 · 耳机 HiFocus Bud | 小网络 xs（对照 GEVD-MUSIC） | 唇动给出开口时刻，两耳 4 麦听出目标在 360° 中的方位 |
| 语音合成 · TTS | M5-TTS | 用一段参考录音的声音念文字；比较量化前后效果 |

## 1 声源定位 · 会议中屏（6 麦线阵，孔径 17.5 cm）

| 模型 | 方法 | 数据 | 来源 |
|---|---|---|---|
| 两人版 CRNN（0.29 / 1.10 / 2.16 M） | 各麦相位差 + 能量 → 卷积 + 双向 GRU → 输出新发言人和上一位的方位 | 训练：自写仿真程序生成会议室 6 万个样本（房间声学用 pyroomacoustics，人声 LibriSpeech）；测试：800 个，人声为中文 / 英文 TTS | 自研 |
| IPDnet2（0.39 / 1.26 M） | 先估计直达声相位差，再与各方位模板匹配得到方位 | 同上 | 按论文 arXiv 2509.21900 与官方代码 FN-SSL 重写 |

## 2 声源定位 · 耳机 HiFocus Bud（两耳各 2 麦）

| 模型 | 方法 | 数据 | 来源 |
|---|---|---|---|
| 小网络 xs（0.22 M，选定） | 取唇动开口时刻前后各 0.5 s 的两耳相位差、电平差等 → 卷积 + 双向 GRU → 360° 方位 | 训练：自写仿真程序生成 6 万个样本（头部按刚性球公式计算，混响、噪声为简化近似，人声 LibriSpeech）；测试：4 个场景各 500 个，人声为 LibriSpeech 另外 20 人 | 自研；头部公式出自 Duda & Martens 1998 论文 |
| GEVD-MUSIC（对照） | 用开口前的背景声消掉干扰，再扫描方位 | 不需要训练；测试同上 | 经典方法，自研实现 |

## 3 语音合成 · M5-TTS

| 模型 | 方法 | 数据 | 来源 |
|---|---|---|---|
| M5-TTS（0.31B）；三个版本：官方浮点 1400 MB、第三方量化 628 MB、全部 8 位权重 460 MB | 输入文字和一段参考录音，用录音里的声音念出来。量化：主要权重 8 位、卷积 fp16；第三方没量化的编码器和音频表由我们补上；三个版本用同样的输入对比 | 不训练，只测试：自己写的 13 句；Seed-TTS-Eval 中文 100 句；WSC-Eval 四川话 100 句 | 官方浮点模型与推理代码；第三方量化模型；对比和补量化的脚本自己写 |

注：模型名里的“50M”只算主干，含编码器、解码器、文本嵌入表的全部权重约 0.31B。

## 4 外部资源与许可

| 名称 | 用在哪里 | 许可 | 地址 |
|---|---|---|---|
| LibriSpeech | 声源定位仿真用人声 | CC BY 4.0 | [openslr.org/12](https://www.openslr.org/12) |
| pyroomacoustics | 会议室声学仿真 | MIT | [github.com/LCAV/pyroomacoustics](https://github.com/LCAV/pyroomacoustics) |
| FN-SSL（IPDnet2 官方代码） | 重写 IPDnet2 并核对数值 | MIT | [github.com/Audio-WestlakeU/FN-SSL](https://github.com/Audio-WestlakeU/FN-SSL) |
| IPDnet2 论文 | 网络结构 | — | [arXiv 2509.21900](https://arxiv.org/abs/2509.21900) |
| PyTorch | 声源定位网络训练 | BSD | [pytorch.org](https://pytorch.org) |
| M5-TTS 官方推理代码 | TTS 推理 | 【待确认】 | [github.com/ASLP-lab/M5-TTS](https://github.com/ASLP-lab/M5-TTS) |
| M5-TTS 官方浮点模型 | TTS 浮点版 | Apache-2.0 | [ASLP-lab/M5-TTS-50M-ONNX](https://huggingface.co/ASLP-lab/M5-TTS-50M-ONNX) |
| M5-TTS 第三方量化模型 | TTS 量化版 | Apache-2.0 | [watertang/M5-TTS-50M-ONNX-iOS-Lite](https://huggingface.co/watertang/M5-TTS-50M-ONNX-iOS-Lite) |
| Seed-TTS-Eval | TTS 普通话测试 | 【待确认】 | 公开测试集 |
| WSC-Eval | TTS 四川话测试 | Apache-2.0 | 公开测试集 |

正式使用前，上述开源许可需走公司开源合规流程确认【待确认】。
