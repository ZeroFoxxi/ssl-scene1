# -*- coding: utf-8 -*-
"""麦克风专题结论卡：第 1 页总览，之后每个结论一页——结论、把握程度、按强弱排列的证据、
文献缺口、会推翻结论的证据、请 mentor 确认的问题。

证据等级（从强到弱）：
  ① 论文实录   已发表论文在真实录音上的实验
  ② 论文仿真   已发表论文的仿真实验（含实测冲激响应合成）
  ③ 竞品 / 专利 公开产品资料、专利
  ④ 几何       教材公式或几何计算
  ⑤ 我们的仿真 / 实录评测  只作补充
数字全部取自《麦克风专题总结》、调研报告 03 / 03b / 05 和《麦克风摆放六因素_原文证据》，
不新增结论；改结论时几处一起改。
输出：01_场景一_摄像头声源定位/麦克风专题_结论卡（8 张）.pdf
运行：python _build/build_conclusion_cards_pdf.py
"""
import os
import sys
import html
import subprocess

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_summary_pdf as S  # noqa: E402

ROOT = S.ROOT
OUT = os.path.join(ROOT, "01_场景一_摄像头声源定位", "麦克风专题_结论卡（8 张）.pdf")
DATE = "2026-12-15"

LEVEL = {1: "① 论文实录", 2: "② 论文仿真", 3: "③ 竞品 / 专利", 4: "④ 几何", 5: "⑤ 我们的仿真 / 评测"}

U_LIU = "https://arxiv.org/abs/2210.10265"
U_IPD = "https://arxiv.org/abs/2405.07021"
U_WEN = "Wen 等, Interspeech 2026"
U_GAMF = "https://arxiv.org/abs/2609.34216"
U_HEIK = "https://arxiv.org/abs/2608.09425"
U_CHAK = "https://arxiv.org/abs/1705.00919"
U_KOW = "https://arxiv.org/abs/2212.04788"
U_REALMAN = "https://arxiv.org/abs/2406.19959"
U_SEEWO = "https://patents.google.com/patent/WO2023066213A1"
U_YEA = "https://patents.google.com/patent/CN112363112A"
U_FNSSL = "https://arxiv.org/abs/2305.19610"
U_BEAR = "https://arxiv.org/abs/2611.31735"
U_WSA = "https://arxiv.org/abs/2509.21382"
U_BL3 = "https://arxiv.org/abs/2612.03887"

