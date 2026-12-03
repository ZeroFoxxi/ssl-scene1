# -*- coding: utf-8 -*-
"""会议中屏阵列与波束方案 PPT 的示意图与图标（波束形状按 code/ssl_baseline/scripts/bf_array_geometry.py 的同一套公式计算）。
输出到 figures/array_bf/：
  icon_*.png                      彩色图标（Material Symbols，Apache 2.0，见 _build/icons）
  fig_views.png                   线阵 vs 环形：俯视（左右）与侧视（上下）的波束形状，标出空调、扬声器、说话人的方向
  fig_forms.png                   形态与聚焦：5 种形态的阵列形状、俯视（左右）与侧视（上下）波束形状
  fig_layout_clear.png            中屏正面示意：麦克风可以装的 4 处（编号 + 说明 + 放大图），扬声器两种摆法分开画
运行：python _build/make_array_bf_figures.py
"""
import os, re, sys
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import PathPatch, Rectangle
from matplotlib.transforms import Affine2D
from svgpath2mpl import parse_path

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
ICONS = os.path.join(HERE, "icons")
OUT = os.path.join(REPO, "figures", "array_bf"); os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, os.path.join(REPO, "code", "ssl_baseline", "scripts"))
import bf_array_geometry as G

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "Noto Sans CJK SC", "WenQuanYi Zen Hei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False
NAVY, TEAL, AMBER, RED, GRAY = "#134074", "#2A9D8F", "#E9A23B", "#C0392B", "#8C96A3"


def icon(ax, name, x, y, size, color):
    d = re.search(r' d="([^"]+)"', open(os.path.join(ICONS, name + ".svg"), encoding="utf-8").read()).group(1)
    pth = parse_path(d).transformed(Affine2D().translate(-480, 480).scale(size / 960, -size / 960).translate(x, y))
    ax.add_patch(PathPatch(pth, color=color, lw=0))


def icons():
    for name, col in [("mic-fill", NAVY), ("mic-fill", TEAL), ("speaker-fill", RED), ("videocam-fill", NAVY), ("tv-fill", NAVY),
                      ("person-fill", GRAY), ("record_voice_over-fill", NAVY), ("record_voice_over-fill", TEAL)]:
        fig, ax = plt.subplots(figsize=(1.2, 1.2)); ax.set_xlim(-0.5, 0.5); ax.set_ylim(-0.5, 0.5); ax.axis("off")
        icon(ax, name, 0, 0, 1.0, col)
        fig.savefig(os.path.join(OUT, f"icon_{name.replace('-fill', '')}_{col[1:]}.png"), dpi=200, transparent=True, bbox_inches="tight", pad_inches=0)
        plt.close(fig)


def gain_dir(pos, w, f, az, el):
    u = np.array([np.sin(np.deg2rad(az)) * np.cos(np.deg2rad(el)), np.cos(np.deg2rad(az)) * np.cos(np.deg2rad(el)), np.sin(np.deg2rad(el))])
    return np.abs(w.conj() @ np.exp(2j * np.pi * f * (pos @ u) / G.C)) ** 2


def lobe_xy(gains, angles, floor_db=-20):
    g = 10 * np.log10(np.asarray(gains) / max(gains) + 1e-15)
    r = np.clip((g - floor_db) / -floor_db, 0, None)
    return r * np.cos(np.deg2rad(angles)), r * np.sin(np.deg2rad(angles))


