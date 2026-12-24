# -*- coding: utf-8 -*-
"""耳机效果演示：选定的小模型放进 60 s 多人对话场景，与 GEVD-MUSIC 同场比较；可出带声音的演示视频。

同一段声音、同一套开口检测 / 唇动融合 / 锁定规则（run_scene60_pipeline.py），只把"测向"这一步从 GEVD-MUSIC 换成小模型：
  - 阵列改为两耳各 2 麦（2+2，与小网络训练时相同；原 60 s 流程用 2+1）；两种方法都用这 4 个麦；
  - 小模型在每次开口后 0.5 s 起给出方向。输入 = 开口前 0.5 s（背景，固定）+ 最近 0.5 s（目标，随时间滑动）；
    开口后正好 0.5 s 时与训练时的输入完全相同。这与 GEVD-MUSIC 用的信息一致（背景 = 开口前，目标 = 开口后最近至多 1 s），
    声学开口检测漏掉换人时两者都靠"目标段滑动"跟上新说话人；GEVD-MUSIC 开口后 0.1 s 起给出；
  - 新一次开口后、新方向算出来之前，两种方法都沿用上一次的方向（佩戴者自己说话后清空）；
  - 融合权重：两种方法都取同一次静态评测（out/earbud_v4.json，没有则 out/earbud_fusion.json）里在开发集上选出的值；
  - 高帧率档里"对话组"等锁定规则还用到唇动门控的 GEVD-MUSIC，这里只比较完全由测向决定的输出：
    当前说话人测向（三档）、纯声学档的"跟随""防抖"锁定、高帧率档的"跟随"锁定。
摄像头（人脸、唇动）仍是按假设指标模拟的；纯声学档不用摄像头，开口时刻靠声音检测。

用法：python scripts/run_scene60_net.py --model auto --n 10 --seed 7 [--video]
      --model auto:<名称前缀> 在 <前缀>_seed0 / _seed1 里按验证集选；--fusion-files 指定融合权重来源；--name 改输出文件名前缀
输出：out/scene60_net.txt / .json、out/scene60_net_<kind>.png（一段场景的时间–方位图）；
      out/scene60_net_rows_<kind>.csv（画图那段场景每 0.25 s 的真值与两种方法的输出，文字表，可贴回后重画时间–方位图）；
      加 --video 时另出 out/scene60_video_<kind>_<档位>.mp4（有 ffmpeg 时，带声音）或 .gif + out/scene60_audio_<kind>.wav（没有 ffmpeg 时）
"""
import argparse, json, os, shutil, subprocess, sys, time, wave
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1"); os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np
import torch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "scripts"))
import run_scene60_pipeline as P
import run_camera_policy as RC
import run_algo_selection as RA
from make_scene60 import build_ctx
from run_min_validation import pick_segment, angdiff
from earbud_ssl import scene60 as SC
from earbud_ssl.sim import NFFT, HOP
from earbud_ssl.sphere import sphere_tf, azimuth_points
from earbud_ssl.nn_doa_bin import CRNN, SIZES, features_stft, N_PRE, N_POST

GEVD_SPEC = RC.gevd_spec
SHOW = [("纯声学", "跟随"), ("纯声学", "防抖"), ("高帧率档常开", "跟随")]
MODE_TAG = {"纯声学": "acoustic", "低帧率档": "lowfps", "高帧率档常开": "camera"}
MODE_DESC = {"纯声学": "不用摄像头：开口时刻靠声音检测", "低帧率档": "摄像头低帧率：只用人脸位置（模拟）",
             "高帧率档常开": "摄像头常开：人脸位置 + 唇动（模拟）"}
NAVY, ORANGE, RED, GRAY, LBLUE = "#134074", "#D9822B", "#B22222", "#8C8C8C", "#C9D7E6"