CARDS = [
    # ---------------------------------------------------------------- ③-1
    dict(
        no="③-1", scene="会议中屏", q="定位阵列用线阵还是环形？",
        concl="倾向 6 麦横向线阵，孔径约 17.5 cm（间距 3.5 cm）",
        conf="中",
        why="同孔径、单人时两者定位相当；能看出摆法的带屏竞品多为横向线阵，用同形态才能和竞品在同样硬件下比算法。线阵两端方向误差变大，发言人在 60–120° 时不受影响。没有论文在屏幕安装条件下直接比较两者。",
        opts={"a": ("线阵", "lin"), "b": ("环形", "ring"), "eq": ("相当", "eq")},
        ev=[
            (1, "无", "—", "没有找到在真实录音上、同孔径比较线阵与环形测向的论文", "", "文献缺口"),
            (1, "Wen 等（Interspeech 2026）",
             "4 麦线阵，间距 3.5 cm、孔径 10.5 cm，离墙 0.2 m；5 × 4 × 3 m 房间实录；SRP-PHAT",
             "1 m 处整体 RMSE 3.31°、端射方向 4.83°；2 m 处 5.38° / 7.71°",
             "eq", "只测线阵；说明线阵两端变差，不是与环形的对比"),
            (2, "Liu 等（arXiv 2210.10265，表 IV、VIII）",
             "4 麦，孔径都是 8 cm；RT60 0.2–1.0 s；SNR 10 / 20 / 30 dB；CNN",
             "单人：环形 3.0 / 2.1 / 1.8°，线阵 3.7 / 2.6 / 2.4°。两人同时说：环形 17.4 / 15.4 / 15.0°，线阵 11.6 / 10.2 / 9.9°",
             "eq", "仿真、1 篇；单人相当，两人时线阵小约 5–6°；分布式节点，不是贴墙安装"),
            (2, "IPDnet（TASLP 2024，表 III）",
             "两人同时说；RT60 0.2–1.3 s；SNR −5–15 dB",
             "平均误差：6 麦线阵 1.2° vs 环形 1.6°，4 麦 1.4° vs 1.8°；漏检率环形更低（6 麦 3.5% vs 4.7%）",
             "a", "两种阵列孔径不同（线阵 6 麦 20 cm，环形直径约 8 cm），只作旁证"),
            (3, "视源 WO2023066213A1、Yealink CN112363112A、Logitech（侧射波束）；Surface Hub 3 只写 8 元阵列",
             "带屏会议设备、视频条",
             "能看出摆法的多为横向线阵，摄像头居中",
             "a", "中屏量产机孔位都未公开；反例：海信 MR6 系列经销商文称“8 阵列环形”（C 级）"),
            (4, "Van Trees《Optimum Array Processing》",
             "阵列贴墙，只看前方 180°",
             "线阵“前后分不开”的缺点不存在；上下分不开，装上边框时仰角混入方位；测角精度约按 1 / cos θ 变差，60° 处为正前方的 2 倍",
             "eq", "装下边框时无仰角问题"),
            (5, "我们的仿真：120 间会议室，SRP-PHAT，0.5 s",
             "6 麦；远端安静 / 双讲；误差 ≤ 10°",
             "都装在上方：环形 80% / 78%，未补偿仰角的线阵 67% / 53%。屏下线阵 84%，摄像头模组环形 75%",
             "eq", "位置与形状混在一起比较"),
            (5, "我们的仿真：波束，双讲",
             "6 麦；屏下扬声器同时放远端声音",
             "拾音提升：环形 +6.8 dB，屏下线阵 +0.6 dB",
             "b", "属于拾音（波束），不是定位；取决于回声消除后的残留"),
        ],
        tally=[("a", "竞品形态；IPDnet（旁证）"), ("eq", "同孔径单人定位（Liu）；线阵两端变差（Wen）"), ("b", "双讲拾音（波束）")],
        gap="没有论文在“阵列装在屏幕边框上、只看前方”的条件下比较线阵与环形；同孔径的对比只有 1 篇仿真（Liu 等）。",
        flip="① 产品只能在上边框开孔，又拿不到摄像头的人脸高度做补偿；② 产品方把双讲拾音放在定位之前，且不再加单独的拾音阵列。任一条成立，改为摄像头模组环形（r = 5 cm）。",
        ask="屏幕上哪里能开孔：下边框能否放 6 个孔（间距 3.5 cm）？还是只能与摄像头一起装在上边框？",
        src=[("Liu 等 arXiv 2210.10265", U_LIU), ("IPDnet, TASLP 2024", U_IPD), (U_WEN, ""),
             ("视源 WO2023066213A1", U_SEEWO), ("Yealink CN112363112A", U_YEA),
             ("我们的仿真：记录/阶段小结/2026-12-03_会议中屏方案复核（研究G）.md", "")],
    ),
    # ---------------------------------------------------------------- ③-2
    dict(
        no="③-2", scene="会议中屏", q="用 6 麦还是 4 麦？",
        concl="先 6 麦；4 麦作低成本版",
        conf="中",
        why="10° 口径、单人时 4 麦与 6 麦差别小；差距出现在 5° 严格口径、两人同时说和真实录音上。经典方法的计算量按麦对数增长（4 麦 6 对，6 麦 15 对）。",
        opts={"a": ("多麦更好", "lin"), "eq": ("差别小", "eq")},
        ev=[
            (1, "IPDnet（TASLP 2024，表 V）",
             "LOCATA 实录，机器人头 12 麦阵列取 4 / 8 / 12 麦子阵；6 个任务平均；仿真训练",
             "5° 内漏检率 37.1% → 25.1% → 23.1%；10° 口径下 4.7% / 5.5% / 5.1%",
             "a", "立体阵、同时估仰角，不完全是同平面只加麦；10° 口径下无差别"),
            (1, "GAMF（arXiv 2609.34216，表 2）",
             "LOCATA 实录，机器人头 6 / 8 麦；SRP-PHAT",
             "10° 内 54.7% → 78.8%，平均误差 9.76° → 6.49°；学习方法 94.1% / 98.8%",
             "a", "阵列在头上，不是平面阵；只作“经典方法对麦数更敏感”的旁证"),
            (2, "IPDnet（表 III）",
             "仿真，两人同时说；线阵间距 4 cm",
             "平均误差 2 / 4 / 6 麦 2.1 / 1.4 / 1.2°；10° 漏检 8.3 / 5.4 / 4.7%",
             "eq", "4 → 6 麦只差 0.2°，主要收益在 2 → 4 麦"),
            (2, "Morozumi 等（IWAENC 2026）",
             "同孔径 4 麦（间距 5 cm）vs 8 麦（2 cm）线阵；MVDR；单个干扰人",
             "干扰在侧面时 SDR 约 13 dB vs 16 dB（读图）；同文的生成式补全降噪方法上 4 麦不差于 8 麦",
             "a", "讲的是波束不是定位；纯仿真"),
            (3, "竞品",
             "视频条与中屏",
             "Logitech Rally 全系、华为 IdeaHub S2 用 6 麦；Poly X 系列 4 麦（靠指向性麦拉远拾音）；中屏 35 款中位 8 麦",
             "a", "麦数也受成本和波束需求决定"),
            (5, "我们的仿真",
             "同孔径 4 / 6 / 8 麦；≤ 10°",
             "82% → 88% → 87%",
             "a", "8 麦不再提升"),
            (5, "我们的实录评测（RealMAN，换人 / 抢话 600 条）",
             "同孔径 12 cm；0.5 s 判决；≤ 10°",
             "GEVD-MUSIC 3 麦 56% → 5 麦 67%；SRP-PHAT 43% → 56%",
             "a", "比的是 3 → 5 麦；经典方法"),
        ],
        tally=[("a", "实录（IPDnet 5° 口径、GAMF、RealMAN）；MVDR 波束；竞品"), ("eq", "仿真 10° 口径（IPDnet 4 → 6 麦 0.2°）")],
        gap="没有在平面线阵、同孔径、真实录音上只比 4 麦与 6 麦的论文；IPDnet 实录用的是机器人头立体阵。",
        flip="样机实录上 4 麦与 6 麦在 5° 口径和两人同时说时也差不多，且芯片算力紧张时，降为 4 麦。",
        ask="是否需要同时评估 4 麦低成本版？芯片对 6 麦（15 个麦对）的输入有没有算力余量？",
        src=[("IPDnet, TASLP 2024", U_IPD), ("GAMF arXiv 2609.34216", U_GAMF),
             ("Morozumi 等, Does Fewer Mean Worse?, IWAENC 2026", ""),
             ("竞品详表：01_场景一_摄像头声源定位/竞品调研/会议产品竞品详表（麦数·距离·痛点）.md", ""),
             ("实录评测结果：code/ssl_baseline/out/realman_sub_*.json", "")],
    ),
    # ---------------------------------------------------------------- ③-3
    dict(
        no="③-3", scene="会议中屏", q="孔径和间距多大？",
        concl="孔径 ≥ 17.5 cm，6 麦等间距 3.5 cm；想再大就做非均匀间距",
        conf="高",
        why="孔径决定精度：同样的时延误差，孔径越大换算出的角度误差越小。间距决定假方向：3.5 cm 在 4.9 kHz 以下没有假方向。等间距 3.5 cm 时短麦对负责不认错、长麦对负责测得准。",
        opts={"a": ("孔径要大", "lin"), "s": ("间距勿过大", "ring"), "eq": ("兼顾", "eq")},
        ev=[
            (1, "LOCATA 挑战赛（TASLP 2020）",
             "DICIT 线阵实录，取不同子阵",
             "3 麦、间距 4 cm 的子阵误差最大（9.1°）；作者：麦数“在一定程度上可以和孔径互换”",
             "a", "一个房间"),
            (1, "Wen 等（Interspeech 2026，式 (3)–(5)）",
             "4 麦线阵 3.5 cm、孔径 10.5 cm；实录",
             "∂θ/∂τ = c / (d sin θ)；角度方差 ∝ σ² / d²，最长麦对影响最大",
             "a", "只一种孔径，没有直接比较不同孔径"),
            (2, "Dmochowski 等（IEEE TSP 2009）",
             "理论 + 5 麦线阵，间距 34 cm；消声仿真",
             "窄带 500 Hz 起有假方向，但语音的 SRP 没有假峰；只有强谐波信号才出现",
             "a", "消声；说明宽带语音对大间距的假方向不敏感"),
            (3, "视源专利 WO2023066213A1",
             "会议大屏 8 麦非均匀线阵",
             "中心一对相隔 30 mm 留给摄像头，向外 25 / 35 / 90 mm，孔径 330 mm",
             "a", "专利设计，不是量产实测"),
            (4, "几何：τ = d · sin θ / c",
             "16 kHz 采样",
             "1 个采样点在正前方对应：3.5 cm 麦对 37.8°，17.5 cm 麦对 7.0°。假方向起始频率：3.5 cm → 4.9 kHz，17.5 cm → 1.0 kHz",
             "eq", "等间距 3.5 cm、孔径 17.5 cm 同时满足两者"),
            (5, "我们的仿真",
             "6 麦线阵，孔径 10.5 → 17.5 cm；≤ 10°",
             "70% → 88%",
             "a", ""),
            (5, "我们的实录评测（RealMAN / LOCATA）",
             "只用 2 麦，间距 3–16 cm",
             "间距过大反而变差（15 cm 36%，16 cm 32–35%），6–8 cm 最好",
             "s", "只对单独一对麦成立；多麦等间距阵列有短麦对兜底"),
        ],
        tally=[("a", "LOCATA、Wen、专利、几何、仿真"), ("s", "单独 2 麦间距过大时可用频带变窄"), ("eq", "等间距 3.5 cm、6 麦")],
        gap="没有在屏幕边框上只改孔径、比较测向的实录论文。",
        flip="下边框能给阵列的长度不到 15 cm 时，精度约按 1 / 孔径下降，需要重估；要大于 17.5 cm 时改为非均匀间距（参照视源专利），避免高频假方向。",
        ask="下边框能留给麦克风阵列的长度有多少？",
        src=[("LOCATA Challenge, IEEE/ACM TASLP 2020", "https://arxiv.org/abs/1909.01008"), (U_WEN, ""),
             ("Dmochowski 等, IEEE TSP 57(4), 2009", "https://doi.org/10.1109/TSP.2008.2010596"),
             ("视源 WO2023066213A1", U_SEEWO), ("几何推导：《麦克风专题总结》第 1.2 节", "")],
    ),
    # ---------------------------------------------------------------- ③-4
    dict(
        no="③-4", scene="会议中屏", q="阵列装上边框还是下边框？",
        concl="只看测向，装下边框；装上边框必须用人脸仰角补偿",
        conf="中",
        why="线阵只测得与轴线的夹角，阵列与嘴的高度差越大，方位被拉向正前方越多；下边框离嘴最近。但扬声器常装在下方，双讲时下边框受回声影响最大，最终位置要和结构、扬声器一起定。",
        opts={"lo": ("下边框", "lin"), "up": ("上边框", "ring"), "eq": ("看条件", "eq")},
        ev=[
            (1, "Stefanakis & Mouchtaris（EUSIPCO 2016）",
             "4 麦圆阵（半径 4.9 cm）贴墙；办公室 RT60 0.3 s；1.25 m；±75° 内 17 个方向",
             "单人平均误差：自由场模型 9.34° / 9.12°，计入墙面反射的模型 1.50° / 1.24°；越偏离正前方越差",
             "eq", "讲的是贴墙，不是上下边框；说明贴墙安装要把墙面反射写进模板或按贴墙环境训练"),
            (3, "竞品",
             "带屏会议设备",
             "多数把阵列和摄像头一起装在上边框",
             "up", "竞品是否用视觉补偿仰角、扬声器在哪，资料未公开"),
            (4, "几何：sin(测得角) = sin(方位) · cos(仰角)",
             "人在 60°、水平距离 1.5 m；嘴高 1.2 m，屏幕下沿离地 0.9 m",
             "下边框偏 1.9°；65 英寸上边框偏 5.1°；86 英寸上边框偏 9.6°",
             "lo", "可用摄像头人脸框给出的仰角反算补偿"),
            (5, "我们的仿真（空调噪声）",
             "4 / 6 麦线阵；≤ 10°",
             "下边框 95%，上边框 82%，86 英寸屏只有 77%",
             "lo", "未加仰角补偿"),
            (5, "我们的仿真（双讲）",
             "扬声器装在下方，同时放远端声音",
             "下边框线阵测向从 84% 降到 72%",
             "eq", "取决于扬声器位置和回声消除效果，要样机实测"),
        ],
        tally=[("lo", "几何；仿真（远端安静）"), ("up", "竞品多装上边框"), ("eq", "扬声器在下方时双讲变差；贴墙需建模反射")],
        gap="没有论文比较屏幕上 / 下边框安装的测向；贴墙测向的实录只有 4 麦圆阵 1 篇。",
        flip="扬声器必须装在下边框且回声残留大，或下边框不能开孔：改为上边框 + 人脸仰角补偿。",
        ask="麦克风孔能否开在下边框？扬声器装在哪？视觉侧能否实时给出人脸仰角？",
        src=[("Stefanakis & Mouchtaris, EUSIPCO 2016", ""), ("几何算例：《麦克风专题总结》第 1.2 节", ""),
             ("我们的仿真：调研报告 03_阵列 第 4 节；记录/阶段小结/2026-12-02_会议中屏麦克风摆放（房间仿真）.md", "")],
    ),
    # ---------------------------------------------------------------- ③-5
    dict(
        no="③-5", scene="会议中屏", q="麦克风孔位公差要多严？",
        concl="孔位公差 ≤ 1 mm，两端的麦优先保证；用经典方法时尤其要严",
        conf="中",
        why="经典方法直接用坐标算时延，坐标错就是时延错；内侧麦的误差在相邻两对麦里方向相反、会抵消，两端的麦没有抵消。神经网络对毫米级误差不敏感，但超过约 1 cm 也明显变差。",
        opts={"t": ("公差要严", "lin"), "e": ("两端优先", "ring"), "n": ("网络不敏感", "eq")},
        ev=[
            (1, "Wen 等（Interspeech 2026，式 (5)）",
             "4 麦线阵 3.5 cm；实录",
             "角度方差 ∝ σ² / d²，最长麦对（两端）影响最大",
             "e", "推导 + 实录，未单独做坐标扰动实验"),
            (2, "Swartling & Grbić（Signal Processing 2011）",
             "3–6 麦均匀线阵，间距 4 cm；消声；8 kHz",
             "内侧麦误差在 SRP-PHAT 中抵消；两端间距差 Δd 时 sin θ̂ = (1 + Δd / d) · sin θ（按此式 4 cm、差 1 mm、60° 方向约偏 2.6°，估算）；内侧麦偏出 0.66 个采样点（约 2.8 cm）后失效",
             "e", "消声仿真"),
            (2, "Chakrabarty & Habets（arXiv 1705.00919）",
             "4 麦线阵 3 cm；中间两麦移 3–5 mm；RT60 0.45 / 0.53 s",
             "SRP-PHAT 掉 3.1–6.7 个点；CNN 变化在 ±1.6 个点内",
             "t", "仿真；只测了一种扰动"),
            (2, "Kowalk、Doclo、Bitzer（ICASSP 2023，图 5）",
             "5 麦弧形阵，按固定几何训练",
             "坐标偏差约 1 cm 内基本不掉，2 cm 时准确率约 65–75%，4 cm 时约 15–35%（读图）",
             "n", "仿真"),
            (4, "几何：Δθ ≈ δ / (d · cos θ)",
             "正前方",
             "偏 1 mm：3.5 cm 麦对 1.6°，17.5 cm 麦对 0.3°；偏 3 mm：4.9° / 1.0°；60° 处翻倍",
             "t", ""),
        ],
        tally=[("t", "几何；Chakrabarty（经典方法）"), ("e", "Swartling；Wen"), ("n", "Chakrabarty（CNN）、Kowalk：毫米级不敏感")],
        gap="没有 6 麦屏幕线阵量产公差的公开数据；论文多为 3–4 cm 间距的仿真。",
        flip="测向确定用神经网络、且用量产样机的实录数据训练时，公差可放宽到约 3 mm（CNN 在 3–5 mm 扰动下基本不变）。",
        ask="量产麦克风孔位公差能做到多少？能否做出厂标定？",
        src=[(U_WEN, ""), ("Swartling & Grbić, Signal Processing 2011", ""), ("Chakrabarty & Habets arXiv 1705.00919", U_CHAK),
             ("Kowalk 等, ICASSP 2023", U_KOW), ("公差表：《麦克风专题总结》第 1.2 节", "")],
    ),
    # ---------------------------------------------------------------- ③-6
    dict(
        no="③-6", scene="会议中屏", q="换阵列或换安装方式，神经网络要不要重训？",
        concl="要重训：按最终摆法和安装环境（贴墙、边框）训练",
        conf="高",
        why="网络学到的是这组麦对在各方向上的相位差图样，间距变 1 cm，对 3.5 cm 麦对相当于时间差整体变约 29%。“换阵列不重训”的网络在 2026 年的实录和复现中都没有超过解析方法。",
        opts={"r": ("要重训", "lin"), "eq": ("代价大", "eq")},
        ev=[
            (1, "GAMF（arXiv 2609.34216，表 2）",
             "LOCATA 实录 6 麦",
             "跨阵列网络 GAMF-L 6.97°；解析匹配 5.03°、GSRP 6.62°；两者结合 5.23°",
             "r", "机器人头阵列"),
            (1, "RealMAN（NeurIPS 2024）",
             "5 麦线阵实录",
             "“阵列可变”训练：静止说话人 87.1% vs 固定阵列 87.0%；移动说话人 78.8% vs 85.4%",
             "r", "移动时差约 7 个点"),
            (2, "Schwartz 等（WASPAA 2023，表 1）",
             "4 麦线阵按 8 cm 训练，测试 4 / 8 / 4 cm；实测冲激响应（RT60 0.16–0.61 s）",
             "相对传递函数输入：5° 内 79–87% → 19–31%；改用逐频点 SRP-PHAT 空间图输入仍 85–89%，但约 1800 万参数",
             "eq", "可以不重训，但网络远超端侧几百 K 的规模"),
            (2, "Heikkinen 等（arXiv 2608.09425，2026）",
             "复现 Kowalk 式坐标输入网络；仿真",
             "误差 9.8°（原文 1.47°），MUSIC 1.5°；混响 + 噪声下跨阵列网络 22.9° vs MUSIC 8.4°",
             "r", "仿真"),
            (5, "我们的仿真",
             "公开预训练模型直接用在贴墙会议室",
             "只有 13–29%",
             "r", ""),
        ],
        tally=[("r", "GAMF、RealMAN、Heikkinen、我们的仿真"), ("eq", "Schwartz：空间图输入可通用，但约 1800 万参数")],
        gap="跨阵列 / 免重训网络在实录上还没有超过解析方法的证据；端侧规模的通用网络没有找到。",
        flip="出现在实录上稳定优于解析方法、且参数在几百 K 以内的跨阵列网络。",
        ask="产品会不会有多种屏幕尺寸或孔位？每种都要单独训练或采集数据。",
        src=[("GAMF arXiv 2609.34216", U_GAMF), ("RealMAN, NeurIPS 2024", U_REALMAN),
             ("Schwartz 等, WASPAA 2023", ""), ("Heikkinen 等 arXiv 2608.09425", U_HEIK),
             ("我们的仿真：调研报告 05_典型DOA结构 第 ⑦ 节", "")],
    ),
    # ---------------------------------------------------------------- ②-2麦
    dict(
        no="2 麦-1", scene="会议中屏", q="会议中屏只用 2 麦行不行？",
        concl="2 麦只作“单人大致方向 + 摄像头人脸确认”，不作主方案",
        conf="中",
        why="一对麦只有一个时间差，同一时刻只能可靠测一个人。单人时 2 麦加网络在实录上也能做到几度；换人、抢话、双讲时明显不如多麦，波束几乎没有增益。",
        opts={"ok": ("单人可用", "eq"), "w": ("多人不够", "ring"), "v": ("靠视觉", "lin")},
        ev=[
            (1, "FN-SSL（Interspeech 2023）",
             "LOCATA 实录，DICIT 中 2 麦、间距 8 cm；单人走动；仿真训练",
             "在线版平均误差 2.6°，10° 内 96.6%（作者统一减去约 4° 的标注偏差）",
             "ok", "一个房间、无回声、单人"),
            (1, "BEARING（arXiv 2611.31735，2026）",
             "AVDIAR 实录，摄像头旁的麦克风阵列",
             "单人：声音 74.1%、视觉 74.1%、任一对 94.1%；两人相距 < 15°：声音 59.0%、视觉 94.9%",
             "v", "说明声音和画面互补"),
            (2, "Wang、Zhang、Wang（TASLP 2019）",
             "实测冲激响应合成；2 麦间距 4–28 cm；多人嘈杂声",
             "≤ 5°：1 m 处 GCC-PHAT 36.1%、MUSIC 34.1%，加网络掩码 82.8–86.5%；麦数 2 → 3 提升最大",
             "w", "加掩码后单个目标可用"),
            (3, "竞品",
             "中屏 35 款；讯飞 C4203 双麦芯片",
             "中屏 4–24 麦，中位 8，未见只用 2 麦做发言人跟踪的中屏；C4203 标称 ±10°（未给测试条件）",
             "w", ""),
            (5, "我们的实录评测（RealMAN，换人 / 抢话 600 条）",
             "0.5 s 判决；≤ 10°",
             "2 麦比 6 麦低 26–45 个点；同 12 cm 孔径 2 → 3 → 5 麦 38% → 56% → 67%",
             "w", "经典方法"),
            (5, "我们的实录评测（LOCATA，451 条）",
             "DICIT 中间 5 麦 vs 2 麦",
             "2 麦（8 cm）62–64% 与 5 麦 62–65% 相当；两人同时说时都只有 40–51%",
             "ok", "一个房间，样本相关性强"),
            (5, "我们的仿真：120 间会议室",
             "下边框 2 麦，间距 6 cm",
             "远端安静 72%、双讲 58%，比 4 / 6 麦线阵低 14–22 个点；波束提升 ≤ 0.9 dB（双讲时固定波束 / 稳健 MVDR 0.1 / 0.4 dB）",
             "w", ""),
        ],
        tally=[("ok", "单人：FN-SSL、LOCATA 评测"), ("w", "多人 / 换人 / 双讲：Wang、RealMAN 评测、仿真、竞品"), ("v", "两人靠近时靠画面（BEARING）")],
        gap="贴墙、有扬声器回声时，没有 2 麦的公开实录结果。",
        flip="样机实录上 2 麦在换人和双讲场景与 6 麦差距小于 10 个点。",
        ask="产品线里是否有只能放 2 麦的低端型号？",
        src=[("FN-SSL, Interspeech 2023", U_FNSSL), ("BEARING arXiv 2611.31735", U_BEAR),
             ("Wang, Zhang, Wang, IEEE/ACM TASLP 2019", ""),
             ("实录评测结果：code/ssl_baseline/out/realman_sub_*.json、locata_sub_*.json", "")],
    ),
    # ---------------------------------------------------------------- 耳机
    dict(
        no="耳机-1", scene="耳机摄像头", q="耳机的麦克风怎么用来测向？",
        concl="每耳 2 麦、两耳组阵（定位时副耳转发 1 路，即 2+1）；两耳同步 ≤ 50 µs；方向模板含头部",
        conf="中",
        why="耳机上麦克风位置基本固定，影响最大的是“两耳是否一起测向”和“方向模板与头型是否一致”。单只耳机两麦只隔约 1.5 cm，时间差不到 1 个采样点，只能分前后；两耳相距约 17.5 cm，能测方位。",
        opts={"b": ("两耳组阵", "lin"), "s": ("需同步", "ring"), "h": ("含头部", "eq")},
        ev=[
            (1, "WS Audiology（arXiv 2509.21382，2025）",
             "双耳助听器，定位用本侧前后两麦 + 对侧前麦（与 2+1 相同）；餐厅 / 实验室实录",
             "多声源检测 F1：餐厅 0.63（正前方 0.84、侧向 0.32），实验室 0.75",
             "b", "多人同时说，比我们的仿真难"),
            (1, "LOCATA 助听器样机（每耳 2 麦）",
             "戴在仿真头上，实录",
             "各任务最好误差：静止 8.5°，人走动 7.2°，人和阵列都在动 11.8°",
             "b", "作者把误差偏大归因于每个阵列麦数少"),
            (1, "BL3SS（arXiv 2612.03887，2026）",
             "人工头，两耳各 1 麦；真实房间冲激响应",
             "单声源方位误差 11.1°、前后混淆 6.5%；换一种头部传递函数不重训，误差 33.4°",
             "h", ""),
            (1, "DeepEar（INFOCOM 2022）",
             "miniDSP EARS 人工耳，8 个 45° 扇区",
             "去掉耳廓 58.6% → 装上 92%",
             "h", "说明耳廓 / 头部对方向判断的作用"),
            (5, "我们的仿真（刚性球头，0.5 s，≤ 10°）",
             "安静 / 嘈杂 / 混响 / 混响 + 嘈杂",
             "两耳组阵 94 / 86 / 58 / 18%；每耳各测 24 / 13 / 8 / 10%。嘈杂 2 m：单耳 2 麦 4.7%，2+1 98.7%",
             "b", "无耳廓"),
            (5, "我们的仿真：两耳采样不同步",
             "混响；同步误差 0 / 50 / 100 µs",
             "63% / 60% / 8%",
             "s", "ClearBuds 无线耳机实测 < 64 µs"),
            (5, "我们的仿真：模板不含头部",
             "安静",
             "94% → 62%，13–17% 落到左右镜像方向",
             "h", ""),
        ],
        tally=[("b", "WS Audiology、LOCATA 助听器、我们的仿真"), ("s", "我们的仿真；ClearBuds"), ("h", "BL3SS、DeepEar、我们的仿真")],
        gap="缺无线 TWS 上两耳组阵测向的实录；两耳同步精度只有 ClearBuds 一个公开实测。",
        flip="两只耳机之间不能实时传 1 路音频，或同步做不到约 50 µs：只能每耳各测，定位只给左右大致方向，主要靠摄像头。",
        ask="两只耳机之间能否实时互传 1 路音频？采样同步能做到多少？",
        src=[("WS Audiology arXiv 2509.21382", U_WSA), ("BL3SS arXiv 2612.03887", U_BL3),
             ("DeepEar, IEEE INFOCOM 2022", ""), ("LOCATA Challenge, TASLP 2020", "https://arxiv.org/abs/1909.01008"),
             ("我们的仿真：《麦克风专题总结》第 1.3 节", "")],
    ),
]

