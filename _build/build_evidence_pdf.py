# -*- coding: utf-8 -*-
"""结论 + 原文证据（样张，会议中屏 3 条结论）。

每条结论下列出证据卡：原文表格 / 图片截图（红框标关键行）、原文段落截图（黄色标关键句）+ 中文译文、
出处（作者、标题、页码、表号）与可点击链接、这条证据说明什么、条件与局限。我们自己的评测给图、数据集链接和结果文件路径。

原文截图（_build/web/evidence/）由 _build/tools/quotecrop.py、tablecrop.py 从 arXiv 原文 PDF 裁出：
  t_ipd_t5 / q_ipd_t5   IPDnet arXiv 2405.07021 第 12 页 表 V 与左栏正文
  t_ipd_t3 / f_ipd_fig4 IPDnet 第 10 页 表 III；第 7 页 图 4
  t_liu_t4 / q_liu_t4   Liu 等 arXiv 2210.10265 第 7 页 表 IV 与左栏正文
  t_liu_t8 / q_liu_t8 / q_liu_t9  同上 第 8 页 表 VIII 与左栏正文
  t_ipd2_t1 / q_ipd2_res / q_ipd2_data  IPDnet2 arXiv 2509.21900 第 4 页 表 1 与正文、第 3 页 3.1 节
  q_realman             RealMAN arXiv 2406.19959 第 1 页 摘要
  q_logi                Logitech Rally Bar 规格书 第 3 页
我们的数字：code/ssl_baseline/out/realman_sub_*.json、locata_sub_*.json、realman_eval.json、realman_eval_ft.json、
           meeting_ipdnet2_rot{0,45}_summary.json
输出：记录/阶段小结/结论与原文证据_样张（会议中屏）.pdf
运行：python _build/build_evidence_pdf.py
"""
import os
import json
import html
import subprocess
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "记录", "阶段小结", "结论与原文证据_样张（会议中屏）.pdf")
EV = os.path.join(ROOT, "_build", "web", "evidence")
RES = os.path.join(ROOT, "code", "ssl_baseline", "out")

for f in ["Microsoft YaHei", "Noto Sans CJK SC", "WenQuanYi Zen Hei", "SimHei"]:
    if any(f == x.name for x in font_manager.fontManager.ttflist):
        plt.rcParams["font.family"] = f
        break
plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "font.size": 12,
                     "axes.titlesize": 12.5, "axes.titleweight": "bold", "axes.titlelocation": "left"})
NAVY, GREY, ORANGE, RED = "#134074", "#b8c4d0", "#b85c00", "#b23a3a"

URL = {
    "ipdnet": "https://arxiv.org/abs/2405.07021",
    "liu": "https://arxiv.org/abs/2210.10265",
    "ipdnet2": "https://arxiv.org/abs/2509.21900",
    "realman": "https://arxiv.org/abs/2406.19959",
    "logi": "https://www.logitech.com/content/dam/logitech/en_in/video-collaboration/pdf/rallybar.pdf",
    "iflytek": "https://cdn.iflyos.cn/public/C4203-N02C%E5%8F%8C%E9%BA%A6%E9%99%8D%E5%99%AA%E8%8A%AF%E7%89%87%E4%BA%A7%E5%93%81%E8%A7%84%E6%A0%BC%E4%B9%A6V1.1_Brief.pdf",
    "hub3": "https://learn.microsoft.com/en-us/surface-hub/surface-hub-3-techspecs",
    "yealink": "https://patents.google.com/patent/CN112363112A/zh",
    "cvte": "https://patents.google.com/patent/WO2023066213A1/zh",
    "s3": "https://download.discomp.cz//Huawei/Datasheets/Huawei%20Ideahub%20S3%20Datasheet.pdf",
    "hisense": "https://tech.china.com/articles/20260717/202607171920052.html",
    "newline": "https://news.mydrivers.com/1/827/827504.htm",
    "xiaomi": "https://www.52audio.com/archives/237618.html",
}


def acc(name, method="GEVD-MUSIC", subset="全部", key="acc10"):
    with open(os.path.join(RES, name), encoding="utf-8") as f:
        return 100 * json.load(f)["methods"][method][subset][key]


def save(fig, name):
    p = os.path.join(EV, name)
    fig.savefig(p, dpi=200, bbox_inches="tight")
    plt.close(fig)
    return p


def label_bars(ax, rects, vals, fmt="{:.0f}%", size=11.5):
    for r, v in zip(rects, vals):
        ax.text(r.get_x() + r.get_width() / 2, r.get_height(), fmt.format(v), ha="center", va="bottom",
                fontsize=size, fontweight="bold")


# ---------------- 图：我们的评测 ----------------
def fig_subarrays(rows, title, sub, name):
    from matplotlib.patches import Patch
    fig, ax = plt.subplots(figsize=(6.0, 3.1))
    g = [acc(f) for _, f in rows]
    s = [acc(f, "SRP-PHAT") for _, f in rows]
    x = range(len(rows))
    two = ["2 麦" in n for n, _ in rows]
    r1 = ax.bar([i - 0.19 for i in x], g, 0.36, color=[GREY if t else NAVY for t in two])
    r2 = ax.bar([i + 0.19 for i in x], s, 0.36, color="none", edgecolor=["#8795a3" if t else NAVY for t in two],
                hatch="///", linewidth=1.2)
    label_bars(ax, r1, g, size=10.5)
    label_bars(ax, r2, s, size=9.5)
    ax.set_xticks(list(x), [n for n, _ in rows])
    ax.set_ylim(0, 95)
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    ax.set_title(title)
    ax.set_xlabel(sub, fontsize=9.5, color="#5a6675")
    ax.legend(handles=[Patch(color=NAVY, label="GEVD-MUSIC"), Patch(facecolor="none", edgecolor=NAVY, hatch="///", label="SRP-PHAT")],
              frameon=False, loc="upper left", fontsize=9, ncol=2)
    return save(fig, name)


