# -*- coding: utf-8 -*-
"""耳机摄像头听觉辅助：竞品图（2026-12-11）。

输出：
  figures/fig_earbud_comp_mic_count.png   各产品麦克风数量（两耳 / 整副合计，按类别着色）
  figures/fig_earbud_focus_modes.png 增强谁：四种做法（俯视示意）
数据只取公开资料原文；内外麦分配、每耳麦数查不到的产品不画。
"""
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Circle, Wedge, Ellipse, Rectangle

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG_DIR = os.path.join(ROOT, "figures")

CAT_COLOR = {
    "助听器": "#134074",
    "听力 / 降噪 TWS": "#2E86AB",
    "听觉眼镜": "#F18F01",
    "本方案（设计值）": "#C0392B",
}

# 类别, 产品, 整副麦数, 柱旁标注, 证据等级
MICS = [
    ("助听器", "Phonak Infinio（StereoZoom）", 4, "每耳 2，双耳 4 麦波束", "B"),
    ("助听器", "ReSound Vivia", 4, "每耳 2，双耳 4 麦波束", "A"),
    ("助听器", "Signia IX", 4, "每耳 1–2（随机型），双耳波束", "B"),
    ("听力 / 降噪 TWS", "Sennheiser Conversation Clear Plus", 4, "每耳 2", "C"),
    ("听力 / 降噪 TWS", "Apple AirPods Pro 3", 6, "每耳 2 外 + 1 内", "A"),
    ("听力 / 降噪 TWS", "Google Pixel Buds Pro 2", 6, "每耳 3", "A"),
    ("听力 / 降噪 TWS", "Sony WF-1000XM5", 6, "每耳 3（含反馈麦）", "B"),
    ("听力 / 降噪 TWS", "Samsung Galaxy Buds3 Pro", 6, "每耳 3 + VPU（官网整副 6）", "A"),
    ("听觉眼镜", "Ray-Ban Meta（Gen 2 / Display）", 5, "左右镜腿各 2 + 鼻托 1（另有接触麦）", "A"),
    ("听觉眼镜", "Nuance Audio", 6, "前框 2 + 镜腿 4", "C"),
    ("本方案（设计值）", "本方案：耳机摄像头", 4, "每耳 2，两耳组阵", "设计"),
]


def set_font():
    for name in ["Microsoft YaHei", "Noto Sans CJK SC", "WenQuanYi Zen Hei", "SimHei"]:
        if any(name == f.name for f in font_manager.fontManager.ttflist):
            plt.rcParams["font.sans-serif"] = [name]
            break
    plt.rcParams["axes.unicode_minus"] = False


def fig_mic_count():
    rows = MICS[::-1]
    fig, ax = plt.subplots(figsize=(10, 6.2), dpi=200)
    y = np.arange(len(rows))
    ax.barh(y, [r[2] for r in rows], color=[CAT_COLOR[r[0]] for r in rows], height=0.68)
    for yi, r in zip(y, rows):
        ax.text(r[2] + 0.12, yi, f"{r[2]}   {r[3]}", va="center", fontsize=9)
    ax.set_yticks(y)
    ax.set_yticklabels([f"{r[1]}【{r[4]}】" for r in rows], fontsize=9)
    ax.set_xlim(0, 11.5)
    ax.set_xticks(range(0, 8))
    ax.set_xlabel("整副麦克风数（两耳合计；眼镜为整副）", fontsize=10)
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)
    ax.grid(axis="x", color="#E0E0E0", lw=0.6)
    ax.set_axisbelow(True)
    handles = [plt.Rectangle((0, 0), 1, 1, color=CAT_COLOR[c]) for c in CAT_COLOR]
    ax.legend(handles, list(CAT_COLOR), loc="lower right", fontsize=9, frameon=False)
    ax.set_title("听觉辅助产品：助听器每耳 2 麦、双耳 4 麦组阵；TWS 每耳 3 麦（含耳内麦）；眼镜 5–6 麦",
                 fontsize=11.5, fontweight="bold")
    fig.text(0.01, 0.01, "【A】官方规格页  【B】厂商新闻稿 / 技术资料  【C】评测或零售商  "
             "未画：Oticon Intent、Starkey Edge AI（官网未列麦数）、华为 FreeBuds Pro 5（官网未列，只有拆解）；VueBuds 论文未写麦数",
             fontsize=7.5, color="#555555")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    out = os.path.join(FIG_DIR, "fig_earbud_comp_mic_count.png")
    fig.savefig(out)
    plt.close(fig)
    return out


def _head(ax, cx, cy):
    ax.add_patch(Circle((cx, cy), 0.55, color="#D9D9D9", zorder=3))
    ax.add_patch(Ellipse((cx, cy + 0.58), 0.22, 0.14, color="#D9D9D9", zorder=3))  # 鼻子朝上
    for sx in (-1, 1):
        ax.add_patch(Rectangle((cx + sx * 0.6 - 0.06, cy - 0.12), 0.12, 0.24, color="#555555", zorder=4))


