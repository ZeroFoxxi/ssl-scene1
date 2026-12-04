# -*- coding: utf-8 -*-
"""入门讲义配图：声源定位与麦克风阵列（自由场计算 / 示意，非实测）。

运行：python _build/build_learning_figs.py
输出：figures/learn/*.png
"""
import os
import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyBboxPatch, Circle, Rectangle

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "figures", "learn")
os.makedirs(OUT, exist_ok=True)

# 中文字体按顺序回退
for name in ["Microsoft YaHei", "Noto Sans CJK SC", "Noto Sans CJK JP", "WenQuanYi Zen Hei", "SimHei"]:
    if any(name in f.name for f in font_manager.fontManager.ttflist):
        plt.rcParams["font.sans-serif"] = [name]
        break
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["font.size"] = 11

C = 343.0  # 声速 m/s
NAVY, TEAL, ORANGE, GRAY, RED = "#134074", "#2A9D8F", "#E07B39", "#8C96A3", "#C0392B"
FREQ_COLORS = ["#8DA9C4", "#4F7CAC", "#134074", "#E07B39"]


def save(fig, name):
    fig.savefig(os.path.join(OUT, name), dpi=160, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("saved", name)


# ───────── 阵列与方向图工具
def line_xy(n, d):
    x = (np.arange(n) - (n - 1) / 2) * d
    return np.stack([x, np.zeros(n)], 1)


def ring_xy(n, r):
    a = 2 * np.pi * np.arange(n) / n
    return np.stack([r * np.cos(a), r * np.sin(a)], 1)


def steer(xy, theta_deg, f):
    """水平面平面波导向矢量。theta = 0° 指向正前方（+y），顺时针为正。"""
    th = np.deg2rad(np.atleast_1d(theta_deg))
    u = np.stack([np.sin(th), np.cos(th)], 1)  # 单位方向
    k = 2 * np.pi * f / C
    return np.exp(1j * k * (u @ xy.T))  # (角度, 麦)


def pattern(w, xy, f, ang):
    a = steer(xy, ang, f)
    return np.abs(a.conj() @ w)


def das(xy, look, f):
    return steer(xy, look, f)[0] / len(xy)


def superdirective(xy, look, f, wng_min_db=0.0):
    """最大化扩散场指向性，同时约束白噪声增益 ≥ wng_min_db（对角加载搜索）。"""
    n = len(xy)
    k = 2 * np.pi * f / C
    dist = np.linalg.norm(xy[:, None, :] - xy[None, :, :], axis=2)
    gam = np.sinc(k * dist / np.pi)
    a = steer(xy, look, f)[0]
    for mu in np.logspace(-6, 2, 200):
        ri = np.linalg.solve(gam + mu * np.eye(n), a)
        w = ri / (a.conj() @ ri)
        wng = np.abs(w.conj() @ a) ** 2 / np.real(w.conj() @ w)
        if 10 * np.log10(wng) >= wng_min_db:
            return w
    return a / n


def polar_ax(ax, title):
    ax.set_theta_zero_location("N")
    ax.set_theta_direction(-1)
    ax.set_title(title, pad=14, fontsize=11.5)
    ax.set_rlim(-30, 0)
    ax.set_rticks([-30, -20, -10, 0])
    ax.set_yticklabels(["−30", "−20", "−10", "0 dB"], fontsize=8)
    ax.tick_params(axis="x", labelsize=8)


def db(x):
    return 20 * np.log10(np.maximum(x / np.max(x), 1e-3))


ANG = np.linspace(-180, 180, 721)

# ═════════ 1 场景一系统链路
fig, ax = plt.subplots(figsize=(11, 4.0))
ax.axis("off")
ax.set_xlim(0, 11)
ax.set_ylim(0, 4.0)
boxes = [
    (0.1, 1.5, "6 个麦克风\n（阵列）", "#EAF2F8", NAVY),
    (1.9, 1.5, "回声消除\n去掉扬声器声音", "#F2F3F5", GRAY),
    (3.7, 2.45, "语音唤醒\n（mentor）", "#E5F4F2", TEAL),
    (3.7, 0.55, "声源定位\n声音从哪来（本人）", "#FDF0E6", ORANGE),
    (5.9, 0.55, "波束形成\n只听那个方向（本人）", "#FDF0E6", ORANGE),
    (8.3, 0.55, "语音识别 / 通话\n（下游）", "#F2F3F5", GRAY),
    (5.9, 2.45, "摄像头云台\n转向发言人", "#F2F3F5", GRAY),
]
for x, y, t, fc, ec in boxes:
    ax.add_patch(FancyBboxPatch((x, y), 1.75 if x < 8 else 2.2, 0.85, boxstyle="round,pad=0.04,rounding_size=0.12", fc=fc, ec=ec, lw=1.6))
    ax.text(x + (0.875 if x < 8 else 1.1), y + 0.425, t, ha="center", va="center", fontsize=10.5)


def arrow(x1, y1, x2, y2, txt=None, c="#555"):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="-|>", color=c, lw=1.4))
    if txt:
        ax.text((x1 + x2) / 2, (y1 + y2) / 2 + 0.12, txt, ha="center", fontsize=8.5, color="#555")


