# -*- coding: utf-8 -*-
"""选型一览（图）：两个方案各一页横版图——每一步选什么、把握多大、靠什么证据、还差什么。

内容与《调研报告（从大往小）》（会议中屏 03 / 03b / 04、耳机 03 / 04）、《算法原型现状》一致，改结论时一起改。
输出：记录/阶段小结/选型一览（两个方案）.pdf
运行：python _build/build_selection_map_pdf.py
"""
import os
import sys
import html
import subprocess

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_summary_pdf as S  # noqa: E402

ROOT = S.ROOT
OUT = os.path.join(ROOT, "记录", "阶段小结", "选型一览（两个方案）.pdf")

# 证据种类（从强到弱）
EV = [("pr", "论文实录"), ("ps", "论文仿真"), ("cp", "竞品 / 专利"), ("ge", "几何"), ("or", "我们测公开实录"), ("os", "我们的仿真")]
CONF = {3: ("高", "#1f7a6e"), 2: ("中", "#c98a00"), 1: ("低", "#b23a3a")}

# ---------- 小图标（内联 SVG，单色） ----------
IC = {
    "array": '<svg viewBox="0 0 40 28"><rect x="2" y="2" width="36" height="20" rx="2" fill="none" stroke="currentColor" stroke-width="2"/><circle cx="20" cy="5" r="1.6" fill="currentColor"/>' + "".join(f'<circle cx="{11+3.6*i:.1f}" cy="25" r="1.6" fill="currentColor"/>' for i in range(6)) + "</svg>",
    "doa": '<svg viewBox="0 0 40 28"><path d="M4 26 A16 16 0 0 1 36 26" fill="none" stroke="currentColor" stroke-width="2"/><line x1="20" y1="26" x2="30" y2="10" stroke="currentColor" stroke-width="2.4"/><circle cx="30" cy="10" r="2.6" fill="currentColor"/></svg>',
    "track": '<svg viewBox="0 0 40 28"><rect x="13" y="8" width="14" height="10" rx="2" fill="none" stroke="currentColor" stroke-width="2"/><circle cx="20" cy="13" r="2.6" fill="currentColor"/><path d="M6 22 Q20 30 34 22" fill="none" stroke="currentColor" stroke-width="2"/><path d="M31 19 L34 22 L30 24" fill="none" stroke="currentColor" stroke-width="2"/></svg>',
    "beam": '<svg viewBox="0 0 40 28"><path d="M6 26 L22 2 L34 8 Z" fill="currentColor" opacity=".25"/><path d="M6 26 L22 2 M6 26 L34 8" stroke="currentColor" stroke-width="2"/><circle cx="6" cy="26" r="2.4" fill="currentColor"/></svg>',
    "chip": '<svg viewBox="0 0 40 28"><rect x="10" y="4" width="20" height="20" rx="2" fill="none" stroke="currentColor" stroke-width="2"/><text x="20" y="18" font-size="8" text-anchor="middle" fill="currentColor" font-family="sans-serif">8bit</text>' + "".join(f'<line x1="{13+5*i}" y1="1" x2="{13+5*i}" y2="4" stroke="currentColor" stroke-width="2"/><line x1="{13+5*i}" y1="24" x2="{13+5*i}" y2="27" stroke="currentColor" stroke-width="2"/>' for i in range(3)) + "</svg>",
    "head": '<svg viewBox="0 0 40 28"><ellipse cx="20" cy="15" rx="10" ry="11" fill="none" stroke="currentColor" stroke-width="2"/><path d="M17 4 L20 0 L23 4" fill="none" stroke="currentColor" stroke-width="2"/><circle cx="8" cy="13" r="1.8" fill="currentColor"/><circle cx="8" cy="18" r="1.8" fill="currentColor"/><circle cx="32" cy="13" r="1.8" fill="currentColor"/><circle cx="32" cy="18" r="1.8" fill="currentColor"/></svg>',
    "who": '<svg viewBox="0 0 40 28"><circle cx="10" cy="9" r="4" fill="none" stroke="currentColor" stroke-width="2"/><path d="M3 24 Q10 14 17 24" fill="none" stroke="currentColor" stroke-width="2"/><circle cx="30" cy="9" r="4" fill="currentColor"/><path d="M23 24 Q30 14 37 24" fill="currentColor"/><path d="M15 6 Q20 2 25 6" fill="none" stroke="currentColor" stroke-width="1.6"/></svg>',
    "enh": '<svg viewBox="0 0 40 28"><path d="M2 14 Q6 4 10 14 T18 14" fill="none" stroke="currentColor" stroke-width="1.6" opacity=".5"/><path d="M20 14 L24 14" stroke="currentColor" stroke-width="2"/><path d="M22 10 L26 14 L22 18" fill="none" stroke="currentColor" stroke-width="2"/><path d="M28 14 Q31 2 34 14 T40 14" fill="none" stroke="currentColor" stroke-width="2.4"/></svg>',
}

MEET = dict(
    title="会议中屏",
    key="原型已能跑：公开实录上 2 s 内对准 85%",
    steps=[
        dict(icon="array", name="阵列", pick="6 麦横向线阵", conf=2, big="17.5 cm", cap="孔径", basis="竞品 + 论文", todo="装上边框还是下边框"),
        dict(icon="doa", name="测向", pick="小网络", conf=2, big="87%", cap="实录，误差 ≤ 10°", basis="公开实录", todo="IPDnet2 重训后对比"),
        dict(icon="track", name="转向", pick="置信度 + 跟踪", conf=2, big="85%", cap="2 s 内对准（实录回放）", basis="公开实录", todo="真人录音"),
        dict(icon="beam", name="波束", pick="5 个预设波束", conf=1, big="+1 dB", cap="双讲时提升（仿真）", basis="仿真", todo="回声靠回声消除"),
        dict(icon="chip", name="落地", pick="8 比特小模型", conf=1, big="270 KB", cap="模型大小", basis="仿真", todo="芯片未定"),
    ],
    ask=["屏幕哪里能开孔、扬声器在哪", "是否重训 IPDnet2（需 GPU）", "目标芯片"],
)

