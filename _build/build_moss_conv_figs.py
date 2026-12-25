"""MOSS“线性层 + 重排”总结 Word 的三张图。用法：python _build/build_moss_conv_figs.py <输出目录>"""
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "Noto Sans CJK SC", "WenQuanYi Zen Hei", "SimHei"]
NAVY, INK, GRAY = "#134074", "#24303C", "#5B6B7B"
FILL = ["#DCE8F5", "#FBE3CC", "#D6EDDF"]; EDGE = ["#2F6DB5", "#D9822B", "#2E8B57"]
ORANGE, BLUE = "#D9822B", "#2F6DB5"
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)


def canvas(h, xl, yl):
    f, ax = plt.subplots(figsize=(6.85, h)); ax.set_xlim(*xl); ax.set_ylim(*yl); ax.axis("off"); f.subplots_adjust(0, 0, 1, 1); return f, ax


def box(ax, x, y, w, h, t, i, fs=10, a=1.0):
    ax.add_patch(Rectangle((x, y), w, h, fc=FILL[i], ec=EDGE[i], lw=1.3, alpha=a))
    ax.text(x + w / 2, y + h / 2, t, ha="center", va="center", fontsize=fs, color=INK)


def arrow(ax, x0, x1, y, t, c=GRAY):
    ax.annotate("", (x1, y), (x0, y), arrowprops=dict(arrowstyle="->", color=c, lw=1.5))
    ax.text((x0 + x1) / 2, y + 0.18, t, ha="center", va="bottom", fontsize=9.5, color=NAVY, fontweight="bold")


def save(f, name):
    f.savefig(out / name, dpi=220, bbox_inches="tight", pad_inches=0.04); plt.close(f)


# 图 1：线性层 + 重排
f, ax = canvas(1.75, (0, 20.7), (0.1, 4.0))
for i, c in enumerate("abc"):
    y = 2.7 - i * 1.25
    box(ax, 0, y, 2.2, 0.9, f"位置 {i + 1}", i)
    arrow(ax, 2.35, 4.15, y + 0.33, "线性层" if i == 0 else "")
    for j in range(4):
        box(ax, 4.3 + j, y, 1, 0.9, f"{c}{j + 1}", i)
        box(ax, 11.0 + (i * 4 + j) * 0.8, 1.45, 0.8, 0.9, f"{c}{j + 1}", i, 9)
arrow(ax, 8.6, 10.7, 1.9, "重排")
ax.text(9.65, 1.6, "只换顺序", ha="center", va="top", fontsize=9, color=GRAY)
ax.text(11.0, 2.65, "输出波形：12 个点，首尾相接", fontsize=9.5, color=INK, va="bottom")
ax.annotate("", (20.6, 1.1), (11.0, 1.1), arrowprops=dict(arrowstyle="->", color=GRAY, lw=1.2))
ax.text(15.8, 0.95, "时间", ha="center", va="top", fontsize=9, color=GRAY)
save(f, "rearrange.png")

# 图 2：重叠与不重叠
f, ax = canvas(1.75, (0, 20.7), (0.75, 4.6))
s, x0 = 4.0, 6.2
for i in (0, 2):
    box(ax, x0 + i * s, 2.4, 6, 0.75, f"位置 {i + 1} 的输出", i, 9.5)
box(ax, x0 + s, 3.2, 6, 0.75, "位置 2 的输出", 1, 9.5)
for i in (1, 2):
    ax.add_patch(Rectangle((x0 + i * s, 2.3), 2, 1.75, fc="#C8452D", alpha=0.16, ec="none"))
    ax.text(x0 + i * s + 1, 4.08, "重叠", ha="center", va="bottom", fontsize=9, color="#B03A24")
for i in range(3):
    box(ax, x0 + i * s, 0.95, 4, 0.75, f"位置 {i + 1} 的输出", i, 9.5)
for y, a, b in ((3.2, "普通转置卷积", "核长 6 > 步长 4，重叠相加"), (1.3, "MOSS", "核长 4 = 步长 4，首尾相接")):
    ax.text(0, y + 0.1, a, fontsize=10.5, fontweight="bold", color=NAVY, va="bottom")
    ax.text(0, y - 0.05, b, fontsize=8.8, color=GRAY, va="top")
save(f, "overlap.png")

# 图 3：每一级输出多少个数（1 秒语音）
A = [("码本 + 上采样", 50, 1536), ("上采样 ×8", 400, 768), ("上采样 ×5", 2000, 384), ("上采样 ×4", 8000, 192), ("上采样 ×3", 24000, 96), ("输出波形", 24000, 1)]
B = [("码本解码", 12.5, 768), ("第 1 段", 50, 768), ("第 2 段", 100, 768), ("第 3 段", 200, 768), ("第 4 段", 400, 240), ("输出波形", 96000, 1)]
f, axs = plt.subplots(1, 2, figsize=(6.85, 2.5), sharex=True)
for ax, rows, c, t in ((axs[0], A, ORANGE, "Qwen3-TTS：卷积一级级放大"), (axs[1], B, BLUE, "MOSS：线性层 + 重排")):
    v = [a * b / 1e4 for _, a, b in rows]
    ax.barh(range(len(v)), v, color=c, height=0.56)
    for i, ((_, a, b), x) in enumerate(zip(rows, v)):
        ax.text(x + 6, i, f"{a:g} × {b} ≈ {x:.0f} 万", va="center", fontsize=8.6, color=INK, fontweight="bold" if x == max(v) else "normal")
    ax.set_yticks(range(len(v)), [r[0] for r in rows], fontsize=9, color=INK); ax.invert_yaxis()
    ax.set_title(t, fontsize=10.5, fontweight="bold", color=NAVY, loc="left", pad=6)
    ax.set_xlim(0, 390); ax.set_xticks([0, 100, 200]); ax.tick_params(axis="x", labelsize=8, colors=GRAY, length=0); ax.tick_params(axis="y", length=0)
    ax.grid(axis="x", color="#E3E8ED", lw=0.8); ax.set_axisbelow(True)
    for k in ("top", "right", "bottom", "left"): ax.spines[k].set_visible(False)
f.supxlabel("每一级输出的数据量（长度 × 通道，万个数，1 秒语音）", fontsize=8.8, color=GRAY, y=0.03)
f.tight_layout(w_pad=1.2)
save(f, "memory.png")
