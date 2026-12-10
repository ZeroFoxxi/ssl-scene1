# TTS 大模型推理算子分析（< 1B，3 个模型）

> 任务：mentor 2026-12-09。本周总结；只列**推理**时的 workflow；列出全部算子（add / layernorm / conv 这类粒度）做成大表；flow 写出计算公式；列 1 秒音频消耗多少 token。模型取 < 1B、支持中文的 2–3 个。
>
> 内容分三类：**事实**（源码 / 论文 / 配置，带出处）、**估算**（按配置推算，标“估算”）、**判断**（标“判断”）。更新日期：2026-12-09。
>
> 来源：各模型 GitHub 源码（见下）、技术报告（arXiv）。模型权重在 Hugging Face / ModelScope，本环境网络未放行，**逐层参数量未逐一加和核对**，层数 / 维度以源码默认配置为准，个别项标【待核对 HF config.json】。

## 0. 选了哪 3 个模型，为什么

| 模型 | 参数 | 架构类别 | 选它的理由 | 源码 commit |
|---|---|---|---|---|
| **CosyVoice2-0.5B** | ~0.5B（LLM 0.5B + flow + 声码器） | LLM + **flow matching** + HiFi-GAN 声码器 | 级联 TTS 的代表；带 flow matching，正好写 flow 公式；yuxin 已有 VITS/Qwen3-TTS 工程，CosyVoice 是同类对照 | FunAudioLLM/CosyVoice @074ca6d |
| **Qwen3-TTS-12Hz-0.6B-Base** | 0.6B（talker LM） | LLM backbone + **MTP** 多码本 + 因果 codec 解码器（**无 flow / 无 DiT**） | 规划 v2 第 7 页列为竞品；团队已在云道服务器用 Qwen3-TTS 生成数据，可直接实测；12Hz 版主打超低首包（97 ms） | QwenLM/Qwen3-TTS @022e286 |
| **MOSS-TTS-Nano** | **0.1B**（LM 主干；音频 tokenizer 另计） | **纯自回归**，Global-Latent + Local Transformer 变体（GPT-2 全局主干 12 层 + frame-local 1 层） | 规划 v2 多处点名的 0.1B 开源参照；唯一 CPU 单核可流式、最接近"端侧 0.1B"目标 | OpenMOSS/MOSS-TTS-Nano @dc75ef9 |

三者覆盖了三类主流做法：**flow matching 声码（CosyVoice2）**、**多码本 RVQ + 因果 codec（Qwen3-TTS-12Hz）**、**纯 AR 多码本（MOSS-Nano）**。对算子分析的意义：有没有 flow / DiT 这类迭代求解模块，直接决定端侧算力和能不能用 NPU。

> **参数量口径（重要）**：上表的"参数"都是**主干 LM / talker** 的量级，**音频侧（声码器 / codec 解码器 / audio tokenizer）是另算的、也要跑在端侧**。
> - CosyVoice2："0.5B" = Qwen2.5-0.5B 文本-语音 LM；此外还有 flow matching 模型 + HiFT 声码器（论文把三者分开，见 arXiv:2412.10117 §1）。
> - Qwen3-TTS-12Hz："0.6B" = talker LM；此外有说话人编码器、MTP、Code2Wav 解码器。
> - MOSS-Nano："0.1B" = GPT-2 全局主干 + 局部 1 层；此外有 MOSS-Audio-Tokenizer-Nano（编解码 + RVQ）。注：论文里**完整版** MOSS-Audio-Tokenizer 是 ~0.8B、32 层编码器（arXiv:2603.18090），Nano 版更小但**确切参数未在源码/论文给出【待核对权重】**。
> 判断：比"谁总参数小"更重要的是"音频侧带不带 flow / iSTFT"——这决定端侧算力曲线。

---

## 1. 三个模型的推理 workflow（只列推理）

记号：文本 token 记 `T_text`；语音帧记 `T`（每秒帧数 = 帧率）；mel 帧记 `T_mel`。

### 1.1 CosyVoice2-0.5B

源：`cosyvoice/llm/llm.py:459` (Qwen2LM.inference)、`cosyvoice/flow/flow.py:236`、`cosyvoice/flow/flow_matching.py:71`、`cosyvoice/hifigan/generator.py`。配置 `examples/libritts/cosyvoice2/conf/cosyvoice2.yaml`。

