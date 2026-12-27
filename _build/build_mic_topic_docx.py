"""两个方案的技术方案文档（会议中屏、耳机摄像头各一份）：Markdown → Word。

用法：python _build/build_mic_topic_docx.py
输入：01_场景一_摄像头声源定位/会议中屏声源定位与波束_技术方案.md
      02_耳机声源定位/HiFocus Bud_摄像头辅助声源定位与波束_技术方案.md
输出：同名 .docx（微软雅黑、zh-CN；表头 #134074 白字加粗，正文 #EAF2F8 / 白色交替，颜色逐格写死）
      正文各节、附录各级标题加书签；文中"附录 X""正文第 N 节"改为可点击的内部链接
"""
import copy
import re
import subprocess
import sys
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from docx.text.paragraph import Paragraph
from docx.text.run import Run

ROOT = Path(__file__).resolve().parents[1]
DOCS = [
    (ROOT / "01_场景一_摄像头声源定位" / "会议中屏声源定位与波束_技术方案.md", "会议中屏声源定位 + 波束：技术方案"),
    (ROOT / "02_耳机声源定位" / "HiFocus Bud_摄像头辅助声源定位与波束_技术方案.md", "HiFocus Bud 摄像头辅助声源定位 + 波束：技术方案"),
]
FONT = "Microsoft YaHei"
HEAD, ALT = "134074", "EAF2F8"
# 按图片说明文字（alt）结尾缩小：附录 8 结构框图、附录 3 摄像头图
SHRINK = {"框图": 0.58, "会议竞品的摄像头怎么跟人": 0.6}


def set_run_font(run, size=None, bold=None, color=None):
    run.font.name = FONT
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.insert(0, rfonts)
    for k in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rfonts.set(qn(k), FONT)
    for k in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        if rfonts.get(qn(k)) is not None:
            del rfonts.attrib[qn(k)]
    lang = rpr.find(qn("w:lang"))
    if lang is None:
        lang = OxmlElement("w:lang")
        rpr.append(lang)
    lang.set(qn("w:val"), "zh-CN")
    lang.set(qn("w:eastAsia"), "zh-CN")
    if size:
        run.font.size = Pt(size)
    if bold is not None:
        run.font.bold = bold
    if color:
        run.font.color.rgb = RGBColor.from_string(color)


def shade(cell, hex_color):
    tcpr = cell._element.get_or_add_tcPr()
    for old in tcpr.findall(qn("w:shd")):
        tcpr.remove(old)
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    tcpr.append(shd)


def borders(table):
    tblpr = table._element.tblPr
    b = OxmlElement("w:tblBorders")
    for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement(f"w:{side}")
        e.set(qn("w:val"), "single")
        e.set(qn("w:sz"), "4")
        e.set(qn("w:color"), "BFC9D6")
        b.append(e)
    for old in tblpr.findall(qn("w:tblBorders")):
        tblpr.remove(old)
    tblpr.append(b)


def set_widths(table, usable):
    """列宽按各列文字量分配（平方根压缩，单列至少 1.3 cm），避免长文字列被挤成细长条。"""
    n = len(table.columns)
    lens = [0.0] * n
    for row in table.rows:
        for j, c in enumerate(row.cells[:n]):
            lens[j] += min(len(c.text), 160)
    rows = max(len(table.rows), 1)
    w = [max((x / rows) ** 0.5, 1.0) for x in lens]
    head = [c.text.strip() for c in table.rows[0].cells[:n]]
    if head == ["问题", "结论", "详见"]:  # 首页问答表：结论列放宽，避免数字折行
        w = [0.22, 0.66, 0.12]
    elif n == 2 and head[0] == "项目" and head[1].startswith("内容"):  # 附录 8.3 逐类说明表
        w = [0.15, 0.85]
    elif head[0] in ("结构", "方法") and head[1:3] == ["训练数据", "测试数据"]:  # 附录 8.3 各类数据总表
        w = [0.13, 0.27, 0.22, 0.13, 0.25]
    elif head[:2] == ["代", "阵列"]:  # 附录 8.3 ⑦ 三代对比
        w = [0.13, 0.16, 0.29, 0.30, 0.12]
    total, floor = sum(w), Cm(1.3)
    widths = [max(int(usable * x / total), floor) for x in w]
    scale = usable / sum(widths)
    widths = [int(x * scale) for x in widths]
    tblpr = table._element.tblPr
    for old in tblpr.findall(qn("w:tblLayout")):
        tblpr.remove(old)
    lay = OxmlElement("w:tblLayout")
    lay.set(qn("w:type"), "fixed")
    tblpr.append(lay)
    for old in tblpr.findall(qn("w:tblW")):
        tblpr.remove(old)
    tw = OxmlElement("w:tblW")
    tw.set(qn("w:w"), str(int(sum(widths) / 635)))
    tw.set(qn("w:type"), "dxa")
    tblpr.append(tw)
    grid = table._element.tblGrid
    for j, gc in enumerate(grid.findall(qn("w:gridCol"))[:n]):
        gc.set(qn("w:w"), str(int(widths[j] / 635)))
    for row in table.rows:
        for j, c in enumerate(row.cells[:n]):
            c.width = widths[j]