arrow(1.85, 1.92, 1.9, 1.92)
arrow(3.65, 2.1, 3.7, 2.75)
arrow(3.65, 1.7, 3.7, 1.1)
arrow(4.6, 2.45, 4.6, 1.42)
ax.text(4.68, 1.9, "唤醒时刻", fontsize=8.5, color="#555")
arrow(5.45, 0.8, 5.9, 0.8)
ax.text(5.68, 0.3, "方位 + 置信度", ha="center", fontsize=8.5, color="#555")
arrow(5.0, 1.4, 5.95, 2.45)
ax.text(5.65, 1.85, "方位", fontsize=8.5, color="#555")
arrow(7.65, 0.97, 8.3, 0.97)
ax.text(7.97, 0.3, "增强后的语音", ha="center", fontsize=8.5, color="#555")
ax.text(0.1, 3.7, "场景一（会议室中屏）：说话人开口 → 算出方向 → 摄像头转过去、波束对准他", fontsize=12, fontweight="bold", color=NAVY)
ax.text(0.1, 0.12, "橙色 = 本人负责；青绿 = mentor 负责；灰色 = 其他模块或负责方待定", fontsize=9, color="#666")
save(fig, "01_系统链路.png")

# ═════════ 2 到达时间差
fig, ax = plt.subplots(figsize=(7.5, 4.6))
ax.set_aspect("equal")
ax.axis("off")
m1, m2 = np.array([0.0, 0.0]), np.array([2.0, 0.0])
th = np.deg2rad(35)  # 偏离正前方 35°
u = np.array([np.sin(th), np.cos(th)])  # 声源方向
for s in np.linspace(-0.5, 3.2, 6):
    p0 = u * s
    t = np.array([np.cos(th), -np.sin(th)])
    a, b = p0 - t * 3, p0 + t * 3
    ax.plot([a[0], b[0]], [a[1], b[1]], color="#C9D6E3", lw=1.2)
ax.annotate("", xy=m2 + u * 0.05, xytext=m2 + u * 2.6, arrowprops=dict(arrowstyle="-|>", color=ORANGE, lw=2))
ax.text(*(m2 + u * 2.7), "声音传来的方向\n（偏离正前方 θ）", color=ORANGE, fontsize=10, ha="center")
proj = m1 + u * (u @ (m2 - m1))
ax.plot([m1[0], proj[0]], [m1[1], proj[1]], color=RED, lw=3)
ax.plot([m2[0], proj[0]], [m2[1], proj[1]], color="#999", lw=1, ls="--")
ax.text(*(m1 + (proj - m1) / 2 + np.array([-0.85, 0.1])), "多走的路\nd·sinθ", color=RED, fontsize=10.5)
for m, lab in [(m1, "麦克风 1"), (m2, "麦克风 2")]:
    ax.add_patch(Circle(m, 0.09, color=NAVY))
    ax.text(m[0], m[1] - 0.35, lab, ha="center", fontsize=10)
