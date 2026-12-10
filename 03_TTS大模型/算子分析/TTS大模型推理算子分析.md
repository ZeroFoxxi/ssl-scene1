# TTS 大模型推理算子分析（< 1B，3 个模型）

> 任务：mentor 2026-12-09。本周总结；只列**推理**时的 workflow；列出全部算子（add / layernorm / conv 这类粒度）做成大表；flow 写出计算公式；列 1 秒音频消耗多少 token。模型取 < 1B、支持中文的 2–3 个。
>
> 内容分三类：**事实**（源码 / 论文 / 配置，带出处）、**估算**（按配置推算，标“估算”）、**判断**（标“判断”）。更新日期：2026-12-10。
>
> 来源：各模型 GitHub 源码、技术报告（arXiv）。层数 / 维度以源码默认配置为准，逐层参数量未用权重逐一加和，相关项标【待核对权重】。MOSS-Nano 的模型代码随权重发布、不在 GitHub 仓库，其 tokenizer 内部算子标【待核】。

## 0. 选了哪 3 个模型，为什么

正文取 **CosyVoice3-0.5B、Qwen3-TTS-12Hz-0.6B、MOSS-TTS-Nano**，覆盖三类主流做法。CosyVoice 取最新的 **v3**（另有 1.5B 档，超出 < 1B 不选）；其**前代 v2** 作对照放 §1.2，用来说明 flow estimator 从 U-Net 换到 DiT 的算子变化。

| 模型 | 参数（主干 LM） | 架构类别 | 选它的理由 | 源码 / 出处 |
|---|---|---|---|---|
| **CosyVoice3-0.5B** | ~0.5B（另有 1.5B 档超限不选） | LLM + **flow matching(DiT)** + 因果 HiFi-GAN 声码器 | 级联 TTS 最新代表、落地广；带 flow matching 正好写公式；DiT + STFT/iSTFT 声码器给出"重算子"样本 | FunAudioLLM/CosyVoice @074ca6d；cosyvoice3.yaml；arXiv:2505.17589 |
| **Qwen3-TTS-12Hz-0.6B-Base** | 0.6B（talker LM） | LLM talker + **MTP 码本预测器** + 因果 codec 解码器（**无 flow / 无 DiT**） | 规划 v2 第 7 页列为竞品；团队已在云道服务器用 Qwen3-TTS 生成数据，可直接实测；主打超低首包（97 ms） | QwenLM/Qwen3-TTS @022e286；arXiv:2601.15621 |
| **MOSS-TTS-Nano** | **0.1B**（LM 主干） | **纯自回归**，Global-Latent + Local Transformer（GPT-2 全局 12 层 + 局部 1 层） | 规划 v2 多处点名的 0.1B 开源参照；唯一 CPU 单核可流式、最接近"端侧 0.1B"目标 | OpenMOSS/MOSS-TTS-Nano @dc75ef9；arXiv:2603.18090 |

三类做法：**flow matching + DiT（CosyVoice3）**、**多码本 RVQ + 因果 codec，无 flow（Qwen3-TTS-12Hz）**、**纯 AR 多码本（MOSS-Nano）**。核心意义：有没有 flow / DiT 这类迭代求解模块、声码器 / codec 用什么激活（Snake 类周期激活）和要不要 STFT / iSTFT，直接决定端侧算力和能不能用 NPU。

> **参数量口径（重要）**：上表"参数"都是**主干 LM / talker** 的量级，**音频侧（声码器 / codec / tokenizer）另算、也要跑在端侧**。
> - CosyVoice3："0.5B" = LM；另有 flow(DiT) 模型 + 因果 HiFT 声码器。
> - Qwen3-TTS-12Hz："0.6B" = talker LM；另有说话人编码器、MTP、Code2Wav 解码器。
> - MOSS-Nano："0.1B" = GPT-2 全局主干 + 局部 1 层；另有 MOSS-Audio-Tokenizer-Nano。论文里**完整版** tokenizer 为 ~0.8B / 32 层（arXiv:2603.18090），Nano 版更小但**确切参数未在源码/论文给出【待核对权重】**。
> 判断：比"谁总参数小"更重要的是"音频侧带不带 flow / iSTFT"——这决定端侧算力曲线。
>
> **按 12-10 讨论的预算（ASR + TTS 共约 1B，TTS 约 0.7B）要按总参数核**：CosyVoice3 = LM 0.5B + DiT 约 0.33B【估算：dim 1024 × 22 层，每层注意力 4d² + FFN 4d² + adaLN 6d² = 14d²】+ 声码器约 0.02B 量级，**总计约 0.85B，可能超出 0.7B**；Qwen3-TTS-12Hz = 0.6B + codec 解码器约 0.19B【估算：源码默认配置，8 层 transformer + 卷积上采样】，若 0.6B 只指 talker 则总计约 0.8B；MOSS-Nano = 0.1B + tokenizer（完整版约 0.8B，Nano 版更小）【待核】。**按最坏情况，三者总参数也都 < 1B【估算】**，满足"< 1B"；但只有 MOSS-Nano 明确在 0.7B 以内。

