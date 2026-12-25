"""2 麦单独总结：会议中屏与耳机两个场景的仿真数字作图。

输出：figures/fig_2mic_meeting_earbud.png、fig_2mic_realman.png、fig_1p1_distance.png
数字来源：
  fig_2mic_realman.png：code/ssl_baseline/out/realman_sub_*.json（RealMAN 公开实录，按通道取子集，12-11）
  fig_1p1_distance.png：code/earbud_ssl/out/case1_1p1.json（耳机 1+1 / 2+1 / 单耳，12-11）
fig_2mic_meeting_earbud.png（均为已有仿真）：
  左：记录/阶段小结/2026-12-02_会议中屏麦克风数量、高频与回声（研究BCDE）.md，D 表
      （120 个会议室，测向误差 ≤ 10° 的比例，远端安静 / 双讲）
  右：02_耳机声源定位/仿真与设计记录/情况1分析.md 第 5 节（嘈杂，GEVD-MUSIC，每点 150 次，误差 ≤ 10° 的比例）
"""
from pathlib import Path

import json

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

TWO, MULTI, MULTI_L = "#e76f51", "#134074", "#7da7d9"


def style(ax):
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)
    ax.grid(axis="y", color="#ddd", linewidth=0.6)
    ax.set_axisbelow(True)


def main():
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.5, 4.3), dpi=200,
                                 gridspec_kw={"width_ratios": [1.15, 1]})

    # 左：会议中屏
    names = ["2 麦\n下边框 6 cm", "4 麦线阵\n下边框 17.5 cm", "6 麦线阵\n下边框 17.5 cm", "6 麦环形\n摄像头模组 r 5 cm"]
    quiet = [72, 89, 86, 80]
    dtalk = [58, 80, 75, 78]
    w = 0.36
    x = range(len(names))
    for i in x:
        c_q = TWO if i == 0 else MULTI
        c_d = "#f4a261" if i == 0 else MULTI_L
        b1 = a1.bar(i - w / 2, quiet[i], w, color=c_q, label="远端安静" if i == 1 else None)
        b2 = a1.bar(i + w / 2, dtalk[i], w, color=c_d, label="双讲（扬声器同时放远端声）" if i == 1 else None)
        for b, v in [(b1[0], quiet[i]), (b2[0], dtalk[i])]:
            a1.text(b.get_x() + b.get_width() / 2, v + 1, f"{v}%", ha="center", fontsize=9)
    a1.set_xticks(list(x))
    a1.set_xticklabels(names, fontsize=9)
    a1.set_ylim(0, 112)
    a1.set_ylabel("测向误差 ≤ 10° 的比例（%）")
    a1.set_title("会议中屏：2 麦比同位置 4 / 6 麦线阵低 14–22 个点", fontsize=11.5, fontweight="bold")
    a1.legend(fontsize=8.5, loc="upper right", ncol=2, frameon=False)
    style(a1)
    a1.text(0, -0.36, "仿真：120 个会议室，麦克风失配 1 dB / 5°（深色 = 远端安静，浅色 = 双讲；橙色为 2 麦）",
            transform=a1.transAxes, fontsize=8, color="#555")

    # 右：耳机
    d = [0.5, 1, 2, 3, 4]
    bin21 = [98.7, 99.3, 98.7, 94.7, 82.7]
    one2 = [81.3, 39.3, 4.7, 0, 0]
    one2_lip = [92.7, 85.3, 78.0, 48.7, 31.3]
    a2.plot(d, bin21, "-o", color=MULTI, lw=2, label="两耳组阵 2+1（只用声音）")
    a2.plot(d, one2, "-o", color=TWO, lw=2, label="单只耳机 2 麦、间距 1.5 cm（只用声音）")
    a2.plot(d, one2_lip, "--o", color=TWO, lw=1.5, alpha=0.8, label="单只耳机 2 麦 + 唇动")
    for xi, yi in zip(d, bin21):
        a2.text(xi, yi + 3, f"{yi:g}", ha="center", fontsize=8.5, color=MULTI)
    for k, (xi, yi) in enumerate(zip(d, one2)):
        dx, ha = (0.08, "left") if k == 0 else (-0.08, "right")
        a2.text(xi + dx, yi - 7, f"{yi:g}", ha=ha, fontsize=8.5, color=TWO)
    for xi, yi in zip(d, one2_lip):
        a2.text(xi + 0.08, yi + 2, f"{yi:g}", ha="left", fontsize=8, color=TWO, alpha=0.85)
    a2.set_xticks(d)
    a2.set_xticklabels([f"{v:g} m" for v in d])
    a2.set_ylim(-10, 108)
    a2.set_ylabel("方位误差 ≤ 10° 的比例（%）")
    a2.set_title("耳机：单只耳机 2 麦，1 m 处 39%，2 m 外基本测不出", fontsize=11.5, fontweight="bold")
    a2.legend(fontsize=8.5, loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=2, frameon=False)
    style(a2)
    a2.text(0, -0.36, "仿真：嘈杂环境，GEVD-MUSIC，刚性球头部模型，每点 150 次",
            transform=a2.transAxes, fontsize=8, color="#555")

    fig.tight_layout()
    out = FIG / "fig_2mic_meeting_earbud.png"
    fig.savefig(out, bbox_inches="tight")
    print(out)


