# MOSS 解码器的“线性层 + 重排”上采样：代码实现与用到我们网络的分析

> 2026-12-17。依据：MOSS-Audio-Tokenizer-Nano 的 config 与模型代码（`03_TTS大模型/资料/模型配置/OpenMOSS-Team__MOSS-Audio-Tokenizer-Nano/`），以及复现脚本 `code/tts_llm/linear_upsample/linear_upsample_demo.py`（只用 numpy，可直接运行）。
> 标注：**事实**（源码 / config / 运行结果）、**估算**（按示意配置算）、**判断**（需实验验证）。

## 一句话

**MOSS 解码器没有卷积层；它的上采样 = 输出投影 `Linear(256 → h·c)` + 一次 `reshape/permute`（零参数、零计算）。两步合起来与“核长 = 步长 = h”的转置卷积数学上完全等价（复现误差 0）。** 它省内存的原因不是算子特别，而是**宽的特征只出现在低帧率处，到采样率时宽度只剩 1**；用到我们网络上，能省多少取决于现网最大的 feature map 在哪一层（待确认）。

---

## 1. 代码怎么实现的（事实）

### 1.1 解码器由什么组成（`config.json` 的 `decoder_kwargs`）

8 个模块交替排列：4 个 `PatchedPretransform`（重排）+ 4 个 `Transformer`（`ProjectedTransformer`）。

| 顺序 | 模块 | 关键参数 | 1 秒音频的形状（通道 × 位置） |
|---|---|---|---|
| 0 | 码本解码输出 | — | 768 × 12.5 |
| 1 | PatchedPretransform | `patch_size 4` | 192 × 50 |
| 2 | Transformer T1 | `input_dimension 192`，`d_model 256`，4 层，`output_dimension 768`，`context_duration 10 s` | 768 × 50 |
| 3 | PatchedPretransform | `patch_size 2` | 384 × 100 |
| 4 | Transformer T2 | 384 → 256，2 层 → 768，窗口 8 s | 768 × 100 |
| 5 | PatchedPretransform | `patch_size 2` | 384 × 200 |
| 6 | Transformer T3 | 384 → 256，2 层 → 768，窗口 6 s | 768 × 200 |
| 7 | PatchedPretransform | `patch_size 2` | 384 × 400 |
| 8 | Transformer T4 | 384 → 256，4 层 → **240**，窗口 4 s | 240 × 400 |
| 9 | 最后一次重排 ×240 | — | **1 × 96000** |

96000 = 48 kHz × 2 声道：左右声道交错成一条序列（`_flatten_channels_for_codec`，第 2721 行起：`transpose(1, 2).view(b, 1, -1)`），解码完再拆回 2 声道。所以“位置”的时间分辨率是 1 / 400 s = 2.5 ms，每个位置最后吐出 240 个交错采样点（左右各 120 个）。

### 1.2 两段关键代码（原文）

**ProjectedTransformer.forward**（`modeling_moss_audio_tokenizer.py` 第 1893–1914 行）：

```python
x = self.input_proj(x.transpose(1, 2))        # Linear(input_dimension → 256)
x = self.transformer(x, ...)                  # 因果 Transformer（LayerNorm、RoPE、4 头、FFN 1024 GELU、窗口掩码）
x = self.output_proj(x).transpose(1, 2)       # Linear(256 → output_dimension)，即 768 / 768 / 768 / 240
```

**PatchedPretransform.decode**（第 1941–1947 行）：

```python
b, dh, l = x.shape                            # (b, d·h, l)
d = dh // h
x = x.reshape(b, d, h, l).permute(0, 1, 3, 2).reshape(b, d, l * h)   # → (b, d, l·h)
```

重排的含义：**输出[c, t·h + j] = 输入[c·h + j, t]**。也就是把第 t 个位置的 d·h 个数，切成 h 份，每份 d 个，按时间顺序排到 t·h … t·h + h − 1 这 h 个新位置上。没有参数，不做乘加，NPU 上通常只是改内存排布（或由编译器融进下一层的读地址）。