---

## 1. 推理 workflow（只列推理）

记号：文本 token 记 `T_text`；语音帧记 `T`（每秒帧数 = 帧率）；mel 帧记 `T_mel`。

### 1.1 CosyVoice3-0.5B（LLM + flow matching(DiT) + 因果声码器）

源：`cosyvoice/llm/llm.py`、`cosyvoice/flow/flow.py:370`(CausalMaskedDiffWithDiT)、`cosyvoice/flow/DiT/dit.py`、`cosyvoice/hifigan/generator.py`(CausalHiFTGenerator)；配置 `examples/libritts/cosyvoice3/conf/cosyvoice3.yaml`。

```
[0] 参考音（克隆新音色时一次，可离线）→ CAM++ 说话人向量 + speech tokenizer 提 prompt token + prompt mel
[1] 文本 → 文本正则化 → 分词(Qwen tokenizer) → 文本 embedding
  ↓
[2] LLM(CosyVoice3LM, Qwen2 系 backbone, hidden 896, 自回归)：输入[sos,文本emb,task_id,prompt语音emb]，
    forward_one_step(带KV cache) → 线性头 → log_softmax
    → RAS 采样 → 语音 token（25 Hz，单码本 6561 类），直到 eos
  ↓
[3] Flow 编码：token→input_embedding→PreLookaheadLayer(因果卷积,前瞻3,LeakyReLU)
    → repeat_interleave 上采样×2(25→50Hz)=条件 μ；xvec→spk_embed_affine=spk
  ↓
[4] Flow matching 解码(CausalConditionalCFM, 见§3)：Euler 10 步×CFG
    → estimator = DiT(dim1024, depth22, heads16) 前向 20 次 → mel(80维,50Hz)
    DiT 输入 = Linear(拼接[x,cond,μ,spk]) + 分组因果卷积位置编码(Conv1d+Mish)
    DiT 块 = AdaLayerNormZero 调制 + 自注意力(RoPE) + GELU FeedForward
  ↓
[5] CausalHiFTGenerator(全因果 HiFT)：
    mel → F0 预测(5×[Conv1d+ELU] → Linear → abs) → NSF 正弦源(SineGen: cumsum+sin; Linear+Tanh)
    → 正弦源做 STFT(n_fft16/hop4) 作为条件
    → 因果转置卷积上采样[8,5,3] + ResBlock(Snake) + LeakyReLU → conv_post
    → 幅度 exp(·)、相位 sin(·) → iSTFT → clamp → 24kHz 波形（流式友好）
```

### 1.2 前代对照：CosyVoice2 → CosyVoice3 的算子变化

CosyVoice2-0.5B（`examples/libritts/cosyvoice2/conf/cosyvoice2.yaml`）是 v3 的前代，同为 "LLM + flow matching + HiFi-GAN"，但音频侧算子不同，列此对照说明演进（也是选 v3 的理由）：

| 环节 | CosyVoice2（前代） | CosyVoice3（正文选用） |
|---|---|---|
| 主干 LLM | Qwen2.5-0.5B（Qwen2LM） | Qwen2 系（CosyVoice3LM） |
| Flow 编码器 | **UpsampleConformerEncoder**（6 层相对位置注意力 Conformer） | **PreLookaheadLayer**（因果卷积）+ repeat 上采样，**去掉 Conformer** |
| Flow estimator | Matcha **1D U-Net**（Conv1d / GroupNorm / **Mish** / ResnetBlock1D + 少量自注意力） | **DiT**（22 层：AdaLayerNormZero 调制 + 自注意力 + RoPE + GELU FF；输入端分组卷积 + Mish） |
| 声码器 | HiFTGenerator | **CausalHiFTGenerator**（Snake / NSF / STFT / iSTFT 不变，但全因果，流式友好） |
| CFM / token 率 | Euler 10 步 + CFG 0.7，25 Hz | **相同**（§3 的 flow 公式两版通用） |