def realman():
    out_dir = ROOT / "code" / "ssl_baseline" / "out"
    rows = [("6 麦\n15 cm", "6mic_15cm"), ("5 麦\n12 cm", "5mic_12cm"), ("3 麦\n12 cm", "3mic_12cm"),
            ("2 麦\n12 cm", "2mic_12cm"), ("2 麦\n6 cm", "2mic_6cm"), ("2 麦\n3 cm", "2mic_3cm")]
    gev, srp = [], []
    for _, tag in rows:
        m = json.load(open(out_dir / f"realman_sub_{tag}.json", encoding="utf-8"))["methods"]
        gev.append(round(m["GEVD-MUSIC"]["全部"]["acc10"] * 100))
        srp.append(round(m["SRP-PHAT"]["全部"]["acc10"] * 100))
    fig, ax = plt.subplots(figsize=(8.6, 3.4), dpi=200)
    w = 0.38
    for i, (name, tag) in enumerate(rows):
        two = tag.startswith("2mic")
        b1 = ax.bar(i - w / 2, gev[i], w, color=TWO if two else MULTI, label="GEVD-MUSIC" if i == 0 else None)
        b2 = ax.bar(i + w / 2, srp[i], w, color="#f4a261" if two else MULTI_L, label="SRP-PHAT" if i == 0 else None)
        for b, v in [(b1[0], gev[i]), (b2[0], srp[i])]:
            ax.text(b.get_x() + b.get_width() / 2, v + 1.2, f"{v}%", ha="center", fontsize=8.5)
    ax.set_xticks(range(len(rows)))
    ax.set_xticklabels([r[0] for r in rows], fontsize=9)
    ax.set_ylim(0, 85)
    ax.set_ylabel("误差 ≤ 10° 的比例（%）")
    ax.set_title("公开实录（RealMAN）：2 麦比 6 麦低 26–45 个点；同样 12 cm 孔径，2 → 3 麦提升最大", fontsize=10.5, fontweight="bold")
    ax.legend(fontsize=8.5, frameon=False, loc="upper right")
    style(ax)
    ax.text(0, -0.3, "实录：5 个室内场景，600 条换人 / 抢话样本，开口后 0.5 s 判决（深色 GEVD-MUSIC，浅色 SRP-PHAT；橙色为 2 麦）",
            transform=ax.transAxes, fontsize=8, color="#555")
    fig.tight_layout()
    out = FIG / "fig_2mic_realman.png"
    fig.savefig(out, bbox_inches="tight")
    print(out)


def one_plus_one():
    res = json.load(open(ROOT / "code" / "earbud_ssl" / "out" / "case1_1p1.json", encoding="utf-8"))["results"]
    env = next(k for k in res if k.startswith("嘈杂"))
    dists = list(res[env].keys())
    d = [float(k.split()[0]) for k in dists]

    def series(arr, m, fold=False):
        v = []
        for k in dists:
            r = res[env][k][arr]["methods"][m]
            v.append(r["acc10"] * 100 + (r["front_back_mirror_pct"] if fold else 0))
        return v
    fig, ax = plt.subplots(figsize=(8.6, 3.5), dpi=200)
    lines = [
        (series("2+1（两耳）", "GEVD-MUSIC"), "-o", MULTI, 2, "2+1，只用声音"),
        (series("两耳各 1 麦（1+1）", "GEVD-MUSIC", fold=True), ":o", "#2a9d8f", 1.6, "1+1，前后已知时（镜像算对）"),
        (series("两耳各 1 麦（1+1）", "高帧率档"), "--o", "#2a9d8f", 1.6, "1+1，加唇动和人脸方位"),
        (series("两耳各 1 麦（1+1）", "GEVD-MUSIC"), "-o", "#2a9d8f", 2, "1+1，只用声音"),
        (series("单耳 2 麦", "GEVD-MUSIC"), "-o", TWO, 2, "单耳 2 麦，只用声音"),
    ]
    for y, st, c, lw, lab in lines:
        ax.plot(d, y, st, color=c, lw=lw, label=lab, ms=4)
    for xi, yi in zip(d, lines[3][0]):
        ax.text(xi, yi - 8, f"{yi:.0f}", ha="center", fontsize=8, color="#2a9d8f")
    for xi, yi in zip(d, lines[0][0]):
        ax.text(xi, yi + 3, f"{yi:.0f}", ha="center", fontsize=8, color=MULTI)
    ax.set_xticks(d)
    ax.set_xticklabels([f"{v:g} m" for v in d])
    ax.set_ylim(-5, 110)
    ax.set_ylabel("方位误差 ≤ 10° 的比例（%）")
    ax.set_title("耳机：1+1 只用声音约 43–61%，错在前后镜像；前后已知时 2 m 内与 2+1 相当", fontsize=10.5, fontweight="bold")
    ax.legend(fontsize=8, frameon=False, loc="center left", bbox_to_anchor=(1.0, 0.5))
    style(ax)
    ax.text(0, -0.2, "仿真：嘈杂（1.5 m 处 SNR 10 dB），混响 0.5 s，前方 3 人，GEVD-MUSIC，每点 150 次",
            transform=ax.transAxes, fontsize=8, color="#555")
    fig.tight_layout()
    out = FIG / "fig_1p1_distance.png"
    fig.savefig(out, bbox_inches="tight")
    print(out)


if __name__ == "__main__":
    main()
    realman()
    one_plus_one()
