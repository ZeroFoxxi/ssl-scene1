"""会议中屏技术方案：周进展调研汇总 PPT（2 页：场景与典型架构；讨论点与可选方案）。

用法：python _build/build_meeting_weekly_ppt.py
输出：01_场景一_摄像头声源定位/会议中屏_周进展_调研汇总.pptx
数字全部取自《会议中屏声源定位与波束_技术方案》（29 页）正文。
"""
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "01_场景一_摄像头声源定位" / "会议中屏_周进展_调研汇总.pptx"
FONT = "Microsoft YaHei"
NAVY, LIGHT, BLUE, LBLUE = "134074", "EAF2F8", "2E6AB0", "8DB0DA"
ORANGE, GRAY, TEXT, MUTED = "E08A3C", "6B7785", "1F2A37", "5A6B7D"


def rgb(h):
    return RGBColor.from_string(h)


def set_font(run, size, bold=False, color=TEXT):
    f = run.font
    f.name, f.size, f.bold = FONT, Pt(size), bold
    f.color.rgb = rgb(color)
    rpr = run._r.get_or_add_rPr()
    rpr.set("lang", "zh-CN")
    rpr.set("altLang", "en-US")
    for tag in ("a:ea", "a:cs"):
        el = rpr.find(qn(tag))
        if el is None:
            el = etree.SubElement(rpr, qn(tag))
        el.set("typeface", FONT)


def textbox(slide, x, y, w, h, paras, anchor=MSO_ANCHOR.TOP, margin=0.0, name=None):
    """paras: [[(text, size, bold, color), ...], ...]，每个内层列表为一段。"""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    for side in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
        setattr(tf, side, Inches(margin))
    for i, runs in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(2)
        for text, size, bold, color in runs:
            r = p.add_run()
            r.text = text
            set_font(r, size, bold, color)
    return tb


def bullets(slide, x, y, w, h, items, size=10, name=None):
    """真正的段落项目符号（悬挂缩进），不用文字里的"•"。"""
    tb = textbox(slide, x, y, w, h, [[(t, size, False, TEXT)] for t in items], name=name)
    for p in tb.text_frame.paragraphs:
        p.space_after = Pt(3)
        ppr = p._p.get_or_add_pPr()
        ppr.set("marL", str(int(Inches(0.16))))
        ppr.set("indent", str(-int(Inches(0.16))))
        for tag, attrs in (("a:buFont", {"typeface": "Arial"}), ("a:buChar", {"char": "•"})):
            el = etree.SubElement(ppr, qn(tag))
            for k, v in attrs.items():
                el.set(k, v)
    return tb


def rect(slide, x, y, w, h, fill, shape=MSO_SHAPE.RECTANGLE, line=None, name=None):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid()
    s.fill.fore_color.rgb = rgb(fill)
    if line:
        s.line.color.rgb = rgb(line)
        s.line.width = Pt(0.75)
    else:
        s.line.fill.background()
    s.shadow.inherit = False
    st = s._element.find(qn("p:style"))  # 去掉主题样式引用，避免部分软件仍画阴影
    if st is not None:
        s._element.remove(st)
    if name:
        s.name = name
    return s


def card(slide, x, y, w, h, title, color, items, name):
    rect(slide, x, y, w, h, "FFFFFF", line="C9CFD6", name=name + "框")
    rect(slide, x, y, w, 0.32, color, name=name + "标题条")
    textbox(slide, x + 0.1, y, w - 0.2, 0.32, [[(title, 11.5, True, "FFFFFF")]], anchor=MSO_ANCHOR.MIDDLE)
    bullets(slide, x + 0.08, y + 0.38, w - 0.14, h - 0.42, items, size=9.5, name=name + "要点")


