# -*- coding: utf-8 -*-
"""麦克风专题结论卡（原文对照版）。

第 1 页：8 个结论与各自最有力的一组对照。
第 2–9 页：每个结论一页——一句话结论 + 把握程度；2–3 组论文原文截图（表格红框标关键行、正文黄色标关键句），
           每张截图旁用横条写明“同条件下谁比谁好多少”、读法和出处；一栏我们的计算 / 仿真 / 竞品统计作补充；
           最后是文献缺口、什么情况下改结论、待确认。
附录：其余证据（同样配原文截图）。

证据等级：实录论文 > 仿真论文 > 竞品 / 专利 > 几何计算 > 我们的仿真 / 评测（只作补充）。
数字全部取自《麦克风专题总结》、调研报告 03 / 03b / 05、《麦克风摆放六因素_原文证据》与 12-02 / 12-03 阶段小结。
原文截图在 _build/web/evidence/（_build/tools/tablecrop.py、quotecrop.py 从原文 PDF 裁出）；本版新增：
  t_schw_t1  Schwartz 等 WASPAA 2023 第 3 页表 1          f_moro_fig5  Morozumi 等 IWAENC 2026 第 4 页图 5
  t_bl3ss_t1 / q_bl3ss  BL3SS arXiv 2612.03887 第 5 页表 1、第 7 页
  t_bear_s10 BEARING arXiv 2611.31735 第 20 页表 S10      t_fnssl_t3  FN-SSL arXiv 2305.19610 第 4 页表 3
  q_deep_a / q_deep_b  DeepEar INFOCOM 2022 第 8–9 页     q_wang_t2   Wang 等 TASLP 2019 第 9 页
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
EV = os.path.join(ROOT, "_build", "web", "evidence")
OUT = os.path.join(ROOT, "01_场景一_摄像头声源定位", "麦克风专题_结论卡（8 张）.pdf")
DATE = "2026-12-15"

LV = {"rec": ("实录论文", "lv1"), "simp": ("仿真论文", "lv2"), "comp": ("竞品 / 专利", "lv3"),
      "geo": ("几何计算", "lv4"), "ours": ("我们的仿真", "lv5"), "oursr": ("我们的实录评测", "lv5")}


def E(lv, t, cond, better, bars, read, src, crops=(), mode="side", h=None):
    """一组对照。bars: (标签, 数值, 显示文字, 颜色键 a 结论方案 / b 对照方案 / n 参考)。
    crops: (截图文件名, 图注)。mode: side 截图在左、对照在右；stack 截图通栏、对照在下。"""
    return dict(lv=lv, t=t, cond=cond, better=better, bars=bars, read=read, src=src, crops=list(crops), mode=mode, h=h)


def G(lv, t, better, bars, read):
    """补充栏里的一小组对照（我们的计算 / 仿真 / 竞品统计，无原文截图）。"""
    return dict(lv=lv, t=t, better=better, bars=bars, read=read)


CARDS = [
    dict(
        no="1", scene="会议中屏", q="定位阵列用线阵还是环形？",
        concl="6 麦横向线阵（孔径 17.5 cm）", conf="中",
        basis="同孔径单人时两者相当；两人同时说时线阵误差小约 5°；能看出摆法的竞品多为线阵。环形只在双讲拾音上占优。",
        key="同孔径 8 cm、两人同时说：线阵 10.2° vs 环形 15.4°（Liu 等，仿真）",
        main=[
            E("simp", "Liu 等：同孔径 8 cm、4 麦，线阵 vs 环形", "仿真，RT60 0.2–1.0 s；本文方法 CNN-ULD，SNR 20 dB 一列", "low",
              [("两人 · 线阵", 10.2, "10.2°", "a"), ("两人 · 环形", 15.4, "15.4°", "b"),
               ("单人 · 线阵", 2.6, "2.6°", "a"), ("单人 · 环形", 2.1, "2.1°", "b")],
              "两人同时说：线阵小约 5°；单人：只差 0.5°，相当",
              "arXiv 2210.10265 第 8 页表 VIII、第 7 页表 IV",
              [("t_liu_t8.png", "原文表 VIII：两人同时说（红框：本文方法）"), ("t_liu_t4.png", "原文表 IV：单人（红框：本文方法）")], "stack"),
            E("rec", "Wen 等：4 麦线阵自身，全部方向 vs 两端方向", "5 × 4 × 3 m 房间实录，1 m，SRP-PHAT", "low",
              [("全部方向", 3.31, "3.31°", "a"), ("两端方向", 4.83, "4.83°", "b")],
              "线阵的弱点在两端，只差约 1.5°；会议发言人多在 60–120°（视源专利 [0079]）",
              "Interspeech 2026 表 1", [("t_wen_t1.png", "原文表 1（E_all 全部方向，E_EF 两端）")]),
        ],
        sup=[
            G("ours", "双讲拾音提升（120 间会议室，波束朝前）", "high", [("屏下线阵", 0.6, "+0.6 dB", "a"), ("模组环形", 6.8, "+6.8 dB", "b")],
              "环形唯一明显占优的一项（拾音，不是定位）；稳健 MVDR 时 +5.6 vs +8.9 dB"),
            G("comp", "能看出摆法的带屏会议设备", "", [("线阵", 4, "4 款", "a"), ("环形", 1, "1 款", "b")],
              "线阵：视源、Yealink 专利；Logitech、华为 S3 渲染图。环形：海信 MR6"),
        ],
        appx=[
            E("simp", "IPDnet：6 麦，两人同时说（孔径不同，只作旁证）", "仿真；线阵间距 4 cm（孔径 20 cm），环形半径 4 cm", "low",
              [("6 麦线阵", 1.2, "1.2°", "a"), ("6 麦环形", 1.6, "1.6°", "b")], "线阵小 0.4°，可能来自孔径更大",
              "TASLP 2024（arXiv 2405.07021）第 10 页表 III", [("t_ipd_t3.png", "原文表 III（红框：在线、固定阵列的 IPDnet）")], "stack", 290),
            E("comp", "视源专利：会议大屏用线阵，中心一对之间留给摄像头", "专利原文 [0035]", "",
              [], "竞品把麦克风与摄像头做成一条线阵", "WO2023066213A1 [0035]", [("q_cvte_0035.png", "专利原文 [0035]")], "stack"),
        ],
        gap="没有论文在“装在屏幕边框上、只看前方”的条件下比较线阵与环形；同孔径的对比只有 Liu 等 1 篇仿真。",
        flip="只能在上边框开孔且拿不到人脸仰角补偿，或产品方把双讲拾音放在定位之前：改为摄像头模组环形（r = 5 cm）。",
        ask="下边框能否放 6 个孔（间距 3.5 cm）？还是只能与摄像头一起装在上边框？",
    ),
    dict(
        no="2", scene="会议中屏", q="用 6 麦还是 4 麦？",
        concl="先 6 麦；4 麦作低成本版", conf="中",
        basis="10° 口径、单人时 4 麦与 6 麦差别小；差距出现在 5° 严格口径、真实录音、经典方法和波束拾音上。",
        key="LOCATA 实录、5° 口径漏检率：4 麦 37.1% vs 8 麦 25.1%（IPDnet）",
        main=[
            E("rec", "IPDnet：LOCATA 实录，5° 内漏检率", "机器人头阵列取 4 / 8 / 12 麦子阵", "low",
              [("4 麦", 37.1, "37.1%", "b"), ("8 麦", 25.1, "25.1%", "a"), ("12 麦", 23.1, "23.1%", "n")],
              "4 → 8 麦漏检少 12 个点；放宽到 10° 时三者都约 5%", "TASLP 2024 第 12 页表 V",
              [("t_ipd_t5.png", "原文表 V（红框：5° 漏检率 MDR）")]),
            E("rec", "GAMF：LOCATA 实录，SRP-PHAT 10° 内准确率", "机器人头阵列 6 / 8 麦（立体阵，只作旁证）", "high",
              [("6 麦", 54.7, "54.7%", "b"), ("8 麦", 78.8, "78.8%", "a")], "经典方法对麦数更敏感：少 2 麦掉 24 个点",
              "arXiv 2609.34216 第 4 页表 2", [("t_gamf_t2.png", "原文表 2（红框：SRP-PHAT 一行，左 6 麦、右 8 麦）")], "stack"),
            E("simp", "Morozumi 等：孔径相近，MVDR 波束，干扰在侧面", "仿真，单个干扰人；4 麦间距 5 cm vs 8 麦间距 2 cm", "high",
              [("4 麦", 13, "约 13 dB", "b"), ("8 麦", 16, "约 16 dB", "a")], "波束拾音少约 3 dB（读图，±90° 处）",
              "IWAENC 2026 第 4 页图 5", [("f_moro_fig5.png", "原文图 5：蓝 4 麦 5 cm，橙 8 麦 2 cm")]),
        ],
        sup=[
            G("ours", "同孔径 17.5 cm，误差 ≤ 10°（200 个房间）", "high",
              [("4 麦", 82, "82%", "b"), ("6 麦", 88, "88%", "a"), ("8 麦", 87, "87%", "n")], "6 麦多 6 个点，8 麦不再提升"),
            G("comp", "视频条 / 中屏麦数", "", [("Poly X", 4, "4 麦", "b"), ("Logitech Rally Bar", 6, "6 麦", "a"), ("中屏中位数", 8, "8 麦", "n")],
              "华为 IdeaHub S2 也是 6 麦"),
        ],
        appx=[
            E("simp", "IPDnet：仿真，两人同时说，平均误差", "线阵间距 4 cm", "low",
              [("2 麦", 2.1, "2.1°", "n"), ("4 麦", 1.4, "1.4°", "b"), ("6 麦", 1.2, "1.2°", "a")], "仿真里 4 → 6 麦只差 0.2°",
              "TASLP 2024 第 10 页表 III", [("t_ipd_t3.png", "原文表 III（2-CH、4-CH LA、6-CH LA 三列）")], "stack", 290),
            E("comp", "Logitech Rally Bar：6 个全向数字麦", "官方规格书第 3 页", "", [], "旗舰视频条用 6 麦",
              "Logitech Rally Bar 规格书", [("q_logi.png", "规格书原文")], "stack", 55),
        ],
        gap="没有在平面线阵、同孔径、真实录音上只比 4 麦与 6 麦的论文（IPDnet、GAMF 实录都是机器人头立体阵）。",
        flip="样机实录上 4 麦与 6 麦在 5° 口径和两人同时说时也差不多，且芯片算力紧张：降为 4 麦。",
        ask="是否同时评估 4 麦低成本版？芯片对 6 麦（15 个麦对）有没有算力余量？",
    ),
    dict(
        no="3", scene="会议中屏", q="孔径和间距多大？",
        concl="孔径 ≥ 17.5 cm，6 麦等间距 3.5 cm", conf="高",
        basis="孔径决定精度：角度方差与麦对间距的平方成反比。间距决定假方向：3.5 cm 在 4.9 kHz 以下没有假方向。",
        key="6 麦孔径 10.5 → 17.5 cm：误差 ≤ 10° 的比例 70% → 88%（仿真）；LOCATA 实录中 4 cm 小子阵误差最大",
        main=[
            E("rec", "Wen 等：每对麦的角度方差 ∝ 时延误差² / 间距²", "4 麦线阵实录论文的推导", "",
              [], "间距大 5 倍，角度方差小 25 倍：精度靠两端相距最远的麦对",
              "Interspeech 2026 第 3 页 3.1 节", [("q_wen_th2.png", "原文 3.1 节：var(θ) ∝ σ²/d²")]),
            E("rec", "LOCATA 挑战赛：DICIT 线阵实录，取 3 麦 4 cm 子阵", "任务 1，单人静止；平均方位误差", "low",
              [("3 麦 4 cm 子阵", 9.1, "9.1°", "b")], "同一任务里误差最大的阵列；作者：麦数“在一定程度上可以和孔径互换”",
              "TASLP 2020（arXiv 1909.01008）第 12 页表 III、第 19 页",
              [("t_loc_t3.png", "原文表 III（红框：DICIT 阵列、提交 9）")], "stack", 160),
            E("rec", "LOCATA 挑战赛作者的结论", "全部提交的汇总", "", [],
              "麦数“在一定程度上可以和孔径互换”：小孔径靠多麦补不全", "TASLP 2020 第 19 页",
              [("q_loc_c.png", "原文第 19 页结论（黄色：关键句）")], "side", 105),
        ],
        sup=[
            G("geo", "1 个采样点（16 kHz）误差在正前方换算的角度", "low", [("3.5 cm 麦对", 37.8, "37.8°", "b"), ("17.5 cm 麦对", 7.0, "7.0°", "a")],
              "τ = d·sinθ / c"),
            G("geo", "出现假方向的起始频率", "high", [("17.5 cm", 1.0, "1.0 kHz", "b"), ("3.5 cm", 4.9, "4.9 kHz", "a")],
              "短麦对负责不认错；等间距 3.5 cm 两者兼顾"),
            G("ours", "6 麦线阵改孔径，误差 ≤ 10°", "high", [("孔径 10.5 cm", 70, "70%", "b"), ("孔径 17.5 cm", 88, "88%", "a")],
              "多 18 个点（200 个房间）"),
        ],
        appx=[
            E("comp", "视源专利：8 麦非均匀线阵 30 / 25 / 35 / 90 mm", "专利原文 [0061]", "",
              [("孔径", 330, "330 mm", "a")], "中心一对 30 mm 留给摄像头，向外越来越宽；原文写“3300mm”，按 d0–d3 相加为 330 mm",
              "WO2023066213A1 [0061]", [("q_cvte_0061.png", "专利原文 [0061]")], "stack"),
            E("oursr", "我们的实录评测：只用 2 麦时的间距（RealMAN，≤ 10°）", "换人 / 抢话 600 条，GEVD-MUSIC", "high",
              [("3 cm", 25, "25%", "n"), ("6 cm", 44, "44%", "a"), ("12 cm", 38, "38%", "n"), ("15 cm", 36, "36%", "b")],
              "单独一对麦间距过大反而变差；多麦等间距阵列有短麦对兜底", "code/ssl_baseline/out/realman_sub_*.json",
              [("c_pl_spacing.png", "我们的评测：GEVD-MUSIC，0.5 s 判决")], "stack"),
        ],
        gap="没有在屏幕边框上只改孔径、比较测向的实录论文。",
        flip="下边框给阵列的长度不到 15 cm：精度约按 1 / 孔径下降，需重估；要大于 17.5 cm：改非均匀间距。",
        ask="下边框能留给麦克风阵列的长度有多少？",
    ),
    dict(
        no="4", scene="会议中屏", q="阵列装上边框还是下边框？",
        concl="只看测向装下边框；装上边框必须用人脸仰角补偿", conf="中",
        basis="线阵只测得与轴线的夹角，阵列与嘴的高度差越大，方位被拉向正前方越多；下边框离嘴最近。代价是扬声器常在下方，双讲时下边框受回声影响最大。",
        key="人在 60°、1.5 m：下边框偏 1.9°，86 英寸上边框偏 9.6°（几何）；仿真 95% vs 77%",
        main=[
            E("rec", "Stefanakis 等：4 麦圆阵贴墙，单人平均误差", "办公室实录，RT60 0.3 s，1.25 m", "low",
              [("自由场模型", 9.34, "9.34°", "b"), ("计入墙面反射", 1.50, "1.50°", "a")],
              "贴墙装要把墙面反射写进模板，或按贴墙环境训练网络", "EUSIPCO 2016 第 5 页表 I、图 4",
              [("t_stef_t1.png", "原文表 I（红框：单人 J = 1；MF* 计入反射，MF 自由场）"), ("f_stef_fig4.png", "原文图 4：阵列贴着石膏板墙")], "side", 170),
        ],
        sup=[
            G("geo", "仰角混入方位的偏差（人在 60°、水平 1.5 m）", "low",
              [("下边框", 1.9, "1.9°", "a"), ("65 英寸上边框", 5.1, "5.1°", "b"), ("86 英寸上边框", 9.6, "9.6°", "b")], "可用人脸仰角反算补偿"),
            G("ours", "4 / 6 麦线阵，误差 ≤ 10°（未补偿仰角）", "high",
              [("下边框", 95, "95%", "a"), ("上边框", 82, "82%", "b"), ("86 英寸上边框", 77, "77%", "b")], "下边框多 13–18 个点"),
            G("ours", "下边框 6 麦、扬声器在下方，误差 ≤ 10°（120 间会议室）", "high", [("远端安静", 86, "86%", "a"), ("双讲", 75, "75%", "b")],
              "下边框的代价：双讲少 11 个点"),
        ],
        appx=[
            E("simp", "Stefanakis 等：自由场模型在贴墙时偏离", "仿真", "", [],
              "偏离 0° 越远，自由场模型估计越偏离对角线", "EUSIPCO 2016 第 3 页图 2",
              [("f_stef_fig2.png", "原文图 2：蓝色 × 为自由场模型")]),
        ],
        gap="没有论文比较屏幕上 / 下边框安装的测向；贴墙测向的实录只有 4 麦圆阵 1 篇。竞品多装上边框（与摄像头一起），是否做仰角补偿未公开。",
        flip="扬声器必须装在下边框且回声残留大，或下边框不能开孔：改上边框 + 人脸仰角补偿。",
        ask="麦克风孔能否开在下边框？扬声器装在哪？视觉侧能否实时给出人脸仰角？",
    ),
    dict(
        no="5", scene="会议中屏", q="麦克风孔位公差要多严？",
        concl="孔位公差 ≤ 1 mm，两端的麦优先保证", conf="中",
        basis="经典方法直接用坐标算时延，坐标错就是时延错；神经网络对毫米级不敏感，超过约 1 cm 明显变差。",
        key="中间两麦移 3–5 mm：SRP-PHAT 掉 3.1–6.7 个点，CNN 在 ±1.6 个点内（Chakrabarty 等，仿真）",
        main=[
            E("simp", "Chakrabarty 等：4 麦线阵 3 cm，中间两麦移 3–5 mm", "仿真，两个房间、两档噪声；括号内为移位后准确率", "low",
              [("SRP-PHAT 下降", 6.7, "3.1–6.7 个点", "b"), ("CNN 变化", 1.6, "±1.6 个点内", "a")],
              "经典方法对坐标误差敏感，网络不敏感", "arXiv 1705.00919 第 4 页表 4",
              [("t_chak_t4.png", "原文表 4（红框：SRP-PHAT；括号内为麦克风移位后）")], "side", 175),
            E("simp", "Kowalk 等：5 麦阵按固定几何训练，坐标偏差后的准确率", "仿真，T60 0.5 s，SNR 20 dB（读图）", "high",
              [("≤ 1 cm", 90, "基本不掉", "a"), ("2 cm", 70, "约 65–75%", "n"), ("4 cm", 25, "约 15–35%", "b")],
              "网络能容忍毫米级，厘米级要重训", "ICASSP 2023（arXiv 2212.04788）图 5",
              [("f_kow_fig5.png", "原文图 5：横轴坐标偏差（m）")], "side", 230),
        ],
        sup=[
            G("geo", "麦克风偏 1 mm，这对麦在正前方的角度误差", "low", [("3.5 cm 麦对", 1.6, "1.6°", "b"), ("17.5 cm 麦对", 0.3, "0.3°", "a")],
              "偏 3 mm 时为 4.9° / 1.0°；60° 处翻倍"),
            G("geo", "端点麦间距差 1 mm（4 cm 间距，60°；Swartling 式 (8) 估算）", "low", [("内侧麦", 0, "相邻两对抵消", "a"), ("端点麦", 2.6, "约 2.6°", "b")],
              "端点两麦优先保证"),
        ],
        appx=[],
        gap="没有 6 麦屏幕线阵量产公差的公开数据；论文多为 3–4 cm 间距的仿真。",
        flip="测向确定用神经网络、且用量产样机实录训练：公差可放宽到约 3 mm。",
        ask="量产麦克风孔位公差能做到多少？能否做出厂标定？",
    ),
    dict(
        no="6", scene="会议中屏", q="换阵列或换安装方式，神经网络要不要重训？",
        concl="要重训：按最终摆法和安装环境训练", conf="高",
        basis="网络学到的是这组麦对的相位差图样；“换阵列不重训”的网络在实录和复现中都没有超过解析方法。",
        key="换间距不重训：5° 内 79–87% → 19.5–31%（Schwartz 等，实测冲激响应）",
        main=[
            E("simp", "Schwartz 等：4 麦线阵按 8 cm 训练，测试换成 4 / 8 / 4 cm", "实测冲激响应，RT60 0.16–0.61 s，1 / 2 m；5° 内准确率", "high",
              [("训练阵列", 87, "79–87%", "a"), ("换阵列", 31, "19.5–31%", "b")],
              "相对传递函数输入的网络换阵列即失效；改用 SRP-PHAT 空间图输入能保住 85–89%，但约 1800 万参数",
              "WASPAA 2023 第 3 页表 1", [("t_schw_t1.png", "原文表 1（红框：RTF 输入，上为原阵列，下为换阵列）")], "side", 250),
            E("rec", "RealMAN：5 麦线阵实录，移动说话人，5° 内准确率", "“阵列可变”训练 vs 固定阵列训练", "high",
              [("固定阵列", 85.4, "85.4%", "a"), ("阵列可变", 78.8, "78.8%", "b")], "移动时少 6.6 个点；静止时相当（87.0% vs 87.1%）",
              "NeurIPS 2024（arXiv 2406.19959）第 10 页表 6", [("t_rm_t6.png", "原文表 6")], "side", 150),
        ],
        sup=[
            G("ours", "公开预训练模型直接用在贴墙会议室，误差 ≤ 10°", "high", [("直接用", 29, "13–29%", "b")],
              "必须按我们的阵列和安装方式重训"),
        ],
        appx=[
            E("rec", "GAMF：LOCATA 实录 6 麦，跨阵列网络 vs 解析方法", "平均球面误差", "low",
              [("跨阵列网络 GAMF-L", 6.97, "6.97°", "b"), ("解析匹配", 5.03, "5.03°", "a")], "免重训网络不如解析方法",
              "arXiv 2609.34216 第 4 页表 2", [("t_gamf_t2.png", "原文表 2（红框：Analytical branch 与 GAMF-L）")], "stack", 215),
            E("simp", "Heikkinen 等：复现坐标输入的跨阵列网络 FCGA", "仿真；原文报告 1.47°", "low",
              [("FCGA 复现", 9.8, "9.8°", "b"), ("MUSIC", 1.5, "1.5°", "a")], "复现误差是原文的 6 倍多，不如 MUSIC",
              "arXiv 2608.09425 第 3 页表 1", [("t_hei_t1.png", "原文表 1（红框：FCGA）")]),
        ],
        gap="跨阵列 / 免重训网络在实录上还没有超过解析方法的证据；端侧规模的通用网络没有找到。",
        flip="出现在实录上稳定优于解析方法、且参数在几百 K 以内的跨阵列网络。",
        ask="产品会不会有多种屏幕尺寸或孔位？每种都要单独训练或采集数据。",
    ),
    dict(
        no="7", scene="会议中屏", q="会议中屏只用 2 麦行不行？",
        concl="2 麦只作“单人大致方向 + 摄像头人脸确认”，不作主方案", conf="中",
        basis="一对麦只有一个时间差，同一时刻只能可靠测一个人。单人时 2 麦在实录上也能做到几度；换人、抢话、两人靠近时要靠多麦或画面。只能用 2 麦时，间距取 6–8 cm（两个实录集上都最好）。",
        key="RealMAN 实录换人 / 抢话：6 麦 70% vs 2 麦 25–44%（我们的评测）；两人相距 < 15°：只用声音 59.0% vs 视觉 94.9%",
        main=[
            E("rec", "FN-SSL：LOCATA 实录，2 麦，单人", "10° 内准确率", "high",
              [("2 麦 + 网络", 96.6, "96.6%", "a")], "单人时 2 麦可用（一个房间、无回声）",
              "Interspeech 2023（arXiv 2305.19610）第 4 页表 3", [("t_fnssl_t3.png", "原文表 3（红框：本文方法，在线）")]),
            E("rec", "BEARING：AVDIAR 实录，两人相距 < 15°", "说话人与人脸对上的比例", "high",
              [("只用声音", 59.0, "59.0%", "b"), ("只用视觉", 94.9, "94.9%", "a")], "两人靠近时要靠画面",
              "arXiv 2611.31735 第 20 页表 S10", [("t_bear_s10.png", "原文表 S10（红框：direction-only 与 visual-only）")], "stack"),
        ],
        sup=[
            G("oursr", "RealMAN 实录换人 / 抢话，≤ 10°（600 条）", "high",
              [("6 麦", 70, "70%", "a"), ("2 麦 6 cm", 44, "44%", "b"), ("2 麦 3 cm", 25, "25%", "b")], "2 麦低 26–45 个点"),
            G("ours", "下边框仿真（120 间会议室），≤ 10°", "high",
              [("6 麦 安静", 86, "86%", "a"), ("2 麦 安静", 72, "72%", "b"), ("6 麦 双讲", 75, "75%", "a"), ("2 麦 双讲", 58, "58%", "b")],
              "2 麦波束提升 ≤ 0.9 dB（双讲时 0.1 / 0.4 dB）"),
            G("oursr", "LOCATA 实录，≤ 10°（451 条）", "high", [("5 麦", 65, "65%", "a"), ("2 麦 8 cm", 62, "62%", "b")],
              "这个房间里相当；两人同时说时都只有 40–51%"),
        ],
        appx=[
            E("simp", "Wang 等：2 麦、多人嘈杂，1 m，≤ 5°", "实测冲激响应合成；两麦间距 4–28 cm 随机", "high",
              [("GCC-PHAT", 36.1, "36.1%", "b"), ("加网络掩码", 86.5, "82.8–86.5%", "a")], "2 麦要靠网络挑时频点；2 → 3 麦提升最大",
              "TASLP 2019 第 9 页", [("q_wang_t2.png", "原文第 9 页右栏")]),
        ],
        gap="贴墙、有扬声器回声时，没有 2 麦的公开实录结果。",
        flip="样机实录上 2 麦在换人和双讲场景与 6 麦差距小于 10 个点。",
        ask="产品线里是否有只能放 2 麦的低端型号？",
    ),
    dict(
        no="8", scene="耳机摄像头", q="耳机的麦克风怎么用来测向？",
        concl="每耳 2 麦、两耳组阵（定位时副耳转发 1 路，2+1）；两耳同步 ≤ 50 µs；方向模板含头部", conf="中",
        basis="单只耳机两麦只隔约 1.5 cm，时间差不到 1 个采样点，只能分前后；两耳相距约 17.5 cm 才能测方位。头部和耳廓改变声音，模板必须含头部。",
        key="嘈杂、2 m：2+1 98.7%，两耳各 1 麦 60.7%，单只耳机 2 麦 4.7%（我们的仿真）；去掉耳廓 92% → 58.6%（DeepEar 实录）",
        main=[
            E("rec", "DeepEar：人工耳，8 个扇区分类准确率", "实录", "high",
              [("装耳廓", 92, "92%", "a"), ("去掉耳廓", 58.6, "58.6%", "b")], "去掉耳廓后前后分不清：头部 / 耳廓必须进模板",
              "INFOCOM 2022 第 8–9 页", [("q_deep_a.png", "原文第 8 页右栏"), ("q_deep_b.png", "原文第 9 页左栏")]),
            E("rec", "WS Audiology：2+1 双耳助听器，餐厅实录，多声源检测 F1", "基线 CRNN", "high",
              [("正前方", 0.84, "0.84", "a"), ("侧向", 0.32, "0.32", "b")], "真实多人同时说时侧向明显变差，比我们的仿真难",
              "arXiv 2509.21382 表 2", [("t_ha_t2.png", "原文表 2（红框：基线；左为餐厅实录）")], "stack"),
        ],
        sup=[
            G("ours", "嘈杂、2 m、刚性球头，误差 ≤ 10°", "high",
              [("2+1", 98.7, "98.7%", "a"), ("两耳各 1 麦", 60.7, "60.7%", "n"), ("单耳 2 麦", 4.7, "4.7%", "b")], "两耳各 1 麦错在前后镜像"),
            G("ours", "两耳组阵 vs 每耳各测（嘈杂）", "high", [("两耳组阵", 86, "86%", "a"), ("每耳各测", 13, "13%", "b")],
              "安静 94% vs 24%，混响 58% vs 8%"),
            G("ours", "两耳采样不同步（混响）", "high", [("0 µs", 63, "63%", "a"), ("50 µs", 60, "60%", "a"), ("100 µs", 8, "8%", "b")],
              "同步 ≤ 50 µs；ClearBuds 实测 < 64 µs"),
        ],
        appx=[
            E("rec", "BL3SS：两耳各 1 麦，换头部传递函数不重训", "同一仿真数据 Treble10，角度误差 AD", "low",
              [("训练用的头", 6.2, "6.2°", "a"), ("换 MIT KEMAR 头", 33.4, "33.4°", "b")],
              "模板与头型不一致，误差变为 5 倍多；真实脉冲响应（BBC）上方位误差 11.1°",
              "arXiv 2612.03887 第 5 页表 1、第 7 页",
              [("t_bl3ss_t1.png", "原文表 1（红框：Treble10 与 BBC 实测两行）"), ("q_bl3ss.png", "原文第 7 页：换头型评估")], "stack", 210),
        ],
        gap="缺无线 TWS 上两耳组阵测向的实录；两耳同步精度只有 ClearBuds 一个公开实测。",
        flip="两只耳机之间不能实时传 1 路音频，或同步做不到约 50 µs：只能每耳各测，定位只给左右大致方向，主要靠摄像头。",
        ask="两只耳机之间能否实时互传 1 路音频？采样同步能做到多少？",
    ),
]

CSS = S.CSS + """
.bar{display:flex;justify-content:space-between;color:#5a6675;font-size:11px;border-bottom:2px solid #134074;padding-bottom:3px;margin-bottom:5px}
.q{font-size:18px;font-weight:700;margin:0 0 5px}
.concl{display:grid;grid-template-columns:1fr 78px;gap:10px;background:#134074;color:#fff;border-radius:8px;padding:8px 12px;margin-bottom:5px}
.concl .c{font-size:16.5px;font-weight:700;line-height:1.4}
.concl .w{font-size:11px;opacity:.92;margin-top:2px;line-height:1.45}
.conf{background:#fff;color:#134074;border-radius:8px;text-align:center;padding:3px 0;align-self:center}
.conf .l{font-size:10px}.conf .v{font-size:22px;font-weight:700;line-height:1.2}
.kl{background:#fff7e6;border-left:4px solid #b85c00;padding:4px 10px;font-size:12px;margin-bottom:6px}
.ev{border:1px solid #d9e1ea;border-radius:7px;padding:5px 8px;margin-bottom:6px;break-inside:avoid}
.ev .h{display:flex;gap:6px;align-items:baseline}
.ev .t{font-size:12px;font-weight:700;line-height:1.35}
.ev .cd{font-size:10px;color:#5a6675;margin:1px 0 3px}
.side{display:grid;grid-template-columns:57% 1fr;gap:10px;align-items:center}
.crops{display:flex;flex-direction:column;gap:3px}
.stack .crops{flex-direction:row;align-items:flex-start;gap:8px}
.crops figure{margin:0;flex:1 1 0}
.crops img{display:block;max-width:100%;max-height:124px;border:1px solid #e3e8ee;margin:0 auto}
.stack .crops img{max-height:150px}
.crops figcaption{font-size:9.5px;color:#5a6675;text-align:center;margin-top:1px}
.stack .cmp{display:grid;grid-template-columns:1fr 1fr;gap:10px;align-items:center;margin-top:3px}
.lv{font-size:9.5px;font-weight:700;border-radius:8px;padding:0 6px;white-space:nowrap;color:#fff}
.lv1{background:#0b6e4f}.lv2{background:#134074}.lv3{background:#7a5c00}.lv4{background:#5a6675}.lv5{background:#8a96a3}
.row{display:grid;grid-template-columns:34% 1fr;align-items:center;gap:5px;margin:2px 0;font-size:10.5px}
.row .lb{text-align:right;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.track{position:relative;height:14px;background:#f1f3f6;border-radius:3px}
.fill{height:14px;border-radius:3px}
.fa{background:#134074}.fb{background:#e08a2e}.fn{background:#b8c2cc}
.val{position:absolute;top:0;font-size:10.5px;font-weight:700;line-height:14px;white-space:nowrap}
.rd{font-size:11px;margin-top:2px;line-height:1.4}
.rd b{color:#134074}
.sr{font-size:9.5px;color:#5a6675}
.better{font-size:9.5px;color:#5a6675;margin-left:auto;white-space:nowrap}
.sup{border:1px dashed #9aa5b1;border-radius:7px;padding:4px 8px 5px;margin-bottom:6px}
.sup .st{font-size:11px;font-weight:700;color:#5a6675;margin-bottom:2px}
.sg{display:grid;gap:10px}
.sg .g .gt{font-size:10.5px;font-weight:700;margin-bottom:1px}
.sg .g .rd{font-size:10px}
.boxes{display:grid;grid-template-columns:1fr 1fr 1fr;gap:6px}
.boxes div{border-radius:6px;padding:4px 8px;font-size:10.5px;line-height:1.45}
.gap{background:#f1f3f6;border-left:4px solid #5a6675}
.flip{background:#fdeaea;border-left:4px solid #a33}
.ask2{background:#fff1e0;border-left:4px solid #b85c00}
.boxes b{display:block}
.legend{font-size:9.5px;color:#5a6675;margin:0 0 5px}
.ov td{font-size:11.5px;padding:5px 7px;vertical-align:top}
.ov th{font-size:11.5px;padding:5px 7px}
.ov .cf{text-align:center;font-weight:700;color:#134074}
.lead{font-size:13px;margin:4px 0 10px}
.ah{font-size:14px;font-weight:700;color:#134074;margin:6px 0 4px;break-after:avoid}
"""

LEGEND = ('<div class="legend">横条：深蓝 = 结论选的方案，橙 = 对照方案，灰 = 参考。截图均为论文 / 专利原文：'
          '红框标关键行，黄色标关键句。证据强弱：实录论文 > 仿真论文 > 竞品 / 专利 > 几何计算 > 我们的仿真 / 评测。</div>')


def bars_html(bars):
    if not bars:
        return ""
    mx = max(b[1] for b in bars) or 1
    out = []
    for lb, v, txt, k in bars:
        w = max(2.0, 62.0 * v / mx)
        out.append(f'<div class="row"><div class="lb">{html.escape(lb)}</div><div class="track">'
                   f'<div class="fill f{k}" style="width:{w:.1f}%"></div>'
                   f'<div class="val" style="left:calc({w:.1f}% + 4px)">{html.escape(txt)}</div></div></div>')
    return "".join(out)


def better_html(b):
    return {"low": "越小越好", "high": "越大越好"}.get(b, "")


def crops_html(e):
    st = f' style="max-height:{e["h"]}px"' if e.get("h") else ""
    return "".join(f'<figure><img src="file://{os.path.join(EV, f)}"{st}><figcaption>{html.escape(cap)}</figcaption></figure>'
                   for f, cap in e["crops"])


def ev_html(e):
    name, cls = LV[e["lv"]]
    head = (f'<div class="h"><span class="lv {cls}">{name}</span><span class="t">{html.escape(e["t"])}</span>'
            f'<span class="better">{better_html(e["better"])}</span></div><div class="cd">条件：{html.escape(e["cond"])}</div>')
    cmp_ = (f'<div>{bars_html(e["bars"])}<div class="rd">→ <b>{html.escape(e["read"])}</b></div>'
            f'<div class="sr">出处：{html.escape(e["src"])}</div></div>')
    if e["mode"] == "side" and e["crops"]:
        body = f'<div class="side"><div class="crops">{crops_html(e)}</div>{cmp_}</div>'
        return f'<div class="ev">{head}{body}</div>'
    if e["bars"]:
        cmp_ = (f'<div class="cmp"><div>{bars_html(e["bars"])}</div><div><div class="rd">→ <b>{html.escape(e["read"])}</b></div>'
                f'<div class="sr">出处：{html.escape(e["src"])}</div></div></div>')
    else:
        cmp_ = (f'<div style="margin-top:3px"><div class="rd">→ <b>{html.escape(e["read"])}</b></div>'
                f'<div class="sr">出处：{html.escape(e["src"])}</div></div>')
    return f'<div class="ev stack">{head}<div class="crops">{crops_html(e)}</div>{cmp_}</div>'


def sup_html(groups):
    if not groups:
        return ""
    names = sorted({LV[g["lv"]][0] for g in groups}, key=["竞品 / 专利", "几何计算", "我们的实录评测", "我们的仿真"].index)
    cols = " ".join(["1fr"] * len(groups))
    gs = "".join(f'<div class="g"><div class="gt"><span class="lv {LV[g["lv"]][1]}">{LV[g["lv"]][0]}</span> {html.escape(g["t"])}'
                 f'<span class="better" style="margin-left:4px">{better_html(g["better"])}</span></div>'
                 f'{bars_html(g["bars"])}<div class="rd">→ {html.escape(g["read"])}</div></div>' for g in groups)
    return (f'<div class="sup"><div class="st">补充（{"、".join(names)}）</div>'
            f'<div class="sg" style="grid-template-columns:{cols}">{gs}</div></div>')


def card(c):
    evs = "".join(ev_html(e) for e in c["main"])
    more = f"（其余证据见附录 {c['no']}）" if c["appx"] else ""
    return f"""<div class="pg">
<div class="bar"><span>结论 {c['no']} · {c['scene']}</span><span>{DATE}</span></div>
<div class="q">{html.escape(c['q'])}</div>
<div class="concl"><div><div class="c">{html.escape(c['concl'])}</div><div class="w">{html.escape(c['basis'])}</div></div>
<div class="conf"><div class="l">把握程度</div><div class="v">{c['conf']}</div></div></div>
<div class="kl"><b>最有力的对照：</b>{html.escape(c['key'])}</div>
{evs}
{sup_html(c['sup'])}
<div class="boxes">
<div class="gap"><b>文献缺口{more}</b>{html.escape(c['gap'])}</div>
<div class="flip"><b>什么情况下改结论</b>{html.escape(c['flip'])}</div>
<div class="ask2"><b>待确认</b>{html.escape(c['ask'])}</div>
</div>
</div>"""


HERO = {  # 一页看懂：每个结论一句短答案 + 一组最有力的数字对照
    "1": ("6 麦横向线阵", "simp", "两人同时说、同孔径的误差", "low", [("线阵", 10.2, "10.2°", "a"), ("环形", 15.4, "15.4°", "b")], "Liu 等，表 VIII"),
    "2": ("先 6 麦，4 麦作低成本版", "rec", "LOCATA 实录，5° 内漏检率", "low", [("8 麦", 25.1, "25.1%", "a"), ("4 麦", 37.1, "37.1%", "b")], "IPDnet，表 V"),
    "3": ("孔径 ≥ 17.5 cm，间距 3.5 cm", "ours", "6 麦线阵，误差 ≤ 10° 的比例", "high", [("孔径 17.5 cm", 88, "88%", "a"), ("孔径 10.5 cm", 70, "70%", "b")], "200 个房间"),
    "4": ("装下边框；上边框需仰角补偿", "geo", "人在 60°、1.5 m 时的方位偏差", "low", [("下边框", 1.9, "1.9°", "a"), ("86 英寸上边框", 9.6, "9.6°", "b")], "按几何计算"),
    "5": ("孔位公差 ≤ 1 mm", "simp", "中间两麦移 3–5 mm，准确率下降", "low", [("神经网络", 1.6, "≤ 1.6 个点", "a"), ("SRP-PHAT", 6.7, "3.1–6.7 个点", "b")], "Chakrabarty 等，表 4"),
    "6": ("按最终摆法重训神经网络", "simp", "换阵列不重训，5° 内准确率", "high", [("原阵列", 87, "79–87%", "a"), ("换阵列", 31, "19.5–31%", "b")], "Schwartz 等，表 1"),
    "7": ("2 麦只作单人方向 + 人脸确认", "oursr", "换人 / 抢话实录，误差 ≤ 10°", "high", [("6 麦", 70, "70%", "a"), ("2 麦", 44, "25–44%", "b")], "RealMAN 实录 600 条"),
    "8": ("每耳 2 麦、两耳组阵（2+1）", "ours", "嘈杂、2 m，误差 ≤ 10°", "high", [("两耳组阵 2+1", 98.7, "98.7%", "a"), ("单只耳机 2 麦", 4.7, "4.7%", "b")], "刚性球头仿真"),
}

OV_CSS = """
.ovg{display:grid;grid-template-columns:1fr 1fr;gap:9px}
.tile{border:1px solid #d9e1ea;border-radius:9px;padding:8px 11px 7px;break-inside:avoid}
.tile .tq{font-size:12px;color:#5a6675;display:flex;gap:6px;align-items:center}
.tile .no{background:#134074;color:#fff;border-radius:5px;padding:0 6px;font-size:11px;font-weight:700}
.tile .ta{font-size:17px;font-weight:700;color:#134074;margin:3px 0 4px;line-height:1.3}
.tile .tt{font-size:11px;margin-bottom:2px}
.tile .tf{display:flex;justify-content:space-between;font-size:10px;color:#5a6675;margin-top:3px}
.tile .cf{font-weight:700;color:#134074}
.banner{background:#134074;color:#fff;border-radius:9px;padding:10px 14px;font-size:14px;font-weight:700;line-height:1.5;margin-bottom:9px}
"""


def ov_grid():
    tiles = []
    for c in CARDS:
        ans, lv, tt, better, bars, src = HERO[c["no"]]
        name, cls = LV[lv]
        tiles.append(f'<div class="tile"><div class="tq"><span class="no">{c["no"]}</span>{html.escape(c["q"])}</div>'
                     f'<div class="ta">{html.escape(ans)}</div>'
                     f'<div class="tt">{html.escape(tt)}<span class="better" style="margin-left:6px">{better_html(better)}</span></div>'
                     f'{bars_html(bars)}<div class="tf"><span><span class="lv {cls}">{name}</span> {html.escape(src)}</span>'
                     f'<span>把握 <span class="cf">{c["conf"]}</span></span></div></div>')
    return ('<div class="banner">会议中屏：6 麦横向线阵，孔径 17.5 cm、间距 3.5 cm，装下边框，孔位公差 ≤ 1 mm，'
            '神经网络按最终摆法训练；2 麦只作辅助。耳机：每耳 2 麦、两耳组阵。</div>'
            f'<div class="ovg">{"".join(tiles)}</div>'
            '<div class="legend" style="margin-top:7px">深蓝 = 结论选的方案，橙 = 对照方案。每个结论的原文截图与其余证据见后面各页。'
            '把握：高 = 有实录论文支持且没有反例；中 = 以仿真论文、竞品和我们的仿真为主，或取决于未确认的产品条件。</div>')


def overview():
    return f"""<div class="pg">
<div class="bar"><span>麦克风专题 · 一页看懂</span><span>{DATE}</span></div>
<div class="q">8 个结论，每个配一组最有力的数字对照</div>
{ov_grid()}
</div>"""


def appendix():
    parts = []
    for c in CARDS:
        if not c["appx"]:
            continue
        parts.append(f'<div class="ah">附录 {c["no"]}　{html.escape(c["q"])}</div>' + "".join(ev_html(e) for e in c["appx"]))
    return (f'<div class="pg"><div class="bar"><span>附录 · 其余证据</span><span>{DATE}</span></div>'
            f'{LEGEND}{"".join(parts)}</div>')


def build():
    body = overview() + "".join(card(c) for c in CARDS) + appendix()
    return f"<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'><style>{CSS}{OV_CSS}</style></head><body>{body}</body></html>"


def main():
    tmp = os.path.join(ROOT, "_build", "web", "_print_cards.html")
    os.makedirs(os.path.dirname(tmp), exist_ok=True)
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(build())
    js = ("const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage();"
          "await p.goto('file://'+process.argv[1],{waitUntil:'networkidle'});"
          "await p.pdf({path:process.argv[2],format:'A4',printBackground:true,preferCSSPageSize:true});await b.close();})();")
    subprocess.run(["node", "-e", js, tmp, OUT], check=True)
    if "--keep" not in sys.argv:
        os.remove(tmp)
    print("pdf:", OUT)


PNG_DIR = os.path.join(ROOT, "figures", "evidence_cmp")


def export_pngs():
    """把每组对照（原文截图 + 横条）和补充栏各导出一张图，供《麦克风专题总结》插图。
    文件名：结论编号（31…36 = 结论 1–6，2m = 结论 7，eb = 结论 8）+ m 正文 / a 附录 + 序号，补充栏为 _sup。"""
    code = {"1": "31", "2": "32", "3": "33", "4": "34", "5": "35", "6": "36", "7": "2m", "8": "eb"}
    blocks = []
    for c in CARDS:
        k = code[c["no"]]
        blocks += [(f"c{k}_m{i + 1}", ev_html(e)) for i, e in enumerate(c["main"])]
        blocks += [(f"c{k}_a{i + 1}", ev_html(e)) for i, e in enumerate(c["appx"])]
        if c["sup"]:
            blocks.append((f"c{k}_sup", sup_html(c["sup"])))
    blocks.append(("overview", ov_grid()))
    body = "".join(f'<div id="{n}" class="blk">{h}</div>' for n, h in blocks)
    page = (f"<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'><style>{CSS}{OV_CSS}"
            ".blk{width:700px;padding:4px;background:#fff}.blk .ev,.blk .sup{margin:0}</style></head>"
            f"<body style='background:#fff'>{body}</body></html>")
    os.makedirs(PNG_DIR, exist_ok=True)
    tmp = os.path.join(ROOT, "_build", "web", "_cmp_blocks.html")
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(page)
    js = ("const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();"
          "const p=await b.newPage({deviceScaleFactor:2,viewport:{width:760,height:1000}});"
          "await p.goto('file://'+process.argv[1],{waitUntil:'networkidle'});"
          "for(const id of process.argv[3].split(',')){await (await p.$('#'+id)).screenshot({path:process.argv[2]+'/'+id+'.png'});}"
          "await b.close();})();")
    subprocess.run(["node", "-e", js, tmp, PNG_DIR, ",".join(n for n, _ in blocks)], check=True)
    os.remove(tmp)
    print("png:", PNG_DIR, len(blocks))


if __name__ == "__main__":
    main()
    if "--png" in sys.argv:
        export_pngs()
