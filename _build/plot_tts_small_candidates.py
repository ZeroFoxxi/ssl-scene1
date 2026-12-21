"""画 TTS 小模型候选的图：参数构成（标称 vs 实际）、效果 vs 大小、三张逐层 workflow（flow 模块浅紫底）。

运行：python _build/plot_tts_small_candidates.py
输出：03_TTS大模型/选型调研/图/小模型_参数构成.png、小模型_效果.png、workflow_<模型>.png
"""
import os
import sys
import textwrap
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Rectangle, Patch

sys.path.insert(0, os.path.dirname(__file__))
from tts_small_candidates_data import MODELS, QUALITY, CAT_NAME, WORKFLOW_SMALL, totals  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "03_TTS大模型", "选型调研", "图")
os.makedirs(OUT, exist_ok=True)
for name in ["Microsoft YaHei", "Noto Sans CJK SC", "WenQuanYi Zen Hei", "SimHei"]:
    if any(name in f.name for f in font_manager.fontManager.ttflist):
        plt.rcParams["font.family"] = name
        break
plt.rcParams["axes.unicode_minus"] = False

INK, INK2, GRID = "#1f1f1f", "#6b6b6b", "#e3e3e3"
CAT_COLOR = {"whole": "#5C7FA3", "lm": "#134074", "flow": "#7B4FA0", "dec": "#2A9D8F", "ref": "#B9C0CA"}
# 分组：对照 / 能克隆的候选 / 只有预设音色的候选
GROUPS = [
    ("对照", ["Qwen3-TTS-12Hz-0.6B", "CosyVoice3-0.5B", "CosyVoice-300M-SFT", "MOSS-TTS-Nano"]),
    ("能克隆新音色", ["CuteTTS-distill", "M5-TTS", "Hojo-TTS-Light V2", "ZipVoice-Distill"]),
    ("只有预设音色", ["Libra-TTS", "Hojo-TTS-Light-40M-V2", "Kokoro-82M-v1.1-zh"]),
]
ORDER = [n for _, g in GROUPS for n in g]
QUAL_ORDER = ["Qwen3-TTS-12Hz-0.6B", "CosyVoice3-0.5B", "MOSS-TTS-Nano", "CuteTTS-distill", "M5-TTS", "Hojo-TTS-Light V2", "ZipVoice-Distill"]

# ---------------------------------------------------------------- 图 1：参数构成
rows = []          # (y, name or None, group title)
y = 0.0
for gi, (gname, members) in enumerate(reversed(GROUPS)):
    for n in reversed(members):
        rows.append((y, n)); y += 1
    rows.append((y - 0.25, "#" + gname)); y += 0.9
H_ = y
fig, ax = plt.subplots(figsize=(10.5, 0.42 * H_ + 0.9))
for y, n in rows:
    if n.startswith("#"):
        ax.text(-0.43, y, n[1:], va="center", ha="left", fontsize=10, fontweight="bold", color="#134074")
        continue
    x = 0.0
    for cat in ["whole", "lm", "flow", "dec", "ref"]:
        v = sum(p[2] for p in MODELS[n]["parts"] if p[1] == cat) / 1000
        if v > 0:
            ax.barh(y, v, left=x, height=0.62, color=CAT_COLOR[cat], edgecolor="white", linewidth=1.5)
            x += v
    s_, f_ = totals(n)
    label = f"合成 {s_/1000:.2f}B / 全部 {f_/1000:.2f}B" if abs(s_ - f_) > 1 else f"{f_/1000:.2f}B"
    if MODELS[n]["sr"] != "24 kHz 单声道":
        label += f"（{MODELS[n]['sr']}）"
    ax.text(x + 0.012, y, label, va="center", ha="left", fontsize=8.8, color=INK,
            bbox=dict(boxstyle="square,pad=0.15", facecolor="white", edgecolor="none"))
    ax.text(-0.012, y + 0.14, n, va="center", ha="right", fontsize=9.3, color=INK,
            fontweight="bold" if MODELS[n]["role"] == "候选" else "normal")
    ax.text(-0.012, y - 0.21, "标称 " + MODELS[n]["nominal"], va="center", ha="right", fontsize=7.6, color=INK2)
for xv, lab in [(0.3, "0.3B"), (0.5, "0.5B 上限")]:
    ax.axvline(xv, color="#C0392B" if xv == 0.5 else "#E59866", lw=1.2, ls="--", zorder=0)
    ax.text(xv, H_ - 0.55, lab, ha="center", va="bottom", fontsize=8.5, color="#C0392B" if xv == 0.5 else "#B9770E")
