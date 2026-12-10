# TTS 大模型推理算子分析（< 1B，3 个模型）

> 任务：mentor 2026-12-09。本周总结；只列**推理**时的 workflow；列出全部算子（add / layernorm / conv 这类粒度）做成大表；flow 写出计算公式；列 1 秒音频消耗多少 token。模型取 < 1B、支持中文的 2–3 个。
>
> 内容分三类：**事实**（源码 / 论文 / 配置，带出处）、**估算**（按配置推算，标“估算”）、**判断**（标“判断”）。更新日期：2026-12-10（加入板端 NPU 适配列与 flow 基础算子分析）。
>
> 来源：各模型 GitHub 源码、技术报告（arXiv）。模型权重在 Hugging Face / ModelScope，本环境网络未放行，**逐层参数量未逐一加和核对**，层数 / 维度以源码默认配置为准，个别项标【待核对 HF config.json】。

## 0. 选了哪 3 个模型，为什么

正文取 **CosyVoice3-0.5B、Qwen3-TTS-12Hz-0.6B、MOSS-TTS-Nano**，覆盖三类主流做法。CosyVoice 取最新的 **v3**（另有 1.5B 档，超出 < 1B 不选）；其**前代 v2** 作对照放 §1.2，用来说明 flow estimator 从 U-Net 换到 DiT 的算子变化。

| 模型 | 参数（主干 LM） | 架构类别 | 选它的理由 | 源码 / 出处 |
|---|---|---|---|---|
| **CosyVoice3-0.5B** | ~0.5B（另有 1.5B 档超限不选） | LLM + **flow matching(DiT)** + 因果 HiFi-GAN 声码器 | 级联 TTS 最新代表、落地广；带 flow matching 正好写公式；DiT + iSTFT 声码器给出"重算子"样本 | FunAudioLLM/CosyVoice @074ca6d；cosyvoice3.yaml；arXiv:2505.17589 |
| **Qwen3-TTS-12Hz-0.6B-Base** | 0.6B（talker LM） | LLM backbone + **MTP** 多码本 + 因果 codec 解码器（**无 flow / 无 DiT**） | 规划 v2 第 7 页列为竞品；团队已在云道服务器用 Qwen3-TTS 生成数据，可直接实测；主打超低首包（97 ms） | QwenLM/Qwen3-TTS @022e286；arXiv:2601.15621 |
| **MOSS-TTS-Nano** | **0.1B**（LM 主干） | **纯自回归**，Global-Latent + Local Transformer（GPT-2 全局 12 层 + 局部 1 层） | 规划 v2 多处点名的 0.1B 开源参照；唯一 CPU 单核可流式、最接近"端侧 0.1B"目标 | OpenMOSS/MOSS-TTS-Nano @dc75ef9；arXiv:2603.18090 |

三类做法：**flow matching + DiT（CosyVoice3）**、**多码本 RVQ + 因果 codec，无 flow（Qwen3-TTS-12Hz）**、**纯 AR 多码本（MOSS-Nano）**。核心意义：有没有 flow / DiT 这类迭代求解模块、声码器带不带 iSTFT/Snake，直接决定端侧算力和能不能用 NPU。

> **参数量口径（重要）**：上表"参数"都是**主干 LM / talker** 的量级，**音频侧（声码器 / codec / tokenizer）另算、也要跑在端侧**。
> - CosyVoice3："0.5B" = LM；另有 flow(DiT) 模型 + 因果 HiFT 声码器。
> - Qwen3-TTS-12Hz："0.6B" = talker LM；另有说话人编码器、MTP、Code2Wav 解码器。
> - MOSS-Nano："0.1B" = GPT-2 全局主干 + 局部 1 层；另有 MOSS-Audio-Tokenizer-Nano。论文里**完整版** tokenizer 为 ~0.8B / 32 层（arXiv:2603.18090），Nano 版更小但**确切参数未在源码/论文给出【待核对权重】**。
> 判断：比"谁总参数小"更重要的是"音频侧带不带 flow / iSTFT"——这决定端侧算力曲线。
>
> **按 12-10 讨论的预算（ASR + TTS 共约 1B，TTS 约 0.7B）要按总参数核**：CosyVoice3 = LM 0.5B + DiT 约 0.3–0.4B【估算：dim 1024 × 22 层，每层约 14–18·d²】+ 声码器约 0.02B 量级，**总计约 0.8–0.9B，可能超出 0.7B**；Qwen3-TTS-12Hz = 0.6B + codec 解码器【待核】；MOSS-Nano = 0.1B + tokenizer【待核】。

