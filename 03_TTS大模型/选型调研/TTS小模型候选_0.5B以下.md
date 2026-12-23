# TTS 小模型候选：0.5B 以下、24 kHz 单声道

> 要求（mentor 2026-12-17）：MOSS-TTS-Nano 效果差、48 kHz 双声道太大、不好定点化，留作备选（优点是没有新算子）；另找 2–3 个效果接近 Qwen3-TTS（“和千问效果差不多”）的模型，效果对照用 Qwen3-TTS-12Hz-0.6B；mentor 说的“LLM qwen0.6b”指对话 LLM（Qwen3-0.6B），与 TTS 是两个部分（用户 12-21 更正）。条件：大小 0.3B 以内，最多不超过 0.5B；输出 ≤ 24 kHz、单声道；新算子尽量少；论文只报可训练参数，冻结部分不算，大小要按实际算。
>
> 标注：**事实** = 论文、源码、模型卡或 Hugging Face 权重（参数数取自 safetensors 元数据，或文件字节数 ÷ 每参数字节数）；**估算** = 按源码配置换算；**判断** = 我们的结论。

## 0. 结论

**推荐 3 个，都是 24 kHz 单声道、相对已交三模型 0 个新算子：M5-TTS（0.26B，克隆 / 预设两种都有）、Libra-TTS（0.42B，效果最好，只有预设音色）、Hojo-TTS-Light V2（0.18 / 0.25B，克隆音色较像且在 0.3B 内）。首选 M5：克隆、固定音色两种情况都覆盖，试听难句读对；Hojo V2 最小但试听有明显机械噪声（12-21 人耳复听后改结论，见 §3）。**

| 推荐 | 实际大小 | 中文 CER | 音色 | flow | 新算子 | 理由（判断） |
|---|---|---|---|---|---|---|
| **M5-TTS**（西工大 ASLP） | 预设 0.26B；克隆 0.26 / 0.32B | 预设 1.26%；克隆 1.37% | 预设 + 克隆（两个权重，同结构同大小） | 无 | **0**（结构 = 缩小版 Qwen3-TTS） | 唯一同时满足 0.3B 以内、0 新算子、两种模式都有的；克隆音色相似度偏低（0.647） |
| **Libra-TTS**（个人开源） | 0.42B | 0.98%（MiniMax 测试集；同表 Qwen3-TTS-0.6B 1.15%） | 只有 8 个预设音色 | 无 | **0**（由 Qwen3-TTS-1.7B 低秩分解蒸馏，codec 同 Qwen3-TTS） | 效果最接近 Qwen3-TTS；有带状态的流式 codec 解码；超 0.3B 但在 0.5B 内；数字为作者自测 |
| **Hojo-TTS-Light V2**（HojoAI） | 0.18 / 0.25B | 1.13%（SIM 0.725） | 克隆 | 有：DiT 头 1 步 | **0**（Snake = SnakeBeta 取 β = α） | 全部组件在 0.3B 内、最小；试听有明显机械噪声；12-13 刚发布，未见第三方复测 |

**按是否需要克隆新音色，分两种情况（mentor 定）：**

| 情况 | 首选 | 第二 | 备选 | 说明（判断） |
|---|---|---|---|---|
| **A. 需要克隆**（给一段参考音就换音色，同 Qwen3-TTS Base 的用法） | M5-TTS VoiceClone（0.32B，CER 1.37%，SIM 0.647） | Hojo-TTS-Light V2（0.25B，CER 1.13%，SIM 0.725；有机械噪声） | CuteTTS-distill（0.39B，SIM 0.756） | 要带参考音编码器 / 说话人编码器上板，大小按“全部组件”算 |
| **B. 固定音色就够**（全双工对话常用一个固定音色） | M5-TTS CustomVoice（0.26B，CER 1.26%） | Libra-TTS（0.42B，CER 0.98%，效果最好但超 0.3B） | Hojo-TTS-Light-40M-V2（0.08B，CER 1.78%） | 参考音编码器不用上板；M5、Libra 与 Qwen3-TTS 同结构、同 codec，替换最省事 |

- 两种情况下 M5-TTS 都是首选（两个权重同结构、同大小），可以先用它跑通流程。
- 改结论（12-21 人耳复听）：上一版克隆首选是 Hojo V2，依据是自动识别“第 6 句 M5 有吞字 / 重复”。复听确认那是识别误报，M5 两版都读对；Hojo V2 则有明显机械噪声。

