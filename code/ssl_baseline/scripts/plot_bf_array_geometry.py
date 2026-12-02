# -*- coding: utf-8 -*-
"""bf_array_geometry.py 结果的图（读 out/bf_array_geometry.json，波束形状按同一套公式重算）。
配色：形态用颜色区分（侧射 深蓝、环形 青绿、端射 琥珀），麦克风数用线型区分（2 麦 点线、4 麦 虚线、6 麦 实线）。
输出：figures/fig_bf_di.png（聚焦随频率）、fig_bf_topview.png（俯视波束形状）、fig_bf_fixed.png（固定 / 可转向）
"""
import json, os, sys
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import bf_array_geometry as G
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "Noto Sans CJK SC", "WenQuanYi Zen Hei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False
COL = {"侧射": "#134074", "环形": "#2A9D8F", "端射": "#E9A23B"}
LS = {2: ":", 4: "--", 6: "-"}
FIG = os.path.join(os.path.dirname(os.path.dirname(ROOT)), "figures")
D = json.load(open(os.path.join(ROOT, "out", "bf_array_geometry.json"), encoding="utf-8"))["results"]
SHOW = ["2 麦侧射 6 cm", "2 麦端射 2.5 cm", "4 麦线阵 17.5 cm", "4 麦小环 r5 cm", "4 麦端射 4.5 cm", "6 麦线阵 17.5 cm", "6 麦环形 r5 cm"]


def style(ax):
    ax.grid(alpha=0.25); [s.set_color("#BFBFBF") for s in ax.spines.values()]


def fig_di():
    fs = [250, 500, 1000, 2000, 4000]
    fig, axs = plt.subplots(1, 2, figsize=(12, 4.3), sharey=True)
    for ax, (beam, title) in zip(axs, [("DS", "延迟求和"), ("SD0", "稳健超指向（白噪声增益 ≥ 0 dB，含麦克风误差 1 dB / 5°）")]):
        for nm in SHOW:
            r = D[nm]
            y = [r[beam][str(f)]["DI_dB"] if beam == "DS" else r[beam][str(f)]["DI_err"]["1dB5°"] for f in fs]
            ax.plot(fs, y, color=COL[r["form"]], ls=LS[r["n"]], marker="o", ms=3.5, lw=1.8, label=nm)
        ax.set_xscale("log"); ax.set_xticks(fs); ax.set_xticklabels(["250", "500", "1k", "2k", "4k"])
        ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
        ax.set_title(title, fontsize=10.5); ax.set_xlabel("频率（Hz）"); style(ax)
    axs[0].set_ylabel("指向性指数 DI（dB，对扩散噪声）")
    axs[1].legend(fontsize=8, loc="upper left", ncol=1)
    fig.tight_layout(); fig.savefig(os.path.join(FIG, "fig_bf_di.png"), dpi=160); plt.close(fig)


def fig_topview():
    show = ["4 麦线阵 17.5 cm", "4 麦小环 r5 cm", "4 麦端射 4.5 cm", "6 麦线阵 17.5 cm", "6 麦环形 r5 cm"]
    th = np.deg2rad(G.GRID)
    fig, axs = plt.subplots(2, len(show), figsize=(15, 5.8))
    for j, nm in enumerate(show):
        form, pos = G.ARRAYS[nm]
        for i, f in enumerate((1000, 2000)):
            ax = axs[i, j]
            for st, lw, alpha in ((0.0, 2.0, 1.0), (45.0, 1.4, 0.55)):
                if form == "端射" and st != 0.0:
                    continue
                p = G.pattern(pos, G.weights(pos, st, f, "SD0"), f)
                ref = p[np.argmin(np.abs(G.GRID - st))]
                rr = np.clip((p - ref + 20) / 20, 0, None)                # 0 dB → 1，−20 dB → 0
                ax.plot(rr * np.sin(th), rr * np.cos(th), color=COL[form], lw=lw, alpha=alpha)
            for rad in (0.5, 1.0):
                ax.plot(rad * np.sin(th), rad * np.cos(th), color="#D9D9D9", lw=0.6)
            ax.plot([-1.25, 1.25], [0, 0], color="#404040", lw=3)          # 屏幕
            xy = pos[:, :2] * 4.0                                         # 麦克风位置（放大 4 倍示意），整体画在屏幕线上方
            ax.scatter(xy[:, 0], xy[:, 1] - xy[:, 1].min() + 0.07, s=12, color="#404040", zorder=5)
            ax.set_xlim(-1.3, 1.3); ax.set_ylim(-0.12, 1.35); ax.set_aspect("equal"); ax.axis("off")
            if i == 0:
                ax.set_title(nm, fontsize=10.5)
            if j == 0:
                ax.text(-1.3, 1.25, f"{f // 1000} kHz", fontsize=10, color="#404040")
    fig.text(0.5, 0.01, "俯视图（屏幕在下方，房间在上方）：粗线 = 指向正前方，细线 = 指向 45°（端射阵列不能转向）；半径 = 相对增益，外圈 0 dB、内圈 −10 dB；黑点 = 麦克风（放大示意）；稳健超指向",
             ha="center", fontsize=9.5, color="#595959")
    fig.tight_layout(rect=(0, 0.04, 1, 1)); fig.savefig(os.path.join(FIG, "fig_bf_topview.png"), dpi=160); plt.close(fig)


def fig_fixed():
    show = ["4 麦线阵 17.5 cm", "4 麦小环 r5 cm", "6 麦线阵 17.5 cm", "6 麦环形 r5 cm", "4 麦端射 4.5 cm"]
    fig, axs = plt.subplots(1, 2, figsize=(12, 4.2), sharey=True)
    for ax, (beam, title) in zip(axs, [("DS", "延迟求和"), ("SD0", "稳健超指向")]):
        for nm in show:
            r = D[nm]; ag = r[beam + "_AG_vs_angle"]; a = np.array(ag["angles"]); m = a >= 0
            ax.plot(a[m], np.array(ag["steered"])[m], color=COL[r["form"]], ls=LS[r["n"]], lw=1.8, label=f"{nm}：可转向" if r["form"] != "端射" else f"{nm}：固定朝前")
            if r["form"] != "端射":
                ax.plot(a[m], np.array(ag["fixed5"])[m], color=COL[r["form"]], ls=LS[r["n"]], lw=0.9, alpha=0.6)
        ax.set_title(f"{title}：粗线 可转向（正对说话人），细线 固定 5 个波束", fontsize=10); ax.set_xlabel("说话人方位（°，0 = 正前方）"); style(ax)
    axs[0].set_ylabel("对说话人方向的阵列增益（dB，0.5–4 kHz）")
    axs[1].legend(fontsize=8, loc="lower left")
    fig.tight_layout(); fig.savefig(os.path.join(FIG, "fig_bf_fixed.png"), dpi=160); plt.close(fig)


if __name__ == "__main__":
    fig_di(); fig_topview(); fig_fixed()
    for old in ("fig_bf_beamwidth.png", "fig_bf_patterns.png"):
        p = os.path.join(FIG, old)
        if os.path.exists(p): os.remove(p)
    print("ok")
