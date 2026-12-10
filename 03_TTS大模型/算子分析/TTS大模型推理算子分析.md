# TTS 大模型推理算子分析（3 个模型）

> 任务：mentor 2026-12-09。本周总结；只列**推理**时的 workflow；列出全部算子（add / layernorm / conv 这类粒度）做成大表；flow 写出计算公式；列 1 秒音频消耗多少 token。模型取 < 1B、支持中文的 2–3 个。
>
> 内容分三类：**事实**（config / 源码 / 论文，带出处）、**估算**（按配置推算，标“估算”）、**判断**（标“判断”）。更新日期：2026-12-10。
>
> 配套文件：本文的 PDF 版为 `TTS大模型推理算子分析.pdf`（含图和公式排版，可直接阅读）。Excel 第一页“总表”把要点、模型、推理 workflow、token 消耗、计算量、flow 公式、35 个基础算子和待确认放在一张表里；`TTS大模型推理算子分析_总表.pdf` 是它的两页排版版（第 1 页概览，第 2 页算子；公式按标准数学记号排版）。Excel 第二页“图”是三个模型的逐层 workflow 图和算子矩阵，后面各页为明细。
>
> 来源：层数、维度、帧率取自各模型 Hugging Face 仓库的 config 与模型代码（已存 `03_TTS大模型/资料/模型配置/`），推理流程取自 GitHub 推理源码，参数量取自权重元数据或 model card。

## 0. 选了哪 3 个模型，为什么

正文取 **CosyVoice3-0.5B、Qwen3-TTS-12Hz-0.6B-Base、MOSS-TTS-Nano**，覆盖三类主流做法。CosyVoice 取最新的 **v3**（另有 1.5B 档，超出 < 1B 不选）；其**前代 v2** 作对照放 §1.4，说明 flow estimator 从 U-Net 换到 DiT 的算子变化。

| 模型 | 参数（主干 / 总计） | 架构类别 | 选它的理由 | 出处 |
|---|---|---|---|---|
| **CosyVoice3-0.5B** | LLM ≈0.51B / 总计 ≈0.86B（估算） | LLM + **flow matching（DiT）** + 因果 HiFT 声码器 | 级联 TTS 最新代表、落地广；带 flow matching 正好写公式；DiT + STFT / iSTFT 声码器给出“重算子”样本 | Fun-CosyVoice3-0.5B-2512；FunAudioLLM/CosyVoice；arXiv:2505.17589 |
| **Qwen3-TTS-12Hz-0.6B-Base** | 主模型 0.91B（权重元数据）/ 加 codec 解码器 ≈1.03B（估算） | LLM talker + **MTP 码本预测器** + 因果 codec 解码器（无 flow / 无 DiT） | 规划 v2 第 7 页列为竞品；团队已在服务器上用 Qwen3-TTS 生成过数据，可直接实测；主打低首包（97 ms，报告自测） | Qwen/Qwen3-TTS-12Hz-0.6B-Base；arXiv:2601.15621 |
| **MOSS-TTS-Nano** | LM ≈0.12B / 总计 ≈0.14B | **纯自回归**：全局 transformer（12 层）+ 局部 transformer（1 层）+ 音频 tokenizer | 规划 v2 多处点名的 0.1B 开源参照；CPU 单核可流式，最接近“端侧 0.1B”目标 | OpenMOSS-Team/MOSS-TTS-Nano-100M；arXiv:2603.18090 |

参数量（事实 / 估算）：
- **CosyVoice3**：≈0.86B（估算）。按 config 逐层累加：LLM 24 层 / 896 维约 0.51B（含 0.14B 文本嵌入表）+ DiT 22 层约 0.33B + HiFT 约 0.02B；权重为 .pt，无官方合计。
- **Qwen3-TTS-12Hz**：≈1.03B（推理，估算）。主模型权重元数据 914,643,008（talker 0.44B + 文本嵌入表 0.31B + MTP 0.14B + 说话人编码器约 0.01B，按 config 累加可对上），不含 speech tokenizer；tokenizer 另有 170,557,441（权重元数据），其中推理用的解码器约 0.11B（估算），编码器约 0.06B 只在 ICL 克隆时用；合计推理约 1.03B，略超 1B，其中 0.31B 是 15 万词表的文本嵌入表（只查表）。
- **MOSS-TTS-Nano**：≈0.14B。LM 按 config 累加约 117M（model card 写 0.1B；权重文件 234 MB 按 2 字节 / 参数也对应约 117M）+ 音频 tokenizer 21,969,664（权重元数据，编码器 / 解码器各约 10.5M）。

**CosyVoice3、MOSS-TTS-Nano 总参数 < 1B；Qwen3-TTS-12Hz 推理总量约 1.03B，略超 1B**（名字里的 0.6B 不含 0.31B 文本嵌入表和 codec）。其 0.31B 文本嵌入表只做查表、不参与矩阵乘，按计算量看仍是 1B 以内的量级（判断），是否算“< 1B”需和 mentor 确认。判断：比“谁总参数小”更重要的是音频侧带不带 flow / iSTFT，这决定端侧算力曲线。

---

## 1. 推理 workflow（只列推理）

**推理 workflow 指模型部署后，从输入一句文字到输出一段波形，每句话依次要跑的步骤**；训练才有的部分（损失函数、反向传播、HiFi-GAN 判别器、flow 训练时的加噪路径）都不列。每个模型按“步骤 → 模块 → 输入 / 输出 → 用到的算子 → 每 1 秒音频跑几次”列出（§1.5 表）；§2 的算子大表就从这里每个模块里统计出来，§4 的 token 数就是这里的“每秒跑几次”。

§1.1–1.3 是每个模型的逐层图：绿框 = 模块，灰框 = 一层算子，黄标签 = 该层输出维度，橙框 = 重复结构（标层数），自下而上执行。维度取自 config。

### 1.1 CosyVoice3-0.5B（LLM + flow matching（DiT）+ 因果 HiFT 声码器）

![CosyVoice3 逐层推理 workflow](图/推理workflow_CosyVoice3.png)