def style_styles(doc):
    for st in doc.styles:
        try:
            f = st.font
        except AttributeError:
            continue
        f.name = FONT
        rpr = st.element.get_or_add_rPr()
        rfonts = rpr.find(qn("w:rFonts"))
        if rfonts is None:
            rfonts = OxmlElement("w:rFonts")
            rpr.insert(0, rfonts)
        for k in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
            rfonts.set(qn(k), FONT)
        for k in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
            if rfonts.get(qn(k)) is not None:
                del rfonts.attrib[qn(k)]
        if st.name.startswith("Heading") or st.name == "Title":
            f.color.rgb = RGBColor.from_string(HEAD)


LINK_COLOR = "1F5FA8"
NUM = r"\d+(?:\.\d+)*"
# "附录 2.7"、"附录 4、6、7"、"附录 2.7–2.11"
APP_RE = re.compile(r"附录 ?" + NUM + r"(?:\s*[、–]\s*" + NUM + r")*")
# "正文第 4 节"、"第 4、8 节"（"见第 4 节"为论文里的章节，不链接）
SEC_RE = re.compile(r"(?<![见》])(?:正文)?第 \d+(?:、\d+)* 节")


def heading_anchor(text):
    """正文"## 4 阵列…" → sec_4；"附录 4.4 …" → app_4_4。"""
    m = re.match(r"附录 (" + NUM + r")[　 ]", text)
    if m:
        return "app_" + m.group(1).replace(".", "_")
    m = re.match(r"(\d+) \S", text)
    if m:
        return "sec_" + m.group(1)
    return None


def add_bookmarks(doc):
    anchors, bid = set(), 90000
    for p in doc.paragraphs:
        if not p.style.name.startswith("Heading"):
            continue
        name = heading_anchor(p.text.strip())
        if not name or name in anchors:
            continue
        anchors.add(name)
        start = OxmlElement("w:bookmarkStart")
        start.set(qn("w:id"), str(bid))
        start.set(qn("w:name"), name)
        end = OxmlElement("w:bookmarkEnd")
        end.set(qn("w:id"), str(bid))
        ppr = p._p.find(qn("w:pPr"))
        if ppr is not None:
            ppr.addnext(start)
        else:
            p._p.insert(0, start)
        p._p.append(end)
        bid += 1
    return anchors


def resolve(kind, num, anchors):
    if kind == "sec":
        a = "sec_" + num
        return a if a in anchors else None
    parts = num.split(".")
    while parts:
        a = "app_" + "_".join(parts)
        if a in anchors:
            return a
        parts = parts[:-1]
    return None


def link_spans(text, anchors, missing):
    """返回 [(start, end, anchor)]：单个编号链接整段，列表中第一个编号连同"附录 / 第"一起链接，其余只链接编号。"""
    spans = []
    for kind, rx in (("app", APP_RE), ("sec", SEC_RE)):
        for m in rx.finditer(text):
            toks = list(re.finditer(NUM if kind == "app" else r"\d+", m.group(0)))
            for k, t in enumerate(toks):
                a = resolve(kind, t.group(0), anchors)
                if a is None:
                    missing.add(f"{kind} {t.group(0)}")
                    continue
                if len(toks) == 1:
                    s, e = m.start(), m.end()
                elif k == 0:
                    s, e = m.start(), m.start() + t.end()
                else:
                    s, e = m.start() + t.start(), m.start() + t.end()
                spans.append((s, e, a))
    spans.sort()
    out, last = [], -1
    for s, e, a in spans:
        if s >= last:
            out.append((s, e, a))
            last = e
    return out


