"""会议中屏技术方案：1 页周进展 PPT（12-21：写成 1 页总结；按"场景与问题 → 可选方案 → 技术 / 算力挑战"汇总）。

用法：python _build/build_meeting_weekly_ppt.py
输出：01_场景一_摄像头声源定位/会议中屏_周进展_1页总结.pptx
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
OUT = ROOT / "01_场景一_摄像头声源定位" / "会议中屏_周进展_1页总结.pptx"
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


# 场景与问题、共同基础（数字取自技术方案正文第 1–7 节）
SCENE = [
    ("场景", ["65–86 英寸会议中屏，6–12 人会议室",
              "多人轮流发言、有时抢话；远端扬声器回声、空调噪声",
              "56 款会议产品中 35 款已做发言人跟踪【竞品】"]),
    ("要解决的问题", ["远端看不清、听不清谁在说话：测出发言人方向，给摄像头取景、给拾音波束对准",
                    "指标：1–5@m、±60° 内误差 ±5°；换人后 ≤@1@s；端侧离线、几百 K 参数、8 比特"]),
    ("三个方案共用（调研结论）", ["6 麦横向线阵，孔径 17.5@cm：竞品中屏 4–24 麦（中位 8）；6 麦误转 3.1 对 4 麦 5.3 次 / 分【仿真】",
                          "波束：5 个预设波束按测向切换，升级稳健 MVDR（双讲 +5.6@dB）【仿真】"]),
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


def cell_text(cell, runs, fill, align=PP_ALIGN.LEFT):
    cell.fill.solid()
    cell.fill.fore_color.rgb = rgb(fill)
    cell.margin_left = cell.margin_right = Inches(0.08)
    cell.margin_top = cell.margin_bottom = Inches(0.04)
    cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    tcpr = cell._tc.get_or_add_tcPr()
    for k, tag in enumerate(("a:lnL", "a:lnR", "a:lnT", "a:lnB")):
        ln = etree.Element(qn(tag), w="9525")
        sf = etree.SubElement(ln, qn("a:solidFill"))
        etree.SubElement(sf, qn("a:srgbClr"), val="C9CFD6")
        tcpr.insert(k, ln)
    tf = cell.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = align
    for text, size, bold, color in runs:
        r = p.add_run()
        r.text = nb(text)
        set_font(r, size, bold, color)


def main():
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    s = prs.slides.add_slide(prs.slide_layouts[6])

    # 标题与一句话
    textbox(s, 0.4, 0.2, 9.6, 0.5, [[("会议中屏声源定位 + 波束：调研汇总", 22, True, NAVY)]], name="标题")
    textbox(s, 9.9, 0.28, 3.03, 0.4, [[("周进展 · 2026-12-22", 11, False, MUTED)]], name="日期")
    s.shapes[-1].text_frame.paragraphs[0].alignment = PP_ALIGN.RIGHT
    rect(s, 0.4, 0.78, 12.53, 0.56, LIGHT, name="要点底")
    rect(s, 0.4, 0.78, 0.08, 0.56, NAVY, name="要点竖条")
    textbox(s, 0.6, 0.78, 12.25, 0.56, [[
        ("一句话：", 13, True, NAVY),
        ("三个方案共用 6 麦线阵和预设波束，差别在测向：经典方法不用训练但易错，"
         "小网络已有原型但只测一人，多声源网络能测两人但要重训。", 13, True, TEXT),
    ]], anchor=MSO_ANCHOR.MIDDLE, name="一句话")

    # ① 场景与问题 + 共同基础
    bw, bg, by, bh = 4.11, 0.1, 1.46, 1.18
    for k, (title, items) in enumerate(SCENE):
        x = 0.4 + k * (bw + bg)
        color = NAVY if k < 2 else GRAY
        rect(s, x, by, bw, bh, "FFFFFF", line="C9CFD6", name=f"场景{k + 1}框")
        rect(s, x, by, 0.07, bh, color, name=f"场景{k + 1}竖条")
        textbox(s, x + 0.17, by + 0.05, bw - 0.25, 0.28, [[(title, 11, True, color)]], name=f"场景{k + 1}标题")
        bullets(s, x + 0.15, by + 0.35, bw - 0.22, bh - 0.38, [nb(t) for t in items], size=9.5, name=f"场景{k + 1}要点")

    # ② 可选方案 × ③ 技术 / 算力挑战
    ty = 2.78
    rows, cols = len(MATRIX) + 1, len(OPTIONS) + 1
    heights = [0.38, 0.62, 0.55, 0.66, 0.74]
    gf = s.shapes.add_table(rows, cols, Inches(0.4), Inches(ty), Inches(12.53), Inches(sum(heights)))
    gf.name = "可选方案对比表"
    tbl = gf.table
    tbl.first_row = False
    tbl.horz_banding = False
    tpr = gf._element.graphic.graphicData.tbl.tblPr
    sid = tpr.find(qn("a:tableStyleId"))
    if sid is not None:
        tpr.remove(sid)  # 不用内置表格样式，颜色逐格写死
    tbl.columns[0].width = Inches(1.0)
    for j in range(1, cols):
        tbl.columns[j].width = Inches((12.53 - 1.0) / 3)
    for i, h in enumerate(heights):
        tbl.rows[i].height = Inches(h)
    cell_text(tbl.cell(0, 0), [("", 10, True, "FFFFFF")], NAVY)
    for j, name in enumerate(OPTIONS, 1):
        cell_text(tbl.cell(0, j), [(name, 11.5, True, "FFFFFF")], NAVY)
    for i, (label, texts) in enumerate(MATRIX, 1):
        fill = LIGHT if i % 2 else "FFFFFF"
        cell_text(tbl.cell(i, 0), [(label, 10.5, True, NAVY)], fill)
        for j, t in enumerate(texts, 1):
            cell_text(tbl.cell(i, j), [(t, 9.5, False, TEXT)], fill)
    # 方案色标：表头上方细条
    for j, c in enumerate(OPT_COLORS):
        rect(s, 0.4 + 1.0 + j * (12.53 - 1.0) / 3, ty - 0.06, (12.53 - 1.0) / 3, 0.06, c, name=f"方案{j + 1}色标")

    # 建议与下一步 / 待确认
    yb = 5.86
    cw = 6.2
    card(s, 0.4, yb, cw, 1.12, "建议与下一步【判断】", BLUE, [
        "方案 2 作演示原型和对比基准；方案 1 作基线",
        "方案 3 按 6 麦线阵会议室重训，同一测试集对比，不低于方案 2 才替换",
        "补 8 比特量化后的角度误差；做离线原型：录音 → 方位 + 置信度 → 选波束",
    ], "建议")
    card(s, 0.4 + cw + 0.13, yb, 12.53 - cw - 0.13, 1.12, "待确认", GRAY, [
        "芯片 NPU 能否跑 Mamba、比特数与片上内存 → 方案 3 能否上",
        "扬声器装在哪 → 线阵装上 / 下边框；摄像头配置 → 精度要求",
        "有无 6 麦样机录音 → 实录验证",
    ], "待确认")

    textbox(s, 0.4, 7.08, 12.53, 0.3, [[(
        "效果为误差 ≤ 10° 的比例（开口后 0.5 s 判决）。【仿真】我们的 6 麦线阵会议室仿真；实录为我们在公开实录集 RealMAN 上的评测；"
        "【判断】我们的判断。详见会议中屏声源定位与波束技术方案文档。", 8.5, False, MUTED)]], name="页脚")

    prs.core_properties.title = "会议中屏声源定位 + 波束：调研汇总（周进展）"
    prs.core_properties.author = ""
    prs.core_properties.language = "zh-CN"
    prs.save(str(OUT))
    print(OUT)


if __name__ == "__main__":
    main()
