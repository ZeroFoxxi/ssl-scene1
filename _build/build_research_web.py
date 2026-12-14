# -*- coding: utf-8 -*-
"""把"调研报告（从大往小）"四份 md 合成一个网页（发布用）和一份 PDF（离线看）。

md 是唯一来源：改结论只改 md，再运行本脚本。
输出：
  _build/web/research_report.html          网页源文件，图片路径为 figures/xxx.png（发布时随页上传）
  01_场景一_摄像头声源定位/调研报告（从大往小）/调研报告（从大往小）.pdf
运行：python _build/build_research_web.py
"""
import os
import re
import html
import subprocess
import markdown
from bs4 import BeautifulSoup

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOC_DIR = os.path.join(ROOT, "01_场景一_摄像头声源定位", "调研报告（从大往小）")
WEB_OUT = os.path.join(ROOT, "_build", "web", "research_report.html")
PDF_OUT = os.path.join(DOC_DIR, "调研报告（从大往小）.pdf")

DOCS = [
    ("value", "①", "价值", "01_为什么做与价值.md"),
    ("comp", "②", "竞品", "02_竞品（对照 mentor 要求）.md"),
    ("acad", "②b", "学术对照", "02b_学术界对照（4 · 6 麦能做到多准）.md"),
    ("array", "③", "阵列", "03_阵列（4 · 6 麦怎么摆）.md"),
    ("place", "③b", "摆放对算法的影响", "03b_麦克风摆放对定位算法的影响（6 麦以内代表性论文）.md"),
    ("plan", "④", "算法与波束选型", "04_算法与波束选型（选哪个、为什么）.md"),
    ("doa", "④b", "典型 DOA 结构", "05_典型DOA结构（代表性论文）.md"),
    ("nbf", "④c", "神经网络波束", "06_神经网络波束与多通道增强（代表性论文）.md"),
]

# 首屏"从大往小"阶梯：每层一句结论（与各 md 的"一句话"一致）
LADDER = [
    ("value", "①", "为什么做", "远端看不清谁在说话；听声找人、摄像头对准，已是同类会议产品的常见卖点。指标：误差 ±5°，换人后 1 s 内给出新方向。", "done"),
    ("comp", "②", "竞品", "会议中屏用 6–24 麦（中位数 10），能看出摆法的多为横向线阵、摄像头居中（量产机孔位未公开）；跟人靠“声音给方向 + 视觉取景”；公开精度只有思必驰 ±5°、讯飞 ±10°。", "done"),
    ("acad", "②b", "学术对照", "同样 4–6 麦、一人说话：学术界实录约 2–4.4°、仿真 1–2°，与 ±5° 同量级或更好；两人同时说、只用仿真训练时升到约 8–15°。", "done"),
    ("array", "③", "阵列", "倾向 6 麦横向线阵（证据中等），孔径约 17.5 cm（间距 3.5 cm）；测向上下边框皆可，上边框要用人脸高度补偿仰角；装哪边还取决于扬声器位置【待确认】。", "done"),
    ("place", "③b", "摆放对算法", "孔径、安装高度（仰角）、麦克风坐标准确度影响最大；形状和 4 → 6 麦单人时在 1° 量级，两人同时说和实录上影响明显。经典方法怕坐标误差，神经网络怕换阵列 / 换安装。", "done"),
    ("plan", "④", "算法选型", "当前原型用我们的小网络（RealMAN 实录 87%）；主候选 IPDnet2-Tiny（同时输出两个声源，0.5 M 参数）按 6 麦线阵重训后同条件对比再定；基线 GEVD-MUSIC、SRP-PHAT。", "done"),
    ("doa", "④b", "典型 DOA 结构", "三族八类：经典空间谱（SRP-PHAT、GEVD-MUSIC）、网络直接学方向（相位图 CNN、GCC 似然谱、Cross3D、我们的 CRNN）、网络学直达声相位差再按几何算（SRP-DNN、IPDnet 系列）；最后一族实录最好、能出两个声源、IPDnet2-Tiny 只有 0.5 M 参数。", "done"),
    ("nbf", "④c", "神经网络波束", "五种接法：掩码 + MVDR、网络估权重、端到端、方向引导可转向、经典波束 + 单通道小网络。公开多通道模型 1–4 M 参数、4–15 G 乘加/s，比端侧目标大；端侧量级的只有单通道小网络（GTCRN 4.8 万参数）。首选：测向 → 经典波束 → 小网络后置。", "done"),
    ("plan", "⑤", "波束选型", "5 个预设波束按测向切换（可转向），升级加稳健 MVDR；与测向共用 6 麦线阵，回声残留大时再加环形拾音。", "done"),
]

