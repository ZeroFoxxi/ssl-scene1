# -*- coding: utf-8 -*-
"""会议中屏：麦克风摆放六因素对定位算法的影响——原文证据（≤ 6 麦）。

六个因素：① 形状 ② 麦数 ③ 孔径与间距 ④ 安装位置 ⑤ 坐标误差 ⑥ 换阵列 / 换安装。
每个因素：一句话结论 + 关键数字 + 对算法 + 对方案 + 何时改；下面是证据卡（原文截图、黄色关键句、译文、条件、局限）。
卡片样式、CSS 复用 _build/build_evidence_pdf.py。

原文截图（_build/web/evidence/）由 _build/tools/quotecrop.py、tablecrop.py 从原文 PDF 裁出：
  t_liu_t4 / t_liu_t8 / q_liu_t4 / q_liu_t8   Liu 等 arXiv 2210.10265 第 7、8 页
  t_ipd_t3 / f_ipd_fig4                       IPDnet arXiv 2405.07021 第 10 页表 III、第 7 页图 4
  t_smp_t3 / f_smp_fig2 / q_smp_setup         SMP-PHAT arXiv 2203.14409 第 4 页表 3、图 2，第 3 页第 4 节
  t_loc_t3 / q_loc_a / q_loc_b / q_loc_c      LOCATA 挑战赛 arXiv 1909.01008 第 12 页表 III，第 13–14、19 页正文
  t_stef_t1 / f_stef_fig2 / f_stef_fig4 / q_stef_a / q_stef_setup   Stefanakis & Mouchtaris EUSIPCO 2016 第 3–5 页
  t_chak_t4 / q_chak / q_chak2 / q_chak_setup Chakrabarty & Habets arXiv 1705.00919 第 3–4 页
  f_kow_fig3 / f_kow_fig5 / t_kow_t2 / q_kow / q_kow_setup / q_kow2a / q_kow2b   Kowalk 等 arXiv 2212.04788 第 3–4 页
  t_rm_t6 / q_rm_va                           RealMAN arXiv 2406.19959 第 10 页表 6 与 4.3 节
我们的数字：code/ssl_baseline/out/realman_sub_*.json、locata_sub_*.json、array_study2_count_aperture.csv、
           screen_placement_summary.json、followup_h_summary.txt、meeting_ipdnet2_rot{0,45}_summary.json
输出：记录/阶段小结/麦克风摆放六因素_原文证据（会议中屏）.pdf
运行：python _build/build_placement_evidence_pdf.py
"""
import os
import sys
import json
import subprocess
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_evidence_pdf as be  # noqa: E402

ROOT, EV, RES = be.ROOT, be.EV, be.RES
OUT = os.path.join(ROOT, "记录", "阶段小结", "麦克风摆放六因素_原文证据（会议中屏）.pdf")
NAVY, GREY, ORANGE = be.NAVY, be.GREY, be.ORANGE
img, card, acc = be.img, be.card, be.acc

URL = dict(be.URL)
URL.update({
    "smp": "https://arxiv.org/abs/2203.14409",
    "locata": "https://arxiv.org/abs/1909.01008",
    "stef": "https://www.eurasip.org/Proceedings/Eusipco/Eusipco2016/papers/1570252193.pdf",
    "chak": "https://arxiv.org/abs/1705.00919",
    "kow": "https://arxiv.org/abs/2212.04788",
    "wen": "https://www.isca-archive.org/interspeech_2026/wen26c_interspeech.pdf",
    "gamf": "https://arxiv.org/abs/2609.34216",
    "hei": "https://arxiv.org/abs/2608.09425",
    "cvte_pdf": "https://patentimages.storage.googleapis.com/1c/97/07/4cc626bcf9e207/WO2023066213A1.pdf",
    "wil": "https://arxiv.org/abs/2309.13343",
    "ha": "https://arxiv.org/abs/2509.21382",
})

# 检索记录（2026-12-14）：检索式与命中数见 _build/web/evidence/search_log_20261214.json
SEARCH = [
    ("arXiv（eess.AS、cs.SD 等）", "9 组：摆放 / 阵列几何、孔径 / 间距、坐标误差 / 失配、贴墙 / 屏幕、阵列通用网络、2 麦 / 双耳、耳机 / 助听器、会议、实录数据集",
     "287 条（含重复），全部看标题，相关的看摘要"),
    ("OpenAlex（含 IEEE、Elsevier、ISCA、MDPI、Springer 及中文期刊元数据）", "10 组：同上主题 + 中文 2 组（“麦克风阵列 声源定位”“麦克风阵列 阵型 声源定位 性能”）",
     "每组按相关度看前 40 条，共 400 条；中文 80 条无相关结果"),
    ("ISCA Archive（Interspeech 全文）", "按 OpenAlex 命中取全文", "Interspeech 2026 线阵端射论文 1 篇（P17）"),
    ("专利", "Google Patents 原文 PDF（扫描件，OCR 后逐段核对）", "视源 WO2023066213A1（P18）"),
    ("机构账号补读", "IEEE Xplore、Elsevier、JASA 全文与知网（12-14 / 15 用学校账号）", "补读 10 篇；知网检索 16 篇（15 篇硕士论文），无同条件摆放对比；万方未检索"),
]


# ---------------- 我们的数字 ----------------
def aperture_sim():
    d = pd.read_csv(os.path.join(RES, "array_study2_count_aperture.csv"), encoding="utf-8-sig")
    d = d[d.win == 0.5]
    g = d.groupby(["method", "array"]).acc10.mean() * 100
    return g, sorted(d.rt60.unique()), list(d.cond.unique()), int(d.n.iloc[0])


def placement():
    s = json.load(open(os.path.join(RES, "screen_placement_summary.json"), encoding="utf-8"))
    k = lambda scr, a: 100 * s[f"{scr}|{a}"]["doa_acc10_空调"]
    top, bot = "上边框 · 6 麦线阵 17.5 cm", "下边框 · 6 麦线阵 17.5 cm"
    return {"top": k("全部", top), "bot": k("全部", bot), "top65": k("65 英寸", top), "top86": k("86 英寸", top),
            "bot65": k("65 英寸", bot), "bot86": k("86 英寸", bot), "n": s[f"65 英寸|{top}"]["n"]}


def front_wall():
    txt = open(os.path.join(RES, "followup_h_summary.txt"), encoding="utf-8").read()
    import re
    v = re.findall(r"测向 ≤10°：反射 ([\d.]+)%，前墙吸声 ([\d.]+)%", txt)
    return [tuple(float(x) for x in p) for p in v]  # [线阵, 环形]


def elevation_bias():
    mouth, d, az = 1.2, 1.5, 60.0
    out = []
    for h in (0.90, 0.90 + 0.82, 0.90 + 1.07):
        el = np.arctan2(h - mouth, d)
        out.append(az - np.degrees(np.arcsin(np.sin(np.radians(az)) * np.cos(el))))
    return out


def ipdnet2_pre():
    r = {}
    for rot in (0, 45):
        d = json.load(open(os.path.join(RES, f"meeting_ipdnet2_rot{rot}_summary.json"), encoding="utf-8"))["summary"]
        for m in ("N IPDnet2", "S SRP-PHAT"):
            v = [x["acc10"] for x in d if x["method"] == m and x["win"] == 0.5]
            r[(rot, m)] = 100 * sum(v) / len(v)
    return r


# ---------------- 图 ----------------
def bars(ax, names, vals, colors, fmt="{:.0f}%", ylim=100, size=10.5):
    r = ax.bar(names, vals, color=colors, width=0.62)
    be.label_bars(ax, r, vals, fmt, size)
    ax.set_ylim(0, ylim)
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    return r


def fig_aperture(g):
    fig, ax = plt.subplots(figsize=(6.4, 3.0))
    arrs = [("4麦线阵 6cm", "4 麦\n6 cm"), ("4麦线阵 10.5cm", "4 麦\n10.5 cm"), ("4麦线阵 17.5cm", "4 麦\n17.5 cm"),
            ("6麦线阵 10.5cm", "6 麦\n10.5 cm"), ("6麦线阵 17.5cm", "6 麦\n17.5 cm")]
    x = np.arange(len(arrs))
    gv = [g[("G GEVD-MUSIC", a)] for a, _ in arrs]
    sv = [g[("S SRP-PHAT", a)] for a, _ in arrs]
    r1 = ax.bar(x - 0.19, gv, 0.36, color=NAVY)
    r2 = ax.bar(x + 0.19, sv, 0.36, color="none", edgecolor=NAVY, hatch="///", linewidth=1.2)
    be.label_bars(ax, r1, gv, size=10.5)
    be.label_bars(ax, r2, sv, size=9.5)
    ax.set_xticks(x, [n for _, n in arrs])
    ax.axvline(2.5, color="#cfd8e2", lw=1)
    ax.set_ylim(0, 105)
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    ax.set_title("我们的仿真：孔径变大，误差 ≤ 10° 的比例")
    ax.legend(handles=[Patch(color=NAVY, label="GEVD-MUSIC"), Patch(facecolor="none", edgecolor=NAVY, hatch="///", label="SRP-PHAT")],
              frameon=False, loc="upper left", fontsize=9, ncol=2)
    return be.save(fig, "c_pl_aperture.png")


