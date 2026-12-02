# -*- coding: utf-8 -*-
"""run_screen_placement.py 的汇总与图。
输出：out/screen_placement_summary.json / .txt；figures/fig_place_layout.png（中屏正视示意：各摆放方案与扬声器）、
      fig_place_beam.png（波束拾音：合计信噪比提升）、fig_place_doa.png（测向 ≤10° 比例）、fig_place_echo.png（各类干扰的抑制）。
"""
import json, os, sys
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(os.path.dirname(os.path.dirname(ROOT)), "figures")
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, FancyBboxPatch

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "Noto Sans CJK SC", "WenQuanYi Zen Hei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False
LOC_COL = {"上边框": "#134074", "下边框": "#5B8DB8", "两端": "#8C96A3", "摄像头模组": "#2A9D8F"}
END_COL = "#E9A23B"
ORDER = ["上边框 · 2 麦 6 cm", "上边框 · 4 麦线阵 17.5 cm", "上边框 · 6 麦线阵 17.5 cm",
         "下边框 · 2 麦 6 cm", "下边框 · 4 麦线阵 17.5 cm", "下边框 · 6 麦线阵 17.5 cm",
         "两端 · 2 麦", "两端 · 4 麦", "两端 · 6 麦",
         "摄像头模组 · 4 麦小环 r5 cm", "摄像头模组 · 6 麦环形 r5 cm", "摄像头模组 · 2 麦端射 2.5 cm", "摄像头模组 · 4 麦端射 4.5 cm"]
SPK = ["下方", "两侧"]


def col(cfg, form):
    return END_COL if form == "端射" else LOC_COL[cfg.split(" · ")[0]]


def summarize(rows):
    S = {}
    for size in sorted({r["size"] for r in rows}) + ["全部"]:
        for cfg in ORDER:
            sel = [r for r in rows if r["config"] == cfg and (size == "全部" or r["size"] == size)]
            if not sel:
                continue
            s = {"n": len(sel), "form": sel[0]["form"], "M": sel[0]["M"], "el_mean": round(float(np.mean([r["el"] for r in sel])), 1)}
            for cond in ("空调", "回声下方", "回声两侧"):
                k = f"doa_err_{cond}"
                v = [r[k] for r in sel if r.get(k) not in (None, "")]
                if v:
                    v = np.array(v, float)
                    s[f"doa_acc10_{cond}"] = round(float(np.mean(v <= 10)), 3); s[f"doa_med_{cond}"] = round(float(np.median(v)), 1)
            for k in sel[0]:
                if k.startswith("g["):
                    v = [r[k] for r in sel if r.get(k) not in (None, "")]
                    if v:
                        s[k] = round(float(np.mean(np.array(v, float))), 2)
            S[(size, cfg)] = s
    return S


