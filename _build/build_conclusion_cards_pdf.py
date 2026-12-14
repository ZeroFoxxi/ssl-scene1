# -*- coding: utf-8 -*-
"""结论卡：每个结论一页——结论、把握程度、按强弱排列的证据、文献缺口、会推翻结论的证据、请 mentor 确认的问题。

证据等级（从强到弱）：
  ① 论文实录   已发表论文在真实录音上的实验
  ② 论文仿真   已发表论文的仿真实验
  ③ 竞品 / 专利 公开产品资料、专利
  ④ 几何       教材公式或几何计算
  ⑤ 我们的仿真 / 实录评测  只作补充
内容与《调研报告（从大往小）》各 md 一致，改结论时两边一起改。
输出：记录/阶段小结/结论卡_样张（线阵还是环形）.pdf（样张）
运行：python _build/build_conclusion_cards_pdf.py
"""
import os
import sys
import html
import subprocess

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_summary_pdf as S  # noqa: E402

ROOT = S.ROOT
OUT = os.path.join(ROOT, "记录", "阶段小结", "结论卡_样张（线阵还是环形）.pdf")

LEVEL = {1: "① 论文实录", 2: "② 论文仿真", 3: "③ 竞品 / 专利", 4: "④ 几何", 5: "⑤ 我们的仿真"}
DIR = {"lin": ("线阵", "lin"), "ring": ("环形", "ring"), "eq": ("相当", "eq"), "dep": ("看位置", "eq")}

