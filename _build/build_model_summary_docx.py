"""模型、方法、数据、来源汇总：Markdown → Word（沿用技术方案的排版规范），再按表头给各表设列宽。

用法：python _build/build_model_summary_docx.py
输入：记录/阶段小结/模型方法数据来源汇总（声源定位与TTS）.md
输出：同名 .docx
"""
import sys
from pathlib import Path

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_mic_topic_docx import convert, set_run_font  # noqa: E402
from docx.text.run import Run  # noqa: E402

SRC = Path(__file__).resolve().parents[1] / "记录" / "阶段小结" / "模型方法数据来源汇总（声源定位与TTS）.md"
WIDTHS = {  # 表头 → 各列占比
    ("模型", "方法", "训练数据来源", "模型代码来源", "参考论文"): [0.13, 0.17, 0.28, 0.18, 0.24],
    ("模型", "方法", "数据", "来源", "参考论文"): [0.18, 0.27, 0.22, 0.17, 0.16],
    ("名称", "用在哪里", "地址"): [0.30, 0.32, 0.38],
}


def main():
    out = SRC.with_suffix(".docx")
    convert(SRC, out, "模型、方法、数据、来源汇总")
    doc = Document(str(out))
    sec = doc.sections[0]
    usable = sec.page_width - sec.left_margin - sec.right_margin
    done = 0
    for t in doc.tables:
        head = tuple(c.text.strip() for c in t.rows[0].cells)
        fr = next((v for k, v in WIDTHS.items() if head[:len(k)] == k and len(v) == len(head)), None)
        if fr is None:
            print("未设列宽：", head); continue
        w = [int(usable * f) for f in fr]
        tw = t._element.tblPr.find(qn("w:tblW")); tw.set(qn("w:w"), str(int(sum(w) / 635)))
        for j, gc in enumerate(t._element.tblGrid.findall(qn("w:gridCol"))):
            gc.set(qn("w:w"), str(int(w[j] / 635)))
        for row in t.rows:
            for j, c in enumerate(row.cells):
                c.width = w[j]
        done += 1
        if head[-1] == "参考论文":  # 论文列：每篇一行（“；”处换行），避免英文名被从中间断开
            for c in t.columns[-1].cells[1:]:
                for p in c.paragraphs:
                    for el in p._p.findall(qn("w:r")):
                        tx = el.find(qn("w:t"))
                        if tx is not None and tx.text and tx.text.startswith("；"):
                            tx.text = tx.text[1:]
                            tx.addprevious(OxmlElement("w:br"))
        fs = next((r.font.size for c in t.rows[-1].cells for p in c.paragraphs for r in p.runs if r.font.size), None)
        for row in t.rows:  # 表里的链接与正文同字号（pandoc 的链接样式会把字号放大）
            for c in row.cells:
                for p in c.paragraphs:
                    for h in p._p.findall(qn("w:hyperlink")):
                        for el in h.findall(qn("w:r")):
                            set_run_font(Run(el, p), size=fs.pt if fs else None)
    doc.save(str(out))
    print(f"列宽已设 {done} / {len(doc.tables)} 个表：{out}")


if __name__ == "__main__":
    main()