ax.annotate("", xy=(2, -0.75), xytext=(0, -0.75), arrowprops=dict(arrowstyle="<->", color="#555"))
ax.text(1, -1.0, "间距 d", ha="center", fontsize=10)
ax.text(-1.4, 3.3, "声音先到麦克风 2，再到麦克风 1\n时间差 τ = d·sinθ / c   （c ≈ 343 m/s）", fontsize=11.5, color=NAVY, fontweight="bold")
ax.text(-1.4, -1.65, "例：d = 6 cm、θ = 90°（从侧面来）→ τ = 0.06 / 343 ≈ 175 μs；θ = 0°（正前方）→ τ = 0", fontsize=9.5, color="#555")
ax.set_xlim(-1.5, 4.3)
ax.set_ylim(-1.8, 3.9)
save(fig, "02_到达时间差.png")

# ═════════ 3 频率与波长
fig, ax = plt.subplots(figsize=(8, 3.8))
f = np.logspace(np.log10(80), np.log10(8000), 300)
ax.plot(f, C / f * 100, color=NAVY, lw=2.2, label="波长 λ")
ax.plot(f, C / f * 50, color=ORANGE, lw=2, ls="--", label="半波长 λ/2（麦克风最大间距）")
ax.axvspan(300, 3400, color="#EAF2F8", zorder=0)
ax.text(1000, 300, "语音主要能量 300–3400 Hz", ha="center", color=NAVY, fontsize=9.5)
for fx in [500, 1000, 2000, 4000]:
    ax.plot(fx, C / fx * 100, "o", color=NAVY)
    ax.annotate(f"{fx} Hz → {C / fx * 100:.1f} cm", (fx, C / fx * 100), textcoords="offset points", xytext=(6, 6), fontsize=9)
ax.set_xscale("log")
ax.set_yscale("log")
ax.set_xlabel("频率（Hz）")
ax.set_ylabel("长度（cm）")
ax.set_title("频率越高，波长越短；麦克风间距超过半波长就会出现“假方向”", fontsize=11.5)
ax.legend(loc="lower left", fontsize=9)
ax.grid(alpha=0.3, which="both")
save(fig, "03_频率与波长.png")

# ═════════ 4 延迟求和：频率与孔径、空间混叠
fig = plt.figure(figsize=(11, 4.4))
xy = line_xy(6, 0.035)
ax = fig.add_subplot(1, 2, 1, projection="polar")
for fq, c in zip([500, 1000, 2000, 4000], FREQ_COLORS):
    ax.plot(np.deg2rad(ANG), db(pattern(das(xy, 0, fq), xy, fq, ANG)), color=c, lw=1.8, label=f"{fq} Hz")
polar_ax(ax, "6 麦线阵（间距 3.5 cm，孔径 17.5 cm）\n延迟求和对准正前方")
ax.legend(loc="upper left", bbox_to_anchor=(-0.32, 1.02), fontsize=8.5)
ax2 = fig.add_subplot(1, 2, 2, projection="polar")
xy2 = line_xy(6, 0.10)
ax2.plot(np.deg2rad(ANG), db(pattern(das(xy2, 0, 4000), xy2, 4000, ANG)), color=RED, lw=1.8)
polar_ax(ax2, "间距 10 cm > 半波长（4 kHz 时 4.3 cm）\n出现多个同样强的“假波束”（空间混叠）")
fig.text(0.02, -0.06, "读图：线越靠外 = 这个方向的声音保留得越多。左：低频（500 Hz）几乎不分方向，高频才聚焦；线阵前后对称（无法区分前后）。自由场计算示意。", fontsize=9.5, color="#555")
save(fig, "04_延迟求和_频率与混叠.png")

# ═════════ 5 混淆锥：线阵分不清垂直于它的方向
fig, axs = plt.subplots(1, 2, figsize=(11, 4.2))
for ax in axs:
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_xlim(-1.2, 3.4)
    ax.set_ylim(-2.0, 2.0)
    ax.add_patch(Rectangle((-1.1, -1.9), 0.25, 3.8, color="#D5DBE3"))
    ax.text(-0.97, 1.95, "前墙", ha="center", fontsize=9, color="#555")
