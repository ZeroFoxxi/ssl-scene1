# -*- coding: utf-8 -*-
"""麦克风数量与波束个数的关系图（读 out/bf_beam_count.json）→ figures/fig_beam_count.png
三栏：① 需要几个预设波束（覆盖 ±60°、最差损失 ≤1 dB，稳健超指向，0.5–4 kHz）；② 转到 ±60° 不出栅瓣的最高频率；③ 正对说话人的阵列增益。
三组阵列：线阵孔径固定 17.5 cm、线阵间距固定 4.3 cm（孔径随麦数增大）、环形半径固定 5 cm；只画 2–6 麦（8 麦暂不看）。
运行：python scripts/plot_beam_count.py
"""
import json, os
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(os.path.dirname(ROOT))
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "Noto Sans CJK SC", "WenQuanYi Zen Hei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False
NAVY, BLUE, TEAL = "#134074", "#5B8DB8", "#2A9D8F"


def main():
    d = json.load(open(os.path.join(ROOT, "out", "bf_beam_count.json"), encoding="utf-8"))
    groups = [("fixed_aperture", "线阵 · 长度固定 17.5 cm", NAVY, "-", "o"), ("fixed_spacing", "线阵 · 间距固定 4.3 cm（越多越长）", BLUE, "--", "s"),
              ("ring_r5", "环形 · 半径固定 5 cm", TEAL, "-", "D")]
    fig, axs = plt.subplots(1, 3, figsize=(13.5, 4.3))
    for key, lab, col, ls, mk in groups:
        rows = [r for r in d[key] if r["N"] <= 6]; N = [r["N"] for r in rows]           # mentor：8 麦暂不看，只画到 6 麦
        K = [r["SD0|0.5–4 kHz"]["K≤1dB"] for r in rows]
        gf = [min(r["grating_free_hz"] or 0, 8000) / 1000 for r in rows]
        gain = [r["SD0|0.5–4 kHz"]["steer_gain_dB"] for r in rows]
        axs[0].plot(N, K, ls, color=col, marker=mk, lw=2.2, label=lab)
        axs[1].plot(N, gf, ls, color=col, marker=mk, lw=2.2)
        axs[2].plot(N, gain, ls, color=col, marker=mk, lw=2.2)
        for n, k in zip(N, K):
            if n in (2, 4, 6):
                axs[0].annotate(str(k), (n, k), textcoords="offset points", xytext=(6, -3 if key == "ring_r5" else 4), fontsize=9.5, color=col, fontweight="bold")
    for ax, t, yl in ((axs[0], "需要几个预设波束（最差损失 ≤1 dB）", "波束个数"), (axs[1], "不出栅瓣（假方向）到多少频率", "kHz（转到 ±60°）"),
                      (axs[2], "正对说话人的阵列增益", "dB（对扩散噪声）")):
        for n in (2, 4, 6):
            ax.axvspan(n - 0.35, n + 0.35, color="#F2F2F2", zorder=0)
        ax.set_xticks(range(2, 7)); ax.set_xlabel("麦克风数量", fontsize=10.5); ax.set_ylabel(yl, fontsize=10)
        ax.set_title(t, fontsize=11.5, color="#262626"); ax.grid(axis="y", color="#EEEEEE"); ax.spines[["top", "right"]].set_visible(False)
    axs[0].set_ylim(0, 12.5); axs[1].set_ylim(0, 8.6); axs[1].axhline(8, color="#BFBFBF", lw=0.8, ls=":")
    axs[1].text(2.1, 8.15, "8 kHz（语音上限）", fontsize=8.5, color="#7F7F7F")
    axs[0].legend(fontsize=8.8, frameon=False, loc="lower right")
    fig.text(0.5, 0.01, "自由场计算：稳健超指向（白噪声增益 ≥ 0 dB），0.5–4 kHz；预设波束在 ±60° 均匀分布；灰底为重点关注的 2 / 4 / 6 麦", ha="center", fontsize=9, color="#595959")
    fig.tight_layout(rect=(0, 0.04, 1, 1)); fig.savefig(os.path.join(REPO, "figures", "fig_beam_count.png"), dpi=170); plt.close(fig)
    print("ok")


if __name__ == "__main__":
    main()