1. **LLM 自回归**（Qwen2，24 层，hidden 896，14 头 / 2 KV 头，FFN 4864）：文本 token + prompt 语音 token → 每步出 1 个语音 token（6561 类，25 Hz），RAS 采样（top-p 0.8、top-k 25），遇停止符结束。
2. **Flow 编码**：token → Embedding（80）→ 因果卷积 80→1024→80（前瞻 3 帧，LeakyReLU）+ 残差 → 复制 ×2 到 50 Hz，得条件 μ；说话人向量（192）→ L2 归一化 → Linear（80）。
3. **Flow matching**（为什么需要它见 §3.0，公式见 §3.1）：Euler 10 步 × CFG 2 路 = DiT 前向 20 次 / 段。DiT：拼接 [x, prompt mel, μ, spk]（320）→ Linear（1024）→ 分组因果卷积位置编码（K=31，16 组，Mish）→ 22 层 DiT 块（adaLN-Zero 调制 + 自注意力 16 头 × 64 + RoPE + GELU FFN 2048）→ Linear（80）。
4. **因果 HiFT 声码器**：mel → F0 预测（5 × [Conv1d 512 + ELU] → Linear → Abs）→ 复制 ×480 → NSF 正弦源（Cumsum、Sin，9 个谐波，Linear + Tanh）→ STFT（N=16，H=4）→ 主干 Conv1d（512）→ 3 级 [LeakyReLU → 转置卷积 ×8 / ×5 / ×3 → 融合源信号 → 3 个 Snake ResBlock] → Conv1d（18）→ 幅度 Exp、相位 Sin → iSTFT → Clamp ±0.99 → 24 kHz 波形。

### 1.2 Qwen3-TTS-12Hz-0.6B-Base（talker + MTP + 因果 codec）

![Qwen3-TTS 逐层推理 workflow](图/推理workflow_Qwen3-TTS.png)

1. **Talker 自回归**（28 层，hidden 1024，16 头 / 8 KV 头 × 128，FFN 3072，mRoPE，Q / K 各加 RMSNorm）：输入 = 文本嵌入（2048 → MLP → 1024）+ 上一帧 16 个码本嵌入之和；每步出本帧第 0 码本（12.5 Hz），top-k 50、温度 0.9、重复惩罚 1.05。
2. **MTP 码本预测**（5 层，同宽）：以 talker 隐状态和第 0 码本为输入，**帧内自回归**逐个生成第 1~15 码本，每帧 15 步。
3. **Codec 解码**（Qwen3-TTS-Tokenizer-12Hz 解码器，因果流式）：16 码本查表求和（256）→ Conv1d 1×1（512）→ 因果 Conv1d（1024）→ Linear（512）→ 8 层 transformer（16 头 × 64，滑窗 72，SwiGLU 1024，LayerScale）→ Linear（1024）→ 2 × [转置卷积 ×2 + ConvNeXt] → Conv1d（1536）→ 4 级 [SnakeBeta + 转置卷积 ×8 / ×5 / ×4 / ×3 + 3 个残差单元（空洞 1 / 3 / 9）] → SnakeBeta → Conv1d（1）→ Clamp ±1 → 24 kHz 波形。总上采样 ×1920，每帧 80 ms，每包 4 帧 = 320 ms。无 flow、无独立声码器。

### 1.3 MOSS-TTS-Nano（全局 + 局部 transformer + 音频 tokenizer）

![MOSS-TTS-Nano 逐层推理 workflow](图/推理workflow_MOSS-TTS-Nano.png)

1. **全局 transformer 自回归**（GPT-2 式 12 层，768 维，12 头，FFN 3072，GELU，RoPE）：输入 = 文本嵌入 + 上一帧 16 个码本嵌入之和；每步出一个帧隐状态 h（12.5 Hz）。
2. **局部 transformer**（1 层，同宽）：从 h 出发帧内自回归，先出 1 个文本槽位（判断是否继续），再逐个出 16 个码本（每码本 1024 类）；每帧 17 次前向，不用 KV cache，每次重算 ≤17 个位置。
3. **MOSS-Audio-Tokenizer-Nano 解码**（22M，因果流式，无卷积上采样）：16 码本查表（8 维）→ 各自 Conv1d 1×1（512）求和 → Conv1d 1×1（768）→ 4 段 [reshape 展开 ×4 / ×2 / ×2 / ×2 → Linear → 因果 transformer（256 维，4 头，层数 4 / 2 / 2 / 4，LayerScale）→ Linear] → reshape 展开 ×240 → 双声道解交织 → 48 kHz 双声道波形。

### 1.4 前代对照：CosyVoice2 → CosyVoice3 的算子变化

| 环节 | CosyVoice2（前代） | CosyVoice3（正文选用） |
|---|---|---|
| 主干 LLM | Qwen2.5-0.5B（Qwen2LM） | Qwen2（CosyVoice3LM），24 层，hidden 896 |
| Flow 编码器 | **UpsampleConformerEncoder**（6 层相对位置注意力 Conformer） | **PreLookaheadLayer**（因果卷积）+ 复制上采样，**去掉 Conformer** |
| Flow estimator | Matcha **1D U-Net**（Conv1d / GroupNorm / Mish / ResnetBlock1D + 少量自注意力） | **DiT**（22 层：adaLN-Zero 调制 + 自注意力 + RoPE + GELU FFN；输入端分组卷积 + Mish） |
| 声码器 | HiFTGenerator | **CausalHiFTGenerator**（Snake / NSF / STFT / iSTFT 不变，但全因果，流式友好） |
| CFM / token 率 | Euler 10 步 + CFG 0.7，25 Hz | **相同**（§3.1 的 flow 公式两版通用） |

判断：**v3 算子更规整**——估计器从带 GroupNorm 的 U-Net 换成以 transformer 为主的 DiT，编码器从 Conformer 简化为因果卷积；但 DiT 22 层 + adaLN 调制的计算量不小，STFT / iSTFT / Snake 声码器两版相同。前代专属算子（GroupNorm、ResnetBlock1D、相对位置 Conformer）只在 v2 出现，正文算子表不再单列。