# 左：线阵（沿垂直纸面方向）
ax = axs[0]
ax.add_patch(Circle((-0.6, -0.9), 0.12, color=NAVY))
ax.text(-0.35, -0.65, "下边框线阵\n（沿屏宽方向，垂直纸面）", ha="left", fontsize=8.5, color=NAVY)
ax.add_patch(Circle((-0.6, -0.9), 1.6, fill=False, ls="--", ec=NAVY, lw=1))
ax.text(1.15, -1.75, "虚线圆上所有方向\n对线阵都是“同一角度”", fontsize=8.5, color=NAVY)
ax.add_patch(Circle((2.6, -0.3), 0.2, color=ORANGE))
ax.text(2.6, 0.05, "发言人", ha="center", color=ORANGE, fontsize=10)
ax.add_patch(Rectangle((-0.75, -1.85), 0.3, 0.3, color=RED))
ax.text(-0.35, -1.45, "扬声器（屏下）", color=RED, fontsize=9)
ax.text(-1.1, 1.45, "侧视图：发言人和屏下扬声器都“垂直于线阵”\n对线阵来说是同一个角度 → 波束分不开", fontsize=10.5, color=NAVY, fontweight="bold")
# 右：水平环形
ax = axs[1]
ax.plot([-0.85, -0.35], [0.9, 0.9], color=ORANGE, lw=4)
ax.text(-0.6, 1.1, "模组环形（水平放）", ha="center", fontsize=8.5, color=ORANGE)
ax.annotate("", xy=(2.4, 0.4), xytext=(-0.3, 0.85), arrowprops=dict(arrowstyle="-|>", color=ORANGE, lw=1.6))
ax.add_patch(Circle((2.6, 0.35), 0.2, color=ORANGE))
ax.text(2.6, 0.7, "发言人：几乎在水平面", ha="center", color=ORANGE, fontsize=9.5)
ax.add_patch(Rectangle((-0.75, -1.85), 0.3, 0.3, color=RED))
ax.annotate("", xy=(-0.6, -1.5), xytext=(-0.6, 0.8), arrowprops=dict(arrowstyle="-|>", color=RED, lw=1.4))
ax.text(-0.2, -1.2, "扬声器：在正下方\n与水平方向差很多 → 能被压低", color=RED, fontsize=9)
ax.text(-1.1, 1.45, "水平环形看的是“方位 + 俯仰”\n人和扬声器方向不同 → 波束能分开", fontsize=10.5, color=NAVY, fontweight="bold")
save(fig, "05_线阵混淆锥_vs_环形.png")

# ═════════ 6 环形阵列：延迟求和 vs 稳健超指向 + 5 个固定波束
fig = plt.figure(figsize=(13.5, 4.5))
fig.subplots_adjust(wspace=0.45)
xyr = ring_xy(6, 0.05)
ax = fig.add_subplot(1, 3, 1, projection="polar")
for fq, c in zip([500, 1000, 2000, 4000], FREQ_COLORS):
    ax.plot(np.deg2rad(ANG), db(pattern(das(xyr, 0, fq), xyr, fq, ANG)), color=c, lw=1.8, label=f"{fq} Hz")
polar_ax(ax, "6 麦环形（半径 5 cm）\n延迟求和：小阵列低频几乎不聚焦")
ax.legend(loc="upper left", bbox_to_anchor=(-0.38, 1.02), fontsize=8)
ax = fig.add_subplot(1, 3, 2, projection="polar")
for fq, c in zip([500, 1000, 2000, 4000], FREQ_COLORS):
    ax.plot(np.deg2rad(ANG), db(pattern(superdirective(xyr, 0, fq), xyr, fq, ANG)), color=c, lw=1.8)