# 典型架构总结（取自技术方案第 8 节、附录 6、附录 8.2–8.5；@ 为不断行空格）
ARCH_COLS = ["典型架构", "怎么做", "规模", "优点", "缺点"]
ARCH_W = [1.95, 3.05, 1.7, 2.85, 2.98]
DOA_ARCH = [
    (("SRP-PHAT", "2001 · 经典 · 方案 1"),
     "各麦对互相关按候选方向对齐相加，取能量最大的方向", "无参数",
     "不用训练，换阵列只改坐标；算力最小，16 位定点即可",
     "两人同时说、有远端扬声器时峰被干扰；仿真 53%、实录 62%"),
    (("GEVD-MUSIC", "2009 · 经典 · 方案 1"),
     "用开口前的背景声白化噪声和远端扬声器，再在子空间里找方向", "无参数；每帧 6@×@6 特征分解",
     "经典方法中最好：仿真 84%、实录 70%",
     "抢话时把目标当噪声；两人同时说误差约 22°；定点化难"),
    (("CNN / CRNN 分类", "2018– · 网络 · 方案 2 原型"),
     "麦对相位差或 GCC 进网络，直接输出方向类别", "0.28–8.7@M",
     "结构简单；我们的 CRNN 仿真 95%、实录 87%；卷积 + GRU 易定点",
     "只认训练时的阵列，换摆法要重训；我们的只能出一个声源"),
    (("Cross3D", "2021 / 2023 · 网络 · 不作候选"),
     "先算每帧\u201c方向—能量图\u201d，再用 3D 卷积回归声源 (x,@y,@z)", "0.5–21@M",
     "适合 3D 跟踪移动声源；有降分辨率的端侧版",
     "只能出一个声源；会议中屏只需水平方位"),
    (("SRP-DNN", "2022 · 网络 · 方案 3 备选"),
     "网络学直达声相位差，按阵列几何拼成空间谱、逐个找声源", "0.8@M；2.3–7.7@G FLOPs/s",
     "能逐个检出两人；换阵列只重算模板；常规算子",
     "计算量为 IPDnet2-Tiny 的 11–38 倍；仿真训练"),
    (("IPDnet2", "2025 · 网络 · 方案 3 主候选"),
     "沿频率、沿时间交替建模，输出直达声相位差；最多同时给 2 个声源", "Tiny 0.5@M、0.2@G FLOPs/s；Large 7.8@M",
     "实录训练，RealMAN 两声源 1.6°；代码、模型、数据公开",
     "Mamba 算子要芯片支持；只报了 5 麦圆阵；预训练版直接用 13–29%"),
]
BEAM_ARCH = [
    (("预设波束组", "1991 · 经典 · 三个方案共用"),
     "预先算好 5 个方向的权重，按测向结果选用", "无参数，权重查表",
     "算力最低；比连续指向只少 0.2–0.5@dB",
     "不自适应，双讲时只 +1.0@dB"),
    (("稳健 MVDR", "经典 · 升级项"),
     "按噪声协方差自适应压干扰，白噪声增益约束防止压到说话人", "无参数；每帧 6@×@6 求逆",
     "比预设波束多 2.2–4.6@dB；CHiME-8 会议评测前三名前端都用",
     "要双讲检测；两人同时说只多压 2.0@dB；求逆留 16 位"),
    (("网络估掩码 / 权重", "2016–2022 · 网络 · 不作首选"),
     "网络估时频掩码或每频点权重，再滤波求和（掩码 + MVDR、EaBNet、FaSNet）", "2.8–3.8@M；7.4–7.6@G 乘加/s",
     "会议实时评测第一名属此类（1.97@M）",
     "规模比端侧几百 K 的目标大一个数量级；竞品不公开结构"),
    (("方向引导 / 端到端", "2022–2026 · 网络 · 跟踪"),
     "测向方向输入网络，直接输出该方向的语音；或多通道端到端（DFSNet、NDF、SpatialNet）", "0.07–1.9@M；0.5–30@G 次运算/s",
     "直接用上测向结果，面向两人同时说",
     "多数只有仿真结果；6 麦时算力约为 IPDnet2-Tiny 的十几到上百倍【估算】"),
]