### 1.3 为什么等价于转置卷积（事实，已数值验证）

把输出投影的权重 `W`（形状 `c·h × 256`）重新排成 `Wt[i, c, j] = W[c·h + j, i]`（形状 `256 × c × h`，即 PyTorch `ConvTranspose1d` 的权重排布），则

$$y[c,\ t\,h + j] \;=\; \sum_i W_{c h + j,\ i}\; x[i,\ t] \;=\; \sum_i \mathrm{Wt}[i, c, j]\; x[i, t]$$

这正是 `ConvTranspose1d(256 → c, kernel_size = h, stride = h)` 的定义（每帧在输出上“盖”一个长 h 的章，相邻章首尾相接、不重叠）。复现脚本输出：

```
[等价] Linear(256→768) + 重排×2  vs  ConvTranspose1d(256→384, k=2, s=2)：输出 (384, 100)，最大误差 0.0e+00
[等价] Linear(256→240) + 重排×240  vs  ConvTranspose1d(256→1, k=240, s=240)：输出 (1, 2400)，最大误差 0.0e+00
```

与普通声码器转置卷积的区别只有一条：**普通的核长通常是步长的 2 倍（如 HiFi-GAN、DAC：k = 2s），相邻帧的章互相重叠相加；MOSS 是 k = s，不重叠。** 也等价于图像里的 PixelShuffle（sub-pixel 卷积）的一维版，和 Tacotron 的“每步输出 r 帧”（reduction factor）是同一个做法。

### 1.4 流式时的好处（事实）

```
[流式] 核长 = 步长 = 4：每个输出点依赖 1 帧输入（各段独立，不用缓存）
[流式] 核长 8 > 步长 4：每个输出点最多依赖 2 帧输入（段间重叠相加，要缓存上一帧）
```

k = s 时上采样本身无状态，流式只需管 Transformer 的 KV 缓存（MOSS 用环形缓存，窗口 10 / 8 / 6 / 4 s）。

---

## 2. 为什么 MOSS 解码器内存小（事实 + 估算）

feature map 大小 = 通道数 × 长度。MOSS 的做法是**宽度随长度反向收缩**：

| | 每秒长度 | 宽度 | 每秒元素数 |
|---|---|---|---|
| T1 输入 / 输出 | 50 | 192 / 768 | 0.96 万 / 3.84 万 |
| T4 内部（d_model / FFN） | 400 | 256 / 1024 | 10.2 万 / 41.0 万 |
| T4 输出 | 400 | 240 | 9.6 万 |
| 最终波形 | 96000 | **1** | 9.6 万 |

**整条链路没有“采样率长度 × 多通道”的张量**；最大的是 T4 的注意力分数（4 头 × 400 × 400 = 64 万 / 秒，非流式）和 FFN 中间层（41 万 / 秒）。作为对照，Qwen3-TTS 的卷积 codec 解码器末级是 96 通道 × 24000 = 230 万 / 秒（见《TTS三模型推理内存估算.xlsx》）。

**它没有省掉的**：Transformer 的注意力分数（随窗口平方增长；10 秒整句非流式时 4 × 4000 × 4000 = 6400 万，见内存估算表最坏情况）、KV 缓存、权重。所以“内存小”要配合流式分块才成立。

---

## 3. 能不能用到我们的网络上（判断，需确认现网后实验）

我们现网 TTS（mentor 12-16 提到）：参数 500 多 K、内存 1.8 M、8 kHz。能省多少，**取决于这 1.8 M 里最大的 feature map 在哪**【待确认：现网各层 feature map 尺寸与内存构成；声码器是 Griffin-Lim 还是神经声码器】。分三种情况：

### 3.1 若最大 feature map 在“卷积声码器的上采样段”（收益最大）

用 8 kHz、hop 80（100 帧 / 秒）、主干 128 通道的**示意配置**估算（脚本第 4 部分）：

