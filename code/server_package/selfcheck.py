# -*- coding: utf-8 -*-
"""代码包自检：① Python 包；② 两套单元测试；③ 逐个加载模型并跑一次前向。只用 CPU，不改动任何文件。
用法：python3 selfcheck.py [--no-tests]"""
import glob, importlib, os, subprocess, sys, time
ROOT = os.path.dirname(os.path.abspath(__file__))
M, E = os.path.join(ROOT, "code", "ssl_baseline"), os.path.join(ROOT, "code", "earbud_ssl")
os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1"); sys.dont_write_bytecode = True
os.environ["CUDA_VISIBLE_DEVICES"] = ""
bad = 0

print("1/3 Python 包（Python %s）" % sys.version.split()[0])
for m in ("numpy", "scipy", "matplotlib", "pyroomacoustics", "soundfile", "torch"):
    try:
        print("  √ %s %s" % (m, getattr(importlib.import_module(m), "__version__", "")))
    except Exception as e:                                     # 缺包或版本不匹配都算没通过
        print("  × %s：%s: %s" % (m, type(e).__name__, str(e)[:120])); bad += 1

print("2/3 单元测试")
if "--no-tests" in sys.argv:
    print("  跳过")
else:
    procs = []
    for n, d in (("会议中屏", M), ("耳机", E)):
        procs.append((n, time.time(), subprocess.Popen([sys.executable, "tests/test_basic.py"], cwd=d, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)))
    for n, t0, p in procs:
        out = p.communicate()[0].decode("utf-8", "replace").strip().splitlines()
        ok = p.returncode == 0; bad += not ok
        print("  %s %s：%s" % ("√" if ok else "×", n, out[-1] if out else ""))
        if not ok:
            print("\n".join("      " + l for l in out[-12:]))

print("3/3 加载模型")
try:
    import torch
    torch.set_num_threads(4)
    sys.path[:0] = [M, E]
    from ssl_baseline import nn_doa, ipdnet2
    from earbud_ssl import nn_doa_bin
except Exception as e:
    print("  × 无法导入：%s: %s" % (type(e).__name__, str(e)[:160])); print("\n没有通过"); sys.exit(1)


def load(path):
    """按文件名和权重形状决定用哪个网络；返回 (网络, 一个形状正确的随机输入)。"""
    n = os.path.basename(path)[:-3]; c = torch.load(path, map_location="cpu")
    if n.startswith("ipdnet2"):
        m = ipdnet2.IPDnet2(n_mic=6, size=c["size"]); m.load_state_dict(c["state"])
        return m, torch.randn(1, 12, 256, 60)
    ch, frame, rnn = c["conv.0.weight"].shape, c["proj.weight"].shape, c["rnn.weight_ih_l0"].shape
    if n.startswith("earbud"):
        for s, k in nn_doa_bin.SIZES.items():
            if k["ch"][0] == ch[0] and k["d_frame"] == frame[0]:
                m = nn_doa_bin.CRNN(in_ch=ch[1], n_freq=224, **k); m.load_state_dict(c); return m, torch.randn(1, ch[1], 224, 61)
    cls = nn_doa.CRNN2 if any(k.startswith("out2.") for k in c) else nn_doa.CRNN
    for s, k in nn_doa.SIZES.items():
        if k["ch"][0] == ch[0] and k["d_frame"] == frame[0]:
            m = cls(in_ch=ch[1], **k); m.load_state_dict(c); return m, torch.randn(1, ch[1], 128, 92)
    raise ValueError("认不出网络大小")


files = sorted(glob.glob(os.path.join(M, "work", "models", "*.pt")) + glob.glob(os.path.join(E, "work", "models", "*.pt")))
if not files:
    print("  包里没有模型文件（只有代码）")
n_ok = 0
for f in files:
    n = os.path.basename(f)
    try:
        m, x = load(f); m.eval()
        with torch.no_grad():
            m(x)
        n_ok += 1; print("  √ %s（%.2f M 参数）" % (n, sum(p.numel() for p in m.parameters()) / 1e6))
    except Exception as e:
        bad += 1; print("  × %s：%s: %s" % (n, type(e).__name__, str(e)[:160]))
print("\n全部通过" if not bad else "\n有 %d 项没有通过" % bad)
sys.exit(1 if bad else 0)
