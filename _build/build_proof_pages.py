# -*- coding: utf-8 -*-
"""结论 + 证明页（样张，会议中屏 3 页）：每页一个结论，中间是直接证明它的图，底部是证据强度与局限。

数字来源：
  RealMAN 麦数对比    code/ssl_baseline/out/realman_sub_*.json（我们在公开实录上测，经典方法 GEVD-MUSIC）
  IPDnet LOCATA 实录  IPDnet（TASLP 2024）表 V：LOCATA 机器人头 4 / 8 / 12 麦，5° 容限漏检率
  Liu 等              arXiv 2210.10265 表 IV、VIII：4 麦、孔径 8 cm、SNR 20 dB
  竞品摆法            01_场景一_摄像头声源定位/竞品调研/会议产品竞品详表（麦数·距离·痛点）.md
  测向方法            code/ssl_baseline/out/realman_eval.json、realman_eval_ft.json
  IPDnet2 计算量      IPDnet2（arXiv 2509.21900）表 1
输出：记录/阶段小结/结论与证明_样张（会议中屏）.pdf
运行：python _build/build_proof_pages.py
"""
import os
import html
import subprocess
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "记录", "阶段小结", "结论与证明_样张（会议中屏）.pdf")
FIG = os.path.join(ROOT, "_build", "web", "proof")

for f in ["Microsoft YaHei", "Noto Sans CJK SC", "WenQuanYi Zen Hei", "SimHei"]:
    if any(f == x.name for x in font_manager.fontManager.ttflist):
        plt.rcParams["font.family"] = f
        break
plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "font.size": 13,
                     "axes.titlesize": 14, "axes.titleweight": "bold", "axes.titlelocation": "left"})
NAVY, GREY, ORANGE, LIGHT = "#134074", "#b8c4d0", "#b85c00", "#eaf2f8"


def save(fig, name):
    os.makedirs(FIG, exist_ok=True)
    p = os.path.join(FIG, name)
    fig.savefig(p, dpi=200, bbox_inches="tight")
    plt.close(fig)
    return p


def bars(ax, labels, vals, hi, fmt="{:.0f}%", color_hi=NAVY):
    cols = [color_hi if i in hi else GREY for i in range(len(vals))]
    b = ax.bar(labels, vals, color=cols, width=0.62)
    for r, v in zip(b, vals):
        ax.text(r.get_x() + r.get_width() / 2, r.get_height(), fmt.format(v), ha="center", va="bottom", fontsize=14, fontweight="bold")
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)


# ---------- 图 ----------
def fig_mics():
    fig, (a, b) = plt.subplots(1, 2, figsize=(12, 4.2), gridspec_kw={"wspace": 0.35})
    bars(a, ["2 麦", "3 麦", "5 麦", "6 麦"], [38, 56, 67, 70], {3})
    a.set_title("真实录音 RealMAN：误差 ≤ 10° 的比例")
    a.set_xlabel("孔径 12 cm（6 麦为 15 cm）· 600 条换人 / 抢话", fontsize=11, color="#5a6675")
    a.set_ylim(0, 85)
    bars(b, ["4 麦", "8 麦", "12 麦"], [37.1, 25.1, 23.1], {1, 2}, fmt="{:.1f}%")
    b.set_title("真实录音 LOCATA（IPDnet 论文）：5° 内漏检率")
    b.set_xlabel("越低越好 · 机器人头阵列", fontsize=11, color="#5a6675")
    b.set_ylim(0, 45)
    return save(fig, "p_mics.png")


def fig_shape():
    fig, (a, b) = plt.subplots(1, 2, figsize=(12, 4.2), gridspec_kw={"wspace": 0.35, "width_ratios": [1.15, 1]})
    x = [0, 1]
    w = 0.34
    lin, ring = [2.6, 10.2], [2.1, 15.4]
    r1 = a.bar([i - w / 2 for i in x], lin, w, color=NAVY, label="线阵")
    r2 = a.bar([i + w / 2 for i in x], ring, w, color=ORANGE, label="环形")
    for r, v in list(zip(r1, lin)) + list(zip(r2, ring)):
        a.text(r.get_x() + r.get_width() / 2, v, f"{v}°", ha="center", va="bottom", fontsize=13, fontweight="bold")
    a.set_xticks(x, ["一人说话", "两人同时说"])
    a.set_title("同孔径 8 cm、4 麦：平均误差（Liu 等，论文仿真）")
    a.set_yticks([])
    a.spines["left"].set_visible(False)
    a.legend(frameon=False, loc="upper left")
    a.set_ylim(0, 19)
    b.barh(["环形", "线阵"], [1, 6], color=[ORANGE, NAVY], height=0.55)
    for y, v, t in [(0, 1, "1 款\n海信 MR6 系列（经销商推广文，C 级）"), (1, 6, "6 款\n视源专利、Yealink 专利、Newline TC65A\n小米会议扬声器、Logitech、华为 S3（判断）")]:
        b.text(v + 0.1, y, t, va="center", fontsize=12)
    b.set_xlim(0, 9.5)
    b.set_xticks([])
    b.spines["bottom"].set_visible(False)
    b.set_title("能看出摆法的带屏会议产品（款）")
    return save(fig, "p_shape.png")


