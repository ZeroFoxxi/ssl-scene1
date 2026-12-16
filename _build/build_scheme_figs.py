"""麦克风专题：方案示意图与竞品图
1. fig_scheme_meeting.png：会议中屏方案（正视 + 俯视）
2. fig_scheme_earbud.png：耳机摄像头方案（俯视）
3. fig_comp_meeting_products.png：会议竞品怎么摆（产品图 + 麦数 / 摆法 / 波束）
4. fig_comp_meeting_camera.png：会议竞品的摄像头怎么跟人（数字取景 / 机械云台）
输出到 figures/。竞品图片仅供内部调研，来源见 figures/竞品产品图/图片来源.txt。"""
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import (Rectangle, FancyBboxPatch, Circle, Ellipse, Wedge, Polygon,
                                FancyArrowPatch)
from PIL import Image

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "Noto Sans CJK SC", "WenQuanYi Zen Hei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "figures"
PROD = OUT / "竞品产品图"
NAVY, ORANGE, GREY, TEAL, RED = "#134074", "#E08A2E", "#9AA5B1", "#2A9D8F", "#C0392B"
LIGHT = "#EAF2F8"


def person(ax, x, y, r=0.18, c=GREY, z=3):
    ax.add_patch(Circle((x, y), r, fc=c, ec="none", zorder=z))


def arrow(ax, p, q, c=NAVY, lw=1.8, style="-|>", ms=14, z=4, ls="-"):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle=style, mutation_scale=ms, color=c, lw=lw,
                                 zorder=z, linestyle=ls))


def beam(ax, origin, ang_deg, length, width_deg, c, alpha=0.28, z=2):
    ax.add_patch(Wedge(origin, length, ang_deg - width_deg / 2, ang_deg + width_deg / 2,
                       fc=c, ec="none", alpha=alpha, zorder=z))