判断：**v3 对 NPU 略友好**——估计器从带 GroupNorm 的 U-Net 换成以 transformer 为主的 DiT（NPU 若擅长 attention 更好落；Mish 仍留在 DiT 输入端的位置卷积里），编码器从 Conformer 简化为因果卷积；但 DiT 22 层 + adaLN 调制的注意力量不小，且 STFT / iSTFT / Snake 声码器负担两版相同。前代专属算子（GroupNorm、ResnetBlock1D、相对位置 Conformer）只在 v2 出现，正文算子表不再单列。

### 1.3 Qwen3-TTS-12Hz-0.6B-Base

源：arXiv:2601.15621 §2.2/§3.1；`qwen_tts/core/models/modeling_qwen3_tts.py`、`core/tokenizer_12hz/`。

```
[0] 参考音（克隆新音色时一次）→ mel → 说话人编码器(ECAPA 式：Conv1d/Res2Net/SE/注意力统计池化) → speaker embedding
    （ICL 克隆模式另用 codec 编码器把参考音编成参考码本）
[1] 文本 → 分词
  ↓
[2] Talker(Qwen3 系 LM, 自回归；层数以权重 config 为准【待核】)：
    文本 token 与码本 token 组成双轨输入；每步预测第 0 个码本，带 KV cache
  ↓
[3] MTP 码本预测器(源码默认 5 层小 transformer)：以 talker 隐状态 + 第 0 码本为输入，
    **在帧内自回归**逐个生成第 1~15 码本 → 每帧 16 码本, 12.5 Hz
  ↓
[4] Code2Wav(Qwen-TTS-Tokenizer-12Hz 解码器, 纯左上下文因果流式)：
    16 码本 → 码本查表求和 → 因果 Conv1d → 8 层 transformer(RMSNorm/SwiGLU/滑窗 72 注意力/LayerScale)
    → 2×[转置卷积×2 + ConvNeXt(深度卷积/LayerNorm/GELU)]
    → 4×[SnakeBeta + 转置卷积(×8,×5,×4,×3) + 3 个残差单元(SnakeBeta + 空洞因果卷积 1/3/9)]
    → SnakeBeta → Conv1d → clamp → 24kHz 波形（总上采样 ×1920）
    每帧=80ms；一个包=4 帧=320ms。无 flow / 无 DiT / 无独立声码器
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
[3] MOSS-Audio-Tokenizer-Nano 解码器：16码本→反量化→Transformer+卷积上采样→波形【内部算子待核对权重代码】
    (README:48kHz/双声道；报告通用 tokenizer 24kHz/12.5fps)。纯AR，无flow/无diffusion
```

### 1.5 三个模型的推理步骤汇总（每 1 秒音频）

![三个模型的推理流程与板端初判](图/推理流程_板端初判.png)

