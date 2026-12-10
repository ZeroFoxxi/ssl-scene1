# 语音大模型调研（yuxin，PPT 6 页，正文提取）

> 只保留正文文字与表格；图片 OCR 噪声已去掉。原 PPT 为团队内部资料。

目录：语音模型的发展历程；模型分类；经典模型架构；小参数量的语音大模型。

## 一、语音模型的发展历程

| 阶段 | 主题 | 代表模型（参数量）与一句话 |
|---|---|---|
| 2016–2018 | 深度学习语音奠基，两段式 TTS 成型 | Vocoder：WaveNet 25M（扩张因果卷积自回归逐采样点生成；不足：推理极慢）。Acoustic Model：Tacotron 2 28M（LSTM + 注意力自回归逐帧生成 Mel；不足：慢、两阶段误差累积） |
| 2019–2021 | 工业化落地，并行 / 端到端轻量化普及 | Acoustic Model：FastSpeech 27M（首个非自回归；时长预测 + 长度调节器并行生成 Mel；不足：需教师模型、韵律偏弱）。Vocoder：HiFi-GAN 14M（非自回归前馈 CNN 一次生成整段波形；MPD + MSD 双判别器；不足：依赖上游频谱）。End-to-End：VITS 30M（VAE + GAN 端到端，文本直出波形；不足：原生缺情感控制） |
| 2022–2023 | 离散 Codec 和 Flow Matching 路线兴起 | Codec LLM：VALL-E 353M（离散音频编码 + Transformer 自回归，上下文学习零样本克隆；不足：全程自回归极慢）。Acoustic Model：Voicebox 330M（流匹配 + 掩码填充，非自回归，速度为 VALL-E 的 20 倍）。Vocoder：Vocos 13.5M（频域 iSTFT 一步生成完整波形，速度是 HiFi-GAN 十几倍） |
| 2024–2025 | 轻量级 TTS + 多模态语音大模型双主线 | Codec Acoustic Model：CosyVoice2 500M（Qwen2.5-0.5B 改造，S3 语义 token + 流匹配；AR 生成 token、NAR 并行生成 Mel；零样本克隆、情感控制）。Acoustic Model：F5-TTS 336M（DiT + 流匹配，非自回归）。Multimodal LLM：Qwen2.5-Omni 3B/7B（图文音视频，原生语音输入 + 全双工流式语音输出；不足：小语种、方言弱于专用语音模型）。Audio LLM：Step-Audio-Chat 130B（双码本音频 token 单主干，语音直出语音；不足：显存门槛极高） |

## 二、模型分类

### 连续型：文本 → Acoustic Model → Mel → Vocoder → 波形（一体化端到端联合训练：VITS）

- 优势：无量化失真，人声细节更好；声学模型并行生成，推理更快；架构简单，训练部署轻量化。
- 劣势：无原生克隆，需额外说话人编码器；浮点特征无法融合 LLM，无法双向对话；只能调语速音调，无法精细控制情绪。

| 声学模型 | 生成方式 | 核心路线 | 推理速度 |
|---|---|---|---|
| Tacotron2 | 自回归 RNN | Seq2Seq + 注意力 | 极慢 |
| FastSpeech2 | 全并行 Transformer | 显式时长 / 音高建模 | 极快 |
| F5-TTS | 并行 Flow Matching DiT | 极简无对齐架构 | 快 |
| Voicebox | 并行 Flow Matching | 多任务上下文填充 | 中等 |

| 声码器 | 生成方式 | 核心路线 | 推理速度 |
|---|---|---|---|
| WaveNet | 自回归逐点生成波形 | 扩张因果卷积 | 极慢 |
| HiFi-GAN | 并行一次性输出波形 | GAN，多周期 + 多尺度双判别器 | 极快 |
| Vocos | 先并行生成 Mel，再通过 iSTFT | 频域流匹配 + iSTFT | 中等 |
| BigVGAN | 并行一次性输出波形 | GAN + Snake 周期激活 + 抗混叠 | 极快 |

### 离散型：①文本 ②参考音频 → Codec LLM → 离散语音 Token 序列 → EnCodec → 波形；或 → Flow Matching Acoustic Model → Mel → Vocoder → 波形

- 优势：原生零样本音色克隆；语音文本统一 token，适配大模型实时对话；文字控制情绪口音，音色情绪解耦；支持续写、局部修复、跨语言音色统一。
- 劣势：量化损失细节，人声质感较弱；LLM 自回归生成，长句推理慢；多模块串联，训练部署调参复杂。

| 模型 | 生成方式 | 核心路线 | 推理速度 |
|---|---|---|---|
| VALL-E | 自回归生成 Codec 语音 token，EnCodec 解码波形 | 初代纯 Codec LLM；文本 + 参考音频转离散 token，GPT 自回归预测语音码 | 慢 |
| CosyVoice | LLM 自回归生成离散 token，流匹配转连续 Mel，外接 HiFi-GAN 输出波形 | 混合 Codec LLM；LLM 负责克隆 / 情感指令，Flow 连续声学提升音质，流式并行 | 中等 |

## 三、经典模型架构（图）

- 连续型：FastSpeech 2（Acoustic Model；Variance Adaptor 内含 Duration / Pitch / Energy Predictor，均为 Conv1D + ReLU + LN + Dropout + Linear；Waveform decoder 含 Transposed Conv1D、门控激活）、VITS（End-to-End；Posterior Encoder、Flow、Monotonic Alignment Search、Stochastic Duration Predictor）、HiFi-GAN（Vocoder；ConvTranspose 上采样 + MRF 多感受野 ResBlock + Leaky ReLU）、Vocos（Vocoder；ConvNeXt Block：7×1 depthwise Conv + 1×1 pointwise Conv，输出幅度 exp 与相位，iSTFT）。
- 离散型：VALL-E（Codec LLM；Phoneme Conversion + Audio Codec Encoder/Decoder，3 秒注册录音）、CosyVoice2（Codec LLM + Flow Matching；监督语音 tokenizer（FSQ）、Text-Speech LM、Chunk-aware Flow Matching：Lookahead PreConv size=4 + Causal Conv-Transformer UNet）。

## 四、小参数量的语音大模型

| 模型 | 参数量 | 技术路线 | 核心优势 | 语言 | 自然语言情感控制 | 本地部署测试效果 |
|---|---|---|---|---|---|---|
| CosyVoice3 | 0.5B | 基于 Qwen2.5-0.5B 改造，离散 Codec 自回归生成 + 连续 Flow 并行解码混合架构 | 通用流式 TTS、实时配音 | 9 种语言 + 18 种中国方言 | 支持 | （空） |
| VoxCPM2 | 2B | MiniCPM-4 LLM 主干 + 语义韵律 LM + 有限标量量化 + 残差声学 LM + LocDiT 局部扩散 + AudioVAE V2 | 连续音频表征、高自然度 | 30 种语言 + 9 种中国方言 | 支持 | （空） |
| F5-TTS | 0.3B | DiT + 流匹配，非自回归 | 结构极简、推理快、无量化失真 | 中英 | ❌ | （空） |
| X-Voice | 0.4B | F5-TTS 改造 + IPA 统一音素 + 两阶段无 transcript 训练 + 双层级语言 ID 注入 + 解耦 CFG 调度 | 多语言跨语言泛化 | 30 种语言 | ❌ | （空） |