def add_links(doc, anchors):
    """正文与附录里的"附录 X""第 N 节"改成可点击的内部链接（表格内同样处理）。"""
    missing, n = set(), 0
    body = doc.element.body
    for p in list(body.iter(qn("w:p"))):
        ps = p.find(qn("w:pPr") + "/" + qn("w:pStyle"))
        is_head = ps is not None and ps.get(qn("w:val"), "").startswith("Heading")
        first = True
        for r in [c for c in p if c.tag == qn("w:r")]:
            ts = r.findall(qn("w:t"))
            others = [c for c in r if c.tag not in (qn("w:rPr"), qn("w:t"))]
            if len(ts) != 1 or others:
                first = False
                continue
            text = ts[0].text or ""
            spans = link_spans(text, anchors, missing)
            if is_head:
                # 附录标题开头的"附录 X.Y"改为跳回正文第 X 节（指向自己的链接没有意义）
                m = re.match(r"附录 ?(\d+)", text) if first else None
                sec = f"sec_{m.group(1)}" if m else None
                spans = [(s, e, sec) for s, e, a in spans if s == 0 and sec in anchors][:1]
            first = False
            if not spans:
                continue
            rpr = r.find(qn("w:rPr"))
            pieces, pos = [], 0
            for s, e, a in spans:
                if s > pos:
                    pieces.append((text[pos:s], None))
                pieces.append((text[s:e], a))
                pos = e
            if pos < len(text):
                pieces.append((text[pos:], None))
            anchor_el = r
            for seg, a in pieces:
                nr = OxmlElement("w:r")
                if rpr is not None:
                    nr.append(copy.deepcopy(rpr))
                t = OxmlElement("w:t")
                t.set(qn("xml:space"), "preserve")
                t.text = seg
                nr.append(t)
                if a:
                    nrpr = nr.get_or_add_rPr()
                    for tag in ("w:color", "w:u"):
                        for old in nrpr.findall(qn(tag)):
                            nrpr.remove(old)
                    col = OxmlElement("w:color")
                    col.set(qn("w:val"), LINK_COLOR)
                    u = OxmlElement("w:u")
                    u.set(qn("w:val"), "single")
                    # rPr 子元素顺序：color、sz 之前；u 在 sz 之后。用 python-docx 的插入顺序保证合法。
                    nrpr._insert_color(col)
                    nrpr._insert_u(u)
                    h = OxmlElement("w:hyperlink")
                    h.set(qn("w:anchor"), a)
                    h.set(qn("w:history"), "1")
                    h.append(nr)
                    el = h
                    n += 1
                else:
                    el = nr
                anchor_el.addnext(el)
                anchor_el = el
            p.remove(r)
    return n, missing