- **大小口径**：“A / B”= 合成部分 / 全部组件。合成部分是每句都要跑的；全部组件再加只在注册新音色时跑一次的参考音编码器、说话人编码器。只用预设音色时，这部分不用上板。
- **备选**：
  - CuteTTS-distill（0.28 / 0.39B，SIM 0.756 为候选中最高）：和 Hojo V2 同一套代码，组件更大，已有第三方把整个模型放上 AX650 NPU。
  - ZipVoice-Distill（0.14B，CER 1.39%）：能克隆的模型里最小，但有 6 个新算子，而且整句生成，不能边生成边播。
  - Hojo-TTS-Light-40M-V2（0.08B，CER 1.78%）：最小的预设音色方案。
- **与上一版的差别**：
  - 改用 Hugging Face 权重定大小。CuteTTS 的说话人编码器实际 26.2M（上一版估 10M），全部组件 0.39B。
  - Hojo V2 的 VAE 是缩小版（65.6M，上一版按 CuteTTS 的 127.9M 算）。发布包虽带 Patch 编码器（31.0M），但推理源码走“No LocEnc”路径（model/tts/core/modeling.py，运行日志同），CPU ONNX 包里也没有它，不计入：合成 0.18B、全部组件 0.25B（12-21 按源码核对后从 0.21 / 0.28B 改）。
  - Hojo V2 发布的是 1 步蒸馏版，CER 1.13%。
  - Snake 能直接用表里已有的 SnakeBeta 实现，不再算新算子。
  - 首选因此从 CuteTTS 改为 Hojo V2，并新增预设音色一类。

## 1. 筛选

硬条件：总参数 ≤ 0.5B；输出 ≤ 24 kHz 单声道；支持中文；许可证可商用。按是否能克隆新音色分两类（mentor 未要求克隆，是否需要【待确认】）。

| 类别 | 通过的模型 |
|---|---|
| 能克隆新音色 | CuteTTS-distill、Hojo-TTS-Light V2、M5-TTS（VoiceClone）、ZipVoice / ZipVoice-Distill |
| 只有预设音色 | Libra-TTS、M5-TTS（CustomVoice）、Hojo-TTS-Light-40M-V2、Kokoro-82M-v1.1-zh |

排除（另有 12-10 已因非商用排除的 Spark-TTS、Fish-Speech）：

| 排除的模型 | 卡在哪条 | 具体（事实） |
|---|---|---|
| Qwen3-TTS-12Hz-0.6B | 大小 | 标称 0.6B，权重 0.91B + codec 0.17B = 1.09B（含 0.31B 文本嵌入表） |
| CosyVoice3-0.5B | 大小 | 实际约 0.86B（LLM 0.51B + flow DiT 0.33B + HiFT 0.02B） |
| CosyVoice-300M-SFT | 采样率 / 效果 | 22.05 kHz；LLM + flow + HiFT 约 0.44B；第一代 CosyVoice 零样本中文 CER 3.63% |
| MOSS-TTS-Nano | 采样率 / 效果 | 48 kHz 双声道；中文 CER 3.13%、SIM 0.64（mentor 12-17：留作备选） |
| F5-TTS | 许可证 | 336M + Vocos 13.5M，约 0.35B，大小本身合格；但官方权重为 CC-BY-NC（非商用）。效果（中文 CER 1.56% / SIM 0.760）与 ZipVoice 同一档，而 ZipVoice 更小、同属“纯 flow”路线 |
| LeanTTS | 效果 | 18.9M（ZipVoice 剪枝蒸馏 + MeanFlow 4 步，团队 12-02 调研过），最小；但中文 CER 2.02%、SIM 0.623，音色相似度明显低于候选，达不到“接近 Qwen3-TTS”；权重是否开源【待确认】。作为 ZipVoice 路线压缩到极限的参照 |
| Audio8-TTS-0.1B | 许可证 / 算子 | 主模型 170M + codec；年营收 ≥ 200 万美元须另签商用许可；主干是 Falcon-H1（含 Mamba2 状态空间层，新算子） |
| Ming-3.0-tts-0.5B | 采样率 / 大小 | 44.1 kHz；完整包约 1.48B |
| ZONOS3-Mini | 采样率 / 大小 | 44.1 kHz；0.8–0.886B |
| VoxCPM2 | 大小 / 采样率 | 2B；48 kHz |
| dots.tts | 大小 | 2B |
| PilotTTS | 大小 | 仅 flow DiT 就 0.3B，再加 AR LM |
| Pocket TTS | 语言 | 不支持中文 |

## 2. 大小：标称 vs 实际

