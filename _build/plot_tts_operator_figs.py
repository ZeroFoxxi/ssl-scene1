"""画 TTS 算子分析的图（数据取自 tts_operator_data.py，与表同源），并把图放进 Excel 的“图”页。

运行（先跑 build_tts_operator_xlsx.py）：python _build/plot_tts_operator_figs.py
输出：03_TTS大模型/算子分析/图/推理workflow_CosyVoice3.png 等 3 张逐层 workflow 图
      03_TTS大模型/算子分析/图/算子矩阵.png
逐层图画法参照 mentor 11-25 给的框图示例：绿色底框 = 模块，灰色小框 = 一层算子，
黄色小标签 = 该层输出维度，橙色底框 = 重复结构（标层数），输入在下、输出在上。
"""
import os
import sys
import textwrap
import openpyxl
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Rectangle

sys.path.insert(0, os.path.dirname(__file__))
from tts_operator_data import OPS, USE, SHORT_NAMES, WORKFLOW  # noqa: E402

XLSX = "03_TTS大模型/算子分析/TTS大模型推理算子分析.xlsx"
OUT = "03_TTS大模型/算子分析/图"
os.makedirs(OUT, exist_ok=True)

for name in ["Microsoft YaHei", "Noto Sans CJK SC", "WenQuanYi Zen Hei", "SimHei"]:
    if any(name in f.name for f in font_manager.fontManager.ttflist):
        plt.rcParams["font.family"] = name
        break
plt.rcParams["axes.unicode_minus"] = False

INK, INK2, GRID, EMPTY = "#1f1f1f", "#6b6b6b", "#d9d9d9", "#f4f4f4"
USED = "#134074"
GREEN, GREEN_EDGE = "#8BC34A", "#5d8a2f"
OP_FACE, OP_EDGE = "#D9DEE4", "#5f6b78"
ORANGE, ORANGE_EDGE = "#E89B3C", "#b06a17"
YELLOW = "#FFEB3B"

# ---------------------------------------------------------------- 逐层 workflow 图
OPW, DIMW, ROWH, GAPH = 3.3, 1.3, 0.40, 0.17   # 算子框宽、维度标签宽、单行高、层间距
WRAP = 21                                         # 算子框内每行字数


def lines_of(text):
    if "$" in text:
        return text.split("\n")
    out = []
    for part in text.split("\n"):
        out += textwrap.wrap(part, WRAP, break_long_words=True) or [""]
    return out


def item_height(it):
    if it[0] == "rep":
        return 0.42 + sum(item_height(x) + GAPH for x in it[2]) - GAPH + 0.18
    n = len(lines_of(it[1]))
    return ROWH + (n - 1) * 0.22 + (0.08 if it[0] == "io" else 0)


def draw_items(ax, items, x0, y, prev_top=None):
    """自下而上画一列层；返回最后一层顶边 y。x0 为算子框左边。"""
    for it in items:
        h = item_height(it)
        if prev_top is not None:
            ax.annotate("", xy=(x0 + OPW / 2, y), xytext=(x0 + OPW / 2, prev_top),
                        arrowprops=dict(arrowstyle="-|>", color="#333333", lw=0.8, shrinkA=0, shrinkB=0))
        if it[0] == "rep":
            ax.add_patch(Rectangle((x0 - 0.14, y), OPW + 0.22, h, facecolor=ORANGE, edgecolor=ORANGE_EDGE, lw=0.9))
            ax.text(x0 - 0.06, y + h - 0.2, it[1], ha="left", va="center", fontsize=7.6, fontweight="bold", color="white")
            draw_items(ax, it[2], x0, y + 0.18)
        elif it[0] == "io":
            ax.add_patch(Rectangle((x0 + 0.15, y), OPW - 0.3, h, facecolor=YELLOW, edgecolor="#b8a500", lw=0.8))
            ax.text(x0 + OPW / 2, y + h / 2, "\n".join(lines_of(it[1])), ha="center", va="center",
                    fontsize=7.4, fontweight="bold", color=INK, linespacing=1.15)
        else:
            ax.add_patch(Rectangle((x0, y), OPW, h, facecolor=OP_FACE, edgecolor=OP_EDGE, lw=0.7))
            ax.text(x0 + OPW / 2, y + h / 2, "\n".join(lines_of(it[1])), ha="center", va="center",
                    fontsize=7.1, color=INK, linespacing=1.15)
            if it[2]:
                ax.add_patch(Rectangle((x0 + OPW + 0.16, y + 0.06), DIMW, h - 0.12, facecolor=YELLOW, edgecolor="none"))
                ax.text(x0 + OPW + 0.16 + DIMW / 2, y + h / 2, it[2], ha="center", va="center", fontsize=6.6 if len(it[2]) <= 9 else 5.4, color=INK)
        prev_top = y + h
        y = y + h + GAPH
    return prev_top


