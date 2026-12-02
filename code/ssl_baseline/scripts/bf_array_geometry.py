# -*- coding: utf-8 -*-
"""会议中屏：阵列形态 × 麦克风数量 → 波束聚焦；固定波束与可转向波束（理想自由场计算）。

回答 mentor 12-01 / 12-02 的问题（只看 2 / 4 / 6 麦；规划第 8 页"形态与聚焦"）：
  阵列（水平面内；屏幕 / 前墙沿 x 轴，房间在 +y 方向；方位 θ 从正前方算起，向右为正）：
    2 麦：间距 3.5 / 6 / 10.5 cm（沿屏幕）
    4 麦：线阵孔径 6 / 10.5 / 17.5 cm（沿屏幕）；小环（方形）半径 3 / 5 cm（水平放置，如摄像头模组顶部）
    6 麦：线阵孔径 10.5 / 17.5 cm；环形（六边形）半径 4 / 5 cm
  波束：延迟求和（DS）；超指向（扩散噪声下的 MVDR，对角加载使白噪声增益 WNG ≥ −10 dB）
指标（频率 250–4000 Hz）：
  1. 聚焦：−3 dB 主瓣宽度（只在前方半平面 ±90° 内量）、指向性指数 DI（对扩散噪声）、白噪声增益 WNG；
  2. 可转向：指向 0° / 30° / 60° 时的主瓣宽度；
  3. 固定 K 个波束（均匀分布在 ±60°）对比可转向（只比延迟求和；超指向的增益在偏离指向时可大于 1，不宜这样比）：说话人在 ±60° 内任意位置时，取最好的一个固定波束，
     语音频带（0.5–4 kHz）平均增益比"正对说话人的波束"低多少（平均与最坏）；
  4. 测向偏 10° 时 DS 波束的目标损失（0.5–4 kHz 平均）；
  5. 空间混叠：前方半平面内出现与主瓣同高的栅瓣的最低频率。
不含混响、阵元误差、机身遮挡与安装面反射——只说明形态与孔径本身的上限量级。
运行：python scripts/bf_array_geometry.py  →  out/bf_array_geometry.json、figures/fig_bf_*.png
"""
import json, os
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
C = 343.0
WNG_MIN_DB = -10.0
FREQS = [250, 500, 1000, 2000, 4000]
FB = np.arange(500, 4001, 125)                                      # 语音频带（计算平均用）
GRID = np.arange(-90.0, 90.01, 0.5)                                 # 前方半平面


def lin(n, ap):
    x = (np.arange(n) - (n - 1) / 2) * (ap / (n - 1) if n > 1 else 0)
    return np.stack([x, np.zeros(n), np.zeros(n)], 1)


def ring(n, r, rot=0.0):
    t = np.deg2rad(rot + 360.0 * np.arange(n) / n)
    return np.stack([r * np.sin(t), r * np.cos(t), np.zeros(n)], 1)


ARRAYS = {
    "2 麦 3.5 cm": lin(2, 0.035), "2 麦 6 cm": lin(2, 0.06), "2 麦 10.5 cm": lin(2, 0.105),
    "4 麦线阵 6 cm": lin(4, 0.06), "4 麦线阵 10.5 cm": lin(4, 0.105), "4 麦线阵 17.5 cm": lin(4, 0.175),
    "4 麦小环 r3 cm": ring(4, 0.03, 45), "4 麦小环 r5 cm": ring(4, 0.05, 45),
    "6 麦线阵 10.5 cm": lin(6, 0.105), "6 麦线阵 17.5 cm": lin(6, 0.175),
    "6 麦环形 r4 cm": ring(6, 0.04), "6 麦环形 r5 cm": ring(6, 0.05),
}


def steer(pos, th, f):
    u = np.array([np.sin(np.deg2rad(th)), np.cos(np.deg2rad(th)), 0.0])
    return np.exp(2j * np.pi * f * (pos @ u) / C)


def diffuse(pos, f):
    d = np.linalg.norm(pos[:, None] - pos[None], axis=-1)
    return np.sinc(2 * f * d / C)


def di_wng(w, a, G):
    num = np.abs(w.conj() @ a) ** 2
    return 10 * np.log10(num / np.real(w.conj() @ G @ w)), 10 * np.log10(num / np.real(w.conj() @ w))