CSS = S.CSS + """
.bar{display:flex;justify-content:space-between;align-items:center;color:#5a6675;font-size:11.5px;border-bottom:2px solid #134074;padding-bottom:4px;margin-bottom:8px}
.q{font-size:20px;font-weight:700;margin:4px 0 8px}
.concl{display:grid;grid-template-columns:1fr 92px;gap:10px;background:#134074;color:#fff;border-radius:8px;padding:10px 14px;margin-bottom:6px}
.concl .c{font-size:18px;font-weight:700;line-height:1.45}
.concl .w{font-size:12px;opacity:.92;margin-top:4px;font-weight:400}
.conf{background:#fff;color:#134074;border-radius:8px;text-align:center;padding:6px 0;align-self:center}
.conf .l{font-size:11px}.conf .v{font-size:26px;font-weight:700;line-height:1.2}
h3{font-size:14px;color:#134074;margin:6px 0 2px}
table{font-size:10.3px;table-layout:fixed}
td,th{padding:2px 5px;line-height:1.45}
td:first-child{white-space:nowrap}
.chip{display:inline-block;border-radius:10px;padding:0 6px;font-size:10px;font-weight:700;white-space:nowrap}
.chip.lin{background:#134074;color:#fff}.chip.ring{background:#b85c00;color:#fff}.chip.eq{background:#d9e1ea;color:#14202e}
.tally{display:flex;gap:8px;margin:2px 0 6px;font-size:11.5px}
.tally div{flex:1;border:1px solid #d9e1ea;border-radius:6px;padding:4px 8px}
.boxes{display:grid;grid-template-columns:1fr 1fr 1fr;gap:8px;margin-top:6px}
.boxes div{border-radius:6px;padding:6px 10px;font-size:11.8px}
.gap{background:#f1f3f6;border-left:4px solid #5a6675}
.flip{background:#fdeaea;border-left:4px solid #a33}
.ask{background:#fff1e0;border-left:4px solid #b85c00;margin:0}
.boxes b{display:block;margin-bottom:2px}
.src{font-size:10.5px;color:#5a6675;margin-top:8px}
.src a{color:#134074}
.legend{font-size:10.5px;color:#5a6675;margin:2px 0 4px}
.ov td{font-size:12px;padding:5px 7px;vertical-align:top}
.ov th{font-size:12px;padding:5px 7px}
.ov .cf{text-align:center;font-weight:700;color:#134074}
.lead{font-size:13px;margin:4px 0 10px}
"""


