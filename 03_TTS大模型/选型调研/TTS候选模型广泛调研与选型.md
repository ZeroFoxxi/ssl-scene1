# TTS 大模型候选 —— 广泛调研与选型（< 1B，端侧全双工）

> 目的：不局限于少数几个模型，把 2025–2026 年可开源获取、参数 < 1B、支持中文的 TTS 盘一遍，
> 按"端侧全双工语音交互 demo"的真实需求打分，再决定把哪 2–3 个带进"算子分析"做深挖。
> 标注约定：【事实】来自论文/官方仓库/模型卡；【判断】是我的分析；【待确认】需进一步核实。

---

## 0. 一句话结论

**正文深挖 3 个，覆盖三种主流架构，而不是三个同类：**

1. **CosyVoice3-0.5B** —— LLM + 流匹配(DiT) + 声码器；中文/方言最强、双向流式、Apache。
2. **Qwen3-TTS-12Hz-0.6B-Base** —— LLM + 多码本编解码器(MTP，无 flow)；首包 97ms、最适合全双工、Apache。
3. **ZipVoice (123M)** —— 纯 NAR 流匹配、无 LLM；体积最小、最省算力、最贴端侧芯片。

**另留 MOSS-TTS-Nano 作"纯自回归 token"类的最简算子参照；Spark-TTS / Fish-Speech 因许可证非商用排除。**

**yuxin 资料（12-10 读）佐证**：ZipVoice 是团队调研过的 LeanTTS（18.9M）的教师模型；Qwen3-TTS 团队已实际用于克隆生成数据。团队现有路线是超小端侧模型，<1B 模型更可能作教师 / 上限参照（见 §6）。

理由见第 3 节选型矩阵与第 4 节逐个点评。

---

## 1. 为什么要"按架构选"，而不是"按谁最火选"

mentor 要的是**算子分析**（见 `算子分析/`）。不同 TTS 的算子差异，几乎完全由**架构类别**决定，而不是由名字决定。所以深挖对象应当覆盖主流架构类别，这样一张"算子大表"才能代表整个设计空间，而不是把三个长得差不多的模型重复算三遍。

团队（yuxin《语音大模型调研》）的分类口径是**连续型**（声学模型 → Mel → 声码器，并行）与**离散型**（Codec LLM 出离散 token，自回归）。下面四类是在这个二分下再细分：C 类 = 连续型；B、D 类 = 离散型；A 类 = 离散 token + 连续 flow 的混合（yuxin 归离散型）。

当前 < 1B 中文 TTS 可归为四类【判断】：

| 类别 | 代表 | 核心算子特征 | 端侧含义 |
|---|---|---|---|
| A. LLM + 流匹配 + 声码器 | CosyVoice2/3 | Transformer + DiT/U-Net + iSTFT 声码器；算子种类最多 | 质量高，但算子杂（flow ODE、Snake、iSTFT），NPU 落地工作量大 |
| B. LLM + 多码本编解码器(codec) | Qwen3-TTS、FireRedTTS2 | Transformer 为主 + 轻量因果解码器，无 flow | 首包延迟最低、最适合全双工；算子相对规整 |
| C. 纯 NAR 流匹配(无 LLM) | ZipVoice、F5-TTS、X-Voice、LeanTTS、Matcha | 只有 encoder + flow 估计器，无自回归大模型 | 体积最小、最省算力、算子最少 → 端侧最友好 |
| D. 纯自回归 token(codec LM) | MOSS-TTS-Nano、Spark-TTS | 一个 GPT + codec 解码器，端到端 | 结构最简、最好理解，是算子分析的"最简基线" |

---

## 2. 候选清单（广度：17 个，含排除项；12-10 据 yuxin 资料补 LeanTTS、sanoTTS、X-Voice）

全部为【事实】（架构/参数/许可证来自论文或官方模型卡），含来源。参数口径见 `算子分析/` §0：通常只算主干 LM，声学侧另计。