### 1.5 三个模型的推理步骤汇总（每 1 秒音频）

| 模型 | 步骤 | 模块 | 输入 → 输出 | 主要基础算子 | 每 1 秒音频执行次数 |
|---|---|---|---|---|---|
| CosyVoice3 | 0（可离线） | 参考音处理（克隆时一次） | 参考音 → 说话人向量 + prompt 语音 token + prompt mel | 见“参考音与前端”表 | 每个音色一次；固定音色可预存 |
| — | 1 | 文本前端（CPU） | 文本 → 文本正则化 → 分词 id | 规则 / 查表 | 每句一次 |
| — | 2 | LLM 自回归（Qwen2，24 层） | [文本嵌入, prompt token] → 语音 token（6561 类） | Embedding、Linear、RMSNorm、RoPE、注意力（GQA 14/2）、SwiGLU、Add、KV cache、采样 | 25 步（每步 1 个 token） |
| — | 3 | Flow 编码 | 语音 token → 条件 μ（80 维，50 Hz）；说话人向量 → spk（80 维） | Embedding、因果 Conv1d、LeakyReLU、Add、Repeat ×2、L2 归一化、Linear | 每段 1 次 |
| — | 4 | Flow matching（DiT，22 层） | 噪声 x₀ + μ + spk + prompt mel → mel（80 维，50 Hz） | Euler 更新与 CFG 合并（常量乘加）；DiT：Concat、Linear、分组 Conv1d + Mish、LayerNorm、adaLN 调制、RoPE、注意力、GELU | DiT 前向 20 次 / 段（10 步 × CFG 2 路） |
| — | 5 | 因果 HiFT 声码器 | mel → 24 kHz 波形 | F0 预测（Conv1d + ELU、Linear、Abs）→ NSF 源（Repeat、Cumsum、Sin、Linear、Tanh）→ STFT → 转置卷积上采样 ×8×5×3 + ResBlock（Snake、Conv1d）+ LeakyReLU → Exp / Sin → iSTFT → Clamp | 1 次前向（50 mel 帧 → 24000 点） |
| Qwen3-TTS-12Hz | 0（可离线） | 参考音处理（克隆时一次） | 参考音 → mel → 说话人向量；ICL 模式另用 codec 编码器得参考码本 | 见“参考音与前端”表 | 每个音色一次 |
| — | 1 | 文本前端 | 文本 → 分词 id | 查表 | 每句一次 |
| — | 2 | Talker 自回归（28 层） | 文本 + 上一帧 16 码本 → 本帧第 0 码本 | Embedding、Linear、RMSNorm（含 Q/K 归一化）、mRoPE、注意力（GQA 16/8）、SwiGLU、Add、KV cache、采样 | 12.5 步 |
| — | 3 | MTP 码本预测（5 层，帧内自回归） | talker 隐状态 + 第 0 码本 → 第 1~15 码本 | 同 talker 层结构；每帧逐个码本生成 | 12.5 × 15 = 187.5 步 |
| — | 4 | Codec 解码（因果流式） | 16 码本 → 24 kHz 波形 | 码本查表 + 求和、Conv1d、8 层 transformer（RMSNorm / SwiGLU / 滑窗 72 注意力 / LayerScale）、ConvNeXt（深度卷积 / LayerNorm / GELU / Linear）、转置卷积（总 ×1920）、SnakeBeta、Clamp | 1 次前向（12.5 帧 → 24000 点）；每包 4 帧 = 320 ms |
| MOSS-TTS-Nano | 0（可离线） | 参考音处理（克隆时一次） | 参考音 → 音频 tokenizer 编码 → 参考码本 | 见“参考音与前端”表 | 每个音色一次 |
| — | 1 | 文本前端 | 文本 → 正则化 → 分词 id | 规则 / 查表 | 每句一次 |
| — | 2 | 全局 transformer 自回归（12 层） | 文本 + 上一帧 16 码本 → 帧隐状态 h | Embedding、Add（码本嵌入求和）、Linear、LayerNorm、RoPE、注意力、GELU、KV cache | 12.5 步 |
| — | 3 | 局部 transformer（1 层，帧内自回归） | h → 文本槽位 1 个 + 码本 16 个 | 同上 + Concat、采样（top-k / top-p、Cumsum）；不用 KV cache，每次重算 ≤17 个位置 | 12.5 × 17 = 212.5 次前向 |
| — | 4 | 音频 tokenizer 解码（因果流式） | 16 码本 → 48 kHz 双声道波形 | 码本查表、Conv1d 1×1、Add、Linear、LayerNorm、RoPE、因果注意力、GELU、LayerScale、Reshape（patch 展开 ×4×2×2×2×240、双声道解交织） | 1 次前向（12.5 帧 → 2 × 48000 点） |

---

## 2. 算子大表（推理期，基础算子粒度）

一行一个基础算子（add / layernorm / conv 这一级），附计算公式，后三列写它在各模型**用在哪个模块**；空（—）= 该模型不用。CosyVoice2 的前代专属算子见 §1.4。

**记号约定**（全文公式统一按此书写）：

| 记号 | 含义 |
|---|---|
| $x,\ \mathbf{x},\ X$ | 标量 / 向量 / 矩阵（输入激活）；输出记为 y |
| $W,\ \mathbf{b}$ | 权重、偏置（可学习参数） |
| $\gamma,\ \beta,\ \alpha$ | 归一化缩放 / 平移、激活函数中的可学习参数 |
| $t,\ c,\ o,\ i$ | 下标：时间帧、输入通道、输出通道、特征维 |
| $d,\ d_h,\ K,\ s,\ r$ | 特征维数、每头维数、卷积核长、步长、空洞率 |
| $\odot,\ [\,\cdot\,;\,\cdot\,]$ | 逐元素乘、拼接 |
| $\operatorname{sigmoid}(x)=\frac{1}{1+e^{-x}}$ | S 形函数 |
| $\epsilon$ | 防除零的小常数 |