def fig_liu():
    fig, a = plt.subplots(figsize=(5.2, 3.0))
    x = [0, 1]
    w = 0.34
    lin, ring = [2.585, 10.164], [2.129, 15.405]
    r1 = a.bar([i - w / 2 for i in x], lin, w, color=NAVY, label="线阵")
    r2 = a.bar([i + w / 2 for i in x], ring, w, color=ORANGE, label="环形")
    label_bars(a, r1, lin, "{:.1f}°", 11)
    label_bars(a, r2, ring, "{:.1f}°", 11)
    a.set_xticks(x, ["一人说话（表 IV）", "两人同时说（表 VIII）"])
    a.set_yticks([])
    a.spines["left"].set_visible(False)
    a.set_ylim(0, 18.5)
    a.legend(frameon=False, loc="upper left")
    a.set_title("CNN-ULD 平均误差（20 dB，越低越好）")
    return save(fig, "c_liu.png")


def fig_method():
    fig, a = plt.subplots(figsize=(6.2, 3.2))
    names = ["SRP-PHAT", "GEVD-MUSIC", "小网络\n仿真训练", "小网络\n+ 实录微调"]
    vals = [acc("realman_eval.json", "SRP-PHAT"), acc("realman_eval.json"),
            acc("realman_eval.json", "小网络（仿真训练）"), acc("realman_eval_ft.json", "小网络（仿真训练）")]
    r = a.bar(names, vals, color=[GREY, GREY, NAVY, NAVY], width=0.6)
    label_bars(a, r, vals, size=12)
    a.set_ylim(0, 100)
    a.set_yticks([])
    a.spines["left"].set_visible(False)
    a.set_title("RealMAN 实录 6 麦：误差 ≤ 10° 的比例（600 条）")
    return save(fig, "c_method.png"), vals


# ---------------- 页面零件 ----------------
TAG = {"lr": ("论文 · 真实录音", "#1f7a6e"), "ls": ("论文作者的仿真", "#2f6db5"), "our": ("我们在公开实录上测", "#6a3fa0"),
       "sim": ("我们的仿真", "#4a6a8a"), "comp": ("竞品 / 专利", ORANGE)}
STANCE = {"ok": ("✔ 支持", "#1f7a6e", "#e3f1ec"), "mid": ("◐ 部分支持", "#8a6400", "#fff3d6"),
          "bad": ("✖ 反例 / 削弱", RED, "#f8e1e1")}
LEVEL = {3: ("证据强", "#1f7a6e"), 2: ("证据中等", "#c98a00"), 1: ("证据弱", RED)}


def img(name, cap, w="100%"):
    return (f'<figure style="width:{w}"><img src="file://{os.path.join(EV, name)}">'
            f'<figcaption>{cap}</figcaption></figure>')


KEEP = [False]


def card(no, tag, stance, title, cite, url, loc, point, figs="", zh=None, cond=None, lim=None, extra=""):
    t, col = TAG[tag]
    st, scol, sbg = STANCE[stance]
    parts = [f'<div class="card" style="border-left-color:{scol}"><div class="ch"><h3 class="tt"><span class="no">{no}</span> {title}</h3>'
             f'<span class="tag" style="background:{col}">{t}</span>'
             f'<span class="st" style="color:{scol};background:{sbg}">{st}</span></div>',
             f'<div class="point" style="background:{sbg};border-color:{scol}">{point}</div>',
             f'<div class="cite">{cite}　<span class="loc">{loc}</span>' + (f'<br><a href="{url}">{url}</a>' if url else "") + '</div>']
    if figs:
        parts.append(f'<div class="figs">{figs}</div>')
    if zh:
        parts.append(f'<div class="zh"><span class="k">译文</span>{zh}</div>')
    if cond:
        parts.append(f'<div class="cond"><span class="k">条件</span>{cond}</div>')
    if lim:
        parts.append(f'<div class="lim"><span class="k">局限</span>{lim}</div>')
    parts.append(extra + "</div>")
    if KEEP[0]:
        KEEP[0] = False
        parts.append("</div>")
    return "".join(parts)


def head(no, claim, level, tiles, plan, change):
    lab, col = LEVEL[level]
    tl = "".join(f'<div class="tile" style="border-top-color:{STANCE[s][1]}"><div class="big" style="color:{STANCE[s][1]}">{b}</div>'
                 f'<div class="small">{sm}</div></div>' for b, sm, s in tiles)
    KEEP[0] = True
    return (f'<div class="keep"><div class="sec"><div class="sh"><span class="cn">结论 {no}</span>'
            f'<span class="lv" style="background:{col}">{lab}</span></div>'
            f'<h2 class="claim">{claim}</h2><div class="tiles">{tl}</div>'
            f'<div class="plan"><span class="k">对方案</span>{plan}</div>'
            f'<div class="plan"><span class="k" style="background:#5a6675">何时改</span>{change}</div></div>')


