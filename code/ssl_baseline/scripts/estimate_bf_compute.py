# -*- coding: utf-8 -*-
"""会议中屏 2 / 4 / 6 麦：测向 + 波束 + 回声消除的计算量估算（每秒百万次乘加，M MAC/s）。估算值，按下列假设逐项算，便于改参数重算。
假设：16 kHz 采样，STFT 512 点、帧移 256（62.5 帧/s，257 个频点）；测向频带 300–4000 Hz（119 个频点），前半平面 180 个方位、每 0.1 s 扫描一次；
  实数 FFT 每帧约 2·N·log2(N) 次乘加；复数乘加 = 4 次实数乘加；
  固定波束：每个波束每频点 M 次复数乘加；
  SRP-PHAT：每帧每麦克风对每频点 1 次复数乘 + PHAT 归一化（约 8 次）；每次扫描每方位每对每频点取实部 2 次乘加；
  MVDR：每帧更新协方差（上三角 M(M+1)/2 个复数乘加）；每 0.1 s 更新权重：每频点特征分解约 10·M³ 复数乘加 + 加载搜索 20 次 × M² 复数乘加；
  回声消除：子带 NLMS，尾长 200 ms（13 帧），每频点每帧约 10·13 次实数乘加（滤波 + 更新 + 归一化）。
运行：python scripts/estimate_bf_compute.py → out/bf_compute.json、bf_compute.md
"""
import json, os
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FS, NFFT, HOP = 16000, 512, 256
FR = FS / HOP                       # 帧/s
NB = NFFT // 2 + 1                  # 频点
NB_DOA = int(np.sum((np.fft.rfftfreq(NFFT, 1 / FS) >= 300) & (np.fft.rfftfreq(NFFT, 1 / FS) <= 4000)))
G_DOA, DOA_RATE = 180, 10.0
AEC_TAPS = 13


def stft(M):            return M * 2 * NFFT * np.log2(NFFT) * FR / 1e6
def istft():            return 2 * NFFT * np.log2(NFFT) * FR / 1e6
def beams(M, K):        return K * 4 * M * NB * FR / 1e6
def srp(M):
    P = M * (M - 1) // 2
    return (P * NB_DOA * (4 + 8) * FR + G_DOA * P * NB_DOA * 2 * DOA_RATE) / 1e6
def mvdr(M):            return (4 * M * (M + 1) / 2 * NB * FR + 4 * (10 * M ** 3 + 20 * M ** 2) * NB * DOA_RATE) / 1e6
def aec(n):             return n * 10 * AEC_TAPS * NB * FR / 1e6


def main():
    rows = []
    for M in (2, 4, 6):
        r = {"M": M, "STFT（M 路分析 + 1 路合成）": stft(M) + istft(), "固定波束（1 个输出）": beams(M, 1), "固定波束（5 个同时算）": beams(M, 5),
             "测向 SRP-PHAT": srp(M), "自适应 MVDR": mvdr(M), "回声消除：每个麦克风一路": aec(M), "回声消除：每个预设波束一路（5 路）": aec(5), "回声消除：波束后一路": aec(1)}
        r["合计 · 阶段一（5 个固定波束 + 测向 + 每麦回声消除）"] = r["STFT（M 路分析 + 1 路合成）"] + r["固定波束（5 个同时算）"] + r["测向 SRP-PHAT"] + r["回声消除：每个麦克风一路"]
        r["合计 · 阶段二（再加 MVDR）"] = r["合计 · 阶段一（5 个固定波束 + 测向 + 每麦回声消除）"] + r["自适应 MVDR"]
        rows.append({k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()})
    json.dump({"assumptions": __doc__, "rows": rows}, open(os.path.join(ROOT, "out", "bf_compute.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    keys = [k for k in rows[0] if k != "M"]
    L = ["| 模块（M MAC/s，估算） | 2 麦 | 4 麦 | 6 麦 |", "|---|---|---|---|"]
    for k in keys:
        L.append(f"| {k} | " + " | ".join(f"{r[k]:.1f}" for r in rows) + " |")
    open(os.path.join(ROOT, "out", "bf_compute.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