OPEN_ITEMS = [
    "±5° / ±10° 的测试条件公开查不到：按自定测试（1–5 m、安静和噪声）报平均误差和 5° / 10° 内比例",
    "典型算法论文自己选：IPDnet、GCC-PHAT + 小网络，基线 SRP-PHAT",
    "量化位宽查不到：用我们的 CRNN 自己测 8 比特和 4 比特（算法层）",
    "量产孔位：在浏览器查视频条的 FCC 内部照片；不影响阵列结论",
    "人脸仰角：用人脸框像素位置和摄像头视场角自己算，与视觉同事对齐坐标系",
]

KEY_PAPERS = [
    ("IPDnet", "IEEE/ACM TASLP 2024", "https://arxiv.org/abs/2405.07021", "表 III、表 V", "4 / 6 麦、线阵 / 环形的误差对比；算法层首选候选"),
    ("RealMAN", "NeurIPS 2024", "https://arxiv.org/abs/2406.19959", "第 4.2 节表 5", "只用仿真训练，实录 5° 内准确率 89.2% → 60.4%"),
    ("SSLR", "ICRA 2018", "https://arxiv.org/abs/1711.11565", "表 III", "4 麦实录：一人约 4°，两人同时约 9°；方法简单"),
]

TAG_CLASS = {"判断": "j", "估算": "j", "待确认": "q", "论文": "p", "事实": "p", "竞品": "c", "几何": "g", "仿真": "s"}


def tagify(s):
    def rep(m):
        inner = m.group(1)
        key = re.split(r"[：:，、 ]", inner)[0]
        return f'<span class="tag t-{TAG_CLASS.get(key, "j")}">{inner}</span>'
    return re.sub(r"【([^】]{1,60})】", rep, s)