```
文本 → [1] 文本分词(Qwen tokenizer) → 文本 embedding
参考音(prompt) → prompt speech token（预先用 speech tokenizer 提）
       ↓
[2] LLM（Qwen2.5-0.5B，自回归）：输入 [sos, 文本emb, task_id, prompt语音emb]，
    每步 forward_one_step（带 KV cache）→ Linear(896→6564) → log_softmax
    → RAS 采样(nucleus top_p0.8/top_k25 + 窗口重复检测) → 下一个语音 token
    直到 eos。输出语音 token 序列，25 Hz，单码本。
       ↓
[3] Flow（CausalMaskedDiffWithXvec）：
    token → input_embedding → UpsampleConformerEncoder(6 blocks, 相对位置注意力)
    上采样 25→50 Hz → encoder_proj(512) = 条件 μ
    说话人 xvec → spk_embed_affine → spk
       ↓
[4] Flow matching 解码（CausalConditionalCFM，见 §3）：
    Euler 求解 10 步，每步 CFG → estimator(Matcha 1D U-Net) 前向 2 次
    → 生成 mel（80 维，50 Hz）
       ↓
[5] HiFT 声码器：mel → F0 预测(ConvRNN) → NSF 正弦源(SineGen)
    → ConvTranspose1d 上采样[8,5,3] + ResBlock(Snake 激活) → iSTFT(n_fft16/hop4)
    → 24 kHz 波形
```

**关键**：`[2]` 是 Transformer AR（算子同普通 LLM），`[4]` 是 **flow matching 迭代**（10 步 × 2 次 U-Net 前向 = 20 次），`[5]` 是 GAN 声码器（含 iSTFT）。流式 chunk_size = 25 token。

### 1.2 Qwen3-TTS-12Hz-0.6B-Base

源：技术报告 arXiv:2601.15621 §2.2/§3.1；`qwen_tts/core/models/modeling_qwen3_tts.py`、`core/tokenizer_12hz/`。

```
文本 → Qwen 分词 → 文本 token
参考音 → 说话人编码器(与主干联合训练) → speaker embedding
       ↓
[1] Backbone（Qwen3 LM family，自回归）：文本 token 与声学 token 沿通道轴拼成
    双轨；每步预测第 0 个码本(语义码本)，带 KV cache
       ↓
[2] MTP（Multi-Token Prediction，code predictor）：由第 0 码本一次性生成
    其余 15 个残差码本（单帧即时生成，不再逐码本自回归展开）
    → 每帧 16 个码本 token，12.5 Hz
       ↓
[3] Code2Wav（Qwen-TTS-Tokenizer-12Hz 解码器，纯左上下文因果流式）：
    16 码本 → 反量化 → Transformer 解码器(8 层, 滑窗 72)
    → 卷积上采样(×1920, = 8·5·4·3 × 2·2) → 24 kHz 波形
    每 token 对应 80 ms；一个包 = 4 token = 320 ms
```

**关键**：**没有 flow matching、没有 DiT、没有独立声码器**；波形由因果 RVQ codec 解码器一步出（§3.2 报告强调这是它首包只有 97 ms 的原因）。MTP 把"逐码本 AR"压成"每帧一次"。

### 1.3 MOSS-TTS-Nano（0.1B）

源：README、技术报告 arXiv:2603.18090、mlx-audio 移植 `tts/models/moss_tts_nano/`（config.py、gpt2.py）。

```
文本 → 分词 → token
参考音 → Audio Tokenizer 编码 → 参考音码本（voice clone）
       ↓
[1] 全局 transformer（GPT-2 主干，12 层，RoPE，自回归）：
    文本 + 参考码本 → 每帧输出一个 hidden，带 KV cache
       ↓
[2] 局部 transformer（frame-local AR，1 层）：在一帧内自回归生成
    16 个 RVQ 码本（延迟 delay pattern 对齐）→ 每帧 16 token，12.5 fps
       ↓
[3] Audio Tokenizer 解码器（MOSS-Audio-Tokenizer-Nano，RVQ-GAN）：
    16 码本 → 反量化 → Transformer + 卷积上采样 → 波形
    （README：48 kHz / 双声道输出；报告通用 tokenizer 为 24 kHz / 12.5 fps）
```