![算子×模型矩阵](图/算子矩阵.png)

### 2.1 推理主链路（每句都跑）

| 类别 | 基础算子 | 计算公式 | CosyVoice3 用在哪 | Qwen3-TTS-12Hz 用在哪 | MOSS-TTS-Nano 用在哪 |
|---|---|---|---|---|---|
| 矩阵乘 | Linear / MatMul（激活×权重） | $\mathbf{y}=W\mathbf{x}+\mathbf{b}$ | LLM 与 DiT 的 QKV/O 投影、FFN；输出头；说话人投影；F0 预测；NSF 谐波合并 | talker / MTP / codec transformer 的投影与 FFN；文本投影 MLP；ConvNeXt 点卷积；输出头 | 全局 / 局部 transformer 的投影与 FFN；输出头；tokenizer 各段输入 / 输出投影与 FFN |
| — | MatMul（激活×激活：注意力） | $S=\frac{QK^{\top}}{\sqrt{d_h}}+M,\quad O=\operatorname{softmax}(S)\,V$ | LLM（14 头 / 2 KV 头）与 DiT（16 头）自注意力 | talker、MTP（16 头 / 8 KV 头）；codec transformer（滑窗 72） | 全局 / 局部（12 头）；tokenizer 因果注意力（4 头） |
| 卷积 | Conv1d（因果、空洞、跨步、1×1） | $y_{o,t}=b_o+\sum_{c=1}^{C_{\mathrm{in}}}\sum_{k=0}^{K-1}W_{o,c,k}\,\tilde{x}_{c,\,st+rk}$ | Flow 编码 PreLookahead；F0 预测 5 层；HiFT conv_pre / ResBlock / 源下采样 / conv_post | codec：码本 1×1 投影、pre_conv、残差单元（空洞 1/3/9）、输出层 | tokenizer 量化器 1×1 投影（weight norm） |
| — | 分组 / 深度 Conv1d | $y_{o,t}=b_o+\sum_{c\in\mathcal{G}(o)}\sum_{k=0}^{K-1}W_{o,c,k}\,\tilde{x}_{c,\,t+k}$ | DiT 输入端位置卷积（K=31，16 组） | ConvNeXt 深度卷积（K=7，每组 1 通道） | — |
| — | ConvTranspose1d（转置卷积上采样） | $y_{o,n}=b_o+\sum_{c}\sum_{\substack{t,k\\ st+k=n}}W_{c,o,k}\,x_{c,t}$ | HiFT 上采样 ×8、×5、×3 | codec 上采样 ×2、×2、×8、×5、×4、×3（共 ×1920） | — |
| — | Pad（零 / 反射） | $\tilde{\mathbf{x}}=[\,\mathbf{0}_{p}\,;\,\mathbf{x}\,]\ \ \text{或}\ \ \tilde{x}_{-i}=x_{i}$ | 因果卷积左补零；HiFT 反射补边 | 因果卷积左补零 | — |
| 归一化 | RMSNorm | $y_i=\frac{x_i}{\sqrt{\frac{1}{d}\sum_{j}x_j^{2}+\epsilon}}\,\gamma_i$ | LLM 每层 2 次 + 末层 | talker、MTP、codec transformer；Q / K 归一化 | — |
| — | LayerNorm | $y_i=\frac{x_i-\mu}{\sqrt{\sigma^{2}+\epsilon}}\,\gamma_i+\beta_i,\quad \mu=\frac{1}{d}\sum_j x_j,\ \sigma^{2}=\frac{1}{d}\sum_j (x_j-\mu)^{2}$ | DiT 每层 2 次（无 γ、β） | ConvNeXt 块 | 全局 / 局部 transformer；tokenizer transformer |
| — | L2 归一化 | $\mathbf{y}=\frac{\mathbf{x}}{\max(\lVert\mathbf{x}\rVert_2,\ \epsilon)}$ | 说话人向量（192 维）进 flow 前 | — | — |
| 激活 | SiLU / SwiGLU | $\operatorname{SiLU}(x)=x\cdot\operatorname{sigmoid}(x),\quad \operatorname{SwiGLU}(\mathbf{x})=W_2\big(\operatorname{SiLU}(W_1\mathbf{x})\odot W_3\mathbf{x}\big)$ | LLM 的 SwiGLU；DiT 时间嵌入与 adaLN 的 MLP | talker / MTP / codec 的 SwiGLU；文本投影 MLP | — |
| — | GELU | $\operatorname{GELU}(x)=x\,\Phi(x)\approx\tfrac{1}{2}x\Big(1+\tanh\big(\sqrt{2/\pi}\,(x+0.044715x^{3})\big)\Big)$ | DiT FFN（tanh 近似） | ConvNeXt | 全局 / 局部 FFN（tanh 近似）；tokenizer FFN |
| — | Mish | $\operatorname{Mish}(x)=x\tanh\big(\ln(1+e^{x})\big)$ | DiT 输入端位置卷积 | — | — |
| — | ELU | $\operatorname{ELU}(x)=\begin{cases}x,&x>0\\ \alpha(e^{x}-1),&x\le 0\end{cases}$ | F0 预测 | — | — |
| — | LeakyReLU | $\operatorname{LeakyReLU}(x)=\max(x,\ a x),\quad 0<a<1$ | Flow 编码（a=0.01）；HiFT（a=0.1） | — | — |
| — | Snake / SnakeBeta | $\operatorname{Snake}(x)=x+\frac{1}{\alpha}\sin^{2}(\alpha x),\quad \operatorname{SnakeBeta}(x)=x+\frac{1}{\beta}\sin^{2}(\alpha x)$ | HiFT ResBlock（Snake） | codec 解码全程（SnakeBeta） | — |
| — | Tanh | $\tanh x=\frac{e^{x}-e^{-x}}{e^{x}+e^{-x}}$ | NSF 谐波合并后 | — | — |
| 非线性数学 | Softmax | $p_i=\frac{e^{x_i-m}}{\sum_j e^{x_j-m}},\quad m=\max_j x_j$ | 注意力；采样前 | 注意力；采样前 | 注意力；采样前 |
| — | Exp | $y=e^{x}$ | HiFT 输出幅度 | — | — |
| — | Sin / Cos（含 RoPE） | $\mathbf{y}=\mathbf{x}\odot\cos\boldsymbol{\theta}_p+\operatorname{rot}(\mathbf{x})\odot\sin\boldsymbol{\theta}_p,\quad \theta_{p,i}=p\,b^{-2i/d_h}$ | RoPE；时间步正弦嵌入；NSF 正弦源；HiFT 相位 | RoPE（talker 为多段 mRoPE）；SnakeBeta 内的 sin | RoPE |
| — | Cumsum（累加） | $y_t=\sum_{\tau\le t}x_\tau;\quad \text{NSF：}\ \phi_t=2\pi\sum_{\tau\le t}\frac{f_{0,\tau}}{f_s},\ e_t=\sin\phi_t$ | NSF 相位累加；top-p 采样累计概率 | 位置编号（注意力掩码累加，预填充一次） | top-p 采样累计概率 |
| — | Abs / Clamp | $y=\vert x\vert ;\quad \operatorname{clamp}(x,a,b)=\min\big(\max(x,a),b\big)$ | F0 输出取绝对值；波形限幅 ±0.99 | 波形限幅 ±1 | — |
| 逐元素 | Add（残差、偏置、多码本求和） | $\mathbf{y}=\mathbf{x}_1+\mathbf{x}_2$ | 每层残差 2 次；源信号融合；CFG | 每层残差 2 次；16 码本嵌入求和；文本 + 码本 | 每层残差 2 次；16 码本嵌入求和；文本 + 码本 |
| — | Mul（激活×激活：门控、调制、旋转） | $\mathbf{y}=\mathbf{x}_1\odot\mathbf{x}_2;\quad \text{adaLN：}\ \mathbf{y}=\mathbf{g}\odot f\big(\operatorname{LN}(\mathbf{x})\odot(1+\mathbf{s})+\mathbf{h}\big)$ | SwiGLU 门；adaLN 调制与门控；RoPE | SwiGLU 门；RoPE | RoPE |
| — | Mul / Add（×常量） | $\mathbf{y}=a\,\mathbf{x}+c$ | Euler 更新；CFG 合并；注意力 1/√dₕ | LayerScale；ConvNeXt γ；注意力 1/√dₕ | tokenizer LayerScale；注意力 1/√dₕ |
| 数据搬移 | Embedding 查表（gather） | $\mathbf{y}=E_{i,:},\quad E\in\mathbb{R}^{V\times d}$ | 文本 / 语音 token 嵌入；Flow 编码 token 嵌入 | 文本 / 码本嵌入；codec 码本反量化 | 文本 / 码本嵌入；tokenizer 码本反量化 |
| — | Concat / Split | $\mathbf{y}=[\,\mathbf{x}_1\,;\,\mathbf{x}_2\,]$ | DiT 输入拼接；adaLN 参数拆 6 份；STFT 实虚拼接 | MTP 输入拼接；Q/K/V 拆分 | 局部 transformer 逐步拼接输入；Q/K/V 拆分 |
| — | Reshape / Transpose | $Y=X^{\top}\ \ \text{或}\ \ \operatorname{reshape}(X)$ | 多头拆分；通道 / 时间转置 | 多头拆分；通道 / 时间转置 | 多头拆分；tokenizer patch 展开（×4、×2、×2、×2、×240）；双声道解交织 |
| — | Repeat（复制上采样、GQA） | $y_t=x_{\lfloor t/r\rfloor}$ | token→mel ×2；F0 ×480；GQA 14/2；说话人广播 | GQA 16/8 | — |
| — | KV cache 读写 | $K_t=[\,K_{t-1}\,;\,\mathbf{k}_t\,],\quad V_t=[\,V_{t-1}\,;\,\mathbf{v}_t\,]$ | LLM 每步 | talker、MTP 每步 | 全局每步；tokenizer 流式解码（环形缓存） |
| 频域 | STFT | $X_{f,m}=\sum_{n=0}^{N-1}x_{mH+n}\,w_n\,e^{-j2\pi fn/N}$ | HiFT 对 NSF 源做 STFT（N=16，H=4） | — | — |
| — | iSTFT | $x_n=\frac{\sum_m w_{n-mH}\,\hat{x}_m[n-mH]}{\sum_m w_{n-mH}^{2}},\quad \hat{x}_m=\operatorname{IDFT}(X_{:,m})$ | HiFT 输出（N=16，H=4） | — | — |
| 控制与采样 | 采样（top-k / top-p、重复惩罚） | $\mathbf{p}=\operatorname{softmax}(\mathbf{z}/T)\ \rightarrow\ \text{保留前 }k\text{ 个或累计概率}\le p\ \rightarrow\ i\sim\operatorname{Cat}(\mathbf{p})$ | LLM 每步（RAS：top-p 0.8、top-k 25） | talker、MTP 每步（top-k 50、T=0.9、重复惩罚 1.05） | 全局文本槽位与局部每个码本 |
| — | Argmax / 比较（停止符） | $i^{*}=\arg\max_i z_i,\quad \text{若 } i^{*}\in\mathcal{S}_{\mathrm{stop}}\ \text{则停止}$ | LLM 判停 | talker 判停 | 文本槽位判停 |
| — | 随机数（高斯噪声） | $\mathbf{x}_0\sim\mathcal{N}(\mathbf{0},I)$ | flow 初始噪声；NSF 加噪 | — | — |
| — | 循环控制（自回归 / 固定步迭代） | $y_{t+1}=f_\theta(y_{\le t});\quad \mathbf{x}_{k+1}=\mathbf{x}_k+\Delta t_k\,\mathbf{v}_k$ | LLM 25 步/秒；Euler 10 步 × CFG 2 路 | talker 12.5 步/秒；MTP 每帧 15 步 | 全局 12.5 步/秒；局部每帧 17 次 |

