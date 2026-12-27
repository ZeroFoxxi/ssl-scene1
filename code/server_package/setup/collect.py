# -*- coding: utf-8 -*-
"""把训练好的模型和结果从原来的工作目录复制进 ssl_code/，并写出 ssl_code/MODELS.txt。
只读原目录；只往 ssl_code/ 里写；已有的文件不覆盖；没训完的模型（还没有测试结果）不复制。
用法：python3 collect.py <原来的 code 文件夹> <ssl_code 文件夹>"""
import glob, json, os, shutil, sys
OLD, NEW = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
if not os.path.isdir(os.path.join(OLD, "ssl_baseline")): sys.exit("第一个路径里没有 ssl_baseline")
if not os.path.exists(os.path.join(NEW, "selfcheck.py")) or os.path.realpath(OLD).startswith(os.path.realpath(NEW)): sys.exit("第二个路径不是解压出来的 ssl_code")
if shutil.disk_usage(NEW).free < 2e9: sys.exit("剩余空间不足 2 GB，已停止，什么都没有复制")
LIMIT, total, n_copy, n_skip = 500e6, 0, 0, 0
# 项目，模型名开头，测试结果文件，一起带走的汇总结果
PROJ = [("ssl_baseline", "会议中屏", ("crnn_2spk_", "ipdnet2_", "crnn_meeting_", "crnn_general_"), "nn_test_results_%s.json",
         ("two_speaker_server*.txt", "two_speaker_analysis*", "ipdnet2*redecide*", "meeting_compare.txt", "server_models_realman.txt", "summary_*.txt")),
        ("earbud_ssl", "耳机", ("earbud_crnn_",), "earbud_nn_test_%s.json",
         ("earbud_v4*.txt", "earbud_v4*.json", "earbud_v5*.txt", "earbud_v5*.json", "earbud_onset.*", "earbud_cam.*", "earbud_120k.*", "earbud_more.*", "scene60_net*.txt", "scene60_net*.json"))]


def cp(src, dst):
    global total, n_copy, n_skip
    if os.path.exists(dst):
        n_skip += 1; return
    s = os.path.getsize(src)
    if total + s > LIMIT:
        sys.exit("要复制的文件超过 500 MB，已停止：" + os.path.basename(src))
    os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy2(src, dst); total += s; n_copy += 1


def score(proj, d):
    if proj == "earbud_ssl":
        v = [x["小网络（纯声学）"]["acc10"] for x in d["by_cond"].values()]
        return "只用声音 %.1f%%（4 个场景平均）" % (100 * sum(v) / len(v))
    if "平均" in d.get("test", {}):
        r = d["test"]["平均"]; return "新发言人 %.1f%%，抢话两人都对 %.1f%%" % (100 * r["四种条件平均"], 100 * r["抢话：两人都对"])
    if "test_acc10" in d:
        return "单人版，新发言人 %.1f%%" % (100 * d["test_acc10"]["平均|四种条件平均"])
    return "见结果文件"


L = ["模型和结果一览（误差不超过 10° 的比例，仿真测试集；每行一次训练）", "IPDnet2 为原判决规则的结果，按轨迹重新判决的结果见 out/ipdnet2*redecide.txt。", ""]
for proj, zh, heads, res, extra in PROJ:
    L.append("[%s] code/%s/work/models/" % (zh, proj)); unfinished = []
    for m in sorted(glob.glob(os.path.join(OLD, proj, "work", "models", "*.pt"))):
        n = os.path.basename(m)[:-3]; r = os.path.join(OLD, proj, "out", res % n)
        if not n.startswith(heads) or "check" in n or (n.startswith("crnn_general_") and not n.endswith("_ft")): continue
        if n.endswith("_ft"): r = m[:-3] + ".json"                     # 实录微调的模型：说明文件在模型旁边
        if not os.path.exists(r): unfinished.append(n); continue
        try:
            d = json.load(open(r, encoding="utf-8"))
        except ValueError:                                             # 正在写，下次再取
            unfinished.append(n); continue
        cp(m, os.path.join(NEW, "code", proj, "work", "models", n + ".pt"))
        cp(r, os.path.join(NEW, "code", proj, "work" + os.sep + "models" if n.endswith("_ft") else "out", os.path.basename(r)))
        if os.path.exists(m[:-3] + ".json"): cp(m[:-3] + ".json", os.path.join(NEW, "code", proj, "work", "models", n + ".json"))
        p = d.get("params"); L.append("  %-40s %s  %s" % (n, "%.2f M" % (p / 1e6) if p else "      ", "用 RealMAN 真实录音微调" if n.endswith("_ft") else score(proj, d)))
    if unfinished: L.append("  还没有测试结果，没有复制：" + "，".join(unfinished))
    for e in extra:
        for f in sorted(glob.glob(os.path.join(OLD, proj, "out", e))):
            if os.path.isfile(f) and os.path.getsize(f) < 5e6: cp(f, os.path.join(NEW, "code", proj, "out", os.path.basename(f)))
    L.append("")
s = "\n".join(L); print(s)
open(os.path.join(NEW, "MODELS.txt"), "w", encoding="utf-8").write(s + "\n")
print("复制 %d 个文件，共 %.0f MB；已存在、没有覆盖的 %d 个。" % (n_copy, total / 1e6, n_skip))
