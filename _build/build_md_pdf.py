# -*- coding: utf-8 -*-
"""把 Markdown 讲义排版成 PDF（Chromium 打印）。

用法：python _build/build_md_pdf.py [--brief] 记录/xxx.md [记录/yyy.md ...]（--brief：无封面、各节不分页，用于给 mentor 的短文档）
输出：同目录同名 .pdf。依赖：pip install markdown；Playwright + Chromium。
"""
import os
import re
import subprocess
import sys
import tempfile

import markdown

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

CSS = r"""
@page { size: A4; margin: 18mm 17mm 20mm 17mm; }
:root { --navy:#134074; --ink:#1B2A3A; --mute:#6B7785; --hair:#DDE2E8; --pale:#EAF2F8;
        --orange:#E07B39; --orangeLt:#FDF0E6; --teal:#2A9D8F; --tealLt:#E5F4F2; --red:#C0392B; }
* { box-sizing: border-box; }
body { font-family: "Microsoft YaHei", "Noto Sans CJK SC", "WenQuanYi Zen Hei", sans-serif;
       color: var(--ink); font-size: 10.5pt; line-height: 1.75; margin: 0; background: #fff; }
.cover { height: 250mm; display: flex; flex-direction: column; justify-content: center;
         border-left: 8px solid var(--orange); padding-left: 14mm; page-break-after: always; }
.cover .kicker { color: var(--orange); font-weight: 700; letter-spacing: 2px; font-size: 11pt; }
.cover h1 { font-size: 28pt; line-height: 1.3; color: var(--navy); margin: 6mm 0 4mm; border: none; padding: 0; }
.cover .sub { color: var(--mute); font-size: 12pt; }
.cover .meta { margin-top: 16mm; color: var(--mute); font-size: 10pt; line-height: 1.9; }
.cover .legend span { display: inline-block; margin-right: 8px; }
h1 { display: none; }
h2 { font-size: 17pt; color: var(--navy); margin: 0 0 4mm; padding: 2mm 0 2mm 4mm;
     border-left: 5px solid var(--orange); background: linear-gradient(90deg, var(--pale), #fff 70%);
     break-before: page; break-after: avoid; }
h2.first, h2.nobreak { break-before: auto; }
h3 { font-size: 12.5pt; color: var(--navy); margin: 6mm 0 2mm; break-after: avoid; }
h3::before { content: ""; display: inline-block; width: 7px; height: 7px; background: var(--orange);
             border-radius: 50%; margin: 0 7px 2px 0; }
p { margin: 2mm 0; }
ul, ol { margin: 1.5mm 0 1.5mm 0; padding-left: 6mm; }
li { margin: 0.6mm 0; }
strong { color: #0B2545; }
code { font-family: "Noto Sans Mono CJK SC", monospace; font-size: 9pt; background: #F4F6F9;
       padding: 0.3mm 1.2mm; border-radius: 3px; color: #3B4A5A; }
hr { display: none; }
blockquote { margin: 3mm 0; padding: 2.5mm 4mm; background: #F4F6F9; border-left: 3px solid var(--hair);
             color: var(--mute); font-size: 9.5pt; border-radius: 0 6px 6px 0; }
blockquote p { margin: 1mm 0; }
.key { margin: 3mm 0 4mm; padding: 3.5mm 4.5mm; background: var(--orangeLt); border-radius: 8px;
       border: 1px solid #F3C5A2; font-size: 11pt; break-inside: avoid; }
.key strong { color: #8A4316; }
.proj { margin: 3mm 0; padding: 3mm 4.5mm; background: var(--tealLt); border-radius: 8px;
        border-left: 4px solid var(--teal); break-inside: avoid; }
table { border-collapse: collapse; width: 100%; margin: 3mm 0 4mm; font-size: 9.3pt; line-height: 1.55;
        break-inside: auto; }
thead { display: table-header-group; }
tr { break-inside: avoid; }
th { background: var(--navy); color: #fff; font-weight: 700; text-align: left; padding: 1.8mm 2.2mm; }
td { padding: 1.6mm 2.2mm; border-bottom: 1px solid var(--hair); vertical-align: top; }
tbody tr:nth-child(odd) td { background: var(--pale); }
img { display: block; max-width: 100%; max-height: 105mm; margin: 3mm auto 1mm; break-inside: avoid; }
p.figcap { text-align: center; color: var(--mute); font-size: 9pt; margin-top: 0; }
.tag { display: inline-block; font-size: 8.2pt; line-height: 1.3; padding: 0.2mm 1.6mm; border-radius: 3px;
       font-weight: 700; margin: 0 1px; white-space: nowrap; }
.t-fact { background: #DCE7F3; color: var(--navy); }
.t-sim { background: #FBE3D1; color: #A3501C; }
.t-judge { background: #E3E6EA; color: #4A5562; }
.t-todo { background: #F8DCD9; color: var(--red); }
.t-other { background: #E5F4F2; color: #1F7066; }
.toc { columns: 2; column-gap: 10mm; padding: 4mm 6mm; background: #F4F6F9; border-radius: 8px; }
.toc li { break-inside: avoid; }
"""

