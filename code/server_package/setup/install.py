# -*- coding: utf-8 -*-
"""一条命令装好代码包并写出报告（打包后是 zip 里的 __main__.py，所以可以直接运行 zip）。
用法：python3 ssl_server.zip [项目文件夹]      项目文件夹是 code/ 的上一层；不写就自动找
做五件事：① 看排队任务 ② 把 ssl_code/ 解压到 code/ 旁边 ③ 收进训好的模型和结果 ④ 自检 ⑤ 盘点原目录
只新建 ssl_code/ 和当前文件夹下的“服务器报告.txt”；不改、不删原有文件，不停任何进程，不用显卡。"""
import array, getpass, glob, os, re, shutil, socket, subprocess, sys, tempfile, time, wave, zipfile
MARK, REPORT = os.path.join("code", "ssl_baseline", "work", "queue"), "服务器报告.txt"
HERE, ZIP = os.getcwd(), os.path.abspath(sys.argv[0])
if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ENV = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1", CUDA_VISIBLE_DEVICES="")


def find_root():
    """从当前文件夹往上三层找，再到用户主目录找；返回 code/ 的上一层。"""
    if len(sys.argv) > 1:
        r = os.path.abspath(sys.argv[1]); return r if os.path.isdir(os.path.join(r, MARK)) else None
    tops, d = [HERE], HERE
    for _ in range(3):
        d = os.path.dirname(d)
        if d != os.path.dirname(d): tops.append(d)
    for t in tops + [os.path.expanduser("~")]:
        try:
            p = subprocess.run(["find", t, "-maxdepth", "7", "-type", "d", "-path", "*/" + MARK], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=60).stdout
        except subprocess.TimeoutExpired as e:
            p = e.stdout or b""
        hit = [x for x in p.decode("utf-8", "replace").splitlines() if "/ssl_code/" not in x]
        if hit:
            return os.path.abspath(os.path.join(max(hit, key=os.path.getmtime), *[os.pardir] * 4))


