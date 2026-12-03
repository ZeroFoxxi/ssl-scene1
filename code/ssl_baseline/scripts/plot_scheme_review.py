# -*- coding: utf-8 -*-
"""研究 G（方案复核）的图。读 out/scheme_review_summary.json（先运行 summarize_scheme_review.py）。
  figures/fig_review_map.png    各方案：测向 ≤10°（横轴）× 拾音（纵轴）；左：阶段一（5 个预设波束，双讲），右：阶段二（稳健 MVDR，远端安静）；竞品同类配置标出
  figures/fig_review_rooms.png  主要方案在小 / 中 / 大会议室的测向，以及测向随距离的变化
  figures/fig_review_dual.png   对话（A→B→A→B）：单跟踪 vs 双跟踪波束，开口后 0–0.5 s 的提升与 2 s 内未对准比例
运行：python scripts/plot_scheme_review.py
"""
import json, os
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(os.path.dirname(ROOT))
OUT, FIG = os.path.join(ROOT, "out"), os.path.join(REPO, "figures")
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "Noto Sans CJK SC", "WenQuanYi Zen Hei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False
TEAL, TEAL2, BLUE, NAVY, PURPLE, AMBER, GRAY, RED = "#2A9D8F", "#7CC6BC", "#5B8DB8", "#134074", "#7B5EA7", "#E9A23B", "#8C96A3", "#C0392B"
# 方案 → (短名, 颜色, 竞品标注)
STY = {
    "摄像头模组 · 6 麦水平环形 r5": ("6 麦水平环形 r5（推荐）", TEAL, ""),
    "摄像头模组 · 6 麦水平环形 r4": ("6 麦水平环形 r4", TEAL2, ""),
    "摄像头模组 · 6 麦水平环形 r7.5": ("6 麦水平环形 r7.5", TEAL2, ""),
    "摄像头前脸 · 6 麦竖直环形 r5": ("6 麦竖直环形 r5（前脸）", PURPLE, ""),
    "摄像头前脸 · 6 麦 2×3 平面阵": ("6 麦 2×3 平面阵（前脸）", PURPLE, ""),
    "摄像头模组 · 4 麦小环 r5": ("4 麦小环 r5", TEAL2, ""),
    "摄像头模组 · 4 麦方阵 6.6 cm": ("4 麦方阵 6.6 cm", TEAL2, "XMOS 类"),
    "下边框 · 6 麦线阵 17.5 cm": ("屏下 6 麦线阵", BLUE, "Rally Bar 类"),
    "上边框 · 6 麦线阵 17.5 cm": ("屏上 6 麦线阵", NAVY, "Rally Bar 类"),
    "下边框 · 4 麦线阵 17.5 cm": ("屏下 4 麦线阵", BLUE, ""),
}
MAIN = ["摄像头模组 · 6 麦水平环形 r5", "下边框 · 6 麦线阵 17.5 cm", "摄像头模组 · 4 麦方阵 6.6 cm", "摄像头前脸 · 6 麦竖直环形 r5", "上边框 · 6 麦线阵 17.5 cm"]


# 标签位置（点偏移，水平对齐）：左图 / 右图
OFF = {
    "摄像头模组 · 6 麦水平环形 r5": [(9, 5, "left"), (9, 4, "left")],
    "摄像头模组 · 6 麦水平环形 r4": [(9, -12, "left"), (9, -10, "left")],
    "摄像头模组 · 6 麦水平环形 r7.5": [(9, -20, "left"), (9, 2, "left")],
    "摄像头前脸 · 6 麦竖直环形 r5": [(-9, -4, "right"), (9, 2, "left")],
    "摄像头前脸 · 6 麦 2×3 平面阵": [(0, -20, "center"), (9, -4, "left")],
    "摄像头模组 · 4 麦小环 r5": [(0, -20, "center"), (0, -20, "center")],
    "摄像头模组 · 4 麦方阵 6.6 cm": [(0, 11, "center"), (0, 11, "center")],
    "下边框 · 6 麦线阵 17.5 cm": [(9, -12, "left"), (0, 11, "center")],
    "上边框 · 6 麦线阵 17.5 cm": [(0, 11, "center"), (-9, -4, "right")],
    "下边框 · 4 麦线阵 17.5 cm": [(9, 2, "left"), (0, -20, "center")],
}