---

## 1. 推理 workflow（只列推理）

记号：文本 token 记 `T_text`；语音帧记 `T`（每秒帧数 = 帧率）；mel 帧记 `T_mel`。

### 1.1 CosyVoice3-0.5B（LLM + flow matching(DiT) + 因果声码器）

源：`cosyvoice/llm/llm.py`、`cosyvoice/flow/flow.py:370`(CausalMaskedDiffWithDiT)、`cosyvoice/flow/DiT/dit.py`、`cosyvoice/hifigan/generator.py`(CausalHiFTGenerator)；配置 `examples/libritts/cosyvoice3/conf/cosyvoice3.yaml`。

```
文本 → 分词(Qwen tokenizer) → 文本 embedding
参考音 → prompt speech token（预先用 speech tokenizer 提）
  ↓
[2] LLM(CosyVoice3LM, Qwen2 系 backbone, 自回归)：输入[sos,文本emb,task_id,prompt语音emb]，
    forward_one_step(带KV cache) → 线性头 → log_softmax
    → RAS 采样 → 语音 token（25 Hz，单码本），直到 eos
    （差异：用 speech_embedding 取 sos/task_id，需 <|endofprompt|> token）
  ↓
[3] Flow 编码：token→input_embedding→PreLookaheadLayer(因果卷积,前瞻3)
    → repeat_interleave 上采样×2(25→50Hz)=条件 μ；xvec→spk_embed_affine=spk
  ↓
[4] Flow matching 解码(CausalConditionalCFM, 见§3)：Euler 10 步×CFG
    → estimator = DiT(dim1024, depth22, heads16) 前向 20 次 → mel(80维,50Hz)
    DiT 块 = AdaLayerNormZero 调制 + 自注意力(RoPE) + GELU FeedForward
  ↓
[5] CausalHiFTGenerator(全因果 HiFT)：mel→CausalConvRNN F0→NSF 正弦源(SineGen)
    →因果上采样[8,5,3]+ResBlock(Snake)→iSTFT(n_fft16/hop4)→24kHz 波形（流式友好）
```

### 1.2 前代对照：CosyVoice2 → CosyVoice3 的算子变化

CosyVoice2-0.5B（`examples/libritts/cosyvoice2/conf/cosyvoice2.yaml`）是 v3 的前代，同为 "LLM + flow matching + HiFi-GAN"，但音频侧算子不同，列此对照说明演进（也是选 v3 的理由）：

| 环节 | CosyVoice2（前代） | CosyVoice3（正文选用） |
|---|---|---|
| 主干 LLM | Qwen2.5-0.5B（Qwen2LM） | Qwen2 系（CosyVoice3LM） |
| Flow 编码器 | **UpsampleConformerEncoder**（6 层相对位置注意力 Conformer） | **PreLookaheadLayer**（因果卷积）+ repeat 上采样，**去掉 Conformer** |
| Flow estimator | Matcha **1D U-Net**（Conv1d / GroupNorm / **Mish** / ResnetBlock1D + 少量自注意力） | **DiT**（22 层：AdaLayerNormZero 调制 + 自注意力 + RoPE + GELU FF） |
| 声码器 | HiFTGenerator | **CausalHiFTGenerator**（Snake/NSF/iSTFT 不变，但全因果，流式友好） |
| CFM / token 率 | Euler 10 步 + CFG 0.7，25 Hz | **相同**（§3 的 flow 公式两版通用） |

判断：**v3 对 NPU 略友好**——估计器从带 GroupNorm/Mish 的 U-Net 换成纯 transformer 的 DiT（NPU 若擅长 attention 更好落），编码器从 Conformer 简化为因果卷积；但 DiT 22 层 + adaLN 调制的注意力量不小，且 iSTFT/Snake 声码器负担两版相同。前代专属算子（GroupNorm、Mish、ResnetBlock1D、相对位置 Conformer）只在 v2 出现，正文算子表不再单列。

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

> √ = 该模型推理用到；空 = 不用。CosyVoice2 的前代专属算子见 §1.2 对照表。
>
> **"板端 NPU 适配"列的依据**：团队板端 INT8 部署流程——INT8 权重 × INT8 数据、INT32 累加，按固定输入尺寸离线编译；原生覆盖卷积 / 反卷积 / ReLU / 逐元素加，其他激活用 PWL 分段线性或查表近似。✅ = 流程明确覆盖；⚠️ = 覆盖但有额外开销或需特殊处理；❓ = 流程未涉及，**待目标 NPU 算子清单确认**。具体到某个算子的结论属判断。