def _person(ax, x, y, color, talking=True):
    ax.add_patch(Circle((x, y), 0.22, color=color, zorder=5))
    if talking:
        ax.text(x + 0.3, y + 0.15, "♪", fontsize=9, color=color, zorder=6)


def fig_focus_modes():
    fig, axes = plt.subplots(1, 4, figsize=(13, 4.6), dpi=200)
    titles = [
        "① 固定增强正前方",
        "② 自动跟随说话人方向",
        "③ 不分方向，DNN 去噪",
        "④ 指定选人（App / 注视 / 视觉）",
    ]
    who = [
        "AirPods 对话增强、Meta Conversation Focus、\nNuance Audio、ReSound Intelligent Focus、\nPhonak StereoZoom",
        "Signia IX（多路焦点流跟踪多人）、\nPhonak SpeechSensor（判断前 / 侧 / 后）",
        "Phonak Spheric Speech Clarity（4.5 M 参数）、\nStarkey Edge AI、Oticon DNN 2.0\n（通常与指向性叠加）",
        "OrCam Hear（App 拖图标选人，\n麦克风阵列在手机配件上）、\nLook Once to Hear（研究）、\n本方案（摄像头唇动 + 声源定位）",
    ]
    note = [
        "头转到哪，增强哪；\n前方多人时分不开",
        "增强的是一组人；\n不知道\"在跟谁说话\"",
        "所有方向的语音都保留；\n背景人声也被当成语音",
        "能指定\"这一个人\"；\n产品只见手机配件形态",
    ]
    cols = ["#2E86AB", "#3E9B6E", "#8E5BB1", "#C0392B"]
    for k, ax in enumerate(axes):
        ax.set_xlim(-2.2, 2.2)
        ax.set_ylim(-1.2, 2.8)
        ax.set_aspect("equal")
        ax.axis("off")
        c = cols[k]
        if k == 0:
            ax.add_patch(Wedge((0, 0), 2.4, 70, 110, color=c, alpha=0.25, zorder=1))
            _person(ax, 0.1, 2.0, "#333333")
            _person(ax, -1.3, 1.6, "#999999")
            _person(ax, 1.5, 1.2, "#999999")
        elif k == 1:
            for a in (55, 128):
                ax.add_patch(Wedge((0, 0), 2.4, a - 14, a + 14, color=c, alpha=0.25, zorder=1))
            _person(ax, 2.0 * np.cos(np.radians(55)), 2.0 * np.sin(np.radians(55)), "#333333")
            _person(ax, 2.0 * np.cos(np.radians(128)), 2.0 * np.sin(np.radians(128)), "#333333")
            _person(ax, -0.1, 2.1, "#999999", talking=False)
        elif k == 2:
            ax.add_patch(Wedge((0, 0), 2.1, -25, 205, color=c, alpha=0.15, zorder=1))
            _person(ax, 0.1, 2.0, "#333333")
            _person(ax, -1.5, 1.2, "#333333")
            _person(ax, 1.6, 0.9, "#333333")
            ax.text(1.4, -0.9, "噪声被压低", fontsize=8, color=c, ha="center")
        else:
            a = 62
            ax.add_patch(Wedge((0, 0), 2.4, a - 9, a + 9, color=c, alpha=0.3, zorder=1))
            tx, ty = 2.0 * np.cos(np.radians(a)), 2.0 * np.sin(np.radians(a))
            _person(ax, tx, ty, "#333333")
            _person(ax, tx - 0.75, ty + 0.15, "#999999")
            _person(ax, -1.4, 1.5, "#999999")
            ax.annotate("", xy=(tx - 0.15, ty - 0.2), xytext=(0.15, 0.6),
                        arrowprops=dict(arrowstyle="->", lw=1.2, color=c, ls="--"), zorder=2)
            ax.text(-0.25, 0.95, "摄像头 / 注视", fontsize=8, color=c, ha="right")
        _head(ax, 0, 0)
        ax.set_title(titles[k], fontsize=11, fontweight="bold", color=c)
        ax.text(0, -1.25, note[k], fontsize=8.5, ha="center", va="top")
        ax.text(0, -2.05, who[k], fontsize=7.6, ha="center", va="top", color="#444444")
    fig.suptitle("增强谁：量产听觉辅助产品以①②③为主；\"用视觉指定增强哪一个人\"只有手机配件和研究原型",
                 fontsize=12, fontweight="bold")
    fig.text(0.01, 0.01, "深色圆点 = 被增强的说话人；浅灰 = 被压低。俯视示意，非比例。产品归类依据厂商资料与评测（见文档来源）。",
             fontsize=7.5, color="#555555")
    fig.subplots_adjust(left=0.01, right=0.99, top=0.84, bottom=0.27, wspace=0.08)
    out = os.path.join(FIG_DIR, "fig_earbud_focus_modes.png")
    fig.savefig(out)
    plt.close(fig)
    return out


if __name__ == "__main__":
    set_font()
    print(fig_mic_count())
    print(fig_focus_modes())