def python_with_torch():
    """当前 Python 没有 PyTorch 时，用正在训练的进程所用的那个。"""
    c = [sys.executable]
    for p in glob.glob("/proc/[0-9]*"):
        try:
            if os.stat(p).st_uid == os.getuid() and re.search(rb"train_|run_scene60", open(p + "/cmdline", "rb").read()):
                e = open(p + "/cmdline", "rb").read().split(b"\0")[0].decode(); e = e if os.path.isabs(e) else os.readlink(p + "/exe")
                if "python" in os.path.basename(e) and e not in c: c.append(e)
        except OSError:
            pass
    for e in c:
        if subprocess.call([e, "-c", "import torch"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=ENV) == 0: return e
    return sys.executable


def run(cmd, cwd=None, limit=900):
    try:
        p = subprocess.run(cmd, cwd=cwd, env=ENV, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=limit)
        return p.returncode, p.stdout.decode("utf-8", "replace").rstrip()
    except subprocess.TimeoutExpired as e:
        return -1, (e.stdout or b"").decode("utf-8", "replace") + "\n超过 %d 分钟，已停止这一步" % (limit // 60)


def mask(s, root):
    """报告里不留路径、网址、用户名、机器名、IP 和工号。"""
    s = re.sub(r"https?://\S+", "***", s)
    for a in {root, os.path.realpath(root), HERE, os.path.realpath(HERE), os.path.expanduser("~")}:
        if len(a) > 3: s = s.replace(a, "***")
    s = re.sub(r"(?<![\w.*~%)-])/(?:[^\s/:,;\"'，；：（）()]+/)+([^\s/:,;\"'，；：（）()]*)", r"***/\1", s)      # 其他绝对路径只留最后一段
    s = re.sub(r"(?<![\w.-])[\w-]+(?:\.[\w-]+)*\.(?:com|net|org|cn|local|lan)(?![\w-])", "***", s)
    for a in {getpass.getuser(), socket.gethostname(), socket.gethostname().split(".")[0]}:
        if len(a) > 1: s = re.sub(r"(?<![A-Za-z0-9_])%s(?![A-Za-z0-9_])" % re.escape(a), "***", s)
    s = re.sub(r"(?<![\d.])\d{1,3}(?:\.\d{1,3}){3}(?![\d.])", "***", s)
    return re.sub(r"(?<![A-Za-z0-9])[A-Za-z]{1,3}\d{6,}(?![A-Za-z0-9])", "***", s)


def tail(f, n):
    return "\n".join(open(f, encoding="utf-8", errors="replace").read().splitlines()[-n:])


def video_data(out):
    """耳机演示视频用的数据表（每 0.25 s 一行）和左右声道声音大小，贴回后可以重画视频。"""
    s = []
    for name, kind in (("scene60_net", "turns"), ("scene60_net", "case2"), ("scene60_net_look", "case2_look")):
        f, a, rms = os.path.join(out, "%s_rows_%s.csv" % (name, kind)), os.path.join(out, "%s_audio_%s.wav" % (name, kind)), "没有声音文件"
        if not os.path.exists(f):
            s.append("--- %s：还没有数据表" % kind); continue
        if os.path.exists(a):
            with wave.open(a) as w: x = array.array("h", w.readframes(w.getnframes()))
            rms = ",".join("%.5f" % ((sum(v * v for v in x[c::2]) / max(len(x) // 2, 1)) ** 0.5 / 32767) for c in (0, 1))
        s.append("--- %s 生成于 %s 声音 RMS %s\n%s\n--- 完" % (kind, time.strftime("%m-%d %H:%M", time.localtime(os.path.getmtime(f))), rms, open(f, encoding="utf-8-sig").read().strip()))
    return "\n".join(s)


def main():
    print("1/5 找训练文件夹 …", flush=True)
    root = find_root()
    if not root: sys.exit("没找到训练文件夹（里面要有 %s）。可以指定：python3 %s <code 的上一层文件夹>" % (MARK, os.path.basename(ZIP)))
    old, new, base = os.path.join(root, "code"), os.path.join(root, "ssl_code"), os.path.join(root, "code", "ssl_baseline")
    if shutil.disk_usage(root).free < 3e9: sys.exit("剩余空间不足 3 GB，已停止，什么都没有写")
    T = tempfile.mkdtemp(prefix="ssl_setup_"); R = ["服务器报告　" + time.strftime("%Y-%m-%d %H:%M")]
    add = lambda t, s: R.extend(["", "########## " + t, s])
    try:
        print("2/5 放代码包 …", flush=True)
        z = zipfile.ZipFile(ZIP); z.extractall(T, [n for n in z.namelist() if n.startswith("ssl_code_setup/")])
        had = os.path.exists(new)
        if not had:
            z.extractall(root, [n for n in z.namelist() if n.startswith("ssl_code/")])
            for d, _, fs in os.walk(new):
                for f in fs:
                    if f.endswith(".sh"): os.chmod(os.path.join(d, f), 0o755)
        S = lambda n: os.path.join(T, "ssl_code_setup", n)
        print("3/5 收集训好的模型和结果 …", flush=True)
        c1, collect = run([sys.executable, S("collect.py"), old, new])
        print("4/5 自检（几分钟，不用显卡）…", flush=True)
        py = python_with_torch(); c2, check = run([py, os.path.join(new, "selfcheck.py")], cwd=new)
        print("5/5 盘点原目录 …", flush=True)
        _, inv = run([sys.executable, S("check_old.py"), old], limit=600)
    finally:
        shutil.rmtree(T, ignore_errors=True)
    head, _, queue = inv.partition("== 5 排队任务")
    st = {k: len(re.findall(r"^  \S+\s+%s" % k, queue, re.M)) for k in ("完成", "运行中", "等待", "失败", "中断", "跳过")}
    alive = "排队程序：运行中" in queue
    line = "排队任务：" + "，".join("%s %d" % x for x in st.items() if x[1]) + "；排队程序" + ("在运行" if alive else "没有在运行")
    add("1 排队任务", line + "\n" + queue.strip("\n"))
    w = os.path.join(base, "out", "summary_weekend.txt")
    add("2 汇总结果（summary_weekend.txt）", open(w, encoding="utf-8", errors="replace").read() if os.path.exists(w) else "没有这个文件；下面是 queue.sh status\n" + run(["bash", "server_kit/queue.sh", "status"], cwd=base)[1])
    logs = [f for f in glob.glob(os.path.join(base, "work", "logs", "queue_earbud_120k.log")) + sorted(glob.glob(os.path.join(old, "earbud_ssl", "work", "logs", "*120000*")) + glob.glob(os.path.join(old, "earbud_ssl", "work", "logs", "*120k*")), key=os.path.getmtime)[-3:]]
    add("3 耳机 12 万份数据的日志（每个最后 25 行）", "\n".join("--- %s\n%s" % (os.path.basename(f), tail(f, 25)) for f in logs) or "没有找到日志")
    add("4 代码包", ("ssl_code/ 原来就有，没有覆盖，只补了缺的模型和结果" if had else "ssl_code/ 已新建") + "\n" + collect)
    add("5 自检", check); add("6 原目录盘点", head.strip("\n")); add("7 耳机演示视频的数据", video_data(os.path.join(old, "earbud_ssl", "out")))
    out = os.path.join(HERE, REPORT)
    open(out, "w", encoding="utf-8").write(mask("\n".join(R), root) + "\n")
    print("\n================ 结果")
    print("代码包：" + ("已装好" if c1 == 0 else "收集模型时停下了，原因见报告") + "；自检" + ("全部通过" if c2 == 0 else "有没通过的，见报告"))
    print(line)
    if not alive and st["等待"]: print("还有任务没跑、排队程序停了。重新启动：到 code/ssl_baseline 下运行 bash server_kit/queue.sh")
    print("报告：当前文件夹里的 %s（%.0f KB），打开后全选复制贴回" % (REPORT, os.path.getsize(out) / 1e3))
    print("\n下面是填文档用的内部路径，只填在公司文档里，不要往外发：\n  代码包      " + new)
    m5 = [p for p in {HERE, os.path.join(HERE, "m5_onnx_compare"), os.path.join(os.path.dirname(HERE), "m5_onnx_compare")} if os.path.basename(p) == "m5_onnx_compare" and os.path.isdir(p)]
    for p in m5: print("  M5-TTS 推理 " + p)


if __name__ == "__main__":
    main()