def fig_views():
    arrs = [("6 麦线阵（沿屏幕，17.5 cm）", G.ARRAYS["6 麦线阵 17.5 cm"][1], NAVY), ("6 麦环形（水平，半径 5 cm）", G.ARRAYS["6 麦环形 r5 cm"][1], TEAL)]
    ang = np.arange(-90.0, 90.01, 0.5)
    fig, axs = plt.subplots(2, 2, figsize=(11.5, 7.2))
    for i, (nm, pos, col) in enumerate(arrs):
        for j, view in enumerate(("俯视：左右", "侧视：上下")):
            ax = axs[i, j]
            for f, lw, al in ((1000, 2.4, 1.0), (2000, 1.2, 0.5)):
                w = G.weights(pos, 0.0, f, "SD0")
                if view.startswith("俯视"):
                    g = [gain_dir(pos, w, f, a, 0.0) for a in ang]
                else:
                    g = [gain_dir(pos, w, f, 0.0, e) for e in ang]
                x, y = lobe_xy(g, ang)
                ax.fill(np.r_[0, x, 0], np.r_[0, y, 0], color=col, alpha=0.12 if f == 1000 else 0.0, lw=0)
                ax.plot(x, y, color=col, lw=lw, alpha=al, label=f"{f // 1000} kHz")
            for rad in (0.5, 1.0):
                t = np.deg2rad(ang); ax.plot(rad * np.cos(t), rad * np.sin(t), color="#D9D9D9", lw=0.7)
            ax.add_patch(Rectangle((-0.09, -1.05), 0.07, 2.1, color="#404040"))          # 屏幕 / 前墙
            if view.startswith("侧视"):
                icon(ax, "speaker-fill", 0.22, -0.86, 0.2, RED); ax.text(0.36, -0.88, "扬声器（屏幕下方）", fontsize=10, color=RED, va="center")
                ax.add_patch(Rectangle((0.75, 0.96), 0.3, 0.05, color=GRAY)); ax.text(0.9, 0.83, "吊顶空调", fontsize=10, color="#5F6B78", ha="center")
                icon(ax, "record_voice_over-fill", 1.12, -0.26, 0.22, NAVY); ax.text(1.27, -0.26, "说话人\n（略低）", fontsize=9.5, ha="left", va="center", color=NAVY)
                ax.text(-0.02, 1.12, "↑ 上", fontsize=10, color="#595959"); ax.text(-0.02, -1.2, "↓ 下", fontsize=10, color="#595959")
            else:
                icon(ax, "record_voice_over-fill", 1.12, 0.0, 0.22, NAVY); ax.text(1.27, 0.0, "说话人", fontsize=9.5, ha="left", va="center", color=NAVY)
                icon(ax, "person-fill", 0.8, 0.72, 0.2, GRAY); ax.text(0.8, 0.95, "旁边的人", fontsize=9.5, ha="center", color="#5F6B78")
            ax.set_xlim(-0.2, 1.75); ax.set_ylim(-1.3, 1.3); ax.set_aspect("equal"); ax.axis("off")
            ax.set_title(f"{nm} · {view}", fontsize=11.5, color=col)
            if i == 0 and j == 0:
                ax.legend(loc="lower right", fontsize=8.5, frameon=False)
    fig.text(0.5, 0.015, "屏幕在左（深色竖条），房间在右；外圈 0 dB、内圈 −10 dB；稳健超指向（白噪声增益 ≥ 0 dB），指向正前方", ha="center", fontsize=9.5, color="#595959")
    fig.tight_layout(rect=(0, 0.03, 1, 1)); fig.savefig(os.path.join(OUT, "fig_views.png"), dpi=170); plt.close(fig)


def fig_layout_clear():
    """中屏正面示意（65 英寸比例）：麦克风可以装的 4 处（屏上只标编号，旁边一列说明 + 放大图），扬声器两种摆法分开画（二选一，分别仿真）。"""
    from matplotlib.patches import FancyBboxPatch, Circle
    fig = plt.figure(figsize=(15, 6.2))
    w, h = 1.45, 0.82
    BLUE = "#5B8DB8"
    def num(ax, x, y, k, col, r=0.055, fs=13):
        ax.add_patch(Circle((x, y), r, fc=col, ec="white", lw=1.5, zorder=6)); ax.text(x, y - 0.004, k, ha="center", va="center", fontsize=fs, color="white", fontweight="bold", zorder=7)
    # 左：屏幕正面 + 4 处位置（只标编号）
    ax = fig.add_axes([0.0, 0.08, 0.42, 0.9]); draw_screen(ax)
    _legend_and_speakers(fig)
    fig.savefig(os.path.join(OUT, "fig_layout_clear.png"), dpi=170); plt.close(fig)


