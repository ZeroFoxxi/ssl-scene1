"""会议中屏技术方案：1 页周进展 PPT（mentor 12-21："这个写成ppt1页总结，weekly progress"）。

用法：python _build/build_meeting_weekly_ppt.py
输出：01_场景一_摄像头声源定位/会议中屏_周进展_1页总结.pptx
数字全部取自《会议中屏声源定位与波束_技术方案》（29 页）正文。
"""
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION, XL_LABEL_POSITION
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


def chart(slide, x, y, w, h):
    data = CategoryChartData()
    data.categories = ["SRP-PHAT", "GEVD-MUSIC", "我们的小网络"]
    data.add_series("仿真（我们的 6 麦线阵会议室）", (53, 84, 95))
    data.add_series("实录（RealMAN 公开数据）", (62, 70, 87))
    gf = slide.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(x), Inches(y), Inches(w), Inches(h), data)
    gf.name = "测向准确率图"
    ch = gf.chart
    ch.font.name, ch.font.size = FONT, Pt(9)
    ch.font.color.rgb = rgb(TEXT)
    ch.has_title = True
    ch.chart_title.text_frame.text = "测向准确率：误差 ≤ 10° 的比例（%）"
    for r in ch.chart_title.text_frame.paragraphs[0].runs:
        set_font(r, 10.5, True, NAVY)
    ch.has_legend = True
    ch.legend.position = XL_LEGEND_POSITION.BOTTOM
    ch.legend.include_in_layout = False
    ch.legend.font.size = Pt(8.5)
    va = ch.value_axis
    va.maximum_scale, va.minimum_scale, va.major_unit = 100, 0, 25
    va.has_major_gridlines = True
    va.major_gridlines.format.line.color.rgb = rgb("E3E7EC")
    va.format.line.fill.background()
    va.tick_labels.font.size = Pt(8.5)
    va.tick_labels.font.color.rgb = rgb(MUTED)
    ca = ch.category_axis
    ca.tick_labels.font.size = Pt(9)
    ca.format.line.color.rgb = rgb("C9CFD6")
    plot = ch.plots[0]
    plot.gap_width, plot.overlap = 60, -10
    plot.has_data_labels = True
    dl = plot.data_labels
    dl.position = XL_LABEL_POSITION.OUTSIDE_END
    dl.font.size, dl.font.bold = Pt(9), True
    dl.font.color.rgb = rgb(TEXT)
    for s, col in zip(plot.series, (BLUE, LBLUE)):
        s.format.fill.solid()
        s.format.fill.fore_color.rgb = rgb(col)
    # 图表里所有文字的中文字体与语言
    for rpr in ch._chartSpace.iter(qn("a:defRPr"), qn("a:rPr")):
        rpr.set("lang", "zh-CN")
        for tag in ("a:latin", "a:ea"):
            el = rpr.find(qn(tag))
            if el is None:
                el = etree.SubElement(rpr, qn(tag))
            el.set("typeface", FONT)


# 选型依据：每条一行结论 + 一个关键数字（取自技术方案正文）
ROWS = [
    ("价值", "远端看不清谁在说话；56 款会议产品中 35 款已做发言人跟踪【竞品】→ 目标 1–⁠5 m、±60° 内 ±5°，换人 ≤ 1 s"),
    ("竞品", "中屏 4–24 麦（中位 8），多为横向线阵；写明依据的 17 款中 14 款是“声音给方向 + 画面取景”【竞品】"),
    ("4 / 6 麦", "单次测向相近；连续跟踪误转 6 麦 3.1、4 麦 5.3 次 / 分【仿真】→ 6 麦为主，4 麦作低成本版"),
    ("2 麦", "换人 / 抢话时 6 麦 70%，2 麦 25–44%【实录】→ 只够单人大致方向"),
    ("摆放", "孔径影响最大：17.5 对 10.5 cm 为 88% 对 70%【仿真】→ 孔径 17.5 cm，孔位公差 ≤ 1 mm"),
    ("波束", "人坐偏 40° 以上不转向少 2.4–3.5 dB【仿真】→ 必须转向；测向误差 ±10° 内对拾音几乎无影响"),
    ("算法", "典型 DOA 三族八类；网络学直达声相位差的一族实录最好、规模接近端侧【判断】"),
]

CHOICES = [
    ("阵列", BLUE, "6 麦横向线阵", [
        "孔径 17.5 cm、间距 3.5 cm",
        "扬声器在下边框 → 装上边框 + 人脸仰角补偿；否则装下边框",
        "低成本版：4 麦（同孔径）",
    ]),
    ("波束", BLUE, "5 个预设波束，按测向切换", [
        "与测向共用 6 麦",
        "升级：稳健 MVDR，双讲时 +5.6 dB（预设波束 +1.0 dB）【仿真】",
    ]),
    ("测向模型", ORANGE, "原型 + 主候选（供讨论）", [
        "原型：我们的小网络 0.28 M 参数，仿真 95% / 实录 87%",
        "主候选：IPDnet2-Tiny 0.5 M 参数，可同时测两人；按我们的阵列重训，不低于原型才替换",
    ]),
]


