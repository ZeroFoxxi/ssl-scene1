# -*- coding: utf-8 -*-
"""耳机演示视频（大字版）：左"只用声音"、右"声音 + 摄像头"，按真实位置画俯视图，每段配一句解说。

测向结果全部取自服务器贴回的数据表；场景和声音用同一种子重新合成，并先与数据表、声音电平核对，不一致就停止。
用法：python scripts/make_scene60_demo_video.py --rows 表格.csv --audio-rms "0.07471,0.07677" --out 视频.mp4 [--stills "0 9 27"]
"""
import argparse, multiprocessing as mp, os, subprocess, sys
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1"); os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rebuild_scene60_media as B

NAVY, GREEN, RED, TEAL, GRAY = "#134074", "#2E8B57", "#C0392B", "#1E8C7E", "#9AA3AD"
PANELS = [("gevd_acoustic", "只用声音", "#D9822B"), ("gevd_camera", "声音 + 摄像头看唇动", NAVY)]
INTRO, OUTRO, FPS = 5, 10, 10
# 解说字幕（轮流说话，种子 7 第 0 段）；数字见 stats()
CAPTIONS = [
    (0.0, "中间是戴耳机的人，扇形是耳机判断的方向：罩住绿色圆点就是对准了"),
    (1.0, "B 说话：两种都能对准"),
    (8.0, "换成 C：加摄像头立刻对准，只用声音晚了 1 秒"),
    (11.0, "佩戴者自己说话：不测方向"),
    (12.0, "B 说话：两种都用了约 0.8 秒对准"),
    (16.5, "换成 C：加摄像头立刻对准，只用声音晚了约 0.8 秒"),
    (18.25, "佩戴者自己说话：不测方向"),
    (20.0, "B 说话：两种都用了约 0.5 秒对准"),
    (24.0, "换成 A：只用声音中途转错了一秒多，加摄像头基本一直对准"),
    (29.0, "佩戴者自己说话：不测方向"),
    (31.0, "C 说话，佩戴者同时在转头：加摄像头先对准，之后两种都有转错"),
    (36.0, "换成 A：加摄像头更稳"),
    (41.0, "换成 B：两种都很快对准，中间各错了一小段"),
    (46.0, "佩戴者自己说话：不测方向"),
    (48.0, "C 说话：这一段两种都不好，1 秒以后才对准"),
    (52.0, "换成 A：两种都马上对准"),
    (55.0, "换成 C：加摄像头全程对准")]
ENDS = ["40 段平均，对准的时间：只用声音 70%，加摄像头 87%", "换成小网络：67% 和 76%，还不如传统方法，下一步缩短 0.5 秒的等待"]
w180 = lambda a: (np.asarray(a, float) + 180) % 360 - 180