def chip(c, k):
    if k not in c["opts"]:
        return "—"
    name, cls = c["opts"][k]
    return f'<span class="chip {cls}">{html.escape(name)}</span>'


def card(c):
    rows = []
    for lv, who, cond, res, d, lim in c["ev"]:
        rows.append(f"<tr><td>{LEVEL[lv]}</td><td>{html.escape(who)}</td><td>{html.escape(cond)}</td>"
                    f"<td>{html.escape(res)}</td><td>{chip(c, d)}</td><td>{html.escape(lim)}</td></tr>")
    tally = "".join(f'<div>{chip(c, k)} {html.escape(v)}</div>' for k, v in c["tally"])
    src = "；".join((f'<a href="{u}">{html.escape(n)}</a>' if u else html.escape(n)) for n, u in c["src"])
    return f"""<div class="pg">
<div class="bar"><span>结论卡 {c['no']} · {c['scene']}</span><span>{DATE}</span></div>
<div class="q">{html.escape(c['q'])}</div>
<div class="concl"><div><div class="c">{html.escape(c['concl'])}</div><div class="w">{html.escape(c['why'])}</div></div>
<div class="conf"><div class="l">把握程度</div><div class="v">{c['conf']}</div></div></div>
<h3>证据（从强到弱）</h3>
<div class="legend">等级：① 论文实录 > ② 论文仿真 > ③ 竞品 / 专利 > ④ 几何 > ⑤ 我们的仿真 / 评测（只作补充）。“指向”为这条证据支持哪一点。</div>
<table><colgroup><col style="width:11%"><col style="width:17%"><col style="width:16%"><col style="width:30%"><col style="width:9%"><col style="width:17%"></colgroup><thead><tr><th>等级</th><th>证据</th><th>条件</th><th>结果</th><th>指向</th><th>局限</th></tr></thead><tbody>{''.join(rows)}</tbody></table>
<div class="tally">{tally}</div>
<div class="boxes">
<div class="gap"><b>文献缺口</b>{html.escape(c['gap'])}</div>
<div class="flip"><b>什么情况下改结论</b>{html.escape(c['flip'])}</div>
<div class="ask"><b>请 mentor 确认</b>{html.escape(c['ask'])}</div>
</div>
<div class="src"><b>来源</b>：{src}</div>
</div>"""