def fig_meeting():
    fig = plt.figure(figsize=(12, 5.2))
    # ---------- 正视 ----------
    ax = fig.add_axes([0.01, 0.16, 0.44, 0.76])
    ax.set_xlim(-1.2, 1.2); ax.set_ylim(-0.95, 0.95); ax.set_aspect("equal"); ax.axis("off")
    ax.set_title("正视：扬声器在下边框时，麦克风随摄像头装上边框", fontsize=12, fontweight="bold", color=NAVY)
    W, H = 1.44, 0.81                       # 65 英寸 16:9，约 1.44 m × 0.81 m
    ax.add_patch(FancyBboxPatch((-W / 2, -H / 2), W, H, boxstyle="round,pad=0,rounding_size=0.02",
                                fc="#DDE6EF", ec="#333333", lw=2))
    ax.text(0, 0.05, "65 英寸会议中屏", ha="center", va="center", fontsize=11, color="#555555")
    # 摄像头
    ax.add_patch(FancyBboxPatch((-0.09, H / 2), 0.18, 0.09, boxstyle="round,pad=0,rounding_size=0.015",
                                fc=TEAL, ec=TEAL))
    ax.add_patch(Circle((0, H / 2 + 0.045), 0.027, fc="white", ec="none"))
    ax.text(-0.72, H / 2 + 0.2, "摄像头：已查 23 款竞品中屏均为固定广角 + 数字取景\n本方案云台还是数字取景【待确认】",
            ha="left", va="bottom", fontsize=9, color=TEAL)
    # 上边框 6 麦横向线阵（紧挨摄像头）
    xs = [0.13 + i * 0.035 for i in range(6)]
    for x in xs:
        ax.add_patch(Circle((x, H / 2 + 0.03), 0.011, fc=NAVY, ec="none", zorder=5))
    ax.text(0.36, H / 2 + 0.01, "6 麦线阵：间距 3.5 cm\n孔径 17.5 cm，公差 ≤ 1 mm", ha="left", va="bottom",
            fontsize=9, color=NAVY, fontweight="bold")
    ax.text(0, -0.17, "测向用人脸仰角补偿：\nsin(测得角) = sin(方位)·cos(仰角)", ha="center", va="center",
            fontsize=9.5, color=NAVY)
    # 扬声器（下边框两侧）
    for sx in (-0.62, 0.49):
        ax.add_patch(Rectangle((sx, -H / 2 - 0.06), 0.13, 0.045, fc="#D9776B", ec="none"))
    ax.text(0, -H / 2 - 0.1, "扬声器在下边框两侧（同 Board 3 Pro）", ha="center", va="top", fontsize=9, color="#B03A2E")
    ax.text(0, -0.97, "扬声器不在下边框（两侧 / 外接）时：麦克风装下边框测向最准，不需仰角补偿", ha="center",
            va="bottom", fontsize=9, color="#666666")

    # ---------- 俯视 ----------
    ax = fig.add_axes([0.47, 0.16, 0.52, 0.76])
    ax.set_xlim(-2.6, 2.6); ax.set_ylim(-0.2, 4.4); ax.set_aspect("equal"); ax.axis("off")
    ax.set_title("俯视：测向结果同时给摄像头和波束", fontsize=12, fontweight="bold", color=NAVY)
    ax.add_patch(Rectangle((-2.6, 4.15), 5.2, 0.08, fc="#888888", ec="none"))
    ax.text(2.55, 4.3, "前墙", ha="right", fontsize=9, color="#666666")
    ax.add_patch(Rectangle((-0.72, 3.98), 1.44, 0.12, fc="#333333", ec="none"))
    dev = (0, 3.95)
    # 会议桌与人
    ax.add_patch(FancyBboxPatch((-0.75, 0.5), 1.5, 2.3, boxstyle="round,pad=0,rounding_size=0.2",
                                fc="#EFE7DA", ec="#C9B99A"))
    seats = [(-1.1, 2.3), (-1.1, 1.4), (1.1, 2.3), (1.1, 1.4), (-0.35, 0.15), (0.35, 0.15)]
    spk = (1.1, 2.3)
    for s in seats:
        person(ax, *s, c=NAVY if s == spk else GREY, z=5)
    ang = math.degrees(math.atan2(spk[1] - dev[1], spk[0] - dev[0]))
    beam(ax, dev, ang, 2.5, 28, ORANGE, alpha=0.35)
    ax.plot([dev[0], spk[0]], [dev[1], spk[1]], ls="--", color=NAVY, lw=1.6, zorder=4)
    ax.text(1.35, 2.62, "发言人", fontsize=10, color=NAVY, fontweight="bold")
    ax.text(0.3, 2.85, "测向：方位 + 置信度\n开口后 0.5 s 判决", fontsize=9.5, color=NAVY, ha="right", va="bottom")
    ax.text(1.55, 3.5, "波束：5 个预设波束\n按测向选 + 稳健 MVDR", fontsize=9.5, color="#A0601A", ha="left")
    ax.text(-2.55, 3.32, "摄像头按方位取景 / 转向\n两人相距 < 15° 时靠人脸区分", fontsize=9.5, color=TEAL, ha="left",
            va="bottom")
    arrow(ax, (-1.5, 3.8), (-0.12, 3.95), c=TEAL, lw=1.2, ms=10)

    # ---------- 底部流程 ----------
    axf = fig.add_axes([0.02, 0.0, 0.96, 0.15]); axf.axis("off"); axf.set_xlim(0, 100); axf.set_ylim(0, 10)
    boxes = [("6 麦线阵采集", NAVY), ("测向：方位 + 置信度", NAVY), ("摄像头取景 / 转向", TEAL), ("波束对准发言人", ORANGE)]
    xs = [2, 27, 52, 77]
    for (t, c), x in zip(boxes, xs):
        axf.add_patch(FancyBboxPatch((x, 3.6), 21, 5.6, boxstyle="round,pad=0,rounding_size=1.2", fc=c, ec=c))
        axf.text(x + 10.5, 6.4, t, ha="center", va="center", color="white", fontsize=10.5, fontweight="bold")
    arrow(axf, (23.3, 6.4), (26.7, 6.4), ms=12)
    arrow(axf, (48.3, 6.4), (51.7, 6.4), ms=12)
    # 测向结果同时给波束：从下方绕过摄像头框
    axf.plot([37.5, 37.5, 87.5], [3.6, 1.2, 1.2], color=NAVY, lw=1.6)
    arrow(axf, (87.5, 1.2), (87.5, 3.5), ms=12)
    fig.savefig(OUT / "fig_scheme_meeting.png", dpi=200)
    plt.close(fig)