**关键**：**纯自回归**，无 flow / 无 diffusion；"全局 + 局部"两级 transformer，局部那 1 层在每帧内跑 16 步。ONNX CPU 版单核可流式。

---

## 2. 算子大表（推理期，所有算子）

> 说明：√ = 该模型推理用到；空 = 不用。"NPU / 量化提示"是**判断**，针对端侧部署。算子按出现模块归类。

### 2.1 主干 LLM / Transformer 的算子

| 算子 | CosyVoice2（Qwen2.5-0.5B） | Qwen3-TTS-12Hz-0.6B | MOSS-Nano（GPT-2） | NPU / 量化提示（判断） |
|---|---|---|---|---|
| Embedding 查表（文本 / 语音码本） | √ | √ | √ | 查表，NPU 一般走 DDR；码本多时 gather 次数多 |
| MatMul / Linear（Q,K,V,O,FFN） | √ | √ | √ | 主算力；INT8 友好 |
| Add（残差 residual） | √ | √ | √ | 逐元素，友好 |
| RMSNorm | √(Qwen2) | √(Qwen3) | — | 含 1/sqrt(mean(x²))；多数 NPU 要算子支持或拆分 |
| LayerNorm | — | — | √(GPT-2) | 友好 |
| SwiGLU / SiLU(gate) | √ | √ | — | SiLU=x·σ(x)；查表或多项式近似 |
| GELU | — | — | √(gelu_new) | 近似 tanh 式；友好 |
| RoPE 旋转位置编码 | √ | √ | √ | sin/cos + 逐元素乘加；需预存角表 |
| Softmax（注意力） | √ | √ | √ | 含 exp + 归一；注意数值溢出与量化 |
| Scaled-Dot-Product Attention（QKᵀ, ·V） | √ | √ | √ | 两次大 MatMul；KV cache |
| GQA（KV 头分组复制 repeat_kv） | √(14/2，Qwen2.5-0.5B 公开规格) | √(16/2，源码默认) | — | 省 KV cache；expand/reshape |
| KV Cache 读写（自回归） | √ | √ | √ | concat/scatter；量化到 INT8 可省带宽 |
| 采样（top-k / top-p / multinomial / 重复惩罚） | √(RAS) | √ | √ | sort + 累加 + 随机；通常放 CPU |
| argmax / 比较（EOS 判定） | √ | √ | √ | 友好；**0.6B 量化后结束符易失效**（规划 v2 记载） |

### 2.2 声学生成 / 声码 / codec 解码的算子（差异最大）

| 算子 | CosyVoice2 | Qwen3-TTS-12Hz-0.6B | MOSS-Nano | NPU / 量化提示（判断） |
|---|---|---|---|---|
| Conv1d | √(编码器/声码器) | √(codec 解码器) | √(tokenizer 解码器) | 友好；因果卷积需 padding 处理 |
| CausalConv1d（因果卷积） | √ | √ | √ | 流式必需；左 padding 缓存 |
| ConvTranspose1d（转置卷积上采样） | √(HiFT [8,5,3]) | √(×1920) | √ | 棋盘效应；有些 NPU 不支持，要拆成 upsample+conv |
| GroupNorm | √(U-Net Block1D) | — | — | NPU 支持不一；可折进 conv |
| LayerNorm（因果 Block / Transformer） | √(CausalBlock1D) | √(codec 8 层) | √(tokenizer) | 友好 |
| 相对位置多头注意力（Conformer） | √(UpsampleConformer 6 层) | — | — | rel_pos 实现复杂；注意算子覆盖 |
| 滑动窗口注意力（sliding window=72） | — | √(codec 解码器) | — | 省算力；需 mask 支持 |
| BasicTransformerBlock（U-Net 内自注意力 + GELU FF） | √(estimator) | — | — | flow estimator 内，迭代多次 |
| Mish 激活 | √(U-Net) | — | — | x·tanh(softplus(x))；NPU 常无原生，近似或查表 |
| Snake 激活 `x+sin²(αx)/α` | √(HiFT ResBlock) | — | — | **声码器专用，NPU 基本无原生**；要展开成 sin+乘加，或换激活 |
| SineGen / NSF 正弦激励源 | √(HiFT) | — | — | 含 cumsum + sin；串行，难并行 |
| F0 预测（ConvRNN） | √(HiFT) | — | — | 含 RNN（GRU/LSTM），时序串行，NPU 不友好 |
| LeakyReLU | √(HiFT) | 可能 | 可能 | 友好 |
| 反量化 / codebook lookup（RVQ） | — | √(16 码本) | √(16 码本) | gather + 累加；多码本多次查表 |
| **Euler ODE 迭代（flow matching）** | √(10 步×2) | — | — | **见 §3**；迭代 × CFG，算力翻倍，延迟敏感 |
| Classifier-Free Guidance（两路前向加权） | √ | — | — | estimator 每步前向 2 次 |
| iSTFT（逆短时傅里叶，n_fft16/hop4） | √(HiFT 出波形) | — | — | 含 IFFT；NPU 多无原生 FFT，常落 CPU/DSP |
| FFT / STFT（特征侧） | √(mel 变换，训练/对齐用) | 编码侧 | 编码侧 | 推理合成路径主要是 iSTFT（仅 CosyVoice2） |
| 逐元素 add / mul / scale（调制、残差、CFG） | √ | √ | √ | 友好 |