共 35 个基础算子：CosyVoice3 用到 35 个，Qwen3-TTS-12Hz 用到 26 个，MOSS-TTS-Nano 用到 18 个。

### 2.2 参考音与前端（声音克隆时跑一次；固定音色可离线预存）

| 模型 | 环节 | 做什么 | 主要算子 | 何时运行 |
|---|---|---|---|---|
| CosyVoice3 | 文本正则化 | 数字 / 符号读法、分句（wetext 或 ttsfrd） | 规则匹配、查表 | 每句 |
| — | 说话人向量（CAM++，ONNX） | 参考音 → 80 维 fbank → 192 维说话人向量 | STFT、mel 滤波、log；2D / 1D 卷积、BatchNorm、ReLU、Sigmoid（上下文掩码）、统计池化（据 CAM++ 论文结构） | 克隆新音色时一次 |
| — | 参考音语音 token（speech tokenizer v3，ONNX） | 参考音 → 128 维 log-mel → prompt token（25 Hz） | STFT、log；transformer 编码器 + FSQ 量化（据 CosyVoice 2/3 报告） | 克隆新音色时一次 |
| — | 参考音 mel | 参考音 → 80 维 mel（N=1920，H=480）作 flow 的 prompt | STFT、mel 滤波矩阵乘、log | 克隆新音色时一次 |
| Qwen3-TTS-12Hz | 说话人编码器 | 参考音 → mel → 说话人向量（1024 维） | STFT、sqrt；Conv1d、ReLU、Res2Net、SE（Sigmoid）、注意力统计池化（Tanh、Softmax、sqrt） | 克隆新音色时一次 |
| — | codec 编码器（ICL 克隆模式） | 参考音 → 参考码本（12.5 Hz × 16） | 因果卷积编码（Conv1d、ELU、跨步下采样 ×8×6×5×4）+ 8 层 transformer（hidden 512，滑窗 250，GELU）+ 下采样 + RVQ 量化（取前 16 层） | 克隆新音色时一次 |
| MOSS-TTS-Nano | 文本正则化 | 规则清洗 | 规则匹配 | 每句 |
| — | 音频 tokenizer 编码 | 参考音（48 kHz 双声道）→ 参考码本（12.5 Hz × 16） | 双声道交织、Pad；reshape 折叠 ×240×2×2×2×4 + 4 段因果 transformer（Linear、LayerNorm、注意力、GELU、LayerScale）；RLFQ 量化（Conv1d 1×1、L2 归一化、余弦相似度矩阵乘、Argmax、残差相减） | 克隆新音色时一次 |

