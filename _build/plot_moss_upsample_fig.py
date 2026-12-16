"""讲解图：卷积声码器逐级放大 vs MOSS 线性层 + 重排（1 秒音频各级数据量）。"""
import os
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "Noto Sans CJK SC", "WenQuanYi Zen Hei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False

OUT = Path(__file__).resolve().parents[1] / "03_TTS大模型" / "算子分析" / "图" / ("MOSS上采样对比_无标题.png" if os.environ.get("NO_TITLE") else "MOSS上采样对比.png")

INK, MUTED, GRID = "#1F2937", "#6B7280", "#E5E7EB"
C_CONV, C_MOSS, C_HI = "#D9822B", "#2F6DB5", "#C0392B"

# 每级输出：(标签, 长度 × 通道, 元素数)
CONV = [  # Qwen3-TTS-12Hz codec 解码器（24 kHz）
    ("码本 + 上采样 ×4", "50 × 1536", 50 * 1536),
    ("上采样 ×8", "400 × 768", 400 * 768),
    ("上采样 ×5", "2000 × 384", 2000 * 384),
    ("上采样 ×4", "8000 × 192", 8000 * 192),
    ("上采样 ×3", "24000 × 96", 24000 * 96),
    ("输出波形", "24000 × 1", 24000),
]
MOSS = [  # MOSS-Audio-Tokenizer-Nano 解码器（48 kHz 双声道）
    ("码本解码", "12.5 × 768", int(12.5 * 768)),
    ("重排 ×4 + Transformer", "50 × 768", 50 * 768),
    ("重排 ×2 + Transformer", "100 × 768", 100 * 768),
    ("重排 ×2 + Transformer", "200 × 768", 200 * 768),
    ("重排 ×2 + Transformer", "400 × 240", 400 * 240),
    ("重排 ×240 → 波形", "96000 × 1", 96000),
]

fig = plt.figure(figsize=(13.33, 7.5), dpi=150)
fig.patch.set_facecolor("white")
if not os.environ.get('NO_TITLE'):
    fig.text(0.04, 0.94, "MOSS 不逐级放大到采样率：每个位置一次输出 240 个采样点，再直接拼成波形，中间数据始终很小",
         fontsize=17, fontweight="bold", color=INK, va="center")

NO_PIPE = bool(os.environ.get('NO_TITLE'))  # PPT 版：流程条在前一页，单独去掉
if not NO_PIPE:
    # ---- 上：TTS 两步流程
    ax0 = fig.add_axes([0.04, 0.70, 0.92, 0.17]); ax0.axis("off"); ax0.set_xlim(0, 100); ax0.set_ylim(0, 10)
    boxes = [(0, 11, "文本", "#F3F4F6", INK), (16, 17, "声学模型\n（我们之前的模型）", "#E8F1E4", INK),
             (38, 17, "Mel 频谱\n约 100 帧/秒 × 80", "#F3F4F6", INK), (60, 15, "声码器", "#FDEBD0", C_HI),
             (80, 20, "波形\n8 kHz：8000 点/秒", "#F3F4F6", INK)]
    for x, w, t, fc, tc in boxes:
        ax0.add_patch(FancyBboxPatch((x, 3), w, 5.5, boxstyle="round,pad=0.2,rounding_size=0.8",
                                     fc=fc, ec=C_HI if tc == C_HI else "#9CA3AF", lw=2 if tc == C_HI else 1))
        ax0.text(x + w / 2, 5.75, t, ha="center", va="center", fontsize=12.5, color=tc,
                 fontweight="bold" if tc == C_HI else "normal")
    for x0, x1 in [(11.4, 15.6), (33.4, 37.6), (55.4, 59.6), (75.4, 79.6)]:
        ax0.annotate("", xy=(x1, 5.75), xytext=(x0, 5.75), arrowprops=dict(arrowstyle="->", color=MUTED, lw=1.5))
    ax0.text(67.5, 0.6, "帧率 → 采样率：MOSS 的做法用在这一步", ha="center", fontsize=11.5, color=C_HI)




def panel(rect, data, color, title, note, hi=True):
    ax = fig.add_axes(rect)
    vals = [v / 1e4 for *_, v in data]
    y = list(range(len(data)))[::-1]
    imax = max(range(len(vals)), key=vals.__getitem__)
    ax.barh(y, vals, height=0.62, color=[C_HI if (hi and i == imax) else color for i in range(len(vals))])
    for yi, (lab, shp, _), v in zip(y, data, vals):
        ax.text(-3, yi, lab, ha="right", va="center", fontsize=11, color=INK)
        ax.text(v + 3, yi, f"{shp}  ≈ {v:.0f} 万", ha="left", va="center", fontsize=10.5, color=INK)
    ax.set_xlim(0, 300); ax.set_ylim(-0.7, len(data) - 0.3)
    ax.set_yticks([]); ax.set_xticks([0, 100, 200, 300])
    ax.tick_params(axis="x", colors=MUTED, labelsize=9)
    ax.grid(axis="x", color=GRID, lw=0.8); ax.set_axisbelow(True)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color("#D1D5DB")
    ax.set_xlabel("每级输出的数据量（1 秒音频，万个数）", fontsize=9.5, color=MUTED)
    ax.set_title(title, loc="left", fontsize=13.5, fontweight="bold", color=color, pad=26, x=-0.42)
    ax.text(-0.42, 1.0, note, transform=ax.transAxes, fontsize=10.5, color=MUTED, va="bottom")


panel([0.155, 0.13, 0.30, 0.42], CONV, C_CONV, "卷积声码器：一级级放大（Qwen3-TTS codec，24 kHz）",
      "越往后越长，最后一级 24000 长 × 96 通道，最大 ≈ 230 万个数")
panel([0.655, 0.13, 0.30, 0.42], MOSS, C_MOSS, "MOSS：算到每秒 400 个位置就停，最后重排（48 kHz 双声道）",
      "400 × 240 = 96000 点，重排只换排列不计算；内部最大是注意力矩阵 ≈ 64 万", hi=False)

fig.text(0.04, 0.025, "数据来源：两模型官方 config 与源码，按 1 秒音频估算。MOSS 左右声道交织为一路，每秒 96000 点。"
         "“线性层 + 重排”等价于核长 = 步长的转置卷积（1 维 PixelShuffle）。",
         fontsize=9.5, color=MUTED)
OUT.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(OUT, dpi=150, facecolor="white")
print("saved", OUT)
