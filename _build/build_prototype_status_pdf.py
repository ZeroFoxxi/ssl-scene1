# -*- coding: utf-8 -*-
"""算法原型现状（会议中屏 · 耳机摄像头），2 页 PDF。只用已有结果，不新跑。

数字来源：
  会议中屏  code/ssl_baseline/out/wake_doa_summary.json（唤醒词定向）、realman_sub_6mic*.json / locata_sub_5mic.json（经典方法实录）、
            realman_eval.json / realman_eval_ft.json（小网络实录）、realman_replay_test.json（连续会议回放）、
            closed_loop_meeting_nn_conf_final_summary.json（闭环仿真）、meeting_ipdnet2_rot0_summary.json（IPDnet2 官方预训练）、
            《2 麦单独总结》MEET 表（波束提升）、记录/实习工作记录.md 11-18 / 12 月（参数量、8 比特、流式耗时）。
  耳机      02_耳机声源定位/仿真与设计记录/60s全流程仿真.md 第 4、4b、5 节；code/earbud_ssl/out/case1_1p1.json（2+1 单次判决）。
输出：记录/阶段小结/算法原型现状（两个方案）.pdf
运行：python _build/build_prototype_status_pdf.py
"""
import os
import sys
import html
import subprocess

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_summary_pdf as S  # noqa: E402

ROOT = S.ROOT
OUT = os.path.join(ROOT, "记录", "阶段小结", "算法原型现状（两个方案）.pdf")
FIG_M = os.path.join(ROOT, "figures", "fig_stream_demo_realman.png")
FIG_E = os.path.join(ROOT, "figures", "earbud_scene60_demo_case2.png")

MEET = [
    ("唤醒词定向", "唤醒词片段 → GEVD-MUSIC（开口前背景白化）→ 方位 + 置信度", "可跑",
     "【仿真】4 麦方阵，≤ 10°：电视关 88–91%；电视与唤醒词一样响 63–74%（RT60 0.6 / 0.3 s）"),
    ("测向 · 经典", "SRP-PHAT、GEVD-MUSIC，开口后 0.5 s 判决", "可跑",
     "【实录】RealMAN 6 麦换人 / 抢话 600 条，≤ 10°：GEVD-MUSIC 70%、SRP-PHAT 62%；LOCATA 5 麦 451 条：65% / 62%"),
    ("测向 · 我们的小网络", "PHAT 特征 + CRNN，0.28 M 参数，每次判决约 2.7 亿次乘加", "可跑（权重在训练机上）",
     "【仿真】95%；【实录】RealMAN 仿真训练 81%，用 RealMAN 另 3 个场景微调后 87%；模拟 8 比特不掉点，权重约 270 KB"),
    ("跟踪 + 转向", "置信度门限 + 圆周卡尔曼 + 云台状态机；远端说话时冻结", "可跑，含流式版",
     "【实录回放】RealMAN 50 段 × 60 s 会议：2 s 内对准 84–85%，每分钟误转 2.3–3.5 次，转向时延中位 0.9–1.0 s"),
    ("闭环", "6 麦线阵 17.5 cm 会议室仿真：说话 → 测向 → 转向 → 入画", "可跑",
     "【仿真】RT60 0.3 / 0.6 s 共 60 段：转向时延中位 0.67 s，2 s 内对准 91%，每分钟误转 0.23 次，入画 82%"),
    ("波束", "5 个预设波束按测向切换；升级为稳健 MVDR", "可跑（离线）",
     "【仿真】6 麦线阵下边框，双讲时目标提升：预设波束 1.0 dB，稳健 MVDR 5.6 dB"),
    ("IPDnet2（主候选）", "官方预训练模型（RealMAN 5 麦圆阵几何）直接用", "可跑，未按我们阵列重训",
     "【仿真】贴墙会议室四种条件平均 ≤ 10°：13–29%（两种安装朝向），低于 SRP-PHAT 40–52%、自适应背景 GEVD-MUSIC 35–67% → 必须按 6 麦线阵重训"),
]

MEET_GAP = [
    ("IPDnet2-Tiny 按 6 麦线阵重训，与小网络、经典方法同条件对比", "定首选方法（04 第 3.4 节）", "需训练（GPU 服务器），待确认后做"),
    ("真人自有录音", "RealMAN 的说话人是音箱播放，真人说话和走动未验证", "需阵列样机或录音设备【待确认】"),
    ("定点化实测", "目前只有模拟 8 比特；芯片工具链上的算子支持、耗时未测", "需芯片工具链【待确认】"),
    ("接真实麦克风实时跑", "流式版已与离线版逐块一致，每 0.1 s 一块耗时中位约 3 ms（Python，云端 CPU）；麦克风输入未测", "有阵列后可直接接"),
]

