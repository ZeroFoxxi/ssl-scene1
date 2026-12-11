# 麦克风专题总结：摆放影响 · 2 麦 · 耳机快速 demo

更新：2026-12-11　　标注：【论文】【竞品】公开资料；【仿真】我们的仿真；【几何】按公式计算；【判断】我们的分析

## 结论

1. **摆放对定位算法的影响（6 麦以内）**
   - 影响最大的三项是孔径、安装高度（仰角）、麦克风坐标的准确度。
   - 形状（线阵 / 环形）和 4 → 6 麦的影响都在 1° 量级。
   - 经典方法（SRP-PHAT、MUSIC）对坐标误差敏感；神经网络对毫米级误差不敏感，但换阵列或换安装方式要重新训练。
2. **2 麦只能测一个角度，同一时刻可靠地测一个人。**
   - **会议中屏**：测向比同位置的 4 / 6 麦线阵低 14–22 个点【仿真】，波束几乎没有增益（≤ 0.9 dB）。只适合"单人发言的大致方向 + 摄像头人脸确认"。
   - **耳机**：要分两种。
     - 单只耳机 2 麦（耳柄上间距约 1–2 cm）只能分前后，2 m 外基本测不出方位【仿真，11-23《情况 1 分析》已汇报】；
     - 两耳各 1 麦能测左右方位，公开实录中位误差约 4–9°【论文】，但前后分不开，要靠转头或摄像头。
3. **耳机快速出 demo**
   - 已有：11 月已选定测向方法（GEVD-MUSIC，两耳组阵），做了 60 s 多人对话全流程仿真和演示图；mentor 11-30 的演示网页也已有。这些都是模拟数据。
   - 还缺：实录或实时的结果。
   - 这次新查到的公开方法按 11-23 的分类归入五类（第 3 节）。其中 LOCATA 助听器实录（每耳 2 麦）有公开误差可对照：7.2–11.8°。
   - demo 走离线实录、实时演示还是体验演示，请 mentor 定【待确认】。

---

## 1 麦克风摆放对定位算法的影响（6 麦以内）

| 摆放因素 | 对误差的影响（代表性论文，≤ 6 麦） | 对算法的影响 | 6 麦会议中屏的做法【判断】 |
|---|---|---|---|
| ① 形状：线阵 / 环形 | 小：同麦数下平均误差差 0.4°；两人同时说时线阵小约 5° | 线阵只能测与轴线的夹角，偏离正前方时精度约按 1 / cosθ 变差 | 6 麦横向线阵 |
| ② 麦数：2 / 4 / 6 | 2 → 4 麦大，4 → 6 麦小（1.4° → 1.2°） | 经典方法的计算量按麦对数增长（4 麦 6 对，6 麦 15 对） | 6 麦；4 麦作低成本版 |
| ③ 孔径与间距 | 大：孔径比麦数重要；3 麦 4 cm 的子阵误差最大 | 间距超过半波长出现假方向（3.5 cm → 4.9 kHz 以上） | 孔径 17.5 cm、间距 3.5 cm |
| ④ 安装位置：高度、贴墙 | 大：上边框不补偿时，60° 方向偏 5–10°（几何）；前墙反射使线阵测向少约 10 个点（仿真） | 线阵把仰角当成方位；墙面镜像让自由场模型失配 | 下边框；上边框要用人脸仰角补偿 |
| ⑤ 麦克风坐标误差 | 中：3–5 mm 误差使 SRP-PHAT 掉 3–7 个点，CNN 基本不变 | 经典方法直接用坐标算时延，端点麦的误差影响最大 | 端点麦公差要严，或用神经网络 |
| ⑥ 换阵列 / 换安装 | 大：固定阵列训练的网络，坐标偏差超过约 1 cm 明显变差；预训练模型直接用在贴墙会议室只有 13–29%（仿真） | 网络把阵列几何"学"进了权重 | 按最终摆法和安装环境训练 |

![形状与麦数](../figures/fig_placement_shape_count.png)

![仰角偏差](../figures/fig_array_elevation_bias.png)

![坐标误差](../figures/fig_placement_perturb.png)

**关键数字**
- **形状、麦数**【论文】：IPDnet 表 III（仿真，两人同时说）。
  - 线阵 2 / 4 / 6 麦平均误差 2.1 / 1.4 / 1.2°，环形 4 / 6 麦 1.8 / 1.6°；
  - 漏检率环形略低（4 麦 5.4% vs 4.7%，6 麦 4.7% vs 3.5%）。
