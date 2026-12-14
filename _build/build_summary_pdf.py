# -*- coding: utf-8 -*-
"""调研结论速览（3 页）：两个方案的结论阶梯、选型状态、两方案对比要点。

数字全部取自各调研报告与仿真记录（来源见每格括注），不新增结论。
输出：记录/阶段小结/调研结论速览（3 页）.pdf
运行：python _build/build_summary_pdf.py
"""
import os
import sys
import html
import subprocess

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_research_web as W  # noqa: E402
import build_overview_pdf as O  # noqa: E402

ROOT = W.ROOT
OUT = os.path.join(ROOT, "记录", "阶段小结", "调研结论速览（3 页）.pdf")

MEET_ROWS = [
    ("①", "为什么做", "远端看不清谁在说话；听声找人、摄像头对准，是同类会议产品的常见卖点。指标：误差 ±5°，换人后 1 s 内给出新方向。"),
    ("②", "竞品", "会议中屏用 4–24 麦（中位 8）、多为横向线阵，摄像头居中；跟人靠“声音给方向 + 视觉取景”；公开精度只有思必驰 ±5°、讯飞 ±10°。"),
    ("③", "阵列", "6 麦；屏下横向线阵（竞品同款，远端安静时定位更好）与摄像头模组环形（双讲定位和拾音更好）二选一，待 mentor 定（见第 2 页）。"),
    ("④", "算法", "测向：当前原型用我们的 CRNN（0.28 M，RealMAN 实录 87%），主候选 IPDnet2-Tiny（0.5 M，可同时输出两个声源）重训后同条件对比再定，GEVD-MUSIC 基线；波束用 5 个预设波束按测向切换。"),
]
EB_ROWS = [
    ("①", "为什么做", "帮听力损失人群和嘈杂环境中的人，听清视野里正在和自己说话的人。"),
    ("②", "竞品", "助听器每耳 2 麦、两耳组成 4 麦双耳波束；增强都跟着头走或不分方向去噪。用摄像头选人还没有量产耳机。"),
    ("③", "阵列", "每耳 2 个外置麦，两耳组成 4 麦。单只耳机的波束甩不到侧面，两耳组阵可以，前提是两耳之间有毫秒级音频链路。"),
    ("④", "算法", "定位用 GEVD-MUSIC + 唇动门控（仿真 82–98%）；增强有链路用两耳可转向波束，没有链路或多人一样响用提取网络。"),
]

# (方案, 选型项, 当前选择, 状态, 状态类别 done/wait/test)
DECISIONS = [
    ("会议中屏", "麦克风数量", "先 6 麦，4 麦作低成本版", "已定（mentor 12-08）", "done"),
    ("会议中屏", "阵列形态 / 位置", "两个候选：屏下 6 麦横向线阵 / 摄像头模组 6 麦环形，原型两种都跑", "待 mentor 定", "wait"),
    ("会议中屏", "测向算法", "IPDnet2-Tiny 首选；我们的 CRNN 备选；GEVD-MUSIC 基线", "做原型时同条件对比后定", "test"),
    ("会议中屏", "波束", "5 个预设波束按测向切换；升级加稳健 MVDR", "已选（仿真依据）", "done"),
    ("耳机", "阵列", "每耳 2 麦，两耳组成 4 麦", "已定（11-18 方案）", "done"),
    ("耳机", "定位算法", "GEVD-MUSIC + 唇动门控背景白化 + 视觉软融合", "已选（11-18 仿真）", "done"),
    ("耳机", "增强", "有两耳毫秒级链路：可转向波束；没有：提取网络", "待硬件确认链路", "wait"),
]