| 模型 | 步骤 | 模块 | 输入 → 输出 | 主要基础算子 | 每1秒音频执行次数 |
|---|---|---|---|---|---|
| CosyVoice3 | 0(可离线) | 参考音处理(克隆时一次) | 参考音 → 说话人向量 + prompt语音token + prompt mel | 见“参考音与前端”表 | 每个音色一次;固定音色可预存 |
| — | 1 | 文本前端(CPU) | 文本 → 文本正则化 → 分词id | 规则/查表(CPU) | 每句一次 |
| — | 2 | LLM 自回归(Qwen2系) | [文本emb, prompt token] → 语音token(单码本,6561类) | Embedding、Linear、RMSNorm、RoPE、注意力(QKᵀ/Softmax/PV)、SwiGLU、Add、KV cache、采样 | 25步(每步1个token) |
| — | 3 | Flow编码 | 语音token → 条件μ(80维,50Hz) | Embedding、因果Conv1d(PreLookahead)、LeakyReLU、repeat上采样×2、Linear(说话人投影) | 每块1次 |
| — | 4 | Flow matching 解码 | 噪声x₀ + μ + 说话人 + prompt mel → mel(80维,50Hz) | Euler更新(标量乘+加)、CFG合并;estimator=DiT:Linear、LayerNorm、adaLN调制(乘)、RoPE、注意力、GELU、分组Conv1d+Mish | DiT前向20次/段(10步×CFG2);每次处理当段全部mel帧 |
| — | 5 | 因果HiFT声码器 | mel → 24kHz波形 | F0预测(Conv1d+ELU+Linear+abs)→NSF正弦源(cumsum、sin、Linear、Tanh)→STFT→转置卷积上采样(8,5,3)+ResBlock(Snake、Conv1d)+LeakyReLU→exp/sin→iSTFT→clamp | 1次前向(50 mel帧→24000点) |
| Qwen3-TTS-12Hz | 0(可离线) | 参考音处理(克隆时一次) | 参考音 → mel → 说话人向量;(ICL模式另需codec编码器得参考码本) | 见“参考音与前端”表 | 每个音色一次 |
| — | 1 | 文本前端 | 文本 → 分词id | 查表(CPU) | 每句一次 |
| — | 2 | Talker 自回归(Qwen3系) | 文本+码本双轨 → 每帧第0码本 | Embedding、Linear、RMSNorm(含QK-norm)、RoPE、注意力、SwiGLU、Add、KV cache、采样 | 12.5步 |
| — | 3 | MTP码本预测器(小transformer,自回归) | talker隐状态+第0码本 → 第1~15码本 | 同上(5层,源码默认);每帧内逐个码本生成 | 12.5×15=187.5步 |
| — | 4 | Codec解码器(因果流式) | 16码本 → 24kHz波形 | 码本查表+求和、因果Conv1d、8层transformer(RMSNorm/SwiGLU/滑窗72注意力/LayerScale)、ConvNeXt(深度卷积/LayerNorm/GELU/Linear)、转置卷积(总×1920)、SnakeBeta、clamp | 1次前向(12.5帧→24000点);每包4帧=320ms |
| MOSS-TTS-Nano | 0(可离线) | 参考音处理(克隆时一次) | 参考音 → 音频tokenizer编码 → 参考码本 | tokenizer编码器【待核对权重代码】 | 每个音色一次 |
| — | 1 | 文本前端 | 文本 → 正则化 → 分词id | 规则/查表(CPU) | 每句一次 |
| — | 2 | 全局transformer 自回归(GPT-2式,12层) | 文本+参考码本 → 每帧1个隐状态 | Embedding、Linear、LayerNorm、RoPE、注意力、GELU、Add、KV cache | 12.5步 |
| — | 3 | 局部transformer 自回归(1层) | 帧隐状态 → 16个码本 | 同上 + 采样 | 12.5×16=200步 |
| — | 4 | 音频tokenizer解码 | 16码本 → 波形 | 码本查表+求和、transformer、卷积上采样【具体算子待核对权重代码】 | 1次前向 |

---

## 2. 算子大表（推理期，基础算子粒度）

> 一行一个基础算子（add / layernorm / conv 这一级），附计算公式；三列写它在各模型**用在哪个模块**；空（—）= 该模型不用。CosyVoice2 的前代专属算子见 §1.2。
>
> **"板端 NPU 初判"列是初判，不是目标 NPU 的结论**：目标芯片的算子清单还没拿到，这一列按团队已有的板端 INT8 部署流程推断——INT8 权重 × INT8 数据、INT32 累加，按固定输入尺寸离线编译；流程文档直接写到的只有卷积 / 反卷积 / ReLU / 逐元素加、其他激活用 PWL 分段线性或查表近似。✅ = 流程已覆盖（或可直接归到已覆盖的算子，如 Linear 视作 1×1 卷积）；⚠️ = 覆盖但有额外开销或需特殊处理；❓ = 流程未涉及。**全部待目标 NPU 算子清单确认**；具体到某个算子的结论属判断。

### 2.1 推理主链路（每句都跑）

![算子×模型矩阵与板端初判](图/算子矩阵_板端初判.png)