def fig_earbud():
    fig = plt.figure(figsize=(12, 5.2))
    ax = fig.add_axes([0.0, 0.0, 0.58, 0.95])
    ax.set_xlim(-2.6, 2.6); ax.set_ylim(-1.1, 3.1); ax.set_aspect("equal"); ax.axis("off")
    ax.set_title("俯视：两耳组阵测向，摄像头确认是谁，双耳波束转向目标", fontsize=12, fontweight="bold", color=NAVY)
    R = 0.55
    ax.add_patch(Circle((0, 0), R, fc="#F2F2F2", ec="#555555", lw=1.8, zorder=3))
    ax.add_patch(Polygon([(-0.08, R - 0.02), (0.08, R - 0.02), (0, R + 0.12)], fc="#555555", ec="none", zorder=3))
    ax.text(0, -0.05, "佩戴者", ha="center", va="center", fontsize=10, color="#555555", zorder=4)
    for sgn in (-1, 1):
        ex = sgn * (R + 0.06)
        ax.add_patch(FancyBboxPatch((ex - 0.06, -0.18), 0.12, 0.36, boxstyle="round,pad=0,rounding_size=0.05",
                                    fc="#555555", ec="none", zorder=4))
        for dy in (0.11, -0.11):
            ax.add_patch(Circle((ex + sgn * 0.09, dy), 0.035, fc=NAVY, ec="white", lw=0.8, zorder=5))
    ax.text(-R - 0.25, -0.42, "每耳 2 麦\n前后排开 1.5 cm", ha="right", va="top", fontsize=9.5, color=NAVY)
    # 耳间链路
    ax.annotate("", xy=(R + 0.02, -0.62), xytext=(-R - 0.02, -0.62),
                arrowprops=dict(arrowstyle="<-", color=NAVY, lw=1.6, connectionstyle="arc3,rad=0.35"))
    ax.text(0, -0.98, "副耳转发 1 路给主耳（2+1），两耳同步 ≤ 50 µs", ha="center", fontsize=9.5, color=NAVY,
            fontweight="bold")
    # 摄像头视场
    cam = (R + 0.12, 0.25)
    ax.add_patch(Rectangle((cam[0] - 0.05, cam[1] - 0.04), 0.1, 0.08, fc=TEAL, ec="none", zorder=6))
    ax.add_patch(Wedge(cam, 2.6, 50, 130, fc=TEAL, ec="none", alpha=0.12, zorder=1))
    ax.text(cam[0] + 0.15, cam[1] + 0.02, "耳柄摄像头\n视场约 ±40°", fontsize=9.5, color=TEAL, ha="left")
    # 人
    tgt = (-0.7, 2.2)
    others = [(0.9, 2.3), (-1.9, 0.9), (1.9, 1.0)]
    person(ax, *tgt, r=0.17, c=NAVY, z=6)
    for o in others:
        person(ax, *o, r=0.17, c=GREY, z=6)
    ax.text(tgt[0] - 0.25, tgt[1] + 0.22, "正在和你说话的人", fontsize=10, color=NAVY, fontweight="bold", ha="center")
    ang = math.degrees(math.atan2(tgt[1], tgt[0]))
    beam(ax, (0, 0), ang, 2.35, 26, ORANGE, alpha=0.35)
    ax.plot([0, tgt[0]], [0, tgt[1]], ls="--", color=NAVY, lw=1.5, zorder=4)

    # 右侧：三步
    axr = fig.add_axes([0.6, 0.06, 0.39, 0.84]); axr.axis("off"); axr.set_xlim(0, 10); axr.set_ylim(0, 10)
    steps = [
        ("① 测向", NAVY, "两耳 2+1 组阵，GEVD-MUSIC\n0.5 s 判决；单只耳机 2 麦只能分前后"),
        ("② 确认是谁", TEAL, "摄像头人脸方位 + 唇动\n解决前后镜像、两人靠近；校正头型偏差"),
        ("③ 增强", ORANGE, "双耳波束转向目标方位\n单只耳机的波束偏不到侧面"),
    ]
    y = 9.3
    for t, c, d in steps:
        axr.add_patch(FancyBboxPatch((0.1, y - 2.6), 9.8, 2.6, boxstyle="round,pad=0,rounding_size=0.25",
                                     fc="white", ec=c, lw=1.8))
        axr.add_patch(FancyBboxPatch((0.1, y - 0.9), 9.8, 0.9, boxstyle="round,pad=0,rounding_size=0.25",
                                     fc=c, ec=c))
        axr.text(0.4, y - 0.45, t, va="center", color="white", fontsize=11.5, fontweight="bold")
        axr.text(0.4, y - 1.15, d, va="top", fontsize=10, color="#222222", linespacing=1.45)
        y -= 3.1
    fig.savefig(OUT / "fig_scheme_earbud.png", dpi=200)
    plt.close(fig)


