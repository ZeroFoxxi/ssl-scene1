# TTS 大模型推理算子分析（< 1B，4 个模型）

> 任务：mentor 2026-12-09。本周总结；只列**推理**时的 workflow；列出全部算子（add / layernorm / conv 这类粒度）做成大表；flow 写出计算公式；列 1 秒音频消耗多少 token。模型取 < 1B、支持中文的 2–3 个。
>
> 内容分三类：**事实**（源码 / 论文 / 配置，带出处）、**估算**（按配置推算，标“估算”）、**判断**（标“判断”）。更新日期：2026-12-10。
>
> 来源：各模型 GitHub 源码、技术报告（arXiv）。模型权重在 Hugging Face / ModelScope，本环境网络未放行，**逐层参数量未逐一加和核对**，层数 / 维度以源码默认配置为准，个别项标【待核对 HF config.json】。

## 0. 选了哪几个模型，为什么

**取 CosyVoice（2 与 3 两版）、Qwen3-TTS-12Hz-0.6B、MOSS-TTS-Nano**。CosyVoice 列 **2 和 3 两版**，因为 **v3 是最新**、且把 flow estimator 从 U-Net 换成 **DiT**、编码器也换了——这正是一处重要的算子变化，放一起对比最能说明问题。CosyVoice3 另有 1.5B 档（超出 < 1B，不选），只取 **0.5B 档**。

| 模型 | 参数（主干 LM） | 架构类别 | 选它的理由 | 源码 / 出处 |
|---|---|---|---|---|
| **CosyVoice2-0.5B** | ~0.5B | LLM(Qwen2.5-0.5B) + **flow matching(U-Net)** + HiFi-GAN 声码器 | 级联 TTS 代表、落地最广；带 flow matching 正好写公式 | FunAudioLLM/CosyVoice @074ca6d；arXiv:2412.10117 §4.1 |
| **CosyVoice3-0.5B** | ~0.5B（另有 1.5B 档，超限不选） | LLM + **flow matching(DiT)** + **因果** HiFi-GAN | **最新**；flow estimator 换 DiT、编码器换 PreLookahead、声码器全因果——与 v2 对比即算子演进 | 同仓库 cosyvoice3.yaml；arXiv:2505.17589（0.5B→1.5B 规模扩展） |
| **Qwen3-TTS-12Hz-0.6B-Base** | 0.6B（talker LM） | LLM backbone + **MTP** 多码本 + 因果 codec 解码器（**无 flow / 无 DiT**） | 规划 v2 第 7 页列为竞品；团队已在云道服务器用 Qwen3-TTS 生成数据，可直接实测；12Hz 版主打超低首包（97 ms） | QwenLM/Qwen3-TTS @022e286；arXiv:2601.15621 |
| **MOSS-TTS-Nano** | **0.1B**（LM 主干） | **纯自回归**，Global-Latent + Local Transformer（GPT-2 全局 12 层 + 局部 1 层） | 规划 v2 多处点名的 0.1B 开源参照；唯一 CPU 单核可流式、最接近"端侧 0.1B"目标 | OpenMOSS/MOSS-TTS-Nano @dc75ef9；arXiv:2603.18090 |

覆盖的做法：**flow matching + U-Net 声码（CosyVoice2）**、**flow matching + DiT（CosyVoice3）**、**多码本 RVQ + 因果 codec，无 flow（Qwen3-TTS-12Hz）**、**纯 AR 多码本（MOSS-Nano）**。对算子分析的核心意义：有没有 flow / DiT 这类迭代求解模块、声码器带不带 iSTFT/Snake，直接决定端侧算力和能不能用 NPU。

> **参数量口径（重要）**：上表"参数"都是**主干 LM / talker** 的量级，**音频侧（声码器 / codec / tokenizer）另算、也要跑在端侧**。
> - CosyVoice 2/3："0.5B" = LM；另有 flow 模型 + (Causal)HiFT 声码器。
> - Qwen3-TTS-12Hz："0.6B" = talker LM；另有说话人编码器、MTP、Code2Wav 解码器。
> - MOSS-Nano："0.1B" = GPT-2 全局主干 + 局部 1 层；另有 MOSS-Audio-Tokenizer-Nano。论文里**完整版** tokenizer 为 ~0.8B / 32 层（arXiv:2603.18090），Nano 版更小但**确切参数未在源码/论文给出【待核对权重】**。
> 判断：比"谁总参数小"更重要的是"音频侧带不带 flow / iSTFT"——这决定端侧算力曲线。

---

## 1. 推理 workflow（只列推理）

