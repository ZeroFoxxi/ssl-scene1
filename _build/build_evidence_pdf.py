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
    "hub3": "https://learn.microsoft.com/en-us/surface-hub/surface-hub-3-techspecs",
    "yealink": "https://patents.google.com/patent/CN112363112A/zh",
    "cvte": "https://patents.google.com/patent/WO2023066213A1/zh",
    "s3": "https://download.discomp.cz//Huawei/Datasheets/Huawei%20Ideahub%20S3%20Datasheet.pdf",
    "hisense": "https://m.tech.china.com/articles/20260717/202607171920052.html",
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
def fig_our_mics():
    rm = [("2 麦\n12 cm", "realman_sub_2mic_12cm.json"), ("3 麦\n12 cm", "realman_sub_3mic_12cm.json"),
          ("5 麦\n12 cm", "realman_sub_5mic_12cm.json"), ("6 麦\n15 cm", "realman_sub_6mic_15cm.json")]
    lo = [("2 麦\n16 cm", "locata_sub_2mic_16cm.json"), ("2 麦\n8 cm", "locata_sub_2mic_8cm.json"),
          ("2 麦\n4 cm", "locata_sub_2mic_4cm.json"), ("5 麦\n16 cm", "locata_sub_5mic.json")]
    fig, (a, b) = plt.subplots(1, 2, figsize=(11, 3.4), gridspec_kw={"wspace": 0.25})
    for ax, rows, title, sub in [
        (a, rm, "RealMAN 实录（5 个房间 · 600 条）", "同一排麦按通道取子集，间距 3 cm"),
        (b, lo, "LOCATA 实录（1 个房间 · 451 条）", "DICIT 阵列中间 5 麦按通道取子集，间距 4 cm"),
    ]:
        g = [acc(f) for _, f in rows]
        s = [acc(f, "SRP-PHAT") for _, f in rows]
        x = range(len(rows))
        r1 = ax.bar([i - 0.19 for i in x], g, 0.36, color=[NAVY if "2 麦" not in n else GREY for n, _ in rows], label="GEVD-MUSIC")
        r2 = ax.bar([i + 0.19 for i in x], s, 0.36, color="none", edgecolor=[NAVY if "2 麦" not in n else "#8795a3" for n, _ in rows],
                    hatch="///", linewidth=1.2, label="SRP-PHAT")
        label_bars(ax, r1, g, size=10.5)
        label_bars(ax, r2, s, size=9.5)
        ax.set_xticks(list(x), [n for n, _ in rows])
        ax.set_ylim(0, 92)
        ax.set_yticks([])
        ax.spines["left"].set_visible(False)
        ax.set_title(title)
        ax.set_xlabel(sub, fontsize=9.5, color="#5a6675")
    from matplotlib.patches import Patch
    a.legend(handles=[Patch(color=NAVY, label="GEVD-MUSIC"), Patch(facecolor="none", edgecolor=NAVY, hatch="///", label="SRP-PHAT")],
             frameon=False, loc="upper left", fontsize=9.5, ncol=2)
    return save(fig, "c_our_mics.png")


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
TAG = {"lr": ("论文 · 真实录音", "#1f7a6e"), "ls": ("论文 · 仿真", "#2f6db5"), "our": ("我们测 · 公开实录", "#6a3fa0"),
       "comp": ("竞品 / 专利", ORANGE), "neg": ("反例 / 局限", RED)}


def img(name, cap, w="100%"):
    return (f'<figure style="width:{w}"><img src="file://{os.path.join(EV, name)}">'
            f'<figcaption>{cap}</figcaption></figure>')


KEEP = [False]


