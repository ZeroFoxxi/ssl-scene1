# TTS 小模型候选：0.5B 以下、24 kHz 单声道

> 要求（mentor 2026-12-17）：MOSS-TTS-Nano 效果差、48 kHz 双声道太大、不好定点化，留作备选（优点是没有新算子）；另找 2–3 个效果接近 Qwen3-TTS 的模型。条件：大小 0.3B 以内，最多不超过 0.5B；输出 ≤ 24 kHz、单声道；新算子尽量少；论文只报可训练参数，冻结部分不算，大小要按实际算。
>
> 标注：**事实** = 论文、源码或权重元数据；**估算** = 我们按源码配置累加；**判断** = 我们的结论。

## 0. 结论

**推荐 3 个：CuteTTS（首选）、M5-TTS（没有新算子）、ZipVoice（最小）。实际大小 0.14–0.37B，都是 24 kHz 单声道，中文字错误率约 1.4%，同一测试集上 Qwen3-TTS-0.6B 为 0.92%。**

| 模型 | 实际大小（合成 / 全部） | 标称 | 中文 CER / SIM | flow | 相对已分析三模型的新算子 | 定位（判断） |
|---|---|---|---|---|---|---|
| **CuteTTS-distill**（OPPO） | 0.28 / 0.37B | 0.2B | 1.47% / 0.756 | 有：DiT 头，每步 4 次 | 1 个（Snake） | 首选：音色相似度最接近大模型；已有人把整个模型放上 NPU |
| **M5-TTS**（西工大 ASLP） | 0.26 / 0.32B | 50M | 1.37% / 0.647 | 无 | **0 个** | 结构就是缩小版 Qwen3-TTS；音色相似度偏低 |
| **ZipVoice**（小米 k2） | 0.14 / 0.14B | 123M | 1.40% / 0.751 | 整个模型就是 flow，16 步 | 6 个（Zipformer） | 最小；整句非自回归，不能边生成边播 |
| 备选：Hojo-TTS-Light V2 | 0.20 / 0.29B | 约 100M | 1.19% / 0.754 | 有：DiT 头 | 1 个（Snake） | 与 CuteTTS 同一套代码和 VAE，LM 剪到 86.5M；12-13 刚发布，未见第三方复测 |
| 对照：Qwen3-TTS-12Hz-0.6B | 1.03 / 1.09B | 0.6B | 0.92% / — | 无 | — | 效果标杆，但超 0.5B |
| 对照：CosyVoice3-0.5B | 0.86 / 0.86B | 0.5B | 1.16% / 0.780 | 有 | — | 超 0.5B |
| 对照：MOSS-TTS-Nano | 0.13 / 0.14B | 0.1B | 3.13% / 0.643 | 无 | — | 备选；48 kHz 双声道 |

- **大小口径**：“合成”= 每句都要跑的部分；“全部”= 再加上只在注册音色时跑一次的参考音编码器、说话人编码器。按“全部”算都在 0.5B 以内；0.3B 以内的是 ZipVoice（0.14B）和 Hojo（0.29B），CuteTTS、M5 的合成部分也在 0.3B 以内。
- **CER / SIM**：Seed-TTS-eval 中文测试集（test-zh），CER 越低越好，SIM 越高越好；数字取自各论文 / README，复测口径略有差异，只作量级比较。Qwen3-TTS-0.6B 的中文 SIM 论文未给。
- **“新算子”**：指不在已交的《TTS大模型推理算子分析》（CosyVoice3 / Qwen3-TTS / MOSS-TTS-Nano）算子表里的算子。

## 1. 筛选

4 条硬条件：总参数 ≤ 0.5B；输出 ≤ 24 kHz 单声道；支持中文音色克隆；许可证可商用。排除下表 13 个（加 12-10 已排除的 Spark-TTS、Fish-Speech），留下 CuteTTS、Hojo-TTS-Light V2、M5-TTS、ZipVoice。