**论文和模型名只报主干：冻结的 codec / VAE、说话人编码器、文本嵌入表都不算。按 Hugging Face 权重算，M5 标称 50M，实际 0.26B（预设）/ 0.32B（克隆）；Libra 标称 0.3B，加 codec 解码器是 0.42B；Qwen3-TTS 标称 0.6B，实际 1.09B。**

![各模型参数构成](图/小模型_参数构成.png)

| 模型 | 主干 / 声学模型 | flow | 波形解码器 | 参考音 / 说话人编码 | 合成 / 全部 | 依据（事实） |
|---|---|---|---|---|---|---|
| M5-TTS | 149.9M（主干 8 层 + 局部 5 层 + 文本 / 码本嵌入 + 码本头） | 无 | Qwen3-TTS codec 解码器 114.3M | codec 编码器 56.2M（仅克隆） | 0.26 / 0.32B | M5 两个权重的 safetensors 元数据均为 149.85M；codec 170.6M（元数据），其中解码器 114M（Libra 模型卡） |
| Libra-TTS | 307.1M（talker 14 层低秩 + 残差码本预测 5 层） | 无 | Qwen3-TTS codec 解码器 114.3M | 无 | 0.42B | safetensors 元数据；模型卡 |
| Hojo-TTS-Light V2 | LM 86.8M + 适配层 vae_to_lm 0.07M（发布包另带 Patch 编码器 31.0M，推理不用） | DiT 73.6M | VAE 解码器 23.0M（1088 通道） | VAE 编码器 42.6M（92 通道）+ 说话人编码器 26.2M | 0.18 / 0.25B | 发布包 export_meta.json；推理源码 “No LocEnc” 路径；VAE 按配置逐层累加 = 65.6M，与 fp32 文件 262.4 MB 一致；说话人编码器按 fp32 文件 104.8 MB |
| CuteTTS-distill | LM 126.9M + Patch 编码器 31.0M | DiT 73.6M | VAE 解码器 45.8M（1536 通道） | VAE 编码器 82.1M + 说话人编码器 26.2M | 0.28 / 0.39B | 论文表 8、9；VAE 127.9M 与 fp32 文件 511.6 MB 一致；说话人编码器同上 |
| ZipVoice-Distill | 文本编码器 + flow 解码器 122.8M | （含在左列） | Vocos 13.5M | 无（直接用参考音 mel） | 0.14B | fp32 权重 491.2 MB；与原版大小相同，只是步数少 |
| Hojo-TTS-Light-40M-V2 | LM 31.3M + 细码本局部模型 13.3M | 无 | codec 解码器 30.9M | 无 | 0.08B | 模型卡参数表 |
| Kokoro-82M-v1.1-zh | 81.8M（文本编码 + 时长 / 韵律预测 + iSTFTNet 声码器） | 无 | （含在左列） | 无 | 0.08B | fp32 权重 327.2 MB |

## 3. 效果

**能克隆的候选中文 CER 1.13–1.47%、SIM 0.65–0.76，与 CosyVoice3-0.5B 同一档；预设音色的 Libra 中文 0.98%，同一测试中略好于 Qwen3-TTS-0.6B（1.15%）；MOSS-TTS-Nano 明显落后（3.13% / 0.64）。**

![中文 CER 与 SIM（零样本克隆）](图/小模型_效果.png)

预设音色模型（测试集、评测方各不相同，只能各自看，不与上图的克隆数字比）：

| 模型 | 测试集 | 中文 CER | 来源 |
|---|---|---|---|
| Libra-TTS | MiniMax 多语言测试集 | **0.98%** | Libra 模型卡；同表 Qwen3-TTS-0.6B 1.15%、1.7B 0.75% |
| M5-TTS（CustomVoice） | Seed-TTS-eval 中文 / MiniMax | 1.26% / 1.16% | M5-TTS README |
| Kokoro（中文音色） | Seed-TTS-eval 中文 / MiniMax | 1.40% / 1.03% | M5-TTS README（测的是 v1.0 的音色 zf_xiaobei，v1.1-zh 未见测试） |
| Hojo-TTS-Light-40M | Seed-TTS-eval 中文 | 1.78% | M5-TTS README（未注明 V1 / V2） |

- 预设音色的 CER 普遍比克隆低，因为不用模仿一段陌生的参考音；不能拿来说预设模型“更好”。
- 所有数字都是公开测试集上的客观指标，不等于听感，所以另做了统一试听（下节）。
- Libra 的数字是作者自测，没找到第三方复测。

