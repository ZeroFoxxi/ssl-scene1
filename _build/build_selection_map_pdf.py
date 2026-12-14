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
    title="会议中屏：每一步选什么、把握多大",
    key="能落地的原型已有：6 麦线阵 + 小网络测向 + 置信度转向，在公开实录上 2 s 内对准约 85%。把握最弱的三处：装哪边（取决于开孔与扬声器）、IPDnet2 能否胜过小网络（还没在我们阵列上跑过）、波束在双讲时只有约 1 dB。",
    steps=[
        dict(icon="array", name="① 阵列", pick="6 麦横向线阵", sub="孔径 17.5 cm · 间距 3.5 cm", conf=2,
             ev={"ps", "cp", "ge", "os", "or"},
             num="同孔径单人：线阵 ≈ 环形；两人同时说：线阵小约 5°（Liu，仿真）。实录 RealMAN：6 麦比 2 麦高 26–45 个点",
             gap="屏幕安装下线阵 vs 环形无公开对比；装上 / 下边框取决于开孔与扬声器【待确认】"),
        dict(icon="doa", name="② 测向", pick="当前：我们的小网络", sub="主候选 IPDnet2-Tiny（重训后对比）", conf=2,
             ev={"pr", "ps", "or", "os"},
             num="RealMAN 实录 600 条，≤ 10°：小网络 87% · GEVD-MUSIC 70% · SRP-PHAT 62%",
             gap="IPDnet2 在我们阵列上无结果（预训练直接用 13–29%）；RealMAN 说话人是音箱"),
        dict(icon="track", name="③ 跟踪 · 转向", pick="置信度门限 + 卡尔曼", sub="远端说话时冻结测向", conf=2,
             ev={"cp", "or", "os"},
             num="RealMAN 50 段 × 60 s 会议回放：2 s 内对准 84–85%，每分钟误转 2.3–3.5 次",
             gap="真人、真实会议室录音未测"),
        dict(icon="beam", name="④ 波束", pick="5 个预设波束按测向切换", sub="升级：稳健 MVDR", conf=1,
             ev={"cp", "os"},
             num="仿真双讲：预设波束 +1.0 dB，稳健 MVDR +5.6 dB；横向线阵压不住屏下扬声器回声，靠回声消除",
             gap="只有仿真；回声消除后残留要样机实测"),
        dict(icon="chip", name="⑤ 落地", pick="小网络 0.28 M 参数", sub="8 比特 · 约 270 KB", conf=1,
             ev={"os"},
             num="模拟 8 比特（W8A8）准确率 95.0% 不变；IPDnet2 含 Mamba 层",
             gap="公开资料无测向网络 8 比特对比；芯片算子支持、耗时未测【待确认】"),
    ],
    ask=["屏幕上哪里能开孔、扬声器在哪（决定上 / 下边框）", "是否按 6 麦线阵重训 IPDnet2-Tiny 做同条件对比（需 GPU）", "目标芯片与算子支持（Mamba 层）"],
)

EAR = dict(
    title="耳机摄像头：每一步选什么、把握多大",
    key="硬件形态有竞品和论文支撑（每耳 2 麦、两耳组阵）；算法部分全部只有仿真。最大的未知是耳间音频链路的时延，以及“跟谁”依赖的视觉指标。",
    steps=[
        dict(icon="head", name="① 阵列", pick="每耳 2 外置麦，两耳组阵", sub="间距 1.2–1.5 cm · 两耳孔径约 17 cm", conf=2,
             ev={"pr", "ps", "cp", "ge", "os"},
             num="助听器主流就是每耳 2 麦、两耳组阵（Phonak、ReSound）；KEMAR 人工头实录可把波束转到 45° / 90°（Chatlani）",
             gap="需毫秒级耳间音频链路；我们芯片有没有【待确认】"),
        dict(icon="doa", name="② 测向", pick="GEVD-MUSIC（2+1）", sub="刚性球头部模板 · 约 12 MFLOPS", conf=1,
             ev={"pr", "os"},
             num="仿真 3 人嘈杂，单次判决 ≤ 10°：1 m 99%、2 m 99%、4 m 83%；公开实录双耳 4–11°",
             gap="没有实录结果；换头型不重训时公开结果 11° → 33°"),
        dict(icon="who", name="③ 跟谁", pick="对话组 + 唇动", sub="加“脸是否朝向佩戴者”", conf=1,
             ev={"pr", "os"},
             num="60 s 仿真：轮流说话 68–79%；另两人互相说 71% → 89%（朝向判错 15%）；UW 2025 实测找对话对象 80–92%",
             gap="视觉判错率是假设值【问视觉同事】"),
        dict(icon="enh", name="④ 增强", pick="两耳 MVDR", sub="一样响的多人：要提取网络", conf=2,
             ev={"pr", "ps", "os"},
             num="多人场景两耳 MVDR 只有 3.5–5 dB（不是 8 dB）；右耳晚 16 ms 不等待就退回单耳水平",
             gap="提取网络 0.5–2 M 参数，未见耳机芯片实测"),
        dict(icon="chip", name="⑤ 落地", pick="全系统约 19 MFLOPS", sub="约 0.5 MB · 测向本身约 12 MFLOPS", conf=1,
             ev={"os"},
             num="经典测向不需训练；增强网络端侧已跑通的为 2 万–33 万参数",
             gap="耳机 NPU 算力、链路功耗【待确认】"),
    ],
    ask=["耳机有没有毫秒级的耳间音频链路", "视觉能否给出“脸是否朝向佩戴者”、判错率多少", "能否拿到实测头部传递函数，或先用公开实录做离线验证"],
)