### 2.1 主干 LLM / Transformer 的算子

| 算子 | CosyVoice3 | Qwen3-TTS-12Hz-0.6B | MOSS-Nano(GPT-2) | 板端 NPU 适配（✅ 支持 / ⚠️ 有代价 / ❓ 流程未覆盖） |
|---|---|---|---|---|
| Embedding 查表（文本 / 码本） | √ | √ | √ | ❓查表(gather)不在板端流程内；放CPU或改写为矩阵乘 |
| MatMul / Linear（Q,K,V,O,FFN） | √ | √ | √ | ✅INT8×INT8→INT32累加，权重分通道量化(等价1×1卷积) |
| Add（残差） | √ | √ | √ | ⚠️两路量化参数不同→反量化·浮点加·再量化；每层2次 |
| RMSNorm | √ | √ | — | ❓平方均值+开方+除法；需查表/倒数近似或放CPU |
| LayerNorm | —（DiT 用，见 §2.2） | — | √ | ❓同RMSNorm |
| SwiGLU / SiLU | √ | √ | — | ⚠️SiLU用PWL分段线性近似；门控乘为激活×激活(❓) |
| GELU（gelu_new） | —（DiT FF 用 GELU，见 §2.2） | — | √ | ⚠️PWL分段线性近似 |
| RoPE 旋转位置编码 | √ | √ | √ | ⚠️sin/cos角表可离线预存；与激活逐元素乘 |
| Softmax（注意力） | √ | √ | √ | ❓exp+求和+除法；需查表或放CPU，宜16bit |
| SDPA 注意力（QKᵀ,·V） | √ | √ | √ | ❓激活×激活矩阵乘；两边zp≠0需对称量化或多一倍乘法 |
| GQA（repeat_kv） | √(Qwen2 系，头数待核) | √(16/2,源码默认) | — | ⚠️纯数据复制/reshape |
| KV Cache 读写 | √ | √ | √ | ❓每步变长；板端按固定尺寸编译，需固定窗口/分块 |
| 采样（top-k/p,multinomial,重复惩罚） | √(RAS) | √ | √ | ❓排序+随机数；放CPU |
| argmax / 比较（EOS） | √ | √ | √ | ⚠️自回归逐步累积量化误差；0.6B量化后结束符易失效(规划v2)，主干宜QAT/16bit |

### 2.2 声学生成 / 声码 / codec 解码的算子（差异最大）

| 算子 | CosyVoice3 | Qwen3-TTS-12Hz | MOSS-Nano | 板端 NPU 适配（✅ 支持 / ⚠️ 有代价 / ❓ 流程未覆盖） |
|---|---|---|---|---|
| Conv1d | √ | √ | √ | ✅板端主力算子 |
| CausalConv1d | √(声码器全因果) | √ | √ | ✅左padding；padding值须为量化0，与训练一致 |
| ConvTranspose1d（转置卷积上采样） | √(因果 HiFT) | √(×1920) | √ | ⚠️可真量化；stride≠kernel时累加方式不同，需逐层核对 |
| repeat_interleave 上采样 | √(25→50Hz) | — | — | ✅纯复制 |
| PreLookaheadLayer（因果卷积前瞻） | √ | — | — | ✅卷积 |
| DiT：AdaLayerNormZero 调制（scale/shift/gate） | √(22层) | — | — | ❓x·(1+scale)为激活×激活；含LayerNorm |
| DiT：自注意力 + RoPE + GELU FeedForward | √(22层) | — | — | ❓注意力同主干；GELU用PWL |
| TimestepEmbedding（正弦 + SiLU MLP） | √(DiT) | — | — | ✅每步仅一个标量t，可离线预算 |
| LayerNorm（DiT / codec / tokenizer） | √(DiT) | √(codec8层) | √ | ❓同RMSNorm |
| 滑动窗口注意力（窗=72） | — | √(codec) | — | ❓注意力同主干；固定窗口利于固定尺寸编译 |
| Snake 激活 `x+sin²(αx)/α` | √(因果 HiFT) | — | — | ⚠️周期函数，PWL拟合难；或换LeakyReLU重训 |
| SineGen / NSF 正弦激励源 | √(因果 HiFT) | — | — | ❓cumsum+sin，串行；放CPU/DSP |
| F0 预测（CausalConvRNN） | √ | — | — | ❓RNN循环不在板端流程内 |
| LeakyReLU | √(HiFT) | 可能 | 可能 | ✅ReLU类，两段PWL即可 |
| 反量化 / RVQ 码本 lookup | — | √(16码本) | √(16码本) | ❓查表放CPU或改写为矩阵乘；累加✅ |
| **Euler ODE 迭代（flow matching）** | √(10步×2) | — | — | ✅更新本身只是标量乘+加；代价在estimator跑20次 |
| Classifier-Free Guidance（两路前向加权） | √ | — | — | ✅加权合并=标量乘+加；estimator前向翻倍 |
| iSTFT（逆 STFT, n_fft16/hop4） | √(因果 HiFT) | — | — | ❓无FFT；可改写为固定权重卷积(IDFT基)+重叠相加 |
| 逐元素 add / mul / scale（调制,残差,CFG） | √ | √ | √ | ⚠️乘常量✅；不同量化域相加需反量化 |

