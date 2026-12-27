# -*- coding: utf-8 -*-
"""实录回放 demo 的图与视频（读取 run_realman_replay_demo.py 的输出）。

1. 每个场景一段示例会议：真实方位（灰）与摄像头朝向（蓝），上下两栏为传统方法与小网络，点为每次测向判决（绿：置信度 ≥ 门限，红：低于门限不转）；
2. 汇总图：各方法的对准比例（静止 / 走动）与每分钟误转；
3. --video SCENE：该场景示例会议的动画（按比例的俯视图：阵列、数据集标注的声源真实位置、摄像头朝向；解说字幕、转错次数、每一刻是否对准），配参考麦克风的原始录音。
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


# 解说字幕：时刻（s）与内容；数字由 clip_stats() 核对（各段首次对准用时、对准比例）
CAPTIONS = {"LivingRoom2": [
    (0.0, "圆圈是 5 个说话位置，扇形是摄像头朝向：扇形罩住绿色圆点，就是对准了"),
    (1.0, "位置 1 有人声：两种方法都先偏了十几度"),
    (5.5, "位置 1：重新测了一次，两种方法都对准了"),
    (9.7, "换到位置 2：两种方法都约 0.5 秒对准"),
    (18.0, "边走边说：小网络约 1 秒跟上，传统方法约 2 秒"),
    (21.6, "继续边走边说：两种方法大部分时间都跟得上"),
    (29.0, "回到位置 1：两种方法都在 1 秒内对准"),
    (37.3, "又走了一小段：这次传统方法跟得更好"),
    (40.0, "换到最右边的位置 3：传统方法先转到了反方向，小网络直接转过去"),
    (48.6, "换到左边的位置 4：两种方法都约 1 秒对准"),
    (56.3, "换到位置 5：传统方法又先转错方向，小网络直接对准")]}


def wrong_turns(ex, m):
    """转错的时刻：转向目标与当时声源相差 >15°；没有人声时与 1 s 内刚结束的那一段比较（与 run_realman_replay_demo.py 相同）。"""
    out = []
    for t, a in ex["cmds"][m]:
        c = [tr for tr in ex["turns"] if tr["start"] <= t < tr["end"]] or [tr for tr in ex["turns"] if 0 <= t - tr["end"] <= 1.0][-1:]
        if c:
            tr = c[-1]; q = tr["traj"][int(np.clip((t - tr["start"]) / 0.1, 0, len(tr["traj"]) - 1))]
            if abs(float(w180(a - q))) > 15:
                out.append(t)
    return out


def _draw(a):
    """画一段帧（多进程用）：a = (ex, 文件, 帧时刻列表, 是否单帧图)。t < 0 为片头，t > 60 为片尾。"""
    from matplotlib.animation import FFMpegWriter
    ex, path, ts, still = a
    setup_font()
    ORANGE, TEAL, R, BG = "#D9822B", "#1E8C7E", 3.15, "#EAF2F8"
    COL, NAME = {TRAD: ORANGE, NN: NAVY}, {TRAD: "传统方法", NN: "小网络"}
    pos = positions(ex); pans = {m: w180(ex["pans"][m]) for m in (TRAD, NN)}; bad = {m: wrong_turns(ex, m) for m in (TRAD, NN)}
    xy = lambda a, d: (d * np.sin(np.deg2rad(a)), d * np.cos(np.deg2rad(a)))
    spots, idx = [], []                                                          # 静止位置：10 cm 以内算同一处
    for tr, ps in zip(ex["turns"], pos):
        k = None
        if tr["kind"] != "moving":
            k = next((i for i, q in enumerate(spots) if np.hypot(*(np.subtract(xy(*ps[0]), xy(*q)))) < 0.1), None)
            if k is None:
                spots.append(ps[0]); k = len(spots) - 1
        idx.append(k)

    def now(t):
        for n in reversed(range(len(pos))):
            tr = ex["turns"][n]
            if tr["start"] <= t < tr["end"]:
                i = int(np.clip((t - tr["start"]) / 0.1, 0, len(pos[n]) - 1)); return n, i, pos[n][i]
        return None, 0, None

    err = {m: [None if now((b + 1) * 0.1)[0] is None else abs(float(w180(pans[m][b] - now((b + 1) * 0.1)[2][0]))) for b in range(600)] for m in (TRAD, NN)}
    fig = plt.figure(figsize=(12.8, 7.2), dpi=150)
    fig.text(0.02, 0.943, "会议中屏声源定位：谁在说话，摄像头就转向谁", fontsize=19, fontweight="bold", color=NAVY)
    clock = fig.text(0.98, 0.943, "", fontsize=19, fontweight="bold", ha="right")
    bar = fig.add_axes([0.02, 0.855, 0.96, 0.065]); bar.axis("off"); bar.add_patch(plt.Rectangle((0, 0), 1, 1, color=BG)); bar.set_xlim(0, 1); bar.set_ylim(0, 1)
    cap = bar.text(0.5, 0.46, "", fontsize=16.5, fontweight="bold", ha="center", va="center", color="#1F2A37")
    arts = {}
    for x0, m in [(0.02, TRAD), (0.505, NN)]:
        ax = fig.add_axes([x0, 0.255, 0.475, 0.58]); ax.set_xticks([]); ax.set_yticks([])
        ax.set_xlim(-3.62, 3.62); ax.set_ylim(-0.62, 4.35)
        A = arts[m] = {"ax": ax}
        th = np.linspace(-90, 90, 121)
        for d in (1, 2, 3):
            ax.plot(*xy(th, d), color="#DDE3EA", lw=1.1, zorder=1); ax.text(d, -0.27, f"{d} 米", fontsize=10, color="#777", ha="center")
        ax.plot([-0.24, 0.24], [0, 0], color="#222", lw=8, solid_capstyle="butt", zorder=5)
        ax.text(-0.42, -0.27, "摄像头 + 6 个麦克风", fontsize=11, color="#222", ha="right")
        ax.text(-3.5, 4.0, NAME[m] + ("（GEVD-MUSIC）" if m == TRAD else "（我们训练的）"), fontsize=16, fontweight="bold", color=COL[m], va="center")
        for k, q in enumerate(spots):
            ax.scatter(*xy(*q), s=330, facecolor="white", edgecolor="#8A94A0", lw=1.6, zorder=3)
            ax.text(*xy(*q), str(k + 1), fontsize=12, color="#555", ha="center", va="center_baseline", zorder=3.5)
        A["fan"] = ax.fill([0, 0, 0], [0, 0, 0], color=COL[m], alpha=0.30, zorder=2, lw=0)[0]
        A["trail"] = ax.plot([], [], color=TEAL, lw=2.2, ls=":", zorder=4)[0]
        A["ring"] = ax.scatter([], [], s=1000, facecolor="none", edgecolor=TEAL, lw=2.2, zorder=6); A["spk"] = ax.scatter([], [], s=430, color=TEAL, zorder=7)
        A["num"] = ax.text(0, 0, "", fontsize=13, fontweight="bold", color="white", ha="center", va="center_baseline", zorder=8)
        A["stat"] = ax.text(3.5, 4.0, "", fontsize=18, fontweight="bold", ha="right", va="center")
        A["cnt"] = ax.text(3.5, 3.52, "", fontsize=13.5, fontweight="bold", ha="right", va="center")
    axt = fig.add_axes([0.105, 0.125, 0.865, 0.095]); axt.set_xlim(0, 60); axt.set_ylim(0, 2); axt.set_yticks([1.5, 0.5]); axt.set_yticklabels(["传统方法", "小网络"], fontsize=12.5, fontweight="bold")
    for lb, m, y in zip(axt.get_yticklabels(), (TRAD, NN), (1.12, 0.12)):
        lb.set_color(COL[m])
        col = ["#E3E7EC" if e is None else GREEN if e <= 10 else RED for e in err[m]]
        s = 0
        for b in range(1, 601):
            if b == 600 or col[b] != col[s]:
                axt.broken_barh([(s * 0.1, (b - s) * 0.1)], (y, 0.76), color=col[s], lw=0); s = b
    axt.set_xticks(range(0, 61, 10)); axt.set_xticklabels([f"{v} 秒" for v in range(0, 61, 10)], fontsize=10.5); axt.tick_params(length=0)
    for sp in axt.spines.values(): sp.set_visible(False)
    cur = axt.axvline(0, color="#111", lw=2.6, zorder=5)
    fig.text(0.02, 0.058, "绿：对准（差 10° 以内）　红：没对准　灰：没有人声　　转错：转向的目标与声音差 15° 以上", fontsize=11, color="#444")
    fig.text(0.02, 0.022, f"录音来自公开数据集 RealMAN（{ex['scene']}）：真实房间，用音箱在标注好的位置播放人声，由同一位说话人的录音拼成 60 秒。摄像头转动为模拟。小网络为单人版。", fontsize=9.5, color="#666")
    caps = CAPTIONS.get(ex["scene"], [(0.0, "")])

    def upd(t):
        end = t > 60; t = min(max(t, 0.0), 60.0); b = min(599, max(0, int(round(t / 0.1)) - 1)); n, i, p = now(t if not end else -1)
        clock.set_text(f"{t:.1f} 秒")
        cap.set_text("50 段平均，每分钟转错：传统方法 6.1 次，小网络 2.3 次" if end else [c for s, c in caps if s <= t + 1e-6][-1])
        for m in (TRAD, NN):
            A = arts[m]; a = pans[m][b]
            A["fan"].set_xy([(0, 0)] + [xy(v, R) for v in np.linspace(a - 10, a + 10, 11)])
            off = np.empty((0, 2)) if n is None else [xy(*p)]
            A["spk"].set_offsets(off); A["ring"].set_offsets(off)
            A["num"].set_text("" if n is None else "走" if idx[n] is None else str(idx[n] + 1)); A["num"].set_position((0, 0) if n is None else xy(*p))
            A["trail"].set_data(*(([], []) if n is None or idx[n] is not None else np.array([xy(*q) for q in pos[n][:i + 1]]).T))
            e = None if n is None else abs(float(w180(a - p[0]))); c = "#9AA3AD" if e is None else GREEN if e <= 10 else RED
            A["stat"].set_text("" if e is None else "对准了" if e <= 10 else f"没对准，差 {e:.0f}°"); A["stat"].set_color(c)
            k = sum(v <= t + 1e-6 for v in bad[m]); A["cnt"].set_text(f"已转错 {k} 次"); A["cnt"].set_color(RED if k else "#777")
            for sp in A["ax"].spines.values(): sp.set_edgecolor(c); sp.set_linewidth(3.2)
        cur.set_xdata([t, t])

    if still:
        for t in ts:
            upd(t); fig.savefig(path.replace(".mp4", f"_{t:.1f}s.png"))
    else:
        wr = FFMpegWriter(fps=10, codec="libx264", extra_args=["-crf", "19", "-preset", "veryfast", "-pix_fmt", "yuv420p"])
        with wr.saving(fig, path, dpi=150):
            for t in ts:
                upd(t); wr.grab_frame()
    plt.close(fig)


def video(ex, wav, path, stills=(), intro=4, outro=4):
    """1920 × 1080；片头停 intro 秒说明怎么看，片尾停 outro 秒给 50 段平均。"""
    import multiprocessing as mp
    positions(ex)
    if stills:
        return _draw((ex, path, list(stills), True))
    ts = [0.0] * (intro * 10) + [(i + 1) / 10 for i in range(600)] + [61.0] * (outro * 10)
    n = min(4, os.cpu_count() or 1); cut = np.array_split(ts, n); part = [path.replace(".mp4", f"_p{k}.mp4") for k in range(n)]
    with mp.Pool(n) as pool:
        pool.map(_draw, [(ex, f, [float(v) for v in c], False) for f, c in zip(part, cut)])
    lst = path.replace(".mp4", "_list.txt")
    with open(lst, "w") as fh:
        fh.writelines(f"file '{os.path.abspath(f)}'\n" for f in part)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-i", wav, "-filter_complex", f"[1:a]adelay={intro * 1000}:all=1,apad[a]", "-map", "0:v", "-map", "[a]",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", "-t", str(60 + intro + outro), path], check=True)
    for f in part + [lst]:
        os.remove(f)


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
