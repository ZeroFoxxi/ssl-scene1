# -*- coding: utf-8 -*-
"""两个"声源定位 + 波束"方案的调研总览 PDF：首页两条结论阶梯 + 两方案对比 + 会议中屏 ①–④ + 麦克风专题 + 耳机摄像头 ②–④。
md 是唯一来源：改结论只改 md，再运行本脚本。
输出：记录/阶段小结/调研总览（两个方案）.pdf
运行：python _build/build_overview_pdf.py
"""
import os
import sys
import html
import subprocess

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_research_web as W  # noqa: E402

ROOT = W.ROOT
OUT = os.path.join(ROOT, "记录", "阶段小结", "调研总览（两个方案）.pdf")
EB = os.path.join(ROOT, "02_耳机声源定位", "调研报告（从大往小）")

MEET = W.DOC_DIR
TOPIC_M = os.path.join(ROOT, "01_场景一_摄像头声源定位", "会议中屏麦克风专题（摆放 · 波束 · 2 麦）.md")
TOPIC_E = os.path.join(ROOT, "02_耳机声源定位", "耳机摄像头麦克风专题（测向 · 波束 · 2 麦 · 快速 demo）.md")

# (分部标题, [(id, 徽标, 文件)])
PARTS = [
    ("第一部分 · 两个方案对比", [
        ("cmp", "对比", os.path.join(ROOT, "记录", "阶段小结", "2026-12-11_两个方案对比（会议中屏 vs 耳机摄像头）.md")),
    ]),
    ("第二部分 · 会议中屏（价值 → 竞品 → 阵列 → 算法）", [
        (sid, "会" + num, os.path.join(MEET, fn)) for sid, num, _short, fn in W.DOCS
    ]),
    ("第三部分 · 麦克风专题（mentor 12-10：摆放影响、2 麦单独总结、耳机快速 demo；两个方案各一份）", [
        ("topic", "专题·会", TOPIC_M),
        ("topice", "专题·耳", TOPIC_E),
    ]),
    ("第四部分 · 耳机摄像头（竞品 → 阵列 → 算法）", [
        ("eb2", "耳②", os.path.join(EB, "02_竞品（听觉辅助：助听器 · 耳机 · 眼镜 · 摄像头耳机）.md")),
        ("eb3", "耳③", os.path.join(EB, "03_阵列（每耳几麦 · 怎么摆 · 两耳组阵与转向）.md")),
        ("eb4", "耳④", os.path.join(EB, "04_算法（定位 · 跟谁 · 增强 · 音视频融合）.md")),
    ]),
]

# 耳机摄像头每层一句结论（与各 md 的"一句话"一致）
EB_LADDER = [
    ("", "①", "为什么做", "帮听力损失人群和嘈杂环境中的普通用户，听清视野里正在和自己说话的人（11-18 整体设计方案）。"),
    ("eb2", "②", "竞品", "助听器每耳 2 麦、两耳组成 4 麦双耳波束；TWS 每耳 3 麦。增强几乎都跟着头走或不分方向去噪；用摄像头选人还没有量产耳机。"),
    ("eb3", "③", "阵列", "每耳 2 个外置麦（1.2–1.5 cm），两耳组成 4 麦。单耳波束甩不到侧面，两耳组阵可以，前提是两耳之间有毫秒级音频链路。"),
    ("eb4", "④", "算法", "定位用 GEVD-MUSIC + 唇动门控（仿真 82–98%）；跟谁用对话组 + 唇动；增强有链路走两耳可转向波束（0.17–0.7 M），没有链路或多人一样响走提取网络（0.5–2 M）。"),
]

EXTRA_TAGS = {"实录": "s", "设计": "g", "数据": "p", "参考": "c", "厂商": "c", "代码": "p", "教材": "g"}

CSS_EXTRA = """
.two{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:18px;margin-top:22px}
.two h3{margin:0 0 8px;font-size:18px;color:var(--navy)}
.mini{display:grid;gap:6px}
.mini .step{grid-template-columns:40px minmax(0,1fr);padding:10px 12px;width:100%}
.mini .step .n{font-size:20px}
.mini .step .t{font-size:15px}
.mini .step .c{font-size:13.5px}
.read{background:var(--orgbg);border-left:4px solid var(--org);border-radius:0 8px 8px 0;padding:12px 16px;margin-top:20px}
.read b{color:var(--org)}
section.part{background:var(--navy);color:#fff;padding-block:28px}
section.part h2.dt{color:#fff}
@media(max-width:720px){.two{grid-template-columns:minmax(0,1fr)}}
"""


