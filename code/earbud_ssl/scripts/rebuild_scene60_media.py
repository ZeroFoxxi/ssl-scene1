# -*- coding: utf-8 -*-
"""按服务器贴回的数据重建耳机效果演示的时间–方位图和视频，存进仓库（不跑模型、不做评测）。

服务器（run_scene60_net.py）输出 out/scene60_net_rows_<kind>.csv：画图那段场景每 0.25 s 一行，
含当前说话人真值、两种方法在"不用摄像头 / 摄像头常开"两档的输出、对面各人说话时的方位。本脚本：
  1. 用与服务器相同的种子重新合成同一段场景（人物位置、谁在说话、左右耳声音）；
  2. 逐行核对表格里与模型无关的列（佩戴者是否说话、真值、对面各人方位），不一致就停止；
     给了 --audio-rms 时再核对声音电平（服务器 out/<前缀>_audio_<kind>.wav 的左右声道 RMS）；
  3. 两种方法的测向输出全部取自表格（取整到 1°），画时间–方位图、做带声音的演示视频。
用法：python scripts/rebuild_scene60_media.py --rows 表格.csv --kind turns --label "小模型 xs（0.22 M）" --out-dir 目录 [--audio-rms "0.07512,0.07721"]
"""
import argparse, csv, os, sys
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1"); os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "scripts"))
import run_scene60_net as N
import run_scene60_pipeline as P
import run_camera_policy as RC
from make_scene60 import build_ctx
from run_min_validation import pick_segment
from earbud_ssl import scene60 as SC

OFFSET = {"turns": 0, "case2": 1000, "case2_look": 3000}


def scene(kind, seed, idx):
    """与 run_scene60_net.py 相同的调用顺序：每段先 make_scene 再 render。"""
    ctx = build_ctx("2+2")
    kcfg = [v for v in P.KINDS.values() if v.get("tag", v["kind"]) == kind][0]
    rng = np.random.default_rng(seed + OFFSET[kind])
    pick = lambda n, r: pick_segment(ctx["speech"], n, r)
    for _ in range(idx + 1):
        sc = SC.make_scene(rng, kcfg)
        Y, _ = SC.render(sc, ctx, rng, pick)
    return sc, Y


def read_rows(path):
    num = lambda s: None if s == "" else float(s)
    with open(path, encoding="utf-8-sig") as fh:
        R = [r for r in csv.DictReader(l for l in fh if l.strip())]
    rows = {"g": [], "n": []}
    for r in R:
        base = {"t": float(r["t"]), "self": r["self"] == "1", "truth_t": num(r["truth"])}
        for key, pre in (("g", "gevd"), ("n", "net")):
            rows[key].append({**base, "out": {"纯声学": {"talker": num(r[f"{pre}_acoustic"])}, "高帧率档常开": {"talker": num(r[f"{pre}_camera"])}}})
    return R, rows


def check(sc, R):
    """核对与模型无关的列。返回不一致的条数和前几条说明。"""
    part = [p for p in sc.persons if p.role == "partner"]
    bad = []
    for r in R:
        t = float(r["t"]); k = min(RC.time_frame(t), sc.T - 1)
        selfsp = P.self_block(sc, k, 0.0); tgt = int(sc.target[k])
        truth = "" if selfsp or tgt < 0 else f"{float(sc.az_head(sc.persons[tgt])[k]):.0f}"
        exp = {"self": str(int(selfsp)), "truth": truth}
        exp.update({"ABCDEFG"[i]: (f"{float(sc.az_head(p)[k]):.0f}" if p.speaking[k] else "") for i, p in enumerate(part)})
        for c, v in exp.items():
            if r.get(c, "") != v:
                bad.append(f"t={t:.2f} 列 {c}：表格 {r.get(c, '')!r}，重新合成 {v!r}")
    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rows", required=True); ap.add_argument("--kind", required=True, choices=list(OFFSET))
    ap.add_argument("--seed", type=int, default=7); ap.add_argument("--idx", type=int, default=0)
    ap.add_argument("--label", default="小模型 xs（0.22 M）"); ap.add_argument("--out-dir", required=True)
    ap.add_argument("--audio-rms", default="", help="服务器上声音文件左右声道的 RMS，逗号分隔")
    ap.add_argument("--modes", default="纯声学 高帧率档常开"); ap.add_argument("--fps", type=int, default=12)
    ap.add_argument("--no-video", action="store_true")
    a = ap.parse_args()
    os.makedirs(a.out_dir, exist_ok=True)
    R, rows = read_rows(a.rows)
    sc, Y = scene(a.kind, a.seed, a.idx)
    bad = check(sc, R)
    print(f"核对与模型无关的列：{len(R)} 行，不一致 {len(bad)} 处")
    if bad:
        print("\n".join(bad[:10])); sys.exit("场景与服务器不一致，已停止（种子、代码版本或语音数据不同）")
    wav = os.path.join(a.out_dir, f"声音_{a.kind}.wav"); N.write_audio(Y, wav)
    import wave
    w = wave.open(wav); x = np.frombuffer(w.readframes(w.getnframes()), "<i2").reshape(-1, 2) / 32767.0
    rms = np.sqrt((x ** 2).mean(0)); print("本地声音左右声道 RMS：" + ", ".join(f"{v:.5f}" for v in rms))
    if a.audio_rms:
        ref = np.array([float(v) for v in a.audio_rms.split(",")])
        if np.max(np.abs(rms - ref) / ref) > 1e-3:
            sys.exit(f"声音与服务器不一致（服务器 {ref}，本地 {rms.round(5)}），已停止")
        print("声音与服务器一致")
    N.plot(a.kind, sc, rows["g"], rows["n"], a.label, os.path.join(a.out_dir, f"时间方位图_{a.kind}.png"))
    if not a.no_video:
        for m in a.modes.split():
            v = N.make_video(a.kind, sc, rows["g"], rows["n"], a.label, m, wav, os.path.join(a.out_dir, f"演示视频_{a.kind}_{N.MODE_TAG[m]}"), a.fps)
            print("视频：", v)
    os.remove(wav)
    print("完成")


if __name__ == "__main__":
    main()