def draw_screen(ax, highlight=None):
    from matplotlib.patches import FancyBboxPatch, Circle
    w, h = 1.45, 0.82
    BLUE = "#5B8DB8"
    def num(ax, x, y, k, col, r=0.055, fs=13):
        ax.add_patch(Circle((x, y), r, fc=col, ec="white", lw=1.5, zorder=6)); ax.text(x, y - 0.004, k, ha="center", va="center", fontsize=fs, color="white", fontweight="bold", zorder=7)
    ax.set_xlim(-0.88, 0.88); ax.set_ylim(-0.52, 1.18); ax.set_aspect("equal"); ax.axis("off")
    ax.add_patch(FancyBboxPatch((-w / 2, 0), w, h, boxstyle="round,pad=0.012,rounding_size=0.02", fc="#EEF2F6", ec="#3A3A3A", lw=2.5))
    ax.text(0, h / 2 + 0.04, "会议中屏（正面）", ha="center", va="center", fontsize=19, color="#7F7F7F")
    ax.text(0, h / 2 - 0.08, "65 英寸：宽 1.45 m、高 0.82 m", ha="center", va="center", fontsize=14, color="#A6A6A6")
    ax.add_patch(FancyBboxPatch((-0.12, h + 0.035), 0.24, 0.1, boxstyle="round,pad=0.008", fc="#D8EFEC", ec=TEAL, lw=2))
    ax.add_patch(Circle((0, h + 0.085), 0.025, fc="#3A3A3A"))
    for k in range(6):
        t = np.deg2rad(60 * k); ax.add_patch(Circle((0.08 * np.cos(t), h + 0.085 + 0.03 * np.sin(t)), 0.009, fc=TEAL, zorder=5))
    num(ax, 0, h + 0.25, "1", TEAL); ax.plot([0, 0], [h + 0.14, h + 0.195], color=TEAL, lw=1.2)
    for x in np.linspace(-0.0875, 0.0875, 6):
        ax.add_patch(Circle((x, h + 0.013), 0.011, fc=NAVY, zorder=5))
    num(ax, 0.22, h + 0.013, "2", NAVY)
    for x in np.linspace(-0.0875, 0.0875, 6):
        ax.add_patch(Circle((x, -0.015), 0.011, fc=BLUE, zorder=5))
    num(ax, 0.22, -0.015, "3", BLUE)
    for sgn in (-1, 1):
        for g in (-0.035, 0.0, 0.035):
            ax.add_patch(Circle((sgn * (w / 2 - 0.08) + g, h + 0.013), 0.011, fc=GRAY, zorder=5))
        num(ax, sgn * (w / 2 - 0.08), h + 0.12, "4", GRAY)
    # 放大图（屏幕下方）
    ax.add_patch(Circle((-0.5, -0.3), 0.13, fc="white", ec=TEAL, lw=1.5, ls="--"))
    for k in range(6):
        t = np.deg2rad(60 * k); ax.add_patch(Circle((-0.5 + 0.085 * np.cos(t), -0.3 + 0.085 * np.sin(t)), 0.013, fc=TEAL))
    ax.text(-0.5, -0.47, "1 放大（俯视）：直径约 10 cm", ha="center", va="top", fontsize=13.5, color=TEAL)
    for x in np.linspace(0.12, 0.62, 6):
        ax.add_patch(Circle((x, -0.3), 0.015, fc=NAVY))
    ax.annotate("", (0.12, -0.21), (0.62, -0.21), arrowprops=dict(arrowstyle="<->", color=NAVY, lw=1))
    ax.text(0.37, -0.19, "17.5 cm", ha="center", va="bottom", fontsize=13.5, color=NAVY)
    ax.text(0.37, -0.47, "2、3 放大：6 个，间距 3.5 cm", ha="center", va="top", fontsize=13.5, color=NAVY)


def _legend_and_speakers(fig):
    from matplotlib.patches import FancyBboxPatch
    w, h = 1.45, 0.82
    BLUE = "#5B8DB8"
    # 中：编号说明
    al = fig.add_axes([0.43, 0.08, 0.24, 0.9]); al.set_xlim(0, 1); al.set_ylim(0, 1); al.axis("off")
    al.text(0.0, 0.95, "麦克风可以装的 4 处（分别仿真）", fontsize=17, fontweight="bold", color="#262626", va="center")
    items = [("1", TEAL, "摄像头模组里", "屏幕顶上，一圈 4 或 6 个麦水平放\n（环形）；也试了前后排一排（端射）"),
             ("2", NAVY, "上边框正中", "沿屏幕横排一排（线阵）：4 或 6 个麦\n总长 17.5 cm；2 个麦时相距 6 cm"),
             ("3", BLUE, "下边框正中", "同样横排一排；\n更接近人坐着时嘴的高度"),
             ("4", GRAY, "上边框两个角", "左右各 1–3 个，两组相距\n1.3–1.8 m")]
    for i, (k, col, t1, t2) in enumerate(items):
        y = 0.8 - i * 0.2
        al.scatter([0.05], [y], s=800, c=col, zorder=3); al.text(0.05, y - 0.003, k, ha="center", va="center", fontsize=14, color="white", fontweight="bold", zorder=4)
        al.text(0.13, y + 0.04, t1, fontsize=15.5, fontweight="bold", color=col, va="center")
        al.text(0.13, y - 0.06, t2, fontsize=13, color="#404040", va="center")
    # 右：扬声器两种摆法
    fig.text(0.84, 0.95, "扬声器放哪（二选一，分别仿真）", ha="center", fontsize=17, fontweight="bold", color=RED)
    for i, (ttl, kind) in enumerate([("A：屏幕下方左右两角", "下方"), ("B：屏幕左右两侧", "两侧")]):
        a2 = fig.add_axes([0.69, 0.5 - i * 0.4, 0.3, 0.37]); a2.set_xlim(-1.05, 1.05); a2.set_ylim(-0.32, 1.0); a2.set_aspect("equal"); a2.axis("off")
        a2.add_patch(FancyBboxPatch((-w / 2, 0), w, h, boxstyle="round,pad=0.012,rounding_size=0.02", fc="#EEF2F6", ec="#3A3A3A", lw=1.8))
        if kind == "下方":
            for sgn in (-1, 1): icon(a2, "speaker-fill", sgn * (w / 2 - 0.15), -0.16, 0.22, RED)
        else:
            for sgn in (-1, 1): icon(a2, "speaker-fill", sgn * (w / 2 + 0.15), h / 2, 0.22, RED)
        a2.text(0, h / 2, ttl, ha="center", va="center", fontsize=15, color=RED, fontweight="bold")
    fig.text(0.84, 0.04, "每次只有 2 个扬声器，播放远端会场的声音", ha="center", fontsize=13.5, color="#595959")