ax.set_xlim(0, 1.4)
ax.set_ylim(-0.6, H_ - 0.2)
ax.set_yticks([])
ax.set_xlabel("参数量（B）", fontsize=9, color=INK2)
ax.tick_params(axis="x", labelsize=8.5, colors=INK2)
for sp in ["top", "right", "left"]:
    ax.spines[sp].set_visible(False)
ax.spines["bottom"].set_color(GRID)
ax.grid(axis="x", color=GRID, lw=0.6, zorder=0)
ax.set_axisbelow(True)
ax.legend(handles=[Patch(color=CAT_COLOR[c], label=CAT_NAME[c]) for c in ["lm", "flow", "dec", "ref", "whole"]],
          loc="lower right", fontsize=8, frameon=False)
fig.subplots_adjust(left=0.27, right=0.98, top=0.97, bottom=0.07)
fig.savefig(f"{OUT}/小模型_参数构成.png", dpi=200, facecolor="white")
plt.close(fig)

# ---------------------------------------------------------------- 图 2：效果（CER）与大小
fig, axes = plt.subplots(1, 2, figsize=(10.5, 3.9), gridspec_kw={"wspace": 0.55})
names = QUAL_ORDER
for k, (metric, idx, xlabel, better) in enumerate([("CER", 0, "中文字错误率 CER（%，越低越好）", "low"),
                                                   ("SIM", 1, "音色相似度 SIM（越高越好）", "high")]):
    ax = axes[k]
    vals = [(n, QUALITY[n][idx]) for n in names if QUALITY[n][idx] is not None]
    vals.sort(key=lambda t: t[1], reverse=(better == "high"))
    for j, (n, v) in enumerate(vals):
        y = len(vals) - 1 - j
        col = "#134074" if MODELS[n]["role"] == "候选" else "#9AA5B1"
        if n == "MOSS-TTS-Nano":
            col = "#C0392B"
        ax.barh(y, v, height=0.6, color=col)
        ax.text(v + (0.04 if metric == "CER" else 0.006), y, f"{v:.2f}" if metric == "CER" else f"{v:.3f}",
                va="center", fontsize=8.5, color=INK)
        ax.text(-0.02 * (3.5 if metric == "CER" else 0.9), y, n, va="center", ha="right", fontsize=8.6, color=INK)
    ax.set_yticks([])
    ax.set_xlim(0, 3.6 if metric == "CER" else 0.9)
    ax.set_xlabel(xlabel, fontsize=8.8, color=INK2)
    ax.tick_params(axis="x", labelsize=8, colors=INK2)
    for sp in ["top", "right", "left"]:
        ax.spines[sp].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.grid(axis="x", color=GRID, lw=0.6)
    ax.set_axisbelow(True)
fig.text(0.01, 0.01, "零样本克隆，Seed-TTS-eval 中文测试集；数字取自各论文 / 模型卡，只作量级比较。深蓝 = 候选，灰 = 对照，红 = MOSS-TTS-Nano；Qwen3-TTS-0.6B 未公布中文 SIM。",
         fontsize=7.6, color=INK2)
fig.subplots_adjust(left=0.17, right=0.97, top=0.96, bottom=0.22)
fig.savefig(f"{OUT}/小模型_效果.png", dpi=200, facecolor="white")
plt.close(fig)

# ---------------------------------------------------------------- 图 3：逐层 workflow（画法同算子分析）
GREEN, GREEN_EDGE = "#8BC34A", "#5d8a2f"
OP_FACE, OP_EDGE = "#D9DEE4", "#5f6b78"
ORANGE, ORANGE_EDGE = "#E89B3C", "#b06a17"
YELLOW = "#FFEB3B"
OPW, DIMW, ROWH, GAPH = 3.3, 1.3, 0.40, 0.17
WRAP = 21


def lines_of(text):
    out = []
    for part in text.split("\n"):
        out += textwrap.wrap(part, WRAP, break_long_words=True) or [""]
    return out


def item_height(it):
    if it[0] == "rep":
        return 0.42 + sum(item_height(x) + GAPH for x in it[2]) - GAPH + 0.18
    n = len(lines_of(it[1]))
    return ROWH + (n - 1) * 0.22 + (0.08 if it[0] in ("io", "ion") else 0)