def fig_layout():
    """中屏正视示意（65 英寸比例）：各麦克风方案与两种扬声器位置。"""
    fig, ax = plt.subplots(figsize=(10, 5.2))
    w, h, zb = 1.45, 0.82, 0.0
    ax.add_patch(FancyBboxPatch((-w / 2, zb), w, h, boxstyle="round,pad=0.01,rounding_size=0.02", fc="#E9EEF4", ec="#404040", lw=2))
    ax.text(0, zb + h / 2, "会议中屏（65 英寸示意）", ha="center", va="center", fontsize=18.6, color="#595959")
    # 上边框线阵（17.5 cm，居中，摄像头模组在它上方）
    for x in np.linspace(-0.0875, 0.0875, 6):
        ax.add_patch(Circle((x, h + 0.012), 0.008, fc="#134074", zorder=4))
    ax.annotate("上边框线阵（居中，17.5 cm）", (-0.06, h + 0.012), (-0.95, h + 0.13), fontsize=15.5, color="#134074",
                arrowprops=dict(arrowstyle="-", color="#134074"))
    # 摄像头模组（伸出屏幕前方，位于上边框中间）
    ax.add_patch(FancyBboxPatch((-0.1, h + 0.03), 0.2, 0.08, boxstyle="round,pad=0.005", fc="#D8EFEC", ec="#2A9D8F", lw=1.5))
    ax.add_patch(Circle((0, h + 0.07), 0.018, fc="#404040"))
    for k in range(6):
        t = np.deg2rad(60 * k); ax.add_patch(Circle((0.065 * np.cos(t), h + 0.07 + 0.026 * np.sin(t)), 0.006, fc="#2A9D8F"))
    ax.annotate("摄像头模组：小环 / 端射", (0.0, h + 0.11), (-0.25, h + 0.27), fontsize=15.5, color="#2A9D8F",
                arrowprops=dict(arrowstyle="-", color="#2A9D8F"))
    # 下边框线阵
    for x in np.linspace(-0.0875, 0.0875, 6):
        ax.add_patch(Circle((x, zb - 0.015), 0.008, fc="#5B8DB8"))
    ax.annotate("下边框线阵（居中）", (0.09, zb - 0.015), (0.25, zb - 0.2), fontsize=15.5, color="#5B8DB8", arrowprops=dict(arrowstyle="-", color="#5B8DB8"))
    # 两端
    for s_ in (-1, 1):
        for g in (-0.035, 0.0, 0.035):
            ax.add_patch(Circle((s_ * (w / 2 - 0.08) + g, h + 0.012), 0.008, fc="#8C96A3"))
    ax.annotate("两端（每角 1–3 个）", (w / 2 - 0.08, h + 0.02), (0.5, h + 0.13), fontsize=15.5, color="#5F6B78", arrowprops=dict(arrowstyle="-", color="#8C96A3"))
    # 扬声器
    for s_ in (-1, 1):
        ax.add_patch(Rectangle((s_ * (w / 2 - 0.15) - 0.05, zb - 0.09), 0.1, 0.05, fc="#C0392B", alpha=0.75))
        ax.add_patch(Rectangle((s_ * (w / 2 + 0.06) - 0.025, zb + h / 2 - 0.08), 0.05, 0.16, fc="#C0392B", alpha=0.35))
    ax.text(-(w / 2 - 0.15), zb - 0.16, "扬声器（下方）", ha="center", fontsize=14.7, color="#C0392B")
    ax.text(-(w / 2 + 0.09), zb + h / 2 - 0.16, "扬声器\n（两侧）", ha="right", va="top", fontsize=14.7, color="#C0392B")
    ax.set_xlim(-1.05, 1.05); ax.set_ylim(-0.3, h + 0.33); ax.set_aspect("equal"); ax.axis("off")
    fig.tight_layout(); fig.savefig(os.path.join(FIG, "fig_place_layout.png"), dpi=170); plt.close(fig)


def short(cfg):
    return cfg.replace(" · ", "\n").replace("线阵 ", "").replace("小环 ", "环 ").replace("环形 ", "环 ")


def fig_beam(S):
    cfgs = [c for c in ORDER if ("全部", c) in S]
    fig, axs = plt.subplots(1, 2, figsize=(15, 5.2), sharey=True)
    for ax, spk in zip(axs, SPK):
        x = np.arange(len(cfgs)); wbar = 0.26
        for j, (bt, lab, alpha) in enumerate([("可转向 SD0", "可转向（稳健超指向）", 1.0), ("固定5 SD0", "固定 5 个波束", 0.55), ("MVDR", "自适应 MVDR（上限）", 0.3)]):
            v = []
            for c in cfgs:
                s = S[("全部", c)]
                if bt == "MVDR":
                    v.append(s.get(f"g[MVDR（回声{spk}）][合计{spk}]", np.nan))
                elif s["form"] == "端射":
                    v.append(s.get(f"g[固定朝前 SD0][合计{spk}]", np.nan) if j == 0 else np.nan)
                else:
                    v.append(s.get(f"g[{bt}][合计{spk}]", np.nan))
            ax.bar(x + (j - 1) * wbar, v, wbar, color=[col(c, S[("全部", c)]["form"]) for c in cfgs], alpha=alpha, label=lab, edgecolor="white")
        ax.axhline(0, color="#404040", lw=0.8)
        ax.set_xticks(x); ax.set_xticklabels([short(c) for c in cfgs], fontsize=8)
        ax.set_title(f"扬声器在屏幕{spk}：信噪比提升（空调 + 回声残留 + 自噪声）", fontsize=11); ax.grid(axis="y", alpha=0.25)
    axs[0].set_ylabel("比单个麦克风提高（dB）")
    from matplotlib.patches import Patch
    axs[1].legend(handles=[Patch(fc="#555", alpha=a, label=l) for l, a in [("可转向（稳健超指向；端射为固定朝前）", 1.0), ("固定 5 个波束", 0.55), ("自适应 MVDR（上限）", 0.3)]], fontsize=8.5, loc="upper left")
    fig.tight_layout(); fig.savefig(os.path.join(FIG, "fig_place_beam.png"), dpi=160); plt.close(fig)


