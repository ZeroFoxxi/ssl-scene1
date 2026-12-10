"""用 md 模板 + 生成的表（_out_tts_tables.md）拼出 TTS 算子分析 md，保证与 Excel 同源。

运行（先跑 build_tts_operator_xlsx.py）：python _build/build_tts_operator_md.py
输出：03_TTS大模型/算子分析/TTS大模型推理算子分析.md
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
from tts_operator_data import OPS, USE, PARAMS  # noqa: E402

TPL = "_build/md_template_tts_operator.md"
TABLES = "_build/_out_tts_tables.md"
OUT = "03_TTS大模型/算子分析/TTS大模型推理算子分析.md"

parts = dict(re.findall(r"<!-- (\w+) -->\n(.*?)\n\n", open(TABLES, encoding="utf-8").read() + "\n\n", re.S))
s = open(TPL, encoding="utf-8").read()
for k, v in parts.items():
    s = s.replace("{{%s}}" % k, v)
s = s.replace("{{PARAMS}}", "\n".join(f"- **{m}**：{t}。{d}。" for m, _, t, d in PARAMS))
s = s.replace("{{N}}", str(len(OPS)))
for j in range(3):
    s = s.replace("{{U%d}}" % j, str(USE[j]))
assert "{{" not in s, re.findall(r"\{\{\w+\}\}", s)
open(OUT, "w", encoding="utf-8").write(s)
print("saved", OUT)