| 模型 | 出品 | 规模(主干) | 架构类 | 中文 | 零样本克隆 | 流式/首包 | 许可证 | 是否入选深挖 |
|---|---|---|---|---|---|---|---|---|
| **CosyVoice3** | 阿里通义 | 0.5B / 1.5B | A | 强（18+方言） | ✓ | 双向流式 ~150ms | Apache-2.0 | **✓ 正文1** |
| **Qwen3-TTS-12Hz** | 阿里Qwen | 0.6B / 1.7B | B | 强 | ✓ | 97ms 首包 | Apache-2.0 | **✓ 正文2** |
| **ZipVoice** | 小米/k2-fsa | **123M**（AM 122.7M；含 Vocos 136.2M） | C | 好（中文 CER 1.42 / SIM 75.2，16 步） | ✓ | NAR(非流式) | 开源(待核实) | **✓ 正文3** |
| LeanTTS | 论文 arXiv 2610.34408 | **18.9M**（AM 13.3M + Vocos 2.1M + 多音字 3.3M） | C（ZipVoice 压缩版，MeanFlow 4 步） | 中文 CER 2.02 / SIM 62.3 | ✓ | NAR；CPU RTF 0.049 | 【待确认】 | 端侧压缩参照（yuxin 已调研） |
| sanoTTS | 开源项目 arXiv 2608.21378 | **1.55M** | VITS 蒸馏 | 中文音色未正式导出 | ✗ 单音色 | 一次前向 | GPLv3 | 极小模型参照（yuxin 已调研） |
| **MOSS-TTS-Nano** | 复旦/OpenMOSS | <1B | D | 支持 | ✓ | 流式 | 开源 | ✓ 简化基线 |
| CosyVoice2 | 阿里通义 | 0.5B | A | 强 | ✓ | 双向流式 150ms | Apache-2.0 | 前代对照 |
| F5-TTS | 上海交大等 | 336M | C（DiT 流匹配） | 支持 | ✓ | NAR | 数据CC-BY-NC | 备选(许可注意) |
| X-Voice | 论文 arXiv 2605.05611 | 0.4B | C（F5-TTS 扩展，IPA 统一音素） | 30 语种含中文 | ✓ 无需参考文本 | NAR | 【待确认】 | 备选（yuxin 表中列出） |
| Spark-TTS | HKUST等 | 0.5B | D | zh+en | ✓ | — | **CC-BY-NC-SA** 非商用 | ✗ 许可证 |
| IndexTTS2 | B站 | 【待确认】 | D(AR) | 支持 | ✓ 情感/时长可控 | 【待确认】 | 开源 | 备选 |
| FireRedTTS-2 | 小红书 | 【待确认】 | B | 支持 | ✓ | 12.5Hz流式/对话 | 开源 | 备选(全双工对话值得看) |
| VoxCPM2 | 面壁OpenBMB | 0.5B/0.6B/2B | C(tokenizer-free) | 强（9方言） | ✓ | 流式/48kHz | 开源(待核实) | 备选 |
| Matcha-TTS | 爱丁堡等 | ~18M | C | 需自训 | ✗(非零样本) | NAR | MIT | ✗ 无中文零样本 |
| Kokoro | 社区 | 82M | — | 弱 | **✗ 不支持克隆** | 快 | Apache | ✗ 无克隆 |
| Fish-Speech/OpenAudio | fishaudio | ~4B | D | 强 | ✓ | 流式 | 非商用 | ✗ 体积+许可 |
| Pocket/KittenTTS等 | 各家 | 2M–100M | 轻量 | 弱/不明 | 部分✓ | 快 | 多样 | ✗ 中文不足 |

---

## 3. 选型打分矩阵（面向"端侧全双工中文 demo"）

