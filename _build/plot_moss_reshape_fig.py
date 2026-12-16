"""讲解图：线性层 + 重排的小例子，以及与普通转置卷积（输出有重叠）的区别。"""
import os
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "Noto Sans CJK SC", "WenQuanYi Zen Hei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False

OUT = Path(__file__).resolve().parents[1] / "03_TTS大模型" / "算子分析" / "图" / ("MOSS重排示意_无标题.png" if os.environ.get("NO_TITLE") else "MOSS重排示意.png")
INK, MUTED = "#1F2937", "#6B7280"
POS = ["#2F6DB5", "#D9822B", "#2E8B57"]          # 位置 1 / 2 / 3 各一色，全图一致
LIGHT = ["#DCE8F6", "#F9E3CC", "#D5EEDF"]

fig = plt.figure(figsize=(13.33, 7.5), dpi=150)
if not os.environ.get('NO_TITLE'):
    fig.text(0.04, 0.94, "“线性层 + 重排”：每个位置一次算出一段采样点，再按顺序首尾相接；等价于核长 = 步长的转置卷积",
         fontsize=16, fontweight="bold", color=INK, va="center")
ax = fig.add_axes([0.03, 0.05, 0.94, 0.83]); ax.axis("off"); ax.set_xlim(0, 100); ax.set_ylim(0, 60)


def cell(x, y, w, h, t, fc, ec, alpha=1.0, fs=11):
    ax.add_patch(Rectangle((x, y), w, h, fc=fc, ec=ec, lw=1.3, alpha=alpha))
    if t:
        ax.text(x + w / 2, y + h / 2, t, ha="center", va="center", fontsize=fs, color=INK)


def arrow(x0, y0, x1, y1, t=None):
    ax.annotate("", xy=(x1, y1), xytext=(x0, y0), arrowprops=dict(arrowstyle="->", color=MUTED, lw=1.6))
    if t:
        ax.text((x0 + x1) / 2, y0 + 1.0, t, ha="center", va="bottom", fontsize=10.5, color=MUTED)


# ---------------- ① 小例子
ax.text(0, 57.5, "① 小例子：3 个位置，每个位置用线性层算出 4 个点", fontsize=13.5, fontweight="bold", color=INK)
for i in range(3):
    y = 47 - i * 6.5
    cell(1, y, 7, 4.5, f"位置 {i + 1}", LIGHT[i], POS[i])
    arrow(8.5, y + 2.25, 13.5, y + 2.25, "线性层" if i == 0 else None)
    for j in range(4):
        cell(14 + j * 4, y, 4, 4.5, f"{'abc'[i]}{j + 1}", LIGHT[i], POS[i])
arrow(31.5, 40.75, 37.5, 40.75, "重排")
ax.text(34.5, 39.3, "只换顺序\n不计算", ha="center", va="top", fontsize=10, color=MUTED)
ax.text(38.5, 47, "输出波形：12 个点，按时间顺序首尾相接", fontsize=10.5, color=MUTED)
for k in range(12):
    i, j = divmod(k, 4)
    cell(38.5 + k * 4.6, 38.5, 4.6, 4.5, f"{'abc'[i]}{j + 1}", LIGHT[i], POS[i])
ax.annotate("", xy=(93.7, 36.5), xytext=(38.5, 36.5), arrowprops=dict(arrowstyle="->", color=MUTED, lw=1.2))
ax.text(66, 35.6, "时间", ha="center", va="top", fontsize=10, color=MUTED)
ax.text(38.5, 31.5, "MOSS 实际：每秒 400 个位置 × 每个 240 点 = 96000 点（48 kHz × 2 声道）",
        fontsize=11.5, color=INK, fontweight="bold")

# ---------------- ② 与普通转置卷积的区别
ax.text(0, 25, "② 和普通声码器里的转置卷积有什么不同", fontsize=13.5, fontweight="bold", color=INK)
U = 3.3   # 每个点的宽度


def row(y, kernel, stride, title, note):
    ax.text(0, y + 2.6, title, fontsize=11.5, color=INK, va="center")
    ax.text(0, y - 0.4, note, fontsize=10, color=MUTED, va="center")
    for i in range(3):
        x0 = 38.5 + i * stride * U
        dy = (i % 2) * 3.6 if kernel > stride else 0
        cell(x0, y + dy, kernel * U, 3.2, f"位置 {i + 1} 的输出", LIGHT[i], POS[i],
             alpha=0.75 if kernel > stride else 1.0, fs=10)


row(11, 6, 4, "普通转置卷积：核长 6 > 步长 4", "相邻两段有重叠，重叠处相加，衔接平滑")
row(3, 4, 4, "MOSS：核长 = 步长 = 4（线性层 + 重排）", "各段不重叠、首尾相接；衔接靠前面看得到上下文的 Transformer")
for a in (4, 8):         # 标出重叠区（核 6、步长 4：每段与下一段重叠 2 个点）
    xa, xb = 38.5 + a * U, 38.5 + (a + 2) * U
    ax.add_patch(Rectangle((xa, 10.6), xb - xa, 8.4, fc="#C0392B", ec="none", alpha=0.12))
    ax.text((xa + xb) / 2, 19.4, "重叠", ha="center", fontsize=10, color="#C0392B")

fig.text(0.04, 0.02, "来源：MOSS-Audio-Tokenizer-Nano 源码 PatchedPretransform.decode（reshape + permute）。"
         "图中为示意，点数取小值便于看清。", fontsize=9.5, color=MUTED)
OUT.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(OUT, dpi=150, facecolor="white")
print("saved", OUT)