**一句话结论（判断）**：
- **MOSS-Nano 算子最干净**：只有 Transformer 常规算子 + 卷积 codec，无 flow、无 iSTFT、无 Snake/NSF，最容易上 NPU，和"端侧 0.1B"目标最贴。
- **Qwen3-TTS-12Hz** 次之：无 flow，但多码本 + MTP + 因果 codec 解码器，滑窗注意力要支持。
- **CosyVoice2 算子最重**：flow matching 迭代 + CFG + Snake/NSF/iSTFT 声码器，端侧 NPU 落地要改的算子最多。

---

## 3. Flow 的计算公式（CosyVoice2 的 flow matching）

CosyVoice2 用 **条件流匹配（Conditional Flow Matching, OT-CFM）**，推理是解一条常微分方程（ODE）。另两个模型没有 flow / diffusion，故本节只针对 CosyVoice2（源：`cosyvoice/flow/flow_matching.py`）。

**目标**：学一个向量场 `v_θ`，把高斯噪声 `x_0 ~ N(0, I)` 沿时间 `t: 0→1` 推到目标 mel `x_1`。

**训练用的概率路径（OT 直线路径）**，`σ_min = 1e-6`：

```
x_t = (1 - (1 - σ_min)·t)·x_0 + t·x_1
```

对应的目标向量场（网络要拟合的量）：

```
u_t(x) = x_1 - (1 - σ_min)·x_0          （与 t 无关的常向量，直线路径）
```

**推理（Euler 求解，n_timesteps = 10）**：把 `[0,1]` 分 10 步，用 cosine 时间表

```
t_k 原始 = k / 10 ,  k = 0..10
t_k = 1 - cos(t_k原始 · π/2)            （t_scheduler='cosine'）
Δt_k = t_{k+1} - t_k
```

每步 Euler 更新（`μ` = 编码器条件，`spk` = 说话人，`cond` = prompt mel）：

```
x_{k+1} = x_k + Δt_k · v_θ(x_k, t_k, μ, spk, cond)
```

**Classifier-Free Guidance（inference_cfg_rate α = 0.7）**：每步把"有条件"和"无条件"各前向一次再加权：

```
v = (1 + α)·v_θ(x_k, t_k, μ, spk, cond) - α·v_θ(x_k, t_k, ∅, ∅, ∅)
```

所以 **每生成一段 mel，estimator（Matcha 1D U-Net）要前向 10 × 2 = 20 次**。这 20 次迭代是 CosyVoice2 端侧算力和延迟的主要来源，也是它和另两个"一步出声"模型最大的区别。

> 对比：Qwen3-TTS-12Hz 的 Code2Wav、MOSS-Nano 的 tokenizer 解码器都是**因果卷积 codec 一次前向出波形**，没有这种迭代；规划 v2 里"边想边说、低首包"更契合后两者的做法。（判断）

---

## 4. Token 消耗：1 秒音频多少 token

