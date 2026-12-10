"""画 TTS 算子分析的两张图（数据直接读算子 Excel，与表一致），并把图放进 Excel 第一页“一页图”。

运行（先跑 build_tts_operator_xlsx.py）：python _build/plot_tts_operator_figs.py
输出：03_TTS大模型/算子分析/图/推理流程.png
      03_TTS大模型/算子分析/图/算子矩阵.png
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

INK, INK2, GRID, EMPTY = "#1f1f1f", "#6b6b6b", "#d9d9d9", "#f4f4f4"
USED = "#134074"  # 与表头同色
MODELS = ["CosyVoice3", "Qwen3-TTS-12Hz", "MOSS-Nano"]

ws = openpyxl.load_workbook(XLSX)["算子大表(推理)"]
ops, cat = [], ""
for r in ws.iter_rows(min_row=2, values_only=True):
    if not r[1]:
        break
    cat = r[0] or cat
    use = []
    for v in r[3:6]:
        v = (v or "").strip()
        use.append("" if v in ("", "—") else ("pending" if "【待核" in v else "used"))
    ops.append(dict(cat=cat, name=r[1], use=use))
NAMES = {o["name"] for o in ops}

# ---------------------------------------------------------------- 图：算子矩阵
n = len(ops)
cw, rh = 1.55, 0.42
fig, ax = plt.subplots(figsize=(9.6, 1.9 + n * rh * 0.62))
ax.set_xlim(-6.2, 3 * cw + 0.15)
ax.set_ylim(n * rh + 2.3, -0.2)
ax.axis("off")
ax.text(-6.1, -0.05, "TTS 三模型推理用到的基础算子", ha="left", va="top", fontsize=12.5, fontweight="bold", color=INK)
for j, m in enumerate(MODELS):
    used = sum(1 for o in ops if o["use"][j] == "used")
    pend = sum(1 for o in ops if o["use"][j] == "pending")
    ax.text(j * cw + cw / 2, 0.75, m, ha="center", va="bottom", fontsize=10, fontweight="bold", color=INK)
    ax.text(j * cw + cw / 2, 0.82, f"用到 {used} 个" + (f"（另 {pend} 个待核）" if pend else ""),
            ha="center", va="top", fontsize=7.8, color=INK2)
top = 1.45
prev = None
for i, o in enumerate(ops):
    y = top + i * rh
    if o["cat"] != prev:
        if prev is not None:
            ax.plot([-6.1, 3 * cw + 0.1], [y - 0.02, y - 0.02], color=GRID, lw=0.8)
        ax.text(-6.1, y + rh / 2, o["cat"], ha="left", va="center", fontsize=8.5, fontweight="bold", color=INK)
        prev = o["cat"]
    ax.text(-0.12, y + rh / 2, o["name"].replace("Q·Kᵀ", "Q·K转置"), ha="right", va="center", fontsize=8, color=INK)
    for j in range(3):
        u, x = o["use"][j], j * cw
        if u == "used":
            ax.add_patch(Rectangle((x + 0.04, y + 0.03), cw - 0.08, rh - 0.06, facecolor=USED, edgecolor="white", lw=1.5))
            ax.text(x + cw / 2, y + rh / 2, "√", ha="center", va="center", fontsize=9, fontweight="bold", color="white")
        elif u == "pending":
            ax.add_patch(Rectangle((x + 0.04, y + 0.03), cw - 0.08, rh - 0.06, facecolor="white", edgecolor="#9a9a9a", lw=0.8, hatch="////"))
            ax.text(x + cw / 2, y + rh / 2, "待核", ha="center", va="center", fontsize=7, color=INK2,
                    bbox=dict(facecolor="white", edgecolor="none", pad=0.6))
        else:
            ax.add_patch(Rectangle((x + 0.04, y + 0.03), cw - 0.08, rh - 0.06, facecolor=EMPTY, edgecolor="none"))
ly = n * rh + top + 0.12
items = [(USED, "√", "white", "用到", None), (EMPTY, "", INK, "不用", None), ("white", "", INK2, "待核对权重代码", "////")]
lx = -6.1
for col, sym, tc, lab, hatch in items:
    ax.add_patch(Rectangle((lx, ly), 0.32, 0.26, facecolor=col, edgecolor="#9a9a9a" if hatch else "none", lw=0.8, hatch=hatch))
    if sym:
        ax.text(lx + 0.16, ly + 0.13, sym, ha="center", va="center", fontsize=7.5, fontweight="bold", color=tc)
    ax.text(lx + 0.42, ly + 0.13, lab, ha="left", va="center", fontsize=7.8, color=INK)
    lx += 1.6
ax.text(-6.1, ly + 0.42, "只列推理；各算子在每个模型里用在哪个模块、计算公式见 Excel“算子大表(推理)”。来源：各模型 GitHub 源码与技术报告。",
        ha="left", va="top", fontsize=7, color=INK2)
fig.savefig(f"{OUT}/算子矩阵.png", dpi=200, bbox_inches="tight", facecolor="white")
plt.close(fig)

# ---------------------------------------------------------------- 图：推理流程
TF = ["Linear / MatMul(激活×权重)", "MatMul(激活×激活:Q·Kᵀ、P·V)", "Softmax(exp+求和+除法)", "Add(残差、偏置、码本求和)",
      "Mul(激活×激活:门控、调制、旋转)", "Sin / Cos", "Reshape / Transpose"]
AR = ["Embedding查表(gather)", "KV cache读写", "采样(Top-k/Top-p、随机抽样、重复惩罚)", "循环控制(自回归/固定步迭代)"]
# (模块, 每秒执行, 关键算子, 该模块用到的基础算子)
blocks = {
    "CosyVoice3": [
        ("LLM 自回归", "25 步/秒", "注意力 · RMSNorm · SwiGLU\nRoPE · KV cache · 采样",
         TF + AR + ["RMSNorm", "SiLU(x·sigmoid(x))", "Repeat(复制上采样、GQA)", "Argmax / 比较(停止符)"]),
        ("Flow 编码", "每块 1 次", "Embedding · 因果 Conv1d\nLeakyReLU · 复制上采样 ×2",
         ["Embedding查表(gather)", "Conv1d(含因果、空洞、1×1)", "LeakyReLU", "Pad(零/反射)", "Repeat(复制上采样、GQA)", "Linear / MatMul(激活×权重)"]),
        ("Flow 解码 (DiT)", "20 次/段", "Euler / CFG 乘加 · 注意力\nLayerNorm · adaLN · GELU · Mish",
         TF + ["LayerNorm", "SiLU(x·sigmoid(x))", "GELU", "Mish", "分组/深度Conv1d", "Mul/Add(×常量:缩放、Euler、CFG)",
               "Concat / Split / Chunk", "随机数(高斯噪声)", "循环控制(自回归/固定步迭代)"]),
        ("HiFT 声码器", "1 次", "Conv1d · 转置卷积 · Snake · ELU\nNSF(cumsum/sin) · STFT/iSTFT",
         ["Conv1d(含因果、空洞、1×1)", "ELU", "Linear / MatMul(激活×权重)", "Abs / Clamp", "Cumsum(累加)", "Sin / Cos", "Tanh", "STFT",
          "ConvTranspose1d(转置卷积上采样)", "Snake / SnakeBeta(x+sin²(αx)/β)", "LeakyReLU", "Pad(零/反射)", "Exp", "iSTFT",
          "Add(残差、偏置、码本求和)", "Concat / Split / Chunk", "随机数(高斯噪声)"]),
    ],
    "Qwen3-TTS-12Hz": [
        ("Talker 自回归", "12.5 步/秒", "注意力 · RMSNorm · SwiGLU\nRoPE · KV cache · 采样",
         TF + AR + ["RMSNorm", "SiLU(x·sigmoid(x))", "Repeat(复制上采样、GQA)", "Concat / Split / Chunk", "Argmax / 比较(停止符)"]),
        ("MTP 码本预测", "187.5 步/秒", "小 transformer\n每帧自回归 15 步",
         TF + AR + ["RMSNorm", "SiLU(x·sigmoid(x))", "Repeat(复制上采样、GQA)"]),
        ("Codec 解码", "1 次", "transformer(滑窗 72) · ConvNeXt\n转置卷积 ×1920 · SnakeBeta",
         TF + ["Embedding查表(gather)", "Conv1d(含因果、空洞、1×1)", "RMSNorm", "SiLU(x·sigmoid(x))", "Mul/Add(×常量:缩放、Euler、CFG)",
               "ConvTranspose1d(转置卷积上采样)", "分组/深度Conv1d", "LayerNorm", "GELU", "Snake / SnakeBeta(x+sin²(αx)/β)",
               "Pad(零/反射)", "Abs / Clamp"]),
    ],
    "MOSS-Nano": [
        ("全局 transformer", "12.5 步/秒", "注意力 · LayerNorm · GELU\nRoPE · KV cache",
         TF + AR + ["LayerNorm", "GELU", "Concat / Split / Chunk"]),
        ("局部 transformer", "200 步/秒", "1 层\n每帧自回归 16 步 · 采样",
         TF + AR + ["LayerNorm", "GELU", "Argmax / 比较(停止符)"]),
        ("Tokenizer 解码", "1 次", "算子待核对权重代码", None),
    ],
}
for bl in blocks.values():
    for b in bl:
        if b[3]:
            assert not [k for k in b[3] if k not in NAMES], [k for k in b[3] if k not in NAMES]

fig, ax = plt.subplots(figsize=(11.2, 5.2))
ax.set_xlim(0, 11.9)
ax.set_ylim(6.0, -0.15)
ax.axis("off")
ax.text(0.05, 0.0, "三个模型的推理流程（每 1 秒音频各模块执行次数）", ha="left", va="top", fontsize=12.5, fontweight="bold", color=INK)
bw, bh, gap = 2.0, 0.66, 0.42
for i, (m, bl) in enumerate(blocks.items()):
    y = 0.85 + i * 1.72
    ax.text(0.05, y + bh / 2, m, ha="left", va="center", fontsize=10, fontweight="bold", color=INK)
    ax.text(0.05, y + bh / 2 + 0.32, "文本 →", ha="left", va="center", fontsize=7.5, color=INK2)
    for k, (name, rate, key, oplist) in enumerate(bl):
        x = 1.75 + k * (bw + gap)
        ax.add_patch(FancyBboxPatch((x, y), bw, bh, boxstyle="round,pad=0,rounding_size=0.06", facecolor=USED, edgecolor="none"))
        ax.text(x + bw / 2, y + 0.23, name, ha="center", va="center", fontsize=9, fontweight="bold", color="white")
        ax.text(x + bw / 2, y + 0.48, rate, ha="center", va="center", fontsize=8.5, color="white")
        if k < len(bl) - 1:
            ax.annotate("", xy=(x + bw + gap - 0.04, y + bh / 2), xytext=(x + bw + 0.04, y + bh / 2),
                        arrowprops=dict(arrowstyle="-|>", color="#8c8c8c", lw=1))
        sub = key if oplist is None else f"{len(set(oplist))} 个基础算子\n{key}"
        ax.text(x + bw / 2, y + bh + 0.08, sub, ha="center", va="top", fontsize=7.4, color=INK2 if oplist is None else INK, linespacing=1.35)
    ax.text(1.75 + len(bl) * (bw + gap) - gap + 0.08, y + bh / 2, "→ 波形", ha="left", va="center", fontsize=7.5, color=INK2)
ax.text(0.05, 5.85, "执行次数按帧率推算；参考音处理（声音克隆时一次）未画入，见 Excel“参考音与前端”。来源：各模型 GitHub 源码与技术报告。",
        ha="left", va="center", fontsize=7, color=INK2)
fig.savefig(f"{OUT}/推理流程.png", dpi=200, bbox_inches="tight", facecolor="white")
plt.close(fig)

# ---------------------------------------------------------------- 图放进 Excel 第一页
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Font
wb = openpyxl.load_workbook(XLSX)
if "一页图" in wb.sheetnames:
    del wb["一页图"]
ws = wb.create_sheet("一页图", 1)
ws["A1"] = "图1 推理流程:每1秒音频各模块执行次数与关键算子"
ws["A1"].font = Font(name="Microsoft YaHei", size=11, bold=True)
img = XLImage(f"{OUT}/推理流程.png"); img.width, img.height = img.width * 0.42, img.height * 0.42
ws.add_image(img, "A2")
r2 = 2 + int(img.height / 20) + 2
ws.cell(r2, 1, "图2 算子×模型:每个模型用到哪些基础算子(数据同“算子大表”)").font = Font(name="Microsoft YaHei", size=11, bold=True)
img2 = XLImage(f"{OUT}/算子矩阵.png"); img2.width, img2.height = img2.width * 0.42, img2.height * 0.42
ws.add_image(img2, f"A{r2 + 1}")
wb.active = 0
wb.save(XLSX)
print("saved figs + embedded")