PRODUCTS = [
    ("logi_rallybar.jpg", "Logitech Rally Bar（视频条）", "6 麦横向线阵", "5 个自适应侧射波束；7 m",
     "规格书"),
    ("jabra_pc50.jpg", "Jabra PanaCast 50（视频条）", "8 麦横向排布", "8 麦波束成形", "技术规格"),
    ("owl3.jpg", "Owl Labs Meeting Owl 3（桌面 360°）", "8 麦环形", "声源驱动 360° 摄像头", "官网"),
]


def fig_products():
    fig = plt.figure(figsize=(12, 4.3))
    n = len(PRODUCTS) + 1
    w = 1.0 / n
    # 第一格：我们的形态（示意）
    ax = fig.add_axes([0.005, 0.30, w - 0.01, 0.62]); ax.axis("off")
    ax.set_xlim(-1, 1); ax.set_ylim(-0.8, 0.8)
    ax.add_patch(FancyBboxPatch((-0.72, -0.42), 1.44, 0.81, boxstyle="round,pad=0,rounding_size=0.03",
                                fc="#DDE6EF", ec="#333333", lw=1.8))
    ax.add_patch(Rectangle((-0.06, 0.39), 0.12, 0.07, fc=TEAL, ec="none"))
    for i in range(6):
        ax.add_patch(Circle(((-2.5 + i) * 0.06, -0.47), 0.018, fc=NAVY, ec="none"))
    ax.text(0, 0, "会议中屏", ha="center", va="center", fontsize=11, color="#555555")
    axt = fig.add_axes([0.005, 0.0, w - 0.01, 0.28]); axt.axis("off")
    axt.text(0.5, 0.95, "我们的方案（示意）", ha="center", va="top", fontsize=10.5, fontweight="bold", color=NAVY)
    axt.text(0.5, 0.6, "6 麦横向线阵，下边框\n5 个预设波束 + 稳健 MVDR", ha="center", va="top", fontsize=9.5,
             color="#222222", linespacing=1.4)
    for k, (img, name, lay, bf, src) in enumerate(PRODUCTS, start=1):
        ax = fig.add_axes([k * w + 0.005, 0.30, w - 0.01, 0.62]); ax.axis("off")
        im = Image.open(PROD / img).convert("RGB")
        ax.imshow(im)
        axt = fig.add_axes([k * w + 0.005, 0.0, w - 0.01, 0.28]); axt.axis("off")
        axt.text(0.5, 0.95, name, ha="center", va="top", fontsize=10.5, fontweight="bold", color="#222222")
        axt.text(0.5, 0.6, f"{lay}\n{bf}", ha="center", va="top", fontsize=9.5, color="#222222", linespacing=1.4)
        axt.text(0.5, 0.05, f"来源：{src}", ha="center", va="bottom", fontsize=8, color="#888888")
    fig.savefig(OUT / "fig_comp_meeting_products.png", dpi=200)
    plt.close(fig)