权重按本任务真实需求【判断】：中文质量、流式低延迟、端侧算子友好、许可证最重要；
纯英文 benchmark 不是重点。打分 1–5（5 最好）。

| 维度(权重) | CosyVoice3-0.5B | Qwen3-TTS-0.6B | ZipVoice-123M | MOSS-Nano | Spark-0.5B |
|---|---|---|---|---|---|
| 中文/方言质量 (×3) | 5 | 5 | 4 | 3 | 3 |
| 流式/首包延迟 (×3) | 4(双向流式) | 5(97ms) | 2(NAR非流式) | 4 | 2 |
| 零样本克隆 (×2) | 5 | 5 | 4 | 4 | 4 |
| 端侧算子友好/体积 (×3) | 2(flow+iSTFT杂) | 3 | **5(最小最省)** | 3 | 3 |
| 许可证可商用 (×2) | 5 | 5 | 4(待核实) | 4 | **1(非商用)** |
| 成熟度/可得性 (×1) | 5 | 4(较新) | 4 | 3 | 4 |
| **加权合计（满分 70）** | **58** | **63** | **53** | **49** | **38** |

> 12-10 修正：① 上一版合计算错（各项相加有误），已逐项重算；② ZipVoice 中文分 3 → 4，依据 LeanTTS 论文 / yuxin 文档中 ZipVoice 中文 CER 1.42。排序不变：Qwen3-TTS > CosyVoice3 > ZipVoice > MOSS-Nano > Spark-TTS。

> 说明：Qwen3-TTS 因"首包最低 + 架构规整 + 可商用"综合第一，正好对应全双工场景；
> CosyVoice3 中文/方言与成熟度最佳，是质量上限参照；
> ZipVoice 加权不是最高，但它代表"最省算子/最易上端侧芯片"的一极，算子分析里**必须有这一类**，故仍入选正文。
> Spark-TTS 技术不差，但 **CC-BY-NC-SA 非商用**，产品化不可用，直接排除。

---

## 4. 逐个点评（为什么选/为什么不选）

- **CosyVoice3-0.5B【选·正文】**：中文和方言（18+）是公认第一梯队，双向流式，Apache 可商用，社区成熟。代价：算子最杂（DiT 流匹配 + CFG + Snake 激活 + iSTFT 声码器），端侧芯片落地工作量最大——这恰恰是算子分析要暴露的问题。
- **Qwen3-TTS-12Hz-0.6B-Base【选·正文】**：首包 97ms（官方 vLLM 环境，concurrency=1）【事实，需独立复现】，多码本 12.5Hz + MTP + 因果 Code2Wav，**无 flow**，算子比 A 类规整，最契合"全双工低延迟"。Apache。缺点：较新（2026-01 开源），长期稳定性待观察。
- **ZipVoice-123M【选·正文】**：仅 123M，比 F5-TTS(336M)小约 3×，蒸馏版 4 NFE 比 F5 快 20×+【事实】。纯 NAR 流匹配、无自回归大模型，算子最少、最省内存——端侧芯片最友好的一极。中文 CER 1.42 / SIM 75.2（16 步）【事实，测试集待核对】。它还是 LeanTTS 的教师：剪枝蒸馏到 18.9M 后中文 CER 2.02，说明这一类有成熟的"再压缩"路径。缺点：非流式（整句生成），许可证需核实。
- **MOSS-TTS-Nano【留·简化基线】**：GPT2 式主干(768/12/12) + 16 码本 codec，纯自回归，结构最简单，适合讲清楚"最朴素的 TTS 算子长什么样"。
- **F5-TTS-336M【备选】**：NAR 流匹配(DiT)质量好，但中文零样本不如 CosyVoice，且数据许可 CC-BY-NC，ZipVoice 已能代表这一类，故降为备选。
- **FireRedTTS-2【备选·值得关注】**：12.5Hz 流式 + 多说话人对话/播客，和"全双工对话"方向很贴，但参数量未确认，先标【待确认】，若做"ASR+LLM+TTS 对话"阶段可再评估。
- **IndexTTS2 / VoxCPM2【备选】**：各有亮点（情感时长可控 / tokenizer-free 多方言），但前者规模未确认、后者旗舰 2B 超限（0.5B 变体可用但较新），暂不进正文。
- **Spark-TTS / Fish-Speech / Kokoro / Matcha【排除】**：Spark、Fish 非商用许可；Kokoro 不支持音色克隆；Matcha 无中文零样本克隆。均不满足硬需求。