def draw_items(ax, items, x0, y, prev_top=None):
    for it in items:
        h = item_height(it)
        if prev_top is not None and it[0] != "ion":
            ax.annotate("", xy=(x0 + OPW / 2, y), xytext=(x0 + OPW / 2, prev_top),
                        arrowprops=dict(arrowstyle="-|>", color="#333333", lw=0.8, shrinkA=0, shrinkB=0))
        if it[0] == "rep":
            ax.add_patch(Rectangle((x0 - 0.14, y), OPW + 0.22, h, facecolor=ORANGE, edgecolor=ORANGE_EDGE, lw=0.9))
            ax.text(x0 - 0.06, y + h - 0.2, it[1], ha="left", va="center", fontsize=7.3, fontweight="bold", color="white")
            draw_items(ax, it[2], x0, y + 0.18)
        elif it[0] in ("io", "ion"):
            ax.add_patch(Rectangle((x0 + 0.15, y), OPW - 0.3, h, facecolor=YELLOW, edgecolor="#b8a500", lw=0.8))
            ax.text(x0 + OPW / 2, y + h / 2, "\n".join(lines_of(it[1])), ha="center", va="center",
                    fontsize=7.4, fontweight="bold", color=INK, linespacing=1.15)
        else:
            ax.add_patch(Rectangle((x0, y), OPW, h, facecolor=OP_FACE, edgecolor=OP_EDGE, lw=0.7))
            ax.text(x0 + OPW / 2, y + h / 2, "\n".join(lines_of(it[1])), ha="center", va="center",
                    fontsize=7.1, color=INK, linespacing=1.15)
            if it[2]:
                ax.add_patch(Rectangle((x0 + OPW + 0.16, y + 0.06), DIMW, h - 0.12, facecolor=YELLOW, edgecolor="none"))
                ax.text(x0 + OPW + 0.16 + DIMW / 2, y + h / 2, it[2], ha="center", va="center",
                        fontsize=6.6 if len(it[2]) <= 9 else 5.4, color=INK)
        prev_top = y + h
        y = y + h + GAPH
    return prev_top


def draw_workflow(spec, path):
    mods = spec["modules"]
    colw = OPW + DIMW + 1.25
    heights = [sum(item_height(it) + GAPH for it in items) - GAPH for _, items, _ in mods]
    H = max(heights) + 1.7
    W = colw * len(mods) + 0.3
    fig, ax = plt.subplots(figsize=(W * 0.62, H * 0.62))
    ax.set_xlim(0, W)
    ax.set_ylim(-0.25, H + 0.2)
    ax.axis("off")
    bases = []
    for k, (title, items, face) in enumerate(mods):
        x0 = 0.35 + k * colw + 0.25
        gx, gy, gw, gh = x0 - 0.3, 0.0, OPW + DIMW + 0.6, heights[k] + 0.95
        ax.add_patch(Rectangle((gx, gy), gw, gh, facecolor=face or GREEN, edgecolor="#6a4c93" if face else GREEN_EDGE,
                               lw=1.6 if face else 1.0))
        ax.text(gx + gw / 2, gy + gh - 0.38, title, ha="center", va="center", fontsize=8.4, fontweight="bold",
                color=INK, linespacing=1.2)
        draw_items(ax, items, x0, 0.18)
        bases.append((x0, gx, gw, gh))
    for k in range(len(mods) - 1):
        x0, gx, gw, gh = bases[k]
        nx0 = bases[k + 1][0]
        last = mods[k][1][-1]
        y_out = 0.18 + heights[k] - item_height(last) / 2
        y_in = 0.18 + item_height(mods[k + 1][1][0]) / 2
        xg = gx + gw + 0.28
        ax.plot([x0 + OPW - 0.15, xg, xg], [y_out, y_out, y_in], color="#333333", lw=0.9)
        ax.annotate("", xy=(nx0 + 0.15, y_in), xytext=(xg, y_in),
                    arrowprops=dict(arrowstyle="-|>", color="#333333", lw=0.9, shrinkA=0, shrinkB=0))
    if NO_TITLE:
        ax.set_ylim(-0.25, max(heights) + 1.0)
    else:
        ax.text(0.1, H + 0.05, spec["title"], ha="left", va="top", fontsize=10.5, fontweight="bold", color=INK)
    if not NO_TITLE:
        ax.text(0.1, H - 0.4, "绿框 = 模块；浅紫框 = flow（流匹配，多步迭代）；灰框 = 一层算子；黄标签 = 输出维度；橙框 = 重复结构；"
            "自下而上执行。维度取自论文配置表与推理源码，只画推理。", ha="left", va="top", fontsize=7, color=INK2)
    fig.savefig(path, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)


for NO_TITLE in (False,):  # 改成 (False, True) 可另出无标题版（放 PPT 用）
    for key, spec in WORKFLOW_SMALL.items():
        draw_workflow(spec, f"{OUT}/workflow_{key.split(' ')[0]}{'_无标题' if NO_TITLE else ''}.png")
print("done:", sorted(os.listdir(OUT)))