class NetSpec:
    """替换 RC.gevd_spec：开口后满 0.5 s 起给出；背景 = 开口前 0.5 s，目标 = 最近 0.5 s。输出 72 个方位的得分，峰值归一到 1。"""
    def __init__(self, model, tau):
        self.m, self.tau, self.cache, self.yid = model, tau, {}, None

    def __call__(self, y, k, k_on, ctx, guard_s=0.05):
        if id(y) != self.yid:
            self.cache, self.yid = {}, id(y)
        k = min(k, y.shape[2])
        if k < k_on + N_POST or k_on - N_PRE < 0:
            return None
        key = (k_on, k)
        if key not in self.cache:
            win = np.concatenate([y[:, :, k_on - N_PRE: k_on], y[:, :, k - N_POST: k]], axis=2)
            f = features_stft(win, version=3)
            with torch.no_grad():
                z = self.m(torch.from_numpy(f[None].astype(np.float32)))[0].numpy()
            self.cache[key] = np.exp((z - z.max()) / self.tau)
        return self.cache[key]


def fusion_weights(name, files=("earbud_v4.json", "earbud_fusion.json")):
    for f in files:
        p = os.path.join(ROOT, "out", f)
        if os.path.exists(p):
            for r in json.load(open(p, encoding="utf-8")):
                if r.get("name") == name:
                    return r["weights"], f
    return None, None


def hold(rows):
    """新方向算出来之前沿用上一次的方向（两种方法相同）；佩戴者自己说话时清空。原始输出另存为 talker_raw。"""
    for m in P.MODES:
        last = None
        for r in rows:
            o = r["out"][m]["talker"]; r["out"][m]["talker_raw"] = o
            if r["self"]:
                last = None
            if o is None:
                r["out"][m]["talker"] = last
            else:
                last = o
    return rows


def run_one(sc, Y, ctx, seed, thresh, spec_fn, soft):
    RC.gevd_spec = spec_fn
    old = dict(RA.SOFT); RA.SOFT.clear(); RA.SOFT.update(soft)
    try:
        rows, sw, x = P.run_scene(sc, Y, ctx, np.random.default_rng(seed), thresh)
        return hold(rows), sw, x
    finally:
        RC.gevd_spec = GEVD_SPEC; RA.SOFT.clear(); RA.SOFT.update(old)


def brief(res):
    out = {m: res[m]["测向：当前说话人 ≤10°（%）"] for m in P.MODES}
    for m, L in SHOW:
        r = res[m][L]
        out[f"{m}·{L}"] = {"锁定正确（%）": r["锁定正确 ≤10°（%）：全部"], "换人后锁定时间中位数（s）": r["换人后锁定时间中位数（s）"], "每分钟切换": r["每分钟切换次数"]}
    return out


def _plt():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams["font.family"] = ["Microsoft YaHei", "Noto Sans CJK SC", "Noto Sans CJK JP", "WenQuanYi Zen Hei", "SimHei", "sans-serif"]
    plt.rcParams["axes.unicode_minus"] = False
    return plt


def series(rows, m):
    t_r = np.array([r["t"] for r in rows])
    truth = np.array([np.nan if r["truth_t"] is None or r["self"] else r["truth_t"] for r in rows])
    o = np.array([np.nan if r["out"][m]["talker"] is None else r["out"][m]["talker"] for r in rows])
    ok = np.array([(not np.isnan(a)) and angdiff(a, b) <= 10 for a, b in zip(o, truth)]) & ~np.isnan(truth)
    return t_r, truth, o, ok


def kind_desc(kind, sc):
    n = sum(p.role == "partner" for p in sc.persons); ns = sum(p.role == "side" for p in sc.persons)
    if kind == "turns":
        return f"对面 {n} 人轮流和佩戴者说话，佩戴者也会回话；旁桌 {ns} 人一直在聊（比对面低 6 dB）"
    look = "；佩戴者一直看着目标" if kind == "case2_look" else ""
    return f"目标一直和佩戴者说话，另外两人同时互相说话（和目标一样响）{look}；旁桌 {ns} 人一直在聊"


