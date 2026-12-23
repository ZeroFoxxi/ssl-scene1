# -*- coding: utf-8 -*-
"""会议中屏各方法放在一张表里（同一个仿真固定测试集，800 个样本，开口后 0.5 s 判决，误差 ≤10° 算对）。
运行（在 code/ssl_baseline 下）：python3 server_kit/compare_meeting.py      同时写到 out/meeting_compare.txt"""
import glob, json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(ROOT)
C = ["C1 换人", "C2 抢话", "C3 远端扬声器", "C4 空调噪声"]
p = lambda v: f"{v * 100:.1f}%"
L = ["会议中屏方法对比：仿真固定测试集 800 个样本，开口后 0.5 s 判决，误差 ≤10° 的比例", "", "[新发言人] 换人 / 抢话 / 远端扬声器 / 空调噪声 | 平均"]
b = json.load(open("out/test_baselines.json", encoding="utf-8"))
for k in ("SRP-PHAT | 0.5s", "GEVD-MUSIC | 0.5s"):
    L.append(f"  {k[:-7]}：" + " / ".join(p(b[k]["平均|" + c]) for c in C) + " | " + p(b[k]["平均|四种条件平均"]))
two = []
for f in sorted(glob.glob("out/nn_test_results_*.json")):
    d = json.load(open(f, encoding="utf-8")); n = os.path.basename(f)[16:-5]
    if "test_acc10" in d and n.startswith("crnn_meeting"):
        r = {c: d["test_acc10"]["平均|" + c] for c in C}; avg = d["test_acc10"]["平均|四种条件平均"]
    elif "test" in d and "平均" in d["test"]:
        r = d["test"]["平均"]; avg = r["四种条件平均"]; two.append((n, d, r))
    else:
        continue
    L.append(f"  {n}（{d['params'] / 1e6:.2f} M）：" + " / ".join(p(r[c]) for c in C) + " | " + p(avg))
L += ["", "[两人抢话] 两人都对 | 检出第二个人 | 上一位方位正确 | 误报第二个人（换人 / 远端扬声器 / 空调噪声）| 训练分钟"]
for n, d, r in two:
    e = r["非抢话：误报第二个人"]
    L.append(f"  {n}：{p(r['抢话：两人都对'])} | {p(r['抢话：检出第二个人'])} | {p(r['抢话：上一位方位正确'])} | " + " / ".join(p(e[c]) for c in C if c in e) + f" | {d['train_minutes']}")
s = "\n".join(L); print(s); open("out/meeting_compare.txt", "w", encoding="utf-8").write(s + "\n")
