"""用 md 模板 + 生成的表（_out_tts_tables.md）拼出 TTS 算子分析 md，保证与 Excel 同源。

运行（先跑 build_tts_operator_xlsx.py）：python _build/build_tts_operator_md.py
输出：03_TTS大模型/算子分析/TTS大模型推理算子分析.md
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
from tts_operator_data import OPS, USE, PARAMS  # noqa: E402
import tts_compute_estimate as CE  # noqa: E402


def why_flow():
    comp = {n: (parts, tot) for n, parts, tot in CE.rows()}
    cv_parts, cv_tot = comp["CosyVoice3"]
    dit = dict(cv_parts)["Flow matching：DiT × 20 次"]
    llm = dict(cv_parts)["LLM 自回归（25 步）"]
    q_parts, q_tot = comp["Qwen3-TTS-12Hz"]
    m_parts, m_tot = comp["MOSS-TTS-Nano"]
    tok = ["| 模型 | 语音 token 形式 | token / 秒 | 信息量（bit / 秒，估算） | 能否直接还原波形 | 声学细节在哪生成 | 最后一步 |", "|---|---|---|---|---|---|---|"]
    last = ["声码器（mel → 波形）", "codec 解码器一次前向", "tokenizer 解码器一次前向"]
    can = ["不能：只含内容与大致韵律", "能：codec 编码本身可重建波形", "能：codec 编码本身可重建波形"]
    for (name, form, n, bits, where), l, c in zip(CE.TOKENS, last, can):
        tok.append(f"| {name} | {form} | {n} | ≈{bits:.0f} | {c} | {where} | {l} |")
    def fmt(v):
        return f"{v:.2f}" if v < 1 else f"{v:.1f}"
    cmp_ = ["| 模型 | 模块 | GFLOPs / 秒音频 | 占比 |", "|---|---|---|---|"]
    for name, (parts, tot) in comp.items():
        for i, (k, v) in enumerate(parts):
            cmp_.append(f"| {name if i == 0 else ''} | {k} | {fmt(v)} | {100 * v / tot:.0f}% |")
        cmp_.append(f"| | **合计** | **{tot:.0f}** | |")
    q = dict(q_parts); m = dict(m_parts)
    return dict(
        tok_table="\n".join(tok), compute_table="\n".join(cmp_).replace("|  |", "| — |"),
        cv_tot=f"{cv_tot:.0f}", cv_dit=f"{dit:.0f}", cv_dit_share=f"{100 * dit / cv_tot:.0f}",
        cv_llm=f"{llm:.0f}", q_tot=f"{q_tot:.0f}", q_codec=f"{q['Codec 解码']:.0f}", q_mtp=f"{q['MTP 码本预测（187.5 步）']:.0f}",
        m_tot=f"{m_tot:.0f}", m_loc=f"{m['局部 transformer（212.5 次）']:.0f}",
        cv_bits=f"{CE.TOKENS[0][3]:.0f}", q_bits=f"{CE.TOKENS[1][3]:.0f}", m_bits=f"{CE.TOKENS[2][3]:.0f}",
        bit_ratio=f"{CE.TOKENS[1][3] / CE.TOKENS[0][3]:.0f}", flow_ratio=f"{cv_tot / q_tot:.0f}")


TPL = "_build/md_template_tts_operator.md"
TABLES = "_build/_out_tts_tables.md"
OUT = "03_TTS大模型/算子分析/TTS大模型推理算子分析.md"

parts = dict(re.findall(r"<!-- (\w+) -->\n(.*?)\n\n", open(TABLES, encoding="utf-8").read() + "\n\n", re.S))
s = open(TPL, encoding="utf-8").read()
for k, v in parts.items():
    s = s.replace("{{%s}}" % k, v)
for k, v in why_flow().items():
    s = s.replace("{{%s}}" % k, v)
s = s.replace("{{PARAMS}}", "\n".join(f"- **{m}**：{t}。{d}。" for m, _, t, d in PARAMS))
s = s.replace("{{N}}", str(len(OPS)))
for j in range(3):
    s = s.replace("{{U%d}}" % j, str(USE[j]))
assert "{{" not in s, re.findall(r"\{\{\w+\}\}", s)
open(OUT, "w", encoding="utf-8").write(s)
print("saved", OUT)