记号：文本 token 记 `T_text`；语音帧记 `T`（每秒帧数 = 帧率）；mel 帧记 `T_mel`。

### 1.1 CosyVoice2-0.5B（flow = U-Net）

源：`cosyvoice/llm/llm.py:459`、`cosyvoice/flow/flow.py:236`、`cosyvoice/flow/flow_matching.py:71`、`cosyvoice/hifigan/generator.py`；配置 `examples/libritts/cosyvoice2/conf/cosyvoice2.yaml`。

```
文本 → 分词(Qwen tokenizer) → 文本 embedding
参考音 → prompt speech token（预先用 speech tokenizer 提）
  ↓
[2] LLM(Qwen2.5-0.5B, 自回归)：输入[sos,文本emb,task_id,prompt语音emb]，
    forward_one_step(带KV cache) → Linear(896→6564) → log_softmax
    → RAS 采样 → 语音 token（25 Hz，单码本），直到 eos
  ↓
[3] Flow 编码：token→input_embedding→UpsampleConformerEncoder(6 blocks,相对位置注意力)
    上采样 25→50 Hz → encoder_proj(512)=条件 μ；xvec→spk_embed_affine=spk
  ↓
[4] Flow matching 解码(CausalConditionalCFM,见§3)：Euler 10 步×CFG
    → estimator = Matcha 1D U-Net 前向 20 次 → mel(80维,50Hz)
  ↓
[5] HiFT 声码器：mel→F0(ConvRNN)→NSF 正弦源(SineGen)
    →ConvTranspose1d 上采样[8,5,3]+ResBlock(Snake)→iSTFT(n_fft16/hop4)→24kHz 波形
```

### 1.2 CosyVoice3-0.5B（flow = DiT；最新）

源：同仓库 `examples/libritts/cosyvoice3/conf/cosyvoice3.yaml`、`cosyvoice/flow/flow.py:370`(CausalMaskedDiffWithDiT)、`cosyvoice/flow/DiT/dit.py`、`cosyvoice/hifigan/generator.py`(CausalHiFTGenerator)。

```
[2] LLM(CosyVoice3LM, Qwen2 系 backbone, 自回归)：与 v2 同类，输出语音 token(25 Hz)
    （差异：用 speech_embedding 取 sos/task_id，需 <|endofprompt|> token）
  ↓
[3] Flow 编码：token→input_embedding→PreLookaheadLayer(因果卷积, 前瞻3)
    → repeat_interleave 上采样×2(25→50Hz)      ← 不再用 Conformer 编码器
  ↓
[4] Flow matching 解码(同一套 CausalConditionalCFM, Euler 10 步×CFG, §3)：
    estimator = DiT(dim1024, depth22, heads16) 前向 20 次 → mel
    DiT 块 = AdaLayerNormZero 调制 + 自注意力(RoPE) + GELU FeedForward
  ↓
[5] CausalHiFTGenerator(全因果版 HiFT)：mel→CausalConvRNN F0→NSF 正弦源
    →因果上采样+ResBlock(Snake)→iSTFT(n_fft16/hop4)→24kHz 波形（流式友好）
```

**CosyVoice 2→3 的算子差异（这是选两版的理由）**：
- **编码器**：v2 `UpsampleConformerEncoder`（6 层相对位置注意力 Conformer）→ v3 `PreLookaheadLayer`（因果卷积）+ repeat 上采样，**去掉整个 Conformer**。
- **Flow estimator**：v2 Matcha **1D U-Net**（Conv1d/GroupNorm/Mish/ResnetBlock + 少量自注意力）→ v3 **DiT**（22 层：AdaLayerNormZero 调制 + 自注意力 + RoPE + GELU FF）。
- **声码器**：v2 `HiFTGenerator` → v3 `CausalHiFTGenerator`（Snake/NSF/iSTFT 不变，但全因果，更适合流式）。
- **不变**：25 Hz token、token_mel_ratio 2、24 kHz、CFM（Euler 10 步 + CFG 0.7）。所以 §3 的 flow 公式两版通用。

### 1.3 Qwen3-TTS-12Hz-0.6B-Base

源：arXiv:2601.15621 §2.2/§3.1；`qwen_tts/core/models/modeling_qwen3_tts.py`、`core/tokenizer_12hz/`。