def fig_layout_screen():
    """只画屏幕正面与 4 处位置，突出推荐的位置 1（结论页、拾音页用）。"""
    from matplotlib.patches import FancyBboxPatch
    fig = plt.figure(figsize=(6.4, 6.2)); ax = fig.add_axes([0, 0, 1, 1]); draw_screen(ax)
    ax.add_patch(FancyBboxPatch((-0.15, 0.82 + 0.025), 0.3, 0.32, boxstyle="round,pad=0.01", fc="none", ec=TEAL, lw=2.5, zorder=8))
    fig.savefig(os.path.join(OUT, "fig_layout_screen.png"), dpi=170); plt.close(fig)

def _tv(ax, mic=None, spk=None, title=None, sub=None, col=None):
    """一张小屏幕：只画一种麦克风装法（mic）或一种扬声器摆法（spk）。麦克风画大了（示意）。"""
    from matplotlib.patches import FancyBboxPatch, Circle, Ellipse
    w, h = 1.45, 0.82
    ax.set_xlim(-1.0, 1.0); ax.set_ylim(-0.42, 1.2); ax.set_aspect("equal"); ax.axis("off")
    ax.add_patch(FancyBboxPatch((-w / 2, 0), w, h, boxstyle="round,pad=0.015,rounding_size=0.03", fc="#DCE3EA", ec="#2F2F2F", lw=3))
    ax.add_patch(FancyBboxPatch((-0.09, h + 0.03), 0.18, 0.08, boxstyle="round,pad=0.01", fc="#5A5A5A", ec="#2F2F2F", lw=1))   # 摄像头
    ax.add_patch(Circle((0, h + 0.07), 0.022, fc="#1F1F1F"))
    dot = 0.03
    if mic == "ring":
        ax.add_patch(Ellipse((0, h + 0.07), 0.42, 0.2, fc="none", ec=col, lw=2.2, ls="--"))
        for k in range(6):
            t = np.deg2rad(60 * k + 30); ax.add_patch(Circle((0.21 * np.cos(t), h + 0.07 + 0.1 * np.sin(t)), dot, fc=col, zorder=5))
    elif mic in ("top", "bottom"):
        y = h + 0.0 if mic == "top" else 0.0
        for x in np.linspace(-0.3, 0.3, 6):
            ax.add_patch(Circle((x, y), dot, fc=col, zorder=5, ec="white", lw=1))
    elif mic == "ends":
        for sgn in (-1, 1):
            for g in (-0.07, 0.0, 0.07):
                ax.add_patch(Circle((sgn * (w / 2 - 0.12) + g, h), dot, fc=col, zorder=5, ec="white", lw=1))
    if spk == "below":
        for sgn in (-1, 1): icon(ax, "speaker-fill", sgn * (w / 2 - 0.15), -0.17, 0.26, RED)
    elif spk == "sides":
        for sgn in (-1, 1): icon(ax, "speaker-fill", sgn * (w / 2 + 0.14), h / 2, 0.26, RED)
    if title:
        ax.text(0, -0.36 if spk != "below" else -0.4, "", fontsize=1)
    return ax