def fig_rm_aperture(v):
    fig, ax = plt.subplots(figsize=(6.0, 2.9))
    names = ["2 麦\n孔径 3 cm", "4 麦\n孔径 9 cm", "3 麦\n孔径 12 cm", "5 麦\n孔径 12 cm", "6 麦\n孔径 15 cm"]
    cols = [GREY, ORANGE, NAVY, NAVY, NAVY]
    bars(ax, names, v, cols, size=11)
    ax.set_title("RealMAN 实录（同一排麦，间距 3 cm）：GEVD-MUSIC 误差 ≤ 10°")
    return be.save(fig, "c_pl_rmap.png")


def fig_spacing(rm, lo):
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.2, 2.9), gridspec_kw={"width_ratios": [4, 3]})
    bars(a, ["3 cm", "6 cm", "12 cm", "15 cm"], rm, [GREY, NAVY, GREY, GREY], size=11)
    a.set_title("RealMAN 实录 · 2 麦（5 个房间）")
    bars(b, ["4 cm", "8 cm", "16 cm"], lo, [GREY, NAVY, GREY], size=11)
    b.set_title("LOCATA 实录 · 2 麦（1 个房间）")
    fig.supxlabel("麦克风间距（GEVD-MUSIC，误差 ≤ 10° 的比例）", fontsize=9.5, color="#5a6675")
    fig.tight_layout()
    return be.save(fig, "c_pl_spacing.png")


def fig_mount(eb, pl, fw):
    fig, axs = plt.subplots(1, 3, figsize=(8.6, 2.9), gridspec_kw={"width_ratios": [3, 4, 4]})
    bars(axs[0], ["下边框", "65 英寸\n上边框", "86 英寸\n上边框"], eb, [NAVY, ORANGE, be.RED], "{:.1f}°", 12, 11)
    axs[0].set_title("几何：方位偏差\n（人在 60°、1.5 m）", fontsize=11)
    bars(axs[1], ["65 英寸\n上边框", "65 英寸\n下边框", "86 英寸\n上边框", "86 英寸\n下边框"],
         [pl["top65"], pl["bot65"], pl["top86"], pl["bot86"]], [ORANGE, NAVY, be.RED, NAVY], size=10.5)
    axs[1].set_title("仿真：6 麦线阵装上 / 下边框\n误差 ≤ 10°", fontsize=11)
    bars(axs[2], ["线阵\n反射", "线阵\n吸声", "环形\n反射", "环形\n吸声"],
         [fw[0][0], fw[0][1], fw[1][0], fw[1][1]], [GREY, NAVY, GREY, NAVY], "{:.1f}%", size=10)
    axs[2].set_title("仿真：前墙反射 vs 改吸声\n误差 ≤ 10°", fontsize=11)
    fig.tight_layout()
    return be.save(fig, "c_pl_mount.png")


# ---------------- 页面零件 ----------------
def head(no, claim, level, tiles, algo, plan, change):
    lab, col = be.LEVEL[level]
    tl = "".join(f'<div class="tile" style="border-top-color:{be.STANCE[s][1]}"><div class="big" style="color:{be.STANCE[s][1]}">{b}</div>'
                 f'<div class="small">{sm}</div></div>' for b, sm, s in tiles)
    be.KEEP[0] = True
    return (f'<div class="keep"><div class="sec"><div class="sh"><span class="cn">因素 {no}</span>'
            f'<span class="lv" style="background:{col}">{lab}</span></div>'
            f'<h2 class="claim">{claim}</h2><div class="tiles">{tl}</div>'
            f'<div class="plan"><span class="k" style="background:#1f7a6e">对算法</span>{algo}</div>'
            f'<div class="plan"><span class="k">对方案</span>{plan}</div>'
            f'<div class="plan"><span class="k" style="background:#5a6675">何时改</span>{change}</div></div>')