def card(no, tag, title, cite, url, loc, figs, zh=None, what=None, cond=None, lim=None, extra=""):
    t, col = TAG[tag]
    parts = [f'<div class="card" style="border-left-color:{col}"><div class="ch"><span class="no">{no}</span>'
             f'<span class="tag" style="background:{col}">{t}</span><b>{title}</b></div>',
             f'<div class="cite">{cite}　<span class="loc">{loc}</span>' + (f'<br><a href="{url}">{url}</a>' if url else "") + '</div>']
    if figs:
        parts.append(f'<div class="figs">{figs}</div>')
    if zh:
        parts.append(f'<div class="zh"><span class="k">译文</span>{zh}</div>')
    if what:
        parts.append(f'<div class="what"><span class="k">说明什么</span>{what}</div>')
    if cond:
        parts.append(f'<div class="cond"><span class="k">条件</span>{cond}</div>')
    if lim:
        parts.append(f'<div class="lim"><span class="k">局限</span>{lim}</div>')
    parts.append(extra + "</div>")
    if KEEP[0]:
        KEEP[0] = False
        parts.append("</div>")
    return "".join(parts)


def head(no, claim, level, chain):
    lab, col = {3: ("证据强", "#1f7a6e"), 2: ("证据中等", "#c98a00"), 1: ("证据弱", RED)}[level]
    chips = "".join(f'<span class="chip {c}">{html.escape(t)}</span>' for c, t in chain)
    KEEP[0] = True
    return (f'<div class="keep"><div class="sec"><div class="sh"><span class="cn">结论 {no}</span><span class="lv" style="background:{col}">{lab}</span></div>'
            f'<div class="claim">{claim}</div><div class="chain">{chips}</div></div>')