EAR = [
    ("测向", "GEVD-MUSIC，2+1（每耳 2 麦，定位时副耳转发 1 路），刚性球头部模板", "可跑",
     "【仿真】前方 3 人、嘈杂（SNR 10 dB，RT60 0.5 s），单次判决 ≤ 10°：1 m 99%、2 m 99%、4 m 83%"),
    ("音视频融合", "人脸方位 + 唇动；已知是哪张脸时只在其方位 ±10° 内找峰", "可跑（视觉为模拟）",
     "【仿真】另两人一样响地互相说话（情况 2）：单次判决加唇动 88–91%；60 s 连续对话里纯声学各规则 ≤ 46%"),
    ("锁定（跟谁）", "跟随 / 防抖 / 对话组 / 对话组 + 朝向；IMU 补偿转头", "可跑",
     "【仿真】60 s 连续对话各 40 段：轮流说话时跟随 75–79%、对话组 68–73%；情况 2 对话组 71%，加\"脸朝向佩戴者\"后 89%（朝向判错 15%）/ 74%（判错 30%）"),
    ("增强", "MVDR：本耳 2 麦，或两耳 4 麦", "可跑（离线）",
     "【仿真】情况 2 目标提升：本耳 2 麦 2.2–3.7 dB，两耳 4 麦 3.5–5.0 dB；右耳信号晚到 16–32 ms 时两耳组阵降到与本耳 2 麦相同"),
]

EAR_GAP = [
    ("实录验证", "目前全部是仿真；公开实录（LOCATA 助听器、人工头）离线验证尚未做", "不需硬件，可先做"),
    ("实测头部传递函数", "刚性球模型与真实头型有差距（换头型不重训时公开结果误差 11° → 33°）", "等数据访问【待确认】"),
    ("朝向判断的判错率", "情况 2 的效果取决于视觉能否判准\"脸是否朝向佩戴者\"", "问视觉同事【待确认】"),
    ("目标说话人提取", "只靠 MVDR 在情况 2 只有 3.5–5 dB", "需模型与算力，可先在服务器估上限"),
]

CSS = S.CSS + """
.fig{display:block;max-width:100%;max-height:58mm;margin:4px auto 4px}
.fige{display:block;max-height:78mm;margin:4px auto 4px}
h3{font-size:14px;color:#134074;margin:8px 0 4px}
table{font-size:10.5px}
td,th{padding:3px 5px}
.note{font-size:10.5px}
"""


def t(head, rows):
    th = "".join(f"<th>{h}</th>" for h in head)
    body = "".join("<tr>" + "".join(f"<td>{html.escape(v)}</td>" for v in r) + "</tr>" for r in rows)
    return f"<table><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table>"


def build():
    p1 = f"""<div class="pg">
<h1>算法原型现状：会议中屏 · 耳机摄像头</h1>
<div class="sub">2026-12-14 · 只汇总已有结果 · 【实录】公开真实录音；【实录回放】公开录音拼成的连续会议；【仿真】我们的房间仿真；【待确认】</div>
<h2>会议中屏：从唤醒定向到转向、波束都能离线跑通，主候选 IPDnet2 还没按我们阵列重训</h2>
<div class="key"><b>一句话</b>：经典方法 + 我们的小网络组成的原型已在公开实录上验证：连续会议回放中 2 s 内对准 84–85%、每分钟误转 2–3 次。下一步是把主候选 IPDnet2-Tiny 按 6 麦线阵重训，与它同条件对比后定方法。</div>
{t(["模块", "做法", "状态", "已有结果"], MEET)}
<img class="fig" src="file://{FIG_M}">
<div class="note">上图：RealMAN 实录拼成的 60 s 会议（OfficeRoom3），小网络流式转向；灰条为说话人真值，蓝线为摄像头朝向，圆点为测向（颜色为置信度）。可现场演示的形式：读一段多通道录音，输出方位、置信度和摄像头朝向曲线（CPU 即可）。</div>
<h3>还缺什么</h3>
{t(["缺口", "为什么要做", "条件"], MEET_GAP)}
</div>"""

    p2 = f"""<div class="pg">
<h2>耳机摄像头：60 s 多人对话全流程能在仿真里跑通，还没有实录结果</h2>
<div class="key"><b>一句话</b>：测向、音视频融合、锁定、增强四步都已实现，但全部是仿真（刚性球头部、视觉为假设参数）。轮流说话时锁定正确 68–79%；另两人互相说话时要靠唇动和"脸是否朝向佩戴者"（71% → 89%）。下一步先用公开实录做离线验证。</div>
{t(["模块", "做法", "状态", "已有结果"], EAR)}
<img class="fige" src="file://{FIG_E}">
<div class="note">上图：评测集第一段（事先固定，不挑选），情况 2：对面 3 人中两人互相说话。上为纯声学 + 跟随，下为高帧率档 + 对话组；前 30 s 锁在另外两人身上，佩戴者第一次回话后才锁住目标——"第一次对话往来之前该锁谁"是目前最大的短板，朝向线索主要解决这一点。</div>
<h3>还缺什么</h3>
{t(["缺口", "为什么要做", "条件"], EAR_GAP)}
</div>"""
    return f"<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'><style>{CSS}</style></head><body>{p1}{p2}</body></html>"


def main():
    tmp = os.path.join(ROOT, "_build", "web", "_print_proto.html")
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