def build():
    g, rts, conds, ntr = aperture_sim()
    pl = placement()
    fw = front_wall()
    eb = elevation_bias()
    ip2 = ipdnet2_pre()
    rm = {t: acc(f"realman_sub_{t}.json") for t in ("2mic_3cm", "2mic_6cm", "2mic_12cm", "2mic_15cm", "3mic_12cm",
                                                     "4mic_9cm", "5mic_12cm", "6mic_15cm")}
    rm_srp = {t: acc(f"realman_sub_{t}.json", "SRP-PHAT") for t in ("3mic_12cm", "4mic_9cm")}
    lo = {t: acc(f"locata_sub_2mic_{t}.json") for t in ("4cm", "8cm", "16cm")}
    fig_aperture(g)
    fig_rm_aperture([rm["2mic_3cm"], rm["4mic_9cm"], rm["3mic_12cm"], rm["5mic_12cm"], rm["6mic_15cm"]])
    fig_spacing([rm[f"2mic_{d}"] for d in ("3cm", "6cm", "12cm", "15cm")], [lo[d] for d in ("4cm", "8cm", "16cm")])
    fig_mount(eb, pl, fw)
    G = lambda a: g[("G GEVD-MUSIC", a)]
    Sg = lambda a: g[("S SRP-PHAT", a)]
    R = lambda v: f"{v:.0f}"
    S = []

    def lv(n):
        lab, col = be.LEVEL[n]
        return f'<span class="lv s" style="background:{col}">{lab[2:]}</span>'

    # ---- 封面 ----
    rows = [
        ("① 形状", 2, "一人说话：线阵 2.6° vs 环形 2.1°<br>两人同时说：线阵 <b>10.2°</b> vs 环形 15.4°（另一篇环形漏检更低）<br>线阵实录：两端（离轴线 20–40°）误差 3.3° → <b>4.8°</b>", "P1–P2<br>P17–P18", "按安装条件选；中屏沿边框排开用横向线阵"),
        ("② 麦数", 2, f"仿真 2 → 4 → 6 麦：10° 漏检 8.3% → 5.4% → <b>4.7%</b><br>RealMAN 实录 2 → 3 → 5 → 6 麦：{R(rm['2mic_12cm'])} → {R(rm['3mic_12cm'])} → {R(rm['5mic_12cm'])} → <b>{R(rm['6mic_15cm'])}%</b><br>LOCATA 实录 6 → 8 麦：SRP-PHAT 9.8° → 6.5°", "P3–P5<br>P19", "6 麦；4 麦作低成本对照"),
        ("③ 孔径与间距", 3, f"LOCATA 实录：3 麦 4 cm <b>9.1°</b> vs 长基线 1.0–2.2°<br>仿真 4 麦孔径 6 → 17.5 cm：{R(G('4麦线阵 6cm'))} → <b>{R(G('4麦线阵 17.5cm'))}%</b>", "P6–P9", "等间距 3.5 cm、孔径 17.5 cm【判断】"),
        ("④ 安装位置", 2, f"贴墙 4 麦实录：自由场模型 <b>9.1–9.3°</b> → 计入墙面 1.2–1.5°<br>上边框仰角使方位偏 {eb[1]:.1f}–{eb[2]:.1f}°（下边框 {eb[0]:.1f}°）", "P10–P11", "测向上下边框更准；上边框需仰角补偿；位置【待确认】"),
        ("⑤ 坐标误差", 2, "中间两麦移 5 / 3 mm：SRP-PHAT 掉 <b>3.1–6.7 个点</b>，CNN ±1.6 内<br>网络：偏差 ≤ 1 cm 基本不掉，更大明显变差", "P12–P13", "经典方法毫米级公差；网络训练加坐标扰动"),
        ("⑥ 换阵列 / 换安装", 2, f"实录：阵列可变训练 静止 87.1% vs 固定 87.0%，移动 <b>78.8%</b> vs 85.4%<br>预训练模型直接用到贴墙会议室：{ip2[(45, 'N IPDnet2')]:.0f}–{ip2[(0, 'N IPDnet2')]:.0f}%<br>2026 新论文：跨阵列网络在实录 / 复现中未超过经典方法", "P14–P16<br>P20–P21", "按最终摆法和安装环境训练"),
    ]
    tr = "".join(f"<tr><td><b>{a}</b></td><td>{lv(b)}</td><td>{c}</td><td><span class='ev'>{d}</span></td><td>{e}</td></tr>" for a, b, c, d, e in rows)
    papers = [
        ("Liu 等，arXiv 2210.10265（2024 修订版）", "4 麦线阵 / 环形，孔径 8 cm", "仿真", "①"),
        ("IPDnet，IEEE/ACM TASLP 2024", "2 / 4 / 6 麦线阵、4 / 6 麦环形（表 III）", "仿真", "① ②"),
        ("SMP-PHAT，arXiv 2022（投稿 Interspeech 2022）", "4 麦、6 麦商用阵列（表中另有 7、8 麦，只作对照）", "仿真", "②"),
        ("LOCATA 挑战赛，IEEE/ACM TASLP 2020", "DICIT 阵列中间 3 麦、间距 4 cm（对照组为 7 麦子阵、32 cm 麦对）", "真实录音", "③"),
        ("Stefanakis &amp; Mouchtaris，EUSIPCO 2016", "4 麦圆阵，半径 4.9 cm，贴墙", "真实录音 + 仿真", "④"),
        ("Chakrabarty &amp; Habets，IEEE WASPAA 2017", "4 麦线阵，间距 3 cm", "仿真", "⑤"),
        ("Kowalk 等，IEEE ICASSP 2023", "5 麦弧形阵，宽 40 cm；随机 5 麦平面阵", "仿真", "⑤ ⑥"),
        ("RealMAN，NeurIPS 2024 数据集", "测试阵列 5 麦线阵（训练子阵 2–8 麦）", "真实录音", "⑥"),
        ("Wen 等，Interspeech 2026", "4 麦线阵，间距 3.5 cm，离墙 0.2 m", "真实录音", "① ⑤"),
        ("Jin 等（GAMF），arXiv 2026", "LOCATA 机器人头 6 麦子集（8 麦只作对照）", "真实录音 + 仿真", "② ⑥"),
        ("Heikkinen 等，arXiv 2026", "4 麦随机阵列、手机型 4 麦", "仿真", "⑥"),
        ("Wilkins 等，DCASE 2023", "4 通道 FOA vs 2 通道双耳 / 立体声", "真实录音", "附 1"),
        ("Jazaeri 等，arXiv 2025", "双耳助听器，每侧 2 麦", "真实录音", "附 1"),
    ]
    pr = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td><td>✔</td><td>{d}</td></tr>" for a, b, c, d in papers)
    excl = [
        ("Swartling &amp; Grbić，Signal Processing 2011", "均匀线阵 + SRP-PHAT 的坐标误差分析（端点麦最敏感）",
         "12-14 已读全文（消声仿真，3–6 麦、4 cm）：内侧麦误差相互抵消、端点麦误差直接变成测向误差；结论写入 03b 第 6 节"),
        ("Dmochowski 等，IEEE TSP 2009", "宽带信号的空间混叠（间距与假方向）",
         "12-14 已读全文：34 cm 间距消声仿真中语音无假峰，只有强谐波信号才有；只有消声、单声源，写入 03b 第 4 节"),
        ("Schwartz 等，IEEE WASPAA 2023", "训练与测试阵列不一致时的深度学习测向",
         "12-14 已读全文（表 1）：相对传递函数网络换阵列后 79–87% → 19.5–31%，SRP-PHAT 空间图输入保持 85–89%；1800 万参数，写入 03b 第 7 节"),
        ("IPDnet 表 V（4 / 8 / 12 麦实录）", "麦数", "8、12 麦超出 6 麦范围"),
        ("EUSIPCO 2018 贴墙阵列", "安装位置", "8 麦，超出 6 麦范围"),
        ("Staub 等，arXiv 2610.05055", "训练仿真复杂度对实录测向的影响", "32 麦 Eigenmike，超出 6 麦范围"),
        ("García-Barrios 等，arXiv 2402.06586", "SRP-PHAT 带宽与间距、分辨率的关系", "阵列边长 0.5 / 3 m，不是紧凑阵列"),
        ("海信 MR6 系列经销商推广文", "“8 阵列环形”", "C 级（经销商推广文），只作竞品统计，不作摆放效果证据"),
    ]
    sr = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in SEARCH)
    er = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in excl)
    S.append(f"""
<div class="cover0">
 <h1 class="t1">会议中屏：麦克风摆放对定位算法的影响</h1>
 <div class="t2">原文证据 · 6 个因素 + 附：2 麦与耳机 · 23 条证据 · 6 麦以内 · 2026-12-14</div>
 <div class="one"><b>一句话：</b>对 6 麦会议中屏，摆放里影响最大的是<b>孔径、安装位置（仰角 / 贴墙）、麦克风坐标准确度</b>；形状和 4 → 6 麦在一人说话时影响在 1° 量级，两人同时说和实录上才明显。经典方法怕坐标不准，神经网络怕换阵列 / 换安装。</div>
 <table class="sum"><colgroup><col style="width:14%"><col style="width:7%"><col style="width:42%"><col style="width:9%"><col style="width:28%"></colgroup>
 <tr><th>因素</th><th>强度</th><th>关键数字</th><th>证据</th><th>对 6 麦中屏</th></tr>{tr}</table>

 <div class="bh" style="margin-top:10px">代表性论文（全部读过全文，阵列均在 6 麦以内）</div>
 <table class="ct"><colgroup><col style="width:33%"><col style="width:37%"><col style="width:13%"><col style="width:6%"><col style="width:11%"></colgroup>
 <tr><th>论文</th><th>阵列（麦数）</th><th>数据</th><th>≤ 6 麦</th><th>用于</th></tr>{pr}</table>
 <div class="note">另有：视源专利 WO2023066213A1 原文（P18，8 麦，只作摆法参考）；我们的评测：RealMAN、LOCATA 公开实录取子阵（经典方法，不训练）；我们的会议室仿真（孔径、安装位置、前墙、预训练模型）。</div>
 <div class="note"><b>会议室实录验证：</b>公开数据里没有“6 麦线阵装在屏幕边框上”的录音。最接近的是 Wen 等（4 麦线阵、离墙 0.2 m、家居房间实录，P17）和 RealMAN 两间办公室（P5、P7）；中屏边框上的实测要用样机录制【待确认】。</div>

 <div class="bh" style="margin-top:8px">未纳入</div>
 <table class="ct"><colgroup><col style="width:33%"><col style="width:40%"><col style="width:27%"></colgroup>
 <tr><th>来源</th><th>内容</th><th>原因</th></tr>{er}</table>
 <div class="box2">
  <div class="bx"><div class="bh">强度怎么评</div>
   <div>{lv(3)} 论文真实录音与我们在公开实录上的评测都支持</div>
   <div>{lv(2)} 支持证据以仿真为主，或只有一篇论文，或有未能排除的反例</div>
   <div>{lv(1)} 只有我们的判断</div></div>
  <div class="bx"><div class="bh">证据卡怎么读</div>
   <div><span class="st" style="color:#1f7a6e;background:#e3f1ec">✔ 支持</span> <span class="st" style="color:#8a6400;background:#fff3d6">◐ 部分支持</span> <span class="st" style="color:{be.RED};background:#f8e1e1">✖ 反例 / 削弱</span>　相对该因素的结论</div>
   <div><span class="tag" style="background:#1f7a6e">论文 · 真实录音</span> <span class="tag" style="background:#2f6db5">论文作者的仿真</span> <span class="tag" style="background:#6a3fa0">我们在公开实录上测</span> <span class="tag" style="background:#4a6a8a">我们的仿真</span></div>
   <div>每张卡：<b>一句话结论</b> → 出处（页码、表号、链接）→ 原文截图 → 译文 → 条件 / 局限</div>
   <div><span class="hl">黄色</span> 原文关键句　<span class="rb">红框</span> 原文表格关键数字　链接可点击；PDF 左侧有书签</div></div>
 </div>
 <div class="bh" style="margin-top:10px">术语</div>
 <table class="gl"><colgroup><col style="width:22%"><col style="width:78%"></colgroup>
  <tr><td>误差 ≤ 10° 的比例</td><td>测出的方向与真实方向相差不超过 10° 的判决所占比例，<b>越高越好</b></td></tr>
  <tr><td>漏检率（MDR）</td><td>有人说话但没有在容限内测到的比例，<b>越低越好</b></td></tr>
  <tr><td>平均误差（MAE / MAEE）</td><td>平均角度误差，单位度，越低越好</td></tr>
  <tr><td>孔径 / 间距</td><td>阵列两端麦克风的距离 / 相邻麦克风的距离</td></tr>
  <tr><td>假方向（空间混叠）</td><td>麦间距 d 超过半波长时，频率高于 c / 2d 的成分会在别的方向出现同样的相位差；3.5 cm → 4.9 kHz，6 cm → 2.9 kHz，16 cm → 1.1 kHz</td></tr>
  <tr><td>自由场模型 / 导向矢量</td><td>经典方法假设声音只从一个方向直达各麦克风，按坐标算理论时延；贴墙时墙面反射不在这个模型里</td></tr>
  <tr><td>固定阵列 / 阵列可变训练</td><td>只用一种阵列的数据训练网络 / 用多种麦数和几何的子阵训练，使网络能用于没见过的阵列</td></tr>
  <tr><td>GEVD-MUSIC、SRP-PHAT</td><td>两种经典测向方法，不需要训练</td></tr>
  <tr><td>端射 / 侧射方向</td><td>线阵轴线方向（0° / 180°）/ 垂直于线阵的方向（90°）</td></tr>
 </table>
 <div class="bh" style="margin-top:10px">检索范围（2026-12-14）</div>
 <table class="ct"><colgroup><col style="width:24%"><col style="width:46%"><col style="width:30%"></colgroup>
 <tr><th>来源</th><th>检索内容</th><th>结果</th></tr>{sr}</table>
</div>""")

    # ---- ① 形状 ----
    S.append(head("① 形状", "形状：一人说话时线阵与环形相差不到 1°；两人同时说时两篇论文结论相反；线阵两端（靠近轴线）误差变大", 2,
                  [("2.6° vs 2.1°", "Liu 等：一人说话，线阵 vs 环形，同孔径（P1）", "mid"),
                   ("10.2° vs 15.4°", "Liu 等：两人同时说，线阵更准（P1）", "ok"),
                   ("4.7% vs 3.5%", "IPDnet：6 麦 10° 漏检率，环形更低（P2）", "bad"),
                   ("3.3° → 4.8°", "Wen 等实录：4 麦线阵，全部方向 vs 两端 20–40°（P17）", "mid")],
                  "经典方法和神经网络都受影响，方向不一致：线阵对侧前方分辨力差、但只看前方 180° 无前后镜像问题；环形各方向一致【判断】。线阵两端误差变大有理论原因：同样的时延误差，角度误差按 1 / sin θ 放大（P17）。",
                  "形状不是决定因素，按安装条件选：中屏沿边框只能排一排，用横向线阵（视源专利即如此，P18）；会议发言人多在 60–120°（P18 原文），线阵两端退化影响有限【判断】。只能在摄像头模组周围开孔时，环形精度损失不大。",
                  "我们的阵列实录上，两人同时说时环形明显好于线阵。"))
    S.append(card("P1", "ls", "ok", "Liu 等 表 IV、表 VIII：同为 4 麦、孔径 8 cm，线阵 vs 环形",
                  "S. Liu, L. Feng 等 <i>Deep Learning Based Stage-wise Two-dimensional Speaker Localization with Large Ad-hoc Microphone Arrays</i>. arXiv 2210.10265v2（2024）",
                  URL["liu"], "第 7 页 · 表 IV + 左栏；第 8 页 · 表 VIII + 左栏",
                  "一人说话：线阵 2.6° vs 环形 2.1°，环形略好 0.5°；两人同时说：线阵 <b>10.2°</b> vs 环形 <b>15.4°</b>，线阵好约 5°（SNR 10 / 20 / 30 dB 结论相同）。",
                  img("t_liu_t4.png", "原文表 IV：单声源（红框：本文方法 CNN-ULD）", "49%") + img("t_liu_t8.png", "原文表 VIII：两个声源", "49%")
                  + img("q_liu_t4.png", "表 IV 正文", "49%") + img("q_liu_t8.png", "表 VIII 正文", "49%"),
                  zh="表 IV：无论用环形阵还是线阵，各方法的平均误差都相当接近。表 VIII：最后，用环形阵的测向方法比用线阵的差。",
                  cond="仿真；每个节点 4 麦，线阵与环形孔径同为 8 cm；表中数字为 SNR 20 dB。",
                  lim="这是检索到的唯一一篇同孔径对比线阵与环形的论文，只有仿真。"))
    S.append(card("P2", "ls", "bad", "IPDnet 表 III：4 / 6 麦线阵与环形，环形漏检更低",
                  "Y. Wang, B. Yang, X. Li. <i>IPDnet: A Universal Direct-Path IPD Estimation Network for Sound Source Localization</i>. IEEE/ACM TASLP 2024",
                  URL["ipdnet"], "arXiv 版第 10 页 · 表 III；第 7 页 · 图 4（阵列几何）",
                  "4 麦 线阵 / 环形：10° 漏检 5.4% / <b>4.7%</b>，平均误差 <b>1.4°</b> / 1.8°；6 麦：漏检 4.7% / <b>3.5%</b>，平均误差 <b>1.2°</b> / 1.6°。环形漏检更低、线阵误差更小，各有胜负。",
                  img("t_ipd_t3.png", "原文表 III（红框：在线、固定阵列的 IPDnet，本文方法）", "100%")
                  + img("f_ipd_fig4.png", "原文图 4：线阵间距 4 cm；环形半径 4 cm", "30%"),
                  cond="仿真，每段两个说话人、运动；RT60 0.2–1.3 s；10° 容限。",
                  lim="孔径不同（线阵 4 麦 12 cm、6 麦 20 cm，环形直径 8 cm），不能只归因于形状。"))
    S.append(card("P17", "lr", "mid", "Wen 等 表 1：4 麦线阵贴近墙面实录，两端（端射方向）误差变大",
                  "Z. Wen, H. Wang, Z. Bai 等 <i>End-Fire Degradation–Robust DOA Estimation for Compact Linear Microphone Arrays</i>. Interspeech 2026",
                  URL["wen"], "第 4 页 · 表 1；第 3 页 · 4.1 节、图 2；第 2 页 · 式 (3)、式 (5) 后",
                  "SRP-PHAT 均方根误差：1 m 处全部方向 <b>3.31°</b>、两端（20–40°、140–160°）<b>4.83°</b>；2 m 处 5.38° / <b>7.71°</b>。"
                  "两端退化的角度范围 30°（1 m）/ 40°（2 m）。理论：∂θ/∂τ = c / (d·sin θ)，越靠近轴线放大越多；各麦对的角度方差 ∝ 1 / d²，最长的麦对（两个端点麦）决定精度。",
                  img("t_wen_t1.png", "原文表 1（红框：SRP-PHAT；E<sub>all</sub> 全部方向，E<sub>EF</sub> 两端）", "45%")
                  + img("f_wen_fig2.png", "原文图 2：实验布置与现场照片", "53%")
                  + img("q_wen_setup.png", "4.1 节：阵列与房间", "49%")
                  + img("q_wen_th1.png", "第 2 页：式 (3)", "49%") + img("q_wen_th2.png", "3.1 节：方差与麦对间距", "49%"),
                  zh="实验在 5 m × 4 m × 3 m 的矩形房间中进行，使用内嵌紧凑线阵的家用设备。阵列由 4 个麦克风组成，间距 3.5 cm（总孔径 10.5 cm），安装高度 1.5 m，离墙 0.2 m。……当 θ 趋于 0° 或 180° 时，同样的时延扰动造成的角度误差远大于 θ 趋于 90° 时。……麦对 p 贡献的角度方差满足 var(θ) ∝ σ²/d<sub>p</sub>²。",
                  cond="真实录音：音箱放语音，方位 20–160° 每 10° 一个，1 m、2 m 两个距离，每个条件约 100–200 段 1 s；家居噪声，SNR 10–20 dB；16 kHz，800–4500 Hz。",
                  lim="4 麦、10.5 cm（比我们的 6 麦 17.5 cm 小）；单人、音箱放音；论文另提出两种改进方法（W-SRP-PHAT、GCC-WLS 把两端误差降到 3.1–5.0°），这里只引用基线。完整数据集在百度网盘，仓库只有 20 段样例。"))
    S.append(card("P18", "comp", "ok", "视源专利：会议大屏 8 麦非均匀线阵，中心一对之间留给摄像头",
                  "广州视源电子科技 等. 麦克风阵列及其信号处理方法、装置、设备及介质. WO2023066213A1（优先权 2021-10-21，公开 2023-04-27）",
                  URL["cvte_pdf"], "说明书 [0035]、[0061]、[0078]–[0079]；附图 1–2（扫描件第 5、9、11 页与附图第 1 页）",
                  "8 麦排在同一直线上，中心一对相隔 d0 = 30 mm、“预留摄像头等装置的安装位置”；向外依次 25、35、90 mm，总孔径 330 mm。"
                  "设计依据的会议发言人方向为 <b>60–120°</b>（低频 50–130°）。",
                  img("f_cvte_fig2.png", "原文附图 1–2：中心麦克风对 101、扩展麦克风 102", "48%")
                  + img("q_cvte_0035.png", "[0035]：中心一对之间预留摄像头", "50%")
                  + img("q_cvte_0061.png", "[0061]：间距参数与频段划分", "50%")
                  + img("q_cvte_0079.png", "[0078]–[0079]：8 麦；会议室发言人在 60–120°", "48%"),
                  cond="专利原文（PCT 公开文本，扫描件），用于波束形成；未写定位精度。",
                  lim="8 麦，超出 6 麦范围，只作摆法参考；原文写首尾间距“3300mm”，按 d0–d3 与原文“500 Hz”反推应为 330 mm【判断】；未说明对应哪款量产机。"))

    # ---- ② 麦数 ----
    S.append(head("② 麦数", "麦数：2 → 4 麦收益最大；4 → 6 麦在仿真、10° 口径下只差约 1 个点，在实录上明显", 2,
                  [("8.3% → 5.4% → 4.7%", "IPDnet 仿真：2 / 4 / 6 麦线阵 10° 漏检率（P3）", "ok"),
                   ("16.2° → 14.8°", "SMP-PHAT：4 麦 → 6 麦，孔径同时变大（P4）", "mid"),
                   (f"{R(rm['2mic_12cm'])} → {R(rm['3mic_12cm'])} → {R(rm['5mic_12cm'])}%", "我们测 RealMAN 实录：同 12 cm 孔径 2 / 3 / 5 麦（P5）", "ok")],
                  "经典方法：麦对数 M(M−1)/2 随麦数增长（4 麦 6 对、6 麦 15 对），空间谱更稳、计算量同比增长；神经网络：多出的是输入通道，参数量变化小【判断】。",
                  "6 麦；4 麦作低成本对照。",
                  "在我们的阵列实录上，4 麦与 6 麦在两人同时说和 5° 口径下也差不多时，可降到 4 麦。"))
    S.append(card("P3", "ls", "ok", "IPDnet 表 III：2 → 4 → 6 麦线阵",
                  "同 P2", URL["ipdnet"], "arXiv 版第 10 页 · 表 III（截图见 P2）",
                  "10° 漏检率 2 麦 <b>8.3%</b> → 4 麦线阵 <b>5.4%</b> → 6 麦线阵 <b>4.7%</b>；平均误差 2.1° → 1.4° → 1.2°。主要收益在 2 → 4 麦，4 → 6 麦只降 0.7 个点。",
                  cond="仿真，两人运动；线阵间距 4 cm，麦数增加时孔径也随之增加（4 / 12 / 20 cm）。",
                  lim="仿真；麦数与孔径同时变化。"))
    S.append(card("P4", "ls", "mid", "SMP-PHAT 表 3：4 麦、6 麦商用阵列",
                  "F. Grondin 等 <i>SMP-PHAT: Lightweight DoA Estimation by Merging Microphone Pairs</i>. arXiv 2203.14409（2022，投稿 Interspeech 2022）",
                  URL["smp"], "第 4 页 · 表 3、图 2、表 2；第 3 页 · 第 4 节",
                  "SRP-PHAT 平均误差：4 麦（ReSpeaker USB，孔径 6.4 cm）<b>16.2°</b>，6 麦（ReSpeaker Core，孔径 9.3 cm）<b>14.8°</b>；但 7 麦（MiniDSP UMA，孔径 8.6 cm）15.9°，反而比 6 麦差。4 → 6 麦小幅改善，且与孔径变大分不开。",
                  img("t_smp_t3.png", "原文表 3（红框：SRP-PHAT 平均误差，USB / Core / UMA / MC 依次为 4 / 6 / 7 / 8 麦）", "49%")
                  + img("f_smp_fig2.png", "原文图 2：四种阵列几何", "30%")
                  + img("q_smp_setup.png", "原文第 4 节：实验设置", "60%"),
                  zh="用多种商用阵列验证：1) ReSpeaker USB（4 麦），2) ReSpeaker Core（6 麦），3) MiniDSP UMA（7 麦），4) Matrix Creator（8 麦）……用镜像法仿真多种声学条件：阵列随机放在 1 m 高，白噪声声源在 2 m 高，房间 10 × 10 × 3 m，混响时间 0.2–0.5 s。",
                  cond="仿真，白噪声声源，每种阵列 1000 次；误差按三维方向（含仰角）算。孔径由原文表 2 坐标算出。",
                  lim="论文重点是计算量，未正式发表；误差 14–16° 偏大。7、8 麦只作对照，不计入结论。"))
    S.append(card("P5", "our", "ok", "我们测 RealMAN 公开实录：同一排麦按通道取 2 / 3 / 5 / 6 麦",
                  "数据：B. Yang 等 <i>RealMAN: A Real-Recorded and Annotated Microphone Array Dataset</i>（NeurIPS 2024 数据集）",
                  URL["realman"], "结果文件：code/ssl_baseline/out/realman_sub_*.json",
                  f"同样 12 cm 孔径，2 → 3 → 5 麦为 <b>{R(rm['2mic_12cm'])} → {R(rm['3mic_12cm'])} → {R(rm['5mic_12cm'])}%</b>，6 麦（15 cm）<b>{R(rm['6mic_15cm'])}%</b>。",
                  img("c_rm_mics.png", "我们的评测：0.5 s 判决，经典方法不训练；灰色为 2 麦", "62%"),
                  cond="RealMAN 测试集 5 个室内场景（办公室 2 个、教室、客厅、大堂），真实背景噪声；单人实录拼接成换人、叠加成抢话，共 600 条。",
                  lim="说话人为音箱放音；只测了经典方法。"))
    S.append(card("P19", "lr", "ok", "Jin 等（GAMF）表 2：LOCATA 实录，同一阵列 6 麦 vs 8 麦",
                  "Z. Jin, S. Hu, C. Xu, M. Zhu. <i>GAMF: Learned and Analytical Array Transfer Function Matching for Array-Generic Direction-of-Arrival Estimation</i>. arXiv 2609.34216（2026）",
                  URL["gamf"], "第 4 页 · 表 2、3.2 节",
                  "同一批 LOCATA 任务 1 实录：SRP-PHAT 三维平均误差 6 麦 <b>9.76°</b> → 8 麦 <b>6.49°</b>（方位 8.49° → 4.64°）；GSRP 6.62° → 4.12°；ATF 匹配 5.03° → 3.87°。实录上多 2 个麦各方法都明显变好。",
                  img("t_gamf_t2.png", "原文表 2（红框：SRP-PHAT、解析匹配、学习匹配 GAMF-L）", "100%"),
                  zh="LOCATA 使用 16 段任务 1 录音，NAO 机器人头通道 1、2、5、6、7、10；8 麦子集再加通道 3、12。",
                  cond="真实录音（LOCATA 任务 1，单个静止声源）；NAO 机器人头上的麦克风子集；250 ms 一段判决。",
                  lim="8 麦超出 6 麦范围，只作对照；麦克风在机器人头上（有头部遮挡），不是平面阵列；误差含仰角。"))

    # ---- ③ 孔径与间距 ----
    S.append(head("③ 孔径与间距", "孔径：同样麦数时孔径越大越准，往往比多加麦更划算；但单个麦对间距过大会出假方向", 3,
                  [("9.1° vs 1.0–2.2°", "LOCATA 实录：中间 3 麦 4 cm vs 长基线子阵（P6）", "ok"),
                   (f"{R(rm['3mic_12cm'])}% vs {R(rm['4mic_9cm'])}%", "我们测 RealMAN：3 麦 12 cm 胜过 4 麦 9 cm（P7）", "mid"),
                   (f"{R(G('4麦线阵 6cm'))} → {R(G('4麦线阵 17.5cm'))}%", "我们的仿真：4 麦孔径 6 → 17.5 cm（P8）", "ok")],
                  "经典方法：孔径决定时延分辨率，16 kHz 采样下 17.5 cm 孔径端点麦最大时延约 8 个采样点，孔径小时要做亚采样插值；子空间方法（GEVD-MUSIC）对孔径最敏感。神经网络同样受益，但训练和部署的孔径必须一致（见 ⑥）。",
                  "6 麦等间距 3.5 cm、孔径 17.5 cm【判断】：3.5 cm 间距在 4.9 kHz 以下无假方向，17.5 cm 孔径给精度。",
                  "结构上放不下 17.5 cm，或实录显示更大孔径明显更好。"))
    S.append(card("P6", "lr", "ok", "LOCATA 挑战赛 表 III：同一阵列、同一批实录，只用中间 3 麦误差 9.1°",
                  "C. Evers, H. W. Löllmann 等 <i>The LOCATA Challenge: Acoustic Source Localization and Tracking</i>. IEEE/ACM TASLP 2020",
                  URL["locata"], "第 12 页 · 表 III；第 13–14 页 · 正文；第 19 页 · 结论",
                  "任务 1（单个静止声源）、DICIT 阵列：只用中间 3 麦（间距 4 cm）的提交 9 平均方位误差 <b>9.1°</b>；用 32 cm 长基线麦对的提交 3 为 <b>1.0°</b>，用中间 7 麦线阵的提交 7 为 2.2°。作者把差距归因于麦数少和间距小两点。",
                  img("t_loc_t3.png", "原文表 III（红框：DICIT 阵列、任务 1、提交 9）", "100%")
                  + img("q_loc_a.png", "第 13 页右栏", "49%") + img("q_loc_b.png", "第 14 页左栏（接上页）", "49%")
                  + img("q_loc_c.png", "第 19 页 · 结论部分", "49%"),
                  zh="提交 9 的平均方位误差升到 9.1°……提交 9 只用阵列中心的三个麦克风、间距 4 cm，组成两个麦对。因此可以预期提交 9 精度较低，原因是 a) 麦克风更少，b) 麦间距更小，传感器的空间多样性更低。（第 19 页）结果还表明，阵列的麦数在一定程度上可以与孔径互换。",
                  cond="LOCATA（IEEE-AASP）真实录音，柏林洪堡大学同一间实验室；DICIT 为 15 麦嵌套线阵，提交 9 只用其中 3 麦。",
                  lim="三个提交算法不同（3、7 带跟踪），差距不全来自阵列；对照组 7 麦超出 6 麦，只作对照。“麦数可与孔径互换”一句来自 12 麦机器人头与 32 麦球阵的对比。"))
    S.append(card("P7", "our", "mid", "我们测 RealMAN：少一个麦、孔径大 3 cm，GEVD-MUSIC 反而更准",
                  "数据：RealMAN（NeurIPS 2024 数据集）", URL["realman"], "结果文件：code/ssl_baseline/out/realman_sub_*.json",
                  f"同一排 6 麦取子阵：3 麦（间距 6 cm、孔径 12 cm）<b>{R(rm['3mic_12cm'])}%</b>，高于 4 麦（间距 3 cm、孔径 9 cm）<b>{R(rm['4mic_9cm'])}%</b>；"
                  f"孔径从 3 cm 到 15 cm，{R(rm['2mic_3cm'])}% → {R(rm['6mic_15cm'])}%。",
                  img("c_pl_rmap.png", "我们的评测：GEVD-MUSIC，0.5 s 判决；橙色为 4 麦 9 cm", "60%"),
                  cond="同 P5：5 个场景、600 条换人 / 抢话。",
                  lim=f"SRP-PHAT 上结论相反（3 麦 12 cm {R(rm_srp['3mic_12cm'])}%，4 麦 9 cm {R(rm_srp['4mic_9cm'])}%），所以只算部分支持。"))
    S.append(card("P8", "sim", "ok", "我们的会议室仿真：4 麦、6 麦线阵改变孔径",
                  "我们的仿真", "", "结果文件：code/ssl_baseline/out/array_study2_count_aperture.csv",
                  f"4 麦孔径 6 → 10.5 → 17.5 cm：GEVD-MUSIC <b>{R(G('4麦线阵 6cm'))} → {R(G('4麦线阵 10.5cm'))} → {R(G('4麦线阵 17.5cm'))}%</b>；"
                  f"6 麦 10.5 → 17.5 cm：<b>{R(G('6麦线阵 10.5cm'))} → {R(G('6麦线阵 17.5cm'))}%</b>。同为 17.5 cm 时 4 → 6 麦只多 {R(G('6麦线阵 17.5cm') - G('4麦线阵 17.5cm'))} 个点。"
                  f"SRP-PHAT 只变 {R(Sg('6麦线阵 17.5cm') - Sg('6麦线阵 10.5cm'))}–{R(Sg('4麦线阵 17.5cm') - Sg('4麦线阵 6cm'))} 个点。",
                  img("c_pl_aperture.png", "我们的仿真：0.5 s 判决", "64%"),
                  cond=f"会议室，阵列离墙 8 cm，RT60 {' / '.join(str(r) for r in rts)} s × 4 种条件（换人、抢话、远端扬声器、空调噪声）× 每种 {ntr} 次。",
                  lim="仿真；孔径收益主要在 GEVD-MUSIC 这类子空间方法上，SRP-PHAT 对孔径不敏感。"))
    S.append(card("P9", "our", "ok", "我们测公开实录：只有 2 麦时间距不是越大越好",
                  "数据：RealMAN（5 个房间）、LOCATA DICIT（1 个房间）", "", "结果文件：code/ssl_baseline/out/realman_sub_2mic_*.json、locata_sub_2mic_*.json",
                  f"RealMAN：6 cm 最好（<b>{R(rm['2mic_6cm'])}%</b>），15 cm 降到 {R(rm['2mic_15cm'])}%；LOCATA：8 cm 最好（<b>{R(lo['8cm'])}%</b>），16 cm 降到 {R(lo['16cm'])}%。"
                  "间距大时假方向的起始频率低（6 cm → 2.9 kHz，16 cm → 1.1 kHz），所以大孔径要靠多个麦把中间填上。",
                  img("c_pl_spacing.png", "我们的评测：GEVD-MUSIC，0.5 s 判决", "70%"),
                  cond="RealMAN 600 条换人 / 抢话；LOCATA 451 条（实录单 / 多声源 + 叠加换人 / 抢话）。",
                  lim="经典方法；LOCATA 只有一个房间。"))

    # ---- ④ 安装位置 ----
    S.append(head("④ 安装位置", "安装位置：贴墙让自由场模型系统性偏差；装得比人嘴高，线阵会把方位拉向正前方", 2,
                  [("9.1–9.3° → 1.2–1.5°", "Stefanakis 实录：贴墙 4 麦，自由场 vs 计入墙面反射（P10）", "ok"),
                   (f"{eb[0]:.1f}° / {eb[1]:.1f}° / {eb[2]:.1f}°", "几何：下边框 / 65、86 英寸上边框，人在 60°、1.5 m（P11）", "ok"),
                   (f"{fw[0][0]:.0f}% → {fw[0][1]:.0f}%", "我们的仿真：前墙改吸声，下边框 6 麦线阵（P11）", "ok")],
                  "经典方法：自由场导向矢量不含墙面镜像，声源越偏离正前方偏差越大，把墙面镜像写进导向矢量可修正（P10）；神经网络：训练数据含前墙即可学到。仰角：两类方法从横向线阵都只能得到与轴线的夹角，补偿要用摄像头人脸仰角等额外信息。",
                  "只看测向，下边框更准；装上边框要用人脸仰角补偿。最终位置还取决于扬声器位置和结构【待确认】。前墙反射躲不开，进训练数据（网络）或进导向矢量（经典方法）。",
                  "硬件定下安装位置后，按该位置重做仿真并录实录。"))
    S.append(card("P10", "lr", "ok", "Stefanakis &amp; Mouchtaris：4 麦圆阵贴墙，真实办公室录音",
                  "N. Stefanakis, A. Mouchtaris. <i>Direction of Arrival Estimation in front of a Reflective Plane Using a Circular Microphone Array</i>. EUSIPCO 2016",
                  URL["stef"], "第 5 页 · 表 I；第 4 页 · 图 4 与右栏；第 3 页 · 图 2 与右栏",
                  "单人平均误差：自由场模型 <b>9.34° / 9.12°</b>（MF / MVDR），把墙面反射写进模型后 <b>1.50° / 1.24°</b>；两人同时说 10.9–13.8° vs 2.3–4.1°，三人 13.0–14.6° vs 4.5–6.2°。",
                  img("t_stef_t1.png", "原文表 I：实录平均误差（红框：单人）", "40%") + img("f_stef_fig4.png", "原文图 4：阵列贴着石膏板墙", "42%")
                  + img("q_stef_setup.png", "第 4 页右栏：实录设置", "49%") + img("q_stef_a.png", "第 3 页右栏：图 2 说明", "49%")
                  + img("f_stef_fig2.png", "原文图 2（仿真）：蓝色 × 为自由场模型，偏离 0° 越远越偏离对角线", "49%"),
                  zh="（图 2）结果清楚表明，基于传统导向矢量的两种方法在定位上系统性失败，声源越偏离 0° 越明显。（实录）实录用与仿真相同的圆阵；该圆阵原设计 8 个传感器，实验只用其中 4 个。实验在 2.9 × 4.4 × 2.8 m 的小办公室进行，RT60 约 0.3 s，圆阵中心位于 [0.063 2 0.6] m，与石膏板墙相切。",
                  cond="4 麦圆阵，半径 4.9 cm，阵心离墙 6.3 cm；6 人（3 男 3 女）坐在约 1.25 m 处，±75° 内 17 个方向。MF / MVDR 用自由场导向矢量，MF* / MVDR* 加入墙面镜像。",
                  lim="圆阵平放在约 0.6 m 高的桌面上，不是屏幕边框上的线阵；6 麦线阵装在屏幕边框上的测向论文没有找到。"))
    S.append(card("P11", "sim", "ok", "我们的几何计算与会议室仿真：上 / 下边框与前墙",
                  "我们的计算与仿真", "", "结果文件：code/ssl_baseline/out/screen_placement_summary.json、followup_h_summary.txt",
                  f"几何：人在 60°、水平 1.5 m，下边框偏 {eb[0]:.1f}°，65 / 86 英寸上边框偏 <b>{eb[1]:.1f}° / {eb[2]:.1f}°</b>。"
                  f"仿真：6 麦线阵上边框 {R(pl['top65'])}% / {R(pl['top86'])}%（65 / 86 英寸），下边框 <b>{R(pl['bot'])}%</b>；"
                  f"前墙改成吸声后，下边框线阵 {fw[0][0]:.1f}% → <b>{fw[0][1]:.1f}%</b>，6 麦环形 {fw[1][0]:.1f}% → {fw[1][1]:.1f}%。",
                  img("c_pl_mount.png", "左：几何计算；中、右：我们的仿真，SRP-PHAT 开口后 0.5 s", "100%"),
                  cond=f"几何：sin(测得角) = sin(方位) · cos(仰角)，嘴高 1.2 m，屏幕下沿离地 0.9 m，65 / 86 英寸屏高 0.82 / 1.07 m。仿真：空调噪声条件，每种屏幕 {pl['n']} 次；前墙对照 120 间会议室。",
                  lim="仿真；前墙吸声同时让整体混响变短，差值包含两部分。"))

    # ---- ⑤ 坐标误差 ----
    S.append(head("⑤ 坐标误差", "坐标误差：几毫米就让 SRP-PHAT 掉 3–7 个点；固定阵列训练的网络在 1 cm 以内基本不掉，再大明显变差", 2,
                  [("−3.1 ~ −6.7 个点", "Chakrabarty：中间两麦移 5 / 3 mm，SRP-PHAT（P12）", "ok"),
                   ("±1.6 个点内", "同一实验，CNN 的变化（P12）", "ok"),
                   ("≤ 1 cm", "Kowalk：固定阵列训练的网络对坐标偏差的容限（P13）", "ok")],
                  "经典方法直接用坐标算理论时延，坐标错就是时延错；神经网络从数据学，几毫米的偏差只是输入的局部扰动，但超过约 1 cm 也会明显变差。",
                  "结构公差【判断】：用经典方法时，端点麦位置按毫米级控制（孔径由端点麦决定；角度方差 ∝ 1 / d²，最长麦对影响最大，P17）；用神经网络时，训练数据加 ±几毫米坐标扰动。量产前按实际孔位标定坐标。",
                  "实测装配公差超过 1 cm，或标定后经典方法仍明显掉点。"))
    S.append(card("P12", "ls", "ok", "Chakrabarty &amp; Habets 表 4：4 麦线阵，中间两麦移 5 mm、3 mm",
                  "S. Chakrabarty, E. A. P. Habets. <i>Broadband DOA Estimation Using Convolutional Neural Networks Trained with Noise Signals</i>. IEEE WASPAA 2017",
                  URL["chak"], "第 4 页 · 表 4 与 5.4 节；第 3 页 · 5.1 节",
                  "SRP-PHAT 逐帧准确率掉 <b>3.1–6.7 个点</b>（如 38.4% → 33.7%）；CNN 变化在 <b>±1.6 个点</b>内（括号内为扰动后）。",
                  img("t_chak_t4.png", "原文表 4（红框：SRP-PHAT，括号内为坐标扰动后）", "49%") + img("q_chak.png", "5.4 节", "49%")
                  + img("q_chak2.png", "5.4 节（接右栏）", "49%") + img("q_chak_setup.png", "5.1 节：阵列", "49%"),
                  zh="把 4 元均匀线阵中间两个麦克风沿阵列轴向反向分别移动 5 mm 和 3 mm……对比括号内外的数值可以看出，CNN 方法对这类扰动比 SRP-PHAT 更稳健。主要原因是 SRP-PHAT 定位需要准确知道阵列几何，而对本文方法，扰动只造成输入相位图的局部失真，CNN 因权值共享对此稳健。",
                  cond="仿真两个房间（RT60 0.45 / 0.53 s），SNR 5 / 15 dB；4 麦线阵、间距 3 cm；按 5° 分类逐帧算准确率。",
                  lim="仿真；只测了一种扰动；SRP-PHAT 本身准确率低（22–38%）。"))
    S.append(card("P13", "ls", "ok", "Kowalk 等 图 5：5 麦阵列坐标偏离训练几何",
                  "U. Kowalk, S. Doclo, J. Bitzer. <i>Geometry-Aware DoA Estimation Using a Deep Neural Network with Mixed-Data Input Features</i>. IEEE ICASSP 2023",
                  URL["kow"], "第 4 页 · 图 5 与 4.4 节；第 3 页 · 4.1 节、图 3",
                  "按固定几何训练的三种网络（CNN、FC<sub>full</sub>、FC<sub>max</sub>）：坐标偏差到约 1 cm 基本不掉，更大明显变差（图 5 读图约数：2 cm 时准确率约 65–75%，4 cm 时约 15–35%）；把坐标作为输入的网络（FC<sub>GA</sub>）几乎不受影响。",
                  img("f_kow_fig5.png", "原文图 5：准确率随坐标偏差（横轴，米）", "49%") + img("q_kow.png", "4.4 节", "49%")
                  + img("q_kow_setup.png", "4.1 节：阵列", "49%") + img("f_kow_fig3.png", "原文图 3：5 麦弧形阵", "40%"),
                  zh="从图 3 的阵列出发，让麦克风坐标向各个方向偏离：每一步 1 cm，所有麦克风偏离量相同、方向各自随机。……其次，偏差在约 0.01 m 以内时，基线网络性能没有明显下降；更大的偏差则导致性能大幅下降。",
                  cond="仿真，T60 0.5 s，SNR 20 dB，每个偏差 10⁴ 次；准确率容限 5°；5 麦弧形阵宽 40 cm、深约 15 cm。",
                  lim="仿真；原文没有说明 SRP-PHAT、MUSIC 在该实验中用的是偏差前还是偏差后的坐标（图中两条线基本不变），所以不用它比较经典方法。"))

    # ---- ⑥ 换阵列 / 换安装 ----
    S.append(head("⑥ 换阵列 / 换安装", "换阵列或换安装：固定阵列训练的网络要按最终摆法重训；阵列可变训练、把坐标作输入可以缓解，但 2026 年两篇新论文在实录和复现中都没有超过经典方法", 2,
                  [("87.0% vs 87.1%", "RealMAN 实录：静止说话人，固定阵列 vs 阵列可变训练（P14）", "ok"),
                   ("85.4% → 78.8%", "同上，移动说话人：阵列可变版少约 7 个点（P14）", "mid"),
                   (f"{ip2[(45, 'N IPDnet2')]:.0f}–{ip2[(0, 'N IPDnet2')]:.0f}%", "官方预训练模型直接用到贴墙会议室仿真（P16）", "ok"),
                   ("6.97° vs 5.03°", "GAMF 实录 6 麦：跨阵列网络 vs 解析匹配（P20）", "ok"),
                   ("9.8° vs 1.47°", "Heikkinen 复现 Kowalk 的坐标输入网络 vs 原文（P21）", "bad")],
                  "经典方法换阵列只需改坐标；神经网络把阵列几何和安装环境学进了权重，换任何一项都要重训或专门训练。",
                  "按最终 6 麦线阵和中屏安装环境（前墙、屏幕高度）生成训练数据；不直接用别的阵列上训练好的模型。阵列可变训练留作多机型复用的备选。",
                  "需要一个模型适配多种机型时，改用阵列可变训练或坐标输入。"))
    S.append(card("P14", "lr", "mid", "RealMAN 表 6：没见过的 5 麦线阵，固定阵列 vs 阵列可变训练",
                  "B. Yang, C. Quan, Y. Wang 等 <i>RealMAN: A Real-Recorded and Annotated Microphone Array Dataset for Dynamic Speech Enhancement and Localization</i>. NeurIPS 2024（数据集与基准）",
                  URL["realman"], "第 10 页 · 表 6 与 4.3 节",
                  "只用测试阵列训练的 IPDnet：静止 <b>87.0%</b> / 3.0°、移动 <b>85.4%</b> / 3.1°；用随机 2–8 麦子阵训练（排除所有 5 麦等间距线阵）的阵列可变版：静止 <b>87.1%</b> / 2.4°、移动 <b>78.8%</b> / 3.7°。",
                  img("t_rm_t6.png", "原文表 6（5° 内准确率 / 平均误差）", "42%") + img("q_rm_va.png", "4.3 节", "56%"),
                  zh="设一个测试阵列：5 通道等间距线阵（麦克风 11、3、0、7、12）。阵列可变网络用随机选出的 2–8 通道子阵训练，排除所有 5 通道等间距线阵。……与用测试阵列训练的固定阵列网络相比，确有一定性能损失，但损失相对较小。",
                  cond="真实录音；测试阵列 5 麦线阵；5° 容限。",
                  lim="训练子阵最多 8 麦（只影响训练，测试阵列在 6 麦以内）；只有一种测试阵列。"))
    S.append(card("P15", "ls", "ok", "Kowalk 等 表 2：每次换一种随机 5 麦几何",
                  "同 P13", URL["kow"], "第 4 页 · 表 2 与 4.4 节",
                  "把麦克风坐标也作为网络输入（FC<sub>GA</sub>）：平均误差 <b>1.47°</b>、5° 内 <b>96.1%</b>；SRP-PHAT 2.44° / 93.5%，MUSIC 2.69° / 86.0%。",
                  img("t_kow_t2.png", "原文表 2（红框：坐标作输入的网络）", "45%") + img("q_kow2a.png", "4.4 节", "49%")
                  + img("q_kow2b.png", "4.4 节（接右栏）", "49%"),
                  zh="做了 10⁴ 次仿真，每次用一种不同的二维阵列几何，坐标均匀分布，宽和深最大 0.4 m……所提几何感知算法不仅能推广到没见过的阵列几何，而且在平均误差和准确率上都优于经典基线（SRP-PHAT、MUSIC）。",
                  cond="仿真，T60 0.5 s，SNR 20 dB，单声源，坐标准确已知。",
                  lim="仿真、单声源；前提是坐标准确已知。"))
    S.append(card("P16", "sim", "ok", "官方预训练 IPDnet2-Small 直接用在我们的贴墙会议室仿真上",
                  "我们的仿真；模型来自 IPDnet2 官方发布（RealMAN 训练）", URL["ipdnet2"],
                  "结果文件：code/ssl_baseline/out/meeting_ipdnet2_rot0_summary.json、meeting_ipdnet2_rot45_summary.json",
                  f"按模型原阵列几何（半径 3 cm 圆周 4 麦 + 中心）放到贴墙会议室：两种安装角下误差 ≤ 10° 的比例 <b>{ip2[(0, 'N IPDnet2')]:.1f}% / {ip2[(45, 'N IPDnet2')]:.1f}%</b>，同条件 SRP-PHAT {ip2[(0, 'S SRP-PHAT')]:.0f}% / {ip2[(45, 'S SRP-PHAT')]:.0f}%。",
                  cond="RT60 0.3 / 0.6 s × 4 种条件，每种 100 次；0.5 s 判决。",
                  lim="RealMAN 录制时阵列放在房间中间的支架上，与贴墙安装同时存在朝向和环境两处不匹配，分不开各自的影响。"))
    S.append(card("P20", "lr", "ok", "Jin 等（GAMF）表 2：跨阵列网络在 6 麦实录上不如解析匹配",
                  "同 P19", URL["gamf"], "第 4 页 · 表 2（截图见 P19）、3.4 节",
                  "6 麦 LOCATA 实录三维平均误差：跨阵列学习匹配 GAMF-L <b>6.97°</b>，解析 ATF 匹配 <b>5.03°</b>、GSRP 6.62°；两者融合 5.23°。作者结论：静止单声源实录上，物理匹配占优；学习匹配的优势在强噪声、强混响仿真中。",
                  img("q_gamf.png", "3.4 节：6 麦时解析分支略好于融合版，学习版在两个子集上都落后于解析匹配", "60%"),
                  zh="6 麦时，解析分支略优于 GAMF-H。GAMF-L 优于重新训练的 PhaseCoder，但在两个子集上都落后于解析匹配。",
                  cond="训练：仿真 3–8 麦（点麦与刚性球），共 60 万场景；测试：LOCATA 实录。",
                  lim="预印本，未经同行评审；只有静止单声源实录；机器人头阵列。"))
    S.append(card("P21", "ls", "bad", "Heikkinen 等 表 1、表 2：复现坐标输入网络误差 9.8°（原文 1.47°）；跨阵列网络单声源不如 MUSIC",
                  "M. Heikkinen, A. Politis, K. Drossos, T. Virtanen. <i>Neural Array-Generic Direction-of-Arrival Estimation Exploiting Array Transfer Functions</i>. arXiv 2608.09425（2026）",
                  URL["hei"], "第 3 页 · 表 1；第 4 页 · 表 2 与第 4 节",
                  "按 Kowalk 等（P15）的仿真设置复现其坐标输入网络 FCGA：平均误差 <b>9.8°</b>（原文 1.47°），MUSIC <b>1.5°</b>；作者自己的跨阵列网络 4.0°。"
                  "三维、混响加噪声、单声源：跨阵列网络 22.9° vs MUSIC 8.4°；在没见过的手机型 4 麦阵列上 27.4°，只用这一种阵列训练 20.6°。",
                  img("t_hei_t1.png", "原文表 1（红框：复现的 FCGA）", "40%") + img("t_hei_t2.png", "原文表 2（红框：单声源平均误差）", "58%")
                  + img("q_hei_fcga.png", "第 4 节：与 FCGA 原文差距", "49%"),
                  zh="FCGA 原文在类似评测上报告了更好的结果（平均误差 1.47°，准确率 96.1%），差异可能来自数据集或实现细节。总体上，所提方法在单声源二维设置下表现良好、具有竞争力，但没有超过 MUSIC。",
                  cond="仿真：二维按 FCGA 设置（8 kHz、阵列在 0.4 × 0.4 m 内随机）；三维 4 麦、RT60 0.23–0.8 s、扩散噪声。",
                  lim="仿真；复现差距原因作者未查明。对 P15 是削弱：坐标输入网络的优势尚未被独立复现。"))

    # ---- 附 1：2 麦与耳机 ----
    S.append(head("附 1 · 2 麦与耳机", "2 麦只能可靠分左右，前后会混淆；耳机上的双耳网络在真实餐厅录音中正前方好、侧向差", 2,
                  [("16.9° → 30.1° / 42.9°", "Wilkins 实录：4 通道 vs 双耳 / 立体声 2 通道（Q1）", "ok"),
                   ("22% / 48%", "正前方声源被判成正后方：双耳 / 立体声（4 通道 0%）（Q1）", "ok"),
                   ("0.84 / 0.32", "双耳助听器网络实录：正前方 vs 侧向 F1（Q2）", "mid"),
                   (f"{R(rm['2mic_6cm'])}% / {R(lo['8cm'])}%", "2 麦间距 6–8 cm 最好：RealMAN / LOCATA（P9）", "ok")],
                  "2 麦只有一个时延，只能得到与两麦连线的夹角，前后对称；经典 GCC-PHAT 即可出 demo。网络可用头部 / 设备遮挡造成的强度差分前后，但要用实测传递函数训练。",
                  "会议中屏：2 麦只作低成本对照（只看前方 180°，无前后问题）。耳机 demo：两耳各 1–2 麦，前后用摄像头辅助判断【判断】。",
                  "有了耳机样机实录，以实录结果为准。"))
    S.append(card("Q1", "lr", "ok", "Wilkins 等 表 2、图 1：同一批实录，4 通道 vs 2 通道",
                  "J. Wilkins, M. Fuentes, L. Bondi 等 <i>Two vs. Four-Channel Sound Event Localization and Detection</i>. DCASE 2023 Workshop",
                  URL["wil"], "第 3 页 · 表 2、图 1",
                  "同一模型、同一测试集：定位误差 4 通道 FOA <b>16.9°</b>，双耳 2 通道 <b>30.1°</b>，立体声 2 通道 <b>42.9°</b>。正前方声源被判到正后方：FOA 0%，双耳 22%，立体声 48%；左右判断三者相近（判对左 0.63–0.79、右 0.90–0.93）。",
                  img("t_wil_t2.png", "原文表 2（红框：定位误差 LE）", "42%") + img("f_wil_fig1.png", "原文图 1：真实象限 vs 判出象限（行：前 / 后 / 左 / 右）", "100%"),
                  zh="（表 2）从 FOA 到双耳再到立体声，SELD 模型整体性能下降。（图 1）FOA 模型几乎能完美区分前后，而双耳和立体声中前后经常混淆。",
                  cond="STARSS22 真实录音（DCASE 2022 开发测试集）+ 合成训练数据；SELD 基线模型 60 万参数。",
                  lim="双耳 / 立体声由 4 通道 FOA 转换得到，不是真实 2 麦录音；任务是 13 类声音事件，不只语音。"))
    S.append(card("Q2", "lr", "mid", "Jazaeri 等 表 2：双耳助听器 CRNN，合成训练、真实餐厅录音测试",
                  "F. Jazaeri, F. Grondin, H. Kamkar-Parsi, M. Bouchard. <i>Multi-Speaker DOA Estimation in Binaural Hearing Aids using Deep Learning and Speaker Count Fusion</i>. arXiv 2509.21382（2025）",
                  URL["ha"], "第 4 页 · 表 2；第 3 页 · 3.1 节、2.1 节",
                  "只用实测头部传递函数合成的数据训练：真实餐厅 / 咖啡馆 2–4 人对话，正前方 F1 <b>0.84</b>、斜前 0.73、侧向 <b>0.32</b>（平均 0.63）；实验室小房间 0.70 / 0.79 / 0.77。输入 3 路：本侧前后两麦 + 对侧前麦。",
                  img("t_ha_t2.png", "原文表 2（红框：基线 CRNN）", "100%") + img("q_ha_data.png", "3.1 节：训练与测试数据", "49%"),
                  zh="训练数据由 TIMIT 语音与多款 WS Audiology 耳背式双耳助听器（每侧 2 麦）的头部脉冲响应卷积生成……评测用真实双耳录音：(i) 餐厅和咖啡馆里 2–4 人的对话，带自然噪声；(ii) 实验室小房间 1–3 人、方向已知。",
                  cond="−10° 到 105° 按 5° 分 24 类；F1 按区域统计，左右两只助听器合并。",
                  lim="F1 口径，没有角度误差；助听器厂商的设备与传递函数，换耳机外形要重测；侧向差的原因作者未展开。"))
    return "".join(S)


