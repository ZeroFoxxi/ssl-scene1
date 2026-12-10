# TTS 大模型推理算子分析（3 个模型）

> 任务：mentor 2026-12-09。本周总结；只列**推理**时的 workflow；列出全部算子（add / layernorm / conv 这类粒度）做成大表；flow 写出计算公式；列 1 秒音频消耗多少 token。模型取 < 1B、支持中文的 2–3 个。
>
> 内容分三类：**事实**（config / 源码 / 论文，带出处）、**估算**（按配置推算，标“估算”）、**判断**（标“判断”）。更新日期：2026-12-10。
>
> 配套文件：本文的 PDF 版为 `TTS大模型推理算子分析.pdf`（含图和公式排版，可直接阅读）。Excel 第一页“总表”把要点、模型、推理 workflow、token 消耗、计算量、flow 公式、{{N}} 个基础算子和待确认放在一张表里；`TTS大模型推理算子分析_总表.pdf` 是它的两页排版版（第 1 页概览，第 2 页算子；公式按标准数学记号排版）。Excel 第二页“图”是三个模型的逐层 workflow 图和算子矩阵，后面各页为明细。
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
{{PARAMS}}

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

{{workflow}}

---

## 2. 算子大表（推理期，基础算子粒度）

一行一个基础算子（add / layernorm / conv 这一级），附计算公式，后三列写它在各模型**用在哪个模块**；空（—）= 该模型不用。CosyVoice2 的前代专属算子见 §1.4。

**记号约定**（全文公式统一按此书写）：

{{notation}}

![算子×模型矩阵](图/算子矩阵.png)

### 2.1 推理主链路（每句都跑）

{{ops}}

共 {{N}} 个基础算子：CosyVoice3 用到 {{U0}} 个，Qwen3-TTS-12Hz 用到 {{U1}} 个，MOSS-TTS-Nano 用到 {{U2}} 个。

### 2.2 参考音与前端（声音克隆时跑一次；固定音色可离线预存）

{{frontend}}

**要点**：
- **三个模型共有的是一套 transformer 算子**：Linear、注意力（$QK^{\top}$、Softmax、$PV$）、归一化、RoPE、残差加、Embedding 查表、KV cache、采样与自回归循环。
- **差别在音频侧**：
  - CosyVoice3 用到全部 {{U0}} 个：flow 的 DiT 每段跑 20 次；声码器有 STFT / iSTFT、NSF 正弦源（Cumsum、Sin）、随机噪声；激活种类最多（SiLU / GELU / Mish / ELU / LeakyReLU / Snake / Tanh）。
  - Qwen3-TTS-12Hz 用到 {{U1}} 个：无 flow、无 STFT；每帧除 talker 一步外，MTP 还要自回归 15 步；codec 解码器用 ConvNeXt、转置卷积和 SnakeBeta。
  - MOSS-TTS-Nano 用到 {{U2}} 个，最少：音频 tokenizer 是纯 transformer，上采样靠 reshape 展开，**没有转置卷积、没有 Snake、没有 STFT**；卷积只有量化器里的 1×1 投影。
- **Snake 类周期激活**（$x+\frac{1}{\beta}\sin^{2}(\alpha x)$）CosyVoice3 和 Qwen3 都有，是两家声码 / codec 部分共同的特殊激活。
- **实时克隆**会把 §2.2 的参考音处理也放到端侧，新增 STFT / mel 提取与编码器；固定音色则可离线算好。

---

## 3. Flow：为什么只有 CosyVoice3 有，以及它的计算公式

### 3.0 为什么三个模型里只有 CosyVoice3 有 flow

**一句话：三个模型都要把“说什么”补成“具体怎么发声”（音色、细节频谱、相位）；CosyVoice3 的语音 token 只带内容，细节交给 flow 连续生成；Qwen3-TTS-12Hz 和 MOSS-TTS-Nano 的 token 本身就是完整的声学编码，细节由帧内小模型逐个码本生成，最后 codec 一次前向就出波形，所以不需要 flow。**

{{tok_table}}

- **CosyVoice3（事实 + 估算）**：LLM 输出的是单码本语义 token（25 个 / 秒，6561 类），由按语音识别等多任务监督训练的 tokenizer 得到（CosyVoice 2 / 3 报告），主要编码内容和大致韵律，信息量约 {{cv_bits}} bit / 秒，不足以重建波形。因此在 LLM 后面接一个以 token、说话人向量、参考 mel 为条件的生成模型，从噪声生成完整 mel（80 维，50 帧 / 秒），这就是 flow matching（§3.1 公式），再由 HiFT 声码器把 mel 转成波形。
- **Qwen3-TTS-12Hz、MOSS-TTS-Nano（事实 + 估算）**：LLM 输出的是 codec 的多码本离散编码（每帧 16 个码本，12.5 帧 / 秒），信息量约 {{q_bits}} / {{m_bits}} bit / 秒（是 CosyVoice3 的约 {{bit_ratio}} 倍；MOSS tokenizer 的 model card 也写 16 码本对应 2000 bps），codec 本身就能用它重建波形。声学细节在“生成这 16 个码本”时就已经决定：Qwen3 的 MTP 每帧自回归 15 步，MOSS 的局部 transformer 每帧 17 次。最后一步只是 codec 解码器做一次确定性前向，没有迭代求解。