def fig_layout_simple():
    """位置示意（一个选项一张小图）：上排 4 种麦克风装法，下排 2 种扬声器摆法 + 线阵 / 环形的样子。"""
    from matplotlib.patches import Circle, FancyBboxPatch
    fig = plt.figure(figsize=(15, 7.4))
    fig.text(0.015, 0.965, "麦克风装在屏幕的哪里（4 种，分别仿真；正面看）", fontsize=23, fontweight="bold", color="#262626", va="center")
    opts = [("ring", TEAL, "① 摄像头模组里", "一圈 4 / 6 个，直径 10 cm"),
            ("top", NAVY, "② 屏幕上边框正中", "横排 2 / 4 / 6 个，长 17.5 cm"),
            ("bottom", "#5B8DB8", "③ 屏幕下边框正中", "横排 2 / 4 / 6 个，长 17.5 cm"),
            ("ends", GRAY, "④ 屏幕上边框两角", "左右各 1–3 个")]
    for i, (m, col, t1, t2) in enumerate(opts):
        ax = fig.add_axes([0.005 + i * 0.25, 0.5, 0.24, 0.43]); _tv(ax, mic=m, col=col)
        ax.text(0, -0.15, t1, ha="center", va="center", fontsize=21, fontweight="bold", color=col)
        ax.text(0, -0.35, t2, ha="center", va="center", fontsize=18, color="#404040")
    fig.add_artist(plt.Line2D([0.015, 0.985], [0.475, 0.475], color="#D9D9D9", lw=1))
    # (a) 扬声器两种摆法（上下叠放）
    fig.text(0.015, 0.435, "扬声器（2 选 1）", fontsize=21, fontweight="bold", color=RED, va="center")
    for k, (sp, t1) in enumerate([("below", "A：屏幕下方两角"), ("sides", "B：屏幕左右两侧")]):
        ax = fig.add_axes([0.0, 0.205 - k * 0.2, 0.14, 0.19]); _tv(ax, spk=sp)
        ax.text(0, 0.41, t1.split("：")[0], ha="center", va="center", fontsize=22, fontweight="bold", color=RED)
        fig.text(0.142, 0.3 - k * 0.2, t1.split("：")[1][:4] + "\n" + t1.split("：")[1][4:], ha="left", va="center", fontsize=14, color=RED)
    # (b) 俯视：长桌会议室
    from matplotlib.patches import FancyBboxPatch, Circle, Arc
    fig.text(0.215, 0.435, "俯视：中型会议室（说话人方位 27°）", fontsize=21, fontweight="bold", color="#262626", va="center")
    ax = fig.add_axes([0.21, 0.0, 0.39, 0.4]); ax.set_xlim(-0.6, 8.1); ax.set_ylim(-0.3, 5.3); ax.set_aspect("equal"); ax.axis("off")
    ax.add_patch(Rectangle((0, 0), 7.5, 5.0, fc="#F7F7F7", ec="#7F7F7F", lw=2.5))
    ax.add_patch(Rectangle((0, 1.78), 0.12, 1.45, fc="#2F2F2F")); ax.add_patch(Rectangle((0.12, 2.38), 0.14, 0.24, fc="#5A5A5A"))   # 屏幕 + 摄像头
    ax.text(-0.15, 2.5, "中屏", ha="right", va="center", fontsize=13, color="#2F2F2F", rotation=90)
    ax.add_patch(FancyBboxPatch((1.6, 1.95), 4.3, 1.1, boxstyle="round,pad=0.02,rounding_size=0.15", fc="#E3D6C4", ec="#B9A58C", lw=1.5))
    ax.text(3.75, 2.5, "会议桌", ha="center", va="center", fontsize=13, color="#8A7660")
    seats = [(2.3, 1.45), (3.5, 1.45), (4.7, 1.45), (2.3, 3.55), (3.5, 3.55), (4.7, 3.55), (6.4, 2.5)]
    talker = (2.3, 3.55)
    for (x, y) in seats:
        ax.add_patch(FancyBboxPatch((x - 0.28, y - 0.28), 0.56, 0.56, boxstyle="round,pad=0.02,rounding_size=0.12", fc="#D9D9D9", ec="none"))
        ax.add_patch(Circle((x, y), 0.2, fc=TEAL if (x, y) == talker else GRAY, zorder=4))
    ax.plot([0.26, talker[0]], [2.5, talker[1]], color=TEAL, lw=1.6, ls="--")
    ax.plot([0.26, 2.8], [2.5, 2.5], color="#BFBFBF", lw=1, ls=":")
    ax.add_patch(Arc((0.26, 2.5), 2.2, 2.2, theta1=0, theta2=float(np.rad2deg(np.arctan2(talker[1] - 2.5, talker[0] - 0.26))), color=TEAL, lw=1.5))
    ax.text(0.95, 2.66, "27°", ha="left", va="center", fontsize=12, color=TEAL, fontweight="bold")
    ax.text(talker[0], talker[1] + 0.55, "说话人", ha="center", va="center", fontsize=13, color=TEAL, fontweight="bold")
    ax.add_patch(Rectangle((5.0, 4.2), 0.6, 0.45, fc="none", ec="#7F7F7F", lw=1.2, ls="--"))
    for yy in (4.3, 4.42, 4.54): ax.plot([5.05, 5.55], [yy, yy], color="#7F7F7F", lw=0.8)
    ax.text(5.75, 4.42, "吊顶空调", ha="left", va="center", fontsize=12, color="#5F6B78")
    ax.annotate("", (0, -0.18), (7.5, -0.18), arrowprops=dict(arrowstyle="<->", color="#7F7F7F", lw=1)); ax.text(3.75, -0.18, " 5–9 m ", ha="center", va="center", fontsize=11.5, color="#595959", backgroundcolor="white")
    ax.annotate("", (7.75, 0), (7.75, 5.0), arrowprops=dict(arrowstyle="<->", color="#7F7F7F", lw=1)); ax.text(7.75, 2.5, "4–7 m", ha="center", va="center", fontsize=11.5, color="#595959", rotation=90, backgroundcolor="white")
    # (c) 侧视：从长桌一侧看
    fig.text(0.615, 0.435, "侧视：麦克风多高、人多高", fontsize=21, fontweight="bold", color="#262626", va="center")
    ax = fig.add_axes([0.61, 0.0, 0.385, 0.4]); ax.set_xlim(-0.45, 5.2); ax.set_ylim(-0.42, 2.6); ax.set_aspect("equal"); ax.axis("off")
    ax.plot([0, 0], [0, 2.6], color="#7F7F7F", lw=4); ax.plot([0, 5.2], [0, 0], color="#7F7F7F", lw=2)
    ax.add_patch(Rectangle((0.0, 0.9), 0.08, 0.82, fc="#2F2F2F")); ax.add_patch(Rectangle((0.0, 1.72), 0.17, 0.08, fc="#5A5A5A"))
    ax.text(-0.08, 1.31, "中屏", ha="right", va="center", fontsize=13, color="#2F2F2F", rotation=90)
    for x in (1.9, 3.1, 4.3):                                                             # 桌子后面坐着的人（侧面看）
        ax.add_patch(Circle((x, 1.27), 0.11, fc=GRAY, zorder=2)); ax.add_patch(FancyBboxPatch((x - 0.17, 0.77), 0.34, 0.4, boxstyle="round,pad=0.0,rounding_size=0.1", fc=GRAY, ec="none", zorder=2))
    ax.add_patch(Rectangle((1.4, 0.72), 3.5, 0.06, fc="#B9A58C", zorder=3)); ax.add_patch(Rectangle((1.5, 0.0), 0.06, 0.72, fc="#B9A58C")); ax.add_patch(Rectangle((4.75, 0.0), 0.06, 0.72, fc="#B9A58C"))
    ax.plot([0.17, 1.8], [1.8, 1.27], color=TEAL, lw=1.3, ls="--"); ax.plot([0.08, 1.8], [0.9, 1.24], color="#5B8DB8", lw=1.3, ls="--")
    for (k, col, x, y) in (("1", TEAL, 0.14, 1.88), ("2", NAVY, 0.3, 1.72), ("4", GRAY, 0.47, 1.72), ("3", "#5B8DB8", 0.2, 0.9)):
        ax.scatter([x], [y], s=230, c=col, zorder=5); ax.text(x, y, k, ha="center", va="center", fontsize=10.5, color="white", fontweight="bold", zorder=6)
    ax.text(0.65, 2.15, "①②④ 屏幕顶部，离地 1.7–2.0 m", ha="left", va="center", fontsize=13, color="#404040")
    ax.text(2.0, 1.6, "人嘴高约 1.2 m", ha="left", va="center", fontsize=13, color="#5F6B78")
    ax.text(0.1, -0.24, "③ 屏幕底部，离地约 0.9 m（最接近人嘴高度）", ha="left", va="center", fontsize=13, color="#404040")
    fig.text(0.985, 0.485, "示意图：麦克风画大了；屏幕按 65 英寸（宽 1.45 m）", ha="right", fontsize=13, color="#8C8C8C")
    fig.savefig(os.path.join(OUT, "fig_layout_simple.png"), dpi=170); plt.close(fig)