EAR = dict(
    title="耳机摄像头",
    key="硬件形态有依据，算法只有仿真",
    steps=[
        dict(icon="head", name="阵列", pick="每耳 2 麦，两耳组阵", conf=2, big="4 麦", cap="两耳合计", basis="竞品 + 论文", todo="耳间音频链路"),
        dict(icon="doa", name="测向", pick="GEVD-MUSIC", conf=1, big="99%", cap="2 m 内误差 ≤ 10°（仿真）", basis="仿真", todo="实录验证"),
        dict(icon="who", name="跟谁", pick="对话组 + 唇动", conf=1, big="89%", cap="加“脸朝向”后（仿真）", basis="仿真", todo="视觉判错率"),
        dict(icon="enh", name="增强", pick="两耳 MVDR", conf=2, big="3.5–5 dB", cap="多人时提升（仿真）", basis="仿真 + 论文", todo="提取网络"),
        dict(icon="chip", name="落地", pick="经典方法为主", conf=1, big="19 M", cap="每秒浮点运算（估算）", basis="估算", todo="耳机算力"),
    ],
    ask=["有没有毫秒级耳间链路", "视觉能否判断“脸朝向”", "实测头部数据"],
)

CSS = """
@page{size:A4 landscape;margin:12mm}
body{font:14px/1.5 "Microsoft YaHei","Noto Sans CJK SC",sans-serif;color:#14202e;margin:0}
.row{margin-bottom:12px}
h1{font-size:24px;margin:0 0 8px;color:#134074}\nh2{font-size:19px;margin:0;color:#134074;display:inline}
.key{font-size:15px;margin:0 0 8px 12px;color:#3a4756;display:inline}
.flow{display:grid;grid-template-columns:repeat(5,1fr);gap:22px}
.card{border-radius:12px;background:#f4f7fa;padding:8px 10px 8px;position:relative;display:flex;flex-direction:column;align-items:center;text-align:center}
.card:not(:last-child)::after{content:"";position:absolute;right:-19px;top:30px;border:7px solid transparent;border-left:11px solid #9fb3c8}
.card svg{width:40px;height:28px;color:#134074}
.nm{font-size:13px;color:#5a6675;margin-top:4px}
.pick{font-size:16px;font-weight:700;margin:0 0 4px;line-height:1.25;min-height:40px;display:flex;align-items:center}
.bars{display:flex;gap:4px;margin-bottom:6px;align-items:center;font-size:13px;font-weight:700}
.bars i{display:block;width:26px;height:9px;border-radius:3px}
.big{font-size:28px;font-weight:700;color:#134074;line-height:1.1}
.cap{font-size:11.5px;color:#5a6675;margin:0 0 6px}
.basis{font-size:11px;color:#134074;border:1px solid #134074;border-radius:10px;padding:0 8px;margin-bottom:6px}
.todo{font-size:12px;color:#a33;border-top:1px dashed #d9b3b3;padding-top:4px;width:100%}
.ask{margin-top:8px;background:#fff1e0;border-radius:10px;padding:6px 14px;display:flex;gap:24px;align-items:center;font-size:13px}
.ask b{color:#b85c00;white-space:nowrap}
.ask span::before{content:"● ";color:#b85c00}
.lg{font-size:12px;color:#5a6675;margin-top:8px}
"""


def bars(c):
    label, color = CONF[c]
    return '<div class="bars">' + "".join(f'<i style="background:{color if k < c else "#dfe5ec"}"></i>' for k in range(3)) + f'<span style="color:{color}">&nbsp;把握{label}</span></div>'


def row(P):
    cards = "".join(
        f'<div class="card">{IC[s["icon"]]}<div class="nm">{s["name"]}</div><div class="pick">{html.escape(s["pick"])}</div>'
        f'{bars(s["conf"])}<div class="big">{html.escape(s["big"])}</div><div class="cap">{html.escape(s["cap"])}</div>'
        f'<div class="basis">依据：{html.escape(s["basis"])}</div><div class="todo">待定：{html.escape(s["todo"])}</div></div>'
        for s in P["steps"])
    ask = "".join(f"<span>{html.escape(a)}</span>" for a in P["ask"])
    return (f'<div class="row"><h2>{P["title"]}</h2><div class="key">{html.escape(P["key"])}</div>'
            f'<div class="flow">{cards}</div><div class="ask"><b>请 mentor 定</b>{ask}</div></div>')


def build():
    body = ('<h1>两个方案选型一览</h1>' + row(MEET) + row(EAR) +
            '<div class="lg">把握：高 = 有论文实录　中 = 有公开实录或论文、竞品　低 = 只有仿真或估算　·　2026-12-14</div>')
    return f"<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'><style>{CSS}</style></head><body>{body}</body></html>"


def main():
    tmp = os.path.join(ROOT, "_build", "web", "_print_map.html")
    os.makedirs(os.path.dirname(tmp), exist_ok=True)
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(build())
    js = ("const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage();"
          "await p.goto('file://'+process.argv[1],{waitUntil:'networkidle'});"
          "await p.pdf({path:process.argv[2],printBackground:true,preferCSSPageSize:true});await b.close();})();")
    subprocess.run(["node", "-e", js, tmp, OUT], check=True)
    os.remove(tmp)
    print("pdf:", OUT)


if __name__ == "__main__":
    main()