| 排除的模型 | 卡在哪条 | 具体（事实） |
|---|---|---|
| Qwen3-TTS-12Hz-0.6B | 大小 | 标称 0.6B，实际 1.03B（含 0.31B 文本嵌入表、codec 解码器） |
| CosyVoice3-0.5B | 大小 | 实际约 0.86B（LLM 0.51B + flow DiT 0.33B + HiFT 0.02B） |
| MOSS-TTS-Nano | 采样率 / 效果 | 48 kHz 双声道；中文 CER 3.13%、SIM 0.64（mentor 12-17：留作备选） |
| F5-TTS | 许可证 | 336M + Vocos 13.5M，约 0.35B，大小本身合格；但官方权重为 CC-BY-NC（非商用）。效果（中文 CER 1.56% / SIM 0.760）与 ZipVoice 同一档，而 ZipVoice 更小、同属“纯 flow”路线 |
| LeanTTS | 效果 | 18.9M（ZipVoice 剪枝蒸馏 + MeanFlow 4 步，团队 12-02 调研过），最小；但中文 CER 2.02%、SIM 0.623，音色相似度明显低于候选，达不到“接近 Qwen3-TTS”；权重是否开源【待确认】。作为 ZipVoice 路线压缩到极限的参照 |
| Audio8-TTS-0.1B | 许可证 / 算子 | 主模型 170M + codec；年营收 ≥ 200 万美元须另签商用许可；主干是 Falcon-H1（含 Mamba2 状态空间层，新算子） |
| Ming-3.0-tts-0.5B | 采样率 / 大小 | 44.1 kHz；完整包约 1.48B |
| ZONOS3-Mini | 采样率 / 大小 | 44.1 kHz；0.8–0.886B |
| VoxCPM2 | 大小 / 采样率 | 2B；48 kHz |
| dots.tts | 大小 | 2B |
| PilotTTS | 大小 | 仅 flow DiT 就 0.3B，再加 AR LM |
| Kokoro-82M | 功能 | 不支持音色克隆 |
| Pocket TTS | 功能 | 不支持中文克隆 |

## 2. 大小：标称 vs 实际

**论文和模型名只报主干：冻结的 codec / VAE、说话人编码器、文本嵌入表都不算。按全部组件算，M5 标称 50M，实际 0.32B；Qwen3-TTS 标称 0.6B，实际 1.09B。**

![各模型参数构成](图/小模型_参数构成.png)

| 模型 | 主干 LM | flow | 波形解码器 | 参考音 / 说话人编码 | 合成 / 全部 | 来源 |
|---|---|---|---|---|---|---|
| CuteTTS-distill | LM 126.9M + Patch 编码器 31.0M | DiT 73.6M | VAE 解码器 45.8M | VAE 编码器 82.1M + 说话人编码器约 10M | 0.28 / 0.37B | 事实：论文表 8（VAE 127.9M）、表 9（主干 231.8M）；VAE 按源码逐层累加与论文一致；说话人编码器为估算 |
| Hojo-TTS-Light V2 | LM 86.5M | DiT 70.5M | VAE 解码器 45.8M | VAE 编码器 82.1M + 说话人编码器约 10M | 0.20 / 0.29B | 事实：论文表 1；VAE 与 CuteTTS 同一份代码（估算按同配置） |
| M5-TTS | 主干 30.4M + 局部 MTP 19.0M + 码本嵌入 / 头 33.9M + 文本嵌入表约 65.7M | 无 | Qwen3-TTS 12Hz codec 解码器约 0.11B | codec 编码器约 0.06B | 0.26 / 0.32B | 主干 / 局部按源码配置累加；文本嵌入表 = Llama 3 词表 128256 × 512（估算）；codec 按 Qwen3-TTS tokenizer（估算） |
| ZipVoice | 文本编码器（含在 122.7M 内） | FM 解码器（含在 122.7M 内） | Vocos 13.5M | 无（直接用参考音的 mel） | 0.14 / 0.14B | 事实：论文、源码 |

## 3. 效果