def fig_reco():
    """结论页用：推荐位置（① 摄像头模组里的环形），与 fig_layout_simple 同一画法。"""
    fig = plt.figure(figsize=(6.0, 4.4)); ax = fig.add_axes([0, 0.12, 1, 0.88]); _tv(ax, mic="ring", col=TEAL)
    ax.text(0, -0.2, "推荐：① 摄像头模组里的 6 麦环形", ha="center", va="center", fontsize=17, fontweight="bold", color=TEAL)
    fig.text(0.5, 0.05, "一圈 6 个，直径 8–10 cm，水平放", ha="center", fontsize=14, color="#404040")
    fig.savefig(os.path.join(OUT, "fig_reco.png"), dpi=170); plt.close(fig)


def fig_views_side():
    """只画侧视（上下方向）：6 麦线阵 vs 6 麦环形，标出吊顶空调、屏幕下方扬声器、说话人。"""
    arrs = [("6 麦线阵（沿屏幕横排）", G.ARRAYS["6 麦线阵 17.5 cm"][1], NAVY), ("6 麦环形（水平一圈）", G.ARRAYS["6 麦环形 r5 cm"][1], TEAL)]
    ang = np.arange(-90.0, 90.01, 0.5)
    fig, axs = plt.subplots(1, 2, figsize=(10.5, 4.6))
    for ax, (nm, pos, col) in zip(axs, arrs):
        for f, lw, al in ((1000, 2.6, 1.0), (2000, 1.3, 0.55)):
            w = G.weights(pos, 0.0, f, "SD0")
            x, y = lobe_xy([gain_dir(pos, w, f, 0.0, e) for e in ang], ang)
            ax.fill(np.r_[0, x, 0], np.r_[0, y, 0], color=col, alpha=0.14 if f == 1000 else 0.0, lw=0)
            ax.plot(x, y, color=col, lw=lw, alpha=al, label=f"{f // 1000} kHz")
        for rad in (0.5, 1.0):
            t = np.deg2rad(ang); ax.plot(rad * np.cos(t), rad * np.sin(t), color="#D9D9D9", lw=0.7)
        ax.add_patch(Rectangle((-0.09, -1.05), 0.07, 2.1, color="#404040"))
        icon(ax, "speaker-fill", 0.22, -0.92, 0.22, RED); ax.text(0.36, -1.13, "扬声器（屏幕下方）", fontsize=12, color=RED, va="center")
        ax.add_patch(Rectangle((0.72, 1.02), 0.34, 0.06, color=GRAY)); ax.text(1.12, 1.05, "吊顶空调", fontsize=12, color="#5F6B78", ha="left", va="center")
        icon(ax, "record_voice_over-fill", 1.15, -0.22, 0.24, NAVY); ax.text(1.15, -0.45, "说话人", fontsize=12, ha="center", va="center", color=NAVY)
        ax.text(-0.02, 1.13, "↑ 上", fontsize=12, color="#595959"); ax.text(-0.02, -1.24, "↓ 下", fontsize=12, color="#595959")
        ax.set_xlim(-0.2, 1.75); ax.set_ylim(-1.3, 1.3); ax.set_aspect("equal"); ax.axis("off")
        ax.set_title(nm, fontsize=15, color=col, fontweight="bold")
    axs[0].text(1.05, 0.62, "上、下都收进来\n（压不住）", fontsize=13, color=RED, ha="left", fontweight="bold")
    axs[1].text(1.05, 0.62, "上、下压住\n（−11 ~ −20 dB）", fontsize=13, color=TEAL, ha="left", fontweight="bold")
    axs[0].legend(loc="lower right", bbox_to_anchor=(1.0, 0.12), fontsize=10, frameon=False)
    fig.text(0.5, 0.02, "侧面看（屏幕在左，房间在右）；外圈 0 dB、内圈 −10 dB；稳健超指向，指向正前方", ha="center", fontsize=10.5, color="#595959")
    fig.tight_layout(rect=(0, 0.05, 1, 1)); fig.savefig(os.path.join(OUT, "fig_views_side.png"), dpi=170); plt.close(fig)


