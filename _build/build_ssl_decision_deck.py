"""声源定位方案讨论 PPT：会议中屏 + 耳机摄像头（只讲定位模型；波束、量化待定位定后再看）。

用法：python _build/build_ssl_decision_deck.py
输出：01_场景一_摄像头声源定位/声源定位方案讨论（会议中屏与耳机摄像头）.pptx
数字取自《会议中屏声源定位与波束_技术方案》《HiFocus Bud 技术方案》开头"调研汇总"
与调研报告 05、07（典型 DOA 结构；主流架构、代码、数据集）。
"""
import sys
from pathlib import Path

from pptx import Presentation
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
N_PAGES = 13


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
           "会议中屏的主候选是 IPDnet2-Tiny（能同时测两人、端侧量级），已训练的 CRNN 是原型、作对比基准；"
           "耳机以双耳小网络为推荐方案，先用 GEVD-MUSIC + 唇动出 demo，同时训第一版小网络对比。")
    cols = [
        ("会议中屏", BLUE, [
            ("场景", "65–86 英寸中屏、6–12 人会议室；轮流发言、有时抢话，有远端回声"),
            ("要什么", "发言人方位 + 置信度，给摄像头取景；1–5 m、±60° 内 ±5°，换人 ≤ 1 s"),
            ("阵列", "建议 6 麦横向线阵，孔径 17.5 cm（待确认；上 / 下边框待定）"),
            ("主候选", "方案 3：IPDnet2-Tiny 0.5 M、0.2 G FLOPs/s，能同时测两人（论文实录 1.6°），要按我们的阵列重训"),
            ("原型", "方案 2：CRNN 小网络 0.28 M，仿真 95%、实录 87%；只测 1 人，实录剩余错误 72% 来自抢话"),
            ("基线", "方案 1：GEVD-MUSIC，不训练，仿真 84%、实录 70%"),
            ("要定", "先定阵列与硬件：确认 6 麦线阵，上 / 下边框、数字取景还是云台；再定算法：抢话时两人都要方向吗（否则停在方案 2）、芯片是否支持 Mamba"),
        ]),
        ("耳机摄像头（HiFocus Bud）", TEAL, [
            ("场景", "餐厅、聚会等嘈杂多人对话；演示：前方 3 人、2 m，相邻只隔 12.7°"),
            ("要什么", "选出\"谁在跟佩戴者说话\"并测方向；全在耳机上、定位约 ≤ 3 mW"),
            ("阵列", "建议每耳 2 外置麦、两耳组阵（2+1，待确认）：2 m 处 98.7%，单只耳机 4.7%"),
            ("demo", "方案 1：GEVD-MUSIC + 唇动，仿真已跑通 82–98%；下一步用公开实录离线验证，再接有线双耳麦做实时演示"),
            ("推荐", "方案 2：双耳小网络 0.21–0.36 M，待训练；第一版沿用 CRNN 骨架和训练代码，与方案 1 同口径比"),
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
            hl = a in ("主候选", "推荐")
            cell_paras(tbl.cell(i, 0), [[(a, 10.5, True, col)]], fill)
            cell_paras(tbl.cell(i, 1), [[(nb(b), 10.5, hl, TEXT)]], fill)
    strip(s, 6.25, "本次要定：", "按\"阵列与硬件 → 算法\"的顺序。会议中屏 ① 阵列与硬件形态（确认 6 麦线阵；上 / 下边框、数字取景还是云台，第 2 页）② 抢话时两人都要方向吗 ③ 芯片是否支持 Mamba；耳机 ① 确认每耳 2 麦，两耳能否实时互传音频（第 5 页）"
          "② 唇动检测输出什么、何时给 ③ 能否接受换头型重训。定下后按第 8 页开始训练；波束与量化在定位定下后再看。", color=NAVY, h=0.6, name="本次要定")
    footer(s, "百分比为误差 ≤ 10° 的比例：仿真为我们的仿真（会议：6 麦线阵贴墙会议室；耳机：刚性球头部模型，偏乐观），实录为公开实录集 RealMAN；"
              "论文数字为原文。选择均为【判断】，待讨论确定。")


# ───────────────────────── 2 典型架构 ─────────────────────────
ARCH = [
    ("经典：空间谱取峰", "MUSIC 1986（16103）、SRP-PHAT 2001（842）、GEVD-MUSIC 2009",
     "按阵列几何算各方向的能量或子空间谱，取峰；不训练", "无参数", "峰会合并，两人同时说约 22°（SSLR 实录）", "两项目的基线（方案 1）"),
    ("A  CRNN 端到端", "SELDnet 2018（779，被引最高；含声音分类）、DCASE 2019–2024 基线",
     "相位 / 幅度特征 → 卷积 + 双向 GRU → 方向", "0.6–0.74 M【估算】；我们 0.28 M", "Multi-ACCDOA 输出可以", "会议原型（方案 2）；耳机第一版"),
    ("B  特征 + CNN / MLP", "Chakrabarty 2019（384，纯测向最高）、He 2018（260）",
     "相位图或 GCC-PHAT → 卷积或全连接 → 方向类别 / 似然谱", "2.7–8.7 M【估算】", "可以", "借用其输入（相位差）和输出（似然谱）"),
    ("C  空间谱 + 网络", "Cross3D 2020（169）",
     "先算 SRP-PHAT 图，再用 3D 卷积回归 (x, y, z)", "0.53–1.69 M", "不能，只跟一个", "不用"),
    ("D  学直达声相位差", "SRP-DNN 2022（65）→ IPDnet 2024（34）→ IPDnet2 2025",
     "网络估每个麦对的干净相位差，方向按几何模板匹配", "Tiny 0.5 M、0.2 G FLOPs/s", "可以（最多 2 个）", "会议主候选（方案 3）"),
    ("E  双耳专用", "Ma 2017（164）、BiL 2025",
     "双耳互相关、电平差 → 网络 → 方位", "BiL 0.85 M", "Ma：两人 93.7%", "耳机小网络的对照"),
]


def page_arch(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    header(s, "附录 A：学术界典型定位架构与被引次数", 9,
           "被引最高的定位网络是 SELDnet（CRNN 结构，DCASE 基线沿用）；近两年实录效果最好、能同时测两人的是\"学直达声相位差\"一族，会议主候选 IPDnet2-Tiny 属于这一族。")
    rows = [[[[(a, 10, True, NAVY)]], b, c, d, e, [[(f, 9.5, True, BLUE if "主候选" in f or "原型" in f else TEXT)]]]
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
    ("② 短时傅里叶变换", "128 频点 × 92 帧", "512 点窗，31–4000 Hz"),
    ("③ 特征", "11 通道", "5 个麦对相位差 cos、sin + 能量"),
    ("④ 卷积 × 3（C）", "32 / 64 / 64 通道", "看一帧内各麦、各频率的相位关系"),
    ("⑤ 双向 GRU（RNN）", "64 维", "把 92 帧连起来，抗混响和瞬时噪声"),
    ("⑥ 输出", "91 类方向", "−90°…90°，2° 一类 → 方位 + 置信度"),
]


def page_crnn(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    header(s, "附录 B：CRNN 结构与各版本对照", 10,
           "卷积提取每帧内麦克风间的相位差特征，双向 GRU 整合连续帧，再输出方向；SELDnet、DCASE 基线和我们的原型都是这一结构，差别在输入、输出和规模。")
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
    textbox(s, 0.4, 2.82, 12.53, 0.3, [[("上图为我们会议中屏小网络的实际参数（0.28 M 参数，每次判决 2.7 亿次乘加，CPU 约 7 ms）；橙色为卷积（C）与循环（RNN）部分。", 10, False, MUTED)]],
            name="框图说明")
    head = ["", "SELDnet 原版（2018）", "DCASE 2023 官方基线", "我们的会议中屏小网络", "耳机第一版（计划）"]
    rows = [
        ["输入", "各麦幅度谱 + 相位谱（4 麦 → 8 通道）", "对数梅尔谱 + 麦对 GCC-PHAT（4 麦），或 FOA 声强", "5 个麦对相位差 + 能量（11 通道）", "6 个麦对相位差 + 耳间电平差"],
        ["卷积", "3 层 3 × 3，64 通道，沿频率池化", "3 层 3 × 3，64 通道", "3 块 3 × 3，32 / 64 / 64 通道", "同结构，通道减半（16 / 32 / 32）【设计】"],
        ["循环", "2 层双向 GRU，128", "2 层双向 GRU 128 + 2 层自注意力", "1 层双向 GRU 64 + 注意力池化", "同会议中屏原型"],
        ["输出", "每类声音一个 (x, y, z) + 有无", "Multi-ACCDOA，每类 3 条轨迹（2024 版加距离）", "91 个方位类别，一次 1 个方向", "360° 共 72 个方位类别（5° 一档，要分前后）"],
        ["参数", "约 0.6–0.7 M【估算】", "约 0.74 M【估算】", "0.28 M", "0.21 M（照搬通道为 0.36 M）【估算】"],
        ["训练数据", "合成：TUT Sound Events 2018", "STARSS23 实录（4 麦四面体 / FOA）", "会议室仿真；RealMAN 实录微调", "刚性球头部模型仿真，1 目标 + 0–2 干扰"],
    ]
    table(s, 0.4, 3.2, [1.15, 2.85, 2.85, 2.85, 2.83], [0.32] + [0.5] * len(rows), head, rows, "CRNN对照表")
    footer(s, "SELDnet、DCASE 基线结构取自论文原文与官方代码默认配置；参数量【估算】为按配置逐层计算。"
              "SELDnet 同时识别声音类别，我们只要方位，所以输出改为方位类别。")


# ───────────────────────── 4 会议中屏方案 ─────────────────────────
MEET_CHAINS = [
    ("方案 1　经典", "不训练 · 已实现", GRAY, "6 麦横向线阵\n孔径 17.5@cm", "GEVD-MUSIC\n无参数", "1 人",
     ["仿真 84%，实录 70%", "换人、混响时易错；两人同时说偏到中间", "6 × 6 特征分解，定点化难"]),
    ("方案 2　CRNN 小网络", "原型 · 对比基准", BLUE, "6 麦横向线阵\n孔径 17.5@cm", "CRNN\n0.28@M", "1 人",
     ["仿真 95%，实录 87%", "实录抢话 81.7%、换人 93.0%；换摆法要重训", "2.7 亿次乘加 / 次；卷积、GRU 易定点"]),
    ("方案 3　IPDnet2-Tiny", "主候选 · 待重训", ORANGE, "6 麦横向线阵\n孔径 17.5@cm", "IPDnet2-Tiny\n0.5@M", "2 人",
     ["论文 RealMAN 两声源 1.6°", "预训练版直接用 13–29%，要按我们的阵列重训", "0.2@G FLOPs/s；Mamba 算子待确认"]),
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
           "三个方案阵列相同，差别在测向模型；现有 CRNN 的实录剩余错误主要是两人抢话，调研中能测两人、规模又到端侧量级的是 IPDnet2-Tiny，所以它是主候选，CRNN 原型作对比基准。")
    chains(s, MEET_CHAINS, 1.78, ["阵列", "定位模型", "能测几人", "效果 · 难点 · 算力"],
           [2.5, 4.15, 6.0, 7.15], [1.45, 1.6, 0.95, 5.78])
    y = decisions(s, 1.78 + 3 * 0.84 + 0.12, [
        ("① 6 麦线阵 17.5 cm 可以吗？上 / 下边框、数字取景还是云台？（见第 2 页）", "未定；上边框不补偿时 60° 方向偏 5–10°【几何】；云台对测向精度要求最高", "按最终摆法改仿真参数重训（CPU 约 66 分钟）、重测", "先按 6 麦 17.5 cm 暂定摆法训练，定了再训"),
        ("② 两人抢话时，两个人都要给出方向吗（都取景、都拾音）？", "CRNN 实录 76 个错误中 55 个（72%）是抢话【实录】；GEVD-MUSIC 两人同时说约 22°【论文，SSLR 实录】", "做两人版（方案 3）", "停在方案 2，方案 1 作基线"),
        ("③ 芯片支持 Mamba 算子吗？", "【待确认】", "方案 3 用 IPDnet2-Tiny", "换 SRP-DNN（算力 11–38 倍），或停在方案 2"),
    ], "会议决策表")
    strip(s, y + 0.1, "建议【判断】：", "方案 2 原型作演示和对比基准，方案 1 作基线；方案 3 主候选按 6 麦线阵会议室数据重训，"
          "同一测试集上不低于方案 2 才替换（芯片不支持 Mamba 时换 SRP-DNN）。")
    footer(s, "效果为误差 ≤ 10° 的比例（开口后 0.5 s 判决）：仿真为我们的 6 麦线阵贴墙会议室，实录为 RealMAN（6 麦线阵子阵，间距 3 cm）；"
              "方案 3 为论文平均误差。框图见下一页。")


def image(s, path, x, y, w, name):
    pic = s.shapes.add_picture(str(path), Inches(x), Inches(y), width=Inches(w))
    pic.name = name
    return pic


def page_meeting_fig(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    header(s, "会议中屏：原型与主候选的框图", 4,
           "两者都从多麦 STFT 出发：方案 2 直接输出方向类别（一次 1 人）；方案 3 输出每个麦对的直达声相位差，再按阵列几何匹配方向（最多 2 人）。")
    for k, (f, t, col, note) in enumerate([
        ("doa_arch/arch_8.png", "方案 2（原型）：CRNN 小网络", BLUE, "已训练：仿真 95%、RealMAN 实录 87%；只出 1 个方向；卷积、GRU 是常规算子。"),
        ("doa_arch/arch_7.png", "方案 3（主候选）：IPDnet2-Tiny", ORANGE, "论文两声源 1.6°；输出是相位差，换阵列只换模板，但要按会议室重训；Mamba 待确认。"),
    ]):
        x = 0.4 + k * 6.37
        rect(s, x, 1.45, 6.16, 0.36, col, name=f"框图{k + 1}标题条")
        textbox(s, x + 0.12, 1.45, 5.9, 0.36, [[(t, 12, True, "FFFFFF")]], anchor=MSO_ANCHOR.MIDDLE, name=f"框图{k + 1}标题")
        image(s, FIG / f, x, 1.88, 6.16, f"框图{k + 1}")
        textbox(s, x, 6.1, 6.16, 0.6, [[(nb(note), 10.5, False, TEXT)]], name=f"框图{k + 1}说明")
    footer(s, "方案 1 GEVD-MUSIC 的框图与参数见会议中屏技术方案附录 8；IPDnet2 框图按论文与官方代码整理（Wang 等 2025）。")


# ───────────────────────── 6 耳机方案 ─────────────────────────
EAR_CHAINS = [
    ("方案 1　经典 + 唇动", "demo · 仿真已跑通", GRAY, "两耳 4 麦\n+ 唇动", "GEVD-MUSIC\n+ 唇动白化", "要互传\n音频",
     ["仿真 82–98%（S1–S4）", "方向模板要换真实头型：失配时 ≤ 5° 从 86.5% 降到 47.5–56.5%", "约 12 MFLOPS、≤ 3 mW"]),
    ("方案 2　双耳 CRNN", "推荐 · 待训练", TEAL, "两耳 4 麦\n+ 唇动", "双耳 CRNN\n0.21–0.36@M", "要互传\n音频",
     ["同类 BiL 单人 1.2°【论文】；尚未训练", "训练数据要匹配头型；同类网络换头 6.2° → 33.4°", "0.21–0.36 M【估算】；耳机 NPU 算力未公开"]),
    ("方案 3　无耳间链路", "两耳不能互传时", ORANGE, "每耳 2 麦\n副耳转发 1 路", "2+1 子阵\n经典测向", "不用\n互传",
     ["2+1 组阵 2 m 处 98.7%【仿真】", "增强要每耳提取网络 1.4–2 M，大一个数量级", "只在手机 / 笔记本级处理器实测过"]),
]


def page_earbud(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    header(s, "耳机摄像头：三个定位方案对照与要定的问题", 6,
           "两耳一起组阵是前提（单只耳机只有 4.7%）；定位先用方案 1 出 demo，同时训方案 2 的双耳 CRNN 比较；两耳能否互传音频决定走方案 1/2 还是方案 3。")
    chains(s, EAR_CHAINS, 1.78, ["阵列", "定位模型", "耳间链路", "效果 · 难点 · 算力"],
           [2.5, 4.15, 6.0, 7.15], [1.45, 1.6, 0.95, 5.78], prefix="耳机")
    y = decisions(s, 1.78 + 3 * 0.84 + 0.12, [
        ("① 每耳 2 麦可以吗？两耳能实时互传音频吗（同步 ≤ 50 µs）？（见第 5 页）", "【待确认】；链路晚 16 ms，两耳 MVDR 增强就降到单耳水平【仿真】", "方案 1 或 2", "方案 3"),
        ("② 唇动检测输出什么、何时给？", "视觉同事在训；三个方案都要用唇动分数；有脸朝向时\"跟谁\"约 72% → 89%【仿真】", "第二版网络加唇动条件", "先用唇动规则"),
        ("③ 能接受换头型、换佩戴要重训吗？", "经典方法换方向模板即可；网络要用对应头型的数据重训", "定位用双耳 CRNN（方案 2）", "定位用 GEVD-MUSIC（方案 1）"),
    ], "耳机决策表")
    strip(s, y + 0.1, "建议【判断】：", "方案 1 先出 demo（仿真已跑通，先用 LOCATA 助听器实录离线验证）；同时训双耳 CRNN 第一版，与方案 1 同口径对比；"
          "耳间链路确认后再定走方案 1/2 还是方案 3。", color=TEAL)
    footer(s, "S1–S4 为我们的 4 个演示场景；仿真用刚性球头部模型、一次一人开口、视觉按假设模拟，绝对数字偏乐观。BiL、换头数字为论文原文。")


def page_earbud_fig(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    header(s, "耳机摄像头：demo 方法框图与小网络第一版", 7,
           "方案 1 仿真已跑通；方案 2 第一版只沿用会议中屏 CRNN 的骨架和训练代码，输入（两耳 4 麦 + 耳间电平差）、输出（360°，要分前后）、训练数据（头部模型）和规模都按耳机重做。")
    rect(s, 0.4, 1.45, 6.6, 0.36, GRAY, name="耳机框图1标题条")
    textbox(s, 0.52, 1.45, 6.4, 0.36, [[("方案 1（demo）：GEVD-MUSIC + 唇动", 12, True, "FFFFFF")]], anchor=MSO_ANCHOR.MIDDLE, name="耳机框图1标题")
    image(s, FIG / "earbud_arch/eb_3.png", 0.4, 1.86, 6.6, "耳机框图1")
    rect(s, 7.2, 1.45, 5.73, 0.36, TEAL, name="耳机框图2标题条")
    textbox(s, 7.32, 1.45, 5.5, 0.36, [[("方案 2 第一版：双耳 CRNN", 12, True, "FFFFFF")]], anchor=MSO_ANCHOR.MIDDLE, name="耳机框图2标题")
    steps = [("两耳 4 麦", "16 kHz，开口后 0.5 s"), ("特征", "6 麦对相位差 + 耳间电平差"), ("卷积 × 3", "同结构，通道减半"),
             ("双向 GRU", "把帧连起来"), ("72 类方向", "5° 一档"), ("+ 唇动（第二版）", "人脸方位、唇动分数")]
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
    rows = [
        ["训练数据", "用已有的刚性球头部模型仿真器生成：1 个目标 + 0–2 个干扰说话人、混响、扩散噪声；之后换 Hearpiece / KEMAR 实测头部传递函数"],
        ["测试", "S1–S4 与 GEVD-MUSIC 同口径（误差 ≤ 10° 的比例）；LOCATA 助听器公开实录（论文结果 7.2–11.8°）"],
        ["对照", "BiL（双耳网络，代码公开，单人 1.2°）作网络对照"],
        ["第一版目标", "先跑通\"仿真训练 → 实录测试\"；会议中屏同结构在 CPU 上约 66 分钟训完【仿真】"],
    ]
    table(s, 0.4, 4.72, [1.6, 10.93], [0.32] + [0.46] * len(rows), ["项目", "第一版计划【设计】"], rows, "双耳第一版规格表")
    footer(s, "方案 1 框图参数按我们的实现；方案 2 第一版为设计值，尚未训练。")


# ───────────────────────── 8 步骤 ─────────────────────────
STEPS = [
    ("1 确定前提", "", ["会议：阵列与边框、摄像头，抢话要不要两人方向，芯片算子", "耳机：每耳麦数与耳间链路，唇动输出，换头型重训"], "6 个前提条件"),
    ("2 准备数据", "定下后", ["会议：按定下的边框仿真 + RealMAN 6 麦子阵", "耳机：头部模型仿真，1 目标 + 0–2 干扰"], "训练 / 测试集"),
    ("3 训练", "", ["耳机：双耳小网络第一版", "会议：按 6 麦线阵会议室数据重训 IPDnet2-Tiny（不支持 Mamba 时换 SRP-DNN）"], "模型 + 训练曲线"),
    ("4 同口径测试", "", ["统一用误差 ≤ 10° 的比例", "会议：RealMAN 实录；耳机：S1–S4 + LOCATA 助听器实录"], "对照表"),
    ("5 定方案", "", ["主候选不低于原型才替换", "再进入波束、量化"], "选定的定位方案"),
]


def page_steps(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    header(s, "下一步：从确定前提到选定定位方案的 5 步", 8,
           "先把 6 个前提条件定下来，再按同一口径训练、测试、对比；主候选在同一测试集上不低于原型才替换，定位定了再看波束和量化。")
    w, gap, y = 2.33, 0.22, 1.55
    for k, (t, when, items, out) in enumerate(STEPS):
        x = 0.4 + k * (w + gap)
        col = NAVY if k == 0 else BLUE
        rect(s, x, y, w, 0.55, col, shape=MSO_SHAPE.ROUNDED_RECTANGLE, name=f"步骤{k + 1}标题框")
        textbox(s, x, y, w, 0.55, [[(t, 13, True, "FFFFFF"), ((f"  {when}" if when else ""), 10, False, "FFFFFF")]],
                anchor=MSO_ANCHOR.MIDDLE, name=f"步骤{k + 1}标题").text_frame.paragraphs[0].alignment = PP_ALIGN.CENTER
        rect(s, x, y + 0.6, w, 2.3, "FFFFFF", line="C9CFD6", name=f"步骤{k + 1}内容框")
        bullets(s, x + 0.1, y + 0.7, w - 0.18, 2.1, [nb(i) for i in items], size=10.5, name=f"步骤{k + 1}内容")
        rect(s, x, y + 2.95, w, 0.6, LIGHT, name=f"步骤{k + 1}产出底")
        textbox(s, x + 0.08, y + 2.95, w - 0.16, 0.6, [[("产出：", 10, True, NAVY), (nb(out), 10, False, TEXT)]],
                anchor=MSO_ANCHOR.MIDDLE, name=f"步骤{k + 1}产出")
        if k < len(STEPS) - 1:
            arrow(s, x + w + 0.02, y + 0.21, gap - 0.04, name=f"步骤箭头{k + 1}")
    rows = [
        ["会议中屏", "① 6 麦线阵可以吗？上 / 下边框、数字取景还是云台？　② 抢话时两个人都要给出方向吗？　③ 芯片支持 Mamba 算子吗？"],
        ["耳机摄像头", "① 每耳 2 麦可以吗？两耳能实时互传音频吗？　② 唇动检测输出什么、何时给？　③ 能接受换头型要重训吗？"],
    ]
    table(s, 0.4, 5.35, [2.3, 10.23], [0.32, 0.45, 0.45], ["前提条件", "问题（硬件对比见第 2、5 页；不同答案对应的方案见第 3、6 页）"], rows, "问题汇总表", size=10.5)
    footer(s, "耳机小网络第一版可在讨论后立即开始；会议中屏 IPDnet2-Tiny 重训在确定\"抢话时两人都要方向\"后开始，与原型同测试集比较后再替换。")


# ───────────────────────── 9 附录：论文、代码、数据 ─────────────────────────
PAPERS = [
    ["SELDnet（Adavanne 等，JSTSP 2019）", "779", "CRNN 结构来源（会议原型、耳机第一版）", "原代码仅限非商用，DCASE 基线 MIT；只借结构，权重不能用（4 麦、含声音分类）", "TUT 2018（合成）；STARSS23（实录）"],
    ["Chakrabarty、Habets（JSTSP 2019）", "384", "相位差输入的来源", "未公开；只借思路", "仿真噪声 × 仿真房间"],
    ["He 等，SSLR（ICRA 2018）", "260", "似然谱输出；实录两人对比经典", "数据集公开；机器人 4 麦，只作参照", "SSLR 机器人 4 麦实录"],
    ["GEVD-MUSIC（Nakamura 等 2009）", "—", "两项目基线（方案 1）", "我们已实现；换阵列只改坐标，可直接用", "不需要训练"],
    ["SRP-DNN（Yang 等，ICASSP 2022）", "65", "Mamba 不支持时的两人备选", "MIT；要按我们的阵列重训", "LibriSpeech + 仿真；LOCATA"],
    ["IPDnet / IPDnet2（Wang 等 2024 / 2025）", "34", "会议主候选（方案 3）", "MIT，含 Small 预训练；直接用只有 13–29%，要重训", "RealMAN 实录"],
    ["RealMAN（Yang 等，NeurIPS 2024）", "48", "会议实录微调与测试", "CC BY 4.0；可直接用（取 6 麦线阵子阵，3 cm）", "32 麦平面阵列，语音 83.7 h、32 个场景"],
    ["BiL（Tokala 等 2025）", "—", "耳机双耳网络对照", "公开；2 麦、只测单人，作对照", "双耳冲激响应 + VCTK 合成"],
    ["Ma、May、Brown（TASLP 2017）", "164", "双耳网络与前后混淆", "未公开；只借思路", "4 个真实房间双耳冲激响应"],
    ["LOCATA（TASLP 2020）", "237", "耳机实录测试（助听器）", "公开；可直接用作耳机离线测试", "机器人头、DICIT、Eigenmike、助听器实录"],
]


# ───────────────────────── 附录 C 我们的小网络：逐层结构与训练流程 ─────────────────────────
LAYERS = [
    ["输入特征", "PHAT 相位差 cos、sin（5 个麦对）+ 参考麦对数能量", "11 × 128 × 92", "—", "—"],
    ["卷积块 1", "3 × 3 卷积 32 + BN + ReLU，频率池化 ÷2", "32 × 64 × 92", "3,264", "3,731 万"],
    ["卷积块 2", "3 × 3 卷积 64 + BN + ReLU，频率池化 ÷2", "64 × 32 × 92", "18,624", "1.085 亿"],
    ["卷积块 3", "3 × 3 卷积 64 + BN + ReLU，频率池化 ÷2", "64 × 16 × 92", "37,056", "1.085 亿"],
    ["每帧映射", "每帧 64 × 16 = 1024 维 → 128 维，ReLU", "92 帧 × 128", "131,200", "1,206 万"],
    ["双向 GRU", "隐藏 64 × 2 个方向，把 92 帧串起来", "92 帧 × 128", "74,496", "678 万"],
    ["注意力池化", "给每帧一个权重，加权平均成 1 个向量", "128", "129", "1.2 万"],
    ["输出", "全连接 → 91 个方位类别（−90°…90°，2° 一档）", "91", "11,739", "1.2 万"],
    [[[("合计", 9.5, True, NAVY)]], "", "", [[("276,508", 9.5, True, TEXT)]], [[("2.73 亿", 9.5, True, TEXT)]]],
]
TRAIN_FLOW = [
    ("① 数据", "仿真 1,200 间会议室 × 10 = 12,000 个样本；6 麦线阵 17.5 cm 贴前墙；RT60 0.2–0.8 s；换人 / 抢话 / 远端扬声器 / 空调 35 / 25 / 20 / 20%；人声 LibriSpeech 40 人"),
    ("② 切片", "每个样本 1.5 s：新发言人开口前 1.0 s + 开口后 0.5 s；标签 = 新发言人方位"),
    ("③ 标签与损失", "91 类高斯软标签（σ = 4°），交叉熵；推断取峰值 + 抛物线插值，峰值 ±6° 内概率和作置信度"),
    ("④ 训练", "AdamW，学习率 1e-3、OneCycle，批量 64，20 轮；CPU 约 66 分钟；验证集（另 100 间房、另 40 人）挑模型"),
    ("⑤ 测试", "没见过的仿真房间 800 个：≤ 10° 95%（GEVD-MUSIC 84%）；测试集只在最后评一次"),
    ("⑥ 实录", "按 RealMAN 6 麦 3 cm 子阵重训，再用 3 个房间实录 4,500 个样本微调（学习率 3e-4，每批实录、仿真各半）；另 5 个房间 600 个：81% → 87%"),
]


def page_crnn_detail(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    header(s, "附录 C：我们的 CRNN 小网络——逐层结构与训练流程", 11,
           "0.28 M 参数里近一半在\"每帧映射\"层，2.73 亿次乘加里 93% 在三个卷积块；训练全流程在 CPU 上约 66 分钟，数据、特征、训练、测试四步分开、可复现。")
    textbox(s, 0.4, 1.42, 6.9, 0.3, [[("逐层结构（输入 1.5 s，92 帧）", 11, True, NAVY)]], name="结构标题")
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
              "耳机第一版沿用骨架：输入 6 个麦对相位差 + 耳间电平差、200–7000 Hz、开口后 0.5 s，输出 360° 共 72 类；照搬通道数为 0.36 M，通道减半为 0.21 M【设计】。")


# ───────────────────────── 附录 D IPDnet2-Tiny 怎么按我们的阵列重训 ─────────────────────────
RETRAIN = [
    ["代码", "官方仓库（MIT），含 Tiny / Small / Large 配置和 Small 预训练模型", "已下载；Mamba 层原依赖 GPU 专用库，已写同参数布局的纯 PyTorch 版，CPU 推理已跑通"],
    ["阵列", "5 麦圆阵 → 6 麦横向线阵 17.5 cm：输出的麦对与方向模板按线阵几何重算", "待做【设计】"],
    ["训练数据", "沿用小网络的会议室仿真生成器，另加两人同时说的样本；标签为每个声源的直达声相位差（论文做法）", "生成器已有；两人样本待加"],
    ["实录", "与小网络相同做法：按 RealMAN 线阵子阵另训一版，用 3 个房间实录微调、另 5 个房间测试", "实录数据已整理"],
    ["训练资源", "官方 Mamba 库只能在 GPU 上运行；我们的 CPU 版训练速度未测", "【待确认】是否有 GPU"],
    ["对比", "同一测试集：会议室仿真 800 个 + RealMAN 实录 600 个 + 抢话子集；比 ≤ 5° / ≤ 10° 比例、抢话、误转次数", "不低于小网络才替换"],
]


def page_ipdnet_retrain(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    header(s, "附录 D：IPDnet2-Tiny 怎么按我们的阵列重训", 12,
           "网络结构不改，改三处：阵列几何（麦对与方向模板）、训练数据（6 麦线阵会议室 + 两人同时说）、Mamba 层（已有 CPU 版）；与小网络在同一测试集上比。")
    image(s, FIG / "doa_arch" / "arch_7.png", 0.4, 1.5, 5.3, "IPDnet2框图")
    textbox(s, 0.4, 5.55, 5.3, 1.3, [
        [("已知【论文】", 10, True, NAVY), (nb("：Tiny 0.5 M 参数、0.2 G FLOPs/s；RealMAN 两声源 1.6°，漏检 17.4%（5 麦圆阵）。"), 9.5, False, TEXT)],
        [("我们测过【仿真】", 10, True, NAVY), (nb("：预训练 Small 版直接用在贴墙会议室只有 13–29%，说明必须按我们的阵列和场景重训。"), 9.5, False, TEXT)],
        [("未知", 10, True, ORANGE), (nb("：6 麦线阵上的效果、8 比特后掉点、芯片是否支持 Mamba。"), 9.5, False, TEXT)],
    ], name="已知未知")
    table(s, 5.95, 1.5, [1.05, 3.85, 2.08], [0.32] + [0.72] * len(RETRAIN), ["步骤", "做什么", "现状"], RETRAIN, "重训表", size=9)
    footer(s, "框图按论文与官方代码整理（Wang 等 2025）。直达声相位差：没有混响和噪声时一对麦之间应有的相位差，方向再按阵列几何模板匹配得到，所以换阵列只需重算模板、重训。")


def page_papers(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    header(s, "附录 E：代表性论文、代码与数据集", 13,
           "公开代码和预训练模型都不能直接用在我们的阵列上，要按我们的阵列重训；能直接用的是 GEVD-MUSIC（改坐标）和两个实录数据集：RealMAN（会议）、LOCATA（耳机）。训练以自己仿真为主。")
    table(s, 0.4, 1.48, [2.95, 0.7, 2.6, 3.75, 2.53], [0.34] + [0.47] * len(PAPERS),
          ["论文", "被引", "在我们方案里的作用", "代码与许可 · 能否直接用", "数据"], PAPERS, "论文表")
    footer(s, "被引次数：OpenAlex 2026-12-22 查询；\"—\"为未统计。各方法的框图、训练与测试数据见两份技术方案文档的第 8 节与附录 8。")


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
          "孔径 10.5 → 17.5 cm 测向 70% → 88%【仿真】。先按此和固定广角 + 数字取景训练；装哪边定了只改仿真参数重训（CPU 约 66 分钟），代码不变。",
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
    for f in (page_overview, page_hardware, page_meeting, page_meeting_fig, page_earbud_hw, page_earbud, page_earbud_fig, page_steps,
              page_arch, page_crnn, page_crnn_detail, page_ipdnet_retrain, page_papers):
        f(prs)
    prs.core_properties.title = "声源定位方案讨论：会议中屏与耳机摄像头"
    prs.core_properties.author = ""
    prs.core_properties.language = "zh-CN"
    prs.save(str(OUT))
    print(OUT)


if __name__ == "__main__":
    main()