- **孔径**
  - 【论文】LOCATA 实录：DICIT 阵列 3 麦、间距 4 cm 的子阵误差最大（9.1°）。作者认为麦数"在一定程度上可以和孔径互换"。
  - 【仿真】6 麦孔径 10.5 → 17.5 cm，测向 70% → 88%。
- **安装高度**【几何】：人在 60°、水平距离 1.5 m 时，线阵装下边框偏 1.9°，65 英寸上边框偏 5.1°，86 英寸上边框偏 9.6°。
- **坐标误差**【论文】：Chakrabarty & Habets，4 麦线阵、间距 3 cm，中间两麦移 3–5 mm。SRP-PHAT 掉 3.1–6.7 个点，CNN 变化在 ±1.6 个点内。
- **换阵列**【论文】：RealMAN 实录，"阵列可变"训练在静止说话人上与固定阵列相当（87.1% vs 87.0%），移动说话人差约 7 个点（78.8% vs 85.4%）。

**代表性论文（10 篇 + 1 篇参照）**

| # | 论文 | 麦数与摆法 | 数据 | 说明哪一项 |
|---|---|---|---|---|
| 1 | IPDnet（IEEE/ACM TASLP 2024） | 2 / 4 / 6 麦线阵，4 / 6 麦环形 | 仿真 | ① ② ⑥ |
| 2 | Liu 等（arXiv 2210.10265） | 4 麦线阵 vs 环形，孔径 8 cm | 仿真 | ① 一人 vs 两人 |
| 3 | SMP-PHAT（Grondin 等，arXiv 2203.14409） | ReSpeaker 4 麦 6.4 cm、6 麦 9.3 cm 等 | 仿真 | ② ③ |
| 4 | LOCATA 挑战赛（IEEE/ACM TASLP 2020） | DICIT 3 麦子阵，4 cm | 实录 | ③ |
| 5 | Chakrabarty & Habets（arXiv 1705.00919） | 4 麦线阵，3 cm | 仿真 | ⑤ |
| 6 | Kowalk、Doclo、Bitzer（arXiv 2212.04788） | 5 麦弧形 | 仿真 | ⑤ ⑥ |
| 7 | RealMAN（NeurIPS 2024） | 5 麦线阵 | 实录 | ⑥ |
| 8 | Swartling & Grbić（Signal Processing 2011） | 均匀线阵 | —（摘要） | ⑤ 端点麦最敏感 |
| 9 | Dmochowski 等（IEEE TSP 2009） | 理论 | —（摘要） | ③ 宽带信号的假方向 |
| 10 | Schwartz 等（WASPAA 2023） | 训练、测试阵列不同 | 仿真（摘要） | ⑥ |
| 参照 | EUSIPCO 2018 靠墙波束（8 麦） | 离墙 12 / 20 cm | 实测 | ④ 贴墙的唯一实测依据 |

- 第 8–10 篇只读到摘要，全文【待补】。
- 6 麦以内、专门研究"贴墙 / 屏幕上安装"测向的论文没有找到，这一项靠我们的仿真。

---

## 2 2 麦单独总结

![2 麦：会议中屏与耳机](../figures/fig_2mic_meeting_earbud.png)

### 2.1 2 麦能做到什么（两个场景共用）

**【几何】一对麦克风只有一个时间差，所以只能得到"声源与两麦连线的夹角"。**
- 前后对称、上下对称的方向分不开：
  - 会议中屏贴墙，只看前方 180°，前后问题不存在，但仍有上下（仰角）问题；
  - 耳机两耳各 1 麦，前后分不开。
- 同一时刻能分辨的声源数：
  - MUSIC 这类子空间方法最多分辨"麦数 − 1"个，即 1 个；
  - 多人要靠语音在时频上的稀疏性，按时频点聚类（如 DUET），或用神经网络（第 2.2、2.3 节）。
- 精度主要由间距决定：

