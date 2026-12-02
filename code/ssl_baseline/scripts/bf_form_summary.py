# -*- coding: utf-8 -*-
"""形态与聚焦汇总（对应 mentor 规划第 8 页"形态与聚焦"一行：4 麦线阵 / 小环，6 麦线阵 / 环形）。自由场，稳健超指向（WNG ≥ 0 dB），指向正前方。
每种形态：尺寸；左右 −3 dB 主瓣宽（1 / 2 kHz）；500 Hz 指向性（含麦克风误差 1 dB / 5°，读 bf_array_geometry.json）；对正上方（吊顶）的压制（1 / 2 kHz，相对正前方）。
运行：python scripts/bf_form_summary.py → out/bf_form_summary.json
"""
import json, os, sys
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import bf_array_geometry as G

ARR = {"2 麦侧射 6 cm": "相距 6 cm", "4 麦线阵 17.5 cm": "17.5 cm 长", "4 麦小环 r5 cm": "直径 10 cm", "6 麦线阵 17.5 cm": "17.5 cm 长", "6 麦环形 r5 cm": "直径 10 cm"}


def gain(pos, w, f, az, el):
    u = np.array([np.sin(np.deg2rad(az)) * np.cos(np.deg2rad(el)), np.cos(np.deg2rad(az)) * np.cos(np.deg2rad(el)), np.sin(np.deg2rad(el))])
    return 10 * np.log10(np.abs(w.conj() @ np.exp(2j * np.pi * f * (pos @ u) / G.C)) ** 2 + 1e-15)


def main():
    old = json.load(open(os.path.join(ROOT, "out", "bf_array_geometry.json"), encoding="utf-8"))["results"]
    out = {}
    for nm, size in ARR.items():
        pos = G.ARRAYS[nm][1]; r = {"size": size}
        for f in (1000, 2000):
            bw, edge = G.beamwidth(pos, 0.0, f, "SD0"); r[f"bw_{f}"] = None if edge else round(bw)
            w = G.weights(pos, 0.0, f, "SD0"); r[f"up_{f}"] = round(gain(pos, w, f, 0.0, 90.0) - gain(pos, w, f, 0.0, 0.0), 1)
        r["di500"] = round(old[nm]["SD0"]["500"]["DI_err"]["1dB5°"], 1)
        out[nm] = r; print(nm, r)
    json.dump(out, open(os.path.join(ROOT, "out", "bf_form_summary.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