# ---------------- 内容 ----------------
def build():
    rm_rows = [("2 麦\n12 cm", "realman_sub_2mic_12cm.json"), ("3 麦\n12 cm", "realman_sub_3mic_12cm.json"),
               ("5 麦\n12 cm", "realman_sub_5mic_12cm.json"), ("6 麦\n15 cm", "realman_sub_6mic_15cm.json")]
    lo_rows = [("2 麦\n16 cm", "locata_sub_2mic_16cm.json"), ("2 麦\n8 cm", "locata_sub_2mic_8cm.json"),
               ("2 麦\n4 cm", "locata_sub_2mic_4cm.json"), ("5 麦\n16 cm", "locata_sub_5mic.json")]
    fig_subarrays(rm_rows, "RealMAN 实录：误差 ≤ 10° 的比例", "5 个房间 · 600 条；同一排麦按通道取子集，间距 3 cm", "c_rm_mics.png")
    fig_subarrays(lo_rows, "LOCATA 实录：误差 ≤ 10° 的比例", "1 个房间 · 451 条；DICIT 中间 5 麦按通道取子集，间距 4 cm", "c_lo_mics.png")
    fig_liu()
    _, mv = fig_method()
    mv = [round(v) for v in mv]
    rm2 = [acc(f"realman_sub_2mic_{d}.json") for d in ("3cm", "6cm", "12cm", "15cm")]
    rm6 = acc("realman_sub_6mic_15cm.json")
    lo5 = acc("locata_sub_5mic.json")
    lo2 = [acc(f"locata_sub_2mic_{d}.json") for d in ("4cm", "8cm", "16cm")]
    S = []

    # ---- 封面 ----
    def lv(n):
        lab, col = LEVEL[n]
        return f'<span class="lv s" style="background:{col}">{lab[2:]}</span>'

    def cnt(ok, bad):
        return f'<span class="cok">✔ {ok}</span> <span class="cbad">✖ {bad}</span>'

    S.append(f"""
<div class="cover">
 <h1 class="t1">会议中屏：结论与原文证据</h1>
 <div class="t2">样张 · 3 条结论 · 10 条证据 · 2026-12-14</div>
 <table class="sum"><colgroup><col style="width:17%"><col style="width:7%"><col style="width:30%"><col style="width:11%"><col style="width:35%"></colgroup>
 <tr><th>结论</th><th>强度</th><th>关键数字</th><th>证据</th><th>对方案</th></tr>
 <tr><td><b>1 用 6 麦</b></td><td>{lv(3)}</td>
     <td>论文实录 4 → 8 麦：5° 漏检 <b>37% → 25%</b><br>RealMAN 实录：6 麦 <b>{rm6:.0f}%</b> vs 2 麦 {min(rm2):.0f}–{max(rm2):.0f}%</td>
     <td>{cnt(3, 1)}<br><span class="ev">E1–E4</span></td><td>原型与评测按 6 麦；4 麦作低成本对照，2 麦不作主方案</td></tr>
 <tr><td><b>2 倾向线阵</b></td><td>{lv(2)}</td>
     <td>两人同时说：线阵 <b>10.2°</b> vs 环形 15.4°<br>一人说话：线阵 2.6° vs 环形 2.1°</td>
     <td>{cnt(2, 1)}<br><span class="ev">E5–E7</span></td><td>按横向线阵沿边框排开；开孔位置【待确认】</td></tr>
 <tr><td><b>3 测向用神经网络</b></td><td>{lv(2)}</td>
     <td>RealMAN 实录：小网络 <b>{mv[2]:.0f}–{mv[3]:.0f}%</b> vs 经典 {mv[0]:.0f}–{mv[1]:.0f}%<br>IPDnet2-Tiny 计算量为 SRP-DNN 的 <b>1/38</b></td>
     <td>{cnt(2, 1)}<br><span class="ev">E8–E10</span></td><td>原型用小网络，经典方法作基线；IPDnet2-Tiny 重训后同条件对比</td></tr>
 </table>

 <div class="box2">
  <div class="bx"><div class="bh">强度怎么评</div>
   <div>{lv(3)} 论文真实录音与我们在公开实录上的评测都支持；反例有可解释的原因</div>
   <div>{lv(2)} 支持证据只有仿真或单一数据集，或存在未能排除的反例</div>
   <div>{lv(1)} 只有竞品做法或我们的判断</div></div>
  <div class="bx"><div class="bh">证据卡怎么读</div>
   <div><span class="st" style="color:#1f7a6e;background:#e3f1ec">✔ 支持</span> <span class="st" style="color:#8a6400;background:#fff3d6">◐ 部分支持</span> <span class="st" style="color:{RED};background:#f8e1e1">✖ 反例 / 削弱</span>　卡片右上角</div>
   <div><span class="tag" style="background:#1f7a6e">论文 · 真实录音</span> <span class="tag" style="background:#2f6db5">论文作者的仿真</span> <span class="tag" style="background:#6a3fa0">我们在公开实录上测</span> <span class="tag" style="background:#4a6a8a">我们的仿真</span> <span class="tag" style="background:{ORANGE}">竞品 / 专利</span></div>
   <div>每张卡顺序：<b>一句话结论</b> → 出处（页码、表号、链接）→ 原文截图 → 译文 → 条件 / 局限</div>
   <div><span class="hl">黄色</span> 原文关键句　<span class="rb">红框</span> 原文表格关键行　链接可点击；PDF 左侧有书签</div></div>
 </div>

 <div class="bh" style="margin-top:10px">术语</div>
 <table class="gl"><colgroup><col style="width:22%"><col style="width:78%"></colgroup>
  <tr><td>误差 ≤ 10° 的比例</td><td>测出的方向与真实方向相差不超过 10° 的判决所占比例，<b>越高越好</b></td></tr>
  <tr><td>漏检率（MDR）</td><td>有人说话但没有在容限内测到的比例，<b>越低越好</b>；容限 5° / 10° 指误差在此以内才算测对</td></tr>
  <tr><td>平均误差（MAE）</td><td>平均角度误差，单位度，越低越好</td></tr>
  <tr><td>GEVD-MUSIC、SRP-PHAT</td><td>两种经典测向方法，不需要训练，作基线</td></tr>
  <tr><td>孔径 / 间距</td><td>阵列两端麦克风的距离 / 相邻麦克风的距离</td></tr>
  <tr><td>换人 / 抢话</td><td>把两段单人实录前后拼接（说话人切换）/ 叠加（两人同时说），测切换后 0.5 s 内的判决</td></tr>
  <tr><td>线阵 / 环形</td><td>麦克风排成一条直线 / 排在一个圆上</td></tr>
 </table>
</div>""")

    # ---- 结论 1 ----
    S.append(head(1, "用 6 麦：真实录音上麦越多越准，2 麦在多数房间明显不够", 3,
                  [("37% → 25%", "论文实录：4 → 8 麦，5° 内漏检率（E1）", "ok"),
                   (f"{rm6:.0f}% vs ≤ {max(rm2):.0f}%", "我们测 RealMAN：6 麦 vs 各种间距 2 麦（E3）", "ok"),
                   (f"{lo2[1]:.0f}% vs {lo5:.0f}%", "反例 LOCATA 一个房间：2 麦 8 cm vs 5 麦（E4）", "bad")],
                  "原型和评测按 6 麦做；4 麦作低成本对照（10° 口径下与 6 麦差别小）；2 麦只用于单人大致方向 + 人脸确认，不作主方案。",
                  "在我们的阵列实录上，4 麦与 6 麦在 5° 和两人同时说的条件下也差不多时，可降到 4 麦。"))
    S.append(card("E1", "lr", "ok", "IPDnet 表 V：LOCATA 真实录音，4 / 8 / 12 麦",
                  "Y. Wang, B. Yang, X. Li. <i>IPDnet: A Universal Direct-Path IPD Estimation Network for Sound Source Localization</i>. IEEE/ACM TASLP 2024",
                  URL["ipdnet"], "arXiv 版第 12 页 · 表 V + 左栏正文",
                  "同一个模型、同一批真实录音，只换麦数：5° 内漏检率 4 麦 <b>37.1%</b> → 8 麦 <b>25.1%</b> → 12 麦 <b>23.1%</b>；8 → 12 麦几乎不再提升。",
                  img("t_ipd_t5.png", "原文表 V（红框：5° 容限下的漏检率 MDR）", "49%") + img("q_ipd_t5.png", "原文正文（黄色为关键句）", "49%"),
                  zh="可以看到，随着麦克风数量增加，各项指标逐步改善，在误差容限为 5° 时尤其明显，说明麦克风越多，直达声相位差（DP-IPD）估计越准。",
                  cond="LOCATA Benchmark2（机器人头上的 12 麦阵列）真实录音，6 个任务平均，含运动声源、最多 2 人；模型用仿真数据训练。",
                  lim="10° 口径下三者差别很小（4.7% / 5.5% / 5.1%）；8、12 麦子阵是立体阵并同时估仰角，不完全是“同平面只加麦”。"))
    S.append(card("E2", "ls", "ok", "IPDnet 表 III：仿真，2 / 4 / 6 麦线阵与环形",
                  "同 E1", URL["ipdnet"], "arXiv 版第 10 页 · 表 III；第 7 页 · 图 4（阵列几何）",
                  "10° 内漏检率：2 麦 <b>8.3%</b> → 4 麦线阵 <b>5.4%</b> → 6 麦线阵 <b>4.7%</b>；环形 4 麦 4.7% → 6 麦 3.5%。麦数越多漏检越低，主要收益在 2 → 4 麦。",
                  img("t_ipd_t3.png", "原文表 III（红框：在线、固定阵列的 IPDnet，本文方法）", "100%")
                  + img("f_ipd_fig4.png", "原文图 4：线阵间距 4 cm；环形半径 4 cm", "30%"),
                  cond="仿真，每段两个说话人、运动、重叠率 0–1。",
                  lim="仿真；4 → 6 麦只降 0.7–1.2 个点。"))
    S.append(card("E3", "our", "ok", "我们测 RealMAN 公开实录：同一排麦按通道取 2 / 3 / 5 / 6 麦",
                  "数据：B. Yang 等 <i>RealMAN: A Real-Recorded and Annotated Microphone Array Dataset</i>（NeurIPS 2024 数据集）",
                  URL["realman"], "结果文件：code/ssl_baseline/out/realman_sub_*.json",
                  f"同样 12 cm 孔径，2 → 3 → 5 麦为 <b>{acc('realman_sub_2mic_12cm.json'):.0f} → {acc('realman_sub_3mic_12cm.json'):.0f} → {acc('realman_sub_5mic_12cm.json'):.0f}%</b>，6 麦 <b>{rm6:.0f}%</b>；"
                  f"各种间距（3–15 cm）的 2 麦只有 {min(rm2):.0f}–{max(rm2):.0f}%。",
                  img("c_rm_mics.png", "我们的评测：0.5 s 判决，经典方法不训练；灰色为 2 麦", "62%"),
                  cond="RealMAN 测试集 5 个室内场景（办公室 2 个、教室、客厅、大堂），真实背景噪声；单人实录拼接成换人、叠加成抢话，共 600 条。",
                  lim="说话人为音箱放音；经典方法，未测神经网络在不同麦数下的差别。"))
    S.append(card("E4", "our", "bad", "我们测 LOCATA 公开实录：这个房间里 2 麦与 5 麦接近",
                  "数据：LOCATA 挑战赛开发集，DICIT 阵列（与 11 月评测同一测试集）",
                  "", "结果文件：code/ssl_baseline/out/locata_sub_*.json",
                  f"2 麦间距 8 cm 时 <b>{lo2[1]:.0f}%</b>，与 5 麦 <b>{lo5:.0f}%</b> 接近；但间距放到 16 cm 只有 {lo2[2]:.0f}%。多麦的优势大小随房间变化。",
                  img("c_lo_mics.png", "我们的评测：0.5 s 判决，经典方法不训练；灰色为 2 麦", "62%"),
                  cond="LOCATA 是声源定位与跟踪挑战赛（IEEE-AASP）公开的真实录音，全部录于柏林洪堡大学同一间实验室（7.1 × 9.8 × 3 m，混响时间 0.55 s，见 IPDnet 论文 A 节）；"
                       "我们用其中 39 条录音，实录单声源 80、实录多声源 55、叠加换人 / 抢话各 158 条。"
                       "DICIT 阵列水平方向是嵌套线阵（0、±4、±8、±16、±32、±64、±96 cm），等间距 4 cm 的只有中间 5 麦，所以取 5 麦；取 6 麦只能不等间距，未做。",
                  lim="只有一个房间，样本相关性强（单声源 80 条的 95% 置信区间约 ±10 个点）；结论 1 以 RealMAN（5 个房间）为主要依据。"))

    # ---- 结论 2 ----
    S.append(head(2, "倾向线阵：精度上与环形各有胜负，线阵更容易沿边框排开，竞品与专利多用线阵", 2,
                  [("10.2° vs 15.4°", "两人同时说：线阵 vs 环形，同孔径 4 麦（E5）", "ok"),
                   ("2.6° vs 2.1°", "一人说话：线阵 vs 环形，环形略好（E5）", "mid"),
                   ("4.7% vs 3.5%", "IPDnet 6 麦漏检率：线阵 vs 环形（E6）", "bad")],
                  "原型按 6 麦横向线阵沿边框排开、摄像头居中；装上边框时用人脸高度补偿仰角。",
                  "屏幕只能在摄像头模组周围开孔，或我们的仿真 / 实录显示环形在两人同时说时不差于线阵。"))
    S.append(card("E5", "ls", "ok", "Liu 等 表 IV、表 VIII：同为 4 麦、孔径 8 cm，线阵 vs 环形",
                  "S. Liu, L. Feng 等 <i>Deep Learning Based Stage-wise Two-dimensional Speaker Localization with Large Ad-hoc Microphone Arrays</i>. arXiv 2210.10265v2（2024）",
                  URL["liu"], "第 7 页 · 表 IV + 左栏；第 8 页 · 表 VIII、表 IX + 左栏",
                  "一人说话：线阵 2.6° vs 环形 2.1°，环形略好 0.5°；两人同时说：线阵 <b>10.2°</b> vs 环形 <b>15.4°</b>，线阵好约 5°（三种信噪比结论相同）。",
                  img("t_liu_t4.png", "原文表 IV：单声源（红框：本文方法 CNN-ULD）", "49%") + img("t_liu_t8.png", "原文表 VIII：两个声源", "49%")
                  + img("q_liu_t4.png", "表 IV 正文", "49%") + img("q_liu_t8.png", "表 VIII 正文", "49%"),
                  zh="表 IV：无论用环形阵还是线阵，各方法的平均误差都相当接近。表 VIII：最后，用环形阵的测向方法比用线阵的差。",
                  cond="仿真；每个节点 4 麦，线阵与环形孔径同为 8 cm。",
                  lim="这是我们检索到的唯一一篇同孔径对比线阵与环形的论文，且只有仿真；它的实录实验只用了线阵。",
                  extra='<div class="figs" style="margin-top:5px">' + img("q_liu_t9.png", "同页表 IX 正文：多节点二维定位时线阵反而更差", "52%")
                        + '<div style="width:46%"><div class="zh" style="margin-top:0"><span class="k">译文</span>虽然如表 VIII 所示线阵测向更准，但用线阵的二维定位系统明显比用环形阵的差，主要原因是线阵引入的“鬼影说话人”太多。</div>'
                          '<div class="zh"><span class="k" style="background:#134074">我们的读法</span>鬼影来自线阵的前后镜像，在多个分散阵列交叉定位时才出现；会议中屏贴墙安装、只看前方 180°，只要方位，不受这一点影响【判断】。</div></div></div>'))
    S.append(card("E6", "ls", "bad", "IPDnet 表 III（同 E2 的表）：环形漏检更低，线阵误差更小",
                  "IPDnet，arXiv 2405.07021", URL["ipdnet"], "arXiv 版第 10 页 · 表 III（见 E2 截图红框行）",
                  "4 麦 线阵 / 环形：漏检 5.4% / <b>4.7%</b>，平均误差 <b>1.4°</b> / 1.8°；6 麦：漏检 4.7% / <b>3.5%</b>，平均误差 <b>1.2°</b> / 1.6°。环形孔径更小却漏检更低，“线阵一定更准”不成立。",
                  cond="仿真两人运动；孔径不同：线阵 4 麦 12 cm、6 麦 20 cm，环形直径 8 cm（E2 图 4）。",
                  lim="孔径不同，不能单独归因于形状；结论只能是“各有胜负”。"))
    comp_rows = [
        ("Yealink 专利 CN112363112A", "“所述若干组麦克风组合均为均匀分布的线性阵列……每个麦克风之间的间距均相同”；应用场景“在视频会议中给出主讲人的定位角度”", "✔ 线阵（原文写明）", URL["yealink"]),
        ("视源专利 WO2023066213A1", "会议大屏 8 麦非均匀线阵：中心一对相隔 30 mm、留给摄像头；向两侧 25、35、90 mm；总孔径 330 mm", "✔ 线阵（原文第 [0035] 段、图 2 写明）", URL["cvte"]),
        ("Logitech Rally Bar 规格书", "“Six omnidirectional digital MEMS microphones forming five adaptive acoustic broadside beams”（截图见下）", "◐ 线阵【判断】：broadside（侧射）是线阵术语", URL["logi"]),
        ("华为 IdeaHub S3 规格书", "24 麦；官方渲染图上边框一排孔，在摄像头处断开", "◐ 线阵【判断】：看图", URL["s3"]),
        ("思必驰（mentor《SSL 声源定位技术洞察》第 14 页转述）", "“思必驰宣称：线阵约 ±5°、六麦环形约 ±10°”", "◐ 线阵更准（厂商宣称，麦数与测试条件未公开）", ""),
        ("讯飞 双麦芯片规格书 / 机器人方案", "双麦芯片：声源定位精度 ±10°（官方规格书）；机器人方案：线性 2 麦到环形 6 麦都有（报告转载）", "— 两种形状都有，没有同条件对比", URL["iflytek"]),
        ("Newline TC65A（鸿合）媒体稿", "“全新升级8通道线性麦克风阵列，还可支持12米超远距离拾音”（快科技，2022-04）", "✔ 线阵（原文写明；媒体刊发的厂商稿，C 级）", URL["newline"]),
        ("小米音视频会议扬声器（视频条）拆解", "包装参数“麦克风阵列：主机线阵6麦、扩展麦环阵3麦”；拆解：摄像头旁指示灯 / 麦克风小板背面 6 颗 MEMS（我爱音频网，2025-05）", "✔ 线阵（原文写明；拆解，C 级）", URL["xiaomi"]),
        ("海信 MR6 系列经销商推广文", "MR6E “8 阵列环形麦克风”、最远 14 m（中华网，2026-07；只见检索摘要，网页云端打不开）", "✖ 环形（经销商推广文，C 级）", URL["hisense"]),
        ("Surface Hub 3 规格页", "“Full band 8-element MEMS microphone array … up to 3.5 meters away”（85 英寸）", "— 未写形状，不计入", URL["hub3"]),
    ]
    tr = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td><td>{f'<a href={chr(39)}{u}{chr(39)}>链接</a>' if u else '内部资料'}</td></tr>" for a, b, c, u in comp_rows)
    S.append(card("E7", "comp", "ok", "竞品与专利：原文怎么写阵列形状",
                  "官方规格书、专利全文（Google Patents）、mentor 调研 PPT、媒体稿 / 推广文（C 级）", "", "逐条见表中链接",
                  "原文写明线阵的 2 份专利 + 2 篇媒体稿 / 拆解（Newline TC65A“8 通道线性”、小米音视频会议扬声器“主机线阵 6 麦”，C 级），看术语 / 渲染图判断为线阵的 2 款；写明环形的带屏产品只有 1 篇经销商推广文（海信 MR6 系列“8 阵列环形”，C 级）；唯一给出“线阵 vs 环形”精度的是思必驰的宣称（±5° vs ±10°），条件未公开。中屏量产机的孔位都未公开。",
                  f'<table class="ct"><colgroup><col style="width:21%"><col style="width:47%"><col style="width:24%"><col style="width:8%"></colgroup><tr><th>来源</th><th>原文（摘录）</th><th>形状</th><th>出处</th></tr>{tr}</table>'
                  + img("q_logi.png", "Logitech Rally Bar 规格书第 3 页原文", "52%"),
                  lim="这是“别人怎么做”，不是精度证据。",
                  extra='<div class="zh"><span class="k" style="background:#134074">我们的读法</span>线阵可沿边框排开，孔径能做到十几到三十几厘米（视源专利 330 mm）；环形要绕在摄像头模组周围，孔径受模组大小限制【判断】。</div>'))

    # ---- 结论 3 ----
    S.append(head(3, f"测向用神经网络：公开实录上比经典方法高 {mv[2]-mv[1]:.0f}–{mv[3]-mv[0]:.0f} 个点", 2,
                  [(f"{mv[2]:.0f}–{mv[3]:.0f}% vs {mv[0]:.0f}–{mv[1]:.0f}%", "我们测 RealMAN：小网络 vs 经典方法（E8）", "ok"),
                   ("1/38", "IPDnet2-Tiny 计算量为 SRP-DNN 的 1/38，漏检相当（E9）", "ok"),
                   ("13–29%", "官方预训练模型直接用在贴墙会议室仿真（E10）", "bad")],
                  "原型用我们的小网络（0.28 M 参数），GEVD-MUSIC / SRP-PHAT 作基线和兜底；IPDnet2-Tiny 按 6 麦线阵会议室数据重训后同条件对比，不低于小网络才替换。",
                  "真人实录（非音箱放音）上网络不再领先经典方法，或重训后的 IPDnet2-Tiny 更好。"))
    S.append(card("E8", "our", "ok", "我们的小网络 vs 经典方法：RealMAN 实录 6 麦",
                  "数据：RealMAN（NeurIPS 2024 数据集）", URL["realman"],
                  "结果文件：code/ssl_baseline/out/realman_eval.json、realman_eval_ft.json",
                  f"小网络只用仿真训练就有 <b>{mv[2]:.0f}%</b>，比最好的经典方法 GEVD-MUSIC（{mv[1]:.0f}%）高 {mv[2]-mv[1]:.0f} 个点；用 RealMAN 验证集 3 个场景微调后 <b>{mv[3]:.0f}%</b>。",
                  img("c_method.png", "我们的评测", "46%") + img("q_realman.png", "RealMAN 论文第 1 页摘要：录制与标注方式", "52%"),
                  zh="（右图）用一个扬声器播放源语音……说话人位置由全向鱼眼相机自动检测扬声器来标注。",
                  cond="同一排 6 麦、间距 3 cm；600 条换人 / 抢话；0.5 s 判决；微调场景与测试场景不重叠。",
                  lim="说话人是音箱放音，不是真人；只有一个数据集。"))
    S.append(card("E9", "lr", "ok", "IPDnet2 表 1：RealMAN 实录上的网络对比与计算量",
                  "Y. Wang, B. Yang, X. Li. <i>IPDnet2: An Efficient and Improved Inter-Channel Phase Difference Estimation Network for Sound Source Localization</i>. arXiv 2509.21900（2025）",
                  URL["ipdnet2"], "第 4 页 · 表 1 + 3.3 节正文；第 3 页 · 3.1 节",
                  "5° 内漏检率：基于 SRP-PHAT 谱的网络 IcoDOA <b>44.6%</b>，直接用麦克风信号的网络 10.5–18.6%。IPDnet2-Tiny 计算量 <b>0.2 G/s</b>、0.5 M 参数，漏检 17.4%，与 SRP-DNN（7.7 G/s，18.6%）相当，计算量是它的 1/38、是 IPDnet（54.4 G/s）的 1/270。",
                  img("t_ipd2_t1.png", "原文表 1（红框：SRP-DNN、IPDnet、IPDnet2-Tiny）", "49%") + img("q_ipd2_res.png", "3.3 节正文", "49%")
                  + img("q_ipd2_data.png", "3.1 节：数据与阵列", "60%"),
                  zh="除 IcoDOA 外，所有方法都直接用原始麦克风信号，效果都明显好于依赖带噪 SRP-PHAT 谱的 IcoDOA。…… IPDnet2-Small 定位性能与 IPDnet 相当，而计算量不到其 2%。（3.1 节）使用第 0、1、3、5、7 通道，构成半径 3 cm 的 4 元环形阵加中心麦；多声源信号由 RealMAN 中两段单声源信号混合生成。",
                  cond="RealMAN 实录，两人混合；5 麦环形（半径 3 cm）。",
                  lim="表中没有纯经典方法（如 SRP-PHAT、MUSIC）一行，“网络比经典好”主要靠 E8。"))
    S.append(card("E10", "sim", "bad", "官方预训练 IPDnet2-Small 直接用在我们的贴墙会议室仿真上",
                  "我们的仿真；模型来自 IPDnet2 官方发布", URL["ipdnet2"],
                  "结果文件：code/ssl_baseline/out/meeting_ipdnet2_rot0_summary.json、meeting_ipdnet2_rot45_summary.json",
                  "两种安装角下误差 ≤ 10° 的比例平均只有 <b>13–29%</b>，同条件 SRP-PHAT 40–52%：换安装方式（贴墙）后必须用我们的阵列和场景重训。",
                  cond="官方 RealMAN 训练的模型，阵列按其几何（半径 3 cm 圆周 4 麦 + 中心）；0.5 s 判决，RT60 0.3 / 0.6 s。",
                  lim="IPDnet2-Tiny 在我们的 6 麦线阵上还没有结果（需训练）。"))
    return "".join(S)