```
文本→分词；参考音→说话人编码器(与主干联合训练)→speaker embedding
  ↓
[1] Backbone(Qwen3 LM family, 自回归)：文本token与声学token沿通道轴拼成双轨；
    每步预测第0个码本(语义)，带KV cache
  ↓
[2] MTP(Multi-Token Prediction)：由第0码本一次性生成其余15个残差码本(单帧即时)
    → 每帧16码本, 12.5 Hz
  ↓
[3] Code2Wav(Qwen-TTS-Tokenizer-12Hz 解码器, 纯左上下文因果流式)：
    16码本→反量化→Transformer解码器(8层,滑窗72)→卷积上采样(×1920)→24kHz 波形
    每token=80ms；一个包=4token=320ms。无 flow / 无 DiT / 无独立声码器
```

### 1.4 MOSS-TTS-Nano（0.1B）

源：README、arXiv:2603.18090、mlx-audio 移植 `tts/models/moss_tts_nano/`。

```
文本→分词；参考音→Audio Tokenizer 编码→参考码本(voice clone)
  ↓
[1] 全局 transformer(GPT-2 主干,12层,RoPE,自回归)：文本+参考码本→每帧一个hidden,带KV cache
  ↓
[2] 局部 transformer(frame-local AR,1层)：帧内自回归生成16个RVQ码本(delay pattern)→12.5fps
  ↓
[3] MOSS-Audio-Tokenizer-Nano 解码器(RVQ-GAN)：16码本→反量化→Transformer+卷积上采样→波形
    (README:48kHz/双声道；报告通用 tokenizer 24kHz/12.5fps)。纯AR，无flow/无diffusion
```

---

## 2. 算子大表（推理期，所有算子）

> √ = 该模型推理用到；空 = 不用。"NPU / 量化提示"是**判断**，针对端侧部署。

### 2.1 主干 LLM / Transformer 的算子

| 算子 | CosyVoice2 | CosyVoice3 | Qwen3-TTS-12Hz-0.6B | MOSS-Nano(GPT-2) | NPU / 量化提示（判断） |
|---|---|---|---|---|---|
| Embedding 查表（文本 / 码本） | √ | √ | √ | √ | 查表走 DDR；码本多时 gather 多 |
| MatMul / Linear（Q,K,V,O,FFN） | √ | √ | √ | √ | 主算力；INT8 友好 |
| Add（残差） | √ | √ | √ | √ | 逐元素，友好 |
| RMSNorm | √ | √ | √ | — | 含 1/sqrt；NPU 需支持或拆分 |
| LayerNorm | — | — | — | √ | 友好 |
| SwiGLU / SiLU | √ | √ | √ | — | SiLU=x·σ(x)；查表或近似 |
| GELU（gelu_new） | — | — | — | √ | 近似 tanh；友好 |
| RoPE 旋转位置编码 | √ | √ | √ | √ | sin/cos+逐元素；预存角表 |
| Softmax（注意力） | √ | √ | √ | √ | 含 exp+归一；注意量化溢出 |
| SDPA 注意力（QKᵀ,·V） | √ | √ | √ | √ | 两次大 MatMul；KV cache |
| GQA（repeat_kv） | √(14/2,Qwen2.5-0.5B公开规格) | √(Qwen2系,头数待核) | √(16/2,源码默认) | — | 省 KV cache；expand/reshape |
| KV Cache 读写 | √ | √ | √ | √ | concat/scatter；INT8 省带宽 |
| 采样（top-k/p,multinomial,重复惩罚） | √(RAS) | √(RAS) | √ | √ | sort+随机；通常放 CPU |
| argmax / 比较（EOS） | √ | √ | √ | √ | 友好；0.6B 量化后结束符易失效(规划v2) |

### 2.2 声学生成 / 声码 / codec 解码的算子（差异最大）