polar_ax(ax, "同一阵列，稳健超指向\n（白噪声增益 ≥ 0 dB）：波束明显变窄")
ax = fig.add_subplot(1, 3, 3, projection="polar")
for lk, c in zip([-60, -30, 0, 30, 60], ["#8DA9C4", "#4F7CAC", ORANGE, "#4F7CAC", "#8DA9C4"]):
    ax.plot(np.deg2rad(ANG), db(pattern(superdirective(xyr, lk, 1000), xyr, 1000, ANG)), color=c, lw=2 if lk == 0 else 1.4)
polar_ax(ax, "我们的方案：5 个预设固定波束\n（−60°…60°，1 kHz）；定位后选一个")
fig.text(0.02, -0.05, "0° = 正对房间（前方）；阵列装在墙前，后半圈（90°–270°）是墙，不用管。自由场计算示意，未含混响与麦克风误差；实际效果以房间仿真为准。", fontsize=9.5, color="#555")
save(fig, "06_环形_超指向_固定波束组.png")

# ═════════ 7 房间冲激响应：直达声、早期反射、混响
rng = np.random.default_rng(0)
fs = 16000
t = np.arange(int(0.6 * fs)) / fs
h = np.zeros_like(t)
h[int(0.005 * fs)] = 1.0
for dt, a in [(0.009, 0.75), (0.014, 0.55), (0.021, 0.5), (0.027, 0.42), (0.036, 0.35), (0.044, 0.3)]:
    h[int(dt * fs)] = a * rng.choice([-1, 1])
rt60 = 0.5
late = rng.standard_normal(len(t)) * 0.18 * np.exp(-6.91 * (t - 0.05) / rt60)
late[t < 0.05] = 0
h += late
fig, ax = plt.subplots(figsize=(9, 3.6))
ax.plot(t * 1000, h, color=NAVY, lw=0.7)
ax.axvspan(0, 7, color="#FDF0E6")
ax.axvspan(7, 50, color="#EAF2F8")
ax.axvspan(50, 600, color="#F4F6F9")
ax.text(3.5, 1.05, "直达声", ha="center", color=ORANGE, fontsize=10)
ax.text(28, 1.05, "早期反射\n（墙、桌面）", ha="center", color=NAVY, fontsize=10)
ax.text(300, 0.6, "晚期混响：很多反射叠在一起，指数衰减\nRT60 = 声能衰减 60 dB 所需时间（这里 0.5 s）", ha="center", fontsize=10)
ax.set_xscale("symlog", linthresh=50)
ax.set_xlim(0, 600)
ax.set_ylim(-1.1, 1.3)
ax.set_xlabel("时间（毫秒）")
ax.set_ylabel("幅度")
ax.set_title("房间冲激响应示意：麦克风听到的 = 直达声 + 大量反射（合成示意，非实测）", fontsize=11)
save(fig, "07_房间冲激响应.png")

# ═════════ 8 SRP-PHAT 空间谱：一个人 / 两个人
def srp_demo(srcs, snr_db=10, frames=60, nfft=512):
    xy_ = ring_xy(6, 0.05)
    freqs = np.fft.rfftfreq(nfft, 1 / fs)
    band = (freqs >= 300) & (freqs <= 4000)
    fb = freqs[band]
    grid = np.arange(-180, 180, 1)
    P = np.zeros(len(grid))
    A_grid = np.stack([steer(xy_, grid, fk) for fk in fb], 0)  # (f, 角度, 麦)
    for _ in range(frames):
        X = np.zeros((len(fb), 6), complex)
        for ang, amp in srcs:
            S = (rng.standard_normal(len(fb)) + 1j * rng.standard_normal(len(fb))) * amp
            A = np.stack([steer(xy_, ang, fk)[0] for fk in fb], 0)
            X += S[:, None] * A
        noise = (rng.standard_normal(X.shape) + 1j * rng.standard_normal(X.shape)) / np.sqrt(2)
        X += noise * 10 ** (-snr_db / 20) * np.sqrt(np.mean(np.abs(X) ** 2))
        Xp = X / np.maximum(np.abs(X), 1e-9)  # PHAT：只留相位
        Y = np.einsum("fam,fm->fa", A_grid.conj(), Xp)
        P += np.sum(np.abs(Y) ** 2, 0)
    return grid, P / P.max()