CSS = """
@page{size:A4;margin:11mm 11mm 12mm}
body{margin:0;font-family:"Microsoft YaHei","Noto Sans CJK SC",sans-serif;color:#14202e;font-size:10.5pt;line-height:1.5}
a{color:#1d5fa8;word-break:break-all}
h1,h2,h3{margin:0;font-weight:700}
.cover{break-after:page}
.cover .t1{font-size:24pt;color:#134074}
.cover .t2{font-size:11pt;color:#5a6675;margin:2px 0 10px}
table{border-collapse:collapse;width:100%}
.sum th,.ct th{background:#134074;color:#fff;font-weight:700;padding:5px 7px;text-align:left;font-size:9.5pt}
.sum td,.ct td,.gl td{padding:5px 7px;vertical-align:top;font-size:9.5pt}
.sum tr:nth-child(even) td,.ct tr:nth-child(even) td,.gl tr:nth-child(odd) td{background:#eaf2f8}
.gl td:first-child{font-weight:700;color:#134074}
.cok{color:#1f7a6e;font-weight:700}.cbad{color:#b23a3a;font-weight:700}
.ev{font-size:8.5pt;color:#5a6675}
.box2{display:flex;gap:10px;margin-top:12px}
.bx{flex:1;border:1px solid #cfd8e2;border-radius:6px;padding:7px 10px;font-size:9.3pt;display:flex;flex-direction:column;gap:5px}
.bh{font-weight:700;color:#134074;font-size:10.5pt}
.hl{background:#ffe45c;padding:0 4px}
.rb{border:2px solid #d62828;border-radius:4px;padding:0 4px}
.tag{color:#fff;border-radius:4px;padding:1px 7px;font-size:8.5pt;white-space:nowrap;font-weight:400}
.keep{break-inside:avoid}
.sec{margin:14px 0 8px;border-left:6px solid #134074;padding:4px 0 6px 10px}
.sh{display:flex;gap:8px;align-items:center}
.cn{font-weight:700;color:#134074;font-size:11pt}
.lv{color:#fff;border-radius:5px;padding:1px 9px;font-weight:700;font-size:9.5pt}
.lv.s{font-size:8.5pt;white-space:nowrap}
.claim{font-size:17pt;line-height:1.3;margin:2px 0 7px}
.tiles{display:flex;gap:8px;margin:0 0 6px}
.tile{flex:1;border:1px solid #d9dee5;border-top:4px solid;border-radius:5px;padding:4px 8px 5px}
.big{font-size:17pt;font-weight:700;line-height:1.2;white-space:nowrap}
.small{font-size:8.6pt;color:#4a5866;line-height:1.35}
.plan{font-size:9.6pt;margin:3px 0 0}
.card{border:1px solid #cfd8e2;border-left:5px solid;border-radius:6px;padding:7px 10px 6px;margin:0 0 9px;break-inside:avoid}
.ch{display:flex;gap:7px;align-items:center;font-size:11pt}
.tt{flex:1;font-size:11pt}
.st{border-radius:10px;padding:1px 9px;font-size:9pt;font-weight:700;white-space:nowrap}
.no{background:#14202e;color:#fff;border-radius:4px;padding:0 6px;font-size:9pt}
.point{border-left:3px solid;border-radius:3px;padding:4px 8px;margin:5px 0 4px;font-size:10.2pt}
.cite{font-size:8.8pt;color:#4a5866;margin:2px 0 5px}
.loc{background:#eaf2f8;border-radius:4px;padding:0 6px;color:#134074;font-weight:700}
.figs{display:flex;flex-wrap:wrap;gap:6px 2%;align-items:flex-start}
figure{margin:0}
figure img{width:100%;border:1px solid #d9dee5;display:block}
figcaption{font-size:8.3pt;color:#5a6675;margin:1px 0 0}
.zh,.cond,.lim{font-size:9.6pt;margin:4px 0 0}
.k{display:inline-block;background:#134074;color:#fff;border-radius:3px;padding:0 5px;margin-right:6px;font-size:8.5pt;font-weight:400}
.zh .k{background:#7a8794}.cond .k{background:#5a6675}.lim .k{background:#b23a3a}
.lim{color:#6d2323}
"""


def main():
    os.makedirs(EV, exist_ok=True)
    body = build()
    doc = (f"<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'><title>会议中屏：结论与原文证据</title>"
           f"<style>{CSS}</style></head><body>{body}</body></html>")
    tmp = os.path.join(ROOT, "_build", "web", "_print_evidence.html")
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(doc)
    js = ("const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage();"
          "await p.goto('file://'+process.argv[1],{waitUntil:'networkidle'});"
          "await p.pdf({path:process.argv[2],printBackground:true,preferCSSPageSize:true,outline:true,tagged:true,displayHeaderFooter:true,"
          "headerTemplate:'<span></span>',footerTemplate:'<div style=\"font-size:8px;color:#888;width:100%;text-align:center\"><span class=pageNumber></span> / <span class=totalPages></span></div>'});"
          "await b.close();})();")
    subprocess.run(["node", "-e", js, tmp, OUT], check=True)
    os.remove(tmp)
    for old in ("c_our_mics.png",):
        if os.path.exists(os.path.join(EV, old)):
            os.remove(os.path.join(EV, old))
    print("pdf:", OUT)


if __name__ == "__main__":
    main()