**统一试听（实测，12-21，页面见 `选型页/index.html`）：同 8 句中文（5 句日常 + 多音字、绕口令、长指令各 1 句），克隆类共用一段公开参考音（Audio8_TTS 仓库样例，Apache-2.0）。日常句全部读对；第 6 句“银行行长……”人耳复听：CuteTTS 把“行长”读成 xíng zhǎng，Libra 把“重视”读成 chóng shì；自动识别对 M5 两版、Hojo-40M 报的吞字 / 重复是误报，它们都读对。音质上 Hojo V2 有明显机械噪声。**

| | Qwen3 对照 | Hojo V2 | M5 克隆 | CuteTTS | ZipVoice | M5 预设 | Libra | Hojo-40M |
|---|---|---|---|---|---|---|---|---|
| 第 6 句人耳复听 | 读对 | 读对，有机械噪声 | 读对 | “行长”读成 xíng | 读对 | 读对 | “重视”读成 chóng | 读对 |
| 自动识别错字（共 203 字，含误报） | 0 | 0 | 2 | 2 | 0 | 4 | 0 | 4 |
| 音色相似度 | 0.900 | 0.925 | 0.915 | 0.914 | 0.919 | — | — | — |

- 设置：CPU fp32，官方推理代码和默认参数（Hojo V2 1 步、CuteTTS 4 步、ZipVoice 4 步）；M5 用 SDPA 代替官方的 flash-attn；文本已写成汉字，关闭正规化；每句生成 1 次、不挑选；统一 24 kHz 单声道、-20 LUFS。8 个模型原生输出都是 24 kHz 单声道。
- 错字：Paraformer-zh 识别后逐字比对，同音字不算错；多音字读音（行长、长远、重视）自动识别判断不了，已人耳复听（见上表）。
- 相似度：WavLM-base-plus-sv 余弦，整体偏高、差距很小，只说明都克隆到了参考音色，排序仍以论文 SIM 为准。
- ZipVoice 按参考音语速估时长，这段参考音偏慢（约 3 字 / 秒），生成的句子比其他模型平均长约 35%。
- 脚本：`code/tts_llm/listening_test/`；结果：`选型页/客观测评.json`。

## 4. 推理流程与 flow（逐层图）

图例：绿框 = 模块；浅紫框 = flow（流匹配，多步迭代）；灰框 = 一层算子；黄标签 = 输出维度；橙框 = 重复结构；自下而上执行。维度取自论文配置表与推理源码，只画推理。

### 4.1 M5-TTS（0 新算子，克隆 / 预设两种）

**M5-TTS 就是缩小版 Qwen3-TTS：两级自回归（主干 + 局部 MTP），codec 就是 Qwen3-TTS 的 12Hz tokenizer。LM 缩到 512 维、8 + 5 层，没有 flow。**

![M5-TTS 推理流程](图/workflow_M5-TTS.png)

- **数据流（事实）**：codec 每秒 12.5 帧，每帧 16 个码本。主干每帧走 1 步，输出第 1 个码本；局部 MTP 在帧内依次生成其余 15 个码本。codec 解码器因果流式还原 24 kHz 波形。
- **结构（事实）**：
  - 主干：Llama 结构，8 层，512 维，8 / 2 头，FFN 2048。
  - 局部 MTP：5 层，结构同主干。
  - 文本分词用 Llama 3 分词器（128,000 个基础词 + 1,992 个新增 token），文本嵌入表 129,992 × 512 = 66.6M（权重文件头核对）。
- **两种模式（事实）**：
  - VoiceClone 权重：输入参考音 + 参考文本，需要 codec 编码器。
  - CustomVoice 权重：只输入说话人 ID，不需要参考音。
  - 两者参数数相同（149.85M），要分别加载。
- **与 Qwen3-TTS 的差别（事实）**：
  - 主干用普通 RoPE，没有 mRoPE，也没有 Q / K 归一化。
  - codec 相同：训练用的 token 由 Qwen3-TTS-Tokenizer-12Hz 编码（16 码本，12.5 Hz）；推理用仓库内的 Qwen3TTSTokenizer 代码，权重从 ASLP-lab/M5-TTS-Audio-Tokenizer 加载。
- **部署（事实）**：官方 ONNX 在 Xeon 4 核上首包 225 ms、RTF 0.653；有 Android ONNX 示例；Hugging Face 上有第三方 AXERA NPU 移植（AXERA-TECH/M5-TTS.AXERA，细节未核）。
- **许可证（事实）**：两个权重都是 Apache-2.0。
- **短板**：克隆时 SIM 0.647，明显低于 Hojo V2（0.725）和 CuteTTS（0.756）。