# ---------------- 内容 ----------------
def build():
    f_mics = fig_our_mics()
    fig_liu()
    _, mv = fig_method()
    mv = [round(v) for v in mv]
    rm2 = [acc(f"realman_sub_2mic_{d}.json") for d in ("3cm", "6cm", "12cm", "15cm")]
    rm6 = acc("realman_sub_6mic_15cm.json")
    lo5 = acc("locata_sub_5mic.json")
    lo2 = [acc(f"locata_sub_2mic_{d}.json") for d in ("4cm", "8cm", "16cm")]
    S = []

    # ---- 封面 / 总览 ----
    S.append(f"""
<div class="cover">
 <div class="t1">会议中屏：结论与原文证据</div>
 <div class="t2">样张 · 3 条结论 · 2026-12-14</div>
 <table class="sum"><colgroup><col style="width:13%"><col style="width:8%"><col style="width:45%"><col style="width:34%"></colgroup><tr><th>结论</th><th>强度</th><th>支持</th><th>反面 / 局限</th></tr>
 <tr><td><b>1 用 6 麦</b></td><td><span class="lv s" style="background:#1f7a6e">强</span></td>
     <td>论文实录 4 → 8 麦，5° 漏检 37% → 25%；我们测 RealMAN 实录，6 麦 {rm6:.0f}% vs 2 麦 {min(rm2):.0f}–{max(rm2):.0f}%</td>
     <td>LOCATA 一个房间里 2 麦（8 cm）{lo2[1]:.0f}% 与 5 麦 {lo5:.0f}% 接近；10° 口径下论文 4 / 8 麦差别小</td></tr>
 <tr><td><b>2 倾向线阵</b></td><td><span class="lv s" style="background:#c98a00">中等</span></td>
     <td>同孔径 4 麦：两人同时说时线阵误差 10.2° vs 环形 15.4°；2 份会议专利写明线阵</td>
     <td>一人说话时环形略好（2.1° vs 2.6°）；IPDnet 仿真里环形漏检更低；中屏量产机孔位未公开</td></tr>
 <tr><td><b>3 测向用神经网络</b></td><td><span class="lv s" style="background:#c98a00">中等</span></td>
     <td>我们测 RealMAN 实录：小网络 {mv[2]:.0f}–{mv[3]:.0f}% vs 经典 {mv[0]:.0f}–{mv[1]:.0f}%；论文实录：直接用麦克风信号的网络漏检 10.5–18.6% vs 基于 SRP-PHAT 谱的网络 44.6%</td>
     <td>RealMAN 用音箱放音；IPDnet2 官方预训练模型在我们的贴墙仿真上平均只有 13–29%，需重训</td></tr>
 </table>
 <div class="legend"><b>怎么读</b>
   <span class="tag" style="background:#1f7a6e">论文 · 真实录音</span><span class="tag" style="background:#2f6db5">论文 · 仿真</span>
   <span class="tag" style="background:#6a3fa0">我们测 · 公开实录</span><span class="tag" style="background:{ORANGE}">竞品 / 专利</span>
   <span class="tag" style="background:{RED}">反例 / 局限</span>
   <span class="nw"><span class="hl">黄色</span> 原文关键句</span><span class="nw"><span class="rb">红框</span> 原文表格关键行</span><span class="nw">每张卡给出处页码与链接（可点击）</span></div>
</div>""")

    # ---- 结论 1 ----
    S.append(head(1, "用 6 麦：真实录音上麦越多越准，2 麦在多数房间明显不够", 3,
                  [("ok", "E1 论文实录：4 → 8 麦漏检 37% → 25%"), ("ok", "E2 论文仿真：2 → 4 → 6 麦逐级降"),
                   ("ok", f"E3 我们测 RealMAN：6 麦 {rm6:.0f}% vs 2 麦 ≤ {max(rm2):.0f}%"), ("bad", "E3 反例 LOCATA：2 麦 8 cm 与 5 麦接近")]))
    S.append(card("E1", "lr", "IPDnet 表 V：LOCATA 真实录音，4 / 8 / 12 麦",
                  "Y. Wang, B. Yang, X. Li. <i>IPDnet: A Universal Direct-Path IPD Estimation Network for Sound Source Localization</i>. IEEE/ACM TASLP 2024",
                  URL["ipdnet"], "arXiv 版第 12 页 · 表 V + 左栏正文",
                  img("t_ipd_t5.png", "原文表 V（红框：5° 容限下的漏检率 MDR）", "49%") + img("q_ipd_t5.png", "原文正文（黄色为关键句）", "49%"),
                  zh="可以看到，随着麦克风数量增加，各项指标逐步改善，在误差容限为 5° 时尤其明显，说明麦克风越多，直达声相位差（DP-IPD）估计越准。",
                  what="同一个模型、同一批真实录音，只换麦数：5° 内漏检率 4 麦 <b>37.1%</b> → 8 麦 <b>25.1%</b> → 12 麦 <b>23.1%</b>；8 → 12 麦几乎不再提升。",
                  cond="LOCATA Benchmark2（机器人头上的 12 麦阵列）真实录音，6 个任务平均，含运动声源、最多 2 人；模型用仿真数据训练。",
                  lim="10° 口径下三者差别很小（4.7% / 5.5% / 5.1%）；8、12 麦子阵是立体阵并同时估仰角，不完全是“同平面只加麦”。"))
    S.append(card("E2", "ls", "IPDnet 表 III：仿真，2 / 4 / 6 麦线阵与环形",
                  "同上", URL["ipdnet"], "arXiv 版第 10 页 · 表 III；第 7 页 · 图 4（阵列几何）",
                  img("t_ipd_t3.png", "原文表 III（红框：在线、固定阵列的 IPDnet，本文方法）", "100%")
                  + img("f_ipd_fig4.png", "原文图 4：线阵间距 4 cm；环形半径 4 cm", "30%"),
                  what="10° 内漏检率：2 麦 <b>8.3%</b> → 4 麦线阵 <b>5.4%</b> → 6 麦线阵 <b>4.7%</b>；环形 4 麦 4.7% → 6 麦 3.5%。麦数增加，漏检逐级下降。",
                  cond="仿真，每段两个说话人、运动、重叠率 0–1。",
                  lim="仿真；4 → 6 麦只降 0.7–1.2 个点，主要收益在 2 → 4 麦。"))
    S.append(card("E3", "our", "我们在 RealMAN、LOCATA 两套公开实录上按通道取子阵",
                  "数据：B. Yang 等 <i>RealMAN</i>（NeurIPS 2024 数据集）；LOCATA 挑战赛开发集（DICIT 阵列）",
                  URL["realman"], "结果文件：code/ssl_baseline/out/realman_sub_*.json、locata_sub_*.json",
                  img("c_our_mics.png", "我们的评测：误差 ≤ 10° 的比例，0.5 s 判决，经典方法不训练；灰色为 2 麦", "100%"),
                  what=f"RealMAN：同样 12 cm 孔径，2 → 3 → 5 麦为 {acc('realman_sub_2mic_12cm.json'):.0f} → {acc('realman_sub_3mic_12cm.json'):.0f} → {acc('realman_sub_5mic_12cm.json'):.0f}%，6 麦 {rm6:.0f}%；各种间距的 2 麦只有 {min(rm2):.0f}–{max(rm2):.0f}%。",
                  cond="RealMAN 测试集 5 个室内场景，把单人实录拼接成“换人”或叠加成“抢话”，共 600 条；LOCATA 为实录单声源 80、实录多声源 55、叠加 316 条。",
                  extra=f'<div class="lim"><span class="k" style="background:{RED}">反例</span>LOCATA 这一个房间里，2 麦（8 cm）{lo2[1]:.0f}% 与 5 麦 {lo5:.0f}% 接近；2 麦间距放到 16 cm 只有 {lo2[2]:.0f}%。'
                        '多麦的优势大小随房间变化；RealMAN 有 5 个房间、样本更多，作主要依据。</div>'))

    # ---- 结论 2 ----
    S.append(head(2, "倾向线阵：精度上与环形各有胜负，线阵更容易沿边框排开，竞品与专利多用线阵", 2,
                  [("ok", "E5 论文仿真：两人时线阵更准"), ("mid", "E5 一人时两者相当"), ("bad", "E6 IPDnet 仿真：环形漏检更低"),
                   ("ok", "E7 2 份会议专利写明线阵")]))
    S.append(card("E5", "ls", "Liu 等 表 IV、表 VIII：同为 4 麦、孔径 8 cm，线阵 vs 环形",
                  "S. Liu, L. Feng 等 <i>Deep Learning Based Stage-wise Two-dimensional Speaker Localization with Large Ad-hoc Microphone Arrays</i>. arXiv 2210.10265v2（2024）",
                  URL["liu"], "第 7 页 · 表 IV + 左栏；第 8 页 · 表 VIII、表 IX + 左栏",
                  img("t_liu_t4.png", "原文表 IV：单声源（红框：本文方法 CNN-ULD）", "49%") + img("t_liu_t8.png", "原文表 VIII：两个声源", "49%")
                  + img("q_liu_t4.png", "表 IV 正文", "49%") + img("q_liu_t8.png", "表 VIII 正文", "49%"),
                  zh="表 IV：无论用环形阵还是线阵，各方法的平均误差都相当接近。表 VIII：最后，用环形阵的测向方法比用线阵的差。",
                  what="一人说话：线阵 2.6° vs 环形 2.1°，差 0.5°；两人同时说：线阵 <b>10.2°</b> vs 环形 <b>15.4°</b>，线阵好约 5°（三种信噪比结论相同）。",
                  cond="仿真；每个节点 4 麦，线阵与环形孔径同为 8 cm。",
                  lim="这是我们检索到的唯一一篇同孔径对比线阵与环形的论文，且只有仿真；它的实录实验只用了线阵。",
                  extra='<div class="figs" style="margin-top:5px">' + img("c_liu.png", "按原文数字作图（20 dB 列）", "40%")
                        + img("q_liu_t9.png", "同页表 IX 正文：多节点二维定位时线阵反而更差", "58%") + '</div>'
                        + '<div class="zh"><span class="k">译文</span>虽然如表 VIII 所示线阵测向更准，但用线阵的二维定位系统明显比用环形阵的差，主要原因是线阵引入的“鬼影说话人”太多。</div>'
                          '<div class="what"><span class="k">我们的读法</span>鬼影来自线阵的前后镜像，在多个分散阵列交叉定位时才出现；会议中屏贴墙安装、只看前方 180°，只要方位，不受这一点影响【判断】。</div>'))
    S.append(card("E6", "neg", "IPDnet 表 III（同一表）：环形漏检更低，线阵误差更小",
                  "IPDnet，arXiv 2405.07021", URL["ipdnet"], "arXiv 版第 10 页 · 表 III（见 E2 截图红框行）", "",
                  what="在线固定阵列 IPDnet：4 麦 线阵 / 环形 漏检 5.4% / <b>4.7%</b>，平均误差 <b>1.4°</b> / 1.8°；6 麦 漏检 4.7% / <b>3.5%</b>，平均误差 <b>1.2°</b> / 1.6°。",
                  cond="仿真两人运动；孔径不同：线阵 4 麦 12 cm、6 麦 20 cm，环形直径 8 cm（图 4）。",
                  lim="环形孔径更小却漏检更低，说明“线阵一定更准”不成立；形状不是决定因素，结论只能是“各有胜负”。"))
    comp_rows = [
        ("Yealink 专利 CN112363112A", "“所述若干组麦克风组合均为均匀分布的线性阵列……每个麦克风之间的间距均相同”；应用场景“在视频会议中给出主讲人的定位角度”", "线阵（原文写明）", URL["yealink"]),
        ("视源专利 WO2023066213A1", "会议大屏 8 麦非均匀线阵：中心一对相隔 30 mm、留给摄像头；向两侧 25、35、90 mm；总孔径 330 mm", "线阵（原文写明）【待确认】", URL["cvte"]),
        ("Logitech Rally Bar 规格书", "“Six omnidirectional digital MEMS microphones forming five adaptive acoustic broadside beams”（截图见下）", "线阵【判断】：broadside（侧射）是线阵术语", URL["logi"]),
        ("华为 IdeaHub S3 规格书", "24 麦；官方渲染图上边框一排孔，在摄像头处断开", "线阵【判断】：看图", URL["s3"]),
        ("Surface Hub 3 规格页", "“Full band 8-element MEMS microphone array … up to 3.5 meters away”（85 英寸）", "未写形状，不计入", URL["hub3"]),
        ("海信 MR6C 经销商文", "推广文称 8 麦环形", "环形【待确认】：非官方", URL["hisense"]),
    ]
    tr = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td><td><a href='{u}'>链接</a></td></tr>" for a, b, c, u in comp_rows)
    S.append(card("E7", "comp", "竞品与专利：原文怎么写阵列形状",
                  "官方规格书、专利全文（Google Patents）、经销商文", "", "逐条见表中链接",
                  f'<table class="ct"><colgroup><col style="width:21%"><col style="width:47%"><col style="width:24%"><col style="width:8%"></colgroup><tr><th>来源</th><th>原文（摘录）</th><th>形状</th><th>出处</th></tr>{tr}</table>'
                  + img("q_logi.png", "Logitech Rally Bar 规格书第 3 页原文", "52%"),
                  what="原文写明线阵的 2 份（都是会议设备专利），看图 / 术语判断为线阵的 2 款，环形 1 款（非官方来源）。中屏量产机的孔位都未公开。",
                  lim="这是“别人怎么做”，不是精度证据。",
                  extra='<div class="what"><span class="k">我们的读法</span>线阵可沿边框排开，孔径能做到十几到三十几厘米（视源专利 330 mm）；环形要绕在摄像头模组周围，孔径受模组大小限制【判断】。</div>'))

    # ---- 结论 3 ----
    S.append(head(3, f"测向用神经网络：公开实录上比经典方法高 {mv[2]-mv[1]:.0f}–{mv[3]-mv[0]:.0f} 个点", 2,
                  [("ok", f"E8 我们测 RealMAN：{mv[2]:.0f}–{mv[3]:.0f}% vs {mv[0]:.0f}–{mv[1]:.0f}%"), ("ok", "E9 论文实录：原始信号网络 ≫ SRP-PHAT 谱网络"),
                   ("ok", "E9 Tiny 0.2 G/s 与 SRP-DNN 相当"), ("bad", "E10 预训练模型换阵列需重训")]))
    S.append(card("E8", "our", "我们的小网络 vs 经典方法：RealMAN 实录 6 麦",
                  "数据：RealMAN（NeurIPS 2024 数据集）", URL["realman"],
                  "结果文件：code/ssl_baseline/out/realman_eval.json、realman_eval_ft.json",
                  img("c_method.png", "我们的评测", "46%") + img("q_realman.png", "RealMAN 论文第 1 页摘要：录制与标注方式", "52%"),
                  zh="用一个扬声器播放源语音……说话人位置由全向鱼眼相机自动检测扬声器来标注。",
                  what=f"小网络只用仿真训练就有 <b>{mv[2]:.0f}%</b>，比最好的经典方法 GEVD-MUSIC（{mv[1]:.0f}%）高 {mv[2]-mv[1]:.0f} 个点；用 RealMAN 验证集 3 个场景微调后 <b>{mv[3]:.0f}%</b>。",
                  cond="同一排 6 麦、间距 3 cm；600 条换人 / 抢话；0.5 s 判决；微调场景与测试场景不重叠。",
                  lim="说话人是音箱放音，不是真人；只有一个数据集。"))
    S.append(card("E9", "lr", "IPDnet2 表 1：RealMAN 实录上的网络对比与计算量",
                  "Y. Wang, B. Yang, X. Li. <i>IPDnet2: An Efficient and Improved Inter-Channel Phase Difference Estimation Network for Sound Source Localization</i>. arXiv 2509.21900（2025）",
                  URL["ipdnet2"], "第 4 页 · 表 1 + 3.3 节正文；第 3 页 · 3.1 节",
                  img("t_ipd2_t1.png", "原文表 1（红框：SRP-DNN、IPDnet、IPDnet2-Tiny）", "49%") + img("q_ipd2_res.png", "3.3 节正文", "49%")
                  + img("q_ipd2_data.png", "3.1 节：数据与阵列", "60%"),
                  zh="除 IcoDOA 外，所有方法都直接用原始麦克风信号，效果都明显好于依赖带噪 SRP-PHAT 谱的 IcoDOA。…… IPDnet2-Small 定位性能与 IPDnet 相当，而计算量不到其 2%。（3.1 节）使用第 0、1、3、5、7 通道，构成半径 3 cm 的 4 元环形阵加中心麦；多声源信号由 RealMAN 中两段单声源信号混合生成。",
                  what="5° 内漏检率：基于 SRP-PHAT 谱的网络 IcoDOA <b>44.6%</b>，直接用麦克风信号的网络 10.5–18.6%。IPDnet2-Tiny 计算量 <b>0.2 G/s</b>、0.5 M 参数，漏检 17.4%，与 SRP-DNN（7.7 G/s，18.6%）相当，计算量是它的 1/38、是 IPDnet（54.4 G/s）的 1/270。",
                  cond="RealMAN 实录，两人混合；5 麦环形（半径 3 cm）。",
                  lim="表中没有纯经典方法（如 SRP-PHAT、MUSIC）一行，“网络比经典好”主要靠 E8。"))
    S.append(card("E10", "neg", "官方预训练 IPDnet2-Small 直接用在我们的贴墙会议室仿真上",
                  "我们的仿真", URL["ipdnet2"], "结果文件：code/ssl_baseline/out/meeting_ipdnet2_rot0_summary.json、meeting_ipdnet2_rot45_summary.json", "",
                  what="两种安装角下误差 ≤ 10° 的比例平均只有 <b>13–29%</b>，同条件 SRP-PHAT 40–52%。",
                  cond="官方 RealMAN 训练的模型，阵列按其几何（半径 3 cm 圆周 4 麦 + 中心）；0.5 s 判决，RT60 0.3 / 0.6 s。",
                  lim="说明换安装方式（贴墙）后必须用我们的阵列和场景重训；IPDnet2-Tiny 在我们的 6 麦线阵上还没有结果。"))
    return "".join(S)


