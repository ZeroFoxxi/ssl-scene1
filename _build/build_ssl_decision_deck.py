"""声源定位方案讨论 PPT：会议中屏 + 耳机摄像头（只讲定位模型；波束、量化待定位定后再看）。

用法：python _build/build_ssl_decision_deck.py
输出：01_场景一_摄像头声源定位/声源定位方案讨论（会议中屏与耳机摄像头）.pptx
数字取自《会议中屏声源定位与波束_技术方案》《HiFocus Bud 技术方案》开头"调研汇总"
与调研报告 05、07（典型 DOA 结构；主流架构、代码、数据集）；第 8 页取自两份模型说明；训练结果取自两份模型说明（12-24）。
"""
import re
import sys
from pathlib import Path

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_meeting_weekly_ppt import (BLUE, GRAY, LIGHT, MUTED, NAVY, ORANGE, TEXT, add_table, bullets,  # noqa: E402
                                      cell_paras, chain_box, nb, rect, rgb, textbox)

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "01_场景一_摄像头声源定位" / "声源定位方案讨论（会议中屏与耳机摄像头）.pptx"
FIG = ROOT / "figures"
TEAL = "2A9D8F"
N_PAGES = 14


def header(s, title, page, line):
    textbox(s, 0.4, 0.2, 10.6, 0.5, [[(title, 22, True, NAVY)]], name="标题")
    tb = textbox(s, 10.9, 0.28, 2.03, 0.4, [[(f"{page} / {N_PAGES}", 11, False, MUTED)]], name="页码")
    tb.text_frame.paragraphs[0].alignment = PP_ALIGN.RIGHT
    rect(s, 0.4, 0.76, 12.53, 0.56, LIGHT, name="要点底")
    rect(s, 0.4, 0.76, 0.08, 0.56, NAVY, name="要点竖条")
    textbox(s, 0.6, 0.76, 12.25, 0.56, [[("一句话：", 12.5, True, NAVY), (nb(line), 12.5, True, TEXT)]],
            anchor=MSO_ANCHOR.MIDDLE, name="一句话")


def footer(s, text):
    textbox(s, 0.4, 7.08, 12.53, 0.3, [[(nb(text), 8, False, MUTED)]], name="页脚")


def arrow(s, x, y, w, h=0.13, name="箭头", down=False):
    a = s.shapes.add_shape(MSO_SHAPE.DOWN_ARROW if down else MSO_SHAPE.RIGHT_ARROW,
                           Inches(x), Inches(y), Inches(w), Inches(h))
    a.fill.solid()
    a.fill.fore_color.rgb = rgb("9AA5B1")
    a.line.fill.background()
    st = a._element.find(qn("p:style"))
    if st is not None:
        a._element.remove(st)
    a.name = name
    return a


def table(s, x, y, widths, heights, head, rows, name, size=9.5, first_bold=True, head_size=10):
    tbl = add_table(s, x, y, widths, heights, name)
    for j, c in enumerate(head):
        cell_paras(tbl.cell(0, j), [[(c, head_size, True, "FFFFFF")]], NAVY)
    for i, row in enumerate(rows, 1):
        fill = LIGHT if i % 2 else "FFFFFF"
        for j, t in enumerate(row):
            paras = t if isinstance(t, list) else [[(t, size, first_bold and j == 0, NAVY if (first_bold and j == 0) else TEXT)]]
            cell_paras(tbl.cell(i, j), paras, fill)
    return tbl


def strip(s, y, label, text, color=BLUE, h=0.5, name="建议"):
    rect(s, 0.4, y, 0.06, h, color, name=name + "竖条")
    textbox(s, 0.55, y, 12.38, h, [[(label, 10.5, True, color), (nb(text), 10, False, TEXT)]],
            anchor=MSO_ANCHOR.MIDDLE, name=name)