| 间距 | 对应场景 | 最大时间差 | 16 kHz 下折合采样点 | 正前方附近 1 个采样点对应的角度 | 出现假方向的起始频率（c / 2d） |
|---|---|---|---|---|---|
| 1.5 cm | 单只耳机耳柄上的 2 麦 | 44 µs | 0.7 | 整个前后范围不到 1 个采样点 | 11.4 kHz |
| 6 cm | 中屏边框小间距 | 175 µs | 2.8 | 20.9° | 2.9 kHz |
| 8 cm | FN-SSL 实录用的 2 麦 | 233 µs | 3.7 | 15.5° | 2.1 kHz |
| 17.5 cm | 中屏大间距 | 510 µs | 8.2 | 7.0° | 1.0 kHz |
| 两耳（头宽约 17.5 cm，含绕射） | 两耳各 1 麦 | 约 660 µs | 约 10.5 | 约 7.0° | 约 1 kHz 以上相位差有歧义，高频靠两耳电平差 |

- 实际算法在频域用相位差，或对互相关做插值，能做到优于 1 个采样点。
- 这张表说明的是：间距越小，同样的角度变化对应的时间差越小，越容易被噪声和混响淹没。
- 两耳一行按球形头部模型（Woodworth 公式，头半径 8.75 cm）计算。

### 2.2 会议室中屏

**结论：2 麦能给出单人发言的大致方向，比同位置的 4 / 6 麦线阵低 14–22 个点；扬声器同时放远端声音（双讲）时更差，波束几乎没有增益。产品若只能用 2 麦，建议拉大间距、装在下边框，并用摄像头人脸确认方位【判断】。**

**【竞品】**
- 公开资料中的中屏是 6–24 麦，中位数 8。没有找到只用 2 麦做发言人跟踪的会议中屏。
- 讯飞 C4203 双麦语音芯片规格书：声源定位精度 ±10°（可选功能），360° 远场拾音 5 m，适用场景含会议室。规格书没有给出测试条件。

**【论文】**
- **FN-SSL**（Interspeech 2023）：
  - 阵列：LOCATA 实录，电视阵列 DICIT 中的 2 个麦，间距 8 cm；
  - 场景：一个人边走边说（任务 3、5），只评阵列前方 0–180°；
  - 训练用仿真数据，直接在实录上测试；
  - 结果：在线版平均误差 2.6°，10° 内 96.6%；同表 SRP-DNN 4.3° / 92.5%，Cross3D 3.9° / 93.6%。
  - 说明：单人时，2 麦加神经网络在实录上也能做到几度的误差。
- **IPDnet 表 III**（仿真，两人同时说）：线阵 2 麦平均误差 2.1°、漏检率 8.3%，4 麦 1.4° / 5.4%，6 麦 1.2° / 4.7%。
- **LOCATA**：DICIT 阵列只用 3 麦、间距 4 cm 的子阵时误差最大（9.1°），说明麦少、间距小时精度明显下降。

**【仿真】**（我们的会议中屏仿真，误差 ≤ 10° 的比例）

| 方案 | 远端安静 | 双讲 | 波束提升（5 个固定波束 / 稳健 MVDR，双讲） |
|---|---|---|---|
| **2 麦 · 下边框 · 间距 6 cm** | **72%** | **58%** | **0.1 / 0.4 dB** |
| 4 麦线阵 · 下边框 · 孔径 17.5 cm | 89% | 80% | 1.3 / 5.4 dB |
| 6 麦线阵 · 下边框 · 孔径 17.5 cm | 86% | 75% | 1.0 / 5.6 dB |
| 6 麦环形 · 摄像头模组 · 半径 5 cm | 80% | 78% | 7.0 / 8.9 dB |

- 条件：120 个会议室，麦克风失配 1 dB / 5°。
- 另一批房间仿真（空调噪声）：2 麦上边框 66%、下边框 78%；4 / 6 麦线阵上边框都是 82%，下边框都是 95%。
- 6 麦环形在远端安静时比 2 麦只高 8 个点，但双讲时高 20 个点，波束增益差别最大。
- 2 麦端射摆法（两麦前后排、间距 2.5 cm）：只能朝前，不能测向。
- FN-SSL 的 2.6° 和我们的 58–72% 条件不同（他们是单人、无回声、一个房间；我们有回声、120 个房间、贴墙），不能直接比。

**对算法的影响**
- **经典方法**（GCC-PHAT）：只有一对麦，没有多对平均，混响下单帧容易跳。要多帧平滑，并在语音起始段测。
- **神经网络**：单人时 2 麦可以很准（FN-SSL）。两人同时说、贴墙、有回声时，还没有 2 麦的公开证据【待验证】。
- **安装高度**：一对麦就是最短的线阵，上边框的仰角偏差（第 1 节）同样存在。