**候选的中文 CER 1.19–1.47%、SIM 0.65–0.76，与 CosyVoice3-0.5B 同一档；MOSS-TTS-Nano 两项都明显落后（3.13% / 0.64），与试听结论一致。**

![中文 CER 与 SIM](图/小模型_效果.png)

- 这些是公开测试集上的客观指标，不等于听感。要用同一参考音、同一文本让各模型生成后对比试听（见 §7）。
- M5-TTS 的 SIM 0.647 来自 Hojo 论文的复测；M5 论文报中文 CER 1.37%。
- MOSS-TTS-Nano 的中文 CER 在不同论文中为 2.97–3.62%，都明显高于其他候选。

## 4. 推理流程与 flow（逐层图）

图例：绿框 = 模块；浅紫框 = flow（流匹配，多步迭代）；灰框 = 一层算子；黄标签 = 输出维度；橙框 = 重复结构；自下而上执行。维度取自论文配置表与推理源码，只画推理。

### 4.1 CuteTTS-distill（首选）

**CuteTTS = 7 层 Qwen3 结构的 LM + 4 层 DiT flow 头 + 因果卷积 VAE 解码。LM 每 160 ms 走 1 步，flow 头每步 4 次 Euler，VAE 还原 24 kHz 波形。**

![CuteTTS-distill 推理流程](图/workflow_CuteTTS-distill.png)

- **数据流（事实）**：VAE 把 24 kHz 波形压成 64 维、12.5 Hz 的 latent。每 2 帧拼成 1 个 patch，所以 LM 每秒走 6.25 步。LM 输出的隐状态作为条件，DiT 头用流匹配生成下一个 patch 的 2 帧 latent；这 2 帧再经 Patch 编码器送回 LM。VAE 解码器每帧上采样 1920 倍（16 × 8 × 5 × 3）得到波形。
- **结构（事实）**：
  - Patch 编码器：2 层，1024 维，GQA 16 / 2 头，FFN 4096。
  - LM：Qwen3 结构，7 层，1024 维，16 / 8 头，FFN 3072。
  - DiT 头：4 层，1024 维，16 / 2 头，FFN 4096，按说话人做 AdaLN-Zero 调制。
  - VAE：DAC 式因果卷积。编码器 128 通道，步长 3 / 5 / 8 / 16；解码器 1536 通道，步长 16 / 8 / 5 / 3（转置卷积核长 = 2 × 步长、深度卷积、Snake、Tanh）。
  - 说话人编码器：ECAPA 结构，704 通道。
- **flow（事实）**：蒸馏版每个 patch 跑 4 步，单路；基础版 10 步 × 2 路 CFG，采用 Sway 采样。
- **板端先例（事实）**：第三方（AXERA-TECH/CuteTTS.AXERA）把 9 个子图全部放到 AX650 NPU（U16 激活 / S8 权重）。流式首包 0.48 s，RTF 0.47–0.63；VAE 解码用 80 帧 latent 的滑动窗口。
- **Hojo-TTS-Light V2（事实）**：同一份代码，去掉 Patch 编码器，每个 12.5 Hz 帧对应 1 个 LM 步；LM 从 Qwen3-0.6B 剪枝到 7 层，1024 维，16 / 4 头，FFN 1536（86.5M）；DiT 4 层（70.5M）。Xeon CPU 上 ONNX 首包 105 ms、RTF 0.71。

### 4.2 M5-TTS（没有新算子）

**M5-TTS 就是缩小版 Qwen3-TTS：两级自回归（主干 + 局部 MTP），codec 就是 Qwen3-TTS 的 12Hz tokenizer。LM 缩到 512 维、8 + 5 层，没有 flow。**

![M5-TTS 推理流程](图/workflow_M5-TTS.png)

- **数据流（事实）**：codec 每秒 12.5 帧，每帧 16 个码本。主干每帧走 1 步，输出第 1 个码本；局部 MTP 在帧内依次生成其余 15 个码本。codec 解码器因果流式还原 24 kHz 波形。
- **结构（事实）**：
  - 主干：Llama 结构，8 层，512 维，8 / 2 头，FFN 2048。
  - 局部 MTP：5 层，结构同主干。
  - 文本分词用 Llama 3 词表（128256）。