### 4.2 Libra-TTS（效果最好，只有预设音色）

**Libra-TTS 由 Qwen3-TTS-1.7B 蒸馏而来：结构仍是 Qwen3-TTS 的 talker + 残差码本预测 + 12Hz codec，只是把线性层低秩分解（一个 Linear 拆成两个小 Linear）。没有 flow，没有新算子。**

- **结构（事实，config.json 与推理源码）**：
  - talker：14 层，2048 维，16 / 8 头（head_dim 128），FFN 6144，线性层低秩分解。
  - 残差码本预测：5 层，1024 维，FFN 3072。
  - 16 码本，12.5 Hz；codec 解码器即 Qwen3-TTS 12Hz 解码器（114M，含 SnakeBeta、因果卷积、转置卷积）。
  - 逐层画法同已交算子分析中的 Qwen3-TTS 图，不另画。
- **音色与语言（事实）**：8 个预设音色，16 种语言（含中文），12 种说话风格；不支持克隆。
- **流式（事实）**：推理库的 codec 解码器保留卷积历史和注意力 KV（最近 71 帧），分块解码与整句解码结果一致。这正是 12-16 内存估算里提到的“带状态的流式卷积”（Qwen3-TTS 开源代码没有）。
- **部署（事实）**：有 ONNX（CPU 上 2.4 倍实时）、MLX、CUDA 三种后端；Hugging Face 上有第三方 INT8 ONNX、RK3588 移植（细节未核）。
- **风险（判断）**：
  - 个人开源，效果数字为作者自测。
  - talker 2048 维，每步计算量比 M5 大得多，上板速度要实测。
  - 大小 0.42B 超出 0.3B。

### 4.3 Hojo-TTS-Light V2 / CuteTTS-distill（克隆，带 flow）

**两者是同一套代码：7 层 Qwen3 结构的 LM + 4 层 DiT flow 头 + 因果卷积 VAE。CuteTTS 另有 2 层 Patch 编码器，LM 每 160 ms（2 帧）走 1 步、flow 头每步迭代 4 次；Hojo V2 不用 Patch 编码器，LM 每 80 ms（1 帧）走 1 步、flow 头 1 次。VAE 还原 24 kHz 波形。下图按 CuteTTS 画，Hojo V2 的差别列在图后。**

![CuteTTS-distill 推理流程](图/workflow_CuteTTS-distill.png)

- **数据流（事实）**：
  - VAE 把 24 kHz 波形压成 64 维、12.5 Hz 的 latent，每 2 帧拼成 1 个 patch，所以 LM 每秒走 6.25 步。
  - LM 输出的隐状态作为条件，DiT 头用流匹配生成下一个 patch 的 2 帧 latent；这 2 帧再经 Patch 编码器送回 LM。
  - VAE 解码器每帧上采样 1920 倍（16 × 8 × 5 × 3）得到波形。
- **CuteTTS-distill 结构（事实）**：
  - Patch 编码器：2 层，1024 维，GQA 16 / 2 头，FFN 4096。
  - LM：7 层，1024 维，16 / 8 头，FFN 3072。
  - DiT 头：4 层，1024 维，16 / 2 头，FFN 4096，按说话人做 AdaLN-Zero 调制。
  - VAE：DAC 式因果卷积。编码器 128 通道，步长 3 / 5 / 8 / 16；解码器 1536 通道，步长 16 / 8 / 5 / 3（转置卷积核长 = 2 × 步长、深度卷积、Snake、Tanh）。
  - 说话人编码器：ECAPA 结构，1152 通道，输出 256 维。
- **Hojo V2 的差别（事实，发布包配置）**：
  - LM：7 层，FFN 1536，16 / 4 头（从 Qwen3-0.6B 剪枝）。
  - VAE：编码器 92 通道，解码器 1088 通道。
  - flow 默认 1 步（引导强度 2.0 作为输入嵌入，不跑两路 CFG）。
  - 不用 Patch 编码器（推理源码 “raw Hojo path: AudioVAE(64-d @12.5Hz) → vae_to_lm + LN → LM → DiT(patch_size=1)”）：每帧 latent 经一个线性层直接送回 LM，DiT 每步只生成 1 帧，LM 每秒 12.5 步。
  - DiT、说话人编码器与 CuteTTS 相同。
- **flow 步数（事实）**：
  - Hojo V2：1 步。
  - CuteTTS-distill：4 步，单路。
  - CuteTTS 基础版：10 步 × 2 路 CFG。