### 2.3 耳机

- 已汇报过的部分：11-23《情况 1 分析》、11-25《技术总结》已给出"单只耳机 2 m 处只有 4.7%，必须两耳组阵"。本节新增"两耳各 1 麦"和 LOCATA 助听器实录。

**结论：要先分清是哪种 2 麦。单只耳机上的 2 麦只能判断前后，远处测不出方位；两耳各 1 麦能测左右方位，但前后分不开，要靠转头或摄像头。我们方案里的"每耳 2 麦、定位时副耳转发 1 路"（2+1）比两耳各 1 麦多了前后判断。**

| | 单只耳机 2 麦 | 两耳各 1 麦 |
|---|---|---|
| 间距 | 耳柄上前后约 1–2 cm（我们的仿真用 1.5 cm；LOCATA 助听器样机 9 mm） | 头宽约 15–18 cm（LOCATA 助听器样机左右 157 mm） |
| 能测什么【几何】 | 前 / 后 | 左右方位（−90° ~ 90°）；前后分不开 |
| 公开资料 | 【竞品】Phonak 助听器 SpeechSensor：判断主要语音来自前方、左右还是后方，用来切换指向模式（厂商资料，没有精度数字） | 【论文】UW 空间语音翻译（2025）：双耳麦实录，两人同时说，中位误差 6.8°（室内 3.8°，室外 8.8°），90% 分位 22.5°。【论文】Ma、May、Brown（TASLP 2017）：前后混淆靠转头明显减少 |
| 我们的仿真 | 嘈杂，GEVD-MUSIC，只用声音：1 m 39.3%，2 m 4.7%；加唇动 85.3% / 78.0% | 没有单独仿真 1+1【待补】；2+1 为 2 m 98.7%、4 m 82.7%（开口时刻已知） |
| 两耳同步 | 不需要 | 需要：我们的仿真要求 ≤ 50 µs；ClearBuds 无线耳机实测 < 64 µs |
| 适合做什么 | 近场降噪、判断佩戴者自己说话、前后判断 | 远场测向的最小配置，前后靠摄像头或转头 |

**参照：每耳 2 麦（共 4 麦）的实录结果**【论文】
- 数据：LOCATA 助听器样机戴在仿真头上。
- 各任务最好的提交结果：
  - 静止扬声器 8.5°；
  - 人走动 7.2°；
  - 人和阵列都在动 11.8°。
- 同一房间里，12 麦机器人头静止声源最好为 0.7°。
- 作者把助听器误差较大归因于每个阵列的麦数少；助听器是另外录的，作者说明不能和其他阵列直接比较。

**对算法的影响**
- **单只耳机 2 麦**：两麦时间差最多约 44 µs，不到 1 个采样点，经典方法和神经网络都难测方位，只能做前后判断。
- **两耳各 1 麦**：
  - 低频用两耳时间差，高频用两耳电平差（头部遮挡）。
  - 方向模板要包含头部影响，例如实测或公开的头部传递函数。
  - 前后镜像要用转头（头部 IMU）或摄像头消除。
- **和 mentor 的流程对照**【判断】：mentor 11-20、11-23 的流程是"声音给范围，画面在范围内选人"，11-30 演示网页里声源误差设为 ±14°。按这个分工，两耳各 1 麦的实录误差（中位 4–9°）在量级上够给范围，需实测确认；单只耳机 2 麦不够。
- 【待确认】mentor 说的耳机 2 麦，是指单只耳机 2 麦，还是两耳各 1 麦？

---

## 3 耳机声源定位：能快速出 demo 的典型方法

### 3.0 已经做过的（11 月，均已发 mentor 或在仓库中）

| 时间 | 内容 | 结论 |
|---|---|---|
| 11-18 | 算法选型：6 种测向方法 + 3 种融合（仿真） | 选 GEVD-MUSIC（唇动门控背景白化）；有干扰时 SRP-PHAT 4–29%，GEVD-MUSIC 73–97% |
| 11-23 | 《情况 1 分析》：常见定位算法分 7 类；耳机可用的 AI 小模型（LightDOA 3.5–3.9 万参数、CP-Mobile、CRNN 约 31 万） | 情况 1 用传统方法；小网络留作对照 |
| 11-25 | 《声源定位与波束成形技术总结》：方法、竞品（Phonak SpeechSensor / StereoZoom、Signia IX、Look Once to Hear）、两耳同步（ClearBuds < 64 µs） | 全系统约 19 MFLOPS、内存约 0.5 MB；竞品没有用摄像头选人 |
| 11-27–28 | 60 s 多人对话全流程仿真：锁定规则、情况 2 演示图、两耳组阵增强 | 演示图已有（时间–方位图） |
| 11-30 | mentor 的演示网页（模拟数据，声源误差 ±14°） | "声音给范围，画面选人" |
| 12 月计划 | 第 4 周有 EasyCom 时做一次真实录音检验 | 计划中，未做 |