def fig_doa(S):
    cfgs = [c for c in ORDER if ("全部", c) in S and "doa_acc10_空调" in S[("全部", c)]]
    fig, ax = plt.subplots(figsize=(12, 4.6))
    x = np.arange(len(cfgs)); wbar = 0.27
    for j, (cond, lab, alpha) in enumerate([("空调", "空调噪声", 1.0), ("回声下方", "+ 回声（扬声器在下方）", 0.6), ("回声两侧", "+ 回声（扬声器在两侧）", 0.35)]):
        v = [100 * S[("全部", c)][f"doa_acc10_{cond}"] for c in cfgs]
        b = ax.bar(x + (j - 1) * wbar, v, wbar, color=[col(c, "") for c in cfgs], alpha=alpha, label=lab, edgecolor="white")
        if j == 0:
            for xi, vi in zip(x, v): ax.text(xi - wbar, vi + 1, f"{vi:.0f}", ha="center", fontsize=7.5)
    ax.set_xticks(x); ax.set_xticklabels([short(c) for c in cfgs], fontsize=8.5); ax.set_ylim(0, 105)
    ax.set_ylabel("测向误差 ≤10° 的比例（%）"); ax.set_title("测向（SRP-PHAT，开口后 0.5 s）", fontsize=11); ax.grid(axis="y", alpha=0.25)
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(fc="#555", alpha=a, label=l) for l, a in [("空调噪声", 1.0), ("+ 回声（扬声器在下方）", 0.6), ("+ 回声（扬声器在两侧）", 0.35)]], fontsize=8.5, loc="lower left")
    fig.tight_layout(); fig.savefig(os.path.join(FIG, "fig_place_doa.png"), dpi=160); plt.close(fig)


def fig_echo(S):
    cfgs = [c for c in ORDER if ("全部", c) in S]
    kinds = [("空调", "吊顶空调"), ("回声下方", "回声：扬声器在下方"), ("回声两侧", "回声：扬声器在两侧"), ("人", "另一位说话人")]
    fig, axs = plt.subplots(1, 4, figsize=(16, 4.8), sharey=True)
    for ax, (k, lab) in zip(axs, kinds):
        v = []
        for c in cfgs:
            s = S[("全部", c)]
            v.append(s.get(f"g[固定朝前 SD0][{k}]") if s["form"] == "端射" else s.get(f"g[可转向 SD0][{k}]"))
        ax.barh(np.arange(len(cfgs)), v, color=[col(c, S[("全部", c)]["form"]) for c in cfgs])
        ax.axvline(0, color="#404040", lw=0.8); ax.set_title(lab, fontsize=11); ax.grid(axis="x", alpha=0.25)
        ax.set_yticks(np.arange(len(cfgs))); ax.set_yticklabels([c for c in cfgs], fontsize=8.5); ax.invert_yaxis()
        ax.set_xlabel("抑制（dB，稳健超指向）")
    fig.tight_layout(); fig.savefig(os.path.join(FIG, "fig_place_echo.png"), dpi=160); plt.close(fig)


def main():
    d = json.load(open(os.path.join(ROOT, "out", "screen_placement.json"), encoding="utf-8"))
    rows = d["rows"]; S = summarize(rows)
    lines = []
    for (size, cfg), s in S.items():
        if size != "全部":
            continue
        doa = " / ".join(f"{100 * s[f'doa_acc10_{c}']:.0f}%" for c in ("空调", "回声下方", "回声两侧")) if "doa_acc10_空调" in s else "—"
        main_b = "固定朝前 SD0" if s["form"] == "端射" else "可转向 SD0"
        g = lambda k: s.get(f"g[{main_b}][{k}]", float("nan"))
        lines.append(f"{cfg:<26} 仰角 {s['el_mean']:5.1f}° | 测向 ≤10° 空调/回声下/回声侧 {doa:<16} | {main_b}：空调 {g('空调'):5.1f} 回声下 {g('回声下方'):5.1f} 回声侧 {g('回声两侧'):5.1f} 人 {g('人'):5.1f} 自噪声 {g('自噪声'):5.1f} 合计下 {g('合计下方'):5.1f} 合计侧 {g('合计两侧'):5.1f}"
                     + ("" if s["form"] == "端射" else f" | 固定5 合计下 {s.get('g[固定5 SD0][合计下方]', float('nan')):5.1f} 测向转向 合计下 {s.get('g[测向转向 SD0][合计下方]', float('nan')):5.1f}")
                     + f" | MVDR 合计下 {s.get('g[MVDR（回声下方）][合计下方]', float('nan')):5.1f} 合计侧 {s.get('g[MVDR（回声两侧）][合计两侧]', float('nan')):5.1f}")
    txt = "\n".join(lines); print(txt)
    out = os.path.join(ROOT, "out")
    open(os.path.join(out, "screen_placement_summary.txt"), "w", encoding="utf-8").write(txt + "\n")
    json.dump({f"{k[0]}|{k[1]}": v for k, v in S.items()}, open(os.path.join(out, "screen_placement_summary.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    fig_layout(); fig_beam(S); fig_doa(S); fig_echo(S)


if __name__ == "__main__":
    main()