fig, axs = plt.subplots(1, 2, figsize=(11, 3.6), sharey=True)
for ax, srcs, ttl in [(axs[0], [(30, 1.0)], "一个人在 30°"), (axs[1], [(30, 1.0), (-40, 0.8)], "两个人：30° 和 −40°")]:
    g, P = srp_demo(srcs)
    ax.plot(g, P, color=NAVY, lw=1.8)
    for ang, _ in srcs:
        ax.axvline(ang, color=ORANGE, ls="--", lw=1.2)
    ax.set_title(ttl, fontsize=11)
    ax.set_xlabel("方位（°，0° = 正前方）")
    ax.set_xlim(-180, 180)
    ax.grid(alpha=0.3)
axs[0].set_ylabel("“这个方向有声音”的得分")
fig.suptitle("SRP-PHAT：把波束扫一圈，哪个方向输出最强，声音就从哪来（6 麦环形，自由场仿真，SNR 10 dB）", fontsize=11.5, y=1.03)
save(fig, "08_SRP-PHAT空间谱.png")

# ═════════ 9 STFT：波形 → 声谱图
fs9 = 16000
t9 = np.arange(int(1.6 * fs9)) / fs9
f0 = 140 + 40 * np.sin(2 * np.pi * 0.8 * t9)  # 起伏的基频，类似说话的音调
ph = 2 * np.pi * np.cumsum(f0) / fs9
voiced = sum(np.sin(k * ph) / k for k in range(1, 25))
env = np.zeros_like(t9)
for a, b in [(0.1, 0.55), (0.75, 1.3)]:
    env[(t9 > a) & (t9 < b)] = 1
env = np.convolve(env, np.hanning(800) / np.hanning(800).sum(), "same")
sig = voiced * env
burst = (t9 > 0.6) & (t9 < 0.7)  # 一段“擦音”（宽带噪声）
sig[burst] += rng.standard_normal(burst.sum()) * 0.6
sig += rng.standard_normal(len(t9)) * 0.02
fig, axs = plt.subplots(2, 1, figsize=(9, 5.2), sharex=True, gridspec_kw={"height_ratios": [1, 2]})
axs[0].plot(t9, sig, color=NAVY, lw=0.4)
axs[0].set_ylabel("幅度")
axs[0].set_title("上：波形（时间域）；下：声谱图（每 16 ms 做一次 FFT，颜色 = 该频率的能量）", fontsize=11)
nfft, hop = 512, 256
win = np.hanning(nfft)
frames = np.array([np.abs(np.fft.rfft(sig[i:i + nfft] * win)) for i in range(0, len(sig) - nfft, hop)])
S_db = 20 * np.log10(frames.T + 1e-6)
axs[1].imshow(S_db, origin="lower", aspect="auto", cmap="magma", vmin=S_db.max() - 70, vmax=S_db.max(),
              extent=[0, len(sig) / fs9, 0, fs9 / 2])
axs[1].set_ylim(0, 5000)
axs[1].set_ylabel("频率（Hz）")
axs[1].set_xlabel("时间（s）")
axs[1].annotate("谐波：基频的整数倍\n（元音）", xy=(0.3, 700), xytext=(0.32, 3300), color="white", fontsize=9.5,
                arrowprops=dict(arrowstyle="->", color="white"))
axs[1].annotate("宽带噪声\n（类似辅音 s）", xy=(0.65, 2500), xytext=(0.9, 4000), color="white", fontsize=9.5,
                arrowprops=dict(arrowstyle="->", color="white"))
fig.text(0.01, -0.02, "合成示意信号。STFT 参数与项目代码一致：16 kHz 采样、512 点 FFT（32 ms 一帧）、帧移 256 点（16 ms），频点间隔 31.25 Hz。", fontsize=9, color="#555")
save(fig, "09_STFT声谱图.png")