def convert(path, fig_prefix, for_print):
    text = open(path, encoding="utf-8").read().replace("../../figures/", fig_prefix)
    # Python-Markdown 要求列表前空一行、嵌套缩进 4 格；仓库里的 md 按 GitHub 习惯写（不空行、缩进 2 格）
    text = re.sub(r"(?m)^(  )+(?=[-*] |\d+\. )", lambda m: "    " * (len(m.group(0)) // 2), text)
    text = re.sub(r"(?m)^((?![ \t]*(?:[-*] |\d+\. |\|)).*\S.*)\n(?=[-*] |\d+\. )", r"\1\n\n", text)
    soup = BeautifulSoup(markdown.markdown(text, extensions=["tables", "sane_lists"]), "html.parser")
    h1 = soup.find("h1")
    title = re.sub(r"^\d+b?\s*", "", h1.get_text())
    title = re.sub(r"（20\d\d-\d\d-\d\d）$", "", title).strip()
    h1.decompose()

    for t in soup.find_all("table"):
        heads = [th.get_text(strip=True) for th in t.find_all("th")]
        for tr in (t.tbody.find_all("tr") if t.tbody else []):
            for i, td in enumerate(tr.find_all("td")):
                td["data-l"] = heads[i] if i < len(heads) else ""
        if len(heads) >= 4:
            t["class"] = "stack"
        t.wrap(soup.new_tag("div", attrs={"class": "scroll"}))

    for img in soup.find_all("img"):
        p = img.parent
        fig = soup.new_tag("figure")
        cap = soup.new_tag("figcaption")
        cap.string = img.get("alt", "")
        new_img = soup.new_tag("img", src=img["src"], alt=img.get("alt", ""))
        if not for_print:
            new_img["loading"] = "lazy"
        fig.append(new_img)
        fig.append(cap)
        if p.name == "p" and len(p.find_all("img")) == 1 and not p.get_text(strip=True):
            p.replace_with(fig)
        else:
            img.replace_with(fig)

    for h2 in soup.find_all("h2"):
        name = h2.get_text(strip=True)
        if name not in ("一句话",) and "来源" not in name:
            continue
        nodes = []
        sib = h2.next_sibling
        while sib is not None and getattr(sib, "name", None) not in ("h2",):
            if name == "一句话" and getattr(sib, "name", None) == "figure":
                break
            nodes.append(sib)
            sib = sib.next_sibling
        if name == "一句话":
            box = soup.new_tag("div", attrs={"class": "key"})
            lab = soup.new_tag("div", attrs={"class": "keylab"})
            lab.string = "一句话"
            box.append(lab)
        else:
            box = soup.new_tag("details")
            if for_print:
                box["open"] = ""
            summ = soup.new_tag("summary")
            summ.string = name
            box.append(summ)
        h2.insert_before(box)
        for n in nodes:
            box.append(n.extract())
        h2.decompose()
    return title, tagify(str(soup))


CSS = """
/* VOICE work：给自己和 mentor 读的调研报告
   IDEA mentor 要求的“从大往小”：价值 → 竞品 → 学术 → 阵列 → 算法，层层收窄
   PICTURE 首屏一条逐层收窄的阶梯，每层一句结论和状态
   COLOUR 白底、墨色，海军蓝 #134074 为主（与图表、表头一致），橙色只标待确认，绿色标已完成
   TYPE 系统中文黑体，标题 40px，正文 16px
   LAYOUT 顶部细导航；首屏标题 + 阶梯 + 待确认；下面四节依次展开 */
:root{color-scheme:light dark;--bg:light-dark(#ffffff,#0e1420);--ink:light-dark(#14202e,#e6ebf2);--mut:light-dark(#5a6675,#9aa6b5);--navy:light-dark(#134074,#8db4e2);--navybg:light-dark(#eaf2f8,#172235);--line:light-dark(#d9e1ea,#2a3546);--org:light-dark(#b85c00,#f5a742);--orgbg:light-dark(#fff1e0,#3a2a14);--grn:light-dark(#1f7a6e,#5cc8b8);--card:light-dark(#f6f8fb,#141c2a)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
body{background:var(--bg);color:var(--ink);font:16px/1.7 "PingFang SC","Microsoft YaHei","Noto Sans CJK SC","Noto Sans SC","Source Han Sans SC",sans-serif;margin:0;overflow-x:clip}
body::before{content:"";position:fixed;top:0;left:0;right:0;height:env(safe-area-inset-top,0px);background:var(--bg);z-index:20}
.wrap{max-width:1080px;margin:0 auto;padding-left:max(5vw,16px,env(safe-area-inset-left,0px));padding-right:max(5vw,16px,env(safe-area-inset-right,0px))}
nav{position:sticky;top:env(safe-area-inset-top,0px);z-index:10;background:color-mix(in srgb,var(--bg) 92%,transparent);backdrop-filter:blur(6px);border-bottom:1px solid var(--line)}
nav .wrap{display:flex;gap:4px;flex-wrap:nowrap;overflow-x:auto;scrollbar-width:none;padding-block:8px;align-items:center}
nav a{color:var(--ink);text-decoration:none;padding:6px 10px;border-radius:6px;font-size:14px;white-space:nowrap}
nav a:hover{background:var(--navybg)}
nav b{color:var(--navy);margin-right:8px;font-size:14px}
header{padding-block:40px 24px}
h1.top{font-size:clamp(30px,4.6vw,42px);line-height:1.15;letter-spacing:-.01em;margin:0 0 12px}
.lede{font-size:18px;max-width:46em;margin:0;color:var(--ink)}
.meta{color:var(--mut);font-size:14px;margin-top:10px}
.ladder{margin:28px 0 8px;display:grid;gap:8px}
.step{width:var(--w,100%);display:grid;grid-template-columns:64px minmax(0,1fr) auto;gap:14px;align-items:center;background:var(--navy);color:#fff;border-radius:8px;padding:14px 16px;text-decoration:none}
.step.todo{background:var(--card);color:var(--ink);border:1px dashed var(--line)}
.step .n{font-size:26px;font-weight:700;text-align:center}
.step .t{font-weight:700;font-size:17px}
.step .c{font-size:15px;line-height:1.55;opacity:.95}
.chip{font-size:13px;padding:2px 10px;border-radius:99px;white-space:nowrap;background:rgba(255,255,255,.18)}
.todo .chip{background:var(--orgbg);color:var(--org)}
.side{display:grid;grid-template-columns:minmax(0,1.2fr) minmax(0,1fr);gap:16px;margin-top:20px}
.panel{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:16px 18px}
.panel h3{margin:0 0 8px;font-size:16px}
.panel ul{margin:0;padding-left:20px}
.panel li{margin:4px 0;font-size:15px}
.panel a{color:var(--navy)}
section.doc{border-top:1px solid var(--line);padding-block:36px 12px;scroll-margin-top:56px}
.dochead{display:flex;gap:14px;align-items:baseline;margin-bottom:12px}
.badge{background:var(--navy);color:var(--bg);font-weight:700;border-radius:6px;padding:2px 10px;font-size:18px}
section.doc h2.dt{font-size:clamp(24px,3.4vw,32px);line-height:1.25;margin:0}
section.doc h2{font-size:21px;margin:34px 0 10px;line-height:1.35}
section.doc h3{font-size:17px;margin:24px 0 8px}
section.doc p,section.doc li{max-width:52em}
.key{background:var(--navybg);border-left:4px solid var(--navy);border-radius:0 8px 8px 0;padding:14px 18px;margin:8px 0 20px}
.key p:first-of-type{margin-top:4px}
.keylab{font-size:13px;color:var(--navy);font-weight:700}
.scroll{overflow-x:auto;margin:12px 0 18px}
table{border-collapse:collapse;width:100%;font-size:14.5px;line-height:1.55}
th{background:#134074;color:#fff;text-align:left;padding:8px 10px;font-weight:700;white-space:nowrap}
td{padding:8px 10px;border-bottom:1px solid var(--line);vertical-align:top}
tbody tr:nth-child(odd) td{background:var(--navybg)}
figure{margin:18px 0 24px;background:#fff;border:1px solid var(--line);border-radius:8px;padding:10px}
figure img{display:block;width:100%;height:auto}
figcaption{color:#5a6675;font-size:13px;margin-top:6px}
code{font-size:13.5px;background:var(--card);padding:1px 5px;border-radius:4px;overflow-wrap:anywhere}
details{margin:24px 0;border:1px solid var(--line);border-radius:8px;padding:10px 16px}
summary{cursor:pointer;font-weight:700}
details li,details p{font-size:14px}
.tag{font-size:12.5px;padding:1px 7px;border-radius:4px;margin:0 2px;font-weight:600;box-decoration-break:clone;-webkit-box-decoration-break:clone}
.t-j{background:var(--orgbg);color:var(--org)}
.t-q{background:var(--orgbg);color:var(--org);border:1px solid var(--org)}
.t-p,.t-c,.t-g{background:var(--navybg);color:var(--navy)}
.t-s{background:light-dark(#e3f4f1,#14302c);color:var(--grn)}
footer{color:var(--mut);font-size:13px;padding-block:24px 40px;border-top:1px solid var(--line);margin-top:24px}
@media(max-width:720px){.step{width:100%}.side{grid-template-columns:minmax(0,1fr)}.step{grid-template-columns:44px minmax(0,1fr)}.step .chip{grid-column:2;justify-self:start}}
@media(max-width:600px){table{font-size:13px}th,td{padding:6px 4px}.stack thead{display:none}.stack tr{display:grid;padding-block:10px;border-bottom:1px solid var(--line)}.stack td{display:grid;grid-template-columns:6.5em minmax(0,1fr);gap:10px;border:0}.stack td::before{content:attr(data-l);color:var(--mut);font-size:12px}}
@media print{nav{display:none}body{font-size:12.5px}section.doc{break-before:page}figure{break-inside:avoid}.step{break-inside:avoid}tr{break-inside:avoid}:root{color-scheme:light}}
"""


def build(fig_prefix, for_print):
    secs = []
    for sid, num, short, fn in DOCS:
        title, body = convert(os.path.join(DOC_DIR, fn), fig_prefix, for_print)
        secs.append(f'<section class="doc" id="{sid}"><div class="wrap"><div class="dochead"><span class="badge">{num}</span>'
                    f'<h2 class="dt">{html.escape(title)}</h2></div>{body}</div></section>')
    steps = []
    for sid, num, name, concl, st in LADDER:
        w = 100 - 6 * len(steps)
        chip = "已完成" if st == "done" else "未开始"
        tag = "a" if sid else "div"
        href = f' href="#{sid}"' if sid else ""
        steps.append(f'<{tag} class="step {st}"{href} style="--w:{w}%"><span class="n">{num}</span>'
                     f'<span><span class="t">{name}</span><br><span class="c">{html.escape(concl)}</span></span>'
                     f'<span class="chip">{chip}</span></{tag}>')
    nav = "".join(f'<a href="#{sid}">{num} {short}</a>' for sid, num, short, _ in DOCS)
    opens = "".join(f"<li>{html.escape(x)}</li>" for x in OPEN_ITEMS)
    papers = "".join(f'<li><a href="{u}">{n}</a>（{v}）：看{where}。{html.escape(why)}</li>' for n, v, u, where, why in KEY_PAPERS)
    return f"""<title>会议室声源定位调研</title>
<meta name="claude:search" content="会议室摄像头声源定位的调研报告，按从大往小的顺序分为价值、竞品、学术界对照和麦克风阵列四层。首屏是一条逐层收窄的结论阶梯，下面每层有表格、图和来源。类似技术调研白皮书或选型报告。">
<meta name="claude:viewport-fit-sides" content="cover">
<style>{CSS}</style>
<nav><div class="wrap"><b>声源定位调研</b>{nav}</div></nav>
<header><div class="wrap">
<h1 class="top">会议室声源定位调研：从价值到选型</h1>
<p class="lede">会议中屏倾向 6 麦横向线阵、误差 ±5°：能看出摆法的带屏竞品多为横向线阵，学术界同样麦数在一人说话时能做到约 2–4.4°，难点在两人同时说话、远距离和压缩量化。测向当前原型用我们的小网络，主候选 IPDnet2-Tiny（能同时输出两个声源）重训后同条件对比再定；波束选预设波束按测向切换。</p>
<div class="meta">2026-12-14 · 按 mentor 12-08 的顺序：价值 → 竞品 → 阵列 → 算法</div>
<div class="ladder">{''.join(steps)}</div>
<div class="side">
<div class="panel"><h3>公开资料查不到的，我们自己怎么做</h3><ul>{opens}</ul></div>
<div class="panel"><h3>结论主要依据的三篇论文</h3><ul>{papers}</ul></div>
</div>
</div></header>
{''.join(secs)}
<footer><div class="wrap">标注：<span class="tag t-p">论文</span>已发表论文的数字；<span class="tag t-s">仿真</span>我们的房间仿真；<span class="tag t-j">判断</span>我们的推断；<span class="tag t-q">待确认</span>需要确认的问题。</div></footer>
"""


def main():
    os.makedirs(os.path.dirname(WEB_OUT), exist_ok=True)
    page = build("figures/", False)
    with open(WEB_OUT, "w", encoding="utf-8") as f:
        f.write(page)
    figs = sorted(set(re.findall(r'src="figures/([^"]+)"', page)))
    print("web:", WEB_OUT, "figures:", figs)

    pr = build("file://" + os.path.join(ROOT, "figures") + "/", True)
    pr = '<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"></head><body>' + pr + "</body></html>"
    tmp = os.path.join(ROOT, "_build", "web", "_print.html")
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(pr)
    # 用 Node 版 Playwright 打印（云端预装的是 Node 版）
    js = ("const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage();"
          "await p.goto('file://'+process.argv[1],{waitUntil:'networkidle'});"
          "await p.pdf({path:process.argv[2],format:'A4',printBackground:true,"
          "margin:{top:'14mm',bottom:'14mm',left:'12mm',right:'12mm'}});await b.close();})();")
    subprocess.run(["node", "-e", js, tmp, PDF_OUT], check=True)
    os.remove(tmp)
    print("pdf:", PDF_OUT)


if __name__ == "__main__":
    main()