**这次新增的**：LOCATA 助听器实录误差、CIMPL、UW 空间语音翻译、DeepEar、DP-RTF 学习；以及第 2 节的 2 麦对比。

### 3.1 五类典型方法（按 11-23 的分类归类）

| 类别（11-23 分类） | 代表方法 | 公开结果 | 要训练数据 | 出 demo 的难度【判断】 |
|---|---|---|---|---|
| ① 时延估计 + 跟踪 | CIMPL（Widex） | LOCATA 助听器实录 7.2–11.8° | 否 | 低 |
| ② 时延估计（GCC-PHAT） | 经典 GCC-PHAT；掩码加权版 | 掩码加权版全文【待补】 | 否（掩码版要） | 低 |
| ③ 子空间 + 背景白化 | GEVD-MUSIC（我们 11-18 选定） | 【仿真】开口时刻已知：2 m 98.7%，4 m 82.7% | 否 | 低，缺实录验证 |
| ④ 深度学习 | Ma 等；DeepEar；DP-RTF 学习（11-23 已列 LightDOA 等） | Ma 等明显好于 GMM 基线 | 是 | 中 |
| ⑤ 分离式定位 / 看向目标选人（11-23 分类之外，新增） | UW 空间语音翻译；Look Once to Hear（11-25 已列） | 实录两人同时说，中位误差 6.8° | 是，且算力大 | 中，只适合演示体验 |

**① 时延估计 + 跟踪：CIMPL（Widex，LOCATA 2018）**
- 麦克风：每耳 2 麦（间距 9 mm），两耳相距 157 mm。
- 原理：
  - 对每个麦对的相位差做圆统计，换算成时间差，再换算成方位；
  - 单耳那一对判断前后；
  - 卡尔曼滤波平滑。
- 结果：LOCATA 助听器实录，静止 8.7°，人走动 7.2°，人和阵列都动 11.8°。
- 算力：比 LOCATA 基线（MUSIC + 跟踪）快约 75 倍。
- 代码：没有公开；原理简单，可以自己实现。

**② 时延估计：GCC-PHAT，可加掩码**
- 经典 GCC-PHAT 有开源实现（如 pyroomacoustics），算力极低。
- Wang、Zhang、Wang（TASLP 2019）：用神经网络估计时频掩码，只用"目标语音占主导"的时频点算时间差（全文【待补】）。

**③ 子空间 + 背景白化：GEVD-MUSIC（我们 11-18 选定的方法）**
- 麦克风：2+1。
- 原理：唇动或声学检测给出对方开口时刻，用开口前的背景把噪声和混响白化掉，再做 MUSIC。
- 结果【仿真】：嘈杂、只用声音、开口时刻已知，2 m 98.7%，4 m 82.7%；情况 1 整个系统（声学检测开口）3 m 97.3%，4 m 91.3%。
- 算力：全系统约 19 MFLOPS、内存约 0.5 MB（11-25 已汇报），其中测向本身约 12 MFLOPS。
- 代码：仿真代码和 60 s 全流程已有，缺实录验证。

**④ 深度学习：双耳特征 + 小网络**
- Ma、May、Brown（TASLP 2017）：两耳互相关 + 电平差输入 DNN，加转头减少前后混淆；多人、混响下明显好于 GMM 基线（摘要）。
- DeepEar（INFOCOM 2022）：带人耳外形的 2 麦，多声源按扇区输出；GitHub 上有项目（代码与数据的具体内容【待核实】）；全文【待补】。
- DP-RTF 学习（Yang、Liu、Li，2022）：一个网络适配多种双耳阵列，减少换阵列后的重训。
- 难点：要按我们的耳机形态和佩戴方式生成训练数据。