TAG_CLASS = {"事实": "t-fact", "仿真": "t-sim", "判断": "t-judge", "待确认": "t-todo",
             "示意": "t-other", "估算": "t-sim", "计算": "t-sim"}


def tagify(html):
    def rep(m):
        txt = m.group(1)
        cls = "t-other"
        for k, v in TAG_CLASS.items():
            if txt.startswith(k):
                cls = v
                break
        return f'<span class="tag {cls}">{txt}</span>'
    return re.sub(r"【([^【】<>]{1,24})】", rep, html)


def build(md_path, brief=False):
    md_path = os.path.abspath(md_path)
    src = open(md_path, encoding="utf-8").read()
    title_m = re.search(r"^# (.+)$", src, re.M)
    title = title_m.group(1).strip() if title_m else os.path.basename(md_path)
    # 把开头的引用块（用途说明）放进封面
    head_quote = re.search(r"^# .+?\n\n((?:>.*\n?)+)", src, re.M)
    meta_html = ""
    if head_quote:
        lines = [l.lstrip("> ").rstrip() for l in head_quote.group(1).splitlines() if l.strip("> ").strip()]
        meta_html = "<br>".join(markdown.markdown(l)[3:-4] for l in lines)
        src = src.replace(head_quote.group(1), "", 1)

    html = markdown.markdown(src, extensions=["tables", "sane_lists"])
    # 图片：相对路径转绝对，图注用 alt
    base = os.path.dirname(md_path)

    def img(m):
        alt, path = m.group(1), m.group(2)
        absp = os.path.normpath(os.path.join(base, path))
        return f'<img src="file://{absp}" alt="{alt}"><p class="figcap">图：{alt}</p>'
    html = re.sub(r'<p><img alt="([^"]*)" src="([^"]+)" ?/?></p>', img, html)
    # “一句话：……”段落 → 重点框
    html = re.sub(r"<p><strong>一句话[：:](.*?)</p>", r'<div class="key"><strong>一句话：</strong><strong>\1</div>', html)
    html = re.sub(r"<p><strong>在我们项目里</strong>(.*?)</p>", r'<div class="proj"><strong>在我们项目里</strong>\1</div>', html, flags=re.S)
    html = tagify(html)
    # 目录：第一个 h2“目录”后的有序列表
    html = re.sub(r'(<h2>目录</h2>\s*)<ol>', r'\1<ol class="toc">', html)
    # 第一个 h2 不分页
    html = html.replace("<h2>", '<h2 class="first">', 1)
    # 目录后的第一章不必强制分页过多：保持默认
    sub = "个人学习用" if "讲义" in title else "自用 · 汇报准备"
    cover = f"""<section class="cover"><div class="kicker">声源定位 · 麦克风阵列 · 波束形成</div>
<h1 style="display:block">{title}</h1><div class="sub">{sub}</div>
<div class="meta">{meta_html}</div>
<div class="meta legend">标注：<span class="tag t-fact">事实</span>查到的　<span class="tag t-sim">仿真</span>我们算的
<span class="tag t-judge">判断</span>我们的看法　<span class="tag t-todo">待确认</span>需要确认</div></section>"""
    if brief:  # 汇报材料：不加封面，各节不强制分页，标题显示在正文开头
        cover = f'<h1 style="display:block;font-size:19pt;color:#134074;margin:0 0 3mm">{title}</h1>'
        html = html.replace("<h2>", '<h2 class="nobreak">')
    doc = f'<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><title>{title}</title><style>{CSS}</style></head><body>{cover}{html}</body></html>'
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as f:
        f.write(doc)
        html_path = f.name
    pdf_path = os.path.splitext(md_path)[0] + ".pdf"
    js = r"""
const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); const p = await b.newPage();
  await p.goto('file://' + process.argv[1], { waitUntil: 'load' });
  await p.pdf({ path: process.argv[2], format: 'A4', printBackground: true, preferCSSPageSize: true,
    displayHeaderFooter: true, headerTemplate: '<div></div>',
    footerTemplate: '<div style="width:100%;font-size:8px;color:#8C96A3;text-align:center;font-family:Noto Sans CJK SC">' + process.argv[3] + '　·　<span class="pageNumber"></span> / <span class="totalPages"></span></div>' });
  await b.close();
})();
"""
    subprocess.run(["node", "-e", js, html_path, pdf_path, title], check=True)
    os.unlink(html_path)
    print("saved", os.path.relpath(pdf_path, ROOT))


if __name__ == "__main__":
    brief = "--brief" in sys.argv
    for p in sys.argv[1:]:
        if p != "--brief":
            build(p, brief)
