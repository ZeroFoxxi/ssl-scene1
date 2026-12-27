"""两份技术方案"调研汇总"用的四张图（数字全部取自各自文档的典型架构表与可选方案表）：
1. plan_meeting_arch_map.png   会议中屏：典型架构有多大、优缺点一眼看
2. plan_meeting_options.png    会议中屏：三个可选方案的处理链路与挑战
3. plan_earbud_arch_map.png    HiFocus Bud：同上
4. plan_earbud_options.png     HiFocus Bud：同上
输出到 figures/。"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "Noto Sans CJK SC", "WenQuanYi Zen Hei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "figures"
NAVY, BLUE, ORANGE, GRAY = "#134074", "#2E6AB0", "#E08A3C", "#6B7785"
LIGHT, TEXT, MUTED, BAND = "#EAF2F8", "#1F2A37", "#5A6B7D", "#E3F1E3"
OPT = {1: GRAY, 2: BLUE, 3: ORANGE}
NOPARAM = 0.008  # "无参数"画在坐标轴最左端

# ---------------- 典型架构地图 ----------------
# (名称, 参数下限 M, 上限 M, 经典/网络, 方案号或 None, "优点｜缺点")；下限为 0 表示无参数，None 表示论文未给
MEETING_ARCH = [
    ("测向", None),
    ("SRP-PHAT", 0, 0, "经典", 1, "不训练、算力最小 ｜ 抢话、扬声器干扰时易错"),
    ("GEVD-MUSIC", 0, 0, "经典", 1, "经典方法中最好（仿真 84%）｜ 抢话时把目标当噪声"),
    ("CNN / CRNN 分类", 0.28, 8.7, "网络", 2, "结构简单，我们的两人版 0.29 M ｜ 绑定阵列"),
    ("Cross3D", 0.5, 21, "网络", None, "可 3D 跟踪 ｜ 只能测一人"),
    ("SRP-DNN", 0.8, 0.8, "网络", None, "能逐个测两人、常规算子 ｜ 算力为 Tiny 的 11–38 倍（方案 3 备选）"),
    ("IPDnet2（Tiny–Large）", 0.39, 7.8, "网络", 3, "实录训练、最多测两人 ｜ Mamba 算子要芯片支持"),
    ("波束", None),
    ("预设波束组", 0, 0, "经典", (1, 2), "算力最低 ｜ 不自适应，双讲只 +1.0 dB"),
    ("稳健 MVDR", 0, 0, "经典", (2, 3), "比预设多 2.2–4.6 dB ｜ 要双讲检测"),
    ("网络估掩码 / 权重", 2.8, 3.8, "网络", None, "会议实时评测第一名属此类 ｜ 规模大一个数量级"),
    ("方向引导 / 端到端", 0.07, 1.9, "网络", None, "面向两人同时说 ｜ 多数只有仿真、算力高十几到上百倍"),
]
EARBUD_ARCH = [
    ("定位", None),
    ("① CIMPL 时延 + 跟踪", 0, 0, "经典", None, "助听器级算力 ｜ 只能跟一个声源"),
    ("② 掩码加权 GCC-PHAT", None, None, "网络", None, "换头型不用重训 ｜ 掩码网络要另训（规模未给）"),
    ("③ GEVD-MUSIC + 唇动白化", 0, 0, "经典", 1, "有干扰时最稳（仿真 82–98%）｜ 要真实头型模板"),
    ("④ BiL 双耳网络", 0.85, 0.85, "网络", None, "单人 1.2° ｜ 换头型要重训"),
    ("⑤ UW 分离式定位", 0.64, 0.64, "网络", None, "两人同时说也能定位 ｜ 要跑 36 遍，算力远超耳机"),
    ("双耳定位小网络 xs（我们）", 0.22, 0.22, "网络", 2, "只用声音 92.6% ｜ 只在仿真里验证"),
    ("增强", None),
    ("⑥ 两耳 MVDR", 0, 0, "经典", 1, "不用训练、代码已有 ｜ 多人一样响时只 3.5–5 dB"),
    ("⑦ 方向条件双耳网络", 0.168, 0.7, "网络", 2, "可转向、保留方向感 ｜ 要耳间链路"),
    ("⑧ Look Once to Hear", 2.04, 2.04, "网络", 3, "不需要耳间链路 ｜ 要先注册目标"),
    ("⑨ 2S-AVTSE / Falcon", 0.5, 1.36, "网络", 3, "唇动作条件 ｜ 单通道、规模大数倍"),
]


def arch_map(rows, band, band_label, fname, title):
    """文档版：左列名称，中间参数量，标记旁注明方案；优缺点见文档表格。"""
    n = len(rows)
    fig, ax = plt.subplots(figsize=(7.6, 0.36 * n + 1.0))
    ax.set_xscale("log")
    ax.set_xlim(0.005, 60)
    ax.set_ylim(n - 0.4, -0.95)
    ax.axvspan(band[0], band[1], color=BAND, zorder=0)
    ax.text((band[0] * band[1]) ** 0.5, -0.7, band_label, ha="center", va="center", fontsize=10, color="#2F6B2F")
    ax.axvline(0.011, color="#C9CFD6", lw=0.8)
    for i, r in enumerate(rows):
        if len(r) == 2:
            ax.text(-0.02, i, r[0], transform=ax.get_yaxis_transform(), ha="right", va="center",
                    fontsize=11.5, fontweight="bold", color=NAVY)
            if i:
                ax.axhline(i - 0.5, color="#C9CFD6", lw=0.6)
            continue
        name, lo, hi, kind, opt, _ = r
        if isinstance(opt, int):
            opt = (opt,)
        col = OPT[opt[0]] if opt else ("#9AA5B1" if kind == "经典" else "#8DB0DA")
        if lo is None:
            ax.text(0.014, i, "规模论文未给", ha="left", va="center", fontsize=9.5, color=MUTED)
            xe = None
        elif lo == 0:
            ax.plot(NOPARAM, i, marker="D", ms=9, color=col, zorder=3)
            xe = NOPARAM * 1.6
        elif hi > lo:
            ax.plot([lo, hi], [i, i], color=col, lw=8, solid_capstyle="round", zorder=3)
            xe = hi * 1.35
        else:
            ax.plot(lo, i, marker="o", ms=10, color=col, zorder=3)
            xe = lo * 1.45
        if opt and xe:
            ax.text(xe, i, "方案 " + "、".join(str(o) for o in opt), ha="left", va="center",
                    fontsize=10, fontweight="bold", color=col)
        ax.text(-0.02, i, name, transform=ax.get_yaxis_transform(), ha="right", va="center", fontsize=10.5, color=TEXT)
    ax.set_yticks([])
    ax.set_xticks([NOPARAM, 0.01, 0.1, 1, 10])
    ax.set_xticklabels(["无参数", "", "0.1 M", "1 M", "10 M"], fontsize=10)
    ax.set_xlabel("参数量（对数坐标）　◆ 无参数　● 单个模型　横条为同类的范围", fontsize=9.5, color=MUTED)
    for sp in ("top", "right", "left"):
        ax.spines[sp].set_visible(False)
    fig.text(0.01, 0.985, title, ha="left", va="top", fontsize=12, fontweight="bold", color=NAVY)
    fig.subplots_adjust(left=0.36, right=0.98, top=0.9, bottom=0.11)
    fig.savefig(OUT / fname, dpi=200)
    plt.close(fig)


# ---------------- 三个可选方案的处理链路 ----------------
MEETING_OPTS = {
    "cols": ["阵列", "测向", "波束", "能测几人"],
    "rows": [
        (1, "方案 1  经典信号处理", "不用训练 · 已实现", "6 麦横向线阵\n孔径 17.5 cm", "GEVD-MUSIC\n无参数",
         "5 个预设波束\n无参数", "1 人",
         ["效果：仿真 84%，实录 70%", "难点：换人、混响时易错", "算力：特征分解难定点化"]),
        (2, "方案 2  两人版小网络", "已训练 · 当前选用", "6 麦横向线阵\n孔径 17.5 cm", "两人版 CRNN\n0.29 M",
         "预设波束\n→ 稳健 MVDR", "2 人",
         ["效果：新发言人 98.1%，抢话 86.5%", "难点：两人版未用实录验证", "算力：2.8 亿次乘加 / 次，易定点"]),
        (3, "方案 3  多声源网络", "已重训 · 备选", "6 麦横向线阵\n孔径 17.5 cm", "IPDnet2-Tiny\n0.39 M",
         "稳健 MVDR", "2 人",
         ["效果：新发言人 99.6%，抢话 85.8%", "难点：未用实录验证", "算力：Mamba 待确认"]),
    ],
}
EARBUD_OPTS = {
    "cols": ["阵列", "定位", "增强", "耳间链路"],
    "rows": [
        (1, "方案 1  经典", "代码已有 · 对照", "两耳 4 麦\n+ 唇动", "GEVD-MUSIC\n+ 唇动白化",
         "两耳 MVDR", "要实时\n互传音频",
         ["效果：定位 90.8%，加唇动 95.0%；增强 3.5–5 dB", "难点：多人一样响时增强不够", "算力：定位约 12 MFLOPS、≤ 3 mW"]),
        (2, "方案 2  双耳小网络", "定位已训练 · 选用", "两耳 4 麦\n+ 唇动", "小网络 xs\n+ 唇动  0.22 M",
         "方向 + 唇动条件\n双耳网络 ≤ 0.2 M", "要实时\n互传音频",
         ["效果：定位 92.6%，加唇动 95.2%；增强论文 +10.6 dB", "难点：换头型、换佩戴要重训", "算力：8 比特；耳机 NPU 算力待确认"]),
        (3, "方案 3  每耳提取网络", "无耳间链路时", "每耳 2 麦 + 唇动\n副耳转发 1 路", "2+1 子阵\n经典测向",
         "每耳提取网络\n1.4–2 M", "不用\n互传音频",
         ["效果：论文 SI-SNR +7.0 dB", "难点：要先注册目标或用唇部画面", "算力：1.9–4.6 G 乘加/s，大一个数量级"]),
    ],
}


def box(ax, x, y, w, h, text, fc, ec, bold=False, fs=9.5, color=TEXT):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08", fc=fc, ec=ec, lw=1.2))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, color=color,
            fontweight=("bold" if bold else "normal"), linespacing=1.35)


def options_fig(spec, fname, title):
    """文档版：方案标签 + 阵列 → 测向 → 波束 + 最后一列；效果与挑战见文档表格。"""
    rows = spec["rows"]
    W = 9.6
    fig, ax = plt.subplots(figsize=(W, 1.05 * len(rows) + 0.85))
    ax.set_xlim(0, W)
    ax.set_ylim(-0.05, 1.05 * len(rows) + 0.75)
    ax.axis("off")
    xs = [2.05, 3.85, 6.0, 8.1]
    ws = [1.55, 1.95, 1.9, 1.45]
    top = 1.05 * len(rows) + 0.18
    for x, w, c in zip(xs, ws, spec["cols"]):
        ax.text(x + w / 2, top, c, ha="center", va="center", fontsize=13, fontweight="bold", color=NAVY)
    for k, (opt, name, status, inp, doa, bf, last, _notes) in enumerate(rows):
        y = 1.05 * (len(rows) - 1 - k) + 0.05
        col = OPT[opt]
        ax.add_patch(FancyBboxPatch((0.03, y), 1.85, 0.86, boxstyle="round,pad=0.02,rounding_size=0.08", fc=col, ec=col))
        head, sub = name.split("  ", 1)
        ax.text(0.955, y + 0.63, head, ha="center", va="center", fontsize=13, fontweight="bold", color="white")
        ax.text(0.955, y + 0.40, sub, ha="center", va="center", fontsize=11.5, fontweight="bold", color="white")
        ax.text(0.955, y + 0.17, status, ha="center", va="center", fontsize=10, color="white")
        for j, (x, w, t) in enumerate(zip(xs, ws, [inp, doa, bf, last])):
            lastcol = j == 3
            box(ax, x, y + 0.04, w, 0.78, t, (LIGHT if lastcol else "#FFFFFF"), col, bold=not lastcol, fs=12.5,
                color=(NAVY if lastcol else TEXT))
            if j < 2:
                ax.annotate("", xy=(xs[j + 1] - 0.04, y + 0.43), xytext=(x + w + 0.04, y + 0.43),
                            arrowprops=dict(arrowstyle="-|>", color="#9AA5B1", lw=1.3))
    ax.text(0.03, 1.05 * len(rows) + 0.62, title, ha="left", va="center", fontsize=13.5, fontweight="bold", color=NAVY)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.99, bottom=0.03)
    fig.savefig(OUT / fname, dpi=200)
    plt.close(fig)


def main():
    arch_map(MEETING_ARCH, (0.1, 1.0), "端侧目标：几百 K", "plan_meeting_arch_map.png",
             "典型架构有多大：彩色为三个可选方案用到的，灰 / 浅蓝为其余经典 / 网络方法")
    arch_map(EARBUD_ARCH, (0.02, 0.33), "低功耗芯片已跑通：2 万–33 万", "plan_earbud_arch_map.png",
             "典型架构有多大：彩色为三个可选方案用到的，灰 / 浅蓝为其余经典 / 网络方法")
    options_fig(MEETING_OPTS, "plan_meeting_options.png", "三个可选方案：阵列相同，测向从经典到多声源网络，波束随之升级")
    options_fig(EARBUD_OPTS, "plan_earbud_options.png", "三个可选方案：先看两耳能否互传音频，再看用经典方法还是小网络")
    print("ok")


if __name__ == "__main__":
    main()