**要点**：
- **三个模型共有的是一套 transformer 算子**：Linear、注意力（$QK^{\top}$、Softmax、$PV$）、归一化、RoPE、残差加、Embedding 查表、KV cache、采样与自回归循环。
- **差别在音频侧**：
  - CosyVoice3 用到全部 35 个：flow 的 DiT 每段跑 20 次；声码器有 STFT / iSTFT、NSF 正弦源（Cumsum、Sin）、随机噪声；激活种类最多（SiLU / GELU / Mish / ELU / LeakyReLU / Snake / Tanh）。
  - Qwen3-TTS-12Hz 用到 26 个：无 flow、无 STFT；每帧除 talker 一步外，MTP 还要自回归 15 步；codec 解码器用 ConvNeXt、转置卷积和 SnakeBeta。
  - MOSS-TTS-Nano 用到 18 个，最少：音频 tokenizer 是纯 transformer，上采样靠 reshape 展开，**没有转置卷积、没有 Snake、没有 STFT**；卷积只有量化器里的 1×1 投影。
- **Snake 类周期激活**（$x+\frac{1}{\beta}\sin^{2}(\alpha x)$）CosyVoice3 和 Qwen3 都有，是两家声码 / codec 部分共同的特殊激活。
- **实时克隆**会把 §2.2 的参考音处理也放到端侧，新增 STFT / mel 提取与编码器；固定音色则可离线算好。

---

## 3. Flow：为什么只有 CosyVoice3 有，以及它的计算公式

### 3.0 为什么三个模型里只有 CosyVoice3 有 flow

**一句话：三个模型都要把“说什么”补成“具体怎么发声”（音色、细节频谱、相位）；CosyVoice3 的语音 token 只带内容，细节交给 flow 连续生成；Qwen3-TTS-12Hz 和 MOSS-TTS-Nano 的 token 本身就是完整的声学编码，细节由帧内小模型逐个码本生成，最后 codec 一次前向就出波形，所以不需要 flow。**

| 模型 | 语音 token 形式 | token / 秒 | 信息量（bit / 秒，估算） | 能否直接还原波形 | 声学细节在哪生成 | 最后一步 |
|---|---|---|---|---|---|---|
| CosyVoice3 | 单码本语义 token，6561 类 | 25 | ≈317 | 不能：只含内容与大致韵律 | flow matching（连续生成 mel）+ 声码器 | 声码器（mel → 波形） |
| Qwen3-TTS-12Hz | 16 码本 RVQ 声学 token，每码本 2048 类 | 200 | ≈2200 | 能：codec 编码本身可重建波形 | MTP 帧内逐个码本自回归 | codec 解码器一次前向 |
| MOSS-TTS-Nano | 16 码本 RLFQ 声学 token，每码本 1024 类 | 200 | ≈2000 | 能：codec 编码本身可重建波形 | 局部 transformer 帧内逐个码本自回归 | tokenizer 解码器一次前向 |

- **CosyVoice3（事实 + 估算）**：LLM 输出的是单码本语义 token（25 个 / 秒，6561 类），由按语音识别等多任务监督训练的 tokenizer 得到（CosyVoice 2 / 3 报告），主要编码内容和大致韵律，信息量约 317 bit / 秒，不足以重建波形。因此在 LLM 后面接一个以 token、说话人向量、参考 mel 为条件的生成模型，从噪声生成完整 mel（80 维，50 帧 / 秒），这就是 flow matching（§3.1 公式），再由 HiFT 声码器把 mel 转成波形。
- **Qwen3-TTS-12Hz、MOSS-TTS-Nano（事实 + 估算）**：LLM 输出的是 codec 的多码本离散编码（每帧 16 个码本，12.5 帧 / 秒），信息量约 2200 / 2000 bit / 秒（是 CosyVoice3 的约 7 倍；MOSS tokenizer 的 model card 也写 16 码本对应 2000 bps），codec 本身就能用它重建波形。声学细节在“生成这 16 个码本”时就已经决定：Qwen3 的 MTP 每帧自回归 15 步，MOSS 的局部 transformer 每帧 17 次。最后一步只是 codec 解码器做一次确定性前向，没有迭代求解。