def fig_method():
    fig, (a, b) = plt.subplots(1, 2, figsize=(12, 4.2), gridspec_kw={"wspace": 0.35, "width_ratios": [1.25, 1]})
    bars(a, ["SRP-PHAT", "GEVD-MUSIC", "小网络\n仿真训练", "小网络\n+ 实录微调"], [62, 70, 81, 87], {2, 3})
    a.set_title("真实录音 RealMAN 6 麦：误差 ≤ 10° 的比例")
    a.set_ylim(0, 100)
    names = ["IPDnet2-Tiny", "SRP-DNN", "IPDnet"]
    rel = [1, 38, 270]
    miss = [17.4, 18.6, 13.8]
    yb = b.barh(names[::-1], rel[::-1], color=[GREY, GREY, NAVY])
    b.set_xscale("log")
    b.minorticks_off()
    b.tick_params(axis="x", which="both", bottom=False, labelbottom=False)
    for r, v, m in zip(yb, rel[::-1], miss[::-1]):
        b.text(v * 1.15, r.get_y() + r.get_height() / 2, f"{v}×　漏检 {m}%", va="center", fontsize=12)
    b.set_xlim(0.6, 6000)
    b.set_xticks([])
    b.spines["bottom"].set_visible(False)
    b.set_title("计算量（相对 Tiny）与实录漏检率（论文）")
    return save(fig, "p_method.png")


PAGES = [
    dict(no="1", claim="用 6 麦：真实录音上，麦越多越准",
         sub="同样 12 cm 孔径，2 → 3 → 5 麦逐级提升；论文实录里 4 → 8 麦把 5° 内漏检从 37% 降到 25%。",
         fig=fig_mics, level=3,
         ev=["论文实录 · IPDnet（TASLP 2024）LOCATA", "我们测公开实录 · RealMAN 600 条"],
         lim="4 → 6 麦在 10° 口径下差别小；8 → 12 麦几乎不再提升，6 麦是成本与精度的折中"),
    dict(no="2", claim="倾向线阵：一人时与环形相当，两人时更准，竞品也多用线阵",
         sub="同孔径对比只有 1 篇论文（仿真）；屏幕安装条件下两者没有公开对比。",
         fig=fig_shape, level=2,
         ev=["论文仿真 · Liu 等（arXiv 2210.10265）", "竞品 / 专利 · 6 款线阵、1 款环形"],
         lim="中屏量产机孔位都未公开；装上边框时线阵须用人脸高度补偿仰角"),
    dict(no="3", claim="测向用神经网络：真实录音上比经典方法高 11–25 个点",
         sub="当前原型用我们的小网络（87%）；主候选 IPDnet2-Tiny 计算量是同类的 1/38–1/270，需在我们的阵列上重训后对比。",
         fig=fig_method, level=2,
         ev=["我们测公开实录 · RealMAN 600 条", "论文实录 · IPDnet2（arXiv 2509.21900）"],
         lim="RealMAN 说话人为音箱播放；IPDnet2 在我们阵列上还没有结果"),
]

LV = {3: ("强", "#1f7a6e"), 2: ("中", "#c98a00"), 1: ("弱", "#b23a3a")}

CSS = """
@page{size:297mm 167mm;margin:0}
body{margin:0;font-family:"Microsoft YaHei","Noto Sans CJK SC",sans-serif;color:#14202e}
.pg{width:297mm;height:167mm;box-sizing:border-box;padding:9mm 12mm 7mm;break-after:page;display:flex;flex-direction:column}
.pg:last-child{break-after:auto}
.top{display:flex;align-items:flex-start;gap:12px}
.no{background:#134074;color:#fff;font-weight:700;font-size:18px;border-radius:50%;width:34px;height:34px;display:flex;align-items:center;justify-content:center;flex:none;margin-top:2px}
.claim{font-size:27px;font-weight:700;line-height:1.25}
.sub{font-size:14px;color:#4a5866;margin:4px 0 0}
.fig{flex:1;display:flex;align-items:center;justify-content:center;min-height:0}
.fig img{max-width:100%;max-height:100%}
.foot{display:flex;gap:10px;align-items:center;font-size:13px;border-top:2px solid #134074;padding-top:6px}
.lv{color:#fff;font-weight:700;border-radius:6px;padding:2px 10px;white-space:nowrap}
.ev{background:#eaf2f8;border-radius:6px;padding:2px 10px;white-space:nowrap}
.lim{color:#8a2b2b;margin-left:auto;text-align:right}
"""


def build():
    out = []
    for p in PAGES:
        img = p["fig"]()
        lab, col = LV[p["level"]]
        ev = "".join(f'<span class="ev">{html.escape(e)}</span>' for e in p["ev"])
        out.append(f'<div class="pg"><div class="top"><div class="no">{p["no"]}</div><div><div class="claim">{html.escape(p["claim"])}</div>'
                   f'<div class="sub">{html.escape(p["sub"])}</div></div></div>'
                   f'<div class="fig"><img src="file://{img}"></div>'
                   f'<div class="foot"><span class="lv" style="background:{col}">证据{lab}</span>{ev}<span class="lim">局限：{html.escape(p["lim"])}</span></div></div>')
    return f"<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'><style>{CSS}</style></head><body>{''.join(out)}</body></html>"


def main():
    tmp = os.path.join(ROOT, "_build", "web", "_print_proof.html")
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
