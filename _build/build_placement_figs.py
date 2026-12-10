"""麦克风摆放对定位算法的影响：论文数字作图（6 麦以内）。

输出：
  figures/fig_placement_shape_count.png  形状与麦数（IPDnet 表 III；Liu 等）
  figures/fig_placement_perturb.png      麦克风位置误差（Chakrabarty & Habets 表 4）
数字全部抄自论文表格，见《03b_麦克风摆放对定位算法的影响》来源。
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "figures"
FIG.mkdir(exist_ok=True)

for f in ["Microsoft YaHei", "Noto Sans CJK SC", "WenQuanYi Zen Hei", "SimHei"]:
    if any(f == x.name for x in font_manager.fontManager.ttflist):
        plt.rcParams["font.sans-serif"] = [f]
        break
plt.rcParams["axes.unicode_minus"] = False

LIN, RING, GRAY = "#134074", "#e76f51", "#8d99ae"


def style(ax):
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)
    ax.grid(axis="y", color="#ddd", linewidth=0.6)
    ax.set_axisbelow(True)


def label_bars(ax, bars, fmt):
    for b in bars:
        h = b.get_height()
        ax.text(b.get_x() + b.get_width() / 2, h, fmt.format(h), ha="center", va="bottom", fontsize=8.5)


def fig_shape_count():
    fig, axes = plt.subplots(1, 3, figsize=(12.5, 3.9), dpi=200)

    # IPDnet 表 III（仿真、两声源、在线固定阵列模型、10° 容限）
    x = [0, 1, 2]
    lab = ["2 麦", "4 麦", "6 麦"]
    lin_mae, ring_mae = [2.1, 1.4, 1.2], [None, 1.8, 1.6]
    lin_mdr, ring_mdr = [8.3, 5.4, 4.7], [None, 4.7, 3.5]
    w = 0.36
    for ax, lv, rv, yl, t, fmt in [
        (axes[0], lin_mae, ring_mae, "平均误差（°）", "IPDnet：平均误差（越低越好）", "{:.1f}"),
        (axes[1], lin_mdr, ring_mdr, "漏检率（%）", "IPDnet：漏检率（越低越好）", "{:.1f}"),
    ]:
        b1 = ax.bar([i - w / 2 for i in x], lv, w, color=LIN, label="线阵")
        label_bars(ax, b1, fmt)
        xs = [i + w / 2 for i in x if rv[i] is not None]
        b2 = ax.bar(xs, [v for v in rv if v is not None], w, color=RING, label="环形")
        label_bars(ax, b2, fmt)
        ax.text(0 + w / 2, 0.15 * max(lv), "无", ha="center", fontsize=8.5, color=GRAY)
        ax.set_xticks(x)
        ax.set_xticklabels(lab)
        ax.set_ylabel(yl, fontsize=9)
        ax.set_title(t, fontsize=10.5, loc="left")
        style(ax)
    axes[0].legend(frameon=False, fontsize=9)
    axes[0].text(0, -0.2, "仿真，两人同时说，RT60 0.2–1.3 s", transform=axes[0].transAxes, fontsize=8, color="#555")

    # Liu 等：4 麦、孔径 8 cm，SNR 20 dB
    ax = axes[2]
    cats = ["一人", "两人同时说"]
    lin, ring = [2.6, 10.2], [2.1, 15.4]
    b1 = ax.bar([0 - w / 2, 1 - w / 2], lin, w, color=LIN, label="4 麦线阵")
    b2 = ax.bar([0 + w / 2, 1 + w / 2], ring, w, color=RING, label="4 麦环形")
    label_bars(ax, b1, "{:.1f}")
    label_bars(ax, b2, "{:.1f}")
    ax.set_xticks([0, 1])
    ax.set_xticklabels(cats)
    ax.set_ylabel("测向误差（°）", fontsize=9)
    ax.set_title("Liu 等：一人时环形略好，两人时线阵更准", fontsize=10.5, loc="left")
    ax.legend(frameon=False, fontsize=9)
    ax.text(0, -0.2, "仿真，孔径 8 cm，SNR 20 dB", transform=ax.transAxes, fontsize=8, color="#555")
    style(ax)

    fig.suptitle("形状与麦数：线阵平均误差更小、环形漏检略少；2 → 4 麦收益大，4 → 6 麦收益小",
                 fontsize=12, x=0.01, ha="left", y=1.02)
    fig.tight_layout()
    out = FIG / "fig_placement_shape_count.png"
    fig.savefig(out, bbox_inches="tight")
    plt.close(fig)
    print(out)


def fig_perturb():
    # Chakrabarty & Habets 表 4：4 麦线阵 3 cm，中间两麦沿轴向移 5 mm、3 mm；逐帧准确率（%）
    conds = ["房间 1\n5 dB", "房间 1\n15 dB", "房间 2\n5 dB", "房间 2\n15 dB"]
    cnn = [(56.2, 57.8), (69.8, 68.3), (54.1, 53.6), (68.2, 68.1)]
    srp = [(22.6, 17.7), (33.6, 30.5), (21.8, 15.1), (38.4, 33.7)]
    fig, ax = plt.subplots(figsize=(9.6, 3.9), dpi=200)
    w = 0.2
    for i, (c, s) in enumerate(zip(cnn, srp)):
        for j, (vals, col, name) in enumerate([(s, GRAY, "SRP-PHAT"), (c, LIN, "CNN")]):
            x0 = i + (j - 0.5) * 2 * w
            ax.bar(x0 - w / 2, vals[0], w, color=col, alpha=0.45, label=f"{name} 无误差" if i == 0 else None)
            ax.bar(x0 + w / 2, vals[1], w, color=col, label=f"{name} 有误差" if i == 0 else None)
            d = vals[1] - vals[0]
            ax.text(x0 + w / 2, vals[1] + 1, f"{d:+.1f}", ha="center", fontsize=8.5,
                    color="#b00020" if d < -2 else "#333")
    ax.set_xticks(range(4))
    ax.set_xticklabels(conds, fontsize=9)
    ax.set_ylabel("逐帧准确率（%）", fontsize=9)
    ax.set_ylim(0, 85)
    ax.legend(frameon=False, fontsize=8.5, ncol=4, loc="upper left")
    style(ax)
    ax.set_title("麦克风位置偏 3–5 mm：SRP-PHAT 掉 3–7 个点，CNN 基本不变", fontsize=12, loc="left")
    ax.text(0, -0.22, "Chakrabarty & Habets：4 麦线阵、间距 3 cm，中间两麦沿轴向反向移 5 mm、3 mm；仿真，RT60 0.45 / 0.53 s",
            transform=ax.transAxes, fontsize=8, color="#555")
    fig.tight_layout()
    out = FIG / "fig_placement_perturb.png"
    fig.savefig(out, bbox_inches="tight")
    plt.close(fig)
    print(out)


if __name__ == "__main__":
    fig_shape_count()
    fig_perturb()