```
A 卷积逐级上采样（HiFi-GAN 类）      最大在「上采样 ×4」 16 × 8000 = 128.0 K 元素（INT8 125.0 KB）
B 线性头（WaveNeXt / MOSS 末级）     最大在「帧率主干」 128 × 100 =  12.8 K 元素（INT8  12.5 KB）
C MOSS 式逐级（帧率 ×2 ×2 后线性头）  最大在「400 帧/秒」 64 × 400 =  25.6 K 元素（INT8  25.0 KB）
A / B = 10 倍；A / C = 5.0 倍
```

即：最大 feature map 约降一个数量级；线性头只有 128 × 80 = 10,240 个参数。公开先例：WaveNeXt（ASRU 2023）把 Vocos 的 iSTFT 头换成“线性层 + 重排”，作者报告音质好于 Vocos、速度相当（12-25 按论文摘要更正，此前写成“音质相当、速度更快”）。

### 3.2 若现网用 Griffin-Lim（无神经声码器）

Griffin-Lim 的内存在 STFT 谱（频点数 × 帧数，复数）与几十次迭代上。可以用“帧率主干 + 线性头”的小神经声码器替换 Griffin-Lim：直接从 mel 出波形、一次前向、无迭代。内存与算力是否更省，要和现网 Griffin-Lim 的迭代次数、FFT 点数对比【待确认】；音质通常明显优于 Griffin-Lim（判断）。

### 3.3 若最大 feature map 在声学模型内部（帧率上的 Conv1d 128）

把同一招用在声学模型输出端：解码器在 1/r 帧率上运行，最后 `Linear(128 → r·80)` + 重排输出 r 帧 mel（即 Tacotron 的 reduction factor）。解码器每层激活缩小 r 倍；若解码器里有自注意力，注意力矩阵缩小 r² 倍。代价：r 太大韵律与细节变差（Tacotron 常用 r = 2~3）（判断）。

### 3.4 风险（判断）

1. **段间不连续**：k = s 不重叠，相邻段之间没有平滑，可能出现帧边界的周期性噪声。MOSS 的对策是在 50 → 100 → 200 → 400 Hz 每级都放 Transformer，让相邻位置在低帧率上先“商量好”；8 kHz 小模型可用“逐级 ×2 + 小卷积 / 小注意力”替代。
2. **最后一级的段长**：MOSS 末级每段 240 点（2.5 ms，96 kHz 交错）；8 kHz 下同样 2.5 ms 只有 20 点，单个线性层能拟合（判断），但需要训练验证音质。
3. **要重训**：不能直接改现网权重；需要用现有数据训练一个线性头声码器（或声学模型的 r 帧输出），与现网做 A/B 听测和 MCD / PESQ 对比。

---

## 4. 建议的下一步（判断）

| 步骤 | 做什么 | 产出 |
|---|---|---|
| 1 | 拿到现网逐层 feature map 尺寸（或推理内存 profile），确认 1.8 M 的最大项在哪一层 | 一张“层 → 尺寸 → 内存”表 |
| 2 | 若在声码器：用现网 mel 训练“帧率主干 + 线性头”8 kHz 声码器，对比 A（现网）/ B / C 三种结构的内存、MCD、听感 | 内存与音质对照表 |
| 3 | 若在声学模型：试 r = 2 / 3 的多帧输出 | 同上 |
| 4 | 板端验证：确认 reshape / permute 在目标 NPU 上是零拷贝或可融合【待确认算子清单】 | — |

---

## 附：脚本

`code/tts_llm/linear_upsample/linear_upsample_demo.py`：

1. `moss_patched_decode`：逐行照搬 MOSS 重排；
2. `check_equivalence`：线性 + 重排 vs 转置卷积（k = s）逐点比较；
3. `receptive_frames`：改动一帧输入，数输出依赖几帧，说明 k = s 时无需缓存；
4. `memory_compare`：8 kHz 示意配置的最大 feature map 对比（不是现网配置）。