**代价没有消失，只是换了地方**——每生成 1 秒音频的计算量（估算）：

{{compute_table}}

估算口径：每个权重在每个时间位置算 1 次乘加（2 FLOPs），卷积按输出帧率计、转置卷积按输入帧率计；不含注意力随序列长度增长的部分、归一化与激活；CosyVoice3 的 DiT 每次前向还要带上参考音的 prompt mel（例如 3 秒参考音每次多算 150 帧），表中未计；MOSS 局部 transformer 按其源码不用 KV cache（每帧第 n 次前向重算 n 个位置），若加 KV cache 可降到约 1/9。脚本：`_build/tts_compute_estimate.py`。

**由此得到的结论（判断）**：
1. CosyVoice3 每秒约 {{cv_tot}} GFLOPs，其中 flow 的 DiT 约 {{cv_dit}} GFLOPs、占 {{cv_dit_share}}%，LLM 只有约 {{cv_llm}} GFLOPs；总量约为 Qwen3-TTS-12Hz 的 {{flow_ratio}} 倍。**flow 是 CosyVoice3 端侧成本的绝对大头。**
2. 去掉 flow 不等于没有代价：Qwen3-TTS-12Hz 的 codec 解码约 {{q_codec}} GFLOPs、MTP 约 {{q_mtp}} GFLOPs，都比 talker 本身大；MOSS-TTS-Nano 总共约 {{m_tot}} GFLOPs，其中局部 transformer 约 {{m_loc}} GFLOPs。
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

{{token}}

说明：
- **CosyVoice3 每秒只有 25 个语音 token**，但每段要跑 flow（DiT 前向 20 次）+ 声码器，算力不在 token 数上。
- **Qwen3-TTS-12Hz 和 MOSS-TTS-Nano 每秒 200 个码本 token**，但主干每秒只需自回归 12.5 步，首包快；其余码本由帧内小模型逐个生成（Qwen3 的 MTP 每帧 15 步，MOSS 的 1 层局部 transformer 每帧 17 次，含 1 个文本槽位），这部分也要算进端侧延迟。
- “1 秒多少 token”要分两问：**主干步数**（决定延迟）和**码本 token 总数**（决定声学解码量），两列都给了。

**首包延迟（事实，报告自测，非端侧实测）**：Qwen3-TTS-12Hz-0.6B 首包 97 ms、RTF 0.288（vLLM，并发 1，arXiv:2601.15621）；MOSS-TTS-Nano ONNX 单核 M4 可流式（README）；CosyVoice 报告未给可比端侧首包。

---

## 5. 小结与下一步

**小结（判断）**：
1. **算子种类**：MOSS-TTS-Nano（{{U2}} 个：纯 transformer，无卷积上采样、无 Snake / STFT）< Qwen3-TTS-12Hz（{{U1}} 个：无 flow、无 STFT；MTP 帧内 15 步 + SnakeBeta codec）< CosyVoice3（{{U0}} 个：flow 20 次 DiT + Snake / NSF / STFT / iSTFT 声码器）。
2. **共有部分**：三个模型都是“transformer 自回归 + 音频解码”，transformer 那套算子三家都有；差别集中在音频侧。
3. **flow**：只有 CosyVoice3 有，因为它的语音 token 只带内容、要靠 flow 生成声学细节（§3.0）；迭代本身只是常量乘加，算力在 estimator 跑 20 次（§3.2），约占 CosyVoice3 每秒计算量的 {{cv_dit_share}}%（估算）。
4. **参数**：CosyVoice3 ≈0.86B（估算）、MOSS-TTS-Nano ≈0.14B，均 < 1B；Qwen3-TTS-12Hz 主模型 0.91B（权重元数据）+ codec 解码器约 0.11B ≈1.03B，略超 1B（其中 0.31B 为文本嵌入表）。
5. **实时性 / 全双工**：Qwen3-TTS-12Hz 首包 97 ms（报告自测）、按 4 帧（320 ms）一包流式输出，最贴“先半双工、再加打断”的路线；CosyVoice3 双向流式但每段要跑 flow；MOSS-TTS-Nano 最小、音频侧最简单。

**待确认**：
- 目标芯片的算子清单，拿到后逐项对照 §2 大表。
- Qwen3-TTS-12Hz 推理总量约 1.03B：“< 1B”按总参数算还是按名义 0.6B 算；TTS 若按约 0.7B 预算（12-10 电话），CosyVoice3、Qwen3-TTS-12Hz 都超，只有 MOSS-TTS-Nano 在内。
- CosyVoice3 的 CAM++ 与 speech tokenizer v3 为 ONNX 权重，§2.2 中这两项算子按论文结构列出，未逐层核对 ONNX 图（只影响声音克隆侧）。

**下一步**：拿到目标芯片算子清单后逐项对照大表；在服务器上实测三个模型的首包延迟与 RTF。