---

## 5. 待确认问题（需查模型卡/问 mentor）

1. 目标端侧芯片是哪款？决定"算子友好度"那一列从判断变事实，也决定 ZipVoice vs Qwen3-TTS 的取舍。
2. demo 是否要**音色克隆**、要到几秒参考音（规划 v2 提过克隆分档）？不要克隆则 ZipVoice/轻量方案权重上升。
3. ZipVoice、VoxCPM2 的确切开源许可证（能否商用）。
4. IndexTTS2、FireRedTTS-2 的主干参数量。
5. 全双工是否要求"边听边说"的真流式？若是，Qwen3-TTS(B类)、FireRedTTS2 优先，ZipVoice(NAR)不合适。

---

## 6. 团队已有路线（yuxin 资料）对选型的影响

详见 `资料/yuxin资料梳理与可借鉴点（2026-12-10）.md`。要点：

- 团队现有 TTS 都是超小端侧模型：sanoTTS 1.55M、LeanTTS 18.9M（调研）、我们的 VITS 39.1M、已交付 AM（FastSpeech2 式）。<1B 的大模型在团队里实际用作**数据生成器 / 教师**（Qwen3-TTS 生成数据训 VITS）。【事实】
- 因此 <1B 模型在 demo 里可能有两种角色：**A. 直接上端侧**；**B. 作教师 / 云端，端侧跑蒸馏小模型**。若是 B，算子分析的重点要从大模型本身转到蒸馏后的小模型（Zipformer + MeanFlow + Vocos 这类）。【判断，待和 mentor 确认】
- 无论 A 还是 B，正文三个模型都不用换：Qwen3-TTS（教师 / 全双工候选）、CosyVoice3（质量上限）、ZipVoice（可压缩到端侧的一类）。

---

## 来源

- CosyVoice3：arXiv 2505.17589；CosyVoice2：arXiv 2412.10117；官方仓库 FunAudioLLM/CosyVoice（Apache-2.0）。
- Qwen3-TTS：技术报告 / QwenLM/Qwen3-TTS（Apache-2.0）；首包 97ms 为官方数据。
- ZipVoice：arXiv 2506.13053；k2-fsa/ZipVoice。F5-TTS：arXiv 2410.06885。
- Spark-TTS：arXiv 2503.01710；HKUSTAudio/SparkAudio 模型卡（CC-BY-NC-SA-4.0）。
- IndexTTS2：arXiv 2506.21619（AAAI-26）。FireRedTTS-2：arXiv 2509.02020。VoxCPM2：arXiv 2606.06928 / 官方仓库。
- MOSS-TTS：arXiv 2603.18090；MOSS-Audio-Tokenizer：arXiv 2602.10934。
- LeanTTS：arXiv 2610.34408。sanoTTS：arXiv 2608.21378 / Hugging Face ampixa/sanoTTS（GPLv3）。MeanFlow：arXiv 2505.13447（NeurIPS 2025）。
- yuxin 文档 3 份（12-02 / 12-04），提取文本见 `资料/yuxin文档提取/`。
- landscape 交叉参考（SEO 博客，仅作线索、以论文/模型卡为准）：cekura.ai、datacamp、micdrop.dev、findskill.ai 等 2026 开源 TTS 盘点。

> 注：许可证与参数以官方模型卡为准；本表若与模型卡冲突，以模型卡更新。