def time_axes(ax, sc, rows):
    tt = sc.tt
    for p in sc.persons:
        if p.role == "partner":
            ax.plot(tt, np.where(p.speaking, sc.az_head(p), np.nan), color=LBLUE, lw=6, solid_capstyle="butt", zorder=1)
    on = np.flatnonzero(np.diff(np.r_[0, sc.self_speech.astype(int), 0]) != 0).reshape(-1, 2)
    for i, (s0, s1) in enumerate(on):
        ax.axvspan(tt[s0], tt[min(s1, sc.T - 1)], color=GRAY, alpha=0.15, lw=0, label="佩戴者自己说话" if i == 0 else None)
    t_r, truth, _, _ = series(rows, P.MODES[0])
    ax.plot(t_r, truth, color=RED, lw=1.2, ls="--", zorder=3, label="当前说话人真值")
    ax.set_ylim(-95, 125); ax.set_yticks(range(-90, 91, 30)); ax.set_ylabel("头部坐标方位（°，左正）"); ax.grid(color="#E3E3E3", lw=0.5)
    ax.set_xlim(0, 60)


def plot(kind, sc, rows_g, rows_n, label, path):
    plt = _plt()
    fig, axes = plt.subplots(2, 1, figsize=(12, 7.2), sharex=True, gridspec_kw={"hspace": 0.16})
    for ax, m in zip(axes, ("纯声学", "高帧率档常开")):
        time_axes(ax, sc, rows_g)
        accs = []
        for rows, col, mk, name in ((rows_g, ORANGE, "x", "GEVD-MUSIC"), (rows_n, NAVY, "o", label)):
            t_r, _, o, ok = series(rows, m)
            ax.plot(t_r, o, color=col, lw=0, marker=mk, ms=3.2 if mk == "o" else 3.8, zorder=4, label=name)
            accs.append(f"{name} {ok.sum() / max(1, (~np.isnan(series(rows, m)[1])).sum()) * 100:.0f}%")
        ax.set_title(f"{MODE_DESC[m]}｜当前说话人测向正确（≤10°）  " + "  ".join(accs), fontsize=11, loc="left")
        ax.legend(loc="upper right", fontsize=9, ncol=4, frameon=False)
    axes[1].set_xlabel("时间（s）")
    fig.text(0.01, 0.005, f"浅蓝粗线：对面各人说话的时段（{kind}）；仿真：刚性球头部，两耳各 2 麦，RT60 0.5 s，SNR 10 dB，旁桌 2 人持续说话；"
             "小模型在开口后 0.5 s 起给出方向，新方向出来前两种方法都沿用上一次的方向", fontsize=8.5, color="gray")
    fig.savefig(path, dpi=150, bbox_inches="tight"); plt.close(fig)


def write_rows_csv(sc, rows_g, rows_n, path):
    """画图那段场景每 0.25 s 一行：时间、佩戴者是否在说话、当前说话人真值、两种方法在两档的输出、对面各人说话时的方位（不说话留空）。"""
    part = [p for p in sc.persons if p.role == "partner"]
    fmt = lambda v: "" if v is None or (isinstance(v, float) and np.isnan(v)) else f"{v:.0f}"
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(",".join(["t", "self", "truth", "gevd_acoustic", "net_acoustic", "gevd_camera", "net_camera"] + ["ABCDEFG"[i] for i in range(len(part))]) + "\n")
        for rg, rn in zip(rows_g, rows_n):
            k = min(RC.time_frame(rg["t"]), sc.T - 1)
            v = [f"{rg['t']:.2f}", str(int(rg["self"])), fmt(None if rg["self"] else rg["truth_t"]),
                 fmt(rg["out"]["纯声学"]["talker"]), fmt(rn["out"]["纯声学"]["talker"]),
                 fmt(rg["out"]["高帧率档常开"]["talker"]), fmt(rn["out"]["高帧率档常开"]["talker"])]
            v += [fmt(float(sc.az_head(p)[k])) if p.speaking[k] else "" for p in part]
            fh.write(",".join(v) + "\n")


