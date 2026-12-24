# -*- coding: utf-8 -*-
"""耳机效果演示：选定的小模型放进 60 s 多人对话场景，与 GEVD-MUSIC 同场比较。

同一段声音、同一套开口检测 / 唇动融合 / 锁定规则（run_scene60_pipeline.py），只把"测向"这一步从 GEVD-MUSIC 换成小模型：
  - 阵列改为两耳各 2 麦（2+2，与小网络训练时相同；原 60 s 流程用 2+1）；两种方法都用这 4 个麦；
  - 小模型在每次开口后 0.5 s 起给出方向。输入 = 开口前 0.5 s（背景，固定）+ 最近 0.5 s（目标，随时间滑动）；
    开口后正好 0.5 s 时与训练时的输入完全相同。这与 GEVD-MUSIC 用的信息一致（背景 = 开口前，目标 = 开口后最近至多 1 s），
    声学开口检测漏掉换人时两者都靠"目标段滑动"跟上新说话人；GEVD-MUSIC 照原流程，开口后 0.1 s 起给出；
  - 融合权重：GEVD-MUSIC 用原流程的值；小模型用它在开发集上选出的值（out/earbud_v4.json 或 out/earbud_fusion.json）。
  - 高帧率档里"对话组"等锁定规则还用到唇动门控的 GEVD-MUSIC，这里只比较完全由测向决定的输出：
    当前说话人测向（三档）、纯声学档的"跟随""防抖"锁定、高帧率档的"跟随"锁定。
摄像头（人脸、唇动）仍是按假设指标模拟的；纯声学档不用摄像头，开口时刻靠声音检测。

用法：python scripts/run_scene60_net.py --model earbud_crnn_xs_v4_60000_seed0 --n 10 --seed 7
输出：out/scene60_net.txt / .json、out/scene60_net_<kind>.png（一段场景的时间–方位图）
"""
import argparse, json, os, sys, time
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
from earbud_ssl.sphere import sphere_tf, azimuth_points
from earbud_ssl.nn_doa_bin import CRNN, SIZES, features_stft, N_PRE, N_POST

GEVD_SPEC = RC.gevd_spec
SHOW = [("纯声学", "跟随"), ("纯声学", "防抖"), ("高帧率档常开", "跟随")]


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


def fusion_weights(name):
    for f in ("earbud_v4.json", "earbud_fusion.json"):
        p = os.path.join(ROOT, "out", f)
        if os.path.exists(p):
            for r in json.load(open(p, encoding="utf-8")):
                if r.get("name") == name:
                    return r["weights"], f
    return {"lam": 0.3, "mu": 0.5, "tau": 8}, "默认值"


def run_one(sc, Y, ctx, seed, thresh, spec_fn, soft):
    RC.gevd_spec = spec_fn
    old = dict(RA.SOFT); RA.SOFT.clear(); RA.SOFT.update(soft)
    try:
        return P.run_scene(sc, Y, ctx, np.random.default_rng(seed), thresh)
    finally:
        RC.gevd_spec = GEVD_SPEC; RA.SOFT.clear(); RA.SOFT.update(old)


def brief(res):
    out = {m: res[m]["测向：当前说话人 ≤10°（%）"] for m in P.MODES}
    for m, L in SHOW:
        r = res[m][L]
        out[f"{m}·{L}"] = {"锁定正确（%）": r["锁定正确 ≤10°（%）：全部"], "换人后锁定时间中位数（s）": r["换人后锁定时间中位数（s）"], "每分钟切换": r["每分钟切换次数"]}
    return out