# ═════════ 10 自适应波束：MVDR 在干扰方向打零点
fig = plt.figure(figsize=(11, 4.4))
fig.subplots_adjust(wspace=0.4)
xyr = ring_xy(6, 0.05)
for i, fq in enumerate([1000, 2000]):
    ax = fig.add_subplot(1, 2, i + 1, projection="polar")
    w_das = das(xyr, 0, fq)
    ai = steer(xyr, 60, fq)[0]
    R = 100 * np.outer(ai, ai.conj()) + np.eye(6)  # 60° 处一个强干扰 + 麦克风自噪声
    a0 = steer(xyr, 0, fq)[0]
    ri = np.linalg.solve(R, a0)
    w_mv = ri / (a0.conj() @ ri)
    ax.plot(np.deg2rad(ANG), db(pattern(w_das, xyr, fq, ANG)), color=GRAY, lw=1.6, label="延迟求和")
    ax.plot(np.deg2rad(ANG), db(pattern(w_mv, xyr, fq, ANG)), color=ORANGE, lw=2, label="MVDR")
    ax.plot([np.deg2rad(60)] * 2, [-30, 0], color=RED, ls="--", lw=1.2)
    polar_ax(ax, f"{fq} Hz：目标 0°，干扰在 60°（红虚线）")
    if i == 0:
        ax.legend(loc="upper left", bbox_to_anchor=(-0.35, 1.05), fontsize=9)
fig.text(0.02, -0.04, "6 麦环形 r = 5 cm，自由场计算。MVDR 已知干扰在哪（噪声协方差估计准确），在 60° 方向压到很低；延迟求和做不到。估计不准时零点会偏、甚至把目标压掉（自消）。", fontsize=9.5, color="#555")
save(fig, "10_MVDR打零点.png")

# ═════════ 11 跟踪：圆周卡尔曼（项目代码 ssl_baseline/tracker.py）
import sys
sys.path.insert(0, os.path.join(ROOT, "code", "ssl_baseline"))
from ssl_baseline.tracker import CircularKalman, TrackerConfig  # noqa: E402

dt = 0.1
tt = np.arange(0, 12, dt)
true_az = np.where(tt < 4, -30 + 0 * tt, np.where(tt < 9, -30 + (tt - 4) * 12, 30.0))  # 静止 → 边走边说 → 静止
speaking = ~((tt > 6.0) & (tt < 7.0))  # 6–7 s 停顿
meas = true_az + rng.normal(0, 6, len(tt))
outl = rng.random(len(tt)) < 0.12
meas[outl] = rng.uniform(-90, 90, outl.sum())  # 混响假峰 / 噪声
trk = CircularKalman(TrackerConfig(dt=dt))
est = []
for k in range(len(tt)):
    trk.predict()
    if speaking[k]:
        trk.update(meas[k])
    a = trk.az
    est.append(np.nan if a is None else (a + 180) % 360 - 180)
fig, ax = plt.subplots(figsize=(9.5, 3.8))
ax.axvspan(6.0, 7.0, color="#F4F6F9")
ax.text(6.5, 75, "停顿\n（不更新，只预测）", ha="center", fontsize=9, color="#555")
ax.plot(tt, true_az, color="#999", lw=6, alpha=0.35, label="真实方位")
m = speaking & ~outl
ax.plot(tt[m], meas[m], ".", color=NAVY, ms=5, label="每 0.1 s 的测向结果")
m2 = speaking & outl
ax.plot(tt[m2], meas[m2], "x", color=RED, ms=6, label="离群值（假峰）：偏得远的被门控拒绝")
ax.plot(tt, est, color=ORANGE, lw=2.2, label="跟踪器输出")
ax.set_xlabel("时间（s）")
ax.set_ylabel("方位（°）")
ax.set_ylim(-95, 95)
ax.legend(loc="lower right", fontsize=8.5, ncol=2)
ax.set_title("圆周卡尔曼跟踪：平滑抖动、拒绝离群值、停顿时保持（项目代码 tracker.py，合成观测）", fontsize=11)
ax.grid(alpha=0.3)
save(fig, "11_卡尔曼跟踪.png")