**代价没有消失，只是换了地方**——每生成 1 秒音频的计算量（估算）：

| 模型 | 模块 | GFLOPs / 秒音频 | 占比 |
|---|---|---|---|
| CosyVoice3 | LLM 自回归（25 步） | 18.2 | 3% |
| — | Flow 编码 | 0.03 | 0% |
| — | Flow matching：DiT × 20 次 | 654.9 | 93% |
| — | HiFT 声码器 | 30.4 | 4% |
| | **合计** | **704** | |
| Qwen3-TTS-12Hz | Talker 自回归（12.5 步） | 11.1 | 11% |
| — | MTP 码本预测（187.5 步） | 30.3 | 29% |
| — | Codec 解码 | 61.9 | 60% |
| | **合计** | **103** | |
| MOSS-TTS-Nano | 全局 transformer（12.5 步） | 2.1 | 6% |
| — | 局部 transformer（212.5 次） | 27.7 | 82% |
| — | 音频 tokenizer 解码 | 4.1 | 12% |
| | **合计** | **34** | |

估算口径：每个权重在每个时间位置算 1 次乘加（2 FLOPs），卷积按输出帧率计、转置卷积按输入帧率计；不含注意力随序列长度增长的部分、归一化与激活；CosyVoice3 的 DiT 每次前向还要带上参考音的 prompt mel（例如 3 秒参考音每次多算 150 帧），表中未计；MOSS 局部 transformer 按其源码不用 KV cache（每帧第 n 次前向重算 n 个位置），若加 KV cache 可降到约 1/9。脚本：`_build/tts_compute_estimate.py`。

**由此得到的结论（判断）**：
1. CosyVoice3 每秒约 704 GFLOPs，其中 flow 的 DiT 约 655 GFLOPs、占 93%，LLM 只有约 18 GFLOPs；总量约为 Qwen3-TTS-12Hz 的 7 倍。**flow 是 CosyVoice3 端侧成本的绝对大头。**
2. 去掉 flow 不等于没有代价：Qwen3-TTS-12Hz 的 codec 解码约 62 GFLOPs、MTP 约 30 GFLOPs，都比 talker 本身大；MOSS-TTS-Nano 总共约 34 GFLOPs，其中局部 transformer 约 28 GFLOPs。
3. 两种开销的形态不同：flow 是 20 次“整段并行”的大前向（一次处理整段 mel 帧，可批量并行计算）；帧内码本自回归是每秒约 200 次“一次一个位置”的小步串行，更受访存与调度延迟限制。端侧选型时两者要分别评估。
4. flow 的成本有成熟的压缩办法：去掉 CFG（20 → 10 次）、少步蒸馏（10 步 → 2–4 步）、缩小 DiT；这些都不改变 §2 的算子种类，只改变执行次数。
5. “有没有 flow”是设计选择，不是 TTS 的必然：F5-TTS、ZipVoice 是不带 LLM 的纯 flow 方案；Seed-TTS 是 LLM 后接扩散模型；本文三个模型里只有 CosyVoice3 选了 flow。

### 3.1 Flow 的计算公式（CosyVoice3 的 flow matching；前代 v2 同此）

CosyVoice3 用 **条件流匹配（OT-CFM）+ CFG**，推理是解一条 ODE。前代 CosyVoice2 用同一套 CFM，只是 estimator 网络不同（v2 = U-Net，v3 = DiT），公式通用。Qwen3-TTS-12Hz、MOSS-TTS-Nano **没有 flow / diffusion**。源：`cosyvoice/flow/flow_matching.py`。

记 $\mathbf{x}_0\sim\mathcal{N}(\mathbf{0},I)$ 为噪声，$\mathbf{x}_1$ 为目标 mel，$\mathbf{v}_\theta$ 为 estimator（DiT）预测的向量场，$\mathbf{c}=(\boldsymbol{\mu},\ \text{spk},\ \text{prompt mel})$ 为条件。

**概率路径**（OT 直线路径，$\sigma_{\min}=10^{-6}$）：

$$\mathbf{x}_t=\big(1-(1-\sigma_{\min})\,t\big)\,\mathbf{x}_0+t\,\mathbf{x}_1$$

**目标向量场**（训练目标，与 $t$ 无关；推理不算）：

$$\mathbf{u}_t=\mathbf{x}_1-(1-\sigma_{\min})\,\mathbf{x}_0$$

**时间表**（cosine，$N=10$）：

$$t_k=1-\cos\!\Big(\frac{\pi}{2}\cdot\frac{k}{N}\Big),\qquad k=0,1,\dots,N$$

**CFG 合并**（$\alpha=0.7$，每步有条件 / 无条件各前向一次，无条件分支把 $\mathbf{c}$ 置零）：

$$\mathbf{v}_k=(1+\alpha)\,\mathbf{v}_\theta(\mathbf{x}_{t_k},t_k\mid\mathbf{c})-\alpha\,\mathbf{v}_\theta(\mathbf{x}_{t_k},t_k\mid\varnothing)$$

**Euler 更新**：

$$\mathbf{x}_{t_{k+1}}=\mathbf{x}_{t_k}+(t_{k+1}-t_k)\,\mathbf{v}_k,\qquad k=0,\dots,N-1$$

**每段 mel 的 estimator 前向次数** $=N\times 2=20$ 次（v3 跑 22 层 DiT）。这 20 次是 CosyVoice 端侧算力 / 延迟的主要来源，也是它和一次前向出波形的 Qwen3-TTS-12Hz、MOSS-TTS-Nano 最大的区别。