CARDS = [
    dict(
        no="③-1", layer="阵列", q="会议中屏的定位阵列，用线阵还是环形？",
        concl="倾向 6 麦横向线阵，孔径约 17.5 cm（间距 3.5 cm）",
        conf="中",
        why="只看测向时下边框最好，装上边框须用摄像头给出的人脸高度补偿仰角；装哪边还取决于扬声器位置。同孔径、单人时两者定位相当；能看出摆法的带屏竞品多为横向线阵，用同形态才能和竞品在同样硬件下比算法。没有论文在屏幕安装条件下直接比较两者。",
        ev=[
            (1, "无", "—", "没有找到在真实录音上、同孔径比较线阵与环形测向的论文", "—", "文献缺口"),
            (2, "Liu 等（arXiv 2210.10265，表 IV、VIII）",
             "4 麦，孔径都是 8 cm；RT60 0.2–1.0 s；SNR 10 / 20 / 30 dB；CNN 测向",
             "单人：环形 3.0 / 2.1 / 1.8°，线阵 3.7 / 2.6 / 2.4°。两人同时说：环形 17.4 / 15.4 / 15.0°，线阵 11.6 / 10.2 / 9.9°",
             "eq", "仿真、1 篇；单人相当，两人时线阵小约 5–6°；ad-hoc 节点，不是贴墙安装"),
            (2, "IPDnet（TASLP 2024，表 III）",
             "两人同时说；RT60 0.2–1.3 s；SNR −5–15 dB；在线模型",
             "平均误差：6 麦线阵 1.2° vs 环形 1.6°，4 麦 1.4° vs 1.8°；漏检率环形更低（6 麦 3.5% vs 4.7%）",
             "lin", "两种阵列孔径不同（线阵 6 麦 20 cm，环形直径约 8 cm），线阵更准可能来自孔径，只作旁证"),
            (3, "视源专利 WO2023066213A1、Yealink 专利 CN112363112A、Logitech（侧射波束）；Surface Hub 3 只写 8 元阵列、未写形状",
             "带屏会议设备、视频条",
             "能看出摆法的多为横向线阵，摄像头居中",
             "lin", "中屏量产机孔位都未公开；反例：海信 MR6 系列经销商推广文称“8 阵列环形”（C 级）；Newline TC65A 媒体稿写明“8 通道线性”、小米音视频会议扬声器写“主机线阵 6 麦”（C 级）"),
            (4, "Van Trees《Optimum Array Processing》",
             "阵列贴墙，只看前方 180°",
             "线阵“前后分不开”的缺点不存在；但上下分不开，装上边框时仰角混入方位；测角精度随偏角按约 1 / cos θ 变差，60° 处为正前方的 2 倍",
             "dep", "装下边框时无此问题；装上边框时线阵需仰角补偿"),
            (5, "方案复核：120 间会议室，SRP-PHAT，0.5 s",
             "6 麦；远端安静 / 双讲；误差 ≤ 10°",
             "都装在上方：环形 80% / 78%，未补偿仰角的线阵 67% / 53%（≤ 20°：93% / 92% vs 90% / 83%）。屏下线阵 84%，摄像头模组环形 75%",
             "dep", "位置与形状混在一起比较，只作补充"),
            (5, "波束：双讲，完整回声",
             "6 麦；屏下扬声器同时放远端声音",
             "拾音提升：环形 +6.8 dB，屏下线阵 +0.6 dB",
             "ring", "属于拾音（波束）问题，不是定位；取决于回声消除后的残留，要样机实测"),
        ],
        tally=[("lin", "竞品形态；IPDnet（旁证）"), ("eq", "同孔径单人定位（Liu）；上边框未补偿时仿真环形更好"), ("ring", "双讲拾音（波束）")],
        gap="没有论文在“阵列装在屏幕边框上、只看前方”的条件下比较线阵与环形；同孔径的对比只有 1 篇仿真（Liu 等）。",
        flip="① 产品只能在上边框开孔、又拿不到摄像头的人脸高度做补偿；② 产品方把双讲拾音放在定位之前、且不再加单独的拾音阵列。出现任一条，改为摄像头模组环形（r = 5 cm）。",
        ask="屏幕上哪里能开孔：下边框能否放 6 个孔（间距 3.5 cm）？还是只能与摄像头一起装在上边框？",
        src=[
            ("Liu 等. Deep Learning Based Stage-wise Two-dimensional Speaker Localization with Large Ad-hoc Microphone Arrays", "https://arxiv.org/abs/2210.10265"),
            ("Wang, Yang, Li. IPDnet. IEEE/ACM TASLP 2024", "https://arxiv.org/abs/2405.07021"),
            ("视源股份 WO2023066213A1", "https://patents.google.com/patent/WO2023066213A1"),
            ("Yealink CN112363112A", "https://patents.google.com/patent/CN112363112A"),
            ("竞品详表：01_场景一_摄像头声源定位/竞品调研/会议产品竞品详表（麦数·距离·痛点）.md", ""),
            ("我们的仿真：记录/阶段小结/2026-12-03_会议中屏方案复核（研究G）.md；调研报告 03_阵列 第 1、6 节", ""),
        ],
    ),
]

CSS = S.CSS + """
.bar{display:flex;justify-content:space-between;align-items:center;color:#5a6675;font-size:11.5px;border-bottom:2px solid #134074;padding-bottom:4px;margin-bottom:8px}
.q{font-size:20px;font-weight:700;margin:4px 0 8px}
.concl{display:grid;grid-template-columns:1fr 92px;gap:10px;background:#134074;color:#fff;border-radius:8px;padding:10px 14px;margin-bottom:6px}
.concl .c{font-size:18px;font-weight:700;line-height:1.45}
.concl .w{font-size:12px;opacity:.92;margin-top:4px;font-weight:400}
.conf{background:#fff;color:#134074;border-radius:8px;text-align:center;padding:6px 0;align-self:center}
.conf .l{font-size:11px}.conf .v{font-size:26px;font-weight:700;line-height:1.2}
h3{font-size:14px;color:#134074;margin:6px 0 2px}
table{font-size:10.3px;table-layout:fixed}
td,th{padding:2px 5px;line-height:1.45}
td:first-child{white-space:nowrap}
.chip{display:inline-block;border-radius:10px;padding:0 8px;font-size:10.5px;font-weight:700;white-space:nowrap}
.chip.lin{background:#134074;color:#fff}.chip.ring{background:#b85c00;color:#fff}.chip.eq{background:#d9e1ea;color:#14202e}
.tally{display:flex;gap:8px;margin:2px 0 6px;font-size:11.5px}
.tally div{flex:1;border:1px solid #d9e1ea;border-radius:6px;padding:4px 8px}
.boxes{display:grid;grid-template-columns:1fr 1fr 1fr;gap:8px;margin-top:6px}
.boxes div{border-radius:6px;padding:6px 10px;font-size:11.8px}
.gap{background:#f1f3f6;border-left:4px solid #5a6675}
.flip{background:#fdeaea;border-left:4px solid #a33}
.ask{background:#fff1e0;border-left:4px solid #b85c00;margin:0}
.boxes b{display:block;margin-bottom:2px}
.src{font-size:10.5px;color:#5a6675;margin-top:8px}
.src a{color:#134074}
.legend{font-size:10.5px;color:#5a6675;margin:2px 0 4px}
"""