def choice_card(slide, x, y, w, h, title, color, head, items, name):
    rect(slide, x, y, w, h, "FFFFFF", line="C9CFD6", name=name + "框")
    rect(slide, x, y, w, 0.3, color, name=name + "标题条")
    textbox(slide, x + 0.08, y, w - 0.16, 0.3, [[(title, 11, True, "FFFFFF")]], anchor=MSO_ANCHOR.MIDDLE)
    textbox(slide, x + 0.08, y + 0.36, w - 0.16, 0.34, [[(head, 10.5, True, NAVY)]], name=name + "选定")
    bullets(slide, x + 0.06, y + 0.72, w - 0.12, h - 0.76, items, size=9.5, name=name + "要点")


def main():
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    s = prs.slides.add_slide(prs.slide_layouts[6])

    # 标题与一句话
    textbox(s, 0.4, 0.22, 9.6, 0.5, [[("会议中屏声源定位 + 波束：技术方案总结", 22, True, NAVY)]], name="标题")
    textbox(s, 9.9, 0.3, 3.03, 0.4, [[("周进展 · 2026-12-21", 11, False, MUTED)]], name="日期")
    s.shapes[-1].text_frame.paragraphs[0].alignment = PP_ALIGN.RIGHT
    rect(s, 0.4, 0.82, 12.53, 0.62, LIGHT, name="要点底")
    rect(s, 0.4, 0.82, 0.08, 0.62, NAVY, name="要点竖条")
    textbox(s, 0.6, 0.82, 12.25, 0.62, [[
        ("一句话：", 14, True, NAVY),
        ("屏幕边框装 6 麦横向线阵，测出发言人方向，给摄像头取景、给拾音波束对准；"
         "阵列和波束已定，测向模型重训对比后定。", 14, True, TEXT),
    ]], anchor=MSO_ANCHOR.MIDDLE, name="一句话")

    # 左：方案示意 + 方案选型
    s.shapes.add_picture(str(ROOT / "figures" / "fig_scheme_meeting.png"), Inches(0.4), Inches(1.6), width=Inches(6.1))
    s.shapes[-1].name = "方案示意图"
    textbox(s, 0.4, 4.32, 6.1, 0.32, [[("方案选型", 12, True, NAVY)]], name="选型标题")
    cw, gap = 1.97, 0.095
    for k, (title, color, head, items) in enumerate(CHOICES):
        choice_card(s, 0.4 + k * (cw + gap), 4.68, cw, 2.27, title, color, head, items, f"选型{k + 1}")

    # 右：选型依据
    x0, w0 = 6.75, 6.18
    textbox(s, x0, 1.56, w0, 0.32, [[("为什么这样选", 12, True, NAVY)]], name="依据标题")
    y = 1.92
    for i, (label, text) in enumerate(ROWS, 1):
        c = rect(s, x0, y + 0.03, 0.3, 0.3, NAVY, shape=MSO_SHAPE.OVAL, name=f"序号{i}")
        tf = c.text_frame
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = str(i)
        set_font(r, 10, True, "FFFFFF")
        textbox(s, x0 + 0.4, y, w0 - 0.4, 0.48, [[(label + "：", 10.5, True, NAVY), (text, 10, False, TEXT)]], name=f"依据{i}")
        y += 0.49

    # 右下：下一步 / 待确认
    cw2 = (w0 - 0.12) / 2
    card(s, x0, 5.42, cw2, 1.53, "下一步", ORANGE, [
        "IPDnet2-Tiny 用 6 麦线阵会议室数据重训，与小网络、GEVD-MUSIC 同测试集对比",
        "主候选做 8 比特量化训练，测角度误差变化",
        "离线原型：录音 → 方位 + 置信度 → 选波束",
    ], "下一步")
    card(s, x0 + cw2 + 0.12, 5.42, cw2, 1.53, "待确认", GRAY, [
        "扬声器装在哪 → 定上 / 下边框",
        "摄像头：广角 / 广角 + 云台 → 定精度要求",
        "芯片能否跑 Mamba → 定主候选",
        "有无 6 麦样机录音 → 实录验证",
    ], "待确认")

    textbox(s, 0.4, 7.05, 12.53, 0.3, [[(
        "【竞品】厂商公开资料；【仿真】我们的仿真；【实录】我们在公开实录集（RealMAN）上的评测；【判断】我们的判断。"
        "详见会议中屏声源定位与波束技术方案文档（29 页）。", 8.5, False, MUTED)]], name="页脚")

    prs.core_properties.title = "会议中屏声源定位 + 波束：技术方案总结（周进展）"
    prs.core_properties.author = ""
    prs.core_properties.language = "zh-CN"
    prs.save(str(OUT))
    print(OUT)


if __name__ == "__main__":
    main()