| 类别 | 基础算子 | 计算公式 | CosyVoice3 用在哪 | Qwen3-TTS-12Hz 用在哪 | MOSS-Nano 用在哪 | 板端NPU初判(按团队INT8部署流程;✅流程已覆盖/⚠️有代价/❓未覆盖) |
|---|---|---|---|---|---|---|
| 矩阵乘 | Linear / MatMul(激活×权重) | y = W·x + b | LLM的QKVO与FFN;DiT;输出头 | talker、MTP、codec transformer;ConvNeXt点卷积 | 全局/局部transformer;输出头 | ✅INT8×INT8→INT32累加;权重分通道量化(等价1×1卷积) |
| — | MatMul(激活×激活:Q·Kᵀ、P·V) | S = Q·Kᵀ/√d;O = softmax(S)·V | LLM、DiT自注意力 | talker、MTP、codec(滑窗72)注意力 | 全局/局部注意力 | ❓两边都是激活,zp≠0时多一倍乘法;需对称量化 |
| 卷积 | Conv1d(含因果、空洞、1×1) | y[o,t] = Σ_c Σ_k W[o,c,k]·x[c, t·s + k·d] + b(因果:只用t及以前) | PreLookahead;F0预测5层;HiFT ResBlock;conv_post | codec解码:pre_conv、残差单元(空洞1/3/9)、输出层 | tokenizer解码【待核】 | ✅板端主力算子;因果左padding值须为量化0 |
| — | 分组/深度Conv1d | 同Conv1d,但每个输出通道只看本组输入通道(深度卷积:每组1通道) | DiT位置卷积(分组) | ConvNeXt深度卷积(k=7) | — | ⚠️卷积类;分组数是否原生支持需确认 |
| — | ConvTranspose1d(转置卷积上采样) | y[t·s + k] += W[k]·x[t](每个输入点乘核后按步长s错位叠加) | HiFT上采样×8,×5,×3 | codec上采样×2,×2,×8,×5,×4,×3(总×1920) | tokenizer解码【待核】 | ⚠️可真量化;stride≠kernel时累加方式不同,需逐层核对 |
| — | Pad(零/反射) | 两端补0,或镜像复制边界样点 | 因果左pad;ReflectionPad1d | 因果左pad | — | ✅零pad;⚠️反射pad为数据搬移 |
| 归一化 | RMSNorm | y = x / √(mean(x²) + ε) · γ | LLM每层2次 | talker、MTP、codec transformer;QK-norm | — | ❓平方均值+开方+除法;需查表/倒数近似或放CPU |
| — | LayerNorm | y = (x − μ) / √(σ² + ε) · γ + β | DiT每层2次(无仿射) | ConvNeXt块 | 全局/局部transformer | ❓同RMSNorm(多一次减均值) |
| 激活 | SiLU(x·sigmoid(x)) | SiLU(x) = x·σ(x),σ(x)=1/(1+e^(−x));SwiGLU = W₂·(SiLU(W₁x) ⊙ W₃x) | LLM的SwiGLU;DiT时间嵌入与adaLN的MLP | talker/MTP/codec的SwiGLU | — | ⚠️PWL分段线性近似 |
| — | GELU | x·Φ(x) ≈ 0.5x·(1 + tanh(√(2/π)·(x + 0.044715x³))) | DiT FeedForward | ConvNeXt | 全局/局部FFN | ⚠️PWL分段线性近似 |
| — | Mish | x·tanh(ln(1 + eˣ)) | DiT位置卷积 | — | — | ⚠️PWL分段线性近似 |
| — | ELU | x(x>0);α·(eˣ − 1)(x≤0) | F0预测 | — | — | ⚠️PWL分段线性近似 |
| — | LeakyReLU | max(x, a·x),a=0.1(HiFT)/0.01(Flow编码) | Flow编码、HiFT | — | — | ✅ReLU类,两段线性 |
| — | Snake / SnakeBeta(x+sin²(αx)/β) | Snake:x + sin²(αx)/α;SnakeBeta:x + sin²(αx)/β(α、β每通道可学) | HiFT ResBlock(Snake) | codec解码全程(SnakeBeta) | 【待核】 | ⚠️周期函数,PWL拟合难;或换LeakyReLU重训 |
| — | Tanh | (eˣ − e^(−x)) / (eˣ + e^(−x)) | NSF源合成 | — | — | ⚠️PWL分段线性近似 |
| 非线性数学 | Softmax(exp+求和+除法) | pᵢ = e^(xᵢ − max x) / Σⱼ e^(xⱼ − max x) | LLM、DiT注意力;采样前 | 注意力;采样前 | 注意力;采样前 | ❓需查表或放CPU,宜16bit |
| — | Exp | 幅度 = e^x | HiFT输出幅度exp(·) | — | — | ⚠️查表近似 |
| — | Sin / Cos | RoPE:[x₁,x₂]→[x₁cosθ − x₂sinθ, x₁sinθ + x₂cosθ],θ = pos·10000^(−2i/d) | RoPE角表;时间嵌入;NSF正弦源;HiFT相位 | RoPE角表;SnakeBeta内的sin | RoPE角表 | ⚠️RoPE、时间嵌入可离线存表;运行时sin需查表 |
| — | Cumsum(累加) | y_t = Σ_(τ≤t) x_τ;NSF相位 φ_t = 2π·Σ f0_τ / fs,源 = sin(φ_t) | NSF正弦源相位累加 | — | — | ❓逐点串行;放CPU/DSP |
| — | Abs / Clamp | \|x\|;min(max(x, −a), a) | F0输出abs;波形限幅clamp | 波形限幅clamp | — | ✅可由ReLU/饱和实现(判断) |
| 逐元素 | Add(残差、偏置、码本求和) | y = x₁ + x₂ | 每层残差2次;CFG | 每层残差2次;多码本求和 | 每层残差2次 | ⚠️两路量化参数不同→反量化·浮点加·再量化 |
| — | Mul(激活×激活:门控、调制、旋转) | y = x₁ ⊙ x₂;adaLN:LN(x)·(1 + scale) + shift,输出再 ·gate | SwiGLU门;adaLN x·(1+scale)、gate;RoPE | SwiGLU门;RoPE | RoPE | ❓激活×激活逐元素乘 |
| — | Mul/Add(×常量:缩放、Euler、CFG) | y = c·x + b(c为常数或每步固定标量) | Euler更新;CFG合并;注意力1/√d | LayerScale;注意力1/√d | 注意力1/√d | ✅可折进量化scale |
| 数据搬移 | Embedding查表(gather) | y = E[id, :](取表中第id行) | 文本/语音token嵌入 | 文本/码本嵌入;codec码本反量化 | 文本/码本嵌入;tokenizer码本 | ❓查表不在板端流程内;放CPU或改写为矩阵乘 |
| — | Concat / Split / Chunk | 按某一维拼接 / 切开,不做计算 | DiT输入拼接;adaLN拆6份;STFT实虚拼接 | 文本+码本双轨拼接 | 【待核】 | ⚠️拼接两路量化参数需对齐 |
| — | Reshape / Transpose | 只改数据排布,不做计算 | 多头拆分;通道/时间转置 | 同左 | 同左 | ⚠️数据搬移,增加访存 |
| — | Repeat(复制上采样、GQA) | y[t] = x[⌊t/r⌋](每帧复制r次) | token→mel ×2;GQA repeat_kv;说话人广播 | GQA repeat_kv(16/2) | — | ✅纯复制 |
| — | KV cache读写 | K = [K_past; k_t],V = [V_past; v_t](每步追加一行) | LLM每步 | talker、MTP每步 | 全局/局部每步 | ❓每步变长;板端固定尺寸编译需固定窗口/分块 |
| 频域 | STFT | X[f,m] = Σ_n x[n + mH]·w[n]·e^(−j2πfn/N),N=16,H=4 | HiFT对NSF源做STFT(n_fft16,hop4) | — | — | ❓无FFT;可改写为固定权重卷积(DFT基) |
| — | iSTFT | x[n] = Σ_m w[n − mH]·IDFT(X[:,m])[n − mH] / Σ_m w²[n − mH] | HiFT输出(n_fft16,hop4) | — | — | ❓同上;卷积(IDFT基)+重叠相加 |
| 控制与采样 | 采样(Top-k/Top-p、随机抽样、重复惩罚) | p = softmax(logits / T),只保留前k个或累计概率≤p的候选,再按p抽样 | LLM每步(RAS) | talker、MTP每步 | 全局/局部每步 | ❓排序+随机数;放CPU |
| — | Argmax / 比较(停止符) | id = argmax(logits);id == EOS 则停止 | LLM判停 | talker判停 | 判停 | ⚠️量化误差逐步累积,停止符易失效;主干宜QAT/16bit |
| — | 随机数(高斯噪声) | x₀ ~ N(0, I) | flow初始噪声x₀;NSF噪声 | — | — | ❓放CPU生成或预存 |
| — | 循环控制(自回归/固定步迭代) | 自回归:token_(t+1) = f(token_(≤t));Euler迭代见“flow公式”表 | LLM 25步/秒;Euler 10步×CFG2 | talker 12.5步/秒;MTP每帧15步 | 全局12.5步/秒;局部每帧16步 | ❓CPU调度多次NPU调用,或固定步展开编译 |

