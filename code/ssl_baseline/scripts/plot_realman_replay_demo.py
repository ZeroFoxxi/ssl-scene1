# -*- coding: utf-8 -*-
"""实录回放 demo 的图与视频（读取 run_realman_replay_demo.py 的输出）。

1. 每个场景一段示例会议：真实方位（灰）与摄像头朝向（蓝），上下两栏为传统方法与小网络，点为每次测向判决（绿：置信度 ≥ 门限，红：低于门限不转）；
2. 汇总图：各方法的对准比例（静止 / 走动）与每分钟误转；
3. --video SCENE：该场景示例会议的动画（按比例的俯视图：阵列、数据集标注的声源真实位置、摄像头朝向；下方时间轴），配参考麦克风的原始录音。
   真实位置（方位 + 距离）取自 RealMAN 的 test_*_source_location.csv，第一次运行时存到 out/demo/replay_<场景>_positions.json，之后不再需要数据集。
运行：python scripts/plot_realman_replay_demo.py                         （1、2）
      python scripts/plot_realman_replay_demo.py --video LivingRoom2     （3）
输出：out/demo/fig_replay_<场景>.png、out/demo/fig_replay_summary.png、out/demo/replay_<场景>.mp4
"""
import argparse, csv, json, os, subprocess, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out", "demo")
NAVY, GRAY, GREEN, RED, LIGHT = "#134074", "#9AA3AD", "#2E8B57", "#C0392B", "#C9CED6"
TRAD, NN, TH = "GEVD-MUSIC", "小网络（+实录微调）|置信≥0.7", 0.7
LABEL = {"SRP-PHAT": "SRP-PHAT", "GEVD-MUSIC": "GEVD-MUSIC", "小网络（仿真训练）": "小网络\n仿真训练",
         "小网络（仿真训练）|置信≥0.7": "小网络\n仿真训练\n+置信度", "小网络（+实录微调）": "小网络\n实录微调",
         "小网络（+实录微调）|置信≥0.7": "小网络\n实录微调\n+置信度",
         "小网络（+实录微调+纯噪声）|置信≥0.53": "小网络\n+纯噪声训练\n+置信度",
         "小网络（+实录微调+有人判断）|置信≥0.7": "小网络\n+有人判断\n+置信度"}


def setup_font():
    names = {f.name for f in font_manager.fontManager.ttflist}
    for fnt in ["Microsoft YaHei", "Noto Sans CJK SC", "WenQuanYi Zen Hei", "SimHei"]:
        if fnt in names:
            plt.rcParams["font.sans-serif"] = [fnt]; break
    plt.rcParams["axes.unicode_minus"] = False
    import logging; logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)


w180 = lambda a: (np.asarray(a, float) + 180) % 360 - 180


def truth_lines(ax, turns):
    for t in turns:
        if t["kind"] == "moving":
            tt = t["start"] + np.arange(len(t["traj"])) * 0.1; keep = tt <= t["end"]
            ax.plot(tt[keep], np.array(t["traj"])[keep], color=GRAY, lw=6, alpha=0.45, solid_capstyle="butt")
        else:
            ax.plot([t["start"], t["end"]], [t["traj"][0]] * 2, color=GRAY, lw=6, alpha=0.45, solid_capstyle="butt")


def fig_example(ex, path):
    fig, axs = plt.subplots(2, 1, figsize=(12, 5.6), sharex=True, dpi=150)
    for ax, m, name in [(axs[0], TRAD, "传统方法（GEVD-MUSIC）"), (axs[1], NN, "小网络（实录微调）+ 置信度门限 0.7")]:
        truth_lines(ax, ex["turns"])
        tb = (np.arange(len(ex["pans"][m])) + 1) * 0.1
        ax.plot(tb, w180(ex["pans"][m]), color=NAVY, lw=1.6)
        for t, a, c in ex["decisions"][m]:
            ok = not (c == c) or c >= TH or m == TRAD
            ax.scatter(t, w180(a), s=12, color=GREEN if ok else RED, zorder=5, lw=0)
        ax.set_ylim(-90, 90); ax.set_yticks([-90, -45, 0, 45, 90]); ax.grid(color="#E3E8EF", lw=0.7)
        ax.set_ylabel("方位（°）"); ax.spines[["top", "right"]].set_visible(False)
        ax.set_title(name, loc="left", fontsize=10.5, fontweight="bold", color=NAVY)
    axs[1].set_xlabel("时间（s）"); axs[1].set_xlim(0, 60)
    h = [plt.Line2D([], [], color=GRAY, lw=6, alpha=0.45), plt.Line2D([], [], color=NAVY, lw=1.6),
         plt.Line2D([], [], marker="o", ls="", color=GREEN, ms=4), plt.Line2D([], [], marker="o", ls="", color=RED, ms=4)]
    axs[0].legend(h, ["说话人真实方位", "摄像头朝向", "测向判决", "置信度低，不转"], ncol=4, fontsize=8, frameon=False, loc="upper right")
    fig.suptitle(f"实录回放：RealMAN {ex['scene']}（60 s 连续会议，真实录音）", fontsize=11, x=0.01, ha="left")
    fig.tight_layout(); fig.savefig(path); plt.close(fig)


