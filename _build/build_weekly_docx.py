"""周报合集：记录/周报/第NN周*.md → 一个 Word（每周一页起）。文件名含"进行中"的周不收入。

用法：python _build/build_weekly_docx.py
输出：记录/周报/周报合集（第1–N周）.docx
"""
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_mic_topic_docx import convert  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "记录" / "周报"


def main():
    weeks = sorted(w for w in DIR.glob("第[0-9][0-9]周*.md") if "进行中" not in w.name)
    n = int(re.match(r"第(\d+)周", weeks[-1].name).group(1))
    parts = []
    for w in weeks:
        text = w.read_text(encoding="utf-8").strip()
        parts.append(text)
    with tempfile.TemporaryDirectory() as td:
        src = Path(td) / "weekly.md"
        src.write_text("\n\n".join(parts) + "\n", encoding="utf-8")
        out = DIR / f"周报合集（第1–{n}周）.docx"
        convert(src, out, f"实习周报（第 1–{n} 周）", page_break_h1=True)


if __name__ == "__main__":
    sys.exit(main())