def weights(pos, th, f, kind):
    a = steer(pos, th, f)
    if kind == "DS":
        return a / len(a)
    G = diffuse(pos, f)
    for mu in np.logspace(-6, 2, 161):                                 # 超指向：加载到 WNG ≥ −10 dB
        Gi = np.linalg.solve(G + mu * np.eye(len(a)), a)
        w = Gi / (a.conj() @ Gi)
        if di_wng(w, a, G)[1] >= WNG_MIN_DB:
            return w
    return a / len(a)


def pattern(pos, w, f, grid=GRID):
    A = np.stack([steer(pos, t, f) for t in grid])
    return 10 * np.log10(np.abs(A @ w.conj()) ** 2 + 1e-12)


def beamwidth(pos, th, f, kind):
    """−3 dB 主瓣宽度（°）：从指向方向向两侧找第一次低于峰值 3 dB 的位置；在 ±90° 内找不到的一侧记到 ±90°。"""
    w = weights(pos, th, f, kind); p = pattern(pos, w, f)
    i0 = int(np.argmin(np.abs(GRID - th))); ref = p[i0]
    lo = i0
    while lo > 0 and p[lo] > ref - 3: lo -= 1
    hi = i0
    while hi < len(GRID) - 1 and p[hi] > ref - 3: hi += 1
    return float(GRID[hi] - GRID[lo]), bool(lo == 0 or hi == len(GRID) - 1)


def band_gain(pos, w_of_f, th):
    """语音频带平均功率增益（dB）：w_of_f(f) 给出各频率的权重，说话人在 th。"""
    g = [np.abs(w_of_f(f).conj() @ steer(pos, th, f)) ** 2 for f in FB]
    return 10 * np.log10(np.mean(g))


def fixed_vs_steer(pos, K, kind, span=60.0):
    centers = np.linspace(-span, span, K)
    W = {c: {f: weights(pos, c, f, kind) for f in FB} for c in centers}
    talkers = np.arange(-span, span + 0.01, 2.5)
    loss = []
    for t in talkers:
        best = max(band_gain(pos, lambda f, c=c: W[c][f], t) for c in centers)
        ideal = band_gain(pos, lambda f: weights(pos, t, f, kind), t)
        loss.append(ideal - best)
    return float(np.mean(loss)), float(np.max(loss))


def alias_freq(pos, th=0.0, kind="DS"):
    """前方半平面内出现与主瓣同高（≥ −1 dB）的栅瓣的最低频率（Hz），250 Hz 步进到 8 kHz。"""
    for f in np.arange(250, 8001, 125):
        w = weights(pos, th, f, kind); p = pattern(pos, w, f); ref = p[np.argmin(np.abs(GRID - th))]
        bw, _ = beamwidth(pos, th, f, kind)
        far = np.abs(GRID - th) > max(bw, 20)
        if far.any() and p[far].max() >= ref - 1:
            return int(f)
    return None