def convert(src, out, title, page_break_h1=False, small_sources=False):
    """Markdown → 按本仓库规范排版的 Word。page_break_h1：每个一级标题（第一个除外）前分页。"""
    src, out = Path(src), Path(out)
    tmp = out.with_name("_tmp_" + out.stem + ".docx")
    subprocess.run(
        ["pandoc", str(src), "-f", "gfm", "-t", "docx", "-o", str(tmp),
         "--resource-path", str(src.parent)],
        check=True,
    )
    doc = Document(str(tmp))
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
    for m in ("left_margin", "right_margin"):
        setattr(sec, m, Cm(1.9))
    sec.top_margin = sec.bottom_margin = Cm(1.8)
    usable = sec.page_width - sec.left_margin - sec.right_margin

    style_styles(doc)
    sizes = {"Title": 18, "Heading 1": 16, "Heading 2": 14, "Heading 3": 12}
    in_src = False
    for p in doc.paragraphs:
        if p.style.name.startswith("Heading"):
            in_src = small_sources and p.text.strip() == "来源"
        size = sizes.get(p.style.name, 8 if in_src else 10.5)
        if in_src and not p.style.name.startswith("Heading"):  # 来源列表行距收紧
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(1)
        note = p.text.startswith("标注：")  # 首页底部的标注说明用小字
        for r in p.runs:
            set_run_font(r, size=8 if note else size, color="5A6B7D" if note else None)
        for h in p._p.findall(qn("w:hyperlink")):  # 来源里的链接也设字体与语言
            for el in h.findall(qn("w:r")):
                set_run_font(Run(el, p), size=size)
    for p in doc.paragraphs:  # 代码块：等宽字体（中文仍为微软雅黑）、浅底、左对齐
        if p.style.name == "Source Code":
            for r in p.runs:
                set_run_font(r, size=8.5)
                for k in ("w:ascii", "w:hAnsi", "w:cs"):
                    r._element.rPr.find(qn("w:rFonts")).set(qn(k), "Consolas")
            shd = OxmlElement("w:shd")
            for k, v in (("w:val", "clear"), ("w:color", "auto"), ("w:fill", "F3F5F7")):
                shd.set(qn(k), v)
            p._p.get_or_add_pPr().append(shd)
            p.alignment = 0
    # 图片按页宽缩放
    max_h = Cm(14.5)  # 高图限高，避免一张图占满一页
    for shp in doc.inline_shapes:
        ratio = shp.height / shp.width
        w = int(usable)
        descr = shp._inline.docPr.get("descr") or ""
        for key, frac in SHRINK.items():  # 会议中屏压缩篇幅：指定图片按比例缩小
            if descr.endswith(key):
                w = int(usable * frac)
        if w * ratio > max_h:
            w = int(max_h / ratio)
        shp.width = w
        shp.height = int(w * ratio)
    for t in doc.tables:
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.style = doc.styles["Normal Table"] if "Normal Table" in [s.name for s in doc.styles] else t.style
        borders(t)
        fs = 8 if len(t.columns) >= 7 else 9
        set_widths(t, usable)
        for i, row in enumerate(t.rows):
            for c in row.cells:
                shade(c, HEAD if i == 0 else (ALT if i % 2 == 1 else "FFFFFF"))
                for p in c.paragraphs:
                    for r in p.runs:
                        if i == 0:
                            set_run_font(r, size=fs, bold=True, color="FFFFFF")
                        else:
                            set_run_font(r, size=fs)
    if page_break_h1:
        h1 = [p for p in doc.paragraphs if p.style.name == "Heading 1"]
        for p in h1[1:]:
            p.paragraph_format.page_break_before = True
    # 正文第 1 节、附录从新的一页开始；论文证据对照紧接调研汇总（会议中屏压缩版的附录也紧接正文）
    starts = ("1 为什么做",) if small_sources else ("附录 1　", "1 为什么做")
    for p in doc.paragraphs:
        if p.style.name.startswith("Heading") and p.text.startswith(starts):
            p.paragraph_format.page_break_before = True
    # 图片前一段（小标题、说明）与图片同页；标题与下一段同页
    paras = doc.paragraphs
    for prev, nxt in zip(paras, paras[1:]):
        prev_img = bool(prev._p.findall(".//" + qn("w:drawing")))
        if (nxt._p.findall(".//" + qn("w:drawing")) and not (small_sources and prev_img)) or prev.style.name.startswith("Heading"):
            prev.paragraph_format.keep_with_next = True  # 压缩版：连续两张图之间允许分页
    # 小表（≤ 10 行）不跨页，且与前一段（小标题、引导语）同页
    for t in doc.tables:
        if len(t.rows) > (6 if small_sources else 10):  # 压缩版：7 行以上的表允许跨页，减少页底空白
            continue
        for row in t.rows[:-1]:
            for c in row.cells:
                for p in c.paragraphs:
                    p.paragraph_format.keep_with_next = True
        prev = t._element.getprevious()
        if prev is not None and prev.tag == qn("w:p"):
            Paragraph(prev, None).paragraph_format.keep_with_next = True
    if not small_sources:  # 完整版：表格行不在行内拆页（跨页时整行移到下一页）
        for t in doc.tables:
            for row in t.rows:
                trPr = row._tr.get_or_add_trPr()
                if trPr.find(qn("w:cantSplit")) is None:
                    trPr.append(OxmlElement("w:cantSplit"))
    anchors = add_bookmarks(doc)
    n_links, missing = add_links(doc, anchors)
    print(f"  链接 {n_links} 个；书签 {len(anchors)} 个；未找到目标：{sorted(missing) or '无'}")
    doc.core_properties.title = title
    doc.core_properties.author = ""
    doc.core_properties.language = "zh-CN"
    doc.save(str(out))
    tmp.unlink()
    print(out)


def main():
    for k, (src, title) in enumerate(DOCS):
        # 两份交付版都压到 30 页以内（会议 12-18、耳机 12-22），来源列表用 8 号字；完整版另存（完整版）文件
        convert(src, src.with_suffix(".docx"), title, small_sources=True)


if __name__ == "__main__":
    sys.exit(main())
