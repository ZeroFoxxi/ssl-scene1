"""会议中屏技术方案：周进展调研汇总 PPT（2 页：场景与典型架构；讨论点与可选方案）。

用法：python _build/build_meeting_weekly_ppt.py
输出：01_场景一_摄像头声源定位/汇报存档/2026-12-22_会议中屏_周进展_调研汇总.pptx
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
OUT = ROOT / "01_场景一_摄像头声源定位" / "汇报存档" / "2026-12-22_会议中屏_周进展_调研汇总.pptx"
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
    (("预设波束组", "1991 · 经典 · 方案 1、2"),
     "预先算好 5 个方向的权重，按测向结果选用", "无参数，权重查表",
     "算力最低；比连续指向只少 0.2–0.5@dB",
     "不自适应，双讲时只 +1.0@dB"),
    (("稳健 MVDR", "经典 · 方案 2、3"),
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

# 讨论点：每个问题的回答对应选哪个方案（与技术方案文档"怎么选"一致）
DEC_COLS = ["讨论点", "现在知道的", "是 →", "否 →"]
DEC_W = [2.75, 4.6, 2.6, 2.58]
DECISIONS = [
    ("① 要同时测两人吗？", "小网络实录剩余错误 72% 来自抢话【实录】；GEVD-MUSIC 两人同时说误差约 22°【论文，SSLR 实录】",
     "方案 3", "方案 2（方案 1 作基线）"),
    ("② 芯片支持 Mamba 算子吗？", "【待确认】",
     "方案 3 用 IPDnet2-Tiny", "方案 3 换 SRP-DNN（算力 11–38 倍）或停在方案 2"),
    ("③ 扬声器位置、上 / 下边框定了吗？", "未定；网络只认训练时的摆法",
     "网络按最终摆法重训、重测", "先用方案 1、2 的现有结果，定了再训"),
    ("④ 双讲时要多压干扰吗？", "双讲时预设波束 +1.0@dB，稳健 MVDR +5.6@dB【仿真】",
     "稳健 MVDR（要双讲检测）", "5 个预设波束"),
]
# 三个方案的链路（与 figures/plan_meeting_options.png 同一组数据）
CHAIN_COLS = ["阵列", "测向", "波束", "能测几人", "能做什么、难在哪"]
CHAINS = [
    ("方案 1　经典信号处理", "不用训练 · 已实现", GRAY, "6 麦横向线阵\n孔径 17.5@cm", "GEVD-MUSIC\n无参数",
     "5 个预设波束\n无参数", "1 人",
     ["效果：仿真 84%，实录 70%", "难点：换人、混响时易错", "算力：特征分解难定点化"]),
    ("方案 2　单声源小网络", "原型已训练", BLUE, "6 麦横向线阵\n孔径 17.5@cm", "CRNN 小网络\n0.28@M",
     "预设波束\n→ 稳健 MVDR", "1 人",
     ["效果：仿真 95%，实录 87%", "难点：抢话测不出；换摆法要重训", "算力：2.7 亿次乘加 / 次，易定点"]),
    ("方案 3　多声源网络", "待重训", ORANGE, "6 麦横向线阵\n孔径 17.5@cm", "IPDnet2-Tiny\n0.5@M",
     "稳健 MVDR", "2 人",
     ["效果：论文两声源 1.6°", "难点：要按我们的阵列重训", "算力：0.2@G FLOPs/s；Mamba 待确认"]),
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


def chain_box(s, x, y, w, h, text, color, fill="FFFFFF", bold=True, tcolor=TEXT, name=None):
    rect(s, x, y, w, h, fill, shape=MSO_SHAPE.ROUNDED_RECTANGLE, line=color, name=name + "框")
    lines = text.split("\n")
    textbox(s, x, y, w, h, [[(nb(t), 9.5, bold and k == 0, tcolor)] for k, t in enumerate(lines)],
            anchor=MSO_ANCHOR.MIDDLE, name=name)
    for para in s.shapes[-1].text_frame.paragraphs:
        para.alignment = PP_ALIGN.CENTER
        para.space_after = Pt(0)


def page2(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    header(s, "会议中屏声源定位 + 波束：可选方案与讨论点", "2 / 2",
           "三个方案都用 6 麦线阵，差别在测向，波束随之配套；回答下面 4 个问题即可选定方案。")
    xs = [2.5, 4.05, 5.95, 7.7, 8.8]
    ws = [1.4, 1.75, 1.6, 0.95, 4.13]
    for x, w, c in zip(xs, ws, CHAIN_COLS):
        tb = textbox(s, x, 1.3, w, 0.26, [[(c, 10, True, NAVY)]], anchor=MSO_ANCHOR.MIDDLE, name="列名" + c)
        tb.text_frame.paragraphs[0].alignment = PP_ALIGN.CENTER if c != CHAIN_COLS[-1] else PP_ALIGN.LEFT
    rh, gap = 0.74, 0.1
    for k, (name, status, col, arr, doa, bf, n, notes) in enumerate(CHAINS):
        y = 1.6 + k * (rh + gap)
        rect(s, 0.4, y, 1.95, rh, col, shape=MSO_SHAPE.ROUNDED_RECTANGLE, name=f"方案{k + 1}标签")
        tb = textbox(s, 0.4, y, 1.95, rh, [[(nb(name.replace("　", " ")), 10.5, True, "FFFFFF")], [(status, 9, False, "FFFFFF")]],
                     anchor=MSO_ANCHOR.MIDDLE, name=f"方案{k + 1}名称")
        for para in tb.text_frame.paragraphs:
            para.alignment = PP_ALIGN.CENTER
        for j, t in enumerate([arr, doa, bf]):
            chain_box(s, xs[j], y + 0.04, ws[j], rh - 0.08, t, col, name=f"方案{k + 1}{CHAIN_COLS[j]}")
            if j < 2:
                ar = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(xs[j] + ws[j] + 0.03), Inches(y + rh / 2 - 0.06),
                                        Inches(xs[j + 1] - xs[j] - ws[j] - 0.06), Inches(0.12))
                ar.fill.solid(); ar.fill.fore_color.rgb = rgb("9AA5B1"); ar.line.fill.background()
                st = ar._element.find(qn("p:style"))
                if st is not None:
                    ar._element.remove(st)
                ar.name = f"方案{k + 1}箭头{j + 1}"
        chain_box(s, xs[3], y + 0.04, ws[3], rh - 0.08, n, col, fill=LIGHT, tcolor=NAVY, name=f"方案{k + 1}能测几人")
        textbox(s, xs[4], y, ws[4], rh, [[(nb(t), 9.5, False, TEXT)] for t in notes],
                anchor=MSO_ANCHOR.MIDDLE, name=f"方案{k + 1}效果与挑战")
    ty = 1.6 + 3 * (rh + gap) + 0.05
    heights = [0.32] + [0.42] * len(DECISIONS)
    tbl = add_table(s, 0.4, ty, DEC_W, heights, "讨论点决策表")
    for j, c in enumerate(DEC_COLS):
        cell_paras(tbl.cell(0, j), [[(c, 10.5, True, "FFFFFF")]], NAVY)
    for i, row in enumerate(DECISIONS, 1):
        fill = LIGHT if i % 2 else "FFFFFF"
        for j, t in enumerate(row):
            cell_paras(tbl.cell(i, j), [[(nb(t), 10 if j == 0 else 9.5, j == 0, NAVY if j == 0 else TEXT)]], fill)
    yb = ty + sum(heights) + 0.1
    rect(s, 0.4, yb, 0.06, 0.5, BLUE, name="建议竖条")
    textbox(s, 0.55, yb, 12.38, 0.5, [[
        ("建议【判断】：", 10.5, True, BLUE),
        (nb("方案 2 作演示原型和对比基准，方案 1 作基线；方案 3 按 6 麦线阵会议室重训，同一测试集不低于方案 2 才替换。"
            "下一步：8 比特量化后的角度误差；离线原型（录音 → 方位 + 置信度 → 选波束）。"), 10, False, TEXT),
    ]], anchor=MSO_ANCHOR.MIDDLE, name="建议")
    footer(s, "效果为误差 ≤ 10° 的比例（开口后 0.5 s 判决）。【仿真】我们的 6 麦线阵会议室仿真；实录为我们在公开实录集 RealMAN 上的评测；"
              "【论文】论文原文；【判断】我们的判断。详见会议中屏声源定位与波束技术方案文档。")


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