LIN_CIRC = [
    ("定位：远端安静（误差 ≤ 10° 的比例）", "86%", "80%", "仿真，120 间会议室，麦克风失配 1 dB / 5°"),
    ("定位：双讲时", "75%", "78%", "同上"),
    ("定位：摄像头粗转向（误差 ≤ 20°）", "97%", "89%", "方案复核仿真；剩下由摄像头人脸检测细调"),
    ("波束拾音：远端安静时", "各方案只差 -0.2 至 0.4 dB", "同左", "仿真，120 间会议室"),
    ("波束拾音：双讲（压屏下扬声器回声）", "+1.0 dB", "+7.0 dB", "同上；回声消除后只剩 50 ms 后的尾巴时，约 +0.4 dB 对 +2.3 dB"),
    ("稳健 MVDR 波束：双讲", "5.6 dB", "8.9 dB", "仿真，120 间会议室"),
    ("低频聚焦（500 Hz）", "1.2 dB", "6.0 dB", "自由场计算"),
    ("竞品", "能看出摆法的带屏设备多为横向线阵", "主要见于 360° 桌面设备（中屏有一个推广文说法）", "12-09 竞品调研"),
    ("论文", "同麦数下误差不大于环形（IPDnet：6 麦 1.2° vs 1.6°）", "—", "IPDnet、Liu 等"),
]

COMPARE = [
    ("网络用在哪", "测向（必需）；增强为可选升级", "增强（必需，只靠波束只有 3.5–5 dB）"),
    ("模型规模", "0.5 M 参数、0.2 G FLOPs/s", "0.17–0.7 M（可转向增强）；0.5–2 M（提取网络）"),
    ("数据与代码", "RealMAN 公开实录 + 开源代码（MIT），我们已能在 CPU 上跑", "仿真为主；LOCATA、EasyCom 公开实录可做测试"),
    ("外部依赖", "少：Mamba 层芯片是否支持", "多：两耳链路、耳机 NPU 算力、视觉指标"),
    ("已有积累", "测向小网络训练、微调、实录回放、闭环仿真", "定位与 60 s 多人对话仿真；增强网络从零开始"),
]

CSS = """
@page{size:A4;margin:12mm}
body{font:13px/1.6 "PingFang SC","Microsoft YaHei","Noto Sans CJK SC",sans-serif;color:#14202e;margin:0}
.pg{break-after:page;padding:2mm 2mm 0}
.pg:last-child{break-after:auto}
h1{font-size:24px;margin:0 0 4px}
h2{font-size:18px;margin:0 0 6px;color:#134074}
.sub{color:#5a6675;font-size:12px;margin-bottom:12px}
.key{background:#eaf2f8;border-left:4px solid #134074;padding:8px 12px;margin:8px 0 12px;font-size:13.5px}
.two{display:grid;grid-template-columns:1fr 1fr;gap:12px}
.col h3{margin:0 0 6px;font-size:15px;color:#134074}
.step{display:grid;grid-template-columns:30px 1fr;gap:8px;background:#134074;color:#fff;border-radius:6px;padding:8px 10px;margin-bottom:6px}
.step .n{font-size:18px;font-weight:700;text-align:center}
.step .t{font-weight:700}
.step .c{font-size:12px;line-height:1.5}
table{border-collapse:collapse;width:100%;font-size:11.5px;margin:4px 0 8px}
th{background:#134074;color:#fff;text-align:left;padding:4px 7px}
td{padding:4px 7px;vertical-align:top;border-bottom:1px solid #d9e1ea}
tbody tr:nth-child(odd) td{background:#eaf2f8}
.s{font-weight:700;white-space:nowrap}
.s.done{color:#1f7a6e}.s.wait{color:#b85c00}.s.test{color:#134074}
.note{color:#5a6675;font-size:11.5px}
.ask{background:#fff1e0;border-left:4px solid #b85c00;padding:8px 12px;font-size:12.5px;margin-top:8px}
"""


def steps(rows):
    return "".join(f'<div class="step"><span class="n">{n}</span><span><span class="t">{t}</span><br>'
                   f'<span class="c">{html.escape(c)}</span></span></div>' for n, t, c in rows)


def table(head, rows, status_col=None):
    th = "".join(f"<th>{h}</th>" for h in head)
    body = []
    for r in rows:
        cells = []
        for i, v in enumerate(r[:len(head)]):
            if status_col is not None and i == status_col:
                cells.append(f'<td class="s {r[-1]}">{html.escape(v)}</td>')
            else:
                cells.append(f"<td>{html.escape(v)}</td>")
        body.append("<tr>" + "".join(cells) + "</tr>")
    return f"<table><thead><tr>{th}</tr></thead><tbody>{''.join(body)}</tbody></table>"