> 事实（帧率来自配置 / 报告）+ 估算（乘法）。"帧率"= 主干自回归的步数；"码本 token/s"= 帧率 × 每帧码本数。

| 模型 | 采样率 | 帧率（主干 AR 步/s） | 每帧码本数 | **码本 token / 秒音频** | 文本侧 | 出处 |
|---|---|---|---|---|---|---|
| CosyVoice2-0.5B | 24 kHz | **25**（token_frame_rate=25） | 1（单码本） | **25 token/s** | 另计 | cosyvoice2.yaml |
| Qwen3-TTS-12Hz-0.6B | 24 kHz | **12.5** | 16（1 语义 + 15 声学，MTP 并行） | **200 token/s**（主干只跑 12.5 步/s，其余由 MTP 单帧生成） | 另计 | arXiv:2601.15621 §2.2 |
| MOSS-TTS-Nano | 48 kHz*（报告 tokenizer 24 kHz/12.5 fps） | **12.5** | 16（local AR） | **200 token/s**（主干 12.5 步/s + 局部层每帧 16 步） | 另计 | arXiv:2603.18090、config.py |

说明：
- **CosyVoice2 每秒只有 25 个语音 token**，但每个 token 后面还要跑 flow（20 次 U-Net）+ 声码器，算力不在 token 数上。
- **Qwen3-TTS-12Hz 和 MOSS-Nano 都是每秒 200 个码本 token**，但主干 LLM 每秒只需自回归 12.5 步（Qwen3 靠 MTP 单帧出 16 码本、MOSS 靠 1 层局部 transformer 每帧跑 16 步），所以主干的 KV cache 步数少、首包快。
- "1 秒音频多少 token"要分两问：**主干 AR 步数**（决定延迟）和**码本 token 总数**（决定 codec 解码量）。上表两列都给了。

**首包延迟（事实，报告自测，非端侧实测）**：Qwen3-TTS-12Hz-0.6B 首包 97 ms、RTF 0.288（内部 vLLM，并发 1，arXiv:2601.15621 表）；MOSS-Nano ONNX 单核 M4 可流式（README）；CosyVoice2 报告未给可比的端侧首包。

---

## 5. 给 mentor 的小结与下一步

**小结（判断）**：
1. 按算子复杂度排序：**MOSS-Nano（最轻，纯 AR + 卷积 codec）< Qwen3-TTS-12Hz（无 flow，多码本 + 滑窗）< CosyVoice2（flow matching 20 次迭代 + Snake/NSF/iSTFT 声码器）**。
2. 端侧 NPU 最需要盯的算子：**flow 的 Euler 迭代 + CFG**（只 CosyVoice2 有）、**iSTFT / FFT**（NPU 常无原生）、**Snake / Mish / SiLU 等非线性**（查表或近似）、**RNN F0 预测**（时序串行）、**转置卷积**（部分 NPU 需拆解）、**RMSNorm / Softmax**（需确认算子覆盖）。
3. token 口径统一为"主干 AR 步/s"和"码本 token/s"两列，避免混淆。

**待确认（需 mentor / 查 HF）**：
- Qwen3-TTS-12Hz-0.6B talker 的确切层数 / 维度（源码默认 20 层 / hidden 1024，【待核对 HF config.json】）。
- MOSS-Nano 实际输出采样率与 tokenizer 帧率（README 48 kHz/双声道，报告通用 tokenizer 24 kHz/12.5 fps，ONNX 版以权重为准）；MOSS-Audio-Tokenizer-**Nano** 的确切参数量【待核对权重】。
- 三个模型音频侧（声码器 / codec / tokenizer）的参数量与每秒算力，未逐一加和（权重未下载）。
- 目标芯片 / NPU 型号与工具链算子清单——有了它，"NPU 提示"列才能从判断变成确定结论。
- 规划 v2 的 0.1B 口径 vs 本次 < 1B（见 `03_TTS大模型/README.md` C1）。

**下一步**：拿到目标 NPU 工具链后，把 §2 的"NPU / 量化提示"列改成"支持 / 不支持 / 需替换"的确定结论；逐层加和核对三个模型的参数量；按规划 v2"从大到小"把场景价值与竞品痛点补到选型文档（T2 / T4）。