def fig_summary(summ, path):
    ms = [m for m in LABEL if m in summ]
    fig, axs = plt.subplots(1, 2, figsize=(13, 4.2), dpi=150, gridspec_kw={"width_ratios": [1.5, 1.15]})
    x = np.arange(len(ms)); w = 0.27
    for k, (key, lb, c) in enumerate([("framed_static", "静止说话人 ≤10°", NAVY), ("framed_moving", "走动说话人 ≤10°", "#5B7FA6"),
                                      ("framed20_moving", "走动说话人 ≤20°", LIGHT)]):
        v = [summ[m][key] * 100 for m in ms]
        b = axs[0].bar(x + (k - 1) * w, v, w * 0.92, color=c, label=lb)
        for bb, vv in zip(b, v):
            axs[0].text(bb.get_x() + bb.get_width() / 2, vv + 1, f"{vv:.0f}", ha="center", fontsize=7.5)
    axs[0].set_xticks(x); axs[0].set_xticklabels([LABEL[m] for m in ms], fontsize=8); axs[0].set_ylim(0, 105)
    axs[0].set_ylabel("发言时间中画面对准的比例（%）"); axs[0].legend(fontsize=8, frameon=False, ncol=3, loc="upper left")
    v = [summ[m]["wrong_per_min"] for m in ms]
    b = axs[1].bar(x, v, 0.6, color=[LIGHT if "小网络" not in m else NAVY for m in ms])
    for bb, vv in zip(b, v):
        axs[1].text(bb.get_x() + bb.get_width() / 2, vv + 0.05, f"{vv:.1f}", ha="center", fontsize=8)
    axs[1].set_xticks(x); axs[1].set_xticklabels([LABEL[m].replace("-", "-\n", 1) if "小网络" not in m else LABEL[m] for m in ms], fontsize=7.5); axs[1].set_ylabel("每分钟误转次数")
    for ax in axs:
        ax.spines[["top", "right"]].set_visible(False); ax.grid(axis="y", color="#E3E8EF", lw=0.7); ax.set_axisbelow(True)
    fig.tight_layout(); fig.savefig(path); plt.close(fig)


def positions(ex):
    """这段会议每一句话的真实位置：[[方位（°，与 traj 同一坐标）, 距离（m）], ...]，走动的每 0.1 s 一个。"""
    f = os.path.join(OUT, f"replay_{ex['scene']}_positions.json")
    if not os.path.exists(f):
        lab = {}
        for kind in ("static", "moving"):
            with open(os.path.join(ROOT, "work", "realman", f"test_{kind}_source_location.csv")) as fh:
                lab.update({os.path.basename(r["filename"]): r["distance"] for r in csv.DictReader(fh)})
        pos = []
        for tr in ex["turns"]:
            d = [float(v) for v in lab[tr["name"]].split(",")]
            if len(d) != len(tr["traj"]):
                sys.exit(f"{tr['name']}：距离 {len(d)} 个、方位 {len(tr['traj'])} 个，对不上")
            pos.append([[round(float(a), 2), round(v, 3)] for a, v in zip(tr["traj"], d)])
        json.dump(pos, open(f, "w"))
    return json.load(open(f))