CSS = be.CSS + """
.one{background:#eaf2f8;border-left:5px solid #134074;border-radius:4px;padding:7px 10px;margin:0 0 10px;font-size:10.5pt}
.note{font-size:9pt;color:#4a5866;margin:4px 0 0}
.cover0{break-after:page}
.keep{break-inside:auto}
.sec{break-inside:avoid}
.card{break-inside:auto}
.ch,.point,.cite,.zh,.cond,.lim,figure,.tiles,.plan{break-inside:avoid}
"""


def main():
    os.makedirs(EV, exist_ok=True)
    body = build()
    doc = (f"<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'><title>会议中屏：麦克风摆放六因素与原文证据</title>"
           f"<style>{CSS}</style></head><body>{body}</body></html>")
    tmp = os.path.join(ROOT, "_build", "web", "_print_placement.html")
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(doc)
    js = ("const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage();"
          "await p.goto('file://'+process.argv[1],{waitUntil:'networkidle'});"
          "await p.pdf({path:process.argv[2],printBackground:true,preferCSSPageSize:true,outline:true,tagged:true,displayHeaderFooter:true,"
          "headerTemplate:'<span></span>',footerTemplate:'<div style=\"font-size:8px;color:#888;width:100%;text-align:center\"><span class=pageNumber></span> / <span class=totalPages></span></div>'});"
          "await b.close();})();")
    subprocess.run(["node", "-e", js, tmp, OUT], check=True)
    os.remove(tmp)
    print("pdf:", OUT)


if __name__ == "__main__":
    main()
