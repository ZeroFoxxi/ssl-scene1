"""附录 8.3 逐类框图：每类典型 DOA 结构一张图（输入 → 各层 → 输出，标出维度）。

用法：python _build/build_doa_arch_figs.py
输出：figures/doa_arch/arch_1.png … arch_8.png
维度与层配置按各论文原文（我们的小网络按代码）；颜色与 fig_doa_structures.png 一致：
经典（蓝）/ 网络学"特征 → 方向"（橙）/ 网络学直达声相位差（绿）。
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "figures" / "doa_arch"
OUT.mkdir(parents=True, exist_ok=True)

for name in ["Microsoft YaHei", "Noto Sans CJK SC", "WenQuanYi Zen Hei", "SimHei"]:
    if any(name in f.name for f in font_manager.fontManager.ttflist):
        plt.rcParams["font.family"] = name
        break
plt.rcParams["axes.unicode_minus"] = False

C_CLS, C_MAP, C_DP = "#5B7DB1", "#E08A3C", "#3E9B6E"
GRAY = "#6B7280"

# 每类：(文件名, 标题, 颜色, [(框标题, 维度 / 参数), ...], 每行几个框, 底注)
ARCHS = [
    ("arch_1", "① SRP-PHAT（DiBiase 等 2001）：按方向补偿时延求和，不训练", C_CLS,
     [("6 路麦克风信号", "16 kHz"),
      ("STFT", "512 点窗、256 点移\n取 300–4000 Hz"),
      ("15 个麦对 PHAT 互谱", "只留相位，幅度归一"),
      ("按候选方向补偿时延", "1° 网格\n各麦对、各频点求和"),
      ("空间谱", "每个方向一个能量值"),
      ("取峰 + 插值", "→ 方位")],
     3, "参数按我们的实现；换阵列只改麦克风坐标"),
    ("arch_2", "② GEVD-MUSIC（Nakamura 等 2009）：用背景协方差白化后做子空间扫描，不训练", C_CLS,
     [("6 路麦克风信号", "开口前 1 s（背景）\n开口后 0.5 s（语音）"),
      ("STFT", "512 点窗、256 点移\n300–4000 Hz"),
      ("两段空间协方差", "每频点 6×6：\n背景 R_b、语音 R_s"),
      ("R_b 白化 R_s", "对角加载 1%\n特征分解"),
      ("噪声子空间", "6 − 1 = 5 维"),
      ("白化导向向量扫描", "1° 网格，伪谱\n频点平均 → 取峰")],
     3, "参数按我们的实现；背景段里不能有目标人说话"),
    ("arch_3", "③ 相位图 + CNN 分类（Chakrabarty & Habets 2019）", C_MAP,
     [("4 路 STFT 相位", "每帧 4 × 257\n（512 点窗、50% 重叠）"),
      ("卷积 × 3（M − 1 层）", "2×1 卷积核、64 通道\n相邻麦逐层合并"),
      ("全连接 512 → 512", "ReLU，Dropout 0.5"),
      ("37 类 sigmoid", "0–180°，每 5° 一类"),
      ("多帧平均", "50 帧（0.8 s）"),
      ("取最大的 L 类", "→ L 个方位\n（训练时 L ≤ 2）")],
     3, "论文阵列：4 麦线阵、间距 8 cm；约 8.7 M 参数（按论文层配置计算）"),
    ("arch_4", "④ GCC 特征 + 似然谱（He 等 2018，SSLR）", C_MAP,
     [("4 路信号", "Pepper 机器人头\n48 kHz，帧长 170 ms"),
      ("6 个麦对 GCC-PHAT", "每对取中间 51 个时延点\n→ 51 × 6"),
      ("全连接 1000 × 3", "ReLU + BN"),
      ("全连接 360 + sigmoid", "每 1° 一个似然值"),
      ("似然谱", "训练目标：真方向处\n高斯形状的峰"),
      ("峰值检测", "超过阈值的峰 → 声源\n（可同时输出多人）")],
     3, "另一版 CNN-GCCFB：40 个梅尔频带的 GCC（51 × 40 × 6）→ 4 层 5×5 卷积（12/24/48/96 通道）→ 全连接 360"),
    ("arch_5", "⑤ SRP 空间谱图 + 3D CNN 跟踪（Cross3D，Diaz-Guerra 等 2021）", C_MAP,
     [("12 路信号", "NAO 机器人头 12 麦"),
      ("逐窗 SRP-PHAT 图", "4096 点窗（256 ms）\n仰角 × 方位 16 × 32"),
      ("3 通道输入", "SRP 图 + 该窗峰值的\n仰角、方位坐标"),
      ("3D 卷积", "32 个 5×5×5 核\n（时间 × 仰角 × 方位）"),
      ("两个分支 × 4 层", "32 通道 5×3×3 卷积\n分别沿仰角 / 方位池化"),
      ("1D 因果卷积 × 2", "128 通道 → 3 通道\ntanh → 每窗 (x, y, z)")],
     3, "全部为因果卷积，可在线跟踪；Edge 版把 SRP 图与网络精简，127.1 M FLOPs/s"),
    ("arch_6", "⑥ SRP-DNN（Yang 等 2022）：网络估每个麦对的直达声相位差，再按几何拼成空间谱", C_DP,
     [("一个麦对的 2 路 STFT", "32 ms 窗、16 ms 移\n256 频点"),
      ("对数幅度 + 相位", "F × N × 4"),
      ("因果卷积 × 10", "3×3、64 通道、BN\n每 2 层池化一次\n频率 ÷64、时间 ÷12"),
      ("单向 GRU 256", "沿时间"),
      ("全连接 + tanh", "该麦对直达声相位差\n（2 个声源加权和）\n每秒约 5 次"),
      ("全部麦对 × 方向模板", "内积 → 空间谱\n迭代检出最强声源并扣除")],
     3, "麦对之间共用同一个网络；换阵列只改模板，但论文按 12 麦阵列训练"),
    ("arch_7", "⑦ IPDnet2-Tiny（Wang 等 2025）：全频带 / 窄带交替，直接输出直达声相位差", C_DP,
     [("5 路 STFT 实部 + 虚部", "32 ms 窗、20 ms 移\nT × F × 10"),
      ("时间卷积", "→ 隐层 H = 48"),
      ("跨频模块", "频率卷积 + 跨频线性\n+ 频率卷积"),
      ("频率平均池化", "频点数 ÷16"),
      ("窄带模块", "2 层 Mamba\n各频带独立、沿时间"),
      ("时间池化", "每 5 帧一个输出\n（100 ms）"),
      ("共 8 层交替后\n频率还原", "每个子带线性扩回 16 倍\ntanh"),
      ("线性输出", "2 个声源 × 4 个麦对\n直达声相位差"),
      ("与方向模板比较", "1° 网格，误差最小者\n阈值 0.4 判有无声源")],
     3, "0.5 M 参数、0.2 G FLOPs/s；Small 版隐层 96，Large 版 256；同系列 FN-SSL、IPDnet 用 LSTM，见下表"),
    ("arch_8", "⑧ 我们的两人版小网络（CRNN）：PHAT 相位差 + 能量 → 新发言人和上一位的方位", C_MAP,
     [("6 路信号 1.5 s", "开口前 1.0 s + 开口后 0.5 s"),
      ("STFT", "512 点窗、256 点移\n31–4000 Hz：128 频点 × 94 帧"),
      ("11 通道特征", "5 个麦对 PHAT 相位差\n实部 + 虚部，参考麦能量"),
      ("卷积块 × 3", "32 / 64 / 64 通道 3×3\nBN、ReLU、频率 ÷2"),
      ("每帧线性映射", "1024 → 128"),
      ("双向 GRU 64", "沿时间"),
      ("注意力时间池化 × 2", "94 帧 → 2 个向量\n两个输出头各用一个"),
      ("两个输出头", "新发言人：91 类（每 2°）\n上一位：91 类 + 无"),
      ("峰值 + 插值", "→ 两个方位\n+ 置信度")],
     3, "0.29 M 参数，每次判决 2.8 亿次乘加"),
]


def draw(fname, title, color, steps, per_row, note):
    n = len(steps)
    rows = (n + per_row - 1) // per_row
    bw, bh, gx, gy = 2.35, 1.18, 0.55, 0.5
    W = per_row * bw + (per_row - 1) * gx
    H = rows * bh + (rows - 1) * gy
    fig, ax = plt.subplots(figsize=(W * 0.78 + 0.3, H * 0.78 + 0.95))
    ax.set_xlim(-0.1, W + 0.1)
    ax.set_ylim(-0.55, H + 0.55)
    ax.axis("off")
    ax.text(0, H + 0.32, title, fontsize=9.6, weight="bold", color="#1F2A37", va="center")
    pos = []
    for i, (head, sub) in enumerate(steps):
        r, c = divmod(i, per_row)
        if r % 2 == 1:               # 蛇形排布，第二行从右往左
            c = per_row - 1 - c
        x = c * (bw + gx)
        y = H - (r + 1) * bh - r * gy
        last = i == n - 1
        ax.add_patch(FancyBboxPatch((x, y), bw, bh, boxstyle="round,pad=0.02,rounding_size=0.08",
                                    fc=color if last else "white", ec=color, lw=1.5))
        tc = "white" if last else "#1F2A37"
        sc = "white" if last else "#4B5563"
        ax.text(x + bw / 2, y + bh - 0.2, head, ha="center", va="top", fontsize=8.4, weight="bold", color=tc,
                linespacing=1.1)
        nl = head.count("\n")
        ax.text(x + bw / 2, y + bh - 0.42 - 0.2 * nl, sub, ha="center", va="top", fontsize=7.3, color=sc,
                linespacing=1.2)
        pos.append((x, y))
    for i in range(n - 1):
        (x0, y0), (x1, y1) = pos[i], pos[i + 1]
        if abs(y0 - y1) < 1e-6:
            if x1 > x0:
                a, b = (x0 + bw, y0 + bh / 2), (x1, y1 + bh / 2)
            else:
                a, b = (x0, y0 + bh / 2), (x1 + bw, y1 + bh / 2)
        else:
            a, b = (x0 + bw / 2, y0), (x1 + bw / 2, y1 + bh)
        ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=10, color=GRAY, lw=1.1))
    ax.text(0, -0.35, note, fontsize=7.3, color=GRAY, va="center")
    fig.savefig(OUT / f"{fname}.png", dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    for a in ARCHS:
        draw(*a)
    print("输出：", OUT)