| 算子 | CosyVoice2 | CosyVoice3 | Qwen3-TTS-12Hz | MOSS-Nano | NPU / 量化提示（判断） |
|---|---|---|---|---|---|
| Conv1d | √ | √ | √ | √ | 友好；因果需 padding |
| CausalConv1d | √ | √(声码器全因果) | √ | √ | 流式必需；左 padding 缓存 |
| ConvTranspose1d（转置卷积上采样） | √(HiFT[8,5,3]) | √(因果 HiFT) | √(×1920) | √ | 棋盘效应；部分 NPU 需拆 upsample+conv |
| repeat_interleave 上采样 | — | √(25→50Hz) | — | — | 纯复制，友好（替代 v2 Conformer 上采样） |
| **相对位置 Conformer 编码器(6层)** | √ | — | — | — | v3 已去掉；rel_pos 实现复杂 |
| **PreLookaheadLayer（因果卷积前瞻）** | — | √ | — | — | 轻，友好（v3 用它替 Conformer） |
| GroupNorm | √(U-Net) | — | — | — | NPU 支持不一；v3 的 DiT 用 LayerNorm |
| **U-Net：ResnetBlock1D + Mish + BasicTransformerBlock** | √(estimator) | — | — | — | Mish=x·tanh(softplus)，NPU 常无原生 |
| **DiT：AdaLayerNormZero 调制(scale/shift/gate)** | — | √(22层) | — | — | 含 SiLU+Linear+逐元素；条件注入核心 |
| **DiT：自注意力 + RoPE + GELU FeedForward** | — | √(22层) | — | — | 纯 transformer，NPU 若擅长 attention 反而友好 |
| TimestepEmbedding（正弦 + SiLU MLP） | √(U-Net) | √(DiT) | — | — | 友好 |
| 滑动窗口注意力（窗=72） | — | — | √(codec) | — | 省算力；需 mask 支持 |
| LayerNorm（因果 Block / codec / tokenizer） | √ | √(DiT) | √(codec8层) | √ | 友好 |
| Snake 激活 `x+sin²(αx)/α` | √(HiFT) | √(因果 HiFT) | — | — | 声码器专用，NPU 基本无原生；展开或换激活 |
| SineGen / NSF 正弦激励源 | √(HiFT) | √(因果 HiFT) | — | — | 含 cumsum+sin；串行难并行 |
| F0 预测（ConvRNN） | √(HiFT) | √(CausalConvRNN) | — | — | 含 RNN，时序串行，NPU 不友好 |
| LeakyReLU | √(HiFT) | √(HiFT) | 可能 | 可能 | 友好 |
| 反量化 / RVQ 码本 lookup | — | — | √(16码本) | √(16码本) | gather+累加；多码本多次查表 |
| **Euler ODE 迭代（flow matching）** | √(10步×2) | √(10步×2) | — | — | 见§3；迭代×CFG，算力翻倍，延迟敏感 |
| Classifier-Free Guidance（两路前向加权） | √ | √ | — | — | estimator 每步前向 2 次 |
| iSTFT（逆 STFT, n_fft16/hop4） | √(HiFT) | √(因果 HiFT) | — | — | 含 IFFT；NPU 多无原生 FFT，常落 CPU/DSP |
| 逐元素 add / mul / scale（调制,残差,CFG） | √ | √ | √ | √ | 友好 |

**一句话结论（判断）**：
- **MOSS-Nano 算子最干净**：只有 Transformer 常规算子 + 卷积 codec，无 flow、无 iSTFT、无 Snake/NSF，最容易上 NPU，最贴"端侧 0.1B"。
- **Qwen3-TTS-12Hz** 次之：无 flow，多码本 + MTP + 因果 codec（滑窗注意力要支持）。
- **CosyVoice2/3 算子最重**：都有 flow 迭代 + CFG + Snake/NSF/iSTFT 声码器。**v3 相对 v2 对 NPU 更友好一点**：估计器从带 GroupNorm/Mish 的 U-Net 换成纯 transformer 的 DiT（NPU 若擅长 attention 更好），编码器从 Conformer 简化为因果卷积；但 DiT 22 层 + adaLN 调制的注意力量不小，且 iSTFT/Snake 的声码器负担两版相同。

---

## 3. Flow 的计算公式（CosyVoice 2/3 的 flow matching，两版通用）

CosyVoice 2 和 3 都用 **条件流匹配（Conditional Flow Matching, OT-CFM）+ CFG**，推理是解一条 ODE；两版的求解器、步数、CFG 完全相同，只有被调用的 estimator 网络不同（v2=U-Net，v3=DiT）。另两个模型（Qwen3-TTS-12Hz、MOSS-Nano）**没有 flow / diffusion**。源：`cosyvoice/flow/flow_matching.py`。

**目标**：学向量场 `v_θ`，把噪声 `x_0 ~ N(0,I)` 沿 `t:0→1` 推到目标 mel `x_1`。

**概率路径（OT 直线路径）**，`σ_min=1e-6`：
```
x_t = (1 - (1 - σ_min)·t)·x_0 + t·x_1
```
**目标向量场**：
```
u_t(x) = x_1 - (1 - σ_min)·x_0          （与 t 无关，直线路径）
```
**推理（Euler，n_timesteps=10，cosine 时间表）**：
```
t_raw = k/10, k=0..10
t_k   = 1 - cos(t_raw·π/2)
x_{k+1} = x_k + Δt_k · v_θ(x_k, t_k, μ, spk, cond)
```
**CFG（inference_cfg_rate α=0.7）**，每步有条件/无条件各前向一次：
```
v = (1+α)·v_θ(x_k,t_k,μ,spk,cond) - α·v_θ(x_k,t_k,∅,∅,∅)
```
**每段 mel 的 estimator 前向次数 = 10 × 2 = 20 次**（v2 跑 U-Net，v3 跑 DiT）。这 20 次迭代是 CosyVoice 端侧算力/延迟的主要来源，也是它和"一步出声"的 Qwen3-TTS-12Hz、MOSS-Nano 最大的区别。