CAM_ROWS = [  # (组, 产品, 摄像头怎么跟人, 类型 d 数字 / m 机械 / u 待定, 视场与变焦, 麦数)
    ("中屏一体机", "华为 IdeaHub S2", "固定广角，自动取景", "d", "水平 80°，2× 数字变焦", "6 麦"),
    ("中屏一体机", "华为 IdeaHub B3", "4K 固定镜头，智能跟踪", "d", "水平 80°，2× 数字变焦", "6 麦"),
    ("中屏一体机", "华为 IdeaHub S3", "广角 + 长焦双镜头", "d", "80° / 65°，5× 变焦", "24 麦"),
    ("中屏一体机", "Neat Board Pro", "广角 + 长焦，固定镜头", "d", "113° / 70°，16× 混合变焦", "5 麦"),
    ("中屏一体机", "Yealink MeetingBoard Pro", "电子云台（数字）；可外接机械云台", "d", "98.2°，8× 数字变焦", "16 麦"),
    ("中屏一体机", "DTEN D7X AI 55\"", "中心 + 两侧摄像头", "d", "102°，合成 160°", "15 麦"),
    ("中屏一体机", "Logitech Rally Board 65", "数字取景；电机只调安装朝向", "d", "121°", "—"),
    ("中屏一体机", "Cisco Board Pro G2", "广角 + 主摄双镜头", "d", "112° / 70°", "14 麦"),
    ("中屏一体机", "Microsoft Surface Hub 3", "独立摄像头模块（可更换）", "d", "136°", "8 麦"),
    ("中屏一体机", "Sharp PN-CD701", "4K 固定镜头", "d", "120°", "4 麦"),
    ("中屏一体机", "MAXHUB V6 ViewPro", "48MP + 8MP 双镜头", "d", "92°，3× 光学", "8 麦"),
    ("中屏一体机", "MAXHUB XBoard V7", "广角 + 两颗长焦", "d", "86°，2× 光学", "16 麦"),
    ("中屏一体机", "皓丽 M6A Pro V2", "超广角 + 三颗长焦", "d", "115°（媒体稿）", "8 麦"),
    ("中屏一体机", "皓丽 M8A", "4K 单摄，发言人跟踪 + 自动取景", "d", "水平 110°", "8 麦"),
    ("中屏一体机", "Newline NCM3", "固定镜头，三档视场（媒体稿）", "d", "114° / 90° / 72°", "16 麦"),
    ("中屏一体机", "海信 XW5F", "超广角固定镜头（媒体稿）", "d", "140°", "8 麦"),
    ("中屏一体机", "TCL V66N", "无畸变广角固定镜头", "d", "105°", "8 麦"),
    ("中屏一体机", "小鱼易连 智能会议平板", "4K 固定镜头，声源定位 + 智能取景", "d", "未公开", "—"),
    ("中屏一体机", "联想 thinkplus P65+", "可插拔分体式 4K 摄像头（媒体稿）", "d", "120°", "8 麦"),
    ("中屏一体机", "中兴 TCS510 PRO", "超广角全景 + 三颗长焦（媒体稿）", "d", "未公开", "16 麦"),
    ("中屏一体机", "科达 会议屏", "4K 嵌入式，发言人跟踪（媒体稿）", "d", "未公开", "—"),
    ("中屏一体机", "大华 MC470", "48MP，自动取景 + 语音追踪", "d", "未公开", "16 麦"),
    ("中屏一体机", "海康威视 WonderHub V7", "内置 800 万像素摄像头", "d", "未公开", "8 麦"),
    ("视频条 / 桌面", "Logitech Rally Bar", "机械云台 + 辅助镜头找人", "m", "转动 ±25° / ±15°，5× 光学", "6 麦"),
    ("视频条 / 桌面", "华为 CloudLink Bar 310", "机械云台 + 81° 智慧眼", "m", "70.8°，12× 光学，±100°，≤ 100°/s", "—"),
    ("视频条 / 桌面", "Insta360 Connect", "广角 + 云台长焦", "m", "110° / 40°，转动 ±35° / ±20°", "14 麦"),
    ("视频条 / 桌面", "Jabra PanaCast 50", "3 个摄像头拼接", "d", "180°，6× 数字变焦", "8 麦"),
    ("视频条 / 桌面", "Owl Labs Meeting Owl 3", "360° 全景，按声音选画面", "d", "360°", "8 麦"),
    ("外配摄像头", "Yealink MB-12X Pro", "机械云台（选配件）", "m", "90°，12× 光学，转动 ±100°", "—"),
    ("外配摄像头", "华为 CloudLink Camera 200", "机械云台（选配件）", "m", "80°，12× 光学，±100°，≤ 80°/s", "—"),
    ("外配摄像头", "MAXHUB UC P30", "机械云台 + 120° 全景镜头", "m", "80°，12× 光学，转动 ±170°", "—"),
    ("本方案", "会议中屏（设计）", "广角 / 广角 + 云台 / 云台【待确认】", "u", "—", "6 麦"),
]


