"""会议中屏技术方案附录 2.7–2.11（竞品完整表）：从竞品详表 xlsx 生成完整竞品表，写进方案文档两个标记之间。

用法：python _build/build_competitor_appendix.py
输入：01_场景一_摄像头声源定位/竞品调研/会议产品竞品详表_麦数距离痛点.xlsx
输出：01_场景一_摄像头声源定位/会议中屏声源定位与波束_技术方案.md 中
      <!-- 竞品完整表开始 --> 与 <!-- 竞品完整表结束 --> 之间的内容
"""
from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parents[1]
XLSX = ROOT / "01_场景一_摄像头声源定位" / "竞品调研" / "会议产品竞品详表_麦数距离痛点.xlsx"
DOC = ROOT / "01_场景一_摄像头声源定位" / "会议中屏声源定位与波束_技术方案.md"
RENAME = [
    ("与 mentor 12-08 结论一致：", "与本方案一致："),
    ("mentor 记得的“约 10°”可能出自讯飞", "常被引用的“约 10°”可能出自讯飞"),
    ("mentor 规划转引", "内部规划资料转引"),
    ("mentor PPT 转述", "内部调研材料转述"),
    ("mentor PPT", "内部调研材料"),
    ("mentor《", "内部调研《"),
]
BEGIN, END = "<!-- 竞品完整表开始 -->", "<!-- 竞品完整表结束 -->"


def cell(v):
    s = "" if v is None else str(v)
    s = s.replace("\r", "").replace("\n", "；").replace("|", "/").strip()
    for a, b in RENAME:  # 内部沟通的称呼不进交付文档
        s = s.replace(a, b)
    assert "mentor" not in s.lower(), s
    return s or "—"


def table(header, rows):
    out = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    out += ["| " + " | ".join(cell(v) for v in r) + " |" for r in rows]
    return "\n".join(out)


def rows(ws):
    data = [r for r in ws.iter_rows(values_only=True) if any(v is not None for v in r)]
    return data[0], data[1:]


def main():
    wb = openpyxl.load_workbook(XLSX, data_only=True)
    h, prod = rows(wb["产品详表"])
    ix = {k: i for i, k in enumerate(h)}
    t1 = [(r[ix["类别"]], r[ix["产品"]], r[ix["形态 / 屏幕"]], r[ix["麦克风数量"]], r[ix["阵列形态 / 安装位置"]],
           r[ix["宣称拾音距离"]], r[ix["距离口径"]], r[ix["来源编号"]]) for r in prod]
    t2 = [(r[ix["产品"]], r[ix["定位相关"]], r[ix["区域外人声 / 降噪"]], r[ix["跟人方式"]], r[ix["算力 / 芯片"]])
          for r in prod]
    ph, pain = rows(wb["痛点与对应"])
    gh, pat = rows(wb["孔位与算法（专利）"])
    sh, src = rows(wb["来源"])

    parts = [
        f"### 附录 2.7 逐款：麦数、摆放、拾音距离（{len(prod)} 款）",
        "",
        table(["类别", "产品", "形态 / 屏幕", "麦数", "阵列形态 / 安装位置", "宣称拾音距离", "距离口径", "来源"], t1),
        "",
        "### 附录 2.8 逐款：定位、区域外人声 / 降噪、跟人方式、芯片",
        "",
        table(["产品", "定位相关", "区域外人声 / 降噪", "跟人方式", "算力 / 芯片"], t2),
        "",
        f"### 附录 2.9 {len(pain)} 个痛点：证据与对我们的含义",
        "",
        table(list(ph), pain),
        "",
        "### 附录 2.10 孔位、孔径与定位流程：厂商专利",
        "",
        table(list(gh), pat),
        "",
        "### 附录 2.11 竞品来源（证据等级：A 官方原文；B 官方摘要 / 第三方托管原文；C 媒体稿 / 拆解 / 检索摘要）",
        "",
    ]
    parts += [f"- {cell(r[0])}（{cell(r[1])}）{cell(r[2])}：{cell(r[3])}" for r in src]
    block = "\n".join(parts)

    text = DOC.read_text(encoding="utf-8")
    a, b = text.index(BEGIN) + len(BEGIN), text.index(END)
    DOC.write_text(text[:a] + "\n\n" + block + "\n\n" + text[b:], encoding="utf-8")
    print(DOC, len(prod), "款")


if __name__ == "__main__":
    main()