- **与 Qwen3-TTS 的差别（事实）**：主干用普通 RoPE，没有 mRoPE，也没有 Q / K 归一化。codec 相同：训练用的 token 由 Qwen3-TTS-Tokenizer-12Hz 编码（16 码本，12.5 Hz），推理用仓库内的 Qwen3TTSTokenizer 代码，权重默认从 ASLP-lab/M5-TTS-Audio-Tokenizer 加载。
- **部署（事实）**：官方 ONNX 在 Xeon 4 核上首包 225 ms、RTF 0.653；有 Android ONNX 示例。
- **短板**：SIM 0.647，明显低于 CuteTTS（0.756）；权重许可证【待确认】（代码里的 Qwen3-TTS codec 为 Apache-2.0）。

### 4.3 ZipVoice（最小）

**ZipVoice 整句非自回归：文本编码一次，flow 解码器整句迭代 16 步，Vocos 出波形。0.14B 最小，但要等整句生成完才能播，Zipformer 带来 6 个新算子。**

![ZipVoice 推理流程](图/workflow_ZipVoice.png)

- **数据流（事实）**：
  1. 文本编码器把文本 token 按语速平均展开到 mel 帧数。
  2. flow 解码器把“噪声 + 文本条件 + 参考音 mel”一起迭代 16 步，得到 100 维 mel（24 kHz，帧移 256，93.75 帧 / 秒）。
  3. Vocos 用 iSTFT 还原波形。
- **结构（事实）**：
  - 文本编码器：Zipformer，4 层，192 维。
  - flow 解码器：Zipformer，5 段，时间降采样 1 / 2 / 4 / 2 / 1，每段 2 / 2 / 4 / 4 / 4 层，512 维，FFN 1536，4 头，深度卷积核 31 / 15 / 7。
  - Vocos：8 层 ConvNeXt，512 维，iSTFT 1024 / 256。
- **flow（事实）**：整句一起迭代 16 步，蒸馏版 4–8 步。
- **短板（判断）**：整句一次生成，不能边生成边播；用于全双工交互要按句切分，首包延迟随句长增加。

## 5. 算子：相对已分析的三模型

**M5-TTS 新增 0 个、CuteTTS 新增 1 个（Snake）、ZipVoice 新增 6 个。**

| 模块 | M5-TTS | CuteTTS-distill / Hojo | ZipVoice |
|---|---|---|---|
| LM / 主干 | Llama：Embedding、RMSNorm、GQA 注意力、RoPE、SwiGLU、Linear（同 Qwen3-TTS） | Qwen3：同左，加 Q / K RMSNorm（同 Qwen3-TTS） | 无 LM |
| flow | 无 | DiT：AdaLN-Zero、正弦时间嵌入、Euler 更新、CFG（基础版）（同 CosyVoice3 flow） | Zipformer：**BiasNorm、SwooshL / SwooshR、NonlinAttention、相对位置注意力、时间降 / 升采样、Bypass**；Euler 更新、CFG |
| 波形解码 | Qwen3-TTS codec 解码器（原样） | 因果卷积、转置卷积、深度卷积、**Snake**、Tanh | Vocos：ConvNeXt（深度卷积、LayerNorm、GELU）、iSTFT（同 CosyVoice3 HiFT） |
| 参考音 | Qwen3-TTS codec 编码器 | VAE 编码器（跨步卷积）+ ECAPA 说话人编码器（与 CosyVoice3 的 CAM++ 同类） | 直接用参考音 mel（STFT + mel 滤波） |
| **新增个数** | **0** | **1**：Snake（= 不带 β 的 SnakeBeta，x + sin²(αx)/α） | **6** |