> 对比：Qwen3-TTS-12Hz 的 Code2Wav、MOSS-Nano 的 tokenizer 解码器都是**因果卷积 codec 一次前向出波形**，无迭代；规划 v2 里"边想边说、低首包"更契合它们。（判断）

---

## 4. Token 消耗：1 秒音频多少 token

> 事实（帧率来自配置/报告）+ 估算（乘法）。"帧率"=主干自回归步数；"码本 token/s"=帧率×每帧码本数。

| 模型 | 采样率 | 帧率（主干 AR 步/s，决定延迟） | 每帧码本数 | **码本 token/秒（决定 codec 解码量）** | 出处 |
|---|---|---|---|---|---|
| CosyVoice2-0.5B | 24kHz | **25** | 1 | **25** | cosyvoice2.yaml token_frame_rate=25 |
| CosyVoice3-0.5B | 24kHz | **25** | 1 | **25** | cosyvoice3.yaml（同 25Hz，token_mel_ratio 2） |
| Qwen3-TTS-12Hz-0.6B | 24kHz | **12.5**（其余由 MTP 单帧生成） | 16(1语义+15声学) | **200** | arXiv:2601.15621 §2.2 |
| MOSS-TTS-Nano | 48kHz* | **12.5**（+局部层每帧16步） | 16 | **200** | arXiv:2603.18090；config.py n_vq=16 |

说明：
- **CosyVoice 2/3 每秒只有 25 个语音 token**，但每 token 后要跑 flow（20 次 U-Net/DiT）+ 声码器，算力不在 token 数上。
- **Qwen3-TTS-12Hz 和 MOSS-Nano 每秒 200 个码本 token**，但主干 LLM 每秒只需自回归 12.5 步（Qwen3 靠 MTP 单帧出 16 码本、MOSS 靠 1 层局部 transformer 每帧跑 16 步），主干 KV cache 步数少、首包快。
- "1 秒多少 token"要分两问：**主干 AR 步数**（决定延迟）和**码本 token 总数**（决定 codec 解码量），两列都给了。

**首包延迟（事实，报告自测，非端侧实测）**：Qwen3-TTS-12Hz-0.6B 首包 97 ms、RTF 0.288（内部 vLLM，并发1，arXiv:2601.15621）；MOSS-Nano ONNX 单核 M4 可流式（README）；CosyVoice 报告未给可比端侧首包。

---

## 5. 给 mentor 的小结与下一步

**小结（判断）**：
1. 算子复杂度：**MOSS-Nano（最轻，纯 AR+卷积 codec）< Qwen3-TTS-12Hz（无 flow，多码本+滑窗）< CosyVoice2/3（flow 20 次迭代 + Snake/NSF/iSTFT 声码器）**。CosyVoice **v3 比 v2 对 NPU 略友好**（DiT 纯 transformer 替 U-Net、去 Conformer），但声码器负担相同。
2. 端侧 NPU 最需盯的算子：**flow 的 Euler 迭代 + CFG**（仅 CosyVoice）、**DiT 的 adaLN 调制**（v3）、**iSTFT/FFT**（NPU 常无原生）、**Snake/Mish/SiLU 非线性**、**RNN F0 预测**（串行）、**转置卷积**（部分需拆）、**RMSNorm/Softmax**（需确认覆盖）。
3. token 口径统一为"主干 AR 步/s"和"码本 token/s"两列。

**待确认（需 mentor / 查 HF / 查权重）**：
- CosyVoice3-0.5B 与 Qwen3-TTS-12Hz-0.6B 的 LM 确切层数/头数（源码只给部分默认，【待核对 HF config.json】）。
- MOSS-Nano 实际采样率/帧率；MOSS-Audio-Tokenizer-**Nano** 确切参数量【待核对权重】。
- 三个模型音频侧（声码器/codec/tokenizer）参数量与每秒算力，未逐一加和（权重未下载）。
- **目标芯片/NPU 型号与工具链算子清单**——有了它，"NPU 提示"列才能从判断变确定结论（这是 mentor 说"分析算子"的真正落点）。

**下一步**：拿到目标 NPU 工具链后，把 §2 的"NPU 提示"列改成"支持/不支持/需替换"；逐层加和参数量；按规划 v2"从大到小"把场景价值与竞品痛点补到选型文档（T2/T4）。