# ───────────────────────── 1 总览 ─────────────────────────
def page_overview(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    header(s, "声源定位：会议中屏与耳机摄像头的方案选择", 1,
           "会议中屏当前用两人版 CRNN（0.29 M，能同时测两人），IPDnet2-Tiny 已重训、作备选；"
           "耳机当前用双耳小网络 xs（0.22 M），GEVD-MUSIC 作对照。都只在仿真上验证过，下一步用实录验证。")
    cols = [
        ("会议中屏", BLUE, [
            ("场景", "65–86 英寸中屏、6–12 人会议室；轮流发言、有时抢话，有远端回声"),
            ("要什么", "发言人方位 + 置信度，给摄像头取景；1–5 m、±60° 内 ±5°，换人 ≤ 1 s"),
            ("阵列", "建议 6 麦横向线阵，孔径 17.5 cm（待确认；上 / 下边框待定）"),
            ("当前选用", "方案 2：两人版 CRNN 0.29 M；仿真新发言人 98.1%、抢话两人都对 86.5%；单人版实录 87%，两人版实录待做"),
            ("备选", "方案 3：IPDnet2-Tiny 0.39 M，已按我们的阵列重训；仿真 99.6% / 85.8%；依赖 Mamba 算子"),
            ("基线", "方案 1：GEVD-MUSIC，不训练，只给 1 个方向；仿真 84%、实录 70%"),
            ("要定", "先定阵列与硬件：确认 6 麦线阵，上 / 下边框、数字取景还是云台；再定算法：抢话时两人的方向都要用吗、芯片是否支持 Mamba"),
        ]),
        ("耳机摄像头（HiFocus Bud）", TEAL, [
            ("场景", "餐厅、聚会等嘈杂多人对话；演示：前方 3 人、2 m，相邻只隔 12.7°"),
            ("要什么", "选出\"谁在跟佩戴者说话\"并测方向；全在耳机上、定位约 ≤ 3 mW"),
            ("阵列", "建议每耳 2 外置麦、两耳组阵（2+1，待确认）：2 m 处 98.7%，单只耳机 4.7%"),
            ("当前选用", "方案 2：双耳小网络 xs 0.22 M，每次判决 1.3 亿次乘加；仿真只用声音 92.6%、加唇动 95.2%"),
            ("对照", "方案 1：GEVD-MUSIC，不训练；仿真只用声音 90.8%、加唇动 95.0%"),
            ("无链路", "方案 3：两耳不能互传音频时用 2+1 子阵 + 每耳网络"),
            ("要定", "先定阵列与硬件：确认每耳 2 麦，两耳能否实时互传音频；再定算法：唇动检测输出什么、何时给，能否接受换头型重训"),
        ]),
    ]
    for k, (title, col, items) in enumerate(cols):
        x = 0.4 + k * 6.35
        rect(s, x, 1.48, 6.18, 0.4, col, name=f"{title}标题条")
        textbox(s, x + 0.15, 1.48, 5.9, 0.4, [[(title, 13, True, "FFFFFF")]], anchor=MSO_ANCHOR.MIDDLE, name=f"{title}标题")
        heights = [0.6] * len(items)
        tbl = add_table(s, x, 1.88, [1.0, 5.18], heights, f"{title}要点表")
        for i, (a, b) in enumerate(items):
            fill = LIGHT if i % 2 == 0 else "FFFFFF"
            hl = a == "当前选用"
            cell_paras(tbl.cell(i, 0), [[(a, 10.5, True, col)]], fill)
            cell_paras(tbl.cell(i, 1), [[(nb(b), 10.5, hl, TEXT)]], fill)
    strip(s, 6.25, "本次要定：", "按\"阵列与硬件 → 算法\"的顺序。会议中屏 ① 阵列与硬件形态（确认 6 麦线阵；上 / 下边框、数字取景还是云台，第 2 页）② 抢话时两人的方向都要用吗 ③ 芯片是否支持 Mamba；耳机 ① 确认每耳 2 麦，两耳能否实时互传音频（第 5 页）"
          "② 唇动检测输出什么、何时给 ③ 能否接受换头型重训。定下后按最终阵列重训（第 9 页）；波束与量化在实录验证后再做。", color=NAVY, h=0.6, name="本次要定")
    footer(s, "百分比为误差 ≤ 10° 的比例：仿真为我们的仿真（会议：6 麦线阵贴墙会议室；耳机：刚性球头部模型，偏乐观），实录为公开实录集 RealMAN。"
              "选择均为【判断】，待讨论确定。")


# ───────────────────────── 2 典型架构 ─────────────────────────
ARCH = [
    ("经典：空间谱取峰", "MUSIC 1986（16103）、SRP-PHAT 2001（842）、GEVD-MUSIC 2009",
     "按阵列几何算各方向的能量或子空间谱，取峰；不训练", "无参数", "峰会合并，两人同时说约 22°（SSLR 实录）", "两项目的基线（方案 1）"),
    ("A  CRNN 端到端", "SELDnet 2018（779，被引最高；含声音分类）、DCASE 2019–2024 基线",
     "相位 / 幅度特征 → 卷积 + 双向 GRU → 方向", "0.6–0.74 M【估算】；我们 0.29 / 0.22 M", "可以（Multi-ACCDOA；我们用两个输出头）", "当前选用：会议方案 2、耳机方案 2"),
    ("B  特征 + CNN / MLP", "Chakrabarty 2019（384，纯测向最高）、He 2018（260）",
     "相位图或 GCC-PHAT → 卷积或全连接 → 方向类别 / 似然谱", "2.7–8.7 M【估算】", "可以", "借用其输入（相位差）和输出（似然谱）"),
    ("C  空间谱 + 网络", "Cross3D 2020（169）",
     "先算 SRP-PHAT 图，再用 3D 卷积回归 (x, y, z)", "0.53–1.69 M", "不能，只跟一个", "不用"),
    ("D  学直达声相位差", "SRP-DNN 2022（65）→ IPDnet 2024（34）→ IPDnet2 2025",
     "网络估每个麦对的干净相位差，方向按几何模板匹配", "Tiny 0.5 M、0.2 G FLOPs/s；我们重训的 0.39 M", "可以（最多 2 个）", "会议备选（方案 3）"),
    ("E  双耳专用", "Ma 2017（164）、BiL 2025",
     "双耳互相关、电平差 → 网络 → 方位", "BiL 0.85 M", "Ma：两人 93.7%", "耳机小网络的参照"),
]


def page_arch(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    header(s, "附录 A：学术界典型定位架构与被引次数", 10,
           "被引最高的定位网络是 SELDnet（CRNN 结构，DCASE 基线沿用），我们的两个小网络都用这一结构；近两年实录效果最好的是\"学直达声相位差\"一族，IPDnet2-Tiny 属于这一族，已重训、作会议备选。")
    rows = [[[[(a, 10, True, NAVY)]], b, c, d, e, [[(f, 9.5, True, BLUE if "当前选用" in f else TEXT)]]]
            for a, b, c, d, e, f in ARCH]
    table(s, 0.4, 1.48, [1.75, 3.05, 3.0, 1.65, 1.45, 1.63], [0.34] + [0.66] * len(ARCH),
          ["架构", "代表作（年份，被引次数）", "怎么做", "规模", "两人同时说", "我们怎么用"], rows, "典型架构表", first_bold=False)
    yb = 1.48 + 0.34 + 0.66 * len(ARCH) + 0.12
    strip(s, yb, "说明：", "各论文的阵列、房间、指标不同，数字不能直接横比；"
          "选型以在我们的阵列和数据上同口径重测为准【判断】。", color=NAVY, h=0.5, name="说明")
    footer(s, "被引次数：OpenAlex 2026-12-22 查询（数字低于 Google Scholar）。规模为论文参数量，【估算】为按论文 / 官方代码配置逐层计算。"
              "代码许可：SELDnet 原代码仅限非商用、Cross3D 为 AGPL；DCASE 2023/2024 基线、SRP-DNN、IPDnet 系列为 MIT。")


# ───────────────────────── 3 CRNN ─────────────────────────
CRNN_STEPS = [
    ("① 多麦录音", "6 路，1.5 s", "开口前 1 s + 开口后 0.5 s"),
    ("② 短时傅里叶变换", "128 频点 × 94 帧", "512 点窗，31–4000 Hz"),
    ("③ 特征", "11 通道", "5 个麦对相位差 cos、sin + 能量"),
    ("④ 卷积 × 3（C）", "32 / 64 / 64 通道", "看一帧内各麦、各频率的相位关系"),
    ("⑤ 双向 GRU（RNN）", "64 维", "把 94 帧连起来，抗混响和瞬时噪声"),
    ("⑥ 两个输出头", "91 类；91 类 + 无", "新发言人；仍在说话的上一位（每 2° 一类）"),
]


def page_crnn(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    header(s, "附录 B：CRNN 结构与各版本对照", 11,
           "卷积提取每帧内麦克风间的相位差特征，双向 GRU 整合连续帧，再输出方向；SELDnet、DCASE 基线和我们的两个小网络都是这一结构，差别在输入、输出和规模。")
    n, w, gap, y = len(CRNN_STEPS), 1.88, 0.25, 1.5
    for k, (t, a, b) in enumerate(CRNN_STEPS):
        x = 0.4 + k * (w + gap)
        col = ORANGE if k in (3, 4) else BLUE
        fill = "FDF0E6" if k in (3, 4) else "FFFFFF"
        rect(s, x, y, w, 1.25, fill, shape=MSO_SHAPE.ROUNDED_RECTANGLE, line=col, name=f"CRNN步骤{k + 1}框")
        tb = textbox(s, x + 0.05, y + 0.05, w - 0.1, 1.15,
                     [[(t, 11, True, NAVY)], [(nb(a), 10.5, True, col)], [(nb(b), 9.5, False, TEXT)]],
                     anchor=MSO_ANCHOR.MIDDLE, name=f"CRNN步骤{k + 1}")
        for p in tb.text_frame.paragraphs:
            p.alignment = PP_ALIGN.CENTER
        if k < n - 1:
            arrow(s, x + w + 0.03, y + 0.56, gap - 0.06, name=f"CRNN箭头{k + 1}")
    textbox(s, 0.4, 2.82, 12.53, 0.3, [[("上图为我们会议中屏两人版的实际参数（0.29 M 参数，每次判决 2.8 亿次乘加）；橙色为卷积（C）与循环（RNN）部分。", 10, False, MUTED)]],
            name="框图说明")
    head = ["", "SELDnet 原版（2018）", "DCASE 2023 官方基线", "我们的会议中屏两人版", "我们的耳机小网络 xs"]
    rows = [
        ["输入", "各麦幅度谱 + 相位谱（4 麦 → 8 通道）", "对数梅尔谱 + 麦对 GCC-PHAT（4 麦），或 FOA 声强", "5 个麦对相位差 + 能量（11 通道）", "6 个麦对相位差（含减背景）+ 耳间电平差 + 能量 + 开口增量（27 通道）"],
        ["卷积", "3 层 3 × 3，64 通道，沿频率池化", "3 层 3 × 3，64 通道", "3 块 3 × 3，32 / 64 / 64 通道", "3 块 3 × 3，16 / 32 / 32 通道"],
        ["循环", "2 层双向 GRU，128", "2 层双向 GRU 128 + 2 层自注意力", "1 层双向 GRU 64 + 注意力池化", "同会议中屏"],
        ["输出", "每类声音一个 (x, y, z) + 有无", "Multi-ACCDOA，每类 3 条轨迹（2024 版加距离）", "两个头：新发言人 91 类；上一位 91 类 + 无", "360° 共 72 个方位类别（5° 一档，要分前后）"],
        ["参数", "约 0.6–0.7 M【估算】", "约 0.74 M【估算】", "0.29 M", "0.22 M"],
        ["训练数据", "合成：TUT Sound Events 2018", "STARSS23 实录（4 麦四面体 / FOA）", "会议室仿真 6 万个样本", "刚性球头部模型仿真 6 万个样本，1 目标 + 0–2 干扰"],
    ]
    table(s, 0.4, 3.2, [1.15, 2.85, 2.85, 2.85, 2.83], [0.32] + [0.5] * len(rows), head, rows, "CRNN对照表")
    footer(s, "SELDnet、DCASE 基线结构取自论文原文与官方代码默认配置；参数量【估算】为按配置逐层计算。"
              "SELDnet 同时识别声音类别，我们只要方位，所以输出改为方位类别。")


# ───────────────────────── 4 会议中屏方案 ─────────────────────────
MEET_CHAINS = [
    ("方案 1　经典", "不训练 · 基线", GRAY, "6 麦横向线阵\n孔径 17.5@cm", "GEVD-MUSIC\n无参数", "1 人",
     ["仿真 84%，实录 70%", "换人、混响时易错；两人同时说偏到中间", "6 × 6 特征分解，定点化难"]),
    ("方案 2　两人版 CRNN", "已训练 · 当前选用", BLUE, "6 麦横向线阵\n孔径 17.5@cm", "两人版 CRNN\n0.29@M", "2 人",
     ["仿真新发言人 98.1%，抢话两人都对 86.5%", "实录只验证过单人版（87%）；换摆法要重训", "2.8 亿次乘加 / 次；卷积、GRU 易定点"]),
    ("方案 3　IPDnet2-Tiny", "已重训 · 备选", ORANGE, "6 麦横向线阵\n孔径 17.5@cm", "IPDnet2-Tiny\n0.39@M", "2 人",
     ["仿真新发言人 99.6%，抢话两人都对 85.8%", "实录未验证；训练时间约为方案 2 的 6 倍", "论文 0.2@G FLOPs/s；Mamba 算子待确认"]),
]


def chains(s, data, y0, cols, xs, ws, rh=0.74, gap=0.1, prefix=""):
    for x, w, c in zip(xs, ws, cols):
        tb = textbox(s, x, y0 - 0.3, w, 0.26, [[(c, 10, True, NAVY)]], anchor=MSO_ANCHOR.MIDDLE, name=prefix + "列名" + c)
        tb.text_frame.paragraphs[0].alignment = PP_ALIGN.CENTER if c != cols[-1] else PP_ALIGN.LEFT
    for k, (name, status, col, arr, doa, n, notes) in enumerate(data):
        y = y0 + k * (rh + gap)
        rect(s, 0.4, y, 1.95, rh, col, shape=MSO_SHAPE.ROUNDED_RECTANGLE, name=f"{prefix}方案{k + 1}标签")
        tb = textbox(s, 0.4, y, 1.95, rh, [[(nb(name.replace("　", " ")), 10.5, True, "FFFFFF")], [(status, 9, False, "FFFFFF")]],
                     anchor=MSO_ANCHOR.MIDDLE, name=f"{prefix}方案{k + 1}名称")
        for para in tb.text_frame.paragraphs:
            para.alignment = PP_ALIGN.CENTER
        for j, t in enumerate([arr, doa]):
            chain_box(s, xs[j], y + 0.04, ws[j], rh - 0.08, t, col, name=f"{prefix}方案{k + 1}{cols[j]}")
            arrow(s, xs[j] + ws[j] + 0.03, y + rh / 2 - 0.06, xs[j + 1] - xs[j] - ws[j] - 0.06, 0.12, name=f"{prefix}方案{k + 1}箭头{j + 1}")
        chain_box(s, xs[2], y + 0.04, ws[2], rh - 0.08, n, col, fill=LIGHT, tcolor=NAVY, name=f"{prefix}方案{k + 1}{cols[2]}")
        lab = ["效果：", "难点：", "算力："]
        textbox(s, xs[3], y, ws[3], rh, [[(lab[i], 9.5, True, col), (nb(t), 9.5, False, TEXT)] for i, t in enumerate(notes)],
                anchor=MSO_ANCHOR.MIDDLE, name=f"{prefix}方案{k + 1}效果与挑战")


def decisions(s, y, rows, name):
    heights = [0.32] + [0.42] * len(rows)
    table(s, 0.4, y, [3.0, 4.35, 2.6, 2.58], heights, ["要讨论确定的问题", "现在知道的", "是 →", "否 →"], rows, name)
    return y + sum(heights)


def page_meeting(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    header(s, "会议中屏：三个定位方案对照与要定的问题", 3,
           "三个方案阵列相同，差别在测向模型；两人版 CRNN 和 IPDnet2-Tiny 都已按我们的阵列训练，抢话时效果相当（86.5% / 85.8%）；当前用两人版 CRNN，它只用卷积和 GRU，IPDnet2-Tiny 作备选。")
    chains(s, MEET_CHAINS, 1.78, ["阵列", "定位模型", "能测几人", "效果 · 难点 · 算力"],
           [2.5, 4.15, 6.0, 7.15], [1.45, 1.6, 0.95, 5.78])
    y = decisions(s, 1.78 + 3 * 0.84 + 0.12, [
        ("① 6 麦线阵 17.5 cm 可以吗？上 / 下边框、数字取景还是云台？（见第 2 页）", "未定；上边框不补偿时 60° 方向偏 5–10°【几何】；云台对测向精度要求最高", "按最终摆法改仿真参数重训（1 块 GPU 约 39 分钟）、重测", "先用按 6 麦 17.5 cm 训练的版本，定了再训"),
        ("② 两人抢话时，两个人的方向都要用吗（都取景、都拾音）？", "方案 2、3 都能给两个方向；单人版实录 76 个错误中 55 个（72%）是抢话【实录】", "用方案 2 的两个输出", "只用第一个输出（新发言人），网络不变"),
        ("③ 芯片支持 Mamba 算子吗？", "【待确认】", "方案 3 继续作备选", "只留方案 2（只用卷积、GRU）"),
    ], "会议决策表")
    strip(s, y + 0.1, "建议【判断】：", "当前用方案 2，方案 1 作基线，方案 3 作备选。事先定的规则是新发言人、抢话两项都不低于方案 2 才替换；"
          "方案 3 新发言人高 1.5 个点、抢话低 0.7 个点，不替换。下一步用 RealMAN 实录验证两人版。")
    footer(s, "效果为误差 ≤ 10° 的比例（开口后 0.5 s 判决）：仿真为我们的 6 麦线阵贴墙会议室，实录为 RealMAN（6 麦线阵子阵，间距 3 cm）；"
              "抢话一项的统计误差约 ±2.4 个点。框图见下一页。")


def image(s, path, x, y, w, name):
    pic = s.shapes.add_picture(str(path), Inches(x), Inches(y), width=Inches(w))
    pic.name = name
    return pic


def page_meeting_fig(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    header(s, "会议中屏：当前方案与备选的框图", 4,
           "两者都从多麦 STFT 出发，都能给出两个方向：方案 2 直接输出新发言人和上一位的方向类别；方案 3 输出每个麦对的直达声相位差，再按阵列几何匹配方向。")
    for k, (f, t, col, note) in enumerate([
        ("doa_arch/arch_8.png", "方案 2（当前选用）：两人版 CRNN", BLUE, "仿真新发言人 98.1%、抢话两人都对 86.5%；0.29 M 参数；卷积、GRU 是常规算子；换阵列要重训。"),
        ("doa_arch/arch_7.png", "方案 3（备选）：IPDnet2-Tiny", ORANGE, "按我们的阵列重训后 99.6% / 85.8%；0.39 M 参数；Mamba 算子待确认。框图按论文（5 麦）画，我们改为 6 麦、5 个麦对。"),
    ]):
        x = 0.4 + k * 6.37
        rect(s, x, 1.45, 6.16, 0.36, col, name=f"框图{k + 1}标题条")
        textbox(s, x + 0.12, 1.45, 5.9, 0.36, [[(t, 12, True, "FFFFFF")]], anchor=MSO_ANCHOR.MIDDLE, name=f"框图{k + 1}标题")
        image(s, FIG / f, x, 1.88, 6.16, f"框图{k + 1}")
        textbox(s, x, 6.1, 6.16, 0.6, [[(nb(note), 10.5, False, TEXT)]], name=f"框图{k + 1}说明")
    footer(s, "方案 1 GEVD-MUSIC 的框图与参数见会议中屏技术方案附录 8；IPDnet2 框图按论文与官方代码整理（Wang 等 2025）。")


# ───────────────────────── 6 耳机方案 ─────────────────────────
EAR_CHAINS = [
    ("方案 1　经典 + 唇动", "不训练 · 对照", GRAY, "两耳 4 麦\n+ 唇动", "GEVD-MUSIC\n+ 唇动白化", "要互传\n音频",
     ["仿真只用声音 90.8%，加唇动 95.0%", "方向模板要换真实头型：失配时 ≤ 5° 从 86.5% 降到 47.5–56.5%", "约 12 MFLOPS、≤ 3 mW"]),
    ("方案 2　双耳小网络 xs", "已训练 · 当前选用", TEAL, "两耳 4 麦\n+ 唇动", "小网络 xs\n0.22@M", "要互传\n音频",
     ["仿真只用声音 92.6%，加唇动 95.2%", "只在头部仿真上验证；同类网络换头 6.2° → 33.4°【论文】", "1.3 亿次乘加 / 次；耳机 NPU 算力未公开"]),
    ("方案 3　无耳间链路", "两耳不能互传时", ORANGE, "每耳 2 麦\n副耳转发 1 路", "2+1 子阵\n经典测向", "不用\n互传",
     ["2+1 组阵 2 m 处 98.7%【仿真】", "增强要每耳提取网络 1.4–2 M，大一个数量级", "只在手机 / 笔记本级处理器实测过"]),
]


def page_earbud(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    header(s, "耳机摄像头：三个定位方案对照与要定的问题", 6,
           "两耳一起组阵是前提（单只耳机只有 4.7%）；小网络 xs 只用声音高于经典方法（92.6% 对 90.8%），加唇动后持平（95.2% 对 95.0%），当前选用，但连续对话里还不如经典方法；两耳能否互传音频决定走方案 1 / 2 还是方案 3。")
    chains(s, EAR_CHAINS, 1.78, ["阵列", "定位模型", "耳间链路", "效果 · 难点 · 算力"],
           [2.5, 4.15, 6.0, 7.15], [1.45, 1.6, 0.95, 5.78], prefix="耳机")
    y = decisions(s, 1.78 + 3 * 0.84 + 0.12, [
        ("① 每耳 2 麦可以吗？两耳能实时互传音频吗（同步 ≤ 50 µs）？（见第 5 页）", "【待确认】；链路晚 16 ms，两耳 MVDR 增强就降到单耳水平【仿真】", "方案 1 或 2", "方案 3"),
        ("② 唇动检测输出什么、何时给？", "现在用模拟唇动；人脸方位误差要 ≤ 2°，到 10° 就没有帮助；有脸朝向时\"跟谁\"约 72% → 89%【仿真】", "接真实唇动，重测融合", "先用模拟唇动"),
        ("③ 能接受换头型、换佩戴要重训吗？", "经典方法换方向模板即可；网络要用对应头型的数据重训", "定位用小网络 xs（方案 2）", "定位用 GEVD-MUSIC（方案 1）"),
    ], "耳机决策表")
    strip(s, y + 0.1, "建议【判断】：", "继续改进小网络 xs（连续对话数据、缩短等待），效果演示先用方案 1；再用 LOCATA 助听器公开实录离线验证，接有线双耳麦做实时演示；"
          "耳间链路确认后再定走方案 1 / 2 还是方案 3。", color=TEAL)
    footer(s, "百分比为误差 ≤ 10° 的比例，4 个测试场景平均；仿真用刚性球头部模型、一次一人开口、唇动按假设模拟，绝对数字偏乐观。")


def page_earbud_fig(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    header(s, "耳机摄像头：两个方法的框图与结果", 7,
           "小网络 xs 沿用会议中屏 CRNN 的骨架，输入借用 GEVD-MUSIC\"减掉开口前背景\"的思路；单次开口时四个场景都不低于 GEVD-MUSIC，放进 60 s 连续对话还不如它，要继续改。")
    rect(s, 0.4, 1.45, 6.6, 0.36, GRAY, name="耳机框图1标题条")
    textbox(s, 0.52, 1.45, 6.4, 0.36, [[("方案 1（对照）：GEVD-MUSIC + 唇动", 12, True, "FFFFFF")]], anchor=MSO_ANCHOR.MIDDLE, name="耳机框图1标题")
    image(s, FIG / "earbud_arch/eb_3.png", 0.4, 1.86, 6.6, "耳机框图1")
    rect(s, 7.2, 1.45, 5.73, 0.36, TEAL, name="耳机框图2标题条")
    textbox(s, 7.32, 1.45, 5.5, 0.36, [[("方案 2（当前选用）：双耳小网络 xs", 12, True, "FFFFFF")]], anchor=MSO_ANCHOR.MIDDLE, name="耳机框图2标题")
    steps = [("两耳 4 麦", "16 kHz，开口前、后各 0.5 s"), ("特征 27 通道", "相位差（含减背景）、电平差、能量、开口增量"), ("卷积 × 3", "16 / 32 / 32 通道"),
             ("双向 GRU", "把 61 帧连起来"), ("72 类方向", "360°，5° 一档"), ("+ 唇动融合", "人脸方位、唇动分数")]
    for k, (a, b) in enumerate(steps):
        r, c = divmod(k, 3)
        c = c if r == 0 else 2 - c  # 第二行从右往左，接着上一行
        x, y = 7.2 + c * 1.95, 1.95 + r * 1.2
        col = ORANGE if k in (2, 3) else TEAL
        rect(s, x, y, 1.75, 0.95, "FDF0E6" if k in (2, 3) else "FFFFFF", shape=MSO_SHAPE.ROUNDED_RECTANGLE, line=col, name=f"双耳步骤{k + 1}框")
        tb = textbox(s, x + 0.04, y, 1.67, 0.95, [[(a, 10.5, True, NAVY)], [(nb(b), 9, False, TEXT)]], anchor=MSO_ANCHOR.MIDDLE, name=f"双耳步骤{k + 1}")
        for p in tb.text_frame.paragraphs:
            p.alignment = PP_ALIGN.CENTER
        if r == 0 and c < 2:
            arrow(s, x + 1.77, y + 0.41, 0.16, name=f"双耳箭头{k + 1}")
        if r == 1 and c > 0:
            a = arrow(s, x - 0.18, y + 0.41, 0.16, name=f"双耳箭头{k + 1}")
            a.rotation = 180
    arrow(s, 7.2 + 2 * 1.95 + 0.8, 1.95 + 0.97, 0.16, 0.2, name="双耳换行箭头", down=True)
    textbox(s, 0.4, 4.7, 6.6, 0.28, [[("只用声音：误差 ≤ 10° 的比例（%）【仿真】", 10.5, True, NAVY)]], name="结果图标题")
    cd = CategoryChartData()
    cd.categories = ["S1 无干扰", "S2 干扰低 6 dB", "S3 强混响、嘈杂", "S4 干扰一样响", "平均"]
    cd.add_series("GEVD-MUSIC", (100, 93.6, 90.0, 79.6, 90.8))
    cd.add_series("小网络 xs", (100, 94.5, 92.5, 83.2, 92.6))
    gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.4), Inches(4.95), Inches(6.6), Inches(2.1), cd)
    gf.name = "分场景结果图"
    ch = gf.chart
    ch.font.size, ch.font.name = Pt(9), "Microsoft YaHei"
    ch.has_title = False
    ch.has_legend = True
    ch.legend.position, ch.legend.include_in_layout = XL_LEGEND_POSITION.TOP, False
    va = ch.value_axis
    va.minimum_scale, va.maximum_scale, va.major_unit = 0, 110, 50
    va.visible, va.has_major_gridlines = False, False
    ch.category_axis.format.line.color.rgb = rgb("C9CFD6")
    plot = ch.plots[0]
    plot.gap_width, plot.overlap = 60, -5
    for ser, col in zip(plot.series, (GRAY, TEAL)):
        ser.format.fill.solid()
        ser.format.fill.fore_color.rgb = rgb(col)
        dl = ser.data_labels
        dl.show_value, dl.position, dl.number_format, dl.number_format_is_linked = True, XL_LABEL_POSITION.OUTSIDE_END, "0.0", False
        dl.font.size, dl.font.name = Pt(9), "Microsoft YaHei"
    rows = [
        ["平均结果", "只用声音 92.6%，高于 GEVD-MUSIC 的 90.8%；加唇动 95.2% 对 95.0%，持平"],
        ["连续对话", "60 s 三人轮流说话，方位正确的时间：不用摄像头 67% 对 70%，开摄像头 76% 对 87%，还不如 GEVD-MUSIC"],
        ["什么起作用", "输入加\"减背景相位差\"，S4 从 53.5% 升到 78%；数据 1 万 → 6 万，只用声音 89.5% → 92.6%"],
        ["还没做", "用连续对话数据重训、缩短 0.5 s 等待；接真实唇动；用 LOCATA 助听器公开实录验证"],
    ]
    table(s, 7.2, 4.72, [1.05, 4.68], [0.32, 0.45, 0.6, 0.48, 0.48], ["项目", "小网络 xs【仿真】"], rows, "双耳小网络结果表")
    footer(s, "每个场景 500 个样本，两种方法用同一批样本；小网络为两个随机种子平均。刚性球头部模型，唇动为模拟（人脸方位误差 2°、检测率 95%、嘴动判错 10%）。")


# ───────────────────────── 8 步骤 ─────────────────────────
STEPS = [
    ("1 数据与训练", "已完成", ["会议：6,000 间仿真会议室、6 万个样本，训两人版 CRNN 和 IPDnet2-Tiny", "耳机：头部模型仿真 6 万个样本，训小网络 xs"], "模型 + 训练记录"),
    ("2 仿真对比", "已完成", ["会议：98.1%、抢话 86.5%，选两人版 CRNN", "耳机：只用声音 92.6%、加唇动 95.2%，选 xs"], "对照表，初步选定"),
    ("3 实录验证", "下一步", ["会议：用 RealMAN 6 麦线阵子阵微调、测试两人版", "耳机：LOCATA 助听器公开实录；接真实唇动"], "实录对照表"),
    ("4 按硬件重训", "前提定后", ["阵列、边框、耳间链路定下后，改仿真参数重新生成数据、重训", "会议网络 1 块 GPU 约 39 分钟"], "最终阵列的模型"),
    ("5 压缩与波束", "", ["从 1–2 M 开发版蒸馏、剪枝，8 比特量化", "接波束：会议预设波束，耳机两耳 MVDR"], "端侧版本"),
]


def page_steps(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    header(s, "进展与下一步", 9,
           "数据、训练和仿真对比已完成，两个项目各初步选定一个端侧小网络；接下来先用公开实录验证，6 个前提定下后按最终阵列重训，再做压缩和波束。")
    w, gap, y = 2.33, 0.22, 1.55
    for k, (t, when, items, out) in enumerate(STEPS):
        x = 0.4 + k * (w + gap)
        col = NAVY if when == "已完成" else ORANGE if when == "下一步" else GRAY
        rect(s, x, y, w, 0.55, col, shape=MSO_SHAPE.ROUNDED_RECTANGLE, name=f"步骤{k + 1}标题框")
        textbox(s, x, y, w, 0.55, [[(t, 13, True, "FFFFFF"), ((f"  {when}" if when else ""), 10, False, "FFFFFF")]],
                anchor=MSO_ANCHOR.MIDDLE, name=f"步骤{k + 1}标题").text_frame.paragraphs[0].alignment = PP_ALIGN.CENTER
        rect(s, x, y + 0.6, w, 2.15, "FFFFFF", line="C9CFD6", name=f"步骤{k + 1}内容框")
        bullets(s, x + 0.1, y + 0.7, w - 0.18, 2.0, [nb(i) for i in items], size=11.5, name=f"步骤{k + 1}内容")
        rect(s, x, y + 2.8, w, 0.6, LIGHT, name=f"步骤{k + 1}产出底")
        textbox(s, x + 0.08, y + 2.8, w - 0.16, 0.6, [[("产出：", 10, True, NAVY), (nb(out), 10, False, TEXT)]],
                anchor=MSO_ANCHOR.MIDDLE, name=f"步骤{k + 1}产出")
        if k < len(STEPS) - 1:
            arrow(s, x + w + 0.02, y + 0.21, gap - 0.04, name=f"步骤箭头{k + 1}")
    rows = [
        ["会议中屏", "① 6 麦线阵可以吗？上 / 下边框、数字取景还是云台？　② 抢话时两个人的方向都要用吗？　③ 芯片支持 Mamba 算子吗？"],
        ["耳机摄像头", "① 每耳 2 麦可以吗？两耳能实时互传音频吗？　② 唇动检测输出什么、何时给？　③ 能接受换头型要重训吗？"],
    ]
    table(s, 0.4, 5.35, [2.3, 10.23], [0.32, 0.45, 0.45], ["前提条件", "问题（硬件对比见第 2、5 页；不同答案对应的方案见第 3、6 页）"], rows, "问题汇总表", size=10.5)
    footer(s, "实录验证用公开数据，不用等前提条件。标题颜色：深蓝为已完成，橙色为下一步，灰色为之后。")


# ───────────────────────── 链接 ─────────────────────────
ARX, GH = "https://arxiv.org/abs/", "https://github.com/"
URL = {
    "SELDnet": ARX + "1807.00129", "Chakrabarty": ARX + "1807.11722", "Chakrabarty 2017": ARX + "1705.00919", "SSLR": ARX + "1711.11565",
    "GEVD-MUSIC": "https://doi.org/10.1109/IROS.2009.5354419", "SRP-DNN": ARX + "2202.07859", "IPDnet": ARX + "2405.07021",
    "IPDnet2": ARX + "2509.21900", "RealMAN": ARX + "2406.19959", "BiL": ARX + "2507.20027",
    "Ma": "https://doi.org/10.1109/TASLP.2017.2750760", "LOCATA": ARX + "1909.01008", "LOCATA 数据": "https://doi.org/10.5281/zenodo.3630471",
    "Duda": "https://doi.org/10.1121/1.423886", "LibriSpeech": "https://www.openslr.org/12", "pyroomacoustics": GH + "LCAV/pyroomacoustics",
    "FN-SSL": GH + "Audio-WestlakeU/FN-SSL", "SRP-DNN 代码": GH + "BingYang-20/SRP-DNN", "BiL 代码": GH + "VikasTokala/BiL",
    "seld-net": GH + "sharathadavanne/seld-net", "PyTorch": "https://pytorch.org",
}


def rich(text, size, color=TEXT):
    """**加粗** 与 [文字](URL 的键) → 文本段；带链接的段在 add_links 里加超链接。"""
    out = []
    for part in re.split(r"(\*\*.+?\*\*|\[[^\]]+\]\([^)]+\))", text):
        if part.startswith("**"):
            out.append((part[2:-2], size, True, NAVY))
        elif part.startswith("["):
            out.append((part, size, False, BLUE))
        elif part:
            out.append((part, size, False, color))
    return [out]


def add_links(tbl):
    for row in tbl.rows:
        for c in row.cells:
            for p in c.text_frame.paragraphs:
                for run in p.runs:
                    m = re.fullmatch(r"\[([^\]]+)\]\(([^)]+)\)", run.text)
                    if m:
                        run.text = m[1]
                        run.hyperlink.address = URL[m[2]]


# ───────────────────────── 8 训练数据、代码、参考论文 ─────────────────────────
SOURCES = [
    ("训练集",
     "**自己仿真 6 万个样本**：6,000 间会议室，换人 / 抢话 / 远端扬声器 / 空调 = 35 / 25 / 20 / 20%",
     "**自己仿真 6 万个样本**：刚性球头部模型，1 个目标 + 0–2 个干扰说话人，RT60 0.2–0.9 s"),
    ("人声",
     "公开语音库 [LibriSpeech](LibriSpeech) 的 dev-clean，40 人",
     "同左"),
    ("验证与测试",
     "验证 1,000 个（test-clean 另外 40 人）；测试 800 个，房间没见过，人声为中 / 英文合成语音",
     "验证 1,000 个（test-clean 前 20 人）；测试 4 个场景 × 500 个（test-clean 后 20 人）"),
    ("真实录音",
     "公开数据集 [RealMAN](RealMAN)（真实房间，音箱播放人声）：单人版用 3 个房间微调、另 5 个房间 600 个样本测试；**两人版还没测**",
     "**还没有**；下一步用公开数据集 [LOCATA](LOCATA 数据) 的助听器录音"),
    ("训练设置",
     "PyTorch；AdamW，学习率 1e-3，批量 64，30 轮；1 块 GPU 约 39 分钟",
     "PyTorch；AdamW，学习率 1e-3，批量 64，20 轮"),
    ("代码",
     "**自研**：网络、数据仿真、判决规则。**开源**：[pyroomacoustics](pyroomacoustics) 算房间混响；备选的 IPDnet2 按官方代码 [FN-SSL](FN-SSL) 重写（都是 MIT 许可）",
     "**自研**：网络、头部与混响仿真、GEVD-MUSIC、唇动融合；没有用外部模型代码"),
    ("参考论文",
     "网络结构：[SELDnet 2019](SELDnet)；相位差输入：[Chakrabarty 2017](Chakrabarty 2017)；备选：[IPDnet2 2025](IPDnet2)",
     "网络结构：[SELDnet 2019](SELDnet)；头部模型：[Duda、Martens 1998](Duda)；减背景：[GEVD-MUSIC 2009](GEVD-MUSIC)"),
]


def page_sources(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    header(s, "两个小网络怎么训的：训练集、代码、参考论文", 8,
           "训练数据都是自己仿真的，人声取自公开语音库 LibriSpeech；网络结构参考 SELDnet、代码自研，只有会议的房间混响用开源库计算。真实录音目前只测过会议单人版。")
    heights = [0.4] + [0.62, 0.45, 0.62, 0.68, 0.62, 0.9, 0.68]
    tbl = add_table(s, 0.4, 1.52, [1.25, 5.64, 5.64], heights, "训练来源表")
    for j, (c, col) in enumerate((("", NAVY), ("会议中屏：两人版 CRNN（0.29 M）", BLUE), ("耳机：双耳小网络 xs（0.22 M）", TEAL))):
        cell_paras(tbl.cell(0, j), [[(c, 12, True, "FFFFFF")]], col)
    for i, (k, a, b) in enumerate(SOURCES, 1):
        fill = LIGHT if i % 2 else "FFFFFF"
        cell_paras(tbl.cell(i, 0), [[(k, 11, True, NAVY)]], fill)
        cell_paras(tbl.cell(i, 1), rich(a, 11), fill)
        cell_paras(tbl.cell(i, 2), rich(b, 11), fill)
    add_links(tbl)
    footer(s, "带下划线的可以点开。会议网络的逐层结构与训练流程见附录 C，IPDnet2 的重训做法见附录 D，全部论文、代码许可与数据集见附录 E。")


# ───────────────────────── 附录 E：论文、代码、数据 ─────────────────────────
PAPERS = [  # 前 9 行为实际用到的，后 4 行只作参照
    ["[SELDnet](SELDnet)（Adavanne 等，JSTSP 2019）", "779", "**用到**：两个小网络的 CRNN 结构", "[原代码](seld-net)仅限非商用，DCASE 基线 MIT；只借结构，没有用代码和权重", "TUT 2018（合成）；STARSS23（实录）"],
    ["Chakrabarty、Habets（[WASPAA 2017](Chakrabarty 2017) / [JSTSP 2019](Chakrabarty)）", "384", "**用到**：相位差输入的思路", "未公开；只借思路", "仿真噪声 × 仿真房间"],
    ["[IPDnet](IPDnet) / [IPDnet2](IPDnet2)（Wang 等 2024 / 2025）", "34", "**用到**：会议备选（方案 3）", "[FN-SSL](FN-SSL)，MIT，含 Small 预训练；直接用只有 13–29%，已按我们的阵列重训", "RealMAN 实录"],
    ["[GEVD-MUSIC](GEVD-MUSIC)（Nakamura 等，IROS 2009）", "113", "**用到**：两项目基线（方案 1）", "我们已实现；换阵列只改坐标，可直接用", "不需要训练"],
    ["[头部模型](Duda)（Duda、Martens，JASA 1998）", "472", "**用到**：耳机训练数据的仿真", "按论文公式自己实现", "—"],
    ["[pyroomacoustics](pyroomacoustics)（Scheibler 等，ICASSP 2018）", "906", "**用到**：会议训练数据的房间混响", "MIT；直接调用", "—"],
    ["[LibriSpeech](LibriSpeech)（Panayotov 等，ICASSP 2015）", "10155", "**用到**：两项目训练、验证的人声", "CC BY 4.0；可直接用", "英文朗读；训练用 dev-clean 40 人"],
    ["[RealMAN](RealMAN)（Yang 等，NeurIPS 2024）", "48", "**用到**：会议实录微调与测试（单人版）", "CC BY 4.0；可直接用（取 6 麦线阵子阵，3 cm）", "音箱播放人声，32 麦平面阵列，83.7 h、32 个场景"],
    ["[LOCATA](LOCATA)（TASLP 2020）", "237", "**下一步用**：耳机实录测试（助听器）", "[数据公开](LOCATA 数据)；可直接用作耳机离线测试", "机器人头、DICIT、Eigenmike、助听器实录"],
    ["[SSLR](SSLR)（He 等，ICRA 2018）", "260", "参照：似然谱输出；实录两人对比经典", "数据集公开；机器人 4 麦", "SSLR 机器人 4 麦实录"],
    ["[SRP-DNN](SRP-DNN)（Yang 等，ICASSP 2022）", "65", "参照：两人测向（算力为 IPDnet2-Tiny 的 11–38 倍）", "[代码](SRP-DNN 代码) MIT；没有重训", "LibriSpeech + 仿真；LOCATA"],
    ["[BiL](BiL)（Tokala 等 2025）", "—", "参照：耳机双耳网络", "[代码公开](BiL 代码)；2 麦、只测单人", "双耳冲激响应 + VCTK 合成"],
    ["[Ma、May、Brown](Ma)（TASLP 2017）", "164", "参照：双耳网络与前后混淆", "未公开；只借思路", "4 个真实房间双耳冲激响应"],
]


# ───────────────────────── 附录 C 我们的小网络：逐层结构与训练流程 ─────────────────────────
LAYERS = [
    ["输入特征", "PHAT 相位差 cos、sin（5 个麦对）+ 参考麦对数能量", "11 × 128 × 94", "—", "—"],
    ["卷积块 1", "3 × 3 卷积 32 + BN + ReLU，频率池化 ÷2", "32 × 64 × 94", "3,264", "3,812 万"],
    ["卷积块 2", "3 × 3 卷积 64 + BN + ReLU，频率池化 ÷2", "64 × 32 × 94", "18,624", "1.109 亿"],
    ["卷积块 3", "3 × 3 卷积 64 + BN + ReLU，频率池化 ÷2", "64 × 16 × 94", "37,056", "1.109 亿"],
    ["每帧映射", "每帧 64 × 16 = 1024 维 → 128 维，ReLU", "94 帧 × 128", "131,200", "1,232 万"],
    ["双向 GRU", "隐藏 64 × 2 个方向，把 94 帧串起来", "94 帧 × 128", "74,496", "693 万"],
    ["注意力池化 × 2", "两个输出头各一个：给每帧一个权重，加权平均成 1 个向量", "128 × 2", "258", "2.4 万"],
    ["输出头 1", "新发言人：91 个方位类别（−90°…90°，2° 一档）", "91", "11,739", "1.2 万"],
    ["输出头 2", "仍在说话的上一位：91 个方位类别 + \"没有第二个人\"", "92", "11,868", "1.2 万"],
    [[[("合计", 9.5, True, NAVY)]], "", "", [[("288,505", 9.5, True, TEXT)]], [[("2.79 亿", 9.5, True, TEXT)]]],
]
TRAIN_FLOW = [
    ("① 数据", "仿真 6,000 间会议室 × 10 = 6 万个样本；6 麦线阵 17.5 cm 贴前墙；RT60 0.2–0.8 s；换人 / 抢话 / 远端扬声器 / 空调 35 / 25 / 20 / 20%；人声 LibriSpeech 40 人"),
    ("② 切片", "每个样本 1.5 s：新发言人开口前 1.0 s + 开口后 0.5 s；标签 = 新发言人方位 + 上一位方位（或\"无\"）"),
    ("③ 标签与损失", "高斯软标签（σ = 4°），两个头的交叉熵，头 2 权重 0.5；推断取峰值 + 抛物线插值，头 2 的报出门限在验证集上选"),
    ("④ 训练", "AdamW，学习率 1e-3、OneCycle，批量 64，30 轮；1 块 GPU 约 39 分钟；验证集（另 100 间房、另 40 人）挑模型"),
    ("⑤ 测试", "没见过的仿真房间 800 个：新发言人 98.1%（GEVD-MUSIC 84%）；抢话两人都对 86.5%，误报第二个人 1.1%"),
    ("⑥ 实录", "单人版按 RealMAN 6 麦 3 cm 子阵重训，再用 3 个房间实录 4,500 个样本微调；另 5 个房间 600 个：81% → 87%。两人版待做"),
]


def page_crnn_detail(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    header(s, "附录 C：我们的两人版 CRNN——逐层结构与训练流程", 12,
           "0.29 M 参数里近一半在\"每帧映射\"层，2.79 亿次乘加里 93% 在三个卷积块；1 块 GPU 约 39 分钟训完；抢话两人都对 86.5%，开发版（1.10 M、2.16 M）约 89%。")
    textbox(s, 0.4, 1.42, 6.9, 0.3, [[("逐层结构（输入 1.5 s，94 帧）", 11, True, NAVY)]], name="结构标题")
    table(s, 0.4, 1.74, [1.05, 3.05, 1.2, 0.8, 0.85], [0.32] + [0.47] * (len(LAYERS) - 1) + [0.32],
          ["层", "做什么", "输出尺寸", "参数", "乘加 / 次"], LAYERS, "逐层表", size=9)
    textbox(s, 7.55, 1.42, 5.4, 0.3, [[("训练流程", 11, True, NAVY)]], name="流程标题")
    y = 1.74
    for k, (a, b) in enumerate(TRAIN_FLOW):
        h = 0.78
        col = ORANGE if k == 5 else BLUE
        rect(s, 7.55, y, 1.2, h - 0.08, col, shape=MSO_SHAPE.ROUNDED_RECTANGLE, name=f"流程{k + 1}标签底")
        tb = textbox(s, 7.55, y, 1.2, h - 0.08, [[(a, 10, True, "FFFFFF")]], anchor=MSO_ANCHOR.MIDDLE, name=f"流程{k + 1}标签")
        tb.text_frame.paragraphs[0].alignment = PP_ALIGN.CENTER
        textbox(s, 8.82, y, 4.11, h - 0.08, [[(nb(b), 9, False, TEXT)]], anchor=MSO_ANCHOR.MIDDLE, name=f"流程{k + 1}")
        y += h
    footer(s, "参数与乘加按网络配置逐层计算（BN 参数计入卷积块）；结果为【仿真】【实录】，误差 ≤ 10° 的比例，开口后 0.5 s 判决。"
              "耳机小网络 xs 沿用骨架：27 通道输入、220–7190 Hz、开口前后各 0.5 s，通道减半，输出 360° 共 72 类，0.22 M 参数、每次判决 1.3 亿次乘加。")


# ───────────────────────── 附录 D IPDnet2-Tiny 怎么按我们的阵列重训 ─────────────────────────
RETRAIN = [
    ["代码", "按论文和官方开源代码（MIT）重写，Mamba 层改用普通 PyTorch 算子", "装入官方预训练模型核对，输出一致"],
    ["阵列", "5 麦圆阵 → 6 麦横向线阵 17.5 cm：输出的麦对与方向模板按线阵几何重算", "完成；实测 0.39 M（论文 0.5 M，差异原因待确认）"],
    ["训练数据", "与两人版 CRNN 同一批：6,000 间仿真会议室、6 万个样本；标签为每个声源的直达声相位差（论文做法）", "从零训练 30 轮，1 块 GPU 约 3.7 小时"],
    ["谁是新发言人", "开口后出现、开口前没有的方向是新发言人；另一条轨迹有声源就是仍在说话的上一位", "门限只在验证集上选"],
    ["对比", "同一仿真测试集 800 个，新发言人 / 抢话两人都对，与两人版 CRNN 比", "99.6% / 85.8% 对 98.1% / 86.5%，不满足替换规则"],
    ["放大与实录", "放大到 Small（1.26 M）看上限；按 RealMAN 线阵子阵重训、微调", "Small 99.8% / 90.5%；实录待做"],
]


def page_ipdnet_retrain(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    header(s, "附录 D：IPDnet2-Tiny 按我们的阵列重训的做法与结果", 13,
           "网络结构不改，改阵列几何、训练数据和 Mamba 层的实现；重训后新发言人 99.6%、抢话两人都对 85.8%，抢话与两人版 CRNN 相当，保留作备选。")
    image(s, FIG / "doa_arch" / "arch_7.png", 0.4, 1.5, 5.3, "IPDnet2框图")
    textbox(s, 0.4, 5.55, 5.3, 1.3, [
        [("已知【论文】", 10, True, NAVY), (nb("：Tiny 0.5 M 参数、0.2 G FLOPs/s；RealMAN 两声源 1.6°，漏检 17.4%（5 麦圆阵）。"), 9.5, False, TEXT)],
        [("我们测过【仿真】", 10, True, NAVY), (nb("：预训练 Small 版直接用在贴墙会议室只有 13–29%；Tiny 按我们的阵列重训后 99.6%。"), 9.5, False, TEXT)],
        [("未知", 10, True, ORANGE), (nb("：实录上的效果、8 比特后掉点、芯片是否支持 Mamba。"), 9.5, False, TEXT)],
    ], name="已知未知")
    table(s, 5.95, 1.5, [1.05, 3.85, 2.08], [0.32] + [0.72] * len(RETRAIN), ["步骤", "怎么做", "结果"], RETRAIN, "重训表", size=9)
    footer(s, "框图按论文与官方代码整理（Wang 等 2025）。直达声相位差：没有混响和噪声时一对麦之间应有的相位差，方向再按阵列几何模板匹配得到，所以换阵列只需重算模板、重训。")


def page_papers(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    header(s, "附录 E：代表性论文、代码与数据集", 14,
           "公开的定位模型都不能直接用在我们的阵列上，要按我们的阵列重训；直接用的是语音库 LibriSpeech、混响工具 pyroomacoustics 和实录数据集 RealMAN（会议）、LOCATA（耳机，下一步）。")
    rows = [[rich(c, 9.5) for c in row] for row in PAPERS]
    tbl = table(s, 0.4, 1.42, [3.2, 0.6, 2.85, 3.45, 2.43], [0.32] + [0.4] * len(PAPERS),
                ["论文 / 工具 / 数据集", "被引", "在我们方案里的作用", "代码与许可 · 能否直接用", "数据"], rows, "论文表", first_bold=False)
    add_links(tbl)
    footer(s, "带下划线的可以点开。被引次数：OpenAlex 2026-12-22 至 12-27 查询；\"—\"为未统计。各方法的框图、训练与测试数据见两份技术方案文档的第 8 节与附录 8。")


# ───────────────────────── 2 会议中屏硬件形态 ─────────────────────────
MOUNTS = [
    ["① 麦克风 + 摄像头同一模组，装上边框", "不补偿 82%【仿真】；人在 60°、1.5 m 时仰角使测向偏 5.1°（65 英寸）/ 9.6°（86 英寸）【几何】，用人脸仰角补偿",
     "离下边框扬声器约 0.95 m，回声比下边框弱 7–9 dB【几何】", "与多数竞品一致；一处开孔", "扬声器在下边框时（华为 Board 3 Pro 即如此）"],
    ["② 同一模组，装下边框", "95%【仿真】；同条件只偏 1.9°【几何】，测向最准",
     "离扬声器约 0.3–0.4 m，回声强 7–9 dB；现有仿真未计入，需补", "Logitech Rally Board 65 支持摄像头装屏幕下方", "扬声器不在下边框时"],
    ["③ 麦克风下边框、摄像头上边框", "95%【仿真】，同 ②", "同 ②", "两处开孔", "扬声器不在下边框、可接受两处开孔"],
]
CAMS = [
    ["固定广角 + 数字取景", "测向给方位，在广角画面里找该方位的人脸，裁出放大", "只需选对人：2 m 处相邻两人约隔 17°，±8° 左右即可【判断】",
     "已查 23 款中屏全是这种；微软 4 麦线阵 + 100° 广角选对发言人 98.3%【论文】"],
    ["广角 + 外配云台", "广角找人，云台拍特写，转到位后靠人脸修正", "只需选对人；12× 时视场约 9.5°，转 80° 约 0.7–1.0 s【估算】",
     "Yealink MB-12X Pro（12× 光学、±100°）等选配外接摄像头"],
    ["只用机械云台", "测向直接决定镜头转到哪", "最高：测向误差直接变成取景偏差，按 ±5° 的目标要求", "已查中屏没有这样做的；云台只见于视频条和选配外接摄像头"],
]


def page_hardware(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    header(s, "会议中屏：先定阵列与硬件形态——几麦、装哪边、摄像头配置", 2,
           "阵列建议 6 麦横向线阵 17.5 cm（调研结论，请确认）。装哪边由扬声器位置定：扬声器在下边框时，麦克风随摄像头装上边框、用人脸仰角补偿；否则装下边框，测向最准。摄像头按竞品做法用固定广角 + 数字取景，对测向要求最低；只用云台时要求最高。")
    table(s, 0.4, 1.48, [2.75, 3.55, 2.6, 1.95, 1.68], [0.34] + [0.58] * len(MOUNTS),
          ["装法", "测向", "回声", "其他", "什么时候选"], MOUNTS, "装法对比表", size=9.5)
    table(s, 0.4, 3.82, [2.0, 3.35, 3.6, 3.58], [0.34] + [0.55] * len(CAMS),
          ["摄像头配置", "怎么跟人", "对测向精度的要求", "竞品与依据"], CAMS, "摄像头配置对比表", size=9.5)
    strip(s, 6.0, "阵列建议（请确认）：", "6 麦横向线阵、孔径 17.5 cm、间距 3.5 cm。依据：两人同时说时线阵比环形误差小约 5°【论文】；6 麦误转每分钟 3.1 次、4 麦 5.3 次【仿真】；"
          "孔径 10.5 → 17.5 cm 测向 70% → 88%【仿真】。已按此训练；装哪边定了只改仿真参数重训（1 块 GPU 约 39 分钟），代码不变。",
          h=0.68, name="阵列建议")
    footer(s, "测向百分比为误差 ≤ 10° 的比例（我们的 6 麦线阵会议室仿真）；仰角偏差按 sin(测得角) = sin(方位) · cos(仰角) 计算。详见会议中屏技术方案第 4 节、附录 3、附录 4。")


# ───────────────────────── 5 耳机硬件 ─────────────────────────
EAR_ARRAYS = [
    ["单只耳机 2 麦", "4.7%", "两麦只隔 1.2–1.5 cm，只能分前后", "不选"],
    ["两耳各 1 麦（1+1）", "60.7%；加摄像头 1–2 m 达 94–98%", "能分左右，前后镜像会错", "麦克风不够时的退路"],
    ["两耳各 2 麦（2+1：主耳 2 路 + 副耳转发 1 路）", "98.7%", "左右、前后都能分；两耳采样要同步 ≤ 50 µs（同步误差 0 / 50 / 100 µs：63 / 60 / 8%，混响条件）", "建议【设计】"],
]
EAR_LINKS = [
    ["双向低时延，几 ms 级（助听器类）", "2+1 组阵", "两耳 MVDR 3.5 / 5.0 dB【仿真】，或双耳小网络", "Signia e2e 2 ms；NXP 近场磁感应 6.5 ms、3.5 mW【厂商】", "方案 1 / 2"],
    ["单向转发 1 路，几十 ms 级（蓝牙 15–40 ms、星闪约 20 ms）", "2+1 组阵（定位可容忍几十 ms）", "两耳 MVDR 不行：晚 16 ms 降到 2.2–3.6 dB【仿真】；改每耳提取网络 1.4–2 M", "普通 TWS 走蓝牙", "方案 3"],
    ["完全不传", "每耳 2 麦只能分前后，方位靠摄像头", "每耳提取网络", "—", "不建议【判断】"],
]


def page_earbud_hw(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    header(s, "耳机摄像头：先定硬件——两耳组阵与耳间链路", 5,
           "阵列建议两耳各 2 麦组阵（2+1），2 m 处 98.7%，请确认样机能否每耳 2 个外置麦；另一项要定的是两耳之间的链路：有几 ms 级双向音频链路才能做两耳增强（方案 1 / 2），只有蓝牙级链路时走方案 3。")
    table(s, 0.4, 1.48, [3.3, 2.6, 4.9, 1.73], [0.34] + [0.5] * len(EAR_ARRAYS),
          ["阵列（2 m、嘈杂，≤ 10° 的比例）", "测向", "特点", "结论"], EAR_ARRAYS, "耳机阵列对比表", size=9.5)
    table(s, 0.4, 3.55, [2.75, 2.2, 3.3, 2.9, 1.38], [0.34] + [0.58] * len(EAR_LINKS),
          ["耳间链路", "定位", "增强", "量产先例", "对应方案"], EAR_LINKS, "耳间链路对比表", size=9.5)
    strip(s, 5.95, "要定【待确认】：", "样机每耳能否放 2 个外置麦；耳机芯片有没有几 ms 级双向两耳音频链路、两耳采样能否同步 ≤ 50 µs。有 → 方案 1 / 2；只有蓝牙级 → 方案 3。"
          "每个方向只需传 1 路原始麦信号，64–256 kbps。", color=TEAL, h=0.6, name="耳机要定")
    footer(s, "测向百分比为我们的仿真（刚性球头部模型，偏乐观）；每耳 2 外置麦沿头的前后方向、间距 1.2–1.5 cm。详见耳机技术方案第 4 节、附录 4.3、附录 6。")


def main():
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    for f in (page_overview, page_hardware, page_meeting, page_meeting_fig, page_earbud_hw, page_earbud, page_earbud_fig, page_sources, page_steps,
              page_arch, page_crnn, page_crnn_detail, page_ipdnet_retrain, page_papers):
        f(prs)
    prs.core_properties.title = "声源定位方案讨论：会议中屏与耳机摄像头"
    prs.core_properties.author = ""
    prs.core_properties.language = "zh-CN"
    prs.save(str(OUT))
    print(OUT)


if __name__ == "__main__":
    main()