- 加粗的是新算子。芯片能否支持，要等国内同事的目标芯片算子清单再逐项对照【待确认】。
- ZipVoice 的 6 个：
  - **BiasNorm**：x / RMS(x − b) · exp(γ)（b、γ 可学习），替代 LayerNorm。
  - **SwooshL / SwooshR**：SwooshL = log(1 + eˣ⁻⁴) − 0.08x − 0.035，SwooshR = log(1 + eˣ⁻¹) − 0.08x − 0.313261687，替代 Swish。
  - **NonlinAttention**：用注意力权重对 tanh 门控后的特征加权。
  - **相对位置注意力**：Zipformer 版，位置编码另算一路分数。
  - **时间降 / 升采样**：softmax 加权平均降采样，重复升采样。
  - **Bypass**：可学习的逐通道残差插值。

## 6. 与 MOSS-TTS-Nano（备选）的关系

- **MOSS（事实）**：没有新算子（相对已交三模型），0.14B，但输出 48 kHz 双声道，中文 CER 3.13%，mentor 12-17 定为备选。
- **判断**：
  - 如果最看重“不加算子”，M5-TTS 是比 MOSS 更好的同类替代：同样 0 个新算子，中文 CER 从 3.13% 降到 1.37%，输出 24 kHz 单声道。代价是大小从 0.14B 到 0.32B。
  - 如果最看重效果，选 CuteTTS：加 1 个 Snake 算子，SIM 0.756。

## 7. 待确认与下一步

**待确认**

- 0.3B / 0.5B 按“合成部分”还是“全部组件”算（参考音 / 说话人编码器只在注册音色时跑一次）。
- “LLM 用 Qwen 0.6B”的含义。是否指 LM 用 Qwen3-0.6B 结构？CuteTTS / Hojo 的 LM 正是 Qwen3 结构，Hojo 的 LM 由 Qwen3-0.6B 剪枝而来。
- M5-TTS 权重许可证【待确认】。Hojo V2 刚发布，效果待复测。
- 目标芯片算子清单（Snake、Zipformer 系列能否支持）。

**下一步**

1. **统一试听**：同一段中文参考音 + 同 5 句文本，CuteTTS / M5 / ZipVoice / Qwen3-TTS 各生成一遍，统一 24 kHz 单声道、同响度后对比。
2. **测板端代价**：每个模型按流式一包算最大 feature map、KV 缓存、权重（沿用 12-16 内存估算方法）。
3. **定 1 个深挖**：按试听 + 内存 + 算子定一个，补逐层算子表和 flow 公式。

## 8. 来源

| 模型 | 来源 |
|---|---|
| CuteTTS | arXiv:2608.08638（表 8 VAE 127.9M；表 9 主干 228.6M / 蒸馏 231.8M；Seed-TTS-eval 结果）；github.com/OPPO-Mente-Lab/CuteTTS（Apache-2.0） |
| CuteTTS 板端 | github.com/AXERA-TECH/CuteTTS.AXERA（docs/implementation.md、docs/npu2.md） |
| Hojo-TTS-Light V2 | arXiv:2612.20795（表 1 LM 86.5M、DiT 70.5M；效果表）；github.com/HojoAI/Hojo-TTS-Light-V2（LICENSE 为 Apache-2.0） |
| M5-TTS | arXiv:2611.10162；github.com/ASLP-lab/M5-TTS（README、m5/model/flavors.py、m5/codec_qwen12hz：Qwen 12Hz codec 实现为 Apache-2.0） |
| ZipVoice | arXiv:2506.13053；github.com/k2-fsa/ZipVoice（Apache-2.0） |
| Qwen3-TTS / CosyVoice3 / MOSS | arXiv:2601.15621、arXiv:2505.17589；HF 权重元数据；已交《TTS大模型推理算子分析》 |
| 排除项 | Audio8_TTS 仓库 guides/models/preview-0.1b.md（许可证）；ZONOS3-Mini arXiv:2611.16525；VoxCPM2 arXiv:2606.06928；dots.tts arXiv:2606.07080；PilotTTS arXiv:2605.27258 |

图与数据生成脚本：`_build/tts_small_candidates_data.py`（参数构成、效果、新算子、逐层 workflow 规格）、`_build/plot_tts_small_candidates.py`（出图）。
