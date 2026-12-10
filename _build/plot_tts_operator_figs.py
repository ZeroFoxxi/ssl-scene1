"""画 TTS 算子分析的两张图（数据直接读算子 Excel，与表一致），并把图放进 Excel 第一页“一页图”。

运行（先跑 build_tts_operator_xlsx.py）：python _build/plot_tts_operator_figs.py
输出：03_TTS大模型/算子分析/图/算子矩阵_板端初判.png
      03_TTS大模型/算子分析/图/推理流程_板端初判.png
"""
import os
import openpyxl
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Rectangle, FancyBboxPatch

XLSX = "03_TTS大模型/算子分析/TTS大模型推理算子分析.xlsx"
OUT = "03_TTS大模型/算子分析/图"
os.makedirs(OUT, exist_ok=True)

for name in ["Microsoft YaHei", "Noto Sans CJK SC", "WenQuanYi Zen Hei", "SimHei"]:
    if any(name in f.name for f in font_manager.fontManager.ttflist):
        plt.rcParams["font.family"] = name
        break
plt.rcParams["axes.unicode_minus"] = False

# 状态色：绿=流程已覆盖，琥珀=有代价，紫=流程未覆盖(待确认)。每格同时写符号，不只靠颜色。
ST = {"✅": ("#0aac23", "√", "white", "流程已覆盖"),
      "⚠️": ("#fbb315", "!", "#0b0b0b", "覆盖但有代价"),
      "❓": ("#5b5fc7", "?", "white", "流程未覆盖，待确认")}
INK, INK2, GRID, EMPTY = "#1f1f1f", "#6b6b6b", "#d9d9d9", "#f4f4f4"
MODELS = ["CosyVoice3", "Qwen3-TTS-12Hz", "MOSS-Nano"]

ws = openpyxl.load_workbook(XLSX)["算子大表(推理)"]
ops, cat = [], ""
for r in ws.iter_rows(min_row=2, values_only=True):
    if not r[1]:
        break
    cat = r[0] or cat
    status = next(k for k in ST if str(r[6]).startswith(k))
    use = []
    for v in r[3:6]:
        v = (v or "").strip()
        use.append("" if v in ("", "—") else ("pending" if v.startswith("【待核") else "used"))
    ops.append(dict(cat=cat, name=r[1], status=status, use=use))
STATUS = {o["name"]: o["status"] for o in ops}

# ---------------------------------------------------------------- 图1 算子矩阵
n = len(ops)
cw, rh = 1.55, 0.42
fig_h = 1.9 + n * rh * 0.62
fig, ax = plt.subplots(figsize=(9.6, fig_h))
x0 = 0
ax.set_xlim(-6.2, 3 * cw + 0.15)
ax.set_ylim(n * rh + 2.45, -0.2)
ax.axis("off")

for j, m in enumerate(MODELS):
    used = [o for o in ops if o["use"][j] == "used"]
    cnt = {k: sum(1 for o in used if o["status"] == k) for k in ST}
    pend = sum(1 for o in ops if o["use"][j] == "pending")
    ax.text(x0 + j * cw + cw / 2, 0.55, m, ha="center", va="bottom", fontsize=10, fontweight="bold", color=INK)
    sub = f"用到{len(used)}个" + (f"(另{pend}个待核)" if pend else "") + f"\n√{cnt['✅']}  !{cnt['⚠️']}  ?{cnt['❓']}"
    ax.text(x0 + j * cw + cw / 2, 0.62, sub, ha="center", va="top", fontsize=7.2, color=INK2)

top = 1.55
prev = None
for i, o in enumerate(ops):
    y = top + i * rh
    if o["cat"] != prev:
        if prev is not None:
            ax.plot([-6.1, 3 * cw + 0.1], [y - 0.02, y - 0.02], color=GRID, lw=0.8)
        ax.text(-6.1, y + rh / 2, o["cat"], ha="left", va="center", fontsize=8.5, fontweight="bold", color=INK)
        prev = o["cat"]
    ax.text(-0.12, y + rh / 2, o["name"].replace("Q·Kᵀ", "Q·K转置"), ha="right", va="center", fontsize=8, color=INK)
    col, sym, tc, _ = ST[o["status"]]
    for j in range(3):
        u = o["use"][j]
        x = x0 + j * cw
        if u == "used":
            ax.add_patch(Rectangle((x + 0.04, y + 0.03), cw - 0.08, rh - 0.06, facecolor=col, edgecolor="white", lw=1.5))
            ax.text(x + cw / 2, y + rh / 2, sym, ha="center", va="center", fontsize=9, fontweight="bold", color=tc)
        elif u == "pending":
            ax.add_patch(Rectangle((x + 0.04, y + 0.03), cw - 0.08, rh - 0.06, facecolor="white", edgecolor="#9a9a9a", lw=0.8, hatch="////"))
            ax.text(x + cw / 2, y + rh / 2, "待核", ha="center", va="center", fontsize=7, color=INK2,
                    bbox=dict(facecolor="white", edgecolor="none", pad=0.6))
        else:
            ax.add_patch(Rectangle((x + 0.04, y + 0.03), cw - 0.08, rh - 0.06, facecolor=EMPTY, edgecolor="none"))