# 从架构总结得出的讨论点
POINTS = [
    ("① 要不要同时测两人？", "小网络剩余错误 81.7% 是抢话；要测两人就选学直达声相位差的一族（方案 3）"),
    ("② 芯片支持哪些算子？", "支持 Mamba → IPDnet2-Tiny；只有卷积 + GRU → SRP-DNN（算力 11–38 倍）或我们的 CRNN"),
    ("③ 能否接受换摆法要重训？", "装哪边未定前经典方法不受影响；网络方法要按最终摆法重训、重测"),
    ("④ 波束做到哪一档？", "预设波束 → 稳健 MVDR（+2.2–4.6@dB，要双讲检测）→ 神经网络波束（算力高十几到上百倍）"),
]

OPTIONS = ["方案 1　经典信号处理", "方案 2　单声源小网络（已有原型）", "方案 3　多声源网络（IPDnet2-Tiny）"]
OPT_COLORS = [GRAY, BLUE, ORANGE]

MATRIX = [
    ("做法", [
        "GEVD-MUSIC / SRP-PHAT 按麦克风坐标算方向；不用训练，换摆法只改坐标",
        "卷积 + 双向 GRU 小网络（0.28@M 参数），由麦对相位差直接判方向",
        "网络估直达声相位差、按几何算方向；最多同时给 2 个声源（0.5@M 参数）",
    ]),
    ("效果", [
        "误差 ≤@10°：GEVD-MUSIC 仿真 84%、实录 70%；SRP-PHAT 53% / 62%",
        "仿真 95%；实录 87%（按 RealMAN 阵列重训 + 实录微调）",
        "论文：RealMAN 两声源平均误差 1.6°；我们还没在自己的阵列上重训",
    ]),
    ("技术挑战", [
        "混响、换人时易错；两人同时说偏到两人中间（误差 20.9–37.0°）",
        "只给一个方向，剩余错误 81.7% 是抢话；换摆法要重训；17.5@cm 阵列还没有实录",
        "预训练版直接用只有 13–29%，要按 6 麦线阵会议室重训；论文只报了 5 麦圆阵",
    ]),
    ("算力挑战", [
        "无参数；GEVD 每帧 6 × 6 复矩阵特征分解，要 32 位或块浮点，定点化难（SRP-PHAT 16 位即可）",
        "每次判决约 2.7 亿次乘加；8 比特权重约 270@KB，模拟 8 比特准确率不变；卷积、GRU 易定点",
        "0.2@G FLOPs/s；Mamba 扫描算子芯片是否支持【待确认】；8 比特影响无公开数据",
    ]),
]


def nb(t):
    """@ 表示不断行空格。"""
    return t.replace("@", "\u00a0")


def cell_paras(cell, paras, fill, align=PP_ALIGN.LEFT):
    """paras: [[(text, size, bold, color), ...], ...]，每个内层列表为一段。"""
    cell.fill.solid()
    cell.fill.fore_color.rgb = rgb(fill)
    cell.margin_left = cell.margin_right = Inches(0.07)
    cell.margin_top = cell.margin_bottom = Inches(0.03)
    cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    tcpr = cell._tc.get_or_add_tcPr()
    for k, tag in enumerate(("a:lnL", "a:lnR", "a:lnT", "a:lnB")):
        ln = etree.Element(qn(tag), w="9525")
        sf = etree.SubElement(ln, qn("a:solidFill"))
        etree.SubElement(sf, qn("a:srgbClr"), val="C9CFD6")
        tcpr.insert(k, ln)
    tf = cell.text_frame
    tf.word_wrap = True
    for i, runs in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        for text, size, bold, color in runs:
            r = p.add_run()
            r.text = nb(text)
            set_font(r, size, bold, color)