def build():
    p1 = f"""<div class="pg">
<h1>声源定位 + 波束：调研结论速览</h1>
<div class="sub">2026-12-11 · 两个方案都已按“价值 → 竞品 → 阵列 → 算法”调研完；下一步做算法原型、Python 仿真看效果</div>
<div class="key"><b>一句话</b>：会议中屏的网络用在测向（IPDnet2-Tiny，0.5 M），数据和开源代码现成、外部依赖少；耳机测向用经典方法就够，网络用在增强，能不能做成取决于两耳链路、耳机 NPU 和视觉三项确认。</div>
<div class="two"><div class="col"><h3>会议中屏</h3>{steps(MEET_ROWS)}</div><div class="col"><h3>耳机摄像头</h3>{steps(EB_ROWS)}</div></div>
</div>"""
    p2 = f"""<div class="pg">
<h2>选型状态：哪些已定，哪些还要定</h2>
{table(["方案", "选型项", "当前选择", "状态"], DECISIONS, status_col=3)}
<h2>待定的关键一项：会议中屏用线阵还是环形（定位 + 波束一起看）</h2>
<div class="key">12-02 按“拾音”选了摄像头模组环形（压屏下扬声器回声更好）；12-08 起主线改为“定位”并要和竞品同硬件比，12-09 查到带屏竞品全是横向线阵、远端安静时线阵测向更好，报告改为推荐线阵。但把双讲一起算进来，环形的定位和拾音都不差甚至更好，两者各有所长；这次改动还没和 mentor 确认。</div>
{table(["比较项", "屏下 6 麦横向线阵", "摄像头模组 6 麦环形", "依据"], LIN_CIRC)}
<div class="note">定位 + 波束合起来看：线阵只在远端安静时定位更好（+6 个点）；双讲时环形定位持平略好（+3 个点），拾音也更好（MVDR +3.3 dB，5 个预设波束 +6 dB）。摄像头只需要声音给出 20° 内的粗方向、再由人脸细调，这一口径下两者都在 89% 以上。线阵的主要理由是竞品带屏设备都用线阵（便于同硬件比算法）。6 麦以内只能选一组，“线阵定位 + 环形拾音”要 12 麦，超出 mentor 12-08 的 4 / 6 麦范围。<br>线阵领先的前提是装在下边框。只能装上边框（和摄像头在一起）且不补偿仰角时，线阵测向 67–82%，与环形相当，环形还多拾音优势。</div>
<div class="ask"><b>请 mentor 定</b>：双讲拾音在产品里的优先级（重要 → 摄像头模组环形；要和竞品同硬件比 → 屏下横向线阵）；麦克风能否放下边框。原型阶段两种阵列都跑，结果一起拿去讨论。</div>
</div>"""
    p3 = f"""<div class="pg">
<h2>两个方案对比要点</h2>
{table(["", "会议中屏", "耳机摄像头"], COMPARE)}
<div class="key"><b>判断</b>：要在 part time 期间走完“torch 训练测试 → 量化、裁剪、定点化”，会议中屏更稳；耳机新意更大，但定位之外的环节卡在硬件和视觉确认上。最终做哪个，等原型结果出来后和 mentor 讨论。</div>
<h2>接下来（mentor 12-11：有了算法原型才能讨论下一步）</h2>
<table><thead><tr><th>先后</th><th>做什么</th><th>产出</th></tr></thead><tbody>
<tr><td>1</td><td>会议中屏原型：IPDnet2-Tiny 与 CRNN、GEVD-MUSIC 同条件对比（线阵为主、环形对照）；测向驱动 5 个预设波束闭环仿真</td><td>测向准确率对比、波束增强量、跟踪效果图</td></tr>
<tr><td>2</td><td>麦克风摆放讲解（mentor 12-10 布置，12-17 / 18）</td><td>文档已有，配 PPT</td></tr>
<tr><td>3</td><td>耳机原型：GEVD-MUSIC 在 LOCATA 助听器公开实录上跑，加两耳 MVDR</td><td>实录定位误差，与论文 7.2–11.8° 对比</td></tr>
</tbody></table>
<div class="note">细节查阅：《调研总览（两个方案）》PDF（87 页，第 1 页为目录式结论，点击可跳转）。</div>
</div>"""
    return f'<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><title>调研结论速览</title><style>{CSS}</style></head><body>{p1}{p2}{p3}</body></html>'


def main():
    tmp = os.path.join(ROOT, "_build", "web", "_print_summary.html")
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