ax.text(-6.1, -0.05, "TTS 三模型推理算子与板端 NPU 初判", ha="left", va="top", fontsize=12.5, fontweight="bold", color=INK)
ly = n * rh + top + 0.12
lx = -6.1
for k, (col, sym, tc, lab) in ST.items():
    ax.add_patch(Rectangle((lx, ly), 0.32, 0.26, facecolor=col, edgecolor="none"))
    ax.text(lx + 0.16, ly + 0.13, sym, ha="center", va="center", fontsize=7.5, fontweight="bold", color=tc)
    ax.text(lx + 0.42, ly + 0.13, lab, ha="left", va="center", fontsize=7.8, color=INK)
    lx += 2.3
ax.add_patch(Rectangle((lx, ly), 0.32, 0.26, facecolor=EMPTY, edgecolor="none"))
ax.text(lx + 0.42, ly + 0.13, "不用", ha="left", va="center", fontsize=7.8, color=INK)
ax.text(-6.1, ly + 0.42, "初判依据团队板端 INT8 部署流程，非目标 NPU 算子清单结论；颜色按算子统一判，同一算子在不同模型里的难度可能不同。",
        ha="left", va="top", fontsize=7, color=INK2)
fig.savefig(f"{OUT}/算子矩阵_板端初判.png", dpi=200, bbox_inches="tight", facecolor="white")
plt.close(fig)

# ---------------------------------------------------------------- 图2 推理流程
TF = ["Linear / MatMul(激活×权重)", "MatMul(激活×激活:Q·Kᵀ、P·V)", "Softmax(exp+求和+除法)", "Add(残差、偏置、码本求和)",
      "Mul(激活×激活:门控、调制、旋转)", "Sin / Cos", "Reshape / Transpose"]
AR = ["Embedding查表(gather)", "KV cache读写", "采样(Top-k/Top-p、随机抽样、重复惩罚)", "循环控制(自回归/固定步迭代)"]
blocks = {
    "CosyVoice3": [
        ("LLM 自回归", "25 步/秒", TF + AR + ["RMSNorm", "SiLU(x·sigmoid(x))", "Repeat(复制上采样、GQA)", "Argmax / 比较(停止符)"]),
        ("Flow 编码", "每块 1 次", ["Embedding查表(gather)", "Conv1d(含因果、空洞、1×1)", "LeakyReLU", "Pad(零/反射)", "Repeat(复制上采样、GQA)", "Linear / MatMul(激活×权重)"]),
        ("Flow 解码(DiT)", "20 次/段", TF + ["LayerNorm", "SiLU(x·sigmoid(x))", "GELU", "Mish", "分组/深度Conv1d", "Mul/Add(×常量:缩放、Euler、CFG)",
                                         "Concat / Split / Chunk", "随机数(高斯噪声)", "循环控制(自回归/固定步迭代)"]),
        ("HiFT 声码器", "1 次", ["Conv1d(含因果、空洞、1×1)", "ELU", "Linear / MatMul(激活×权重)", "Abs / Clamp", "Cumsum(累加)", "Sin / Cos", "Tanh", "STFT",
                              "ConvTranspose1d(转置卷积上采样)", "Snake / SnakeBeta(x+sin²(αx)/β)", "LeakyReLU", "Pad(零/反射)", "Exp", "iSTFT",
                              "Add(残差、偏置、码本求和)", "Concat / Split / Chunk", "随机数(高斯噪声)"]),
    ],
    "Qwen3-TTS-12Hz": [
        ("Talker 自回归", "12.5 步/秒", TF + AR + ["RMSNorm", "SiLU(x·sigmoid(x))", "Repeat(复制上采样、GQA)", "Concat / Split / Chunk", "Argmax / 比较(停止符)"]),
        ("MTP 码本预测", "187.5 步/秒", TF + AR + ["RMSNorm", "SiLU(x·sigmoid(x))", "Repeat(复制上采样、GQA)"]),
        ("Codec 解码", "1 次", TF + ["Embedding查表(gather)", "Conv1d(含因果、空洞、1×1)", "RMSNorm", "SiLU(x·sigmoid(x))", "Mul/Add(×常量:缩放、Euler、CFG)",
                                  "ConvTranspose1d(转置卷积上采样)", "分组/深度Conv1d", "LayerNorm", "GELU", "Snake / SnakeBeta(x+sin²(αx)/β)",
                                  "Pad(零/反射)", "Abs / Clamp"]),
    ],
    "MOSS-Nano": [
        ("全局 transformer", "12.5 步/秒", TF + AR + ["LayerNorm", "GELU", "Concat / Split / Chunk"]),
        ("局部 transformer", "200 步/秒", TF + AR + ["LayerNorm", "GELU", "Argmax / 比较(停止符)"]),
        ("Tokenizer 解码", "1 次", None),
    ],
}
for m, bl in blocks.items():
    for b in bl:
        if b[2]:
            missing = [k for k in b[2] if k not in STATUS]
            assert not missing, missing

