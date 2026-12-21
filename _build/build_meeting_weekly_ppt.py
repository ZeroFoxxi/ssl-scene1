"""会议中屏技术方案：1 页周进展 PPT（mentor 12-21："这个写成ppt1页总结，weekly progress"）。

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


# 调研与验证范围（数字取自技术方案正文"依据"一行与附录 10）
STATS = [
    ("62 + 5 款", "会议产品 + 模组 / 芯片", "麦数、摆法、距离、跟人方式"),
    ("176 条", "公开来源", "厂商资料、论文、专利"),
    ("287 篇", "arXiv 论文检索命中", "精读 12 篇，另查题录与专利"),
    ("14 篇", "摆放代表性论文", "≤ 6 麦，六个摆放因素"),
    ("8 类", "典型 DOA 结构", "三族八类，逐类框图"),
    ("8 组 + 2 个", "我们的仿真 + 公开实录集", "RealMAN、LOCATA 实录评测"),
]

# 建议依据：每条一行结论 + 一个关键数字（取自技术方案正文）
ROWS = [
    ("价值", "远端看不清谁在说话；56 款会议产品中 35 款已做发言人跟踪【竞品】→ 目标 1–\u20605@m、±60° 内 ±5°，换人 ≤@1@s"),
    ("竞品", "中屏 4–24 麦（中位 8），多为横向线阵；写明依据的 17 款中 14 款是“声音给方向 + 画面取景”【竞品】"),
    ("4 / 6 麦", "单次测向相近；连续跟踪误转 6 麦 3.1、4 麦 5.3 次 / 分【仿真】→ 建议 6 麦为主，4 麦作低成本版"),
    ("2 麦", "换人 / 抢话时 6 麦 70%，2 麦 25–44%【实录】→ 只够单人大致方向"),
    ("摆放", "孔径影响最大：17.5 对 10.5@cm 为 88% 对 70%【仿真】→ 建议孔径 17.5@cm，孔位公差 ≤@1@mm"),
    ("波束", "人坐偏 40° 以上不转向少 2.4–3.5@dB【仿真】→ 需要转向；测向误差 ±10° 内对拾音几乎无影响"),
]

CHOICES = [
    ("阵列", BLUE, "6 麦横向线阵", [
        "孔径 17.5@cm、间距 3.5@cm",
        "扬声器在下边框 → 装上边框 + 人脸仰角补偿；否则装下边框",
        "备选：4 麦（同孔径，低成本）",
    ]),
    ("波束", BLUE, "5 个预设波束切换", [
        "按测向结果选波束，与测向共用 6 麦",
        "备选：稳健 MVDR，双讲时 +5.6@dB（预设波束 +1.0@dB）【仿真】",
    ]),
    ("测向模型", ORANGE, "原型 + 主候选", [
        "原型：我们的小网络 0.28@M 参数，仿真 95% / 实录 87%",
        "主候选：IPDnet2-Tiny 0.5@M 参数，可同时测两人；按我们的阵列重训，不低于原型才替换",
    ]),
]


def nb(t):
    """@ 表示不断行空格。"""
    return t.replace("@", "\u00a0")


def choice_card(slide, x, y, w, h, title, color, head, items, name):
    rect(slide, x, y, w, h, "FFFFFF", line="C9CFD6", name=name + "框")
    rect(slide, x, y, w, 0.3, color, name=name + "标题条")
    textbox(slide, x + 0.08, y, w - 0.16, 0.3, [[(title, 11, True, "FFFFFF")]], anchor=MSO_ANCHOR.MIDDLE)
    textbox(slide, x + 0.08, y + 0.34, w - 0.16, 0.3, [[("建议：", 10, True, MUTED), (head, 10, True, NAVY)]], name=name + "建议")
    bullets(slide, x + 0.06, y + 0.64, w - 0.12, h - 0.66, [nb(t) for t in items], size=9, name=name + "要点")


def main():
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    s = prs.slides.add_slide(prs.slide_layouts[6])

    # 标题与一句话
    textbox(s, 0.4, 0.2, 9.6, 0.5, [[("会议中屏声源定位 + 波束：技术方案初稿", 22, True, NAVY)]], name="标题")
    textbox(s, 9.9, 0.28, 3.03, 0.4, [[("周进展 · 2026-12-21", 11, False, MUTED)]], name="日期")
    s.shapes[-1].text_frame.paragraphs[0].alignment = PP_ALIGN.RIGHT
    rect(s, 0.4, 0.78, 12.53, 0.56, LIGHT, name="要点底")
    rect(s, 0.4, 0.78, 0.08, 0.56, NAVY, name="要点竖条")
    textbox(s, 0.6, 0.78, 12.25, 0.56, [[
        ("一句话：", 13.5, True, NAVY),
        ("初步建议屏幕边框装 6 麦横向线阵，测出发言人方向，给摄像头取景、给拾音波束对准；"
         "阵列、波束、测向模型均待讨论确定。", 13.5, True, TEXT),
    ]], anchor=MSO_ANCHOR.MIDDLE, name="一句话")

    # 调研与验证范围
    textbox(s, 0.4, 1.42, 6.0, 0.3, [[("调研与验证范围", 12, True, NAVY)]], name="范围标题")
    tw, tg, ty, th = 2.0, 0.106, 1.72, 0.74
    for k, (num, label, sub) in enumerate(STATS):
        x = 0.4 + k * (tw + tg)
        rect(s, x, ty, tw, th, LIGHT, name=f"范围{k + 1}底")
        textbox(s, x + 0.1, ty + 0.02, tw - 0.2, 0.36, [[(num, 17, True, BLUE)]], name=f"范围{k + 1}数字")
        textbox(s, x + 0.1, ty + 0.36, tw - 0.2, 0.36, [[(label, 9, True, TEXT)], [(sub, 8, False, MUTED)]], name=f"范围{k + 1}说明")

    # 左：方案示意 + 初步建议
    s.shapes.add_picture(str(ROOT / "figures" / "fig_scheme_meeting.png"), Inches(0.95), Inches(2.6), width=Inches(4.7))
    s.shapes[-1].name = "方案示意图"
    textbox(s, 0.4, 4.68, 6.1, 0.3, [[("初步建议（待讨论）", 12, True, NAVY)]], name="建议标题")
    cw, gap = 1.97, 0.095
    for k, (title, color, head, items) in enumerate(CHOICES):
        choice_card(s, 0.4 + k * (cw + gap), 5.0, cw, 1.98, title, color, head, items, f"建议{k + 1}")

    # 右：建议依据
    x0, w0 = 6.75, 6.18
    textbox(s, x0, 2.6, w0, 0.3, [[("为什么这样建议", 12, True, NAVY)]], name="依据标题")
    y = 2.94
    for i, (label, text) in enumerate(ROWS, 1):
        c = rect(s, x0, y + 0.03, 0.26, 0.26, NAVY, shape=MSO_SHAPE.OVAL, name=f"序号{i}")
        tf = c.text_frame
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = str(i)
        set_font(r, 9, True, "FFFFFF")
        textbox(s, x0 + 0.36, y, w0 - 0.36, 0.42, [[(label + "：", 10, True, NAVY), (nb(text), 9.5, False, TEXT)]], name=f"依据{i}")
        y += 0.44

    # 右下：下一步 / 待讨论
    cw2 = (w0 - 0.12) / 2
    card(s, x0, 5.66, cw2, 1.32, "下一步", ORANGE, [
        "主候选重训，与原型、GEVD-MUSIC 同测试集对比",
        "8 比特量化后测角度误差",
        "离线原型：录音 → 方位 + 置信度 → 选波束",
    ], "下一步")
    card(s, x0 + cw2 + 0.12, 5.66, cw2, 1.32, "待讨论确认", GRAY, [
        "扬声器位置 → 定上 / 下边框",
        "摄像头配置 → 定精度要求",
        "芯片能否跑 Mamba → 定主候选",
        "有无样机录音 → 实录验证",
    ], "待确认")

    textbox(s, 0.4, 7.08, 12.53, 0.3, [[(
        "【竞品】厂商公开资料；【仿真】我们的仿真；【实录】我们在公开实录集上的评测；【判断】我们的判断。"
        "详见会议中屏声源定位与波束技术方案文档（29 页）。", 8.5, False, MUTED)]], name="页脚")

    prs.core_properties.title = "会议中屏声源定位 + 波束：技术方案初稿（周进展）"
    prs.core_properties.author = ""
    prs.core_properties.language = "zh-CN"
    prs.save(str(OUT))
    print(OUT)


if __name__ == "__main__":
    main()
