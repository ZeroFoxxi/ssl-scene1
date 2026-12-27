"""典型 DOA 结构框图（8 类，按"输入 → 主体 → 输出 → 后处理"画）。

用法：python _build/build_doa_struct_figs.py
输出：figures/fig_doa_structures.png
维度按我们的 6 麦线阵、16 kHz、512 点 FFT（257 个频点）写；论文原配置写在每行右侧。
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "figures" / "fig_doa_structures.png"

for name in ["Microsoft YaHei", "Noto Sans CJK SC", "WenQuanYi Zen Hei", "SimHei"]:
    if any(name in f.name for f in font_manager.fontManager.ttflist):
        plt.rcParams["font.family"] = name
        break
plt.rcParams["axes.unicode_minus"] = False

C_CLS, C_MAP, C_DP = "#5B7DB1", "#E08A3C", "#3E9B6E"   # 经典 / 网络学映射 / 网络学直达声特征
ROWS = [
    ("① 时延 / 波束扫描\nGCC-PHAT、SRP-PHAT", C_CLS,
     ["STFT\n6×257×T", "15 个麦对\nPHAT 互谱", "按候选方向\n补偿时延并求和", "空间谱\n181 个方向", "取峰值"],
     "经典，无训练"),
    ("② 子空间\nMUSIC、GEVD-MUSIC", C_CLS,
     ["STFT\n6×257×T", "协方差 R\n每频点 6×6", "（GEVD：用背景\n协方差白化）", "特征分解\n噪声子空间 5 维", "伪谱\n181 个方向 → 峰"],
     "经典，无训练"),
    ("③ 相位图 + CNN 分类\nChakrabarty & Habets 2017/2019", C_MAP,
     ["相位图\n6×257（每帧）", "Conv 2×1，64\n× (M-1) = 5 层", "FC 512\nFC 512", "37 类 sigmoid\n（5° 一类）", "多帧平均\n取前 L 个峰"],
     "论文：4 麦线阵 8 cm，\n约 8.7 M 参数（按层估算）"),
    ("④ 互相关特征 + 似然谱\nHe 等 2018（SSLR）", C_MAP,
     ["GCC-PHAT\n15 对 × 51 个时延", "MLP 3×1000\n（或 4 层 Conv 5×5）", "360 维\n似然谱", "高斯形标签\nσ = 8°", "门限 + 峰值\n不需先知人数"],
     "论文：Pepper 4 麦\n5.8×6.9 cm，48 kHz"),
    ("⑤ SRP 空间谱图 + 3D CNN\nCross3D 2021、Cross3D-Edge 2023", C_MAP,
     ["SRP-PHAT 图序列\nT×16×32（仰角×方位）", "两路 3D Conv\n4 层 × 32，5×3×3", "1D 因果 Conv\n128，长 5", "1D 因果 Conv\n3，tanh", "(x, y, z)\n单位向量回归"],
     "论文：12 麦机器人头，\n0.5–1.7 M 参数"),
    ("⑥ 学直达声相位差 + 空间谱\nSRP-DNN 2022", C_DP,
     ["每个麦对\n对数幅度 + 相位\nF×N×4", "10 层因果 Conv\n3×3，64 + 池化", "单向 GRU 256", "FC tanh\n加权直达声相位差\n2F × 最多声源数", "按模板算空间谱\n逐个检出并减掉"],
     "论文：0.8 M 参数，\n7.7 G FLOPs/s"),
    ("⑦ 全频带 / 窄带交替\nFN-SSL 2023 → IPDnet 2024\n→ IPDnet2 2025", C_DP,
     ["STFT 实部 + 虚部\n12×257×T", "全频带层（沿频率）\n↔ 窄带层（沿时间）\n× 3 块，隐层 256", "时间平均池化", "FC tanh\n每麦对直达声相位差\n最多 2 条轨迹", "与各方向模板\n匹配 → 方位"],
     "IPDnet2-Tiny：窄带层改 Mamba，\n0.5 M 参数，0.2 G FLOPs/s"),
    ("⑧ CRNN 端到端分类\n我们的两人版小网络", C_MAP,
     ["相对参考麦的\nPHAT 相位差 cos/sin\n+ 对数能量，11×128×T", "3 个卷积块\n32 / 64 / 64", "双向 GRU 64\n+ 注意力时间池化 × 2", "两个输出头\n新发言人 91 类（2°）\n上一位 91 类 + 无", "峰值插值\n+ 置信度"],
     "0.29 M 参数，\n每次判决 2.8 亿次乘加"),
]


def box(ax, x, y, w, h, text, color, dark=False):
    p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.06",
                       fc=color if dark else "white", ec=color, lw=1.6)
    ax.add_patch(p)
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=8.2,
            color="white" if dark else "#1F2A37", linespacing=1.25)


def main():
    n = len(ROWS)
    fig, ax = plt.subplots(figsize=(16, 1.32 * n + 1.0))
    ax.set_xlim(0, 16)
    ax.set_ylim(0, n * 1.3 + 1.0)
    ax.axis("off")
    bw, bh, gap = 2.05, 0.92, 0.32
    x0 = 3.25
    for i, (label, color, steps, note) in enumerate(ROWS):
        y = (n - 1 - i) * 1.3 + 0.35
        ax.text(0.05, y + bh / 2, label, ha="left", va="center", fontsize=9, color=color, weight="bold",
                linespacing=1.3)
        for j, s in enumerate(steps):
            x = x0 + j * (bw + gap)
            box(ax, x, y, bw, bh, s, color, dark=(j == 3))
            if j < len(steps) - 1:
                ax.annotate("", xy=(x + bw + gap - 0.02, y + bh / 2), xytext=(x + bw + 0.02, y + bh / 2),
                            arrowprops=dict(arrowstyle="-|>", color="#6B7280", lw=1.1))
        ax.text(x0 + 5 * (bw + gap) - gap + 0.12, y + bh / 2, note, ha="left", va="center", fontsize=7.6,
                color="#4B5563", wrap=True)
    for k, (c, t) in enumerate([(C_CLS, "经典方法（无训练）"), (C_MAP, "网络直接学\"特征 → 方向\""),
                                (C_DP, "网络学直达声相位差，再按几何换算方向")]):
        ax.add_patch(FancyBboxPatch((0.05 + k * 4.2, n * 1.3 + 0.05), 0.35, 0.25, boxstyle="round,pad=0.01",
                                    fc=c, ec=c))
        ax.text(0.5 + k * 4.2, n * 1.3 + 0.175, t, va="center", fontsize=9)
    ax.text(0.05, n * 1.3 + 0.65, "典型 DOA 结构（维度按 6 麦线阵、16 kHz、512 点 FFT）", fontsize=11,
            weight="bold", va="center")
    fig.savefig(OUT, dpi=170, bbox_inches="tight", facecolor="white")
    print(OUT)


if __name__ == "__main__":
    main()