def fig_meeting_camera():
    fig = plt.figure(figsize=(12, 13.8))
    # 左：Yealink 产品图（内置摄像头模组在上边框；可外接机械云台）
    im1 = Image.open(PROD / "yealink_meetingboard_pro.png").convert("RGBA")
    a = fig.add_axes([0.0, 0.55, 0.25, 0.32]); a.axis("off"); a.imshow(im1.crop((1440, 420, 1870, 690)))
    a.set_title("内置摄像头模组：上边框正中", fontsize=9.5, color="#222222")
    b = fig.add_axes([0.0, 0.14, 0.25, 0.32]); b.axis("off"); b.imshow(im1.crop((150, 60, 680, 560)))
    b.set_title("另配机械云台（选配件）", fontsize=9.5, color="#222222")
    fig.text(0.125, 0.09, "Yealink MeetingBoard Pro（官网）", ha="center", fontsize=8, color="#888888")
    # 右：表
    ax = fig.add_axes([0.27, 0.02, 0.72, 0.94]); ax.axis("off"); ax.set_xlim(0, 100); ax.set_ylim(0, len(CAM_ROWS) + 2.2)
    cols = [(7, "产品"), (32, "摄像头怎么跟人"), (66, "视场与变焦"), (92, "麦数")]
    ytop = len(CAM_ROWS) + 1.4
    ax.add_patch(Rectangle((0, ytop - 0.45), 100, 0.9, fc=NAVY, ec="none"))
    for x, t in cols:
        ax.text(x + 1, ytop, t, va="center", color="white", fontsize=10, fontweight="bold")
    colr = {"d": TEAL, "m": ORANGE, "u": GREY}
    lab = {"d": "数字", "m": "机械", "u": "待定"}
    groups = {}
    for i, (g, name, how, k, fov, mic) in enumerate(CAM_ROWS):
        y = ytop - 1 - i
        groups.setdefault(g, []).append(y)
        if i % 2 == 0:
            ax.add_patch(Rectangle((6, y - 0.5), 94, 1.0, fc=LIGHT, ec="none"))
        ax.text(8, y, name, va="center", fontsize=9.5, color=NAVY if k == "u" else "#222222",
                fontweight="bold" if k == "u" else "normal")
        ax.add_patch(FancyBboxPatch((32.5, y - 0.3), 6.2, 0.6, boxstyle="round,pad=0,rounding_size=0.25",
                                    fc=colr[k], ec="none"))
        ax.text(35.6, y, lab[k], ha="center", va="center", fontsize=8.5, color="white", fontweight="bold")
        ax.text(40, y, how, va="center", fontsize=9, color="#222222")
        ax.text(67, y, fov, va="center", fontsize=9, color="#222222")
        ax.text(93, y, mic, va="center", fontsize=9, color="#222222")
    for g, ys in groups.items():
        top, bot = max(ys) + 0.45, min(ys) - 0.45
        ax.add_patch(Rectangle((0.3, bot), 5.2, top - bot, fc="#DDE6EF", ec="none"))
        ax.text(2.9, (top + bot) / 2, g.replace(" / ", "\n/\n") if len(ys) == 2 else g, ha="center", va="center",
                fontsize=8.5, color=NAVY, fontweight="bold", rotation=90 if len(ys) > 2 else 0)
    ax.text(0, -0.15, "数字 = 镜头固定不动，按方位裁切 / 切换画面；机械 = 电机转动镜头。\n来源：各厂商规格书 / 官网，2026-12 核对；大华按检索引擎收录的官网原文；标“媒体稿”的按媒体报道。",
            fontsize=8, color="#666666")
    fig.savefig(OUT / "fig_comp_meeting_camera.png", dpi=200)
    plt.close(fig)