**一句话结论（判断）**：
- **三个模型共同的 ❓ 都在 Transformer 部分**：激活 × 激活矩阵乘（注意力）、Softmax、LayerNorm / RMSNorm、自回归循环与变长 KV cache。卷积、反卷积、权重矩阵乘这些主算力部分都在 ✅ 范围内。能否整体上板，取决于目标 NPU 对这几类算子的支持。
- **MOSS-Nano 算子最干净**：Transformer 常规算子 + 卷积 codec，无 flow、无 iSTFT、无 Snake / NSF。
- **Qwen3-TTS-12Hz** 次之：无 flow，多码本 + MTP + 因果 codec；codec 用固定窗口（72）注意力，利于固定尺寸编译。
- **CosyVoice3 ❓ 项最多**：除共同项外，还有 DiT 的 adaLN 调制（激活 × 激活）、Snake、NSF 正弦源、RNN F0、iSTFT；flow 本身的更新只是标量乘加（✅），代价在 DiT 要跑 20 次（见 §3.1）。

---

## 3. Flow 的计算公式（CosyVoice3 的 flow matching；前代 v2 同此）

CosyVoice3 用 **条件流匹配（Conditional Flow Matching, OT-CFM）+ CFG**，推理是解一条 ODE。前代 CosyVoice2 用同一套 CFM，只是 estimator 网络不同（v2=U-Net，v3=DiT），公式通用。另两个模型（Qwen3-TTS-12Hz、MOSS-Nano）**没有 flow / diffusion**。源：`cosyvoice/flow/flow_matching.py`。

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
**每段 mel 的 estimator 前向次数 = 10 × 2 = 20 次**（v3 跑 DiT）。这 20 次迭代是 CosyVoice 端侧算力/延迟的主要来源，也是它和"一步出声"的 Qwen3-TTS-12Hz、MOSS-Nano 最大的区别。

> 对比：Qwen3-TTS-12Hz 的 Code2Wav、MOSS-Nano 的 tokenizer 解码器都是**因果卷积 codec 一次前向出波形**，无迭代；规划 v2 里"边想边说、低首包"更契合它们。（判断）

### 3.1 flow 需要哪些基础算子，板端支不支持

把 §3 的公式拆成算子，flow 由两部分组成：

| 部分 | 算子 | 每段 mel 执行次数 | 板端适配 |
|---|---|---|---|
| ① Euler 更新 `x_{k+1} = x_k + Δt_k·v` | 标量乘 + 逐元素加 | 10 次 | ✅ 基础算子 |
| ② CFG 合并 `v = (1+α)·v_c − α·v_u` | 标量乘 + 逐元素减 | 10 次 | ✅ 基础算子 |
| ③ 时间表 `t_k = 1 − cos(t_raw·π/2)`、时间嵌入 | 只与步号 k 有关 | 离线预算 | ✅ 可预先算好存表 |
| ④ estimator 网络 `v_θ`（CosyVoice3 为 22 层 DiT） | Linear、LayerNorm、自注意力（Softmax、激活 × 激活）、GELU、adaLN 调制 | **20 次**（10 步 × CFG 2 路） | ❓ 同 Transformer 部分，待 NPU 算子清单 |

**结论（判断）**：flow 本身**不需要特殊算子**，迭代更新只是标量乘加，NPU 都支持；真正的问题有两个：
1. **estimator 网络的算子**：CosyVoice3 用 DiT，落在注意力 / 归一化这几类 ❓ 上；若 estimator 换成纯卷积（如前代 v2 的 U-Net 主体是 Conv1d，但含 GroupNorm / Mish），❓ 会变成 ⚠️。
2. **次数**：每段 mel 要跑 20 次 estimator，算力和延迟按 20 倍计；固定步数的循环要么在 CPU 侧调度 20 次 NPU 调用，要么展开编进一个模型。
   降次数的已有做法：去掉 CFG（20 → 10 次）、少步蒸馏（如 MeanFlow 把 16 步降到 4 步）。

