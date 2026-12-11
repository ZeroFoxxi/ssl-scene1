"""2 麦单独总结：会议中屏与耳机两个场景的仿真数字作图。

输出：figures/fig_2mic_meeting_earbud.png
数字来源（均为我们已有的仿真，未新跑）：
  左：记录/阶段小结/2026-12-02_会议中屏麦克风数量、高频与回声（研究BCDE）.md，D 表
      （120 个会议室，测向误差 ≤ 10° 的比例，远端安静 / 双讲）
  右：02_耳机声源定位/情况1分析.md 第 5 节（嘈杂，GEVD-MUSIC，每点 150 次，误差 ≤ 10° 的比例）
"""
from pathlib import Path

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


if __name__ == "__main__":
    main()