def chip(k):
    name, cls = DIR[k]
    return f'<span class="chip {cls}">{name}</span>' if k else "—"


def card(c):
    rows = []
    for lv, who, cond, res, d, lim in c["ev"]:
        rows.append(f"<tr><td>{LEVEL[lv]}</td><td>{html.escape(who)}</td><td>{html.escape(cond)}</td>"
                    f"<td>{html.escape(res)}</td><td>{chip(d) if d in DIR else '—'}</td><td>{html.escape(lim)}</td></tr>")
    tally = "".join(f'<div>{chip(k)} {html.escape(v)}</div>' for k, v in c["tally"])
    src = "；".join((f'<a href="{u}">{html.escape(n)}</a>' if u else html.escape(n)) for n, u in c["src"])
    return f"""<div class="pg">
<div class="bar"><span>结论卡 {c['no']} · {c['layer']}</span><span>2026-12-14 · 会议中屏</span></div>
<div class="q">{html.escape(c['q'])}</div>
<div class="concl"><div><div class="c">{html.escape(c['concl'])}</div><div class="w">{html.escape(c['why'])}</div></div>
<div class="conf"><div class="l">把握程度</div><div class="v">{c['conf']}</div></div></div>
<h3>证据（从强到弱）</h3>
<div class="legend">等级：① 论文实录 > ② 论文仿真 > ③ 竞品 / 专利 > ④ 几何 > ⑤ 我们的仿真（只作补充）。“指向”为这条证据支持哪种阵列。</div>
<table><colgroup><col style="width:10%"><col style="width:17%"><col style="width:16%"><col style="width:31%"><col style="width:9%"><col style="width:17%"></colgroup><thead><tr><th>等级</th><th>证据</th><th>条件</th><th>结果</th><th>指向</th><th>局限</th></tr></thead><tbody>{''.join(rows)}</tbody></table>
<div class="tally">{tally}</div>
<div class="boxes">
<div class="gap"><b>文献缺口</b>{html.escape(c['gap'])}</div>
<div class="flip"><b>什么情况下改结论</b>{html.escape(c['flip'])}</div>
<div class="ask"><b>请 mentor 确认</b>{html.escape(c['ask'])}</div>
</div>
<div class="src"><b>来源</b>：{src}</div>
</div>"""


def build():
    body = "".join(card(c) for c in CARDS)
    return f"<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'><style>{CSS}</style></head><body>{body}</body></html>"


def main():
    tmp = os.path.join(ROOT, "_build", "web", "_print_cards.html")
    os.makedirs(os.path.dirname(tmp), exist_ok=True)
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(build())
    js = ("const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage();"
          "await p.goto('file://'+process.argv[1],{waitUntil:'networkidle'});"
          "await p.pdf({path:process.argv[2],format:'A4',printBackground:true,preferCSSPageSize:true});await b.close();})();")
    subprocess.run(["node", "-e", js, tmp, OUT], check=True)
    os.remove(tmp)
    print("pdf:", OUT)


if __name__ == "__main__":
    main()