def plot(kind, sc, rows_g, rows_n, label, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams["font.family"] = ["Microsoft YaHei", "Noto Sans CJK SC", "Noto Sans CJK JP", "WenQuanYi Zen Hei", "SimHei", "sans-serif"]
    plt.rcParams["axes.unicode_minus"] = False
    NAVY, ORANGE, RED, GRAY = "#134074", "#D9822B", "#B22222", "#8C8C8C"
    fig, axes = plt.subplots(2, 1, figsize=(12, 7.2), sharex=True, gridspec_kw={"hspace": 0.16})
    tt = sc.tt; t_r = np.array([r["t"] for r in rows_g])
    truth = np.array([np.nan if r["truth_t"] is None or r["self"] else r["truth_t"] for r in rows_g])
    for ax, m in zip(axes, ("纯声学", "高帧率档常开")):
        for p in sc.persons:
            if p.role == "partner":
                ax.plot(tt, np.where(p.speaking, sc.az_head(p), np.nan), color="#C9D7E6", lw=6, solid_capstyle="butt", zorder=1)
        on = np.flatnonzero(np.diff(np.r_[0, sc.self_speech.astype(int), 0]) != 0).reshape(-1, 2)
        for i, (s0, s1) in enumerate(on):
            ax.axvspan(tt[s0], tt[min(s1, sc.T - 1)], color=GRAY, alpha=0.15, lw=0, label="佩戴者自己说话" if i == 0 else None)
        ax.plot(t_r, truth, color=RED, lw=1.2, ls="--", zorder=3, label="当前说话人真值")
        accs = []
        for rows, col, mk, name in ((rows_g, ORANGE, "x", "GEVD-MUSIC"), (rows_n, NAVY, "o", label)):
            o = np.array([np.nan if r["out"][m]["talker"] is None else r["out"][m]["talker"] for r in rows])
            ax.plot(t_r, o, color=col, lw=0, marker=mk, ms=3.2 if mk == "o" else 3.8, zorder=4, label=name)
            ok = [angdiff(a, b) <= 10 if not np.isnan(a) else False for a, b in zip(o, truth) if not np.isnan(b)]
            accs.append(f"{name} {np.mean(ok) * 100:.0f}%")
        title = "纯声学（不用摄像头，开口时刻靠声音检测）" if m == "纯声学" else "摄像头常开（人脸与唇动为模拟）"
        ax.set_title(f"{title}：当前说话人测向正确（≤10°）  " + "  ".join(accs), fontsize=11, loc="left")
        ax.set_ylim(-95, 125); ax.set_yticks(range(-90, 91, 30)); ax.set_ylabel("头部坐标方位（°）"); ax.grid(color="#E3E3E3", lw=0.5)
        ax.legend(loc="upper right", fontsize=9, ncol=4, frameon=False)
    axes[1].set_xlabel("时间（s）"); axes[1].set_xlim(0, 60)
    fig.text(0.01, 0.005, f"浅蓝粗线：对面各人说话的时段（{kind}）；仿真：刚性球头部，两耳各 2 麦，RT60 0.5 s，SNR 10 dB，旁桌 2 人持续说话；"
             "小模型在开口后 0.5 s 起给出方向", fontsize=8.5, color="gray")
    fig.savefig(path, dpi=150, bbox_inches="tight"); plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="auto", help="auto = 在 v4-xs 6 万数据的两次训练里按验证集准确率选一个（不看测试集）")
    ap.add_argument("--n", type=int, default=10, help="每类场景几段（每段 60 s）")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--thresh", type=float, default=3.5)
    ap.add_argument("--kinds", default="turns case2")
    ap.add_argument("--plot-idx", type=int, default=0, help="画第几段场景的时间–方位图")
    a = ap.parse_args()
    torch.set_num_threads(4)
    if a.model == "auto":
        cands = []
        for s in (0, 1):
            n = f"earbud_crnn_xs_v4_60000_seed{s}"; f = os.path.join(ROOT, "out", f"earbud_nn_test_{n}.json")
            if os.path.exists(f) and os.path.exists(os.path.join(ROOT, "work", "models", n + ".pt")):
                cands.append((json.load(open(f, encoding="utf-8"))["best_val_acc10"], n))
        if not cands:
            sys.exit("找不到 v4-xs 6 万数据的模型（work/models/earbud_crnn_xs_v4_60000_seed*.pt）")
        a.model = max(cands)[1]
        print("按验证集选模型：" + "，".join(f"{n} 验证 {v * 100:.1f}%" for v, n in cands) + f" → {a.model}", flush=True)
    size = a.model.split("_")[2]
    net = CRNN(in_ch=27, n_freq=224, **SIZES[size])
    net.load_state_dict(torch.load(os.path.join(ROOT, "work", "models", a.model + ".pt"), map_location="cpu")); net.eval()
    w, wsrc = fusion_weights(a.model)
    net_fn = NetSpec(net, float(w["tau"])); net_soft = {"lam": w["lam"], "mu": w["mu"]}
    ctx = build_ctx("2+2")
    fm = (ctx["freqs"] >= 200) & (ctx["freqs"] <= 7000); grid = np.arange(-180, 180, 5.0)
    ctx.update({"fmask": fm, "grid": grid, "Hg": sphere_tf(azimuth_points(grid, 1.5), ctx["mics"], ctx["freqs"])})
    pick = lambda n, r: pick_segment(ctx["speech"], n, r)
    n_par = sum(p.numel() for p in net.parameters())
    label = f"小模型 {a.model.split('_')[2]}（{n_par / 1e6:.2f} M）"
    out = {"setup": {"model": a.model, "selected_by": "验证集准确率", "params": n_par, "fusion_weights": w, "weights_from": wsrc, "gevd_soft": dict(RA.SOFT),
                     "n_per_kind": a.n, "seed": a.seed, "array": "2+2", "thresh_db": a.thresh}}
    L = [f"耳机效果演示：60 s 多人对话场景，GEVD-MUSIC 对 {label}（仿真；刚性球头部，两耳各 2 麦；摄像头为模拟）",
         f"每类场景 {a.n} 段 × 60 s；同一段声音、同一套开口检测 / 融合 / 锁定规则，只换测向；小模型在开口后 0.5 s 起给出方向"]
    t0 = time.time()
    for kname, kcfg in P.KINDS.items():
        ktag = kcfg.get("tag", kcfg["kind"])
        if ktag not in a.kinds.split():
            continue
        rng = np.random.default_rng(a.seed + {"turns": 0, "case2": 1000, "case2_look": 3000}[ktag])
        R = {"GEVD-MUSIC": ([], [], []), label: ([], [], [])}
        for i in range(a.n):
            sc = SC.make_scene(rng, kcfg)
            Y, _ = SC.render(sc, ctx, rng, pick)
            res_i = {}
            for name, fn, soft in (("GEVD-MUSIC", GEVD_SPEC, dict(RA.SOFT)), (label, net_fn, net_soft)):
                rows, sw, _ = run_one(sc, Y, ctx, a.seed * 1000 + i, a.thresh, fn, soft)
                R[name][0].append(rows); R[name][1].extend(rows); R[name][2].append(sw); res_i[name] = rows
            if i == a.plot_idx:
                plot(ktag, sc, res_i["GEVD-MUSIC"], res_i[label], label, os.path.join(ROOT, "out", f"scene60_net_{ktag}.png"))
            print(f"{kname} {i + 1}/{a.n}  {time.time() - t0:.0f} s", flush=True)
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
    out["elapsed_s"] = round(time.time() - t0)
    s = "\n".join(L); print("\n" + s)
    open(os.path.join(ROOT, "out", "scene60_net.txt"), "w", encoding="utf-8").write(s + "\n")
    json.dump(out, open(os.path.join(ROOT, "out", "scene60_net.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
