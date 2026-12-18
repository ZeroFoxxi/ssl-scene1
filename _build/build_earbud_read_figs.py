"""HiFocus Bud 技术方案：正文与附录用的数据图（数据全部取自文档已有表格，不新跑仿真）。

用法：python _build/build_earbud_read_figs.py
输出：figures/earbud_read/r_*.png
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "figures" / "earbud_read"
OUT.mkdir(parents=True, exist_ok=True)

for name in ["Microsoft YaHei", "Noto Sans CJK SC", "WenQuanYi Zen Hei", "SimHei"]:
    if any(name in f.name for f in font_manager.fontManager.ttflist):
        plt.rcParams["font.family"] = name
        break
plt.rcParams["axes.unicode_minus"] = False

TXT, TXT2, GRID = "#191919", "#666666", "#E3E6EA"
G1, G2, G3 = "#C9CFD6", "#9AA5B1", "#6B7785"   # 对照（由浅到深）
BLUE, BLUE_L, ORANGE = "#2E6AB0", "#8DB0DA", "#E08A3C"


def style(ax, ylabel=None, ymax=100):
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)
    for s in ["left", "bottom"]:
        ax.spines[s].set_color(G2)
    ax.tick_params(colors=TXT2, labelsize=9)
    ax.yaxis.grid(True, color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    if ylabel:
        ax.set_ylabel(ylabel, color=TXT2, fontsize=9)
    if ymax:
        ax.set_ylim(0, ymax)


def grouped(ax, groups, series, colors, width=0.8, fmt="{:g}", fs=8, off=1.2):
    n = len(series)
    w = width / n
    for k, (name, vals) in enumerate(series):
        xs = [i - width / 2 + w * (k + 0.5) for i in range(len(groups))]
        bars = ax.bar(xs, vals, w * 0.9, color=colors[k], label=name, zorder=3)
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v + off, fmt.format(v),
                    ha="center", va="bottom", fontsize=fs, color=TXT)
    ax.set_xticks(range(len(groups)))
    ax.set_xticklabels(groups, fontsize=9, color=TXT)


def save(fig, name, title, note):
    fig.suptitle(title, x=0.01, ha="left", fontsize=12, fontweight="bold", color=TXT)
    fig.text(0.01, 0.01, note, fontsize=8, color=TXT2, ha="left", va="bottom")
    fig.savefig(OUT / name, dpi=200)
    plt.close(fig)


# 1 摄像头开法：换人后 0.5 s 内准确率（附录 7.2 表）
fig, ax = plt.subplots(figsize=(10, 3.9))
fig.subplots_adjust(left=0.07, right=0.99, top=0.80, bottom=0.2)
groups = ["轮流\n旁桌低 6 dB", "轮流\n旁桌一样响", "有重叠\n旁桌低 6 dB", "有重叠\n旁桌一样响"]
series = [("A 纯声学", [37, 30, 27, 25]),
          ("E 只开低帧率档", [40, 36, 29, 30]),
          ("D 低帧率档 + 声音触发高帧率档", [41, 39, 30, 29]),
          ("B 对话中高帧率档常开", [70, 71, 64, 62])]
grouped(ax, groups, series, [G1, G2, G3, BLUE])
style(ax, "换人后 0.5 s 内定位正确（%）")
ax.legend(ncol=4, fontsize=8.5, frameon=False, loc="upper left", bbox_to_anchor=(0, 1.16))
save(fig, "r_camera_switch.png",
     "换人那一刻：只有对话中常开高帧率档（看唇动开口）能把准确率从 25–41% 提到 62–71%",
     "【仿真】20 s 多人对话（3 人轮流 + 1 个旁桌说话人），RT60 0.5 s，SNR 10 dB，2+1 阵列，GEVD-MUSIC；每个条件 40 段；误差 ≤ 10° 记为正确；数据见附录 7.2")

# 2 S1–S4 测向方法对比（附录 8.4.1 表）
fig, ax = plt.subplots(figsize=(10, 3.9))
fig.subplots_adjust(left=0.07, right=0.99, top=0.80, bottom=0.2)
groups = ["S1 混响\n无干扰", "S2 + 2 个干扰\n（低 6 dB）", "S3 强混响\n+ 干扰", "S4 干扰与目标\n一样响"]
series = [("SRP-PHAT", [57, 23, 4, 8]),
          ("MUSIC（不白化）", [94, 58, 36, 28]),
          ("仅视觉（唇动最高的人脸）", [86, 70, 70, 62]),
          ("GEVD-MUSIC（背景白化）", [98, 97, 87, 73]),
          ("GEVD-MUSIC + 视觉软融合", [98, 97, 93, 82])]
grouped(ax, groups, series, [G1, G2, ORANGE, BLUE_L, BLUE])
style(ax, "误差 ≤ 10° 的比例（%）", ymax=108)
ax.legend(ncol=5, fontsize=8, frameon=False, loc="upper left", bbox_to_anchor=(0, 1.16))
save(fig, "r_s1s4.png",
     "有干扰说话人时，背景白化是关键：GEVD-MUSIC 73–97%，SRP-PHAT 只有 4–23%",
     "【仿真】两耳 4 麦，刚性球头部模型；目标前方 ±60°、1–2 m；每个条件 120 次；数据见附录 8.4.1")

# 3 跟谁：四种锁定规则（附录 8.5 表）
fig, ax = plt.subplots(figsize=(10, 3.6))
fig.subplots_adjust(left=0.07, right=0.99, top=0.78, bottom=0.17)
groups = ["轮流说话", "情况 2（另两人一样响地互相说话）"]
series = [("跟随最新开口", [79, 36]), ("防抖", [50, 51]),
          ("对话组", [70, 72]), ("对话组 + 脸朝向", [67, 89])]
grouped(ax, groups, series, [G1, G2, BLUE_L, BLUE], width=0.7)
style(ax, "锁定正确（≤ 10°，%）")
ax.legend(ncol=4, fontsize=8.5, frameon=False, loc="upper left", bbox_to_anchor=(0, 1.18))
save(fig, "r_follow.png",
     "跟谁：轮流说话时\"跟随最新开口\"最好；另两人互相说话时只有\"对话组 + 脸朝向\"能到 89%",
     "【仿真】60 s 多人对话，高帧率档，各 40 段；脸朝向为假设（判错率 15%）；数据见附录 8.5")

# 4 两耳 MVDR（附录 8.6.1 表）
fig, ax = plt.subplots(figsize=(10, 3.9))
fig.subplots_adjust(left=0.07, right=0.99, top=0.80, bottom=0.2)
groups = ["本耳 2 麦", "两耳 4 麦", "两耳 4 麦\n全流程锁定的方位", "两耳 4 麦\n右耳晚 16 ms 不等待", "两耳 4 麦\n理想干扰协方差（上限）"]
series = [("另两人一样响", [2.2, 3.5, 3.1, 2.2, 4.8]),
          ("另两人低 6 dB", [3.7, 5.0, 4.5, 3.6, 6.0])]
grouped(ax, groups, series, [BLUE, BLUE_L], width=0.6, fmt="{:.1f}", off=0.08)
style(ax, "目标提升（dB，中位数）", ymax=7)
ax.legend(ncol=2, fontsize=8.5, frameon=False, loc="upper left", bbox_to_anchor=(0, 1.16))
save(fig, "r_mvdr.png",
     "两耳 MVDR 在多人场景只提升 3.5–5 dB；右耳信号晚 16 ms 又不等待，就退到本耳 2 麦的水平",
     "【仿真】60 s 情况 2：目标对佩戴者说，相邻另两人互相说，旁桌 2 人，RT60 0.5 s，SNR 10 dB；各 20 段；数据见附录 8.6.1")

# 5 助听器佩戴率（附录 1.1）
fig, ax = plt.subplots(figsize=(10, 3.0))
fig.subplots_adjust(left=0.16, right=0.97, top=0.78, bottom=0.2)
names = ["美国 2000 年", "美国 2025 年", "法国", "德国"]
vals = [22, 39, 47, 55]
cols = [G2, BLUE, G2, G2]
bars = ax.barh(names, vals, color=cols, height=0.55, zorder=3)
for b, v in zip(bars, vals):
    ax.text(v + 1, b.get_y() + b.get_height() / 2, f"{v}%", va="center", fontsize=9, color=TXT)
ax.set_xlim(0, 100)
for s in ["top", "right"]:
    ax.spines[s].set_visible(False)
ax.tick_params(colors=TXT2, labelsize=9)
ax.xaxis.grid(True, color=GRID, lw=0.8)
ax.set_axisbelow(True)
ax.set_xlabel("自报有听力困难的人中戴助听器的比例（%）", color=TXT2, fontsize=9)
save(fig, "r_adoption.png",
     "需要但不戴：自报听力困难的人中，戴助听器的只有 39–55%",
     "【公开资料】MarkeTrak（美国）、EuroTrak（德国、法国）；数据见附录 1.1")

print("ok", sorted(p.name for p in OUT.glob("*.png")))