- **部署（事实）**：
  - CuteTTS：第三方（AXERA-TECH/CuteTTS.AXERA）把 9 个子图全部放到 AX650 NPU（U16 激活 / S8 权重），流式首包 0.48 s，RTF 0.47–0.63。
  - Hojo V2：官方 ONNX 在 Xeon CPU 上首包 105 ms、RTF 0.71；Hugging Face 上也有第三方 AXERA 移植（细节未核）。

### 4.4 ZipVoice-Distill（备选：能克隆里最小）

**ZipVoice 整句非自回归：文本编码一次，flow 解码器整句迭代（原版 16 步，Distill 4 步），Vocos 出波形。0.14B 最小，但要等整句生成完才能播，Zipformer 带来 6 个新算子。**

![ZipVoice 推理流程](图/workflow_ZipVoice.png)

- **数据流（事实）**：
  1. 文本编码器把文本 token 按语速平均展开到 mel 帧数。
  2. flow 解码器把“噪声 + 文本条件 + 参考音 mel”一起迭代，得到 100 维 mel（24 kHz，帧移 256，93.75 帧 / 秒）。
  3. Vocos 用 iSTFT 还原波形。
- **结构（事实）**：
  - 文本编码器：Zipformer，4 层，192 维。
  - flow 解码器：Zipformer，5 段，时间降采样 1 / 2 / 4 / 2 / 1，每段 2 / 2 / 4 / 4 / 4 层，512 维，FFN 1536，4 头，深度卷积核 31 / 15 / 7。
  - Vocos：8 层 ConvNeXt，512 维，iSTFT 1024 / 256。
- **原版 vs Distill（事实，论文表 I、II）**：
  - 两者大小相同（都约 0.136B），区别只在步数。
  - 中文 CER / SIM：原版 16 步 1.40% / 0.751，Distill 4 步 1.39% / 0.748，几乎一样。
  - CPU RTF：原版 9.55，Distill 1.22，计算量约为原版的 1/4。
  - **判断**：上板用 Distill。
- **短板（判断）**：整句一次生成，不能边生成边播；用于全双工交互要按句切分，首包延迟随句长增加。

### 4.5 最小的预设音色方案（0.08B，参照）

**两个 Hojo 是同一家公司的两条产品线，名字容易混：**

| | Hojo-TTS-Light V2 | Hojo-TTS-Light-40M-V2 |
|---|---|---|
| 发布 | 2026-12，有技术报告 | 2026-08（40M 模型的第二版，加了细码本局部模型） |
| 路线 | 连续 latent：LM + DiT flow + VAE | 离散 token：LM + 细码本局部模型 + codec（与 M5、Qwen3-TTS 同类） |
| 音色 | 零样本克隆 | 15 个预设音色（中文 4 个），不能克隆 |
| 大小 | 0.18 / 0.25B | 0.08B |
| 中文 CER | 1.13% | 1.78% |
| 流式 | 支持 | 路线图中“待支持” |


- **Hojo-TTS-Light-40M-V2（事实）**：
  - 结构：Qwen3 结构 LM（10 层，512 维，4 / 1 头）+ 细码本局部模型 + X-Codec-2.0 式 codec 解码器（输出频谱，iSTFT 还原）。
  - token 率 50 Hz；中文 4 个预设音色；支持用 `<zh_tian1>` 这样的拼音标记纠正读音。
  - codec 解码器内部算子没拿到源码【待确认】。
- **Kokoro-82M-v1.1-zh（事实）**：
  - 结构：StyleTTS 2 / iSTFTNet，ALBERT 文本编码 + 双向 LSTM 时长 / 韵律预测 + AdaIN 声码器。
  - 100 个中文说话人；整句非自回归，不能流式。
  - 相对三模型新增 3 个算子：LSTM、InstanceNorm（AdaIN）、按预测时长展开。

## 5. 算子：相对已分析的三模型

**推荐的 3 个（M5、Libra、Hojo V2）和备选 CuteTTS 都不加新算子；ZipVoice 新增 6 个，Kokoro 新增 3 个。**

