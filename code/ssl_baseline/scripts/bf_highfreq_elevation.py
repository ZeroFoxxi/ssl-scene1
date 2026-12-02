# -*- coding: utf-8 -*-
"""研究 C：频率扩到 8 kHz、说话人比阵列低（仰角）时，波束还好不好（自由场计算，稳健超指向 SD0，与 bf_array_geometry.py 同一套公式）。
  1. 各频率的指向性指数 DI、转到 45° 时主瓣外最大旁瓣 / 栅瓣（相对主瓣，dB）；
  2. 5 个固定波束（±60°）在 4–8 kHz 的最大损失（与 0.5–4 kHz 对比）；
  3. 波束按水平面设计、说话人在仰角 −10 / −20 / −30° 时，目标方向的增益损失（指向 0° 与 45°）；
  4. 说话人相对阵列的仰角分布（读 ③ 的房间仿真 out/screen_placement.json）。
运行：python scripts/bf_highfreq_elevation.py → out/bf_highfreq_elevation.json / .txt
"""
import json, os, sys
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import bf_array_geometry as G

ARRS = ["2 麦侧射 6 cm", "4 麦小环 r5 cm", "4 麦线阵 17.5 cm", "6 麦环形 r5 cm", "6 麦线阵 17.5 cm"]
FREQ = [1000, 2000, 3000, 4000, 5000, 6000, 7000, 8000]


def gain_dir(pos, w, f, az, el):
    u = np.array([np.sin(np.deg2rad(az)) * np.cos(np.deg2rad(el)), np.cos(np.deg2rad(az)) * np.cos(np.deg2rad(el)), np.sin(np.deg2rad(el))])
    return 10 * np.log10(np.abs(w.conj() @ np.exp(2j * np.pi * f * (pos @ u) / G.C)) ** 2 + 1e-15)


def sidelobe(pos, f, th=45.0):
    w = G.weights(pos, th, f, "SD0"); p = G.pattern(pos, w, f)
    i0 = int(np.argmin(np.abs(G.GRID - th))); ref = p[i0]
    bw, _ = G.beamwidth(pos, th, f, "SD0")
    far = np.abs(G.GRID - th) > max(bw / 2 + 5, 15)
    return float(p[far].max() - ref) if far.any() else None


def fixed5_loss(pos, band):
    old = G.FB
    try:
        G.FB = band
        t, ideal, fixed = G.fixed_vs_steer(pos, "环形", "SD0", 5)
    finally:
        G.FB = old
    loss = ideal - fixed
    return round(float(loss.mean()), 2), round(float(loss.max()), 2)


def main():
    out = {"di": {}, "sidelobe45": {}, "fixed5": {}, "elev_loss": {}, "elev_dist": {}}
    L = []
    for nm in ARRS:
        pos = G.ARRAYS[nm][1]
        di = []
        for f in FREQ:
            w = G.weights(pos, 0.0, f, "SD0"); di.append(round(G.di_wng(w, G.steer(pos, 0.0, f), G.diffuse(pos, f))[0], 1))
        sl = [None if (v := sidelobe(pos, f)) is None else round(v, 1) for f in FREQ]
        out["di"][nm], out["sidelobe45"][nm] = di, sl
        if not nm.startswith("2 麦"):
            out["fixed5"][nm] = {"0.5–4 kHz": fixed5_loss(pos, np.arange(500, 4001, 125)), "4–8 kHz": fixed5_loss(pos, np.arange(4000, 8001, 250))}
        el = {}
        for az in (0.0, 45.0):
            for e in (-10, -20, -30):
                el[f"az{int(az)} el{e}"] = [round(gain_dir(pos, G.weights(pos, az, f, "SD0"), f, az, e), 1) for f in (1000, 2000, 4000, 8000)]
        out["elev_loss"][nm] = el
        L.append(f"== {nm}  栅瓣起始（延迟求和，正前方）{G.alias_freq(pos)} Hz")
        L.append("   DI（dB）  " + "  ".join(f"{f // 1000}k:{d}" for f, d in zip(FREQ, di)))
        L.append("   转 45° 时主瓣外最高（dB，相对主瓣） " + "  ".join(f"{f // 1000}k:{s}" for f, s in zip(FREQ, sl)))
        if nm in out["fixed5"]:
            L.append(f"   5 个固定波束 平均 / 最大损失：0.5–4 kHz {out['fixed5'][nm]['0.5–4 kHz']}，4–8 kHz {out['fixed5'][nm]['4–8 kHz']}")
        L.append("   仰角损失（dB，1/2/4/8 kHz） " + "；".join(f"{k}: {v}" for k, v in el.items()))
    pl = os.path.join(ROOT, "out", "screen_placement.json")
    if os.path.exists(pl):
        rows = json.load(open(pl, encoding="utf-8"))["rows"]
        for cfg in ("摄像头模组 · 6 麦环形 r5 cm", "上边框 · 6 麦线阵 17.5 cm", "下边框 · 6 麦线阵 17.5 cm"):
            e = np.array([r["el"] for r in rows if r["config"] == cfg])
            out["elev_dist"][cfg] = {"p10": round(float(np.percentile(e, 10)), 1), "p50": round(float(np.percentile(e, 50)), 1), "p90": round(float(np.percentile(e, 90)), 1)}
            L.append(f"仰角分布 {cfg}: 10/50/90% 分位 {out['elev_dist'][cfg]}")
    json.dump(out, open(os.path.join(ROOT, "out", "bf_highfreq_elevation.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    open(os.path.join(ROOT, "out", "bf_highfreq_elevation.txt"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