def draw_workflow(key, spec, path):
    mods = spec["modules"]
    colw = OPW + DIMW + 1.25
    heights = [sum(item_height(it) + GAPH for it in items) - GAPH for _, items in mods]
    H = max(heights) + 1.7
    W = colw * len(mods) + 0.3
    fig, ax = plt.subplots(figsize=(W * 0.62, H * 0.62))
    ax.set_xlim(0, W)
    ax.set_ylim(-0.25, H + 0.2)
    ax.axis("off")
    bases = []
    for k, (title, items) in enumerate(mods):
        x0 = 0.35 + k * colw + 0.25
        gx, gy, gw, gh = x0 - 0.3, 0.0, OPW + DIMW + 0.6, heights[k] + 0.95
        ax.add_patch(Rectangle((gx, gy), gw, gh, facecolor=GREEN, edgecolor=GREEN_EDGE, lw=1.0))
        ax.text(gx + gw / 2, gy + gh - 0.38, title, ha="center", va="center", fontsize=8.6, fontweight="bold",
                color=INK, linespacing=1.2)
        draw_items(ax, items, x0, 0.18)
        bases.append((x0, gx, gw, gh))
    # 模块之间的连线：前一模块最上面的输出框右侧 → 模块间空隙下行 → 后一模块最下面的输入框左侧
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
    ax.text(0.1, H + 0.05, spec["title"], ha="left", va="top", fontsize=10.5, fontweight="bold", color=INK)
    ax.text(0.1, H - 0.4, "绿框 = 模块；灰框 = 一层算子；黄标签 = 该层输出维度（通道数 / 特征维）；橙框 = 重复结构（标层数或级数）；自下而上执行。"
            "维度取自模型 config 与推理源码，只画推理。", ha="left", va="top", fontsize=7, color=INK2)
    fig.savefig(path, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)


FIG_FILES = {}
for key, spec in WORKFLOW.items():
    short = key.split("-")[0] if key.startswith("CosyVoice") else ("Qwen3-TTS" if key.startswith("Qwen3") else "MOSS-TTS-Nano")
    p = f"{OUT}/推理workflow_{short}.png"
    draw_workflow(key, spec, p)
    FIG_FILES[key] = p

# ---------------------------------------------------------------- 图：算子矩阵
n = len(OPS)
cw, rh = 1.55, 0.42
fig, ax = plt.subplots(figsize=(9.6, 1.9 + n * rh * 0.62))
ax.set_xlim(-6.2, 3 * cw + 0.15)
ax.set_ylim(n * rh + 2.3, -0.2)
ax.axis("off")
ax.text(-6.1, -0.05, f"TTS 三模型推理用到的基础算子（共 {n} 个）", ha="left", va="top", fontsize=12.5, fontweight="bold", color=INK)
for j, m in enumerate(SHORT_NAMES):
    ax.text(j * cw + cw / 2, 0.75, m, ha="center", va="bottom", fontsize=10, fontweight="bold", color=INK)
    ax.text(j * cw + cw / 2, 0.82, f"用到 {USE[j]} 个", ha="center", va="top", fontsize=7.8, color=INK2)
top, prev, cat = 1.45, None, ""
for i, o in enumerate(OPS):
    cat = o[0] or cat
    y = top + i * rh
    if cat != prev:
        if prev is not None:
            ax.plot([-6.1, 3 * cw + 0.1], [y - 0.02, y - 0.02], color=GRID, lw=0.8)
        ax.text(-6.1, y + rh / 2, cat, ha="left", va="center", fontsize=8.5, fontweight="bold", color=INK)
        prev = cat
    ax.text(-0.12, y + rh / 2, o[1], ha="right", va="center", fontsize=8, color=INK)
    for j in range(3):
        x = j * cw
        if o[4 + j]:
            ax.add_patch(Rectangle((x + 0.04, y + 0.03), cw - 0.08, rh - 0.06, facecolor=USED, edgecolor="white", lw=1.5))
            ax.text(x + cw / 2, y + rh / 2, "√", ha="center", va="center", fontsize=9, fontweight="bold", color="white")
        else:
            ax.add_patch(Rectangle((x + 0.04, y + 0.03), cw - 0.08, rh - 0.06, facecolor=EMPTY, edgecolor="none"))
ly = n * rh + top + 0.12
lx = -6.1
for col, sym, tc, lab in [(USED, "√", "white", "用到"), (EMPTY, "", INK, "不用")]:
    ax.add_patch(Rectangle((lx, ly), 0.32, 0.26, facecolor=col, edgecolor="none"))
    if sym:
        ax.text(lx + 0.16, ly + 0.13, sym, ha="center", va="center", fontsize=7.5, fontweight="bold", color=tc)
    ax.text(lx + 0.42, ly + 0.13, lab, ha="left", va="center", fontsize=7.8, color=INK)
    lx += 1.6
ax.text(-6.1, ly + 0.42, "只列推理主链路（每句都跑）；各算子用在哪个模块与计算公式见“算子大表”。来源：各模型 Hugging Face config 与推理源码。",
        ha="left", va="top", fontsize=7, color=INK2)
fig.savefig(f"{OUT}/算子矩阵.png", dpi=200, bbox_inches="tight", facecolor="white")
plt.close(fig)

# ---------------------------------------------------------------- 图放进 Excel
from openpyxl.drawing.image import Image as XLImage  # noqa: E402
from openpyxl.styles import Font  # noqa: E402
wb = openpyxl.load_workbook(XLSX, rich_text=True)
for old in ("一页图", "图"):
    if old in wb.sheetnames:
        del wb[old]
ws = wb.create_sheet("图", 1)
ws.sheet_properties.tabColor = "4A7FB5"
ws.sheet_view.showGridLines = False
row = 1
caps = [(f"图{i + 1} {k} 逐层推理 workflow", p) for i, (k, p) in enumerate(FIG_FILES.items())]
caps.append((f"图{len(caps) + 1} 算子 × 模型：每个模型用到哪些基础算子", f"{OUT}/算子矩阵.png"))
for cap, p in caps:
    ws.cell(row, 1, cap).font = Font(name="Microsoft YaHei", size=11, bold=True)
    img = XLImage(p)
    s = 900 / img.width
    img.width, img.height = img.width * s, img.height * s
    ws.add_image(img, f"A{row + 1}")
    row += 1 + int(img.height / 20) + 2
wb.active = 0
wb.save(XLSX)
print("saved figs + embedded:", list(FIG_FILES.values()))