### 3.2 flow 需要哪些基础算子

| 部分 | 算子 | 每段 mel 执行次数 |
|---|---|---|
| ① Euler 更新 $\mathbf{x}_{t_{k+1}}=\mathbf{x}_{t_k}+\Delta t_k\,\mathbf{v}_k$ | 常量乘 + 逐元素加 | 10 次 |
| ② CFG 合并 $\mathbf{v}_k=(1+\alpha)\mathbf{v}_c-\alpha\mathbf{v}_u$ | 常量乘 + 逐元素减 | 10 次 |
| ③ 时间表 $t_k$、时间步正弦嵌入 | cos、正弦嵌入，只与步号 $k$ 有关 | 可离线预先算好 |
| ④ 初始噪声 $\mathbf{x}_0\sim\mathcal{N}(\mathbf{0},I)$ | 高斯随机数 | 1 次 |
| ⑤ estimator $\mathbf{v}_\theta$（22 层 DiT） | Concat、Linear、分组 Conv1d + Mish、LayerNorm、adaLN 调制（激活 × 激活乘）、RoPE、自注意力（Softmax、激活 × 激活矩阵乘）、GELU | **20 次**（10 步 × CFG 2 路） |

**结论（判断）**：flow 的迭代本身只需要常量乘加（①②），时间表可离线算好（③），另需一次随机数（④）；算力和算子种类都在 estimator（⑤）上，每段 mel 要跑 20 次。降次数的已有做法：去掉 CFG（20 → 10 次）、少步蒸馏。

---

## 4. Token 消耗：1 秒音频多少 token

事实（帧率来自 config）+ 估算（乘法）。“主干步 / 秒”= 主干自回归步数；“码本 token / 秒”= 帧率 × 每帧码本数。

| 模型 | 采样率 | 主干步/秒（决定首包延迟） | 帧内小模型 / 声学模块 | 每帧码本数 | 码本 token/秒（决定解码量） | 每帧音频 | 出处 |
|---|---|---|---|---|---|---|---|
| CosyVoice3-0.5B | 24 kHz | 25 | Flow：DiT 前向 20 次 / 段 | 1 | 25 | 40 ms | cosyvoice3.yaml token_frame_rate 25 |
| Qwen3-TTS-12Hz-0.6B | 24 kHz | 12.5 | MTP 12.5 × 15 = 187.5 步 | 16（1 语义 + 15 声学） | 200 | 80 ms | speech_tokenizer config：24000 / 1920 = 12.5 Hz |
| MOSS-TTS-Nano | 48 kHz 双声道 | 12.5 | 局部层 12.5 × 17 = 212.5 次前向 | 16 | 200 | 80 ms | tokenizer config：48000 / 3840 = 12.5 Hz；n_vq 16 |

说明：
- **CosyVoice3 每秒只有 25 个语音 token**，但每段要跑 flow（DiT 前向 20 次）+ 声码器，算力不在 token 数上。
- **Qwen3-TTS-12Hz 和 MOSS-TTS-Nano 每秒 200 个码本 token**，但主干每秒只需自回归 12.5 步，首包快；其余码本由帧内小模型逐个生成（Qwen3 的 MTP 每帧 15 步，MOSS 的 1 层局部 transformer 每帧 17 次，含 1 个文本槽位），这部分也要算进端侧延迟。
- “1 秒多少 token”要分两问：**主干步数**（决定延迟）和**码本 token 总数**（决定声学解码量），两列都给了。

**首包延迟（事实，报告自测，非端侧实测）**：Qwen3-TTS-12Hz-0.6B 首包 97 ms、RTF 0.288（vLLM，并发 1，arXiv:2601.15621）；MOSS-TTS-Nano ONNX 单核 M4 可流式（README）；CosyVoice 报告未给可比端侧首包。

---

## 5. 小结与下一步

**小结（判断）**：
1. **算子种类**：MOSS-TTS-Nano（18 个：纯 transformer，无卷积上采样、无 Snake / STFT）< Qwen3-TTS-12Hz（26 个：无 flow、无 STFT；MTP 帧内 15 步 + SnakeBeta codec）< CosyVoice3（35 个：flow 20 次 DiT + Snake / NSF / STFT / iSTFT 声码器）。
2. **共有部分**：三个模型都是“transformer 自回归 + 音频解码”，transformer 那套算子三家都有；差别集中在音频侧。
3. **flow**：只有 CosyVoice3 有，因为它的语音 token 只带内容、要靠 flow 生成声学细节（§3.0）；迭代本身只是常量乘加，算力在 estimator 跑 20 次（§3.2），约占 CosyVoice3 每秒计算量的 93%（估算）。
4. **参数**：CosyVoice3 ≈0.86B（估算）、MOSS-TTS-Nano ≈0.14B，均 < 1B；Qwen3-TTS-12Hz 主模型 0.91B（权重元数据）+ codec 解码器约 0.11B ≈1.03B，略超 1B（其中 0.31B 为文本嵌入表）。
5. **实时性 / 全双工**：Qwen3-TTS-12Hz 首包 97 ms（报告自测）、按 4 帧（320 ms）一包流式输出，最贴“先半双工、再加打断”的路线；CosyVoice3 双向流式但每段要跑 flow；MOSS-TTS-Nano 最小、音频侧最简单。

**待确认**：
- 目标芯片的算子清单，拿到后逐项对照 §2 大表。
- Qwen3-TTS-12Hz 推理总量约 1.03B：“< 1B”按总参数算还是按名义 0.6B 算；TTS 若按约 0.7B 预算（12-10 电话），CosyVoice3、Qwen3-TTS-12Hz 都超，只有 MOSS-TTS-Nano 在内。
- CosyVoice3 的 CAM++ 与 speech tokenizer v3 为 ONNX 权重，§2.2 中这两项算子按论文结构列出，未逐层核对 ONNX 图（只影响声音克隆侧）。

**下一步**：拿到目标芯片算子清单后逐项对照大表；在服务器上实测三个模型的首包延迟与 RTF。