共 34 个基础算子：✅ 7 / ⚠️ 14 / ❓ 13（按每行首个标记计）。

### 2.2 参考音与前端（声音克隆时跑一次；固定音色可离线预存）

| 模型 | 环节 | 做什么 | 主要算子 | 何时运行 | 板端NPU初判 |
|---|---|---|---|---|---|
| CosyVoice3 | 文本正则化 | 数字/符号读法、分句(wetext或ttsfrd) | 规则匹配、查表 | 每句 | CPU |
| — | 说话人向量(CAM++,ONNX) | 参考音 → kaldi fbank(80维) → 192维说话人向量 | STFT/fbank;卷积网络(Conv、BN、ReLU为主)【据CAM++公开结构,待核ONNX】 | 克隆新音色时一次 | ❓fbank需FFT;卷积部分✅(BN可折进卷积) |
| — | 参考音语音token(speech tokenizer v3,ONNX) | 参考音 → whisper log-mel(128维) → prompt token(25Hz) | STFT、log;transformer编码器【待核ONNX】 | 克隆新音色时一次 | ❓FFT、log;transformer同主干 |
| — | 参考音mel | 参考音 → 80维mel(n_fft1920,hop480)作flow的prompt | STFT、mel滤波矩阵乘、log | 克隆新音色时一次 | ❓FFT;mel矩阵乘✅ |
| Qwen3-TTS-12Hz | 说话人编码器 | 参考音 → mel → 说话人向量 | STFT、sqrt;Conv1d、ReLU、Res2Net、SE(Sigmoid)、注意力统计池化(Tanh、Softmax、sqrt) | 克隆新音色时一次 | ❓FFT、sqrt、Softmax;卷积✅;Sigmoid/Tanh⚠️PWL |
| — | codec编码器(ICL克隆模式) | 参考音 → 参考码本 | 卷积+transformer编码(基于Mimi)【待核】 | 克隆新音色时一次 | 卷积✅;transformer同主干 |
| MOSS-TTS-Nano | 文本正则化 | 规则清洗 | 规则匹配 | 每句 | CPU |
| — | 音频tokenizer编码 | 参考音 → 参考码本 | 【待核对权重代码】 | 克隆新音色时一次 | 【待核】 |