| 模块 | M5-TTS / Libra-TTS | Hojo V2 / CuteTTS | ZipVoice-Distill | Kokoro |
|---|---|---|---|---|
| LM / 主干 | Qwen3-TTS 同款：Embedding、RMSNorm、GQA 注意力、RoPE、SwiGLU、Linear（Libra 的低秩 = 两个 Linear） | Qwen3：同左，加 Q / K RMSNorm | 无 LM | ALBERT（LayerNorm、GELU、注意力）+ **双向 LSTM** |
| flow | 无 | DiT：AdaLN-Zero、正弦时间嵌入、Euler 更新（同 CosyVoice3 flow） | Zipformer：**BiasNorm、SwooshL / SwooshR、NonlinAttention、相对位置注意力、时间降 / 升采样、Bypass**；Euler 更新 | 无 |
| 波形解码 | Qwen3-TTS codec 解码器（SnakeBeta、因果卷积、转置卷积、注意力） | 因果卷积、转置卷积、深度卷积、Snake、Tanh | Vocos：ConvNeXt、iSTFT | **AdaIN（InstanceNorm）**、Snake、谐波源 SineGen、iSTFT（同 CosyVoice3 HiFT） |
| 参考音 | M5 克隆：codec 编码器；Libra：无 | VAE 编码器 + ECAPA 说话人编码器（与 CosyVoice3 的 CAM++ 同类） | 参考音 mel | 无 |
| 其他 | — | — | 按语速平均展开文本 | **按预测时长展开** |
| **新增个数** | **0** | **0** | **6** | **3** |

- 加粗的是新算子。
- Snake（x + sin²(αx)/α）就是 SnakeBeta（x + sin²(αx)/β）取 β = α，能用已有的 SnakeBeta 实现，不算新算子。
- 芯片能否支持，要等国内同事的目标芯片算子清单再逐项对照【待确认】。
- ZipVoice 的 6 个：
  - **BiasNorm**：x / RMS(x − b) · exp(γ)（b、γ 可学习），替代 LayerNorm。
  - **SwooshL / SwooshR**：SwooshL = log(1 + eˣ⁻⁴) − 0.08x − 0.035，SwooshR = log(1 + eˣ⁻¹) − 0.08x − 0.313261687，替代 Swish。
  - **NonlinAttention**：用注意力权重对 tanh 门控后的特征加权。
  - **相对位置注意力**：Zipformer 版，位置编码另算一路分数。
  - **时间降 / 升采样**：softmax 加权平均降采样，重复升采样。
  - **Bypass**：可学习的逐通道残差插值。

## 6. 与 MOSS-TTS-Nano（备选）的关系

**M5-TTS 和 MOSS-TTS-Nano 是同一类模型：小 LM + 两级自回归（帧间主干 + 帧内局部）+ 离散 codec，都没有 flow、都没有新算子。M5 正好改掉了 mentor 指出的 MOSS 的问题：输出 24 kHz 单声道，中文错误率从 3.62% 降到 1.37%，LM 参数只有一半。**

| 对比项 | MOSS-TTS-Nano | M5-TTS | 依据 |
|---|---|---|---|
| 结构 | 全局 12 层 + 局部 1 层，自回归 | 主干 8 层 + 局部 MTP 5 层，自回归 | 两者源码 |
| LM 参数（不含 codec） | 约 100M | 50M | M5 README 评测表 |
| codec / 输出 | MOSS 自有 tokenizer，48 kHz 双声道 | Qwen3-TTS 12Hz tokenizer，24 kHz 单声道（与 Qwen3-TTS 相同） | 模型卡 |
| 新算子 | 0 | 0 | 相对已交三模型 |
| Seed 中文 CER / SIM | 3.62% / 0.64 | **1.37%** / 0.65 | M5 README（同一评测流程） |
| Seed 英文 WER / SIM | 4.50% / 0.50 | **2.91%** / 0.53 | 同上 |
| Seed 难句 CER / SIM | **15.77%** / **0.63** | 17.48% / 0.59 | 同上：难句 MOSS 更好 |
| MiniMax 中文 CER / SIM | **1.80%** / **0.73** | 2.05% / 0.71 | 同上：这一项 MOSS 略好 |
| 自然度偏好（M5 团队内部模型 VoiceJudge） | — | 84.89% / 86.50% 的对比中 M5 更自然 | M5 技术报告 |
| CPU 流式 | — | Xeon 4 核首包 225 ms，RTF 0.653 | M5 技术报告 |

- **事实**：M5 论文和 README 本身就拿 MOSS-TTS-Nano 作主要对比对象；作者也写明中文难句仍是 M5 的短板。
- **判断**：
  - 对我们最有针对性：mentor 对 MOSS 的三点意见，M5 改了两点（采样率 / 声道、效果），保留了 MOSS 的优点（没有新算子）。
  - 量化 / 定点化效果两者都没有公开数据，要自己测。Hugging Face 上已有第三方 AXERA NPU 移植（AXERA-TECH/M5-TTS.AXERA），说明量化上板至少跑得通，细节未核。
  - 官网 demo 是作者挑选的样例（页面上注明“精选听力示例，并非客观的基准”），听感要用我们自己的句子试。