def fig_forms():
    """形态与聚焦：5 种形态 × （阵列形状 / 俯视左右 / 侧视上下），同一比例尺；数字读自 out/bf_form_summary.json。"""
    import json
    from matplotlib.patches import FancyBboxPatch, Circle
    FSUM = json.load(open(os.path.join(REPO, "code", "ssl_baseline", "out", "bf_form_summary.json"), encoding="utf-8"))
    STEEL = "#5B8DB8"
    forms = [("2 麦侧射 6 cm", "2 麦 · 横排", STEEL), ("4 麦线阵 17.5 cm", "4 麦 · 线阵", NAVY), ("6 麦线阵 17.5 cm", "6 麦 · 线阵", NAVY),
             ("4 麦小环 r5 cm", "4 麦 · 小环", TEAL), ("6 麦环形 r5 cm", "6 麦 · 环形", TEAL)]
    ang = np.arange(-90.0, 90.01, 0.5)
    fig = plt.figure(figsize=(13.2, 7.2))
    gs = fig.add_gridspec(3, 5, height_ratios=[0.62, 1.0, 1.0], left=0.1, right=0.99, top=0.88, bottom=0.085, hspace=0.42, wspace=0.12)
    rows_ax = [[], [], []]
    for c, (k, name, col) in enumerate(forms):
        pos = G.ARRAYS[k][1]; d = FSUM[k]; ring = "环" in name
        # ① 阵列形状
        ax = fig.add_subplot(gs[0, c]); rows_ax[0].append(ax)
        ax.set_title(name, fontsize=15, color=col, fontweight="bold", pad=10)
        if ring:
            ax.add_patch(Circle((0, 0), 0.05, fill=False, ec=col, lw=1, ls="--"))
        ax.scatter(pos[:, 0], pos[:, 1], s=70, color=col, zorder=3)
        if ring:
            ax.annotate("", xy=(-0.05, -0.075), xytext=(0.05, -0.075), arrowprops=dict(arrowstyle="<->", color="#7F7F7F", lw=1))
        else:
            x0, x1 = pos[:, 0].min(), pos[:, 0].max()
            ax.annotate("", xy=(x0, -0.035), xytext=(x1, -0.035), arrowprops=dict(arrowstyle="<->", color="#7F7F7F", lw=1))
        ax.text(0, -0.11 if ring else -0.07, d["size"], ha="center", va="top", fontsize=12, color="#404040")
        ax.set_xlim(-0.11, 0.11); ax.set_ylim(-0.14, 0.065); ax.set_aspect("equal"); ax.axis("off")
        # ② 俯视：屏幕在下，房间在上
        ax = fig.add_subplot(gs[1, c]); rows_ax[1].append(ax)
        for f, lw, al, fill in ((1000, 2.4, 1.0, 0.16), (2000, 1.2, 0.6, 0.0)):
            w = G.weights(pos, 0.0, f, "SD0")
            x, y = lobe_xy([gain_dir(pos, w, f, a, 0.0) for a in ang], ang)
            ax.fill(np.r_[0, y, 0], np.r_[0, x, 0], color=col, alpha=fill, lw=0)
            ax.plot(y, x, color=col, lw=lw, alpha=al)
        for rad in (0.5, 1.0):
            t = np.deg2rad(ang); ax.plot(rad * np.sin(t), rad * np.cos(t), color="#D9D9D9", lw=0.7, zorder=0)
        ax.add_patch(Rectangle((-1.05, -0.09), 2.1, 0.07, color="#404040"))
        bw = (">180°" if d["bw_1000"] is None else f"{d['bw_1000']}°") + f" / {d['bw_2000']}°"
        ax.text(0, -0.2, f"波束宽 {bw}", ha="center", va="top", fontsize=12.5, color="#262626")
        ax.set_xlim(-1.1, 1.1); ax.set_ylim(-0.42, 1.08); ax.set_aspect("equal"); ax.axis("off")
        # ③ 侧视：屏幕在左，上为上
        ax = fig.add_subplot(gs[2, c]); rows_ax[2].append(ax)
        for f, lw, al, fill in ((1000, 2.4, 1.0, 0.16), (2000, 1.2, 0.6, 0.0)):
            w = G.weights(pos, 0.0, f, "SD0")
            x, y = lobe_xy([gain_dir(pos, w, f, 0.0, e) for e in ang], ang)
            ax.fill(np.r_[0, x, 0], np.r_[0, y, 0], color=col, alpha=fill, lw=0)
            ax.plot(x, y, color=col, lw=lw, alpha=al)
        for rad in (0.5, 1.0):
            t = np.deg2rad(ang); ax.plot(rad * np.cos(t), rad * np.sin(t), color="#D9D9D9", lw=0.7, zorder=0)
        ax.add_patch(Rectangle((-0.09, -1.05), 0.07, 2.1, color="#404040"))
        ax.add_patch(Rectangle((0.55, 1.0), 0.32, 0.06, color=GRAY))
        icon(ax, "speaker-fill", 0.2, -0.92, 0.2, RED)
        if c == 0:
            ax.text(0.92, 1.03, "空调", fontsize=11, color="#5F6B78", va="center")
            ax.text(0.36, -0.93, "扬声器", fontsize=11, color=RED, va="center")
        txt, tc = ((f"上下压 {d['up_1000']:.0f} / {d['up_2000']:.0f} dB".replace("-", "−"), TEAL) if ring else ("上下不压（0 dB）", RED))
        ax.text(0.55, -1.2, txt, ha="center", va="top", fontsize=12.5, color=tc, fontweight="bold")
        ax.set_xlim(-0.25, 1.35); ax.set_ylim(-1.55, 1.15); ax.set_aspect("equal"); ax.axis("off")
    fig.canvas.draw()
    # 推荐列底色（按实际画出的位置）与行标签
    bb = [a.get_position() for a in (rows_ax[0][4], rows_ax[1][4], rows_ax[2][4])]
    x0, x1 = min(b.x0 for b in bb) - 0.008, max(b.x1 for b in bb) + 0.004
    fig.patches.append(FancyBboxPatch((x0, 0.06), x1 - x0, 0.905, boxstyle="round,pad=0,rounding_size=0.012", transform=fig.transFigure,
                                      facecolor="#E3F2EF", edgecolor=TEAL, lw=1.2, zorder=-10))
    fig.text((x0 + x1) / 2, 0.985, "推荐", ha="center", va="top", fontsize=12, color="white", fontweight="bold",
             bbox=dict(boxstyle="round,pad=0.3", fc=TEAL, ec="none"))
    for r, lab in enumerate(["阵列形状\n（同比例）", "左右\n（俯视）", "上下\n（侧视）"]):
        b = rows_ax[r][0].get_position()
        fig.text(0.05, (b.y0 + b.y1) / 2, lab, ha="center", va="center", fontsize=12.5, color="#404040", fontweight="bold")
    fig.text(0.54, 0.008, "稳健超指向（白噪声增益 ≥ 0 dB），指向正前方；粗线填色 1 kHz，细线 2 kHz；外圈 0 dB、内圈 −10 dB；数字为 1 / 2 kHz",
             ha="center", va="bottom", fontsize=10.5, color="#595959")
    fig.savefig(os.path.join(OUT, "fig_forms.png"), dpi=170); plt.close(fig)


if __name__ == "__main__":
    icons(); fig_views(); fig_layout_clear(); fig_layout_screen(); fig_layout_simple(); fig_reco(); fig_views_side(); fig_forms(); print("ok →", OUT)