def main():
    res = {}
    for name, pos in ARRAYS.items():
        r = {"n": len(pos), "aperture_cm": round(100 * float(np.ptp(pos[:, 0]) if np.ptp(pos[:, 1]) < 1e-9 else 2 * np.max(np.linalg.norm(pos[:, :2], axis=1))), 1)}
        for kind in ("DS", "超指向"):
            q = {}
            for f in FREQS:
                a, G = steer(pos, 0.0, f), diffuse(pos, f)
                w = weights(pos, 0.0, f, kind)
                di, wng = di_wng(w, a, G)
                q[f] = {"DI_dB": round(float(di), 2), "WNG_dB": round(float(wng), 2),
                        "BW": {th: beamwidth(pos, th, f, kind) for th in (0, 30, 60)}}
            r[kind] = q
        r["DS_fixedK"] = {K: [round(x, 2) for x in fixed_vs_steer(pos, K, "DS")] for K in (3, 5, 7)}   # 只比延迟求和（增益 ≤ 1，含义清楚）
        r["DS_beams_for_1dB"] = next((K for K in range(2, 13) if fixed_vs_steer(pos, K, "DS")[1] <= 1.0), None)  # 最坏损失 ≤1 dB 需要的固定波束数
        fb_err = [np.abs((steer(pos, 10.0, f) / len(pos)).conj() @ steer(pos, 0.0, f)) ** 2 for f in FB]
        r["DS_err10_loss_dB"] = round(float(-10 * np.log10(np.mean(fb_err))), 2)
        r["alias_hz"] = alias_freq(pos)
        res[name] = r
        print(f"{name}: 1k BW {r['DS'][1000]['BW'][0][0]:.0f}° / 2k {r['DS'][2000]['BW'][0][0]:.0f}° / 4k {r['DS'][4000]['BW'][0][0]:.0f}°；"
              f"DI 1k {r['DS'][1000]['DI_dB']} 超指向 {r['超指向'][1000]['DI_dB']}；固定5波束损失 DS {r['DS_fixedK'][5]}，≤1dB 需 {r['DS_beams_for_1dB']} 个；偏10° {r['DS_err10_loss_dB']} dB；混叠 {r['alias_hz']}", flush=True)
    out = {"setup": {"what": "阵列形态 × 麦克风数量 → 波束聚焦；固定 / 可转向（理想自由场、远场、各向同性扩散噪声）",
                     "freqs_hz": FREQS, "band_hz": [int(FB[0]), int(FB[-1])], "wng_min_db": WNG_MIN_DB, "fixed_span_deg": 60, "c": C,
                     "geometry": "屏幕沿 x 轴，房间在 +y；线阵沿屏幕；环形水平放置；方位从正前方算起",
                     "note": "主瓣宽度只在前方半平面量，超出 ±90° 记到边界（标 True）；不含混响、阵元误差、机身遮挡与安装面反射"},
           "results": res}
    os.makedirs(os.path.join(ROOT, "out"), exist_ok=True)
    json.dump(out, open(os.path.join(ROOT, "out", "bf_array_geometry.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    plot(res)


def plot(res):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.ticker
    import matplotlib.pyplot as plt
    plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "Noto Sans CJK SC", "WenQuanYi Zen Hei", "SimHei"]
    plt.rcParams["axes.unicode_minus"] = False
    figdir = os.path.join(os.path.dirname(os.path.dirname(ROOT)), "figures"); os.makedirs(figdir, exist_ok=True)
    fs = np.array([250, 375, 500, 750, 1000, 1500, 2000, 3000, 4000])
    groups = {"2 麦": [k for k in ARRAYS if k.startswith("2 麦")], "4 麦": [k for k in ARRAYS if k.startswith("4 麦")],
              "6 麦": [k for k in ARRAYS if k.startswith("6 麦")]}
    fig, axs = plt.subplots(1, 3, figsize=(13, 4), sharey=True)
    for ax, (g, names) in zip(axs, groups.items()):
        for nm in names:
            bw = [beamwidth(ARRAYS[nm], 0, f, "DS")[0] for f in fs]
            ax.plot(fs, bw, marker="o", ms=3, label=nm.replace(g + " ", ""), ls="-" if "环" not in nm else "--")
        ax.set_xscale("log"); ax.set_xticks([250, 500, 1000, 2000, 4000]); ax.set_xticklabels(["250", "500", "1k", "2k", "4k"])
        ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
        ax.set_title(f"{g}（延迟求和，指向正前方）"); ax.set_xlabel("频率（Hz）"); ax.grid(alpha=0.3); ax.legend(fontsize=8)
    axs[0].set_ylabel("−3 dB 主瓣宽度（°；180 = 前方无聚焦）")
    fig.tight_layout(); fig.savefig(os.path.join(figdir, "fig_bf_beamwidth.png"), dpi=150); plt.close(fig)
    show = ["4 麦线阵 10.5 cm", "4 麦小环 r3 cm", "6 麦线阵 17.5 cm", "6 麦环形 r5 cm"]
    fig, axs = plt.subplots(2, 4, figsize=(15, 6), sharey=True)
    for j, nm in enumerate(show):
        for i, f in enumerate((1000, 2000)):
            ax = axs[i, j]
            for th, col in ((0, "#134074"), (60, "#C0392B")):
                for kind, ls in (("DS", "-"), ("超指向", "--")):
                    p = pattern(ARRAYS[nm], weights(ARRAYS[nm], th, f, kind), f)
                    ax.plot(GRID, np.maximum(p - p.max(), -30), color=col, ls=ls, lw=1.3, label=f"指向 {th}° {kind}" if (i == 0 and j == 0) else None)
            ax.set_title(f"{nm}  {f // 1000} kHz", fontsize=10); ax.grid(alpha=0.3); ax.set_xlim(-90, 90); ax.set_xticks([-90, -60, -30, 0, 30, 60, 90])
            if j == 0: ax.set_ylabel("相对增益（dB）")
            if i == 1: ax.set_xlabel("方位（°）")
    axs[0, 0].legend(fontsize=7, loc="lower left")
    fig.tight_layout(); fig.savefig(os.path.join(figdir, "fig_bf_patterns.png"), dpi=150); plt.close(fig)


if __name__ == "__main__":
    main()