fig, ax = plt.subplots(figsize=(11.2, 5.4))
ax.set_xlim(0, 11.9)
ax.set_ylim(6.25, -0.15)
ax.axis("off")
ax.text(0.05, 0.0, "三个模型的推理流程：每个模块用到的基础算子按板端初判计数", ha="left", va="top", fontsize=12.5, fontweight="bold", color=INK)
bw, bh, gap = 2.0, 0.62, 0.42
for i, (m, bl) in enumerate(blocks.items()):
    y = 0.85 + i * 1.8
    ax.text(0.05, y + bh / 2, m, ha="left", va="center", fontsize=10, fontweight="bold", color=INK)
    ax.text(0.05, y + bh / 2 + 0.32, "文本→", ha="left", va="center", fontsize=7.5, color=INK2)
    for k, (name, rate, oplist) in enumerate(bl):
        x = 1.75 + k * (bw + gap)
        ax.add_patch(FancyBboxPatch((x, y), bw, bh, boxstyle="round,pad=0,rounding_size=0.06", facecolor="white", edgecolor="#8c8c8c", lw=1))
        ax.text(x + bw / 2, y + 0.22, name, ha="center", va="center", fontsize=9, fontweight="bold", color=INK)
        ax.text(x + bw / 2, y + 0.46, rate, ha="center", va="center", fontsize=8, color=INK2)
        if k < len(bl) - 1:
            ax.annotate("", xy=(x + bw + gap - 0.04, y + bh / 2), xytext=(x + bw + 0.04, y + bh / 2),
                        arrowprops=dict(arrowstyle="-|>", color="#8c8c8c", lw=1))
        by = y + bh + 0.1
        if oplist is None:
            ax.add_patch(Rectangle((x, by), bw, 0.2, facecolor="white", edgecolor="#9a9a9a", lw=0.8, hatch="////"))
            ax.text(x + bw / 2, by + 0.4, "算子待核对权重代码", ha="center", va="center", fontsize=7.5, color=INK2)
            continue
        ops_u = list(dict.fromkeys(oplist))
        cnt = {s: sum(1 for o in ops_u if STATUS[o] == s) for s in ST}
        tot = len(ops_u)
        cx = x
        for s in ST:
            w = bw * cnt[s] / tot
            if w > 0:
                ax.add_patch(Rectangle((cx, by), w - 0.03, 0.2, facecolor=ST[s][0], edgecolor="none"))
                cx += w
        ax.text(x + bw / 2, by + 0.4, f"{tot}个  √{cnt['✅']}  !{cnt['⚠️']}  ?{cnt['❓']}", ha="center", va="center", fontsize=7.8, color=INK)
    ax.text(1.75 + len(bl) * (bw + gap) - gap + 0.08, y + bh / 2, "→波形", ha="left", va="center", fontsize=7.5, color=INK2)

ly = 6.0
lx = 0.05
for s, (col, sym, tc, lab) in ST.items():
    ax.add_patch(Rectangle((lx, ly - 0.1), 0.25, 0.2, facecolor=col, edgecolor="none"))
    ax.text(lx + 0.33, ly, f"{sym} {lab}", ha="left", va="center", fontsize=7.8, color=INK)
    lx += 2.2
ax.text(lx + 0.1, ly, "步数按帧率推算；初判依据团队板端 INT8 部署流程，待目标 NPU 算子清单确认。参考音处理（克隆时一次）未画入。",
        ha="left", va="center", fontsize=7, color=INK2)
fig.savefig(f"{OUT}/推理流程_板端初判.png", dpi=200, bbox_inches="tight", facecolor="white")
plt.close(fig)
# ---------------------------------------------------------------- 图放进 Excel 第一页
from openpyxl.drawing.image import Image as XLImage
wb = openpyxl.load_workbook(XLSX)
if "一页图" in wb.sheetnames:
    del wb["一页图"]
ws = wb.create_sheet("一页图", 0)
ws["A1"] = "图1 推理流程:每个模块用到的基础算子按板端初判计数(数据同“算子大表”)"
ws["A1"].font = openpyxl.styles.Font(name="Microsoft YaHei", size=11, bold=True)
img = XLImage(f"{OUT}/推理流程_板端初判.png"); img.width, img.height = img.width * 0.42, img.height * 0.42
ws.add_image(img, "A2")
r2 = 2 + int(img.height / 20) + 2
ws.cell(r2, 1, "图2 算子×模型矩阵:每格颜色=板端初判,空=该模型不用").font = openpyxl.styles.Font(name="Microsoft YaHei", size=11, bold=True)
img2 = XLImage(f"{OUT}/算子矩阵_板端初判.png"); img2.width, img2.height = img2.width * 0.42, img2.height * 0.42
ws.add_image(img2, f"A{r2 + 1}")
wb.active = 0
wb.save(XLSX)
print("saved figs + embedded")