CSS = """
@page{size:A4;margin:11mm 11mm 12mm}
body{margin:0;font-family:"Microsoft YaHei","Noto Sans CJK SC",sans-serif;color:#14202e;font-size:10.5pt;line-height:1.5}
a{color:#1d5fa8;word-break:break-all}
.cover .t1{font-size:24pt;font-weight:700;color:#134074}
.cover .t2{font-size:11pt;color:#5a6675;margin:2px 0 10px}
table{border-collapse:collapse;width:100%}
.sum th,.ct th{background:#134074;color:#fff;font-weight:700;padding:5px 7px;text-align:left;font-size:9.5pt}
.sum td,.ct td{padding:5px 7px;vertical-align:top;font-size:9.5pt}
.sum tr:nth-child(even) td,.ct tr:nth-child(even) td{background:#eaf2f8}
.legend{margin:10px 0 4px;font-size:9.5pt;color:#33414f;display:flex;flex-wrap:wrap;gap:6px;align-items:center}
.hl{background:#ffe45c;padding:0 4px}
.rb{border:2px solid #d62828;border-radius:4px;padding:0 4px}
.tag{color:#fff;border-radius:4px;padding:1px 7px;font-size:8.5pt;white-space:nowrap}
.keep{break-inside:avoid}
.sec{margin-top:14px !important;border-left:6px solid #134074;padding:4px 0 6px 10px;margin:0 0 8px}
.sec:first-of-type{break-before:auto}
.sh{display:flex;gap:8px;align-items:center}
.cn{font-weight:700;color:#134074;font-size:11pt}
.lv{color:#fff;border-radius:5px;padding:1px 9px;font-weight:700;font-size:9.5pt}
.lv.s{font-size:8.5pt;white-space:nowrap}
.nw{white-space:nowrap;margin-left:6px}
.claim{font-size:17pt;font-weight:700;line-height:1.3;margin:2px 0 5px}
.chain{display:flex;flex-wrap:wrap;gap:5px}
.chip{font-size:8.8pt;border-radius:10px;padding:1px 9px}
.chip.ok{background:#e3f1ec;color:#155e52}.chip.mid{background:#fff3d6;color:#7a5600}.chip.bad{background:#f8e1e1;color:#8a2b2b}
.card{border:1px solid #cfd8e2;border-left:5px solid;border-radius:6px;padding:7px 10px 6px;margin:0 0 9px;break-inside:avoid}
.ch{display:flex;gap:7px;align-items:center;font-size:11pt}
.no{background:#14202e;color:#fff;border-radius:4px;padding:0 6px;font-weight:700;font-size:9pt}
.cite{font-size:8.8pt;color:#4a5866;margin:2px 0 5px}
.loc{background:#eaf2f8;border-radius:4px;padding:0 6px;color:#134074;font-weight:700}
.figs{display:flex;flex-wrap:wrap;gap:6px 2%;align-items:flex-start}
figure{margin:0}
figure img{width:100%;border:1px solid #d9dee5;display:block}
figcaption{font-size:8.3pt;color:#5a6675;margin:1px 0 0}
.zh,.what,.cond,.lim{font-size:9.6pt;margin:4px 0 0}
.k{display:inline-block;background:#134074;color:#fff;border-radius:3px;padding:0 5px;margin-right:6px;font-size:8.5pt}
.zh .k{background:#7a8794}.cond .k{background:#5a6675}.lim .k{background:#b23a3a}
.lim{color:#6d2323}
"""


def main():
    os.makedirs(EV, exist_ok=True)
    body = build()
    doc = f"<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'><style>{CSS}</style></head><body>{body}</body></html>"
    tmp = os.path.join(ROOT, "_build", "web", "_print_evidence.html")
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(doc)
    js = ("const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage();"
          "await p.goto('file://'+process.argv[1],{waitUntil:'networkidle'});"
          "await p.pdf({path:process.argv[2],printBackground:true,preferCSSPageSize:true,displayHeaderFooter:true,"
          "headerTemplate:'<span></span>',footerTemplate:'<div style=\"font-size:8px;color:#888;width:100%;text-align:center\"><span class=pageNumber></span> / <span class=totalPages></span></div>'});"
          "await b.close();})();")
    subprocess.run(["node", "-e", js, tmp, OUT], check=True)
    os.remove(tmp)
    print("pdf:", OUT)


if __name__ == "__main__":
    main()
