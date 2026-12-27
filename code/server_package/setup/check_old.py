# -*- coding: utf-8 -*-
"""只读盘点原来的工作目录：代码和仓库差在哪、模型、大文件夹、压缩包、排队状态。不写、不改、不删任何文件；不打印完整路径。
用法：python3 check_old.py <原来的 code 文件夹>"""
import glob, hashlib, json, os, re, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); OLD = os.path.abspath(sys.argv[1])
KNOWN = json.load(open(os.path.join(HERE, "known_versions.json"), encoding="utf-8"))          # 路径 → [[git 对象号, 日期], …]，最新的在最前
hide = lambda s: re.sub(r"[A-Za-z]{1,3}\d{6,}", "***", s)
SKIP = {"work", "out", "cache", "__pycache__", "data"}
if not os.path.isdir(os.path.join(OLD, "ssl_baseline")):
    sys.exit("这个文件夹里没有 ssl_baseline，路径不对")


def sha(p):
    b = open(p, "rb").read()
    return {hashlib.sha1(b"blob %d\0" % len(x) + x).hexdigest() for x in (b, b.replace(b"\r\n", b"\n"))}


def show(title, items, n=25):
    print("  %s：%d 个" % (title, len(items)))
    for i in items[:n]:
        print("    " + hide(i))
    if len(items) > n:
        print("    …… 另 %d 个" % (len(items) - n))


def size(p):
    n = s = 0
    for d, _, fs in os.walk(p):
        for f in fs:
            try:
                s += os.lstat(os.path.join(d, f)).st_size; n += 1
            except OSError:
                pass
    return s / 1e9, n


print("== 1 代码和仓库对比")
for proj in ("ssl_baseline", "earbud_ssl", "tts_llm"):
    base = os.path.join(OLD, proj)
    known = {k: v for k, v in KNOWN.items() if k.startswith(proj + "/")}
    if not os.path.isdir(base):
        print("%s：服务器上没有这个文件夹" % proj); continue
    same, older, changed, extra, seen = 0, [], [], [], set()
    for d, ds, fs in os.walk(base):
        ds[:] = [x for x in ds if x not in SKIP and not x.startswith(".")]
        for f in fs:
            if not f.endswith((".py", ".sh", ".txt", ".md", ".json")):
                continue
            p = os.path.join(d, f); r = os.path.relpath(p, OLD).replace(os.sep, "/")
            if r not in known:
                extra.append(r); continue
            seen.add(r); h = sha(p); hit = [t for x, t in known[r] if x in h]
            if known[r][0][0] in h: same += 1
            elif hit: older.append("%s（%s 的版本）" % (r, hit[0]))
            else: changed.append(r)
    print("%s：和最新版一致 %d 个" % (proj, same))
    show("旧版本", sorted(older)); show("内容和仓库任何一版都不同", sorted(changed))
    show("只在服务器上", sorted(extra)); show("服务器上缺", sorted(k for k in known if k not in seen))

print("== 2 文件夹大小")
rows = []
for p in glob.glob(os.path.join(OLD, "*", "")) + glob.glob(os.path.join(OLD, "*", "work", "*", "")) + glob.glob(os.path.join(OLD, "*", "pending*", "")) + glob.glob(os.path.join(OLD, "*", "server_kit", "pending*", "")):
    g, n = size(p); rows.append((g, n, os.path.relpath(p, OLD)))
for g, n, r in sorted(rows, reverse=True):
    if g >= 0.05 or "pending" in r or r.count(os.sep) == 0:
        print("  %7.2f GB %7d 个  %s" % (g, n, hide(r)))
print("  上一层的其他文件夹：" + "，".join(hide(x) for x in sorted(os.listdir(os.path.dirname(OLD))) if os.path.isdir(os.path.join(os.path.dirname(OLD), x))))
print("  剩余空间：%d GB" % (shutil.disk_usage(OLD).free / 1e9))

print("== 3 压缩包")
for d, ds, fs in os.walk(OLD):
    ds[:] = [x for x in ds if x not in {"librispeech", "LibriSpeech", "locata", "realman", "models", ".git"} and not x.startswith(("feat", "train_data"))]
    for f in sorted(fs):
        if f.endswith((".zip", ".tar.gz", ".tar")):
            print("  %8.1f MB  %s" % (os.path.getsize(os.path.join(d, f)) / 1e6, hide(os.path.relpath(os.path.join(d, f), OLD))))

print("== 4 模型")
for proj in ("ssl_baseline", "earbud_ssl"):
    ms = sorted(glob.glob(os.path.join(OLD, proj, "work", "models", "*.pt")))
    print("  %s：%d 个，共 %.0f MB" % (proj, len(ms), sum(os.path.getsize(m) for m in ms) / 1e6))
    print("    " + "，".join(hide(os.path.basename(m)[:-3]) for m in ms))

print("== 5 排队任务")
q, S = os.path.join(OLD, "ssl_baseline", "server_kit", "queue.txt"), os.path.join(OLD, "ssl_baseline", "work", "queue")
read = lambda f: open(f, encoding="utf-8", errors="replace").read().strip() if os.path.exists(f) else ""


def alive(pid):
    return pid.isdigit() and subprocess.call(["ps", "-p", pid], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) == 0


for l in read(q).splitlines():
    if not l.strip() or l.lstrip().startswith("#"):
        continue
    n = l.split("|")[0]; rc, pid = read(os.path.join(S, n + ".rc")), read(os.path.join(S, n + ".pid"))
    st = {"0": "完成", "跳过": "跳过"}.get(rc, "失败") if rc else "运行中" if alive(pid) else "中断" if pid else "等待"
    print("  %-24s %s %s" % (n, st, read(os.path.join(S, n + ".end")) or read(os.path.join(S, n + ".start"))))
print("  排队程序：" + ("运行中" if alive(read(os.path.join(OLD, "ssl_baseline", "work", "logs", "queue.pid"))) else "没有运行"))