FIX = [
    ("形状、4 → 6 麦“只差 1° 量级”", "只在单人、仿真时成立；两人同时说时形状差约 5°，实录上多麦提升约 10 个点"),
    ("测向“首选 IPDnet2-Tiny”", "改为主候选：它在我们阵列上还没有结果；当前原型用已有实录 87% 的小网络"),
    ("“装下边框最好”", "只就测向而言；装哪边还取决于扬声器位置和开孔"),
    ("耳机“定位用经典方法就够”", "仿真里够用，实录未验证"),
]

CSS = """
@page{size:A4 landscape;margin:9mm}
body{font:12px/1.5 "Microsoft YaHei","Noto Sans CJK SC",sans-serif;color:#14202e;margin:0}
.pg{break-after:page}.pg:last-child{break-after:auto}
h1{font-size:21px;margin:0 0 2px;color:#134074}
.key{font-size:14px;margin:2px 0 10px;color:#14202e}
.key b{color:#134074}
.flow{display:grid;grid-template-columns:repeat(5,1fr);gap:14px;position:relative}
.card{border:1.5px solid #c9d6e3;border-radius:10px;padding:8px 10px 8px;position:relative;background:#fff;display:flex;flex-direction:column}
.card:not(:last-child)::after{content:"";position:absolute;right:-13px;top:44px;border:6px solid transparent;border-left:9px solid #134074}
.hd{display:flex;align-items:center;gap:6px;color:#134074}
.hd svg{width:34px;height:24px}
.hd .n{font-weight:700;font-size:14px}
.pick{font-size:17px;font-weight:700;margin:6px 0 0;line-height:1.3}
.sub{font-size:11px;color:#5a6675;margin-bottom:6px}
.meter{display:flex;align-items:center;gap:6px;margin:2px 0 6px;font-size:11px}
.meter .bars{display:flex;gap:3px}
.meter .bars i{display:block;width:22px;height:8px;border-radius:2px;background:#e3e8ee}
.meter b{font-size:13px}
.ev{display:flex;flex-wrap:wrap;gap:3px;margin-bottom:6px}
.ev span{font-size:10.5px;border-radius:8px;padding:0 6px;border:1px solid #134074;color:#134074;white-space:nowrap}
.ev span.on{background:#134074;color:#fff}
.ev span.off{border-color:#d0d6de;color:#b3bcc7}
.num{font-size:12.3px;background:#eaf2f8;border-radius:6px;padding:5px 7px;margin-bottom:6px;flex:1}
.gap{font-size:11.8px;color:#8a2b2b;border-top:1px dashed #e0b4b4;padding-top:4px}
.gap::before{content:"还差 ";font-weight:700}
.bottom{display:grid;grid-template-columns:1.05fr 1fr;gap:14px;margin-top:12px}
.box{border-radius:8px;padding:8px 12px;font-size:12.8px}
.ask{background:#fff1e0;border-left:4px solid #b85c00}
.fix{background:#f1f3f6;border-left:4px solid #5a6675}
.box h3{margin:0 0 4px;font-size:13px}
.box ol{margin:0;padding-left:18px}
.fix table{border-collapse:collapse;width:100%;font-size:12px}
.fix td{padding:2px 4px;vertical-align:top;border-bottom:1px solid #dde3ea}
.fix td:first-child{color:#5a6675;text-decoration:line-through;width:42%}
.legend{font-size:10.5px;color:#5a6675;margin:8px 0 0;display:flex;gap:16px;align-items:center;flex-wrap:wrap}
.legend .ev{margin:0}
"""


def meter(c):
    label, color = CONF[c]
    bars = "".join(f'<i style="background:{color if k < c else "#e3e8ee"}"></i>' for k in range(3))
    return f'<div class="meter"><span>把握</span><span class="bars">{bars}</span><b style="color:{color}">{label}</b></div>'


def evs(have):
    return '<div class="ev">' + "".join(f'<span class="{"on" if k in have else "off"}">{n}</span>' for k, n in EV) + "</div>"


def page(P, with_fix):
    cards = "".join(
        f'<div class="card"><div class="hd">{IC[s["icon"]]}<span class="n">{s["name"]}</span></div>'
        f'<div class="pick">{html.escape(s["pick"])}</div><div class="sub">{html.escape(s["sub"])}</div>'
        f'{meter(s["conf"])}{evs(s["ev"])}<div class="num">{html.escape(s["num"])}</div><div class="gap">{html.escape(s["gap"])}</div></div>'
        for s in P["steps"])
    ask = "".join(f"<li>{html.escape(a)}</li>" for a in P["ask"])
    right = ""
    if with_fix:
        rows = "".join(f"<tr><td>{html.escape(a)}</td><td>{html.escape(b)}</td></tr>" for a, b in FIX)
        right = f'<div class="box fix"><h3>12-14 复核后更正的结论</h3><table>{rows}</table></div>'
    else:
        right = '<div class="box fix"><h3>怎么读这张图</h3>把握：<b>高</b> = 有论文实录或多类证据一致；<b>中</b> = 有论文仿真 / 竞品 / 我们在公开实录上的结果，但缺同条件对比；<b>低</b> = 只有我们的仿真或推断。证据标签实心 = 有这类证据，空心 = 没有。</div>'
    legend = '<div class="legend"><span>证据（从强到弱）：</span>' + evs({k for k, _ in EV}) + '<span>实心 = 有，空心 = 无</span><span>2026-12-14</span></div>'
    return (f'<div class="pg"><h1>{P["title"]}</h1><div class="key"><b>一句话：</b>{html.escape(P["key"])}</div>'
            f'<div class="flow">{cards}</div>'
            f'<div class="bottom"><div class="box ask"><h3>请 mentor 决定 / 确认</h3><ol>{ask}</ol></div>{right}</div>{legend}</div>')


def build():
    body = page(MEET, True) + page(EAR, False)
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