def overview():
    rows = "".join(
        f"<tr><td>{c['no']}</td><td>{html.escape(c['scene'])}</td><td>{html.escape(c['q'])}</td>"
        f"<td><b>{html.escape(c['concl'])}</b></td><td class='cf'>{c['conf']}</td><td>{html.escape(c['ask'])}</td></tr>"
        for c in CARDS)
    return f"""<div class="pg">
<div class="bar"><span>麦克风专题 · 结论卡总览</span><span>{DATE}</span></div>
<div class="q">8 个结论：摆放怎么影响定位（6 麦以内）、2 麦能不能用、耳机怎么测向</div>
<div class="lead"><b>一句话：会议中屏定 6 麦横向线阵（孔径 17.5 cm、间距 3.5 cm、公差 ≤ 1 mm），优先装下边框；网络按最终摆法重训；2 麦只作单人方向 + 人脸确认。耳机定每耳 2 麦、两耳组阵。</b>
每张卡给出结论、把握程度、按强弱排列的证据、文献缺口、什么情况下改结论，以及需要确认的产品信息。详细推导与全部数字见《麦克风专题总结》。</div>
<table class="ov"><colgroup><col style="width:8%"><col style="width:10%"><col style="width:20%"><col style="width:30%"><col style="width:7%"><col style="width:25%"></colgroup>
<thead><tr><th>编号</th><th>场景</th><th>问题</th><th>结论</th><th>把握</th><th>请 mentor 确认</th></tr></thead><tbody>{rows}</tbody></table>
<div class="legend" style="margin-top:8px">把握程度：高 = 有实录论文支持且没有反例；中 = 以仿真论文、竞品和我们的仿真为主，或有未确认的产品条件；低 = 只有我们的仿真。</div>
</div>"""


def build():
    body = overview() + "".join(card(c) for c in CARDS)
    return f"<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'><style>{CSS}</style></head><body>{body}</body></html>"


def main():
    tmp = os.path.join(ROOT, "_build", "web", "_print_cards.html")
    os.makedirs(os.path.dirname(tmp), exist_ok=True)
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(build())
    js = ("const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage();"
          "await p.goto('file://'+process.argv[1],{waitUntil:'networkidle'});"
          "await p.pdf({path:process.argv[2],format:'A4',printBackground:true,preferCSSPageSize:true});await b.close();})();")
    subprocess.run(["node", "-e", js, tmp, OUT], check=True)
    os.remove(tmp)
    print("pdf:", OUT)


if __name__ == "__main__":
    main()