---

## 4. Token 消耗：1 秒音频多少 token

> 事实（帧率来自配置/报告）+ 估算（乘法）。"帧率"=主干自回归步数；"码本 token/s"=帧率×每帧码本数。

| 模型 | 采样率 | 帧率（主干 AR 步/s，决定延迟） | 每帧码本数 | **码本 token/秒（决定 codec 解码量）** | 出处 |
|---|---|---|---|---|---|
| CosyVoice3-0.5B（前代 v2 同为 25Hz） | 24kHz | **25** | 1 | **25** | cosyvoice3.yaml token_frame_rate=25 |
| Qwen3-TTS-12Hz-0.6B | 24kHz | **12.5**（其余由 MTP 单帧生成） | 16(1语义+15声学) | **200** | arXiv:2601.15621 §2.2 |
| MOSS-TTS-Nano | 48kHz* | **12.5**（+局部层每帧16步） | 16 | **200** | arXiv:2603.18090；config.py n_vq=16 |

说明：
- **CosyVoice3 每秒只有 25 个语音 token**，但每 token 后要跑 flow（DiT 前向 20 次）+ 声码器，算力不在 token 数上。
- **Qwen3-TTS-12Hz 和 MOSS-Nano 每秒 200 个码本 token**，但主干 LLM 每秒只需自回归 12.5 步（Qwen3 靠 MTP 单帧出 16 码本、MOSS 靠 1 层局部 transformer 每帧跑 16 步），主干 KV cache 步数少、首包快。
- "1 秒多少 token"要分两问：**主干 AR 步数**（决定延迟）和**码本 token 总数**（决定 codec 解码量），两列都给了。

**首包延迟（事实，报告自测，非端侧实测）**：Qwen3-TTS-12Hz-0.6B 首包 97 ms、RTF 0.288（内部 vLLM，并发1，arXiv:2601.15621）；MOSS-Nano ONNX 单核 M4 可流式（README）；CosyVoice 报告未给可比端侧首包。

---

## 5. 小结与下一步

**小结（判断）**：
1. **算子复杂度**：MOSS-Nano（纯自回归 + 卷积 codec）< Qwen3-TTS-12Hz（无 flow，多码本 + 固定窗口注意力 codec）< CosyVoice3（flow 20 次 DiT + Snake / NSF / iSTFT 声码器）。
2. **板端适配**：卷积、反卷积、权重矩阵乘、ReLU、逐元素加属于板端 INT8 流程已覆盖的部分（✅）；三个模型共同的待确认项是**注意力（激活 × 激活矩阵乘、Softmax）、LayerNorm / RMSNorm、自回归循环与变长 KV cache**；CosyVoice3 另有 Snake、NSF、RNN F0、iSTFT。
3. **flow**：更新本身只是标量乘加（✅），代价在 estimator 跑 20 次（§3.1）。
4. **参数预算**：按 TTS 约 0.7B 核总参数，CosyVoice3 含 DiT 后估算约 0.8–0.9B，可能超预算；Qwen3-TTS-12Hz、MOSS-Nano 需补 codec / tokenizer 参数。
5. **实时性 / 全双工**：Qwen3-TTS-12Hz 首包 97 ms（报告自测）、按 4 token（320 ms）一包流式输出，最贴"先半双工、再加打断"的路线；CosyVoice3 双向流式但每段要跑 flow；固定分块输出也更适合板端固定尺寸编译。
6. **token**：统一为"主干 AR 步 / 秒"（决定延迟）与"码本 token / 秒"（决定 codec 解码量）两列。

**待确认**：
- 目标芯片 / 板子的 NPU 算子清单（重点：激活 × 激活矩阵乘、Softmax、LayerNorm / RMSNorm、循环 / 变长、FFT），以及敏感层能否用 16 bit。
- CosyVoice3-0.5B 与 Qwen3-TTS-12Hz-0.6B 的 LM 确切层数 / 头数【待核对 HF config.json】。
- 三个模型音频侧（DiT、声码器、codec、tokenizer）确切参数量，按 0.7B 预算核总量。
- MOSS-Nano 实际采样率 / 帧率。

**下一步**：拿到目标 NPU 算子清单后，把 ❓ 逐项改成"支持 / 不支持 / 需替换"；补齐各模型总参数；在服务器上实测首包延迟与 RTF。
