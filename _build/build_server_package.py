"""服务器代码包：把仓库里两个声源定位项目和 TTS 的代码、说明文档打成一个 zip。

用法：python _build/build_server_package.py <输出 zip>
内容：ssl_code/（给同事取的干净代码包）+ ssl_code_setup/（盘点、收集脚本）+ __main__.py（安装脚本）
服务器上直接运行 zip：python3 <zip>，会自动找到训练文件夹、装好代码包、收模型、自检并写出“服务器报告.txt”。
取的是已提交的版本（HEAD 和 origin/tts-llm），所以先提交再打包。
"""
import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TTS = "origin/tts-llm"
OUT_KEEP = {"code/ssl_baseline/out/test_baselines.json"}  # 对比表要读的经典方法结果
DROP = re.compile(r"code/ssl_baseline/server_kit/(digest(_all)?\.sh|queue\.txt)$|\.png$")
DOCS = {"meeting_model.docx": "01_场景一_摄像头声源定位/会议中屏声源定位_模型说明（训练数据与代码来源）.docx",
        "earbud_model.docx": "02_耳机声源定位/HiFocus Bud耳机声源定位_模型说明（训练数据与代码来源）.docx",
        "m5_tts_model.docx": "03_语音合成TTS/M5-TTS_模型说明（测试数据与代码来源）.docx"}
# 指向包外文件的句子：(文件, 原文正则, 换成)
FIX = [(r"README\.md$", r"全部工作和成果的对照见仓库根目录 `00_工作总览\.md`。", "总说明见最外层的 `README.md`。"),
       (r"earbud_ssl/README\.md$", r"，说明见 `02_[^`]*`(?:、`[^`]*`)*", ""),
       (r"earbud_ssl/README\.md$", r"结果与解读见 `02_[^`]*`(?:、`[^`]*`)*。", ""),
       (r"chotu/README\.md$", r"结果见 `03_[^`]*`。", ""),
       (r"listening_test/README\.md$", r"产出：`03_[^\n]*\n", ""),
       (r"quant/README\.md$", r"试听网页：`03_[^`]*`", ""),
       (r"tts_llm/m5/server_kit/README\.md$", r"：<https://github\.com/ZeroFoxxi/[^>]*>", "：m5-server-all.zip"),
       (r"tts_llm/chotu/gen_samples\.py$", r"其中女声长指令、男声问候放在 03_TTS大模型/选型调研/Chotu试听/", "")]
BAN = re.compile(r"mentor|claude|codeagent|令狐|yuxin|ZeroFoxxi|gmail|0[123]_(场景一|耳机|语音|TTS)|00_工作总览|\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}(?!\d)|(?<!\\)\b[a-z]\d{8}\b", re.I)


def git(*a, text=True):
    return subprocess.run(["git", "-c", "core.quotepath=false", *a], cwd=ROOT, capture_output=True, check=True).stdout.decode("utf-8") if text else \
        subprocess.run(["git", *a], cwd=ROOT, capture_output=True, check=True).stdout


def known_versions():
    """每个代码文件出现过的全部版本（git 对象号 + 日期），最新的在最前。"""
    k = {}
    for ref, pre in (("HEAD", ("code/ssl_baseline/", "code/earbud_ssl/")), (TTS, ("code/tts_llm/",))):
        cur = {l.split("\t")[1] for l in git("ls-tree", "-r", ref, "--", *pre).splitlines()}
        day = ""
        for l in git("log", "--format=@%cs", "--raw", "--no-abbrev", "--no-renames", ref, "--", *pre).splitlines():
            if l.startswith("@"):
                day = l[1:]
            elif l.startswith(":"):
                meta, p = l.split("\t")
                new = meta.split()[3]
                if p in cur and "/out/" not in p and "/data/" not in p and set(new) != {"0"}:
                    v = k.setdefault(p[5:], [])
                    if new not in [x for x, _ in v]:
                        v.append([new, day])
    return k


def main():
    out = Path(sys.argv[1])
    files = {}
    for ref, pre in (("HEAD", ("code/ssl_baseline", "code/earbud_ssl")), (TTS, ("code/tts_llm",))):
        for p in git("ls-tree", "-r", "--name-only", ref, "--", *pre).splitlines():
            if DROP.search(p) or ("/out/" in p and p not in OUT_KEEP):
                continue
            files["ssl_code/" + p] = git("show", f"{ref}:{p}", text=False)
    sp = "code/server_package/"
    files["ssl_code/README.md"] = git("show", f"HEAD:{sp}README.md", text=False)
    files["ssl_code/selfcheck.py"] = git("show", f"HEAD:{sp}selfcheck.py", text=False)
    files["ssl_code/code/ssl_baseline/server_kit/queue.txt"] = git("show", f"HEAD:{sp}queue.txt", text=False)
    for n, src in DOCS.items():
        files[f"ssl_code/docs/{n}"] = git("show", f"HEAD:{src}", text=False)
    for pj in ("ssl_baseline", "earbud_ssl"):
        files.setdefault(f"ssl_code/code/{pj}/out/.keep", b"")
    for pat, a, b in FIX:
        n = 0
        for p in files:
            if p.startswith("ssl_code/code/") and re.search(pat, p):
                t, c = re.subn(a, b, files[p].decode("utf-8"))
                files[p] = t.encode("utf-8")
                n += c
        assert n, f"没有匹配到：{a}"
    for n in ("check_old.py", "collect.py"):
        files[f"ssl_code_setup/{n}"] = git("show", f"HEAD:{sp}setup/{n}", text=False)
    files["__main__.py"] = git("show", f"HEAD:{sp}setup/install.py", text=False)
    files["ssl_code_setup/known_versions.json"] = json.dumps(known_versions(), ensure_ascii=False).encode("utf-8")

    bad = [f"{p}:{i}: {l.strip()[:100]}" for p, b in files.items() if (p.startswith("ssl_code/") or p == "__main__.py") and p.endswith((".py", ".sh", ".md", ".txt", ".json", ".jsonl", ".bat"))
           for i, l in enumerate(b.decode("utf-8", "replace").splitlines(), 1) if BAN.search(l)]
    if bad:
        sys.exit("有不该出现的内容：\n" + "\n".join(bad[:30]))
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(files):
            i = zipfile.ZipInfo(p, (2026, 12, 27, 12, 0, 0))
            i.compress_type = zipfile.ZIP_DEFLATED
            i.external_attr = (0o755 if p.endswith(".sh") else 0o644) << 16
            z.writestr(i, files[p])
    print(f"{out.name}：{len(files)} 个文件，{out.stat().st_size / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