## 7. 待确认与下一步

**待确认**

- ~~demo 是否需要克隆新音色~~：**需要克隆（12-23）**，只看能克隆的模型。原备选：不需要的话，Libra、M5 CustomVoice 可选，上板不用参考音编码器。
- （更正 12-21）“LLM qwen0.6b”指整条链路 ASR → LLM → TTS 里的对话 LLM（Qwen3-0.6B），不是 TTS；此前写成“现用 Qwen3-TTS-0.6B”有误（依据：用户 12-21 说明）。Qwen3-TTS-0.6B 只作效果对照。判断：Hojo V2 的 LM 由 Qwen3-0.6B 剪枝而来，M5、Libra 与 Qwen3-TTS 同结构，TTS 能和对话 LLM 共用同一套 Transformer 算子。
- 0.3B / 0.5B 按“合成部分”还是“全部组件”算。
- TTS 与对话 LLM（Qwen3-0.6B）的内存预算怎么分（ASR + TTS 约 1B 是否仍按 12-08 口径）。
- 目标芯片算子清单（SnakeBeta、DiT、Zipformer 系列能否支持）。

**下一步**

1. ~~统一试听~~（12-21 已做，见 §3）：请 mentor 听第 6–8 句，确认读音和听感排序。
2. **测板端代价**：每个模型按流式一包算最大 feature map、KV 缓存、权重（沿用 12-16 内存估算方法）。Libra 的 2048 维 talker 计算量要单独看。
3. **定 1 个深挖**：按试听 + 内存 + 算子定一个，补逐层算子表和 flow 公式。

## 8. 来源

| 模型 | 来源 |
|---|---|
| M5-TTS | arXiv:2611.10162；github.com/ASLP-lab/M5-TTS（README 评测表、m5/model/flavors.py、m5/codec_qwen12hz）；Hugging Face ASLP-lab/M5-TTS-50M-VoiceClone、-CustomVoice、M5-TTS-Audio-Tokenizer（safetensors 元数据、模型卡，Apache-2.0） |
| Libra-TTS | Hugging Face Ekam/Libra-TTS（模型卡、config.json、safetensors 元数据，Apache-2.0）；github.com/ekambrar100/Libra-TTS（推理源码） |
| Hojo-TTS-Light V2 | arXiv:2612.20795；github.com/HojoAI/Hojo-TTS-Light-V2；Hugging Face HojoAI/Hojo-TTS-Light-V2（模型卡、config.json、export_meta.json、各组件配置，Apache-2.0） |
| CuteTTS | arXiv:2608.08638（表 8 VAE 127.9M；表 9 主干 228.6M / 蒸馏 231.8M）；github.com/OPPO-Mente-Lab/CuteTTS；Hugging Face OPPOer/CuteTTS-distill（配置、权重文件大小，Apache-2.0）；github.com/AXERA-TECH/CuteTTS.AXERA |
| ZipVoice | arXiv:2506.13053（表 I 效果、表 II 速度）；github.com/k2-fsa/ZipVoice；Hugging Face k2-fsa/ZipVoice（权重文件大小） |
| Hojo-TTS-Light-40M-V2 | Hugging Face HojoAI/Hojo-TTS-Light-40M-V2（模型卡参数表、config.json）；github.com/HojoAI/Hojo-TTS-Light |
| Kokoro-82M-v1.1-zh | Hugging Face hexgrad/Kokoro-82M-v1.1-zh（模型卡、权重文件大小）；github.com/hexgrad/kokoro（modules.py、istftnet.py） |
| CosyVoice-300M-SFT | Hugging Face FunAudioLLM/CosyVoice-300M-SFT（权重文件大小）；CosyVoice 2 论文 arXiv:2412.10117（第一代零样本中文 CER 3.63%） |
| Qwen3-TTS / CosyVoice3 / MOSS | arXiv:2601.15621、arXiv:2505.17589；Hugging Face 权重元数据；已交《TTS大模型推理算子分析》 |
| 排除项 | Audio8_TTS 仓库 guides/models/preview-0.1b.md（许可证）；ZONOS3-Mini arXiv:2611.16525；VoxCPM2 arXiv:2606.06928；dots.tts arXiv:2606.07080；PilotTTS arXiv:2605.27258；F5-TTS arXiv:2410.06885 |

图与数据生成脚本：`_build/tts_small_candidates_data.py`（参数构成、效果、新算子、逐层 workflow 规格）、`_build/plot_tts_small_candidates.py`（出图）。
