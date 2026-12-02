# -*- coding: utf-8 -*-
"""研究 A（波束怎么转）的图。读 out/beam_steering.json（房间）与 out/beam_steering_anechoic.json（消声对照）。
  figures/fig_steer_angle.png    不转向 vs 转向：早期语音对扩散噪声的提升随说话人方位的变化（消声 vs 房间）
  figures/fig_steer_methods.png  各种转向做法的信噪比提升（无回声 / 回声下方）与早期语音损失
  figures/fig_steer_switch.png   换人发言：B 开口后 0–0.5 s 与 0.5–2 s 的提升、切换延迟
运行：python scripts/plot_beam_steering.py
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
TEAL, BLUE, GRAY, RED, AMBER, NAVY = "#2A9D8F", "#5B8DB8", "#8C96A3", "#C0392B", "#E9A23B", "#134074"
RING, LINE = "摄像头模组 · 6 麦环形 r5 cm", "下边框 · 6 麦线阵 17.5 cm"
BINS = [(0, 20), (20, 40), (40, 66)]


def mean(rows, key):
    v = [r[key] for r in rows if r.get(key) is not None]
    return float(np.mean(v)) if v else np.nan


def fig_angle(A1, AN):
    fig, axs = plt.subplots(1, 2, figsize=(11, 4.2), sharey=True)
    x = np.arange(len(BINS))
    for ax, arr, col, ttl in ((axs[0], RING, TEAL, "6 麦环形（摄像头模组，r 5 cm）"), (axs[1], LINE, BLUE, "6 麦线阵（下边框，17.5 cm）")):
        for rows, ls, tag in ((AN, "--", "消声"), (A1, "-", "会议室")):
            fix = [mean([r for r in rows if r["array"] == arr and lo <= abs(r["az"]) < hi], "gdE[不可转向]") for lo, hi in BINS]
            stv = [mean([r for r in rows if r["array"] == arr and lo <= abs(r["az"]) < hi], "gdE[连续 · 测向]") for lo, hi in BINS]
            ax.plot(x, stv, ls, color=col, lw=2.4, marker="o", label=f"{tag} · 转向（按测向）")
            ax.plot(x, fix, ls, color=GRAY, lw=2.0, marker="s", label=f"{tag} · 不转向（只朝正前方）")
            for i in range(len(BINS)):
                if tag == "会议室":
                    ax.annotate(f"+{stv[i] - fix[i]:.1f}", (x[i] + 0.06, (stv[i] + fix[i]) / 2), fontsize=10, color=col, fontweight="bold")
                else:
                    ax.annotate(f"+{stv[i] - fix[i]:.1f}", (x[i] + 0.06, (stv[i] + fix[i]) / 2), fontsize=9, color="#7F7F7F")
        ax.axhline(0, color="#BFBFBF", lw=0.8)
        ax.set_xticks(x); ax.set_xticklabels([f"{lo}–{hi if hi < 66 else 65}°" for lo, hi in BINS], fontsize=10.5)
        ax.set_xlabel("说话人偏离正前方的角度", fontsize=10.5); ax.set_title(ttl, fontsize=12, color=col)
        ax.grid(axis="y", color="#EEEEEE"); ax.spines[["top", "right"]].set_visible(False)
    axs[0].set_ylabel("早期语音对扩散噪声的提升（dB）", fontsize=10.5)
    axs[1].legend(fontsize=9, frameon=False, loc="lower left")
    fig.text(0.5, 0.005, "仿真：消声 20 个房间、会议室 120 个房间（RT60 0.3–0.6 s）；早期语音 = 直达声 + 50 ms 内反射；稳健超指向，麦克风误差 1 dB / 5°；数字为转向比不转向多出的 dB",
             ha="center", fontsize=8.5, color="#595959")
    fig.tight_layout(rect=(0, 0.04, 1, 1)); fig.savefig(os.path.join(FIG, "fig_steer_angle.png"), dpi=170); plt.close(fig)


def fig_methods(A1):
    meths = [("不可转向", "不转向（朝前）", GRAY), ("离散5 · 能量", "5 个固定波束 · 按能量选", "#9DB8D3"), ("离散5 · 测向", "5 个固定波束 · 按测向选", BLUE),
             ("连续 · 测向", "连续指向测向方位", NAVY), ("MVDR · 实际", "自适应 MVDR（稳健）", AMBER), ("MVDR · 实际无约束", "自适应 MVDR（无约束）", "#F3C98B"),
             ("MPDR · 含说话人", "自适应·噪声里混进说话人", RED)]
    fig, axs = plt.subplots(1, 2, figsize=(12, 5.2), sharey=True)
    for ax, arr, ttl, col in ((axs[0], RING, "6 麦环形（摄像头模组）", TEAL), (axs[1], LINE, "6 麦线阵（下边框）", BLUE)):
        rows = [r for r in A1 if r["array"] == arr]
        y = np.arange(len(meths))[::-1]
        a = [mean(rows, f"g[{m}][无回声]") for m, _, _ in meths]; b = [mean(rows, f"g[{m}][下方]") for m, _, _ in meths]
        loss = [mean(rows, f"tle[{m}][无回声]") for m, _, _ in meths]
        ax.barh(y + 0.19, a, 0.36, color=[c for _, _, c in meths], alpha=0.55, label="远端安静（空调 + 自噪声）")
        ax.barh(y - 0.19, b, 0.36, color=[c for _, _, c in meths], label="双讲（再加扬声器回声残留）")
        for yi, ai, bi, li in zip(y, a, b, loss):
            ax.text(max(ai, 0) + 0.15, yi + 0.19, f"{ai:.1f}", va="center", fontsize=8.5, color="#404040")
            ax.text(max(bi, 0) + 0.15, yi - 0.19, f"{bi:.1f}", va="center", fontsize=8.5, color="#404040")
            if li < -1.0:
                ax.text(16.8, yi, f"语音被压 {-li:.1f} dB", va="center", ha="right", fontsize=8.5, color=RED, fontweight="bold")
        ax.set_yticks(y); ax.set_yticklabels([n for _, n, _ in meths], fontsize=10)
        ax.axvline(0, color="#7F7F7F", lw=0.8); ax.set_xlim(-2, 17)
        ax.set_xlabel("信噪比提升（dB，比单个麦克风）", fontsize=10.5); ax.set_title(ttl, fontsize=12, color=col)
        ax.grid(axis="x", color="#EEEEEE"); ax.spines[["top", "right"]].set_visible(False)
    h, l = axs[1].get_legend_handles_labels(); fig.legend(h, l, fontsize=9.5, frameon=False, loc="upper center", ncol=2, bbox_to_anchor=(0.5, 0.095))
    fig.text(0.5, 0.005, "仿真：120 个会议室 × 6 人；空调带内信噪比 15 dB、回声残留与人声同样响；测向 SRP-PHAT 0.5 s；红字：直达声 + 50 ms 早期语音比理想指向低 1 dB 以上（把说话人压掉）",
             ha="center", fontsize=8.5, color="#595959")
    fig.tight_layout(rect=(0, 0.1, 1, 1)); fig.savefig(os.path.join(FIG, "fig_steer_methods.png"), dpi=170); plt.close(fig)


def fig_switch(A2):
    meths = [("理想", "理想（开口即对准）", "#BFBFBF"), ("不可转向", "不转向", GRAY), ("离散5 · 能量", "5 波束 · 按能量", "#9DB8D3"),
             ("离散5 · 测向", "5 波束 · 按测向", BLUE), ("连续 · 测向", "连续 · 按测向", NAVY), ("MVDR · 测向", "MVDR · 按测向", AMBER)]
    fig, axs = plt.subplots(1, 2, figsize=(12, 4.2), sharey=True)
    for ax, cond, ttl in ((axs[0], "无回声", "远端安静"), (axs[1], "下方", "双讲（扬声器在屏幕下方）")):
        rows = [r for r in A2 if r["array"] == RING and r["cond"] == cond]
        x = np.arange(len(meths))
        e = [mean(rows, f"g[{m}][0–0.5s]") for m, _, _ in meths]; l_ = [mean(rows, f"g[{m}][0.5–2s]") for m, _, _ in meths]
        ax.bar(x - 0.19, e, 0.36, color=[c for _, _, c in meths], alpha=0.55, label="换人后 0–0.5 s")
        ax.bar(x + 0.19, l_, 0.36, color=[c for _, _, c in meths], label="换人后 0.5–2 s")
        for xi, ei, li, (m, _, _) in zip(x, e, l_, meths):
            ax.text(xi - 0.19, max(ei, 0) + 0.1, f"{ei:.1f}", ha="center", fontsize=8, color="#404040")
            ax.text(xi + 0.19, max(li, 0) + 0.1, f"{li:.1f}", ha="center", fontsize=8, color="#404040")
            d = [r.get(f"delay[{m}]") for r in rows]
            if any(v is not None for v in d) and m not in ("理想", "不可转向"):
                ok = [v for v in d if v is not None]
                ax.text(xi, -1.25, f"{np.median(ok):.1f} s 对准\n{np.mean([v is None for v in d]) * 100:.0f}% 未对准", ha="center", fontsize=8, color=NAVY)
        ax.set_xticks(x); ax.set_xticklabels([n for _, n, _ in meths], fontsize=9, rotation=15)
        ax.axhline(0, color="#7F7F7F", lw=0.8); ax.set_ylim(-1.8, 10.5)
        ax.set_title(f"6 麦环形 · {ttl}", fontsize=12, color=TEAL); ax.grid(axis="y", color="#EEEEEE"); ax.spines[["top", "right"]].set_visible(False)
    axs[0].set_ylabel("信噪比提升（dB）", fontsize=10.5); axs[0].legend(fontsize=9, frameon=False, loc="upper left")
    fig.text(0.5, 0.005, "仿真：360 次换人（A 说 2 s → 停 0.3 s → B 说 2 s）；每 0.1 s 决策一次；\"对准\"= 方位误差 ≤10° 或选中离 B 最近的波束并保持 0.5 s；未对准 = 2 s 内没对准",
             ha="center", fontsize=8.5, color="#595959")
    fig.tight_layout(rect=(0, 0.04, 1, 1)); fig.savefig(os.path.join(FIG, "fig_steer_switch.png"), dpi=170); plt.close(fig)


def main():
    d = json.load(open(os.path.join(OUT, "beam_steering.json"), encoding="utf-8"))
    an = json.load(open(os.path.join(OUT, "beam_steering_anechoic.json"), encoding="utf-8"))
    fig_angle(d["A1"], an["A1"]); fig_methods(d["A1"]); fig_switch(d["A2"])
    ang = {}
    for lo, hi in BINS:                                                  # 图中数字打印出来并存档（PPT 读取）
        for arr in (RING, LINE):
            for nm, rows in (("消声", an["A1"]), ("会议室", d["A1"])):
                r = [x for x in rows if x["array"] == arr and lo <= abs(x["az"]) < hi]
                v = {"n": len(r), "不转": mean(r, "gdE[不可转向]"), "转": mean(r, "gdE[连续 · 测向]"), "理想转": mean(r, "gdE[连续 · 理想]")}
                ang[f"{arr}|{nm}|{lo}-{hi}"] = {k: (round(x, 2) if isinstance(x, float) else x) for k, x in v.items()}
                print(f"{arr[:12]} {lo}-{hi}° {nm} n={len(r)}: 不转 {v['不转']:.2f} 转 {v['转']:.2f} 理想转 {v['理想转']:.2f}")
    for lay in ("长桌", "小会议室"):
        for arr in (RING, LINE):
            r = [x for x in d["A1"] if x["array"] == arr and x["layout"] == lay]
            ang[f"{arr}|{lay}|平均"] = {"不转": round(mean(r, "gdE[不可转向]"), 2), "转": round(mean(r, "gdE[连续 · 测向]"), 2)}
    json.dump(ang, open(os.path.join(OUT, "beam_steering_angle.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("ok")


if __name__ == "__main__":
    main()