def fig_map(S):
    fig, axs = plt.subplots(1, 2, figsize=(12.5, 5.0))
    for pi, (ax, (ykey, ttl)) in enumerate(zip(axs, (("g[离散5 · 测向][下方]", "阶段一：5 个预设波束按测向选（双讲）"), ("g[MVDR · 实际][无回声]", "阶段二：稳健 MVDR（远端安静）")))):
        for nm, (lab, col, comp) in STY.items():
            s = S["all"].get(nm)
            if not s or "doa10[无回声]" not in s:
                continue
            x, y = s["doa10[无回声]"], s[ykey]
            lo, hi = s["doa10_ci[无回声]"]
            hollow = bool(comp)
            ax.errorbar(x, y, xerr=[[x - lo], [hi - x]], fmt="none", ecolor=col, alpha=0.5, lw=1.2)
            ax.scatter([x], [y], s=150 if "推荐" in lab else 90, facecolor="white" if hollow else col, edgecolor=col, lw=2.2, zorder=3)
            txt = lab + (f" · {comp}" if comp else "")
            dx, dy, ha = OFF[nm][pi]
            ax.annotate(txt, (x, y), xytext=(dx, dy), textcoords="offset points", fontsize=8.5, ha=ha, va="center", color=col if col not in (TEAL2,) else "#3F8F86",
                        fontweight="bold" if "推荐" in lab else "normal")
        ax.set_title(ttl, fontsize=11.5, color=NAVY, fontweight="bold")
        ax.set_xlabel("测向：开口 0.5 s 内误差 ≤10° 的比例（%，远端安静）", fontsize=10)
        ax.set_ylabel("拾音：比单个麦克风提高的信噪比（dB）", fontsize=10)
        ax.grid(alpha=0.3); ax.set_xlim(40, 100)
        if pi == 0:
            ax.set_ylim(-1.8, 7.8)
    fig.text(0.5, 0.005, "实心 = 我们设计的方案；空心 = 按竞品同类配置仿真（孔径按公开资料或设定值）；横向误差线为 95% 置信区间（按房间重抽样）。3 种会议室 × 2 种屏幕 × 20 间，含麦克风误差 1 dB / 5°",
             ha="center", fontsize=8.5, color=GRAY)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(os.path.join(FIG, "fig_review_map.png"), dpi=200); plt.close(fig)


def fig_rooms(S):
    lays = ["小会议室", "长桌", "大会议室"]; names = {"小会议室": "小会议室", "长桌": "中型（长桌）", "大会议室": "大会议室"}
    fig, axs = plt.subplots(1, 2, figsize=(12.5, 4.4), gridspec_kw={"width_ratios": [1.15, 1]})
    ax = axs[0]; w = 0.8 / len(MAIN)
    for i, nm in enumerate(MAIN):
        lab, col, comp = STY[nm]
        v = [S["by_layout"][nm][l].get("doa10[无回声]", np.nan) for l in lays]
        b = ax.bar(np.arange(3) + (i - (len(MAIN) - 1) / 2) * w, v, w * 0.92, color="white" if comp else col, edgecolor=col, lw=1.8,
                   label=lab + (f"（{comp}）" if comp else ""))
        for xx, vv in zip(np.arange(3) + (i - (len(MAIN) - 1) / 2) * w, v):
            ax.text(xx, vv + 1, f"{vv:.0f}", ha="center", fontsize=7.5, color=col)
    ax.set_xticks(range(3)); ax.set_xticklabels([names[l] for l in lays]); ax.set_ylim(0, 122); ax.set_yticks(range(0, 101, 20))
    ax.set_ylabel("测向 ≤10° 的比例（%）"); ax.set_title("三种会议室的测向（远端安静）", fontsize=11.5, color=NAVY, fontweight="bold")
    ax.legend(fontsize=7.8, loc="upper center", ncol=2, framealpha=0.95); ax.grid(axis="y", alpha=0.3)
    ax = axs[1]
    bins = ["0–2 m", "2–4 m", "4–6 m", "6–8 m", "8–20 m"]; xl = ["<2", "2–4", "4–6", "6–8", ">8"]
    for nm in MAIN:
        lab, col, comp = STY[nm]
        v = [S["by_dist"][nm][b].get("doa10[无回声]", np.nan) if S["by_dist"][nm][b]["n"] >= 20 else np.nan for b in bins]
        ax.plot(range(5), v, "-o", color=col, lw=2.2, mfc="white" if comp else col, ms=6)
    ax.set_xticks(range(5)); ax.set_xticklabels(xl); ax.set_xlabel("说话人离阵列的距离（m）"); ax.set_ylim(0, 105)
    ax.set_title("测向随距离（三种会议室合计）", fontsize=11.5, color=NAVY, fontweight="bold"); ax.grid(alpha=0.3)
    fig.tight_layout(); fig.savefig(os.path.join(FIG, "fig_review_rooms.png"), dpi=200); plt.close(fig)


