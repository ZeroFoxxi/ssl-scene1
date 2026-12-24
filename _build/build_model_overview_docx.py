"""模型方法与数据集说明：Markdown → Word（沿用技术方案的排版规范），再按表头给各表设列宽。

用法：python _build/build_model_overview_docx.py
输入：记录/模型方法与数据集说明（会议中屏与耳机）.md
输出：同名 .docx
"""
import sys
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_mic_topic_docx import convert  # noqa: E402

SRC = Path(__file__).resolve().parents[1] / "记录" / "模型方法与数据集说明（会议中屏与耳机）.md"
WIDTHS = {  # 表头 → 各列占比
    ("项目", "模型", "方法", "数据", "来源"): [0.14, 0.16, 0.29, 0.22, 0.19],
}


def main():
    out = SRC.with_suffix(".docx")
    convert(SRC, out, "声源定位小网络：模型、方法、数据、来源")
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
    doc.save(str(out))
    print(f"列宽已设 {done} / {len(doc.tables)} 个表：{out}")


if __name__ == "__main__":
    main()