def add_table(slide, x, y, widths, heights, name):
    gf = slide.shapes.add_table(len(heights), len(widths), Inches(x), Inches(y), Inches(sum(widths)), Inches(sum(heights)))
    gf.name = name
    tbl = gf.table
    tbl.first_row = False
    tbl.horz_banding = False
    tpr = gf._element.graphic.graphicData.tbl.tblPr
    sid = tpr.find(qn("a:tableStyleId"))
    if sid is not None:
        tpr.remove(sid)  # 不用内置表格样式，颜色逐格写死
    for j, w in enumerate(widths):
        tbl.columns[j].width = Inches(w)
    for i, h in enumerate(heights):
        tbl.rows[i].height = Inches(h)
    return tbl


def arch_table(slide, y, rows, row_h, name, first):
    tbl = add_table(slide, 0.4, y, ARCH_W, [0.28] + [row_h] * len(rows), name)
    for j, c in enumerate([first] + ARCH_COLS[1:]):
        cell_paras(tbl.cell(0, j), [[(c, 9.5, True, "FFFFFF")]], NAVY)
    for i, ((title, tag), *texts) in enumerate(rows, 1):
        fill = LIGHT if i % 2 else "FFFFFF"
        cell_paras(tbl.cell(i, 0), [[(title, 9.5, True, NAVY)], [(tag, 8, False, MUTED)]], fill)
        for j, t in enumerate(texts, 1):
            cell_paras(tbl.cell(i, j), [[(t, 9, False, TEXT)]], fill)


def header(slide, title, page, line):
    textbox(slide, 0.4, 0.2, 10.4, 0.5, [[(title, 22, True, NAVY)]], name="标题")
    textbox(slide, 10.4, 0.28, 2.53, 0.4, [[(f"周进展 · 2026-12-22　{page}", 11, False, MUTED)]], name="日期")
    slide.shapes[-1].text_frame.paragraphs[0].alignment = PP_ALIGN.RIGHT
    rect(slide, 0.4, 0.76, 12.53, 0.5, LIGHT, name="要点底")
    rect(slide, 0.4, 0.76, 0.08, 0.5, NAVY, name="要点竖条")
    textbox(slide, 0.6, 0.76, 12.25, 0.5, [[("一句话：", 12.5, True, NAVY), (line, 12.5, True, TEXT)]],
            anchor=MSO_ANCHOR.MIDDLE, name="一句话")


def footer(slide, text):
    textbox(slide, 0.4, 7.1, 12.53, 0.28, [[(text, 8, False, MUTED)]], name="页脚")