**⑤ 分离式定位 / 看向目标选人**
- UW 空间语音翻译（2025）：
  - 把空间分成 36 个扇区，每个扇区跑一次分离网络，有输出就说明该方向有人；
  - 实录两人同时说，中位误差 6.8°；
  - 分离网络 64 万参数 × 36 个扇区，在 Apple M2 上实时。
- UW Look Once to Hear（CHI 2024）：
  - 佩戴者看向目标 3–5 s 完成注册，利用"正前方的人两耳信号对齐"，之后一直提取这个人的声音；
  - 信号质量提升 7.01 dB；处理 8 ms 音频用 6.24 ms，端到端 18.24 ms；
  - 204 万参数，跑在嵌入式 CPU（Orange Pi 5B）上；公开代码和数据（GitHub）。
- 难点：算力远超耳机芯片，只适合演示体验。

**说明**
- ①–③ 不需要训练数据，能解释、好调。
  - ①、② 算力最低；
  - ③ 在干扰说话人多时更稳：我们 11 月的仿真中，有干扰时 SRP-PHAT 4–29%，GEVD-MUSIC 73–97%。
- ④、⑤ 需要训练数据或较大算力；换耳机形态、换佩戴方式要重新训练（与第 1 节 ⑥ 相同）。
- Look Once to Hear 本身不输出方位，而是用"佩戴者看向目标"代替测向，和我们"摄像头确定看谁"的思路接近，可作为体验参照。

### 3.2 快速 demo 可用的数据和硬件

| 用途 | 名称 | 内容 | 备注 |
|---|---|---|---|
| 离线实录数据 | LOCATA（IEEE-AASP 挑战赛，公开下载） | 助听器样机戴在仿真头上：每耳 2 麦（间距 9 mm），两耳相距 157 mm；静止扬声器、人走动、人和阵列都动，带方位真值 | 同一份数据可取 1+1、2+1、2+2 三种子集，直接回答"耳机 2 麦够不够"【判断】 |
| 离线实录数据 | EasyCom（Meta，2021；12 月计划中已列） | AR 眼镜上的麦克风阵列 + 第一视角视频，嘈杂环境下的多人对话，带说话人位姿、语音活动、谁在说话的标注（摘要）；"眼镜 4 麦 + 耳内 2 麦"的说法来自引用它的论文【待核实】 | 逐帧方位真值需要从位姿换算【待确认】 |
| 实时演示硬件参照 | Look Once to Hear 样机 | 降噪耳机（Sony WH-1000XM4）外贴一对双耳麦克风（Sonic Presence SP15C），USB 接 Orange Pi 5B | 双耳麦接电脑也可以 |
| 无线耳机同步参照 | ClearBuds（UW，MobiSys 2022） | 开源无线耳机硬件，两只耳机组成同步双耳阵列，同步误差 < 64 µs；网络在手机上跑，21.4 ms | 说明两耳同步在无线耳机上可以做到几十微秒 |

### 3.3 demo 现状与可选方向

**现状**
- 已有的演示都是模拟数据：
  - 我们 60 s 多人对话的时间–方位图；
  - mentor 11-30 的演示网页。
- 还没有实录或实时的结果。

**可选方向**（由 mentor 定，对应 3.4 的待确认）
1. **离线实录**
   - 数据：LOCATA 助听器实录，或 EasyCom（12 月计划已列）。
   - 好处：不需要硬件；LOCATA 有公开误差可对照（8.5° / 7.2° / 11.8°）。
2. **实时演示**
   - 需要：一对双耳麦克风接电脑或开发板。
   - 参照：Look Once to Hear 的样机。
3. **体验演示（选人 + 增强）**
   - 参照：Look Once to Hear 开源代码。
   - 限制：算力远超耳机芯片，只能展示效果。

### 3.4 待确认

- 耳机的"2 麦"指单只耳机 2 麦，还是两耳各 1 麦？
- demo 的形式：离线回放（用公开数据集），还是实时演示（需要双耳麦克风硬件）？
- demo 跑在哪里：电脑 / 开发板即可，还是要接近耳机芯片的算力？

---

## 来源

**摆放（第 1 节）**