def video(ex, wav, path, fps=10, stills=()):
    from matplotlib.animation import FFMpegWriter
    ORANGE, TEAL, R = "#D9822B", "#2A9D8F", 3.0
    COL = {TRAD: ORANGE, NN: NAVY}
    pos = positions(ex); tb = (np.arange(len(ex["pans"][NN])) + 1) * 0.1
    pans = {m: w180(ex["pans"][m]) for m in (TRAD, NN)}
    xy = lambda a, d: (d * np.sin(np.deg2rad(a)), d * np.cos(np.deg2rad(a)))
    spots, name = [], []                                                         # 静止位置：10 cm 以内算同一处
    for tr, ps in zip(ex["turns"], pos):
        if tr["kind"] == "moving":
            name.append("走动"); continue
        k = next((i for i, q in enumerate(spots) if np.hypot(*(np.subtract(xy(*ps[0]), xy(*q)))) < 0.1), None)
        if k is None:
            spots.append(ps[0]); k = len(spots) - 1
        name.append(f"位置 {k + 1}")

    def now(t):
        for n in reversed(range(len(pos))):
            tr = ex["turns"][n]
            if tr["start"] <= t < tr["end"]:
                return n, pos[n][int(np.clip((t - tr["start"]) / 0.1, 0, len(pos[n]) - 1))]
        return None, None

    fig = plt.figure(figsize=(12.8, 7.2), dpi=100)
    fig.text(0.02, 0.955, "会议中屏声源定位：真实房间录音回放", fontsize=16, fontweight="bold", color=NAVY)
    fig.text(0.02, 0.922, "俯视图，按实际距离画。圆圈 1–5：声源的真实位置；虚线：走动路线；绿点：正在说话；扇形：摄像头朝向（±10°）", fontsize=10.5, color="#555")
    clock = fig.text(0.60, 0.95, "", fontsize=16, fontweight="bold"); who = fig.text(0.68, 0.953, "", fontsize=12, color=TEAL, fontweight="bold")
    arts = {}
    for x0, m, title in [(0.015, TRAD, "传统方法 GEVD-MUSIC"), (0.51, NN, "我们的小网络（单人版，0.28 M）")]:
        ax = fig.add_axes([x0, 0.36, 0.475, 0.50]); ax.set_aspect("equal"); ax.axis("off")
        ax.set_xlim(-3.45, 3.45); ax.set_ylim(-0.45, 3.4)
        th = np.linspace(-90, 90, 121)
        for d in (1, 2, 3):
            ax.plot(*xy(th, d), color="#DDE3EA", lw=0.9, zorder=1); ax.text(d, -0.2, f"{d} m", fontsize=8, color="#888", ha="center")
        for a in (-60, -30, 0, 30, 60):
            ax.plot(*zip((0, 0), xy(a, R)), color="#EEF1F5", lw=0.8, zorder=1)
            ax.text(*xy(a, R + 0.24), f"{a}°", fontsize=8, color="#888", ha="center", va="center")
        ax.plot([-0.14, 0.14], [0, 0], color="#222", lw=5, solid_capstyle="butt", zorder=5)
        ax.text(0, -0.2, "6 麦 + 摄像头", fontsize=8, color="#222", ha="center")
        for tr, ps in zip(ex["turns"], pos):
            if tr["kind"] == "moving":
                ax.plot(*np.array([xy(*p) for p in ps]).T, color=GRAY, lw=1.2, ls=":", zorder=2)
        for k, q in enumerate(spots):
            ax.scatter(*xy(*q), s=90, facecolor="white", edgecolor=GRAY, lw=1.4, zorder=3)
            ax.text(xy(*q)[0] + 0.2, xy(*q)[1], str(k + 1), fontsize=9.5, color="#666", va="center", zorder=3)
        fig.text(x0 + 0.02, 0.865, title, fontsize=12.5, fontweight="bold", color=COL[m])
        arts[m] = {"fan": ax.fill([0, 0, 0], [0, 0, 0], color=COL[m], alpha=0.18, zorder=2, lw=0)[0], "cam": ax.plot([], [], color=COL[m], lw=2.6, zorder=4)[0],
                   "ring": ax.scatter([], [], s=420, facecolor="none", edgecolor=TEAL, lw=1.6, zorder=6), "spk": ax.scatter([], [], s=130, color=TEAL, zorder=7),
                   "txt": fig.text(x0 + 0.455, 0.865, "", ha="right", fontsize=12.5, fontweight="bold")}
    axt = fig.add_axes([0.055, 0.135, 0.93, 0.19])
    truth_lines(axt, ex["turns"])
    for m, z in ((TRAD, 2), (NN, 3)):
        axt.plot(tb, pans[m], color=COL[m], lw=1.6, zorder=z)
    axt.set_xlim(0, 60); axt.set_ylim(-75, 90); axt.set_yticks([-60, -30, 0, 30, 60]); axt.tick_params(labelsize=8.5); axt.grid(color="#EEF1F5", lw=0.7)
    axt.set_ylabel("方位（°）", fontsize=9); axt.spines[["top", "right"]].set_visible(False)
    axt.legend([plt.Line2D([], [], color=GRAY, lw=6, alpha=0.45), plt.Line2D([], [], color=ORANGE, lw=1.8), plt.Line2D([], [], color=NAVY, lw=1.8)],
               ["声源真实方位", "摄像头朝向：GEVD-MUSIC", "摄像头朝向：小网络"], ncol=3, fontsize=9, frameon=False, loc="upper left", bbox_to_anchor=(0, 1.2))
    axt.text(0.5, -0.27, "时间（s）", transform=axt.transAxes, ha="center", fontsize=9)
    cur = axt.axvline(0, color=RED, lw=1.2, zorder=5)
    fig.text(0.02, 0.052, f"录音：公开数据集 RealMAN（{ex['scene']}），真实房间里用音箱播放人声，位置由鱼眼摄像头标注；这一段是同一位说话人的声音，在不同位置拼成 60 s。摄像头转动为模拟。", fontsize=9, color="#555")
    fig.text(0.02, 0.02, "50 段平均：误转每分钟 2.3 次（GEVD-MUSIC 6.1 次）；换位置后 2 s 内对准 84%（GEVD-MUSIC 82%）。", fontsize=9.5, color=NAVY, fontweight="bold")

    def upd(t):
        b = min(len(tb) - 1, int(round(t / 0.1)) - 1); n, p = now(t)
        clock.set_text(f"{t:.1f} s")
        who.set_text("没有人说话" if n is None else f"正在说话：{name[n]}（方位 {p[0]:.0f}°，距离 {p[1]:.1f} m）"); who.set_color("#888" if n is None else TEAL)
        for m in (TRAD, NN):
            a = pans[m][b]; A = arts[m]
            A["cam"].set_data(*zip((0, 0), xy(a, R))); A["fan"].set_xy([(0, 0)] + [xy(v, R) for v in np.linspace(a - 10, a + 10, 9)])
            off = np.empty((0, 2)) if n is None else [xy(*p)]
            A["spk"].set_offsets(off); A["ring"].set_offsets(off)
            e = None if n is None else abs(float(w180(a - p[0])))
            A["txt"].set_text("" if e is None else f"差 {e:.0f}°" + ("，已对准" if e <= 10 else "，没对准")); A["txt"].set_color(GREEN if e is not None and e <= 10 else RED)
        cur.set_xdata([t, t])

    if stills:
        for t in stills:
            upd(t); fig.savefig(path.replace(".mp4", f"_{t:.1f}s.png"))
        plt.close(fig); return
    tmp = path.replace(".mp4", "_noaudio.mp4")
    wr = FFMpegWriter(fps=fps, codec="libx264", extra_args=["-crf", "20", "-pix_fmt", "yuv420p"])
    with wr.saving(fig, tmp, dpi=100):
        for i in range(int(60 * fps)):
            upd((i + 1) / fps); wr.grab_frame()
    plt.close(fig)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp, "-i", wav, "-c:v", "copy", "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", "-shortest", path], check=True)
    os.remove(tmp)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=os.path.join(ROOT, "out", "realman_replay_test.json"))
    ap.add_argument("--video", default=None, help="生成该场景示例会议的视频")
    ap.add_argument("--stills", default="", help="只出这些时刻（s，空格分开）的画面，用来检查版式")
    ap.add_argument("--out", default=None, help="视频文件名，默认 out/demo/replay_<场景>.mp4")
    a = ap.parse_args()
    setup_font(); os.makedirs(OUT, exist_ok=True)
    d = json.load(open(a.data, encoding="utf-8"))
    if not a.video:
        for ex in d["examples"]:
            fig_example(ex, os.path.join(OUT, f"fig_replay_{ex['scene']}.png"))
        fig_summary(d["summary"], os.path.join(OUT, "fig_replay_summary.png"))
    else:
        ex = next(e for e in d["examples"] if e["scene"] == a.video)
        wav = os.path.join(OUT, f"replay_{d['config']['split']}_{ex['scene']}_{ex['k']}.wav")
        video(ex, wav, a.out or os.path.join(OUT, f"replay_{ex['scene']}.mp4"), stills=[float(v) for v in a.stills.split()])
    print("完成：", OUT)


if __name__ == "__main__":
    main()