**一句话结论（判断）**：
- **三个模型共同的 ❓ 都在 Transformer 和自回归部分**：激活 × 激活（注意力矩阵乘、门控 / 旋转逐元素乘）、Softmax、LayerNorm / RMSNorm、Embedding 查表、变长 KV cache、采样与循环控制。卷积、反卷积、权重矩阵乘这些主算力部分在 ✅ / ⚠️ 范围内。能否整体上板，取决于目标 NPU 对这几类算子的支持。
- **Snake 类周期激活两家都有**：CosyVoice3 的 HiFT 用 Snake，Qwen3-TTS-12Hz 的 codec 解码器全程用 SnakeBeta；PWL 拟合难，是声码 / codec 端的共同难点。
- **CosyVoice3 独有的难点**：flow 的 DiT 要跑 20 次、STFT / iSTFT（板端无 FFT）、NSF 正弦源的 cumsum 串行、随机噪声；激活种类也最多（SiLU / GELU / Mish / ELU / LeakyReLU / Snake / Tanh）。
- **Qwen3-TTS-12Hz**：无 flow、无 FFT；但每帧除 talker 一步外，MTP 还要自回归 15 步（每秒约 188 步小模型）。
- **MOSS-Nano 主干最小**（GPT-2 式 12 层 + 局部 1 层）；tokenizer 解码器内部算子【待核对权重代码】。
- **实时克隆**（12-10 电话提到）会把 §2.2 的参考音处理搬上板，新增 FFT / mel 提取；固定音色则可离线。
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
| ④ 初始噪声 `x_0 ~ N(0,I)` | 高斯随机数 | 1 次 | ❓ 放 CPU 生成或预存 |
| ⑤ estimator 网络 `v_θ`（CosyVoice3 为 22 层 DiT） | Linear、LayerNorm、adaLN 调制（激活 × 激活乘）、RoPE、自注意力（Softmax、激活 × 激活矩阵乘）、GELU、分组 Conv1d + Mish | **20 次**（10 步 × CFG 2 路） | ❓ 同 Transformer 部分，待 NPU 算子清单 |

**结论（判断）**：flow 本身**不需要特殊算子**，迭代更新只是标量乘加，NPU 都支持（初始噪声放 CPU 生成即可）；真正的问题有两个：
1. **estimator 网络的算子**：CosyVoice3 用 DiT，落在注意力 / 归一化这几类 ❓ 上；若 estimator 换成纯卷积（如前代 v2 的 U-Net 主体是 Conv1d，但含 GroupNorm / Mish），❓ 会变成 ⚠️。
2. **次数**：每段 mel 要跑 20 次 estimator，算力和延迟按 20 倍计；固定步数的循环要么在 CPU 侧调度 20 次 NPU 调用，要么展开编进一个模型。
   降次数的已有做法：去掉 CFG（20 → 10 次）、少步蒸馏（如 MeanFlow 把 16 步降到 4 步）。

---

## 4. Token 消耗：1 秒音频多少 token

> 事实（帧率来自配置/报告）+ 估算（乘法）。"帧率"=主干自回归步数；"码本 token/s"=帧率×每帧码本数。