def page1(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    header(s, "会议中屏声源定位 + 波束：场景与典型架构", "1 / 2",
           "测向六类、波束四类典型架构：经典方法不用训练但易错，网络方法更准但绑定阵列；学直达声相位差的一族能测两人、规模最接近端侧。")
    textbox(s, 0.4, 1.33, 12.53, 0.42, [
        [("场景：", 9.5, True, NAVY), ("65–86 英寸会议中屏、6–12 人会议室，多人轮流发言、有时抢话，有远端扬声器回声和空调噪声。", 9.5, False, TEXT),
         ("问题：", 9.5, True, NAVY), (nb("远端看不清、听不清谁在说话 → 测出发言人方向，给摄像头取景、给拾音波束对准；1–5@m、±60° 内 ±5°，换人 ≤@1@s，端侧几百 K 参数、8 比特。"), 9.5, False, TEXT)],
    ], name="场景与问题")
    arch_table(s, 1.84, DOA_ARCH, 0.43, "测向典型架构表", "测向典型架构")
    yb = 1.84 + 0.28 + 0.43 * len(DOA_ARCH) + 0.12
    arch_table(s, yb, BEAM_ARCH, 0.43, "波束典型架构表", "波束典型架构")
    footer(s, "规模为参数量与每秒计算量（论文）；效果为误差 ≤ 10° 的比例：仿真为我们的 6 麦线阵会议室，实录为我们在公开实录集 RealMAN 上的评测；"
              "IPDnet2 的 1.6° 为论文平均误差。详见技术方案文档第 8 节与附录 6、8。")


def page2(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    header(s, "会议中屏声源定位 + 波束：讨论点与可选方案", "2 / 2",
           "三个方案共用 6 麦线阵和预设波束，差别在测向；选哪个取决于要不要同时测两人、芯片支持哪些算子。")
    textbox(s, 0.4, 1.33, 12.53, 0.3, [[
        ("共用基础：", 9.5, True, NAVY),
        (nb("6 麦横向线阵，孔径 17.5@cm（竞品中屏 4–24 麦、中位 8；6 麦误转 3.1 对 4 麦 5.3 次 / 分【仿真】）；5 个预设波束按测向切换，可升级稳健 MVDR。"), 9.5, False, TEXT),
    ]], name="共用基础")
    bw, bg, by, bh = 3.06, 0.1, 1.7, 0.92
    for k, (title, body) in enumerate(POINTS):
        x = 0.4 + k * (bw + bg)
        rect(s, x, by, bw, bh, "FFFFFF", line="C9CFD6", name=f"讨论点{k + 1}框")
        rect(s, x, by, 0.06, bh, ORANGE, name=f"讨论点{k + 1}竖条")
        textbox(s, x + 0.14, by + 0.05, bw - 0.2, bh - 0.08,
                [[(title, 10, True, NAVY)], [(nb(body), 9, False, TEXT)]], name=f"讨论点{k + 1}")
    ty = 2.78
    heights = [0.36, 0.6, 0.55, 0.64, 0.72]
    cw = (12.53 - 1.0) / 3
    tbl = add_table(s, 0.4, ty, [1.0, cw, cw, cw], heights, "可选方案对比表")
    cell_paras(tbl.cell(0, 0), [[("", 10, True, "FFFFFF")]], NAVY)
    for j, name in enumerate(OPTIONS, 1):
        cell_paras(tbl.cell(0, j), [[(name, 11, True, "FFFFFF")]], NAVY)
    for i, (label, texts) in enumerate(MATRIX, 1):
        fill = LIGHT if i % 2 else "FFFFFF"
        cell_paras(tbl.cell(i, 0), [[(label, 10.5, True, NAVY)]], fill)
        for j, t in enumerate(texts, 1):
            cell_paras(tbl.cell(i, j), [[(t, 9.5, False, TEXT)]], fill)
    for j, c in enumerate(OPT_COLORS):
        rect(s, 0.4 + 1.0 + j * cw, ty - 0.06, cw, 0.06, c, name=f"方案{j + 1}色标")
    yb = ty + sum(heights) + 0.13
    card(s, 0.4, yb, 6.2, 7.0 - yb, "建议与下一步【判断】", BLUE, [
        "方案 2 作演示原型和对比基准；方案 1 作基线",
        "方案 3 按 6 麦线阵会议室重训，同一测试集对比，不低于方案 2 才替换",
        "补 8 比特量化后的角度误差；做离线原型：录音 → 方位 + 置信度 → 选波束",
    ], "建议")
    card(s, 6.73, yb, 12.53 - 6.33, 7.0 - yb, "待确认", GRAY, [
        "芯片 NPU 能否跑 Mamba、比特数与片上内存 → 方案 3 能否上",
        "扬声器装在哪 → 线阵装上 / 下边框；摄像头配置 → 精度要求",
        "有无 6 麦样机录音 → 实录验证",
    ], "待确认")
    footer(s, "效果为误差 ≤ 10° 的比例（开口后 0.5 s 判决）。【仿真】我们的 6 麦线阵会议室仿真；实录为我们在公开实录集 RealMAN 上的评测；"
              "【判断】我们的判断。详见会议中屏声源定位与波束技术方案文档。")


def main():
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    page1(prs)
    page2(prs)
    prs.core_properties.title = "会议中屏声源定位 + 波束：调研汇总（周进展）"
    prs.core_properties.author = ""
    prs.core_properties.language = "zh-CN"
    prs.save(str(OUT))
    print(OUT)


if __name__ == "__main__":
    main()
