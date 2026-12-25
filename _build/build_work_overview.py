"""工作总览：Markdown → Word（横向 A4，沿用技术方案的排版规范，按表设置列宽）。

用法：python _build/build_work_overview.py
输入：00_工作总览.md
输出：00_工作总览.docx
"""
import re
import sys
import tempfile
from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_mic_topic_docx import convert  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "00_工作总览.md"
# 表头首格 + 列数 → 各列宽度（cm，合计 26.5）
WIDTHS = {
    ("项目", 6): [3.4, 4.6, 5.0, 5.0, 4.3, 4.2],
    ("时间", 5): [2.4, 5.0, 6.8, 5.7, 6.6],
    ("步骤", 3): [5.0, 11.5, 10.0],
    ("旧材料", 3): [8.5, 10.5, 7.5],
}


def main():
    out = SRC.with_suffix(".docx")
    # Word 会单独下载打开，指向仓库文件的相对链接改成纯文字
    text = re.sub(r"\[([^\]]+)\]\(<[^>]+>\)", r"\1", SRC.read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td) / SRC.name
        tmp.write_text(text, encoding="utf-8")
        convert(tmp, out, "工作总览")
    doc = Document(str(out))
    for sec in doc.sections:
        sec.orientation = WD_ORIENT.LANDSCAPE
        sec.page_width, sec.page_height = Cm(29.7), Cm(21.0)
        sec.left_margin = sec.right_margin = Cm(1.6)
        sec.top_margin = sec.bottom_margin = Cm(1.5)
    for t in doc.tables:
        w = WIDTHS[(t.rows[0].cells[0].text.strip(), len(t.columns))]
        t.autofit = False
        grid = t._tbl.tblGrid.findall(qn("w:gridCol"))
        for g, c in zip(grid, w):
            g.set(qn("w:w"), str(int(Cm(c).twips)))
        tw = t._tbl.tblPr.find(qn("w:tblW"))
        if tw is not None:
            tw.set(qn("w:type"), "dxa")
            tw.set(qn("w:w"), str(int(Cm(sum(w)).twips)))
        for r in t.rows:
            for cell, c in zip(r.cells, w):
                cell.width = Cm(c)
                for p in cell.paragraphs:
                    for run in p.runs:
                        run.font.size = Pt(9)
    doc.save(str(out))
    print("saved", out.name)


if __name__ == "__main__":
    main()