def istft(S):
    w = np.hanning(NFFT + 1)[:-1]
    fr = np.fft.irfft(S.T, n=NFFT) * w
    n = (S.shape[1] - 1) * HOP + NFFT
    x = np.zeros(n); ws = np.zeros(n)
    for t in range(S.shape[1]):
        x[t * HOP: t * HOP + NFFT] += fr[t]; ws[t * HOP: t * HOP + NFFT] += w * w
    return x / np.maximum(ws, 0.1)


def write_audio(Y, path):
    """左右耳前麦克风（第 0、2 路）收到的原始混合声，双声道 16 kHz。"""
    x = np.stack([istft(Y[0]), istft(Y[2])], 1)
    x = x / (np.abs(x).max() + 1e-9) * 0.9
    with wave.open(path, "wb") as f:
        f.setnchannels(2); f.setsampwidth(2); f.setframerate(SC.FS); f.writeframes((x * 32767).astype("<i2").tobytes())


def find_ffmpeg():
    ff = shutil.which("ffmpeg")
    if ff:
        return ff
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


def make_video(kind, sc, rows_g, rows_n, label, mode, wav, path_noext, fps=12, note=""):
    """左：俯视图（头部坐标，正前方朝上）；右：时间–方位图随时间推进。返回生成的文件名。"""
    plt = _plt()
    from matplotlib.patches import Circle, Wedge, Polygon, Rectangle
    from matplotlib.lines import Line2D
    W, H = 1280, 720
    fig = plt.figure(figsize=(W / 100, H / 100), dpi=100)
    fig.text(0.015, 0.955, f"耳机声源定位效果演示（仿真）｜{MODE_DESC[mode]}", fontsize=15, weight="bold", va="center")
    fig.text(0.015, 0.912, kind_desc(kind, sc), fontsize=10.5, color="#555555", va="center")
    foot = ("仿真：刚性球头部，两耳各 2 麦，RT60 0.5 s，SNR 10 dB；声音为左右耳前麦克风收到的原始混合声（未做增强）；方位 0° 为正前方，左正右负。\n"
            "小模型在开口后 0.5 s 起给出方向，新方向出来前两种方法都沿用上一次的方向" + ("；人脸与唇动按假设指标模拟" if mode != "纯声学" else "") + (f"。{note}" if note else ""))
    fig.text(0.015, 0.012, foot, fontsize=8.5, color=GRAY, va="bottom", linespacing=1.5)

    # 左：俯视图
    axT = fig.add_axes([0.015, 0.125, 0.40, 0.70])
    axT.set_xlim(-5.3, 5.3); axT.set_ylim(-5.3, 5.3); axT.set_aspect("equal"); axT.axis("off")
    if mode != "纯声学":
        axT.add_patch(Wedge((0, 0), 5.0, 90 - sc.cfg["fov_half_deg"], 90 + sc.cfg["fov_half_deg"], fc="#EAF2F8", ec="none", zorder=0))
        axT.text(0, 5.05, f"摄像头视野 ±{sc.cfg['fov_half_deg']:.0f}°", ha="center", va="bottom", fontsize=9, color=NAVY)
    for r in (1, 2, 3, 4, 5):
        axT.add_patch(Circle((0, 0), r, fill=False, ec="#E3E3E3", lw=0.8, zorder=0))
        axT.text(r * 0.866 + 0.05, -r * 0.5, f"{r} m", fontsize=7.5, color="#AAAAAA", va="top")
    for txt, (x, y, ha) in {"左 +90°": (-5.25, 0, "left"), "右 −90°": (5.25, 0, "right")}.items():
        axT.text(x, y + 0.15, txt, ha=ha, va="bottom", fontsize=8.5, color="#999999")
    head = Circle((0, 0), 0.3, fc="white", ec="#333333", lw=1.5, zorder=5); axT.add_patch(head)
    axT.add_patch(Polygon([(-0.11, 0.28), (0.11, 0.28), (0, 0.5)], closed=True, fc="#333333", ec="none", zorder=5))
    for sx in (-1, 1):
        axT.add_patch(Rectangle((sx * 0.3 - 0.05, -0.1), 0.1, 0.2, fc="#333333", ec="none", zorder=6))
    axT.text(0, -0.42, "佩戴者", ha="center", va="top", fontsize=9, zorder=6)
    persons = sc.persons
    names, ip = {}, 0
    for p in persons:
        if p.role == "partner":
            names[p.pid] = "ABCDEFG"[ip]; ip += 1
        else:
            names[p.pid] = "旁桌"
    sc_p = axT.scatter(np.zeros(len(persons)), np.zeros(len(persons)), s=200, zorder=7, linewidths=1.5)
    labels = [axT.text(0, 0, names[p.pid], ha="center", va="center", fontsize=10 if p.role == "partner" else 8.5,
                       color="#222222" if p.role == "partner" else "#888888", zorder=8) for p in persons]
    ring = axT.scatter([], [], s=650, facecolors="none", edgecolors=RED, linewidths=1.8, linestyle="--", zorder=8)
    arr = {}
    for key, col, ln in (("g", ORANGE, 4.75), ("n", NAVY, 3.9)):
        arr[key] = (axT.annotate("", xy=(0, 1), xytext=(0, 0.35), arrowprops=dict(arrowstyle="-|>", color=col, lw=3, mutation_scale=20),
                                 zorder=9 if key == "n" else 8), ln)
    axT.legend(handles=[Line2D([], [], color=ORANGE, lw=3, label="GEVD-MUSIC 测的方向"), Line2D([], [], color=NAVY, lw=3, label=f"{label} 测的方向"),
                        Line2D([], [], ls="none", marker="o", ms=11, mfc="none", mec=RED, mew=1.6, label="当前说话人（真值）"),
                        Line2D([], [], ls="none", marker="o", ms=10, mfc="#7FA7CF", mec="#333333", label="正在说话")],
               loc="lower left", bbox_to_anchor=(-0.01, -0.05), fontsize=8.5, frameon=False, ncol=2, handlelength=1.6, columnspacing=1.0)

    # 右上：状态文字
    t_txt = fig.text(0.475, 0.855, "", fontsize=20, weight="bold", va="center")
    who = fig.text(0.575, 0.855, "", fontsize=12.5, va="center")
    fig.text(0.475, 0.805, "━", color=ORANGE, fontsize=13, va="center", weight="bold")
    st_g = fig.text(0.497, 0.805, "", fontsize=11.5, va="center")
    fig.text(0.735, 0.805, "━", color=NAVY, fontsize=13, va="center", weight="bold")
    st_n = fig.text(0.757, 0.805, "", fontsize=11.5, va="center")

    # 右：时间–方位图
    axR = fig.add_axes([0.475, 0.13, 0.51, 0.585])
    time_axes(axR, sc, rows_g); axR.set_xlabel("时间（s）")
    t_r, truth, og, okg = series(rows_g, mode); _, _, on_, okn = series(rows_n, mode)
    ln_g, = axR.plot([], [], color=ORANGE, lw=0, marker="x", ms=4, zorder=4, label="GEVD-MUSIC")
    ln_n, = axR.plot([], [], color=NAVY, lw=0, marker="o", ms=3.3, zorder=5, label=label)
    cur = axR.axvline(0, color="#555555", lw=1.0, zorder=6)
    axR.legend(loc="upper right", fontsize=9, ncol=4, frameon=False)
    ttl = axR.set_title("", fontsize=11, loc="left")
    valid = ~np.isnan(truth); cv = np.cumsum(valid); cg = np.cumsum(okg); cn = np.cumsum(okn)
    xy = lambda az, d: (d * np.cos(np.radians(90 + az)), d * np.sin(np.radians(90 + az)))

    def frame(t):
        k = min(int(t * SC.FPS), sc.T - 1)
        ir = int(np.searchsorted(t_r, t, side="right"))
        pos = np.array([xy(sc.az_head(p)[k], p.dist) for p in persons])
        sc_p.set_offsets(pos)
        sc_p.set_facecolors([("#7FA7CF" if p.role == "partner" else "#BDBDBD") if p.speaking[k] else "white" for p in persons])
        sc_p.set_edgecolors(["#333333" if p.role == "partner" else "#9A9A9A" for p in persons])
        for lb, p in zip(labels, persons):
            lb.set_position(xy(sc.az_head(p)[k], p.dist + 0.5))
        selfsp = bool(sc.self_speech[k])
        head.set_facecolor("#BDBDBD" if selfsp else "white")
        tg = int(sc.target[k])
        ring.set_offsets(pos[[i for i, p in enumerate(persons) if p.pid == tg]] if tg >= 0 and not selfsp else np.empty((0, 2)))
        t_txt.set_text(f"{t:4.1f} s")
        if selfsp:
            who.set_text("佩戴者在说话（此时不测向）")
        elif ir == 0 or np.isnan(truth[ir - 1]):
            who.set_text("此刻没有人对佩戴者说话")
        else:
            who.set_text(f"当前说话人：{names.get(tg, '?')}（{truth[ir - 1]:+.0f}°）")
        for key, o, st, nm in (("g", og, st_g, "GEVD-MUSIC"), ("n", on_, st_n, label)):
            a, ln = arr[key]
            v = o[ir - 1] if ir > 0 and not selfsp else np.nan
            if np.isnan(v):
                a.set_visible(False); st.set_text(f"{nm}：—")
            else:
                a.set_visible(True); a.xy = xy(v, ln); a.set_position(xy(v, 0.35))
                e = "" if np.isnan(truth[ir - 1]) else f"（误差 {angdiff(v, truth[ir - 1]):.0f}°）"
                st.set_text(f"{nm}：{v:+.0f}°{e}")
        ln_g.set_data(t_r[:ir], og[:ir]); ln_n.set_data(t_r[:ir], on_[:ir]); cur.set_xdata([t, t])
        if ir > 0 and cv[ir - 1] > 0:
            ttl.set_text(f"到 {t:.0f} s 为止，当前说话人测向正确（≤10°）：GEVD-MUSIC {cg[ir - 1] / cv[ir - 1] * 100:.0f}%　{label} {cn[ir - 1] / cv[ir - 1] * 100:.0f}%")
        fig.canvas.draw()
        return fig.canvas.buffer_rgba()

    n_fr = int(sc.cfg["duration_s"] * fps)
    assert fig.canvas.get_width_height() == (W, H)
    ff = find_ffmpeg()
    if ff:
        enc = subprocess.run([ff, "-hide_banner", "-encoders"], capture_output=True, text=True).stdout
        vc = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "23"] if "libx264" in enc else ["-c:v", "mpeg4", "-q:v", "4"]
        ac = ["-c:a", "aac", "-b:a", "128k"] if " aac " in enc else ["-an"]
        out = path_noext + ".mp4"
        cmd = [ff, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
               "-i", wav, *vc, "-pix_fmt", "yuv420p", *ac, "-shortest", out]
        pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        for i in range(n_fr):
            pr.stdin.write(frame(i / fps))
        pr.stdin.close(); rc = pr.wait(); plt.close(fig)
        if rc != 0:
            raise RuntimeError(f"ffmpeg 返回 {rc}")
        return out + ("（带声音）" if ac[0] != "-an" else "（无声音，声音见 " + os.path.basename(wav) + "）")
    from PIL import Image
    step = max(1, fps // 5); ims = []
    for i in range(0, n_fr, step):
        im = Image.frombuffer("RGBA", (W, H), bytes(frame(i / fps)), "raw", "RGBA", 0, 1).convert("RGB").resize((960, 540))
        ims.append(im.quantize(colors=128))
    plt.close(fig)
    out = path_noext + ".gif"
    ims[0].save(out, save_all=True, append_images=ims[1:], duration=int(1000 * step / fps), loop=0)
    return out + "（没有 ffmpeg：动画无声，声音见 " + os.path.basename(wav) + "）"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="auto", help="auto = 在 v4-xs 6 万数据的两次训练里按验证集准确率选一个（不看测试集）；auto:<前缀> 同理")
    ap.add_argument("--fusion-files", default="earbud_v4.json earbud_fusion.json", help="out/ 下找融合权重的文件，按顺序")
    ap.add_argument("--name", default="scene60_net", help="输出文件名前缀")
    ap.add_argument("--n", type=int, default=10, help="每类场景几段（每段 60 s）")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--thresh", type=float, default=3.5)
    ap.add_argument("--kinds", default="turns case2")
    ap.add_argument("--plot-idx", type=int, default=0, help="画图 / 出视频用第几段场景")
    ap.add_argument("--video", action="store_true", help="另出演示视频")
    ap.add_argument("--video-modes", default="纯声学 高帧率档常开")
    ap.add_argument("--fps", type=int, default=12)
    ap.add_argument("--note", default="", help="视频页脚追加的说明")
    a = ap.parse_args()
    torch.set_num_threads(4)
    if a.model.startswith("auto"):
        base = a.model.split(":", 1)[1] if ":" in a.model else "earbud_crnn_xs_v4_60000"
        cands = []
        for s in (0, 1):
            n = f"{base}_seed{s}"; f = os.path.join(ROOT, "out", f"earbud_nn_test_{n}.json")
            if os.path.exists(f) and os.path.exists(os.path.join(ROOT, "work", "models", n + ".pt")):
                cands.append((json.load(open(f, encoding="utf-8"))["best_val_acc10"], n))
        if not cands:
            sys.exit(f"找不到模型 work/models/{base}_seed*.pt")
        a.model = max(cands)[1]
        print("按验证集选模型：" + "，".join(f"{n} 验证 {v * 100:.1f}%" for v, n in cands) + f" → {a.model}", flush=True)
    size = a.model.split("_")[2]
    net = CRNN(in_ch=27, n_freq=224, **SIZES[size])
    net.load_state_dict(torch.load(os.path.join(ROOT, "work", "models", a.model + ".pt"), map_location="cpu")); net.eval()
    FF = tuple(a.fusion_files.split())
    w, wsrc = fusion_weights(a.model, FF)
    if w is None:
        w, wsrc = {"lam": 0.3, "mu": 0.5, "tau": 8}, "默认值"
    gw, _ = fusion_weights("GEVD-MUSIC", (wsrc,)) if wsrc != "默认值" else (None, None)
    g_soft = {"lam": gw["lam"], "mu": gw["mu"]} if gw else dict(RA.SOFT)
    net_fn = NetSpec(net, float(w["tau"])); net_soft = {"lam": w["lam"], "mu": w["mu"]}
    ctx = build_ctx("2+2")
    fm = (ctx["freqs"] >= 200) & (ctx["freqs"] <= 7000); grid = np.arange(-180, 180, 5.0)
    ctx.update({"fmask": fm, "grid": grid, "Hg": sphere_tf(azimuth_points(grid, 1.5), ctx["mics"], ctx["freqs"])})
    pick = lambda n, r: pick_segment(ctx["speech"], n, r)
    n_par = sum(p.numel() for p in net.parameters())
    label = f"小模型 {size}（{n_par / 1e6:.2f} M）"
    out = {"setup": {"model": a.model, "selected_by": "验证集准确率", "params": n_par, "fusion_weights": w, "gevd_weights": g_soft,
                     "weights_from": wsrc if gw else f"{wsrc}（GEVD-MUSIC 用原流程的值）", "hold_until_new": True,
                     "n_per_kind": a.n, "seed": a.seed, "array": "2+2", "thresh_db": a.thresh}}
    L = [f"耳机效果演示：60 s 多人对话场景，GEVD-MUSIC 对 {label}（仿真；刚性球头部，两耳各 2 麦；摄像头为模拟）",
         f"每类场景 {a.n} 段 × 60 s；同一段声音、同一套开口检测 / 融合 / 锁定规则，只换测向",
         "小模型在开口后 0.5 s 起给出方向（GEVD-MUSIC 0.1 s）；新方向出来前两种方法都沿用上一次的方向",
         f"融合权重：GEVD-MUSIC λ={g_soft['lam']} μ={g_soft['mu']}；小模型 λ={w['lam']} μ={w['mu']} τ={w['tau']}（来源 {out['setup']['weights_from']}）"]
    t0 = time.time(); videos = []
    for kname, kcfg in P.KINDS.items():
        ktag = kcfg.get("tag", kcfg["kind"])
        if ktag not in a.kinds.split():
            continue
        rng = np.random.default_rng(a.seed + {"turns": 0, "case2": 1000, "case2_look": 3000}[ktag])
        R = {"GEVD-MUSIC": ([], [], []), label: ([], [], [])}
        keep = None
        for i in range(a.n):
            sc = SC.make_scene(rng, kcfg)
            Y, _ = SC.render(sc, ctx, rng, pick)
            res_i = {}
            for name, fn, soft in (("GEVD-MUSIC", GEVD_SPEC, g_soft), (label, net_fn, net_soft)):
                rows, sw, _ = run_one(sc, Y, ctx, a.seed * 1000 + i, a.thresh, fn, soft)
                R[name][0].append(rows); R[name][1].extend(rows); R[name][2].append(sw); res_i[name] = rows
            if i == a.plot_idx:                 # 先写画图数据表和声音（本地按它们重建图和视频），画图失败不影响结果
                write_rows_csv(sc, res_i["GEVD-MUSIC"], res_i[label], os.path.join(ROOT, "out", f"{a.name}_rows_{ktag}.csv"))
                write_audio(Y, os.path.join(ROOT, "out", f"{a.name}_audio_{ktag}.wav"))
                try:
                    plot(ktag, sc, res_i["GEVD-MUSIC"], res_i[label], label, os.path.join(ROOT, "out", f"{a.name}_{ktag}.png"))
                except Exception as e:
                    print("画图跳过：", repr(e), flush=True)
                keep = (sc, Y, res_i)
            print(f"{kname} {i + 1}/{a.n}  {time.time() - t0:.0f} s", flush=True)
        if a.video and keep is not None:
            sc, Y, res_i = keep
            wav = os.path.join(ROOT, "out", f"{a.name}_audio_{ktag}.wav")
            for m in a.video_modes.split():
                try:
                    v = make_video(ktag, sc, res_i["GEVD-MUSIC"], res_i[label], label, m, wav,
                                   os.path.join(ROOT, "out", f"{a.name}_video_{ktag}_{MODE_TAG[m]}"), a.fps, a.note)
                    videos.append(v); print("视频：", v, f"  {time.time() - t0:.0f} s", flush=True)
                except Exception as e:
                    print("视频跳过：", repr(e), flush=True)
        keep = None
        minutes = a.n * (60.0 - P.T_START) / 60
        out[kname] = {}
        L += ["", kname]
        for name, (by_scene, rows_all, sws) in R.items():
            P.all_rows_by_scene = by_scene
            b = brief(P.summarize(rows_all, sws, minutes)); out[kname][name] = b
            L.append(f"  {name}")
            L.append("    当前说话人测向 ≤10°：" + "，".join(f"{m} {b[m]}%" for m in P.MODES))
            for m, lk in SHOW:
                r = b[f"{m}·{lk}"]
                L.append(f"    {m}·{lk}锁定：正确 {r['锁定正确（%）']}%，换人后锁定中位 {r['换人后锁定时间中位数（s）']} s，每分钟切换 {r['每分钟切换']} 次")
    if videos:
        L += ["", "演示视频（out/ 下，用第 %d 段场景）：" % a.plot_idx] + ["  " + os.path.basename(v) for v in videos]
    out["videos"] = [os.path.basename(v) for v in videos]
    out["elapsed_s"] = round(time.time() - t0)
    s = "\n".join(L); print("\n" + s)
    open(os.path.join(ROOT, "out", a.name + ".txt"), "w", encoding="utf-8").write(s + "\n")
    json.dump(out, open(os.path.join(ROOT, "out", a.name + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