1. Wang, Yang, Li. IPDnet: A Universal Direct-Path IPD Estimation Network for Sound Source Localization. IEEE/ACM TASLP 2024（表 III）：https://arxiv.org/abs/2405.07021
2. Liu 等. Deep Learning Based Stage-wise Two-dimensional Speaker Localization with Large Ad-hoc Microphone Arrays：https://arxiv.org/abs/2210.10265
3. Grondin 等. SMP-PHAT: Lightweight DoA Estimation by Merging Microphone Pairs：https://arxiv.org/abs/2203.14409
4. Evers 等. The LOCATA Challenge: Acoustic Source Localization and Tracking. IEEE/ACM TASLP 2020（表 III）：https://arxiv.org/abs/1909.01008
5. Chakrabarty, Habets. Broadband DOA Estimation Using Convolutional Neural Networks Trained with Noise Signals（表 4）：https://arxiv.org/abs/1705.00919
6. Kowalk, Doclo, Bitzer. Geometry-aware DoA Estimation using a Deep Neural Network with mixed-data input features：https://arxiv.org/abs/2212.04788
7. Yang 等. RealMAN. NeurIPS 2024：https://arxiv.org/abs/2406.19959
8. Swartling, Grbić. Calibration Errors of Uniform Linear Sensor Arrays for DOA Estimation: an Analysis with SRP-PHAT. Signal Processing 2011（摘要）
9. Dmochowski, Benesty, Affès. On Spatial Aliasing in Microphone Arrays. IEEE TSP 2009（摘要）
10. Schwartz, Hadad, Gannot, Chazan. Array Configuration Mismatch in Deep DOA Estimation: Towards Robust Training. WASPAA 2023（摘要）
11. Acoustic Beamforming in Front of a Reflective Plane. EUSIPCO 2018（8 麦，参照）

**2 麦（第 2 节）**

12. Wang, Yang, Li. FN-SSL: Full-Band and Narrow-Band Fusion for Sound Source Localization. Interspeech 2023（表 3）：https://arxiv.org/abs/2305.19610
13. 讯飞 C4203 双麦语音芯片规格书（官方）
14. Yilmaz, Rickard. Blind Separation of Speech Mixtures via Time-Frequency Masking (DUET). IEEE TSP 2004
15. Phonak SpeechSensor（厂商资料）：https://audiologyblog.phonakpro.com/directionality-and-noise-reduction-features-3-real-world-problems-they-solve/
16. Ma, May, Brown. Exploiting Deep Neural Networks and Head Movements for Robust Binaural Localisation of Multiple Sources in Reverberant Environments. IEEE/ACM TASLP 2017：https://arxiv.org/abs/1904.03001

**耳机方法（第 3 节）**

17. Mosgaard 等（Widex）. Circular Statistics-based Low Complexity DOA Estimation for Hearing Aid Application. LOCATA Workshop 2018：https://arxiv.org/abs/1812.06697
18. Wang, Zhang, Wang. Robust Speaker Localization Guided by Deep Learning-Based Time-Frequency Masking. IEEE/ACM TASLP 2019（摘要）
19. Yang, Zheng. DeepEar: Sound Localization with Binaural Microphones. IEEE INFOCOM 2022（代码：https://github.com/Qiangest/DeepEar）
20. Yang, Liu, Li. Learning Deep Direct-Path Relative Transfer Function for Binaural Sound Source Localization：https://arxiv.org/abs/2202.07841
21. Chen, Wang, He, Gollakota. Spatial Speech Translation: Translating Across Space With Binaural Hearables. 2025（第 3.1、5.2 节）：https://arxiv.org/abs/2504.18715
22. Veluri, Itani, Chen, Yoshioka, Gollakota. Look Once to Hear: Target Speech Hearing with Noisy Examples. CHI 2024：https://arxiv.org/abs/2405.06289（代码：https://github.com/vb000/LookOnceToHear）
23. Chatterjee 等. ClearBuds: Wireless Binaural Earbuds for Learning-Based Speech Enhancement. MobiSys 2022：https://arxiv.org/abs/2206.13611
24. Donley 等. EasyCom: An Augmented Reality Dataset to Support Algorithms for Easy Communication in Noisy Environments. 2021：https://arxiv.org/abs/2107.04174
25. LOCATA 数据（Zenodo）：https://doi.org/10.5281/zenodo.3630471

**我们的仿真**

- 会议中屏：120 个会议室的 2 / 4 / 6 麦对比（12-02）；上 / 下边框房间仿真（12-02）；孔径与麦数（11-16）。
- 耳机：情况 1 分析（11-23，单只耳机 2 麦与两耳 2+1 的距离曲线）；算法选型（11-18）；最小验证（11-18，同步误差）。