def fig_meeting_camera_count():
    """正文用小图：各类会议产品里，镜头不转（数字取景）与电机转动（机械云台）各多少款；数据与 CAM_ROWS 同源。"""
    groups = ["中屏一体机", "视频条 / 桌面", "外配摄像头"]
    cnt = {g: {"d": 0, "m": 0} for g in groups}
    for g, _, _, k, _, _ in CAM_ROWS:
        if g in cnt:
            cnt[g][k] += 1
    total = sum(sum(v.values()) for v in cnt.values())
    fig, ax = plt.subplots(figsize=(9, 2.9))
    ys = list(range(len(groups)))[::-1]
    for y, g in zip(ys, groups):
        d, m = cnt[g]["d"], cnt[g]["m"]
        ax.barh(y, d, color=TEAL, height=0.55)
        ax.barh(y, m, left=d, color=ORANGE, height=0.55)
        if d:
            ax.text(d / 2, y, f"数字取景 {d}" if d >= 6 else f"{d}", ha="center", va="center", color="white",
                    fontsize=10, fontweight="bold")
        if m:
            ax.text(d + m / 2, y, f"机械 {m}" if m >= 6 else f"{m}", ha="center", va="center", color="white",
                    fontsize=10, fontweight="bold")
        ax.text(d + m + 0.3, y, f"{d + m} 款", va="center", fontsize=10, color="#333333")
    ax.set_yticks(ys)
    ax.set_yticklabels(groups, fontsize=10.5)
    ax.set_xlim(0, 27)
    ax.legend(handles=[Rectangle((0, 0), 1, 1, fc=TEAL), Rectangle((0, 0), 1, 1, fc=ORANGE)],
              labels=["数字取景（镜头不转）", "机械云台（电机转动）"], loc="lower right", fontsize=9.5, frameon=False)
    ax.set_xlabel("款数", fontsize=9.5, color="#555555")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.set_title(f"镜头转不转：已查 {total} 款会议产品，中屏一体机全部是固定镜头 + 数字取景",
                 fontsize=11.5, fontweight="bold", color=NAVY, loc="left")
    fig.text(0.01, 0.01, "数字取景 = 镜头固定不动，按方位裁切画面；机械 = 电机转动镜头。来源：各厂商规格书 / 官网，2026-12 核对（逐款见附录 3）。",
             fontsize=8, color="#666666")
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(OUT / "fig_meeting_camera_count.png", dpi=200)
    plt.close(fig)


if __name__ == "__main__":
    fig_meeting()
    fig_earbud()
    fig_products()
    fig_meeting_camera()
    fig_meeting_camera_count()
    print("ok")
