# -*- coding: utf-8 -*-
"""汇总"网络 + 摄像头一起训练"的结果（out/earbud_cam_*.json）→ out/earbud_cam.txt，并按事先定好的规则给出判断。

事先定好的规则（训练前写下，结果出来后不改）：同一大小的两次训练（两个种子）平均，
  ① 不给摄像头时不低于 GEVD-MUSIC 只用声音，且 ② 基准摄像头条件下不低于 GEVD-MUSIC + 唇动（同一批人脸抽样），
两条都满足才把"网络 + 摄像头"作为耳机 demo 的主方案；否则 demo 仍用 GEVD-MUSIC + 唇动。
"""
import glob, json, os, re
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    R = {}
    for f in sorted(glob.glob(os.path.join(ROOT, "out", "earbud_cam_*.json"))):
        r = json.load(open(f, encoding="utf-8"))["result"]
        R.setdefault(re.sub(r"_?seed\d+$", "", r["model"]), []).append(r)
    L = ["耳机：网络 + 摄像头一起训练（仿真；摄像头为模拟，测试集 S1–S4 各 500 个，误差 ≤10° 的比例，两次训练平均）"]
    for g, rs in R.items():
        m = lambda f: 100 * float(np.mean([f(r) for r in rs]))
        base = next(iter(rs[0]["加摄像头"]))
        no, gno = m(lambda r: r["只用声音"]["本网络（不给摄像头）"]), m(lambda r: r["只用声音"]["GEVD-MUSIC"])
        cam, gcam = m(lambda r: r["加摄像头"][base]["本网络"]), m(lambda r: r["加摄像头"][base]["GEVD-MUSIC + 唇动"])
        L += ["", f"{g}：{len(rs)} 次训练，参数 {rs[0]['params']}，训练 {rs[0]['n_train']} 个样本，每次约 {rs[0]['train_minutes']} 分钟",
              f"  不给摄像头：本网络 {no:.1f}%  GEVD-MUSIC {gno:.1f}%",
              f"  加摄像头（{base}）：本网络 {cam:.1f}%  GEVD-MUSIC + 唇动 {gcam:.1f}%"]
        for c in rs[0]["加摄像头"][base]["分场景"]:
            L.append(f"    {c[:2]}：本网络 {m(lambda r: r['加摄像头'][base]['分场景'][c]['本网络']):.1f}%  GEVD-MUSIC + 唇动 {m(lambda r: r['加摄像头'][base]['分场景'][c]['GEVD-MUSIC + 唇动']):.1f}%")
        L.append("  摄像头变差时：")
        for lv in list(rs[0]["加摄像头"])[1:]:
            L.append(f"    {lv}：本网络 {m(lambda r: r['加摄像头'][lv]['本网络']):.1f}%  GEVD-MUSIC + 唇动 {m(lambda r: r['加摄像头'][lv]['GEVD-MUSIC + 唇动']):.1f}%")
        ok = len(rs) >= 2 and no >= gno and cam >= gcam
        L.append(f"  按事先定的规则：{'满足，可作为 demo 主方案' if ok else ('只有 1 次训练，暂不判断' if len(rs) < 2 else '不满足，demo 仍用 GEVD-MUSIC + 唇动')}")
    s = "\n".join(L); print(s)
    open(os.path.join(ROOT, "out", "earbud_cam.txt"), "w", encoding="utf-8").write(s + "\n")


if __name__ == "__main__":
    main()