def ladder(rows, link):
    out = []
    for sid, num, name, concl in rows:
        tag = "a" if (sid and link) else "div"
        href = f' href="#{sid}"' if (sid and link) else ""
        out.append(f'<{tag} class="step"{href}><span class="n">{num}</span>'
                   f'<span><span class="t">{name}</span><br><span class="c">{html.escape(concl)}</span></span></{tag}>')
    return '<div class="mini">' + "".join(out) + "</div>"


def build(fig_prefix, for_print):
    W.TAG_CLASS.update(EXTRA_TAGS)
    secs = []
    tmpdir = os.path.join(ROOT, "_build", "web", "_tmp_md")
    os.makedirs(tmpdir, exist_ok=True)
    for part, docs in PARTS:
        secs.append(f'<section class="doc part"><div class="wrap"><h2 class="dt">{html.escape(part)}</h2></div></section>')
        for sid, badge, path in docs:
            src = path
            text = open(path, encoding="utf-8").read()
            if "../../figures/" not in text and "../figures/" in text:   # 少一层目录的文件（专题总结）
                src = os.path.join(tmpdir, os.path.basename(path))
                with open(src, "w", encoding="utf-8") as f:
                    f.write(text.replace("../figures/", "../../figures/"))
            title, body = W.convert(src, fig_prefix, for_print)
            secs.append(f'<section class="doc" id="{sid}"><div class="wrap"><div class="dochead"><span class="badge">{badge}</span>'
                        f'<h2 class="dt">{html.escape(title)}</h2></div>{body}</div></section>')
    meet_rows = [(sid, num, name, concl) for sid, num, name, concl, _ in W.LADDER]
    nav = "".join(f'<a href="#{sid}">{b}</a>' for _p, docs in PARTS for sid, b, _ in docs)
    return f"""<title>两个方案调研总览</title>
<style>{W.CSS}{CSS_EXTRA}</style>
<nav><div class="wrap"><b>调研总览</b>{nav}</div></nav>
<header><div class="wrap">
<h1 class="top">声源定位 + 波束：两个方案调研总览</h1>
<p class="lede">会议中屏和耳机摄像头都已按"价值 → 竞品 → 阵列 → 算法"调研完。会议中屏的网络用在测向（IPDnet2-Tiny，0.5 M），数据和代码现成、外部依赖少；耳机摄像头测向用经典方法即可，网络用在增强，取决于两耳链路、耳机 NPU 和视觉指标三项确认。</p>
<div class="meta">2026-12-11 · 本文件包含全部调研：两方案对比、会议中屏 ①–④（8 篇）、麦克风专题（摆放 · 2 麦 · 耳机快速 demo）、耳机摄像头 ②–④</div>
<div class="two">
<div><h3>会议中屏</h3>{ladder(meet_rows, True)}</div>
<div><h3>耳机摄像头</h3>{ladder(EB_LADDER, True)}</div>
</div>
<div class="read"><b>怎么读</b>：本页两条阶梯就是全部结论（点击可跳到对应章节）。想看细节时：第一部分看两方案怎么选；第二部分是会议中屏各层；第三部分是 12-10 布置的专题（2 麦单独总结、耳机快速 demo 在这里）；第四部分是耳机。每章开头的蓝框是一句话结论，橙色标签是推断或待确认。</div>
</div></header>
{''.join(secs)}
<footer><div class="wrap">标注：<span class="tag t-p">论文</span>已发表论文的数字；<span class="tag t-s">仿真</span>我们的仿真或实录；<span class="tag t-j">判断</span>我们的推断；<span class="tag t-q">待确认</span>需要确认的问题。</div></footer>
"""


def main():
    pr = build("file://" + os.path.join(ROOT, "figures") + "/", True)
    pr = '<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"></head><body>' + pr + "</body></html>"
    tmp = os.path.join(ROOT, "_build", "web", "_print_overview.html")
    os.makedirs(os.path.dirname(tmp), exist_ok=True)
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(pr)
    js = ("const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage();"
          "await p.goto('file://'+process.argv[1],{waitUntil:'networkidle'});"
          "await p.pdf({path:process.argv[2],format:'A4',printBackground:true,"
          "margin:{top:'14mm',bottom:'14mm',left:'12mm',right:'12mm'}});await b.close();})();")
    subprocess.run(["node", "-e", js, tmp, OUT], check=True)
    os.remove(tmp)
    import shutil
    shutil.rmtree(os.path.join(ROOT, "_build", "web", "_tmp_md"), ignore_errors=True)
    print("pdf:", OUT)


if __name__ == "__main__":
    main()