| 模型 | 采样率 | 帧率（主干 AR 步/s，决定延迟） | 帧内小模型步/s | 每帧码本数 | **码本 token/秒（决定 codec 解码量）** | 出处 |
|---|---|---|---|---|---|---|
| CosyVoice3-0.5B（前代 v2 同为 25Hz） | 24kHz | **25** | 无（另有 flow：DiT 前向 20 次 / 段） | 1 | **25** | cosyvoice3.yaml token_frame_rate=25 |
| Qwen3-TTS-12Hz-0.6B | 24kHz | **12.5** | MTP 12.5×15 = 187.5 | 16(1语义+15声学) | **200** | arXiv:2601.15621 §2.2；modeling_qwen3_tts.py |
| MOSS-TTS-Nano | 48kHz* | **12.5** | 局部层 12.5×16 = 200 | 16 | **200** | arXiv:2603.18090；config.py n_vq=16 |

说明：
- **CosyVoice3 每秒只有 25 个语音 token**，但每 token 后要跑 flow（DiT 前向 20 次）+ 声码器，算力不在 token 数上。
- **Qwen3-TTS-12Hz 和 MOSS-Nano 每秒 200 个码本 token**，但主干 LLM 每秒只需自回归 12.5 步，主干 KV cache 步数少、首包快；其余码本由帧内小模型逐个生成（Qwen3 的 MTP 每帧 15 步、MOSS 的 1 层局部 transformer 每帧 16 步），这部分步数也要算进端侧延迟。
- "1 秒多少 token"要分两问：**主干 AR 步数**（决定延迟）和**码本 token 总数**（决定 codec 解码量），两列都给了。

**首包延迟（事实，报告自测，非端侧实测）**：Qwen3-TTS-12Hz-0.6B 首包 97 ms、RTF 0.288（内部 vLLM，并发1，arXiv:2601.15621）；MOSS-Nano ONNX 单核 M4 可流式（README）；CosyVoice 报告未给可比端侧首包。

---

## 5. 小结与下一步

**小结（判断）**：
1. **算子复杂度**：MOSS-Nano（主干最小，tokenizer 待核）< Qwen3-TTS-12Hz（无 flow、无 FFT；MTP 帧内 15 步 + SnakeBeta codec）< CosyVoice3（flow 20 次 DiT + Snake / NSF / STFT / iSTFT 声码器，激活种类最多）。
2. **板端适配**：卷积、反卷积、权重矩阵乘、ReLU、逐元素加属于板端 INT8 流程已覆盖的部分（✅）；三个模型共同的待确认项是**注意力（激活 × 激活矩阵乘、Softmax）、LayerNorm / RMSNorm、自回归循环与变长 KV cache**；Snake 类激活（CosyVoice3、Qwen3 都有）PWL 难拟合；CosyVoice3 另有 STFT / iSTFT、NSF 的 cumsum、随机噪声。
3. **flow**：更新本身只是标量乘加（✅），代价在 estimator 跑 20 次（§3.1）。
4. **参数预算**：三者总参数都 < 1B【估算】；按 TTS 约 0.7B 核，CosyVoice3 约 0.85B、Qwen3-TTS-12Hz 约 0.8B（若 0.6B 只指 talker）可能超，MOSS-Nano 在预算内。
5. **实时性 / 全双工**：Qwen3-TTS-12Hz 首包 97 ms（报告自测）、按 4 token（320 ms）一包流式输出，最贴"先半双工、再加打断"的路线；CosyVoice3 双向流式但每段要跑 flow；固定分块输出也更适合板端固定尺寸编译。
6. **token**：统一为"主干 AR 步 / 秒"（决定延迟）与"码本 token / 秒"（决定 codec 解码量）两列。

**待确认**：
- 目标芯片 / 板子的 NPU 算子清单（重点：激活 × 激活乘、Softmax、LayerNorm / RMSNorm、Snake 类周期激活、查表、循环 / 变长、FFT），以及敏感层能否用 16 bit。
- 各模型确切层数 / 头数（当前为源码默认值）【待核对权重 config.json】；MOSS-Nano tokenizer 内部算子【待核对权重代码】。
- 三个模型音频侧（DiT、声码器、codec、tokenizer）确切参数量，按 0.7B 预算核总量。
- MOSS-Nano 实际采样率 / 帧率。

**下一步**：拿到目标 NPU 算子清单后，把初判列（含 ✅ / ⚠️）逐项核实，❓ 逐项改成"支持 / 不支持 / 需替换"；补齐各模型总参数；在服务器上实测首包延迟与 RTF。