def fig_dual(S):
    nm = "摄像头模组 · 6 麦水平环形 r5"
    mths = [("理想", "理想（开口即对准）", GRAY), ("连续 · 测向", "单跟踪（现方案）", TEAL), ("双跟踪 · 快切", "双跟踪 · 快切", NAVY), ("双跟踪 · 能量", "双跟踪 · 能量", AMBER)]
    fig, axs = plt.subplots(1, 2, figsize=(12.5, 4.2))
    for ax, cond, ttl in ((axs[0], "无回声", "远端安静"), (axs[1], "下方", "双讲")):
        x = S["A2"][nm][cond]
        for gi, grp in enumerate(("首次", "再次")):
            for k, (m, lab, col) in enumerate(mths):
                v = x[f"gER[{m}][{grp}][0–0.5s]"]
                xx = gi * 5 + k
                ax.bar(xx, v, 0.85, color=col, label=lab if gi == 0 else None)
                ax.text(xx, v + (0.08 if v >= 0 else -0.35), f"{v:+.1f}", ha="center", fontsize=8.5, color=col)
                if m != "理想":
                    ax.text(xx, -0.15 + min(0, v) - 0.45, f"未对准\n{x[f'miss2s[{m}][{grp}]']:.0f}%", ha="center", fontsize=7.5, color=GRAY, va="top")
        ax.set_xticks([1.5, 6.5]); ax.set_xticklabels(["第一次开口（新说话人）", "再次开口（说过话的人）"])
        ax.axhline(0, color="k", lw=0.6); ax.set_title(f"6 麦水平环形 · {ttl}：开口后 0–0.5 s 的提升（dB）", fontsize=11, color=NAVY, fontweight="bold")
        ax.grid(axis="y", alpha=0.3)
        lo = min(min(x[f"gER[{m}][{g}][0–0.5s]"] for m, _, _ in mths for g in ("首次", "再次")), 0)
        ax.set_ylim(lo - 1.6, max(x[f"gER[{m}][{g}][0–0.5s]"] for m, _, _ in mths for g in ("首次", "再次")) + 0.8)
    h, l = axs[0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper center", ncol=4, fontsize=9.5, frameon=False, bbox_to_anchor=(0.5, 1.0))
    fig.text(0.5, 0.005, "早期语音（直达 + 50 ms）对 噪声 + 晚期混响 + 另一位说话人 的提升；“未对准” = 开口后 2 s 内波束没有对准（误差 >10°）的比例", ha="center", fontsize=8.5, color=GRAY)
    fig.tight_layout(rect=(0, 0.03, 1, 0.93)); fig.savefig(os.path.join(FIG, "fig_review_dual.png"), dpi=200); plt.close(fig)


if __name__ == "__main__":
    S = json.load(open(os.path.join(OUT, "scheme_review_summary.json"), encoding="utf-8"))["main"]
    fig_map(S); fig_rooms(S); fig_dual(S)
    print("完成")