def setup_font():
    have = {f.name for f in font_manager.fontManager.ttflist}
    plt.rcParams["font.sans-serif"] = [f for f in ("Microsoft YaHei", "Noto Sans CJK SC", "WenQuanYi Zen Hei", "SimHei") if f in have] + ["DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False


def load(path):
    R, _ = B.read_rows(path)
    num = lambda s: None if s == "" else float(s)
    return R, [{"t": float(r["t"]), "self": r["self"] == "1", "truth": num(r["truth"]), **{k: num(r[k]) for k, _, _ in PANELS}} for r in R]


def err(r, k):
    """None：没有对面的人说话；180：还没给出方向。"""
    return None if r["self"] or r["truth"] is None else 180.0 if r[k] is None else abs(float(w180(r[k] - r["truth"])))


def draw(a):
    from matplotlib.animation import FFMpegWriter
    V, geo, path, ts, still = a
    setup_font()
    xy = lambda az, d: (-d * np.sin(np.deg2rad(az)), d * np.cos(np.deg2rad(az)))          # 左正
    fig = plt.figure(figsize=(12.8, 7.2), dpi=150)
    fig.text(0.02, 0.943, "HiFocus Bud：谁在说话，耳机就对准谁", fontsize=19, fontweight="bold", color=NAVY)
    clock = fig.text(0.98, 0.943, "", fontsize=19, fontweight="bold", ha="right")
    bar = fig.add_axes([0.02, 0.855, 0.96, 0.065]); bar.axis("off"); bar.add_patch(plt.Rectangle((0, 0), 1, 1, color="#EAF2F8")); bar.set_xlim(0, 1); bar.set_ylim(0, 1)
    cap = bar.text(0.5, 0.46, "", fontsize=16.5, fontweight="bold", ha="center", va="center", color="#1F2A37")
    A = {}
    for x0, (m, name, col) in zip((0.02, 0.505), PANELS):
        ax = fig.add_axes([x0, 0.255, 0.475, 0.58]); ax.set_xticks([]); ax.set_yticks([]); ax.set_xlim(-2.62, 2.62); ax.set_ylim(-0.98, 2.62)
        d = A[m] = {"ax": ax}; th = np.linspace(-180, 180, 181)
        for r in (1, 2):
            ax.plot(*xy(th, r), color="#DDE3EA", lw=1.1, zorder=1); ax.text(r * 0.985, -0.16, f"{r} 米", fontsize=10, color="#777", ha="center")
        ax.text(-2.55, 2.40, name, fontsize=16, fontweight="bold", color=col, va="center")
        d["stat"] = ax.text(2.55, 2.40, "", fontsize=17, fontweight="bold", ha="right", va="center")
        ax.text(-2.55, 1.35, "← 旁桌一直有人说话", fontsize=11, color="#777", va="center"); ax.text(2.55, -0.80, "旁桌一直有人说话 ↘", fontsize=11, color="#777", ha="right", va="center")
        d["fan"] = ax.fill([0, 0, 0], [0, 0, 0], color=col, alpha=0.30, lw=0, zorder=2)[0]
        d["nose"] = ax.fill([0, 0, 0], [0, 0, 0], color="#333", lw=0, zorder=5)[0]; ax.scatter([0], [0], s=520, color="#333", zorder=5)
        d["ears"] = ax.scatter([], [], s=75, color="#D9A441", zorder=6)
        d["me"] = ax.text(0, -0.42, "戴耳机的人", fontsize=11.5, color="#333", ha="center", va="center", fontweight="bold")
        d["ring"] = ax.scatter([], [], s=1250, facecolor="none", edgecolor=TEAL, lw=2.4, zorder=7)
        d["dots"] = [(ax.scatter([0], [0], s=560, facecolor="white", edgecolor="#8A94A0", lw=1.6, zorder=8), ax.text(0, 0, n, fontsize=14, fontweight="bold", ha="center", va="center_baseline", zorder=9)) for n in "ABC"]
    axt = fig.add_axes([0.125, 0.125, 0.845, 0.095]); axt.set_xlim(0, 60); axt.set_ylim(0, 2); axt.set_yticks([1.5, 0.5])
    axt.set_yticklabels(["只用声音", "加摄像头"], fontsize=12.5, fontweight="bold")
    for lb, (m, _, col), y in zip(axt.get_yticklabels(), PANELS, (1.12, 0.12)):
        lb.set_color(col); axt.broken_barh([(0, 60)], (y, 0.76), color="#E3E7EC", lw=0)
        for r in V:
            e = err(r, m)
            if e is not None:
                axt.broken_barh([(r["t"], 0.25)], (y, 0.76), color=GREEN if e <= 10 else RED, lw=0)
    axt.set_xticks(range(0, 61, 10)); axt.set_xticklabels([f"{v} 秒" for v in range(0, 61, 10)], fontsize=10.5); axt.tick_params(length=0)
    for sp in axt.spines.values(): sp.set_visible(False)
    cur = axt.axvline(0, color="#111", lw=2.6, zorder=5)
    fig.text(0.02, 0.058, "绿：对准（差 10° 以内）　红：没对准　灰：没人说话，或佩戴者自己在说话　　声音是左右耳麦克风收到的原始声音，戴耳机听效果更好", fontsize=11, color="#444")
    fig.text(0.02, 0.022, "仿真：人声来自公开语音库 LibriSpeech，头部用刚性球模型，两耳各 2 个麦克风；摄像头看到的人脸和唇动为模拟。两边的测向方法都是 GEVD-MUSIC。", fontsize=9.5, color="#666")

    def upd(t):
        end = t > 60; tt = min(max(t, 0.0), 59.99); i = max([-1] + [k for k, r in enumerate(V) if r["t"] <= tt + 1e-6]); r = V[i] if i >= 0 else None; g = geo[max(i, 0)]
        clock.set_text(f"{min(max(t, 0), 60):.1f} 秒")
        cap.set_text(ENDS[int(t - 61 >= OUTRO / 2)] if end else [c for s, c in CAPTIONS if s <= tt + 1e-6][-1])
        talk = None if r is None or end or r["truth"] is None or r["self"] else g["target"]
        for m, _, _ in PANELS:
            d = A[m]; yaw = g["yaw"]; o = None if r is None else r[m]
            if o is None or end or r["self"]: d["fan"].set_xy([(0, 0)] * 3)
            else: d["fan"].set_xy([(0, 0)] + [xy(v, 2.2) for v in np.linspace(yaw + o - 10, yaw + o + 10, 11)])
            d["nose"].set_xy([xy(yaw - 38, 0.13), xy(yaw, 0.30), xy(yaw + 38, 0.13)]); d["ears"].set_offsets([xy(yaw + 90, 0.17), xy(yaw - 90, 0.17)])
            for k, (dot, tx) in enumerate(d["dots"]):
                q = xy(*g["pos"][k]); on = k == talk; dot.set_offsets([q]); tx.set_position(q); dot.set_facecolor(TEAL if on else "white"); dot.set_edgecolor(TEAL if on else "#8A94A0"); tx.set_color("white" if on else "#555")
            d["ring"].set_offsets(np.empty((0, 2)) if talk is None else [xy(*g["pos"][talk])])
            e = None if r is None or end else err(r, m); c = GRAY if e is None else GREEN if e <= 10 else RED
            d["stat"].set_text("" if r is None or end else "佩戴者在说话" if r["self"] else "" if e is None else "对准了" if e <= 10 else "还没给方向" if e == 180.0 and r[m] is None else f"没对准，差 {e:.0f}°"); d["stat"].set_color(c)
            for sp in d["ax"].spines.values(): sp.set_edgecolor(c); sp.set_linewidth(3.2)
        cur.set_xdata([min(max(t, 0), 60)] * 2)

    if still:
        for t in ts: upd(t); fig.savefig(path.replace(".mp4", f"_{t:.1f}s.png"))
    else:
        wr = FFMpegWriter(fps=FPS, codec="libx264", extra_args=["-crf", "19", "-preset", "veryfast", "-pix_fmt", "yuv420p"])
        with wr.saving(fig, path, dpi=150):
            for t in ts: upd(t); wr.grab_frame()
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--rows", required=True); ap.add_argument("--audio-rms", required=True); ap.add_argument("--out", required=True); ap.add_argument("--stills", default="")
    a = ap.parse_args(); R, V = load(a.rows); sc, Y = B.scene("turns", 7, 0); bad = B.check(sc, R)
    wav = a.out.replace(".mp4", "_声音.wav"); B.N.write_audio(Y, wav)
    import wave
    w = wave.open(wav); x = np.frombuffer(w.readframes(w.getnframes()), "<i2").reshape(-1, 2) / 32767.0; rms = np.sqrt((x ** 2).mean(0)); ref = np.array([float(v) for v in a.audio_rms.split(",")])
    if bad or np.max(np.abs(rms - ref) / ref) > 1e-3: sys.exit(f"场景或声音与服务器不一致，已停止：{bad[:3]} {rms} {ref}")
    part = [p for p in sc.persons if p.role == "partner"]; geo = []
    for r in V:
        k = min(B.RC.time_frame(r["t"]), sc.T - 1); tg = int(sc.target[k])
        geo.append({"yaw": float(sc.yaw[k]), "pos": [(float(p.az_world[k]), float(p.dist)) for p in part], "target": None if tg < 0 else [p is sc.persons[tg] for p in part].index(True)})
    for m, n, _ in PANELS:
        e = [err(r, m) for r in V]; e = [v for v in e if v is not None]; print(f"{n}：这一段对准 {100 * np.mean(np.array(e) <= 10):.0f}%（{len(e)} 个时刻）")
    if a.stills: draw((V, geo, a.out, [float(v) for v in a.stills.split()], True)); os.remove(wav); return
    ts = [-1.0] * (INTRO * FPS) + [(i + 1) / FPS for i in range(60 * FPS)] + [61 + i / FPS for i in range(OUTRO * FPS)]
    n = min(4, os.cpu_count() or 1); cut = np.array_split(ts, n); part_f = [a.out.replace(".mp4", f"_p{k}.mp4") for k in range(n)]; lst = a.out.replace(".mp4", "_list.txt")
    with mp.Pool(n) as pool: pool.map(draw, [(V, geo, f, [float(v) for v in c], False) for f, c in zip(part_f, cut)])
    with open(lst, "w") as fh: fh.writelines(f"file '{os.path.abspath(f)}'\n" for f in part_f)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-i", wav, "-filter_complex", f"[1:a]adelay={INTRO * 1000}:all=1,apad[a]", "-map", "0:v", "-map", "[a]",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", "-t", str(60 + INTRO + OUTRO), a.out], check=True)
    for f in part_f + [lst, wav]: os.remove(f)
    print("视频：", a.out)


if __name__ == "__main__":
    main()
