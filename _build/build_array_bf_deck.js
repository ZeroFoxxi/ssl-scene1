// 会议中屏麦克风阵列与波束（mentor 12-01 / 12-02 任务）：数量（2 / 4 / 6 麦）、摆放位置与形态、波束方向（固定 / 可转向）。
// 数字全部读自 code/ssl_baseline/out/：bf_array_geometry.json（自由场）、screen_placement_summary.json（③ 摆放，房间仿真）、
//   beam_steering_summary.json / beam_steering_angle.json（研究 A 波束怎么转，含麦克风误差）、bf_compute.json（计算量估算）、bf_highfreq_elevation.json（研究 C）。
// 图来自 figures/（plot_bf_array_geometry.py、plot_screen_placement.py、plot_beam_steering.py、_build/make_array_bf_figures.py）。
// 风格按 CLAUDE.md（12-02）：简洁、重点突出、图标与示意图；颜色含义固定——环形 青绿、上边框 深蓝、下边框 钢蓝、两端 灰、端射 琥珀、回声 / 风险 红、自适应 橙。
// 运行：python _build/make_array_bf_figures.py && node _build/build_array_bf_deck.js
const path = require("path");
const fs = require("fs");
const S = require("./deck_style")("会议中屏麦克风阵列与波束");
const { p, C, T, cell, bold, ctr, table, newSlide, key, para, hbars, save } = S;
const REPO = path.join(__dirname, "..");
const OUT = path.join(process.env.OUT_DIR || path.join(REPO, "01_场景一_摄像头声源定位", "方案选型"), "会议中屏麦克风阵列与波束.pptx");
const FIG = (n) => path.join(REPO, "figures", n);
const AB = (n) => path.join(REPO, "figures", "array_bf", n);
const OUTD = path.join(REPO, "code", "ssl_baseline", "out");
const J = (n) => JSON.parse(fs.readFileSync(path.join(OUTD, n), "utf-8"));
const PL = J("screen_placement_summary.json"), BF = J("bf_array_geometry.json").results, BS = J("beam_steering_summary.json"),
  ANG = J("beam_steering_angle.json"), CMP = J("bf_compute.json").rows, HE = J("bf_highfreq_elevation.json"), BC = J("bf_beam_count.json"), FI = J("bf_fi_highband.json");
const pe = (arr, band, e) => FI._pointing[`${arr}|${band}|${e}`].mean;
const bc = (grp, name) => BC[grp].find((r) => r.name === name);
const pngRatio = (f) => { const b = fs.readFileSync(f); return b.readUInt32BE(20) / b.readUInt32BE(16); };    // 高 / 宽
const img = (s, f, x, y, w) => s.addImage({ path: f, x, y, w, h: w * pngRatio(f) });
const P = (cfg) => PL["全部|" + cfg];
const PS = (size, cfg) => PL[size + "|" + cfg];
const f1 = (v) => (Math.round(v * 10 + 1e-9) / 10).toFixed(1);
const sg = (v) => (v >= 0 ? "+" : "−") + f1(Math.abs(v));
const pc = (v) => `${Math.round(100 * v)}%`;
const COL = { ring: "2A9D8F", top: "134074", bot: "5B8DB8", ends: "8C96A3", endfire: "E9A23B", red: "C0392B", screen: "134074", bar: "5B8DB8", ada: "E08E0B" };
const RING6 = "摄像头模组 · 6 麦环形 r5 cm", RING4 = "摄像头模组 · 4 麦小环 r5 cm", TOP6 = "上边框 · 6 麦线阵 17.5 cm", TOP4 = "上边框 · 4 麦线阵 17.5 cm",
  BOT6 = "下边框 · 6 麦线阵 17.5 cm", BOT4 = "下边框 · 4 麦线阵 17.5 cm", END6 = "两端 · 6 麦", END4 = "两端 · 4 麦", EF4 = "摄像头模组 · 4 麦端射 4.5 cm",
  BOT2 = "下边框 · 2 麦 6 cm", EF2 = "摄像头模组 · 2 麦端射 2.5 cm";
const g = (cfg, beam, k) => P(cfg)[`g[${beam}][${k}]`];
const steerG = (cfg, k) => g(cfg, P(cfg).form === "端射" ? "固定朝前 SD0" : "可转向 SD0", k);
// 研究 A（含麦克风误差、长桌 + 小会议室 120 个房间）
const A = (arr, m, k) => BS.A1["全部|" + arr][m][k].mean;
const Adoa = (arr, c) => BS.A1["全部|" + arr]["_测向" + c]["≤10°"];
const A2 = (cond, arr, m) => BS.A2[`全部|${cond}|${arr}`][m];
const ang = (arr, nm, bin) => ANG[`${arr}|${nm}|${bin}`];
const angGain = (arr, nm, bin) => ang(arr, nm, bin)["转"] - ang(arr, nm, bin)["不转"];
const cmp = (M, k) => CMP.find((r) => r.M === M)[k];
const ST1 = "合计 · 阶段一（5 个固定波束 + 测向 + 每麦回声消除）", ST2 = "合计 · 阶段二（再加 MVDR）";
const tag = (n) => (/模组|摄像头/.test(n) ? "① " : /上边框/.test(n) ? "② " : /下边框/.test(n) ? "③ " : /两端/.test(n) ? "④ " : "") + n;   // 与位置示意图的编号一致
const icon = (s, name, x, y, w) => s.addImage({ path: AB(`icon_${name}.png`), x, y, w, h: w });
const SIMSRC = "房间仿真 1：80 个长桌会议室（65 / 86 英寸各 40 个，RT60 0.3–0.6 s），每个方案 480 个样本；理想麦克风；空调 15 dB、回声残留 0 dB、自噪声 30 dB";
const SIMA_S = "房间仿真 2：120 个会议室（长桌 + 小会议室），麦克风误差 1 dB / 5°";
const SIMA = "房间仿真 2：120 个会议室（长桌、小会议室各 60，RT60 0.3–0.6 s），每方案 720 个样本；麦克风误差 1 dB / 5°；空调 15 dB、回声残留 0 dB、自噪声 30 dB";

// 1 封面
{
  const s = p.addSlide({ masterName: "COVER" });
  T(s, "会议中屏麦克风阵列与波束", { x: 0.9, y: 2.2, w: 11.5, h: 0.8, fontSize: 32, bold: true, color: C.navy, valign: "middle" });
  T(s, "数量 · 形态 · 摆放位置 · 固定 / 可转向（2 / 4 / 6 麦）", { x: 0.9, y: 3.05, w: 11.5, h: 0.5, fontSize: 18, color: C.gray, valign: "middle" });
  s.addShape(p.shapes.LINE, { x: 0.9, y: 3.75, w: 11.5, h: 0, line: { color: C.navy, width: 1 } });
  T(s, "2026 年 12 月", { x: 0.9, y: 3.9, w: 4, h: 0.4, fontSize: 13, color: C.light, valign: "middle" });
  ["tv_134074", "videocam_134074", "mic_2A9D8F", "speaker_C0392B", "record_voice_over_134074"].forEach((n, i) => icon(s, n, 0.9 + i * 0.75, 4.75, 0.5));
  s.addNotes("会议室中屏（屏幕上集成麦克风阵列、摄像头、扬声器）的麦克风阵列研究：数量只看 2 / 4 / 6 麦，结合波束方向（固定 / 可转向）。方法：自由场计算（形态与聚焦、高频、仰角）+ 会议室房间仿真（摆放位置；波束方向与数量，含麦克风误差与换人发言）+ 计算量估算 + 公开竞品资料。");
}

// 2 结论
{
  const s = newSlide("结论：数量、位置、波束方向", SIMA + "；房间仿真 1（摆放）为理想麦克风",
    "拾音数字为波束输出比单个麦克风提高的信噪比；双讲 = 远端在说话、扬声器回声残留与人声同样响（扬声器在屏幕下方）；远端安静 = 只有空调与自噪声。"
    + "测向为 SRP-PHAT（规划阶段一基线）开口后 0.5 s 误差 ≤10° 的比例。计算量为估算（16 kHz、STFT 512 / 256），见附录。");
  key(s, "推荐：摄像头模组里放 6 麦环形（半径约 5 cm），5 个预设波束按测向切换；阶段二加稳健自适应（MVDR）");
  img(s, AB("fig_layout_screen.png"), 0.95, 1.72, 4.55);
  T(s, "推荐：① 摄像头模组里的环形（位置编号见第 3 页）", { x: 0.5, y: 6.25, w: 5.5, h: 0.4, fontSize: 12, bold: true, color: COL.ring, align: "center" });
  const d64 = A(RING6, "离散5 · 测向", "合计下方") - A(RING4, "离散5 · 测向", "合计下方"), dmv = A(RING6, "MVDR · 实际", "合计下方") - A(RING4, "MVDR · 实际", "合计下方");
  const rows = [
    ["mic_134074", "数量", `6 麦为主，4 麦可做低成本：6 比 4 麦拾音多 ${f1(Math.min(d64, dmv))}–${f1(Math.max(d64, dmv))} dB，环形测向 ${Math.round(Adoa(RING6, "无回声"))}% vs ${Math.round(Adoa(RING4, "无回声"))}%，计算量 ${Math.round(cmp(6, ST1))} vs ${Math.round(cmp(4, ST1))} M 次乘加/s；波束个数看尺寸不看麦数（环形约 5–6 个）；2 麦不够用`],
    ["videocam_134074", "位置与形态", `摄像头模组里的水平环形能压住屏幕下方 / 两侧扬声器的回声，双讲时拾音比下边框线阵高 ${f1(A(RING6, "离散5 · 测向", "合计下方") - A(BOT6, "离散5 · 测向", "合计下方"))} dB；测向最好的是下边框线阵；上边框线阵、两端分开不推荐`],
    ["record_voice_over_134074", "波束方向", `要可转向：人坐偏 40° 以上时不转向少 ${f1(angGain(RING6, "会议室", "40-66"))}–${f1(angGain(BOT6, "会议室", "40-66"))} dB；5 个预设波束按测向切换就够（与连续指向差 ≤0.1 dB）；阶段二稳健 MVDR 再 +${f1(A(RING6, "MVDR · 实际", "合计下方") - A(RING6, "连续 · 测向", "合计下方"))}–${f1(A(RING6, "MVDR · 实际", "合计无回声") - A(RING6, "连续 · 测向", "合计无回声"))} dB`],
    ["speaker_C0392B", "风险", `自适应最怕说话人混进噪声估计：比不转向还差，说话人被压 ${f1(-A(RING6, "MPDR · 含说话人", "早期损失无回声"))} dB；4–8 kHz 波束很窄，指向偏 10° 就少 ${f1(pe("6 麦环形 r5 cm", "4–8 kHz", 10))} dB，高频段需要约 10 个预设波束、测向误差最好 ≤5°（附录 B）`],
  ];
  rows.forEach(([ic, h, t], i) => {
    const y = 1.8 + i * 1.24;
    icon(s, ic, 6.45, y + 0.14, 0.45);
    T(s, h, { x: 7.05, y, w: 1.1, h: 0.75, fontSize: 13.5, bold: true, color: i === 3 ? COL.red : C.navy, valign: "middle" });
    T(s, t, { x: 8.15, y, w: 4.6, h: 1.12, fontSize: 11, color: C.ink, valign: "middle" });
    if (i < rows.length - 1) s.addShape(p.shapes.LINE, { x: 6.45, y: y + 1.17, w: 6.3, h: 0, line: { color: C.rule, width: 0.75 } });
  });
}

// 3 麦克风装在哪、扬声器放哪
{
  const s = newSlide("麦克风装在哪、扬声器放哪", "仿真设置：65 / 86 英寸中屏挂在前墙；4 处麦克风位置与 2 种扬声器摆法组合，在同一批会议室里分别仿真",
    "位置 ① 摄像头模组：一圈 4 或 6 个麦克风水平放（环形，半径约 5 cm），或前后排成一排（端射，朝房间方向）；② 上边框正中、③ 下边框正中：沿屏幕横排一排麦克风（线阵），4 或 6 个时总长 17.5 cm，2 个时相距 6 cm；④ 上边框两个角：左右各 1–3 个。扬声器：A 屏幕下方左右两角、B 屏幕左右两侧，每次只有其中一种（2 个扬声器）。");
  key(s, "比较了 4 处麦克风位置 × 2 种扬声器摆法；后文用 ①–④ 指位置，“线阵”= 横排一排，“环形”= 一圈");
  img(s, AB("fig_layout_clear.png"), 1.5, 1.6, 10.2);
  const gl = [["远端安静 / 双讲", "对方会场没人说话，只有空调等噪声 / 对方也在说话，扬声器的声音（回声消除后的残留）也进了麦克风"],
    ["拾音提升（dB）", "波束输出比单个麦克风的信噪比高多少；+3 dB ≈ 噪声功率减半，+10 dB ≈ 减到十分之一"],
    ["测向准确率", "说话人开口 0.5 s 内，测出的方向误差 ≤10° 的比例（SRP-PHAT 基线）"],
    ["预设波束 / 自适应", "事先算好几个固定朝向，按测出的方向挑一个 / 再根据现场噪声自动压低干扰方向（MVDR）"]];
  gl.forEach(([h, t], i) => {
    const x = 0.6 + (i % 2) * 6.1, y = i < 2 ? 5.86 : 6.36;
    T(s, h, { x, y, w: 1.75, h: 0.46, fontSize: 10.5, bold: true, color: C.navy, valign: "middle" });
    T(s, t, { x: x + 1.75, y, w: 4.25, h: 0.46, fontSize: 9.5, color: C.ink, valign: "middle" });
  });
}

// 3 竞品
{
  const s = newSlide("竞品：麦克风数量与波束做法", "厂商官网与数据表（来源见备注）；麦克风在机身上的位置、孔径各家均未公开",
    "IdeaHub S2：6 麦，拾音 12 m（华为实验室理论值），声源定位、DNN 去混响。MAXHUB U4：8 个阵列麦克风，180°、12 m。Yealink MeetingBoard：16 麦 MEMS 阵列，Pro 版 12 m。Neat Board 50：5 麦端射阵列（差分，朝摄像头视野）+ 5 个传感麦克风。Logitech Rally Bar：6 个全向 MEMS，5 个自适应侧射波束，7 m。Poly Studio X70：2 个 MEMS + 2 个二阶麦克风，7.62 m。Neat Bar 2：5 麦端射 + 4 个声源跟踪麦克风。Jabra PanaCast 50：8 麦。Yealink MeetingBar A20：8 个 MEMS，6 m。XMOS XVF3800：4 个 PDM 麦克风，1 个扫描波束 + 2 个跟踪波束（xmos.com XVF3800 文档）。Sennheiser TCC2：动态波束自动跟随说话人。\n来源：e.huawei.com/eu/products/enterprise-collaboration/ideahub/ideahub-s2 ；maxhub.com/en/u4_series ；Yealink MeetingBoard 数据表 ；zoom.com/en/hardware/neat-board-50 ；neat.no/bar-2 ；logitech.com Rally Bar 数据表 ；Poly Studio X70 数据表 ；Jabra PanaCast 50 技术规格 ；avispl.com（Yealink A20）。");
  key(s, "中屏多为 6–8 麦（IdeaHub S2 为 6 麦）；波束有三种做法：固定一组波束、端射朝向摄像头、跟随说话人");
  const items = [["Yealink MeetingBoard", 16, "中屏"], ["MAXHUB U4 / V6", 8, "中屏"], ["华为 IdeaHub S2", 6, "中屏"], ["Neat Board 50", 5, "中屏"],
    ["Jabra PanaCast 50", 8, "视频条"], ["Yealink MeetingBar A20", 8, "视频条"], ["Logitech Rally Bar", 6, "视频条"], ["Neat Bar（第 2 代）", 5, "视频条"], ["Poly Studio X70", 4, "视频条"]];
  hbars(s, items.map(([n, v, k]) => ({ name: n, value: v, label: `${v} 麦`, color: k === "中屏" ? COL.top : COL.bar })), 0.6, 1.95, 6.6, 0.46, { vmax: 16, nameW: 2.5 });
  T(s, "■ 中屏　", { x: 3.1, y: 6.2, w: 1.0, h: 0.3, fontSize: 10.5, color: COL.top, bold: true });
  T(s, "■ 视频条", { x: 4.0, y: 6.2, w: 1.2, h: 0.3, fontSize: 10.5, color: COL.bar, bold: true });
  const ways = [["固定一组波束", "Rally Bar：6 麦形成 5 个侧射波束，自适应选择", COL.top],
    ["端射，朝摄像头视野", "Neat：5 麦沿垂直屏幕方向排列，差分波束，不左右转向", COL.endfire],
    ["跟随说话人", "XMOS XVF3800：4 麦，1 个扫描波束 + 2 个跟踪波束；Sennheiser 吊顶阵列动态跟随", COL.ring]];
  ways.forEach(([h, t, c], i) => {
    const y = 2.0 + i * 1.4;
    s.addShape(p.shapes.RECTANGLE, { x: 7.75, y, w: 0.09, h: 1.1, fill: { color: c }, line: { type: "none" } });
    T(s, h, { x: 8.0, y, w: 4.7, h: 0.4, fontSize: 13, bold: true, color: C.ink, valign: "middle" });
    T(s, t, { x: 8.0, y: y + 0.42, w: 4.7, h: 0.65, fontSize: 11, color: C.gray });
  });
}

// 4 形态与聚焦
{
  const b = (n, beam, f) => BF[n][beam][String(f)];
  const s = newSlide("形态与聚焦", "自由场计算（理想平面波、各向同性扩散噪声）；稳健超指向 = 白噪声增益 ≥ 0 dB 的超指向波束，含麦克风误差（增益 1 dB、相位 5°）",
    `指向性（对扩散噪声，稳健超指向含误差）500 Hz / 1 kHz / 2 kHz：6 麦环形 ${f1(b("6 麦环形 r5 cm", "SD0", 500).DI_err["1dB5°"])} / ${f1(b("6 麦环形 r5 cm", "SD0", 1000).DI_err["1dB5°"])} / ${f1(b("6 麦环形 r5 cm", "SD0", 2000).DI_err["1dB5°"])} dB；`
    + `4 麦小环 ${f1(b("4 麦小环 r5 cm", "SD0", 500).DI_err["1dB5°"])} / ${f1(b("4 麦小环 r5 cm", "SD0", 1000).DI_err["1dB5°"])} / ${f1(b("4 麦小环 r5 cm", "SD0", 2000).DI_err["1dB5°"])} dB；`
    + `6 麦线阵 17.5 cm ${f1(b("6 麦线阵 17.5 cm", "SD0", 500).DI_err["1dB5°"])} / ${f1(b("6 麦线阵 17.5 cm", "SD0", 1000).DI_err["1dB5°"])} / ${f1(b("6 麦线阵 17.5 cm", "SD0", 2000).DI_err["1dB5°"])} dB；`
    + `4 麦线阵 17.5 cm ${f1(b("4 麦线阵 17.5 cm", "SD0", 500).DI_err["1dB5°"])} / ${f1(b("4 麦线阵 17.5 cm", "SD0", 1000).DI_err["1dB5°"])} / ${f1(b("4 麦线阵 17.5 cm", "SD0", 2000).DI_err["1dB5°"])} dB。`
    + `2 麦沿屏幕横放 1 kHz 只有 ${f1(b("2 麦侧射 6 cm", "SD0", 1000).DI_err["1dB5°"])} dB；2 麦端射（前后放，差分）${f1(b("2 麦端射 2.5 cm", "SD0", 1000).DI_err["1dB5°"])} dB，且只能固定朝前。`
    + `激进超指向（白噪声增益 −10 dB）6 麦环形 1 kHz 无误差 ${f1(b("6 麦环形 r5 cm", "SD−10", 1000).DI_dB)} dB，加误差后降到 ${f1(b("6 麦环形 r5 cm", "SD−10", 1000).DI_err["1dB5°"])} dB，所以采用稳健设计。`);
  key(s, "聚焦看孔径不看麦数；1 kHz 以下只有环形能稳健地聚焦");
  s.addImage({ path: FIG("fig_bf_topview.png"), x: 0.5, y: 1.85, w: 8.7, h: 8.7 * 928 / 2400 });
  para(s, [`同为 17.5 cm 线阵：4 麦 / 6 麦 2 kHz 主瓣 ${Math.round(b("4 麦线阵 17.5 cm", "DS", 2000).BW["0"][0])}° / ${Math.round(b("6 麦线阵 17.5 cm", "DS", 2000).BW["0"][0])}°，几乎相同`,
    `500 Hz 指向性：环形 ${f1(b("6 麦环形 r5 cm", "SD0", 500).DI_err["1dB5°"])} dB（6 麦）/ ${f1(b("4 麦小环 r5 cm", "SD0", 500).DI_err["1dB5°"])} dB（4 麦），线阵 ${f1(b("6 麦线阵 17.5 cm", "SD0", 500).DI_err["1dB5°"])} dB`,
    `2 麦横放基本不聚焦（1 kHz ${f1(b("2 麦侧射 6 cm", "SD0", 1000).DI_err["1dB5°"])} dB）；前后放做差分可到 ${f1(b("2 麦端射 2.5 cm", "SD0", 1000).DI_err["1dB5°"])} dB，但只能朝前`,
    "麦多的好处：抗自噪声（2 / 4 / 6 麦 3.0 / 6.0 / 7.8 dB）、不易出现假方向、环形低频更强"], 9.35, 1.95, 3.4, 4.2, { fontSize: 11.5 });
  T(s, "粗线指向正前方、细线指向 45°；端射不能转向。上排 1 kHz，下排 2 kHz", { x: 0.6, y: 5.35, w: 8.5, h: 0.35, fontSize: 10.5, color: C.gray });
}

// 5 线阵 vs 环形：上下方向
{
  const s = newSlide("线阵与环形：能压哪些方向", "自由场计算，稳健超指向，波束指向正前方；数字为 1 kHz / 2 kHz 的相对增益",
    "沿屏幕的线阵对正上方、正前方、正下方的时间差都相同，分不出来（0 dB）；左右分辨强。水平环形对正上方 −11 ~ −14 dB（1 kHz）、−12 ~ −20 dB（2 kHz），对略低于阵列的说话人只损失 0.2–1.7 dB。");
  key(s, "沿屏幕的线阵只分得清左右，上下（吊顶空调、屏幕下方扬声器）完全不压；环形上下左右都能压");
  s.addImage({ path: AB("fig_views.png"), x: 0.5, y: 1.65, w: 7.6, h: 7.6 * 1224 / 1955 });
  table(s, [[bold("方向"), ctr("线阵（沿屏幕）"), ctr("环形（水平）")],
    [bold("正上方（吊顶空调）"), ctr("0 / 0 dB", { color: COL.red, bold: true }), ctr("−11 ~ −14 / −12 ~ −20 dB", { color: COL.ring, bold: true })],
    [bold("前方偏下 30°（坐着的人）"), ctr("0 / 0 dB"), ctr("−0.7 ~ −1.1 / −0.2 ~ −1.7 dB")],
    [bold("侧面 60°（旁边的人）"), ctr("−19 ~ −24 / −10 ~ −13 dB"), ctr("−5 ~ −12 / −8 ~ −9 dB")]],
    8.25, 1.95, [1.7, 1.25, 1.55], [0.42, 0.62, 0.62, 0.62]);
  T(s, "→ 扬声器装在屏幕下方、空调在吊顶时，线阵在空间上压不住，环形可以（房间仿真见第 7 页）", { x: 8.25, y: 4.85, w: 4.5, h: 0.9, fontSize: 11.5, color: COL.ring, bold: true });
}

// 6 摆放位置：拾音
{
  const cfgs = [[RING6, "模组 · 6 麦环形", COL.ring], [RING4, "模组 · 4 麦小环", COL.ring], [EF4, "模组 · 4 麦端射（固定朝前）", COL.endfire],
    [BOT6, "下边框 · 6 麦线阵", COL.bot], [BOT4, "下边框 · 4 麦线阵", COL.bot], [TOP6, "上边框 · 6 麦线阵", COL.top], [TOP4, "上边框 · 4 麦线阵", COL.top], [END6, "两端 · 6 麦", COL.ends]];
  const s = newSlide("摆放位置：拾音", SIMSRC + "；稳健超指向，可转向（端射为固定朝前）",
    `扬声器在屏幕两侧时：6 麦环形 ${f1(steerG(RING6, "合计两侧"))} dB、上边框 6 麦线阵 ${f1(steerG(TOP6, "合计两侧"))} dB、下边框 6 麦线阵 ${f1(steerG(BOT6, "合计两侧"))} dB。`
    + `分项（扬声器在下方）：回声 环形 ${f1(g(RING6, "可转向 SD0", "回声下方"))} dB、下边框线阵 ${f1(g(BOT6, "可转向 SD0", "回声下方"))} dB、上边框线阵 ${f1(g(TOP6, "可转向 SD0", "回声下方"))} dB；吊顶空调各方案 0.1–1.3 dB；另一位说话人 −0.5 ~ 1.5 dB（混响房间里固定波束分不开人）。`
    + `自适应 MVDR 用理想噪声估计时：环形 ${f1(g(RING6, "MVDR（回声下方）", "合计下方"))} dB、上边框线阵 ${f1(g(TOP6, "MVDR（回声下方）", "合计下方"))} dB，但同时把说话人的早期语音压低约 4–9 dB（房间仿真 2，第 10 页），不能当可达收益。`
    + "本页为理想麦克风、长桌会议室；计入麦克风误差（1 dB / 5°）并加入小会议室后：环形低 1.3–2.2 dB，线阵与端射变化 ≤0.8 dB，排序不变（第 11 页）。");
  key(s, `摄像头模组里的环形拾音最好（+${f1(steerG(RING6, "合计下方"))} dB），比线阵高 6–9 dB，主要是压住了扬声器回声`);
  T(s, "扬声器在屏幕下方：波束比单个麦克风提高的信噪比（空调 + 回声残留 + 自噪声）", { x: 0.6, y: 1.72, w: 8.0, h: 0.35, fontSize: 12, bold: true, color: C.navy });
  hbars(s, cfgs.map(([c, n, col]) => ({ name: tag(n), value: Math.max(0.05, steerG(c, "合计下方")), label: `+${f1(steerG(c, "合计下方"))} dB`, color: col })),
    0.6, 2.15, 7.6, 0.5, { vmax: 11, nameW: 2.9 });
  img(s, AB("fig_layout_screen.png"), 9.3, 1.72, 2.75);
  T(s, "本页为理想麦克风、长桌会议室；计入麦克风误差（1 dB / 5°）并加入小会议室后，环形低 1–2 dB、线阵变化 ≤1 dB，排序不变（第 11 页）", { x: 0.6, y: 6.35, w: 7.6, h: 0.45, fontSize: 9.5, color: C.gray });
  para(s, [`环形对回声：下方 ${f1(g(RING6, "可转向 SD0", "回声下方"))} dB、两侧 ${f1(g(RING6, "可转向 SD0", "回声两侧"))} dB`,
    `上边框线阵对下方扬声器只压 ${f1(g(TOP6, "可转向 SD0", "回声下方"))} dB（上下分不清），扬声器放两侧时 ${f1(g(TOP6, "可转向 SD0", "回声两侧"))} dB`,
    "两端分开（间距 1.3–1.8 m）：近场与栅瓣，波束几乎无效"], 8.55, 4.55, 4.2, 1.9, { fontSize: 10.5 });
}

// 7 摆放位置：测向
{
  const cfgs = [[BOT6, "下边框 · 6 麦线阵", COL.bot], [BOT4, "下边框 · 4 麦线阵", COL.bot], [RING6, "模组 · 6 麦环形", COL.ring], [TOP6, "上边框 · 6 麦线阵", COL.top],
    [TOP4, "上边框 · 4 麦线阵", COL.top], [END6, "两端 · 6 麦", COL.ends], [RING4, "模组 · 4 麦小环", COL.ring]];
  const s = newSlide("摆放位置：测向", "房间仿真：80 个会议室、每个方案 480 个样本；SRP-PHAT 开口后 0.5 s，误差 ≤10° 的比例（95% 置信区间约 ±3–4 个百分点）",
    `有回声（扬声器在下方）时：下边框 6 麦 ${pc(P(BOT6)["doa_acc10_回声下方"])}、6 麦环形 ${pc(P(RING6)["doa_acc10_回声下方"])}、上边框 6 麦 ${pc(P(TOP6)["doa_acc10_回声下方"])}、两端 6 麦 ${pc(P(END6)["doa_acc10_回声下方"])}、4 麦小环 ${pc(P(RING4)["doa_acc10_回声下方"])}。`
    + `屏幕尺寸：86 英寸比 65 英寸装在顶部的方案低 5–10 个百分点（屏幕更高，仰角更大），如 6 麦环形 ${pc(PS("65 英寸", RING6)["doa_acc10_空调"])} → ${pc(PS("86 英寸", RING6)["doa_acc10_空调"])}；下边框不受影响。`
    + "核实：无反射时各阵列误差为 0（线阵只有理论上的仰角投影偏差）；4 麦小环的下降只在有混响时出现。");
  key(s, `下边框线阵测向最好（${pc(P(BOT6)["doa_acc10_空调"])}），6 麦环形次之（${pc(P(RING6)["doa_acc10_空调"])}）；上边框线阵受仰角影响，4 麦小环不适合单独测向`);
  T(s, "测向误差 ≤10° 的比例（空调噪声）", { x: 0.6, y: 1.72, w: 7.5, h: 0.35, fontSize: 12, bold: true, color: C.navy });
  hbars(s, cfgs.map(([c, n, col]) => ({ name: tag(n), value: 100 * P(c)["doa_acc10_空调"], label: pc(P(c)["doa_acc10_空调"]), color: col })),
    0.6, 2.15, 7.4, 0.55, { vmax: 100, nameW: 2.6 });
  T(s, `本页为理想麦克风、长桌会议室；计入麦克风误差并加入小会议室后：下边框 6 麦 ${Math.round(Adoa(BOT6, "无回声"))}%、6 麦环形 ${Math.round(Adoa(RING6, "无回声"))}%、4 麦小环 ${Math.round(Adoa(RING4, "无回声"))}%，排序不变（第 11 页）`, { x: 0.6, y: 6.2, w: 7.6, h: 0.45, fontSize: 9.5, color: C.gray });
  const why = [["线阵测的是与阵列轴线的夹角", "人比上边框低时方位被拉向正前方，越近越偏侧越明显（仰角 >15° 时只有 58%）；下边框接近嘴高"],
    ["4 麦小环受前墙反射影响", "能分前后，屏幕后的墙反射成为单独的“声源”，4 个麦克风压不住；6 麦可以"],
    ["两端分开", "间距 1.3–1.8 m，近场 + 栅瓣，有回声时降到 37–38%"]];
  why.forEach(([h, t], i) => {
    const y = 1.95 + i * 1.5;
    T(s, h, { x: 8.45, y, w: 4.3, h: 0.4, fontSize: 12.5, bold: true, color: C.ink });
    T(s, t, { x: 8.45, y: y + 0.42, w: 4.3, h: 0.95, fontSize: 11, color: C.gray });
  });
}

// 8 波束方向①：要不要转
{
  const R = (arr, b) => angGain(arr, "会议室", b), Q = (arr, b) => angGain(arr, "消声", b);
  const avg = (arr, lay) => ANG[`${arr}|${lay}|平均`]["转"] - ANG[`${arr}|${lay}|平均`]["不转"];
  const s = newSlide("波束方向①：要不要转", SIMA_S + "；消声对照 20 个房间；指标：早期语音（直达声 + 50 ms）对扩散噪声的提升",
    `按布局平均（转向比不转向多出的 dB）：长桌 环形 ${f1(avg(RING6, "长桌"))}、线阵 ${f1(avg(BOT6, "长桌"))}；小会议室 环形 ${f1(avg(RING6, "小会议室"))}、线阵 ${f1(avg(BOT6, "小会议室"))}。`
    + `说话人方位分布：长桌 中位 ${BS.az_dist["长桌"].p50}°，>30° 只占 ${BS.az_dist["长桌"][">30°%"]}%；小会议室 中位 ${BS.az_dist["小会议室"].p50}°，>30° 占 ${BS.az_dist["小会议室"][">30°%"]}%。`
    + "房间里收益只有消声时的 40–60%：早期语音里含前墙、桌面、地面的反射，来自不同方向，波束对准直达声也只拿到一部分。");
  key(s, `要能转：人坐偏 40° 以上时，不转向少 ${f1(R(RING6, "40-66"))} dB（环形）/ ${f1(R(BOT6, "40-66"))} dB（线阵）；长桌会议室多数人在 ±30° 内，差别小`);
  img(s, FIG("fig_steer_angle.png"), 0.45, 1.75, 8.6);
  const rows = [["消声（理论）", `偏 40–65°：环形少 ${f1(Q(RING6, "40-66"))} dB、线阵少 ${f1(Q(BOT6, "40-66"))} dB`, C.gray],
    ["会议室（混响）", `变小：环形 ${f1(R(RING6, "40-66"))} dB、线阵 ${f1(R(BOT6, "40-66"))} dB（消声时的 ${Math.round(100 * R(RING6, "40-66") / Q(RING6, "40-66"))}% / ${Math.round(100 * R(BOT6, "40-66") / Q(BOT6, "40-66"))}%）`, COL.ring],
    ["长桌会议室", `${f1(100 - BS.az_dist["长桌"][">30°%"])}% 的人在 ±30° 内，平均只差 ${f1(avg(RING6, "长桌"))} / ${f1(avg(BOT6, "长桌"))} dB`, C.navy],
    ["小会议室 / 靠前坐", `${f1(BS.az_dist["小会议室"][">30°%"])}% 的人偏过 30°，平均差 ${f1(avg(RING6, "小会议室"))} / ${f1(avg(BOT6, "小会议室"))} dB`, C.navy]];
  rows.forEach(([h, t, c], i) => {
    const y = 1.85 + i * 1.12;
    s.addShape(p.shapes.RECTANGLE, { x: 9.3, y, w: 0.08, h: 0.92, fill: { color: c }, line: { type: "none" } });
    T(s, h, { x: 9.5, y, w: 3.3, h: 0.36, fontSize: 12.5, bold: true, color: C.ink });
    T(s, t, { x: 9.5, y: y + 0.38, w: 3.3, h: 0.6, fontSize: 11, color: C.gray });
  });
  T(s, "→ 中屏要覆盖 ±60° 的座位，波束必须能转；但“转”本身的收益有限，见下一页", { x: 0.6, y: 6.25, w: 12.1, h: 0.4, fontSize: 12, bold: true, color: COL.ring });
}

// 9 波束方向②：怎么转
{
  const s = newSlide("波束方向②：怎么转", SIMA_S + "；测向 SRP-PHAT 开口后 0.5 s；自适应的噪声在开口前 1 s 估计",
    `5 个预设波束（±60° 均匀）：按真实方位选 ${f1(A(RING6, "离散5 · 理想", "合计下方"))} dB、按测向选 ${f1(A(RING6, "离散5 · 测向", "合计下方"))} dB、按能量选 ${f1(A(RING6, "离散5 · 能量", "合计下方"))} dB（环形，双讲）；`
    + `8 个预设波束 ${f1(A(RING6, "离散8 · 测向", "合计下方"))} dB、连续指向 ${f1(A(RING6, "连续 · 测向", "合计下方"))} dB。指向偏 10° / 20°：环形少 ${f1(A(RING6, "连续 · 理想", "合计下方") - A(RING6, "连续 · 偏10°", "合计下方"))} / ${f1(A(RING6, "连续 · 理想", "合计下方") - A(RING6, "连续 · 偏20°", "合计下方"))} dB，线阵少 ${f1(A(BOT6, "连续 · 理想", "合计下方") - A(BOT6, "连续 · 偏10°", "合计下方"))} / ${f1(A(BOT6, "连续 · 理想", "合计下方") - A(BOT6, "连续 · 偏20°", "合计下方"))} dB。`
    + `理想噪声估计的 MVDR：环形 ${f1(A(RING6, "MVDR · 理想", "合计下方"))} dB，但早期语音被压 ${f1(-A(RING6, "MVDR · 理想", "早期损失下方"))} dB——指向按水平面、无误差设计，与真实（仰角、麦克风误差、前墙反射）不一致，MVDR 把一部分说话人当干扰压掉；加白噪声增益约束（稳健）后语音损失 ${f1(-A(RING6, "MVDR · 实际", "早期损失无回声"))} dB。`
    + `用预设波束中心代替测向方位做 MVDR：${f1(A(RING6, "MVDR · 离散5", "合计下方"))} vs ${f1(A(RING6, "MVDR · 实际", "合计下方"))} dB。`);
  key(s, "5 个预设波束按测向切换就够；再往上的增益在稳健 MVDR，前提是只在没人说话时估计噪声");
  img(s, FIG("fig_steer_methods.png"), 0.45, 1.7, 8.3);
  const ok = [`预设 5 个 ≈ 连续指向：环形差 ${f1(Math.abs(A(RING6, "连续 · 测向", "合计下方") - A(RING6, "离散5 · 测向", "合计下方")))} dB`,
    `指向偏 10° 只少 ${f1(A(RING6, "连续 · 理想", "合计下方") - A(RING6, "连续 · 偏10°", "合计下方"))} dB（环形）→ 测向 ±10° 够用`,
    `按能量选：远端安静时与按测向相当（${f1(A(RING6, "离散5 · 能量", "合计无回声"))} vs ${f1(A(RING6, "离散5 · 测向", "合计无回声"))} dB），双讲时少 ${f1(A(RING6, "离散5 · 测向", "合计下方") - A(RING6, "离散5 · 能量", "合计下方"))} dB（回声残留让“最响的波束”不一定朝着说话人）`,
    `稳健 MVDR：再 +${f1(A(RING6, "MVDR · 实际", "合计无回声") - A(RING6, "连续 · 测向", "合计无回声"))} dB（远端安静）/ +${f1(A(RING6, "MVDR · 实际", "合计下方") - A(RING6, "连续 · 测向", "合计下方"))} dB（双讲），压住空调出风口、扬声器这类有方向的噪声；指向用预设波束中心即可`];
  para(s, ok, 8.95, 1.8, 3.85, 3.3, { fontSize: 11 });
  s.addShape(p.shapes.RECTANGLE, { x: 8.95, y: 5.2, w: 3.85, h: 1.45, fill: { color: "FDEDEC" }, line: { color: COL.red, width: 0.75 } });
  T(s, "风险", { x: 9.1, y: 5.27, w: 3.6, h: 0.32, fontSize: 12, bold: true, color: COL.red });
  T(s, `噪声估计里混进说话人（静音检测失效）：比不转向还差，说话人被压 ${f1(-A(RING6, "MPDR · 含说话人", "早期损失无回声"))} dB。去掉稳健约束：说话人被压 ${f1(-A(RING6, "MVDR · 实际无约束", "早期损失无回声"))} dB`,
    { x: 9.1, y: 5.6, w: 3.6, h: 1.0, fontSize: 10.5, color: C.ink });
}

// 10 数量：2 / 4 / 6 麦
{
  const arrs = [[BOT2, "2 麦 · 下边框 6 cm", COL.bot], [RING4, "4 麦 · 小环 r5（模组）", COL.ring], [BOT4, "4 麦 · 线阵 17.5 cm（下边框）", COL.bot],
    [RING6, "6 麦 · 环形 r5（模组）", COL.ring], [BOT6, "6 麦 · 线阵 17.5 cm（下边框）", COL.bot]];
  const M = (n) => Number(n.match(/^(\d)/)[1]);
  const s = newSlide("数量：2 / 4 / 6 麦", SIMA_S + "；计算量为估算（16 kHz，STFT 512 / 256），见附录 D",
    `端射（只能朝前、不能测向）：2 麦 2.5 cm 拾音 ${f1(A(EF2, "不可转向", "合计无回声"))} / ${f1(A(EF2, "不可转向", "合计下方"))} dB，4 麦 4.5 cm ${f1(A(EF4, "不可转向", "合计无回声"))} / ${f1(A(EF4, "不可转向", "合计下方"))} dB（远端安静 / 双讲）。`
    + "计算量：阶段一 = 5 个预设波束 + SRP-PHAT 测向 + 每个麦克风一路回声消除；阶段二再加 MVDR（按每 0.1 s 特征分解的保守估计）。6 麦比 4 麦多出的主要是回声消除（每麦一路）、测向（麦克风对 15 vs 6）和 MVDR。");
  key(s, `6 比 4 麦：拾音只多 ≤0.8 dB，环形测向 ${Math.round(Adoa(RING6, "无回声"))}% vs ${Math.round(Adoa(RING4, "无回声"))}%，计算量约 ${f1(cmp(6, ST1) / cmp(4, ST1))}–${f1(cmp(6, ST2) / cmp(4, ST2))} 倍；2 麦波束不到 1 dB，不够用`);
  const rows = [[bold("方案"), ctr("测向 ≤10°\n远端安静 / 双讲"), ctr("拾音（dB）\n5 波束按测向"), ctr("拾音（dB）\n稳健 MVDR"), ctr("换人 2 s 内未对准\n（远端安静）"), ctr("计算量（M 次/s）\n阶段一 / 二")]];
  arrs.forEach(([a, n, c]) => {
    rows.push([bold(tag(n), { color: c }), ctr(`${Math.round(Adoa(a, "无回声"))}% / ${Math.round(Adoa(a, "下方"))}%`),
      ctr(`${f1(A(a, "离散5 · 测向", "合计无回声"))} / ${f1(A(a, "离散5 · 测向", "合计下方"))}`), ctr(`${f1(A(a, "MVDR · 实际", "合计无回声"))} / ${f1(A(a, "MVDR · 实际", "合计下方"))}`),
      ctr(`${Math.round(A2("无回声", a, "连续 · 测向")["2s内未对上%"])}%`), ctr(`${Math.round(cmp(M(n), ST1))} / ${Math.round(cmp(M(n), ST2))}`)]);
  });
  table(s, rows, 0.6, 1.8, [3.1, 1.9, 1.75, 1.75, 1.45, 2.18], [0.62, 0.48, 0.48, 0.48, 0.48, 0.48]);
  T(s, "拾音数字：远端安静 / 双讲（扬声器在屏幕下方）", { x: 0.6, y: 4.95, w: 6, h: 0.3, fontSize: 10, color: C.gray });
  const pts = [["mic_134074", "2 麦", "测向 58–72%，波束（固定或自适应）提升 ≤0.9 dB：只能做大致方向 + 单通道降噪"],
    ["mic_2A9D8F", "4 麦", "拾音接近 6 麦；小环测向弱（前墙反射），需摄像头辅助；适合低成本"],
    ["mic_2A9D8F", "6 麦", "测向与拾音都稳，换人对准最快；计算量阶段一约 26 M 次/s"]];
  pts.forEach(([ic, h, t], i) => {
    const x = 0.6 + i * 4.1;
    icon(s, ic, x, 5.35, 0.4);
    T(s, h, { x: x + 0.5, y: 5.33, w: 3.4, h: 0.4, fontSize: 13, bold: true, color: C.navy, valign: "middle" });
    T(s, t, { x: x + 0.5, y: 5.75, w: 3.5, h: 0.95, fontSize: 10.5, color: C.ink });
  });
}

// 11 数量、摆放与波束个数
{
  const ring = (n) => bc("ring_r5", `${n} 麦环形 r5 cm`), lin = (n) => bc("fixed_aperture", `${n} 麦线阵 17.5 cm`), sp = (n) => bc("fixed_spacing", `${n} 麦线阵 间距 4.3 cm`);
  const K = (r, b) => r[`SD0|${b || "0.5–4 kHz"}`]["K≤1dB"], Gn = (r) => r["SD0|0.5–4 kHz"].steer_gain_dB;
  const room = (arr, k) => A(arr, "连续 · 理想", "合计下方") - A(arr, `离散${k} · 理想`, "合计下方");
  const s = newSlide("数量、摆放与波束个数", "左：自由场计算，稳健超指向，0.5–4 kHz，预设波束在 ±60° 均匀分布，最差位置比正对说话人的波束损失 ≤1 dB；下：房间仿真 2（扬声器在屏幕下方，按真实方位选波束）",
    `波束个数（≤1 dB）：17.5 cm 线阵 3–6 麦 ${K(lin(3))}–${K(lin(6))} 个；环形 r5 3–6 麦 ${K(ring(3))}–${K(ring(6))} 个；间距固定 4.3 cm 的线阵 2 / 4 / 6 麦 ${K(sp(2))} / ${K(sp(4))} / ${K(sp(6))} 个（孔径随麦数变大）。`
    + `4–8 kHz：环形 r5 ${K(ring(6), "4–8 kHz")} 个、6 麦线阵 17.5 cm ${K(lin(6), "4–8 kHz")} 个。偶数个麦克风的环形在个别频率有对称的假方向（6 麦 r5 约 ${f1(ring(6).grating_free_hz / 1000)} kHz 起），5 / 7 麦环形到 8 kHz 都没有。`
    + `N 个麦克风最多形成 N 个线性独立的波束，自适应（MVDR）最多压 N−1 个干扰方向（阵列信号处理的基本结论）。`);
  key(s, `波束个数看阵列尺寸，不看麦数：环形 r5 约 ${K(ring(4))}–${K(ring(6))} 个、17.5 cm 线阵约 ${K(lin(4))}–${K(lin(6))} 个；麦数决定波束好不好——增益、假方向、能压几个干扰`);
  img(s, FIG("fig_beam_count.png"), 0.45, 1.7, 8.55);
  T(s, "房间里：预设波束个数比连续指向少多少（dB，双讲）", { x: 0.6, y: 4.6, w: 8.2, h: 0.32, fontSize: 11.5, bold: true, color: C.navy });
  const rr = (arr, n, c) => [bold(n, { color: c }), ...[3, 5, 8].map((k) => ctr(f1(Math.max(0, room(arr, k))), room(arr, k) > 1 ? { color: COL.red, bold: true } : {}))];
  table(s, [[bold("方案"), ctr("3 个"), ctr("5 个"), ctr("8 个")], rr(RING4, "4 麦小环 r5", COL.ring), rr(RING6, "6 麦环形 r5", COL.ring), rr(BOT4, "4 麦线阵 17.5 cm", COL.bot), rr(BOT6, "6 麦线阵 17.5 cm", COL.bot)],
    0.6, 4.97, [2.6, 1.0, 1.0, 1.0], [0.32, 0.32, 0.32, 0.32, 0.32]);
  T(s, "→ 环形 5 个够；线阵要 5–8 个；4 麦与 6 麦需要的个数相同", { x: 6.35, y: 5.05, w: 2.6, h: 1.4, fontSize: 11, bold: true, color: COL.ring });
  const pts = [["尺寸 → 个数", `波束宽度由孔径决定：同为 17.5 cm 线阵，3 麦到 6 麦都要 ${K(lin(3))}–${K(lin(6))} 个；麦克风间距不变、麦越多阵列越长，才需要更多（2 / 4 / 6 麦：${K(sp(2))} / ${K(sp(4))} / ${K(sp(6))} 个）`],
    ["麦数 → 质量", `环形 r5 从 4 麦到 6 麦：增益 ${f1(Gn(ring(4)))} → ${f1(Gn(ring(6)))} dB，假方向从 ${f1(ring(4).grating_free_hz / 1000)} 推到 ${f1(ring(6).grating_free_hz / 1000)} kHz，自适应能压的干扰方向 3 → 5 个`],
    ["高频", `4–8 kHz 波束变窄，个数约翻倍（环形 ${K(ring(6), "4–8 kHz")}、线阵 ${K(lin(6), "4–8 kHz")}）；预设波束按测向选时只算选中的一个，个数多不增加计算量`],
    ["2 麦", "波束本身提升 <1 dB（房间），谈不上个数：一个朝前即可"],
    ["竞品参照", "Rally Bar：6 麦、5 个固定侧射波束；XMOS XVF3800：4 麦、1 个扫描 + 2 个跟踪波束——个数都不随麦数成比例"]];
  pts.forEach(([h, t], i) => {
    const y = 1.72 + i * 1.0;
    T(s, h, { x: 9.25, y, w: 3.55, h: 0.3, fontSize: 11.5, bold: true, color: i === 3 ? COL.red : i === 4 ? C.gray : C.navy });
    T(s, t, { x: 9.25, y: y + 0.3, w: 3.55, h: 0.68, fontSize: 10, color: C.ink });
  });
}

// 12 推荐方案与下一步
{
  const s = newSlide("推荐方案与下一步", SIMA_S + "；两端分开取自房间仿真 1；振动、遮挡与衍射未建模，需样机实测",
    "推荐理由：一个阵列同时满足测向与拾音；环形各方位聚焦一致，5 个预设波束即可，不依赖精确测向；回声来自屏幕下方或两侧都能压住。"
    + "回声消除放在波束之前（每个麦克风一路）或每个预设波束一路：波束切换时回声路径不变，不需要重新收敛；放在波束之后只需一路，但每次转向都要重新收敛（公开资料：Kellermann, ICASSP 1997）。");
  key(s, "主方案：摄像头模组 6 麦环形 + 5 个预设波束（按测向切换）+ 回声消除在前；阶段二加稳健 MVDR");
  const r = (a) => [`${Math.round(Adoa(a, "无回声"))}%`, `${f1(A(a, "离散5 · 测向", "合计下方"))} / ${f1(A(a, "MVDR · 实际", "合计下方"))}`];
  table(s, [[bold("方案"), cell("配置"), ctr("测向"), ctr("拾音（双讲，dB）\n5 波束 / MVDR"), ctr("计算量（M 次/s）\n阶段一 / 二"), cell("适用")],
    [bold("主方案", { color: COL.ring }), cell("6 麦环形，半径约 5 cm，水平放在摄像头模组"), ctr(r(RING6)[0], { bold: true, color: COL.ring }), ctr(r(RING6)[1], { bold: true, color: COL.ring }), ctr(`${Math.round(cmp(6, ST1))} / ${Math.round(cmp(6, ST2))}`), cell("测向与拾音都要")],
    [bold("低成本", { color: COL.endfire }), cell("4 麦小环，半径约 5 cm；方向由摄像头（人脸）辅助"), ctr(r(RING4)[0]), ctr(r(RING4)[1]), ctr(`${Math.round(cmp(4, ST1))} / ${Math.round(cmp(4, ST2))}`), cell("拾音优先、成本敏感")],
    [bold("测向优先"), cell("下边框 4–6 麦线阵 17.5 cm（接近嘴高）"), ctr(`${Math.round(Adoa(BOT4, "无回声"))}% / ${Math.round(Adoa(BOT6, "无回声"))}%`), ctr(r(BOT6)[1]), ctr(`${Math.round(cmp(4, ST1))}–${Math.round(cmp(6, ST1))}`), cell("主要用于转摄像头")],
    [bold("不推荐", { color: COL.red }), cell(`上边框线阵（测向 ${Math.round(Adoa(TOP6, "无回声"))}%、拾音 ${f1(A(TOP6, "离散5 · 测向", "合计下方"))} dB）；两端分开（有回声时测向 ${pc(P(END6)["doa_acc10_回声下方"])}）；2 麦（拾音 <1 dB）`), ctr("—"), ctr("—"), ctr("—"), cell("—")]],
    0.6, 1.75, [1.2, 4.55, 0.95, 1.95, 1.85, 1.63], [0.6, 0.48, 0.48, 0.48, 0.62]);
  const cols = [["系统配置", C.navy, ["波束：0.5–4 kHz 5 个预设（±60°），4–8 kHz 约 10 个；按测向（SRP-PHAT + 平滑）选波束",
      "回声消除：每个麦克风一路（或每个预设波束一路），不放在波束之后",
      "阶段二：稳健 MVDR，只在没人说话时更新噪声（依赖语音 / 双讲检测）"]],
    ["与结构 / 硬件确认【待确认】", COL.endfire, ["摄像头模组能否放下直径约 10 cm 的环形；外壳对后半圈的遮挡",
      "扬声器位置与振动传导，麦克风是否加减振套",
      "麦克风一致性（≤1 dB / 5°）与开孔声道；云台转动时阵列是否不动"]],
    ["下一步", COL.ring, ["样机或实录验证回声与振动",
      "进入声源定位算法：SRP-PHAT + 时间平滑基线 → 小网络（已有预研）",
      "阶段二：MVDR 与语音 / 双讲检测联调"]]];
  cols.forEach(([h, c, items], i) => {
    const x = 0.6 + i * 4.1;
    s.addShape(p.shapes.RECTANGLE, { x, y: 4.8, w: 0.07, h: 1.9, fill: { color: c }, line: { type: "none" } });
    T(s, h, { x: x + 0.18, y: 4.78, w: 3.8, h: 0.35, fontSize: 12.5, bold: true, color: c === C.navy ? C.navy : c });
    para(s, items, x + 0.15, 5.15, 3.85, 1.6, { fontSize: 10.5 });
  });
}

// 附录 A：研究问题与方法
{
  const s = newSlide("附录 A：研究问题与方法", "核对：延迟求和白噪声增益 = 10·lg N、指向性与理论一致；消声对照与自由场计算一致；无反射时测向误差为 0",
    "麦克风误差：每个麦克风增益误差标准差 1 dB、相位误差 5°。波束：延迟求和、稳健超指向（白噪声增益 ≥ 0 dB；差分阵列是它的特例）、自适应 MVDR（噪声在说话人开口前估计，白噪声增益 ≥ 0 dB）。"
    + "早期语音 = 直达声 + 50 ms 内的反射，对可懂度有用的部分；用它判断波束是不是把说话人压掉了。");
  key(s, "三个问题：数量、摆放位置（含形态）、波束方向；再对照竞品");
  const qs = [["mic_134074", "① 数量", "2 / 4 / 6 麦：测向、拾音、计算量", "房间仿真 + 估算"],
    ["videocam_134074", "② 位置与形态", "上 / 下边框、两端、摄像头模组；线阵 / 环形 / 端射：聚焦多窄、能压哪些方向", "自由场 + 房间仿真"],
    ["record_voice_over_134074", "③ 波束方向", "不转 / 预设波束切换 / 连续指向 / 自适应；怎么选波束、换人、高频、上下", "房间仿真"],
    ["tv_134074", "④ 竞品", "中屏 / 视频条用几个麦克风、波束怎么做", "公开资料"]];
  qs.forEach(([ic, h, t, m], i) => {
    const x = 0.6 + i * 3.08, y = 1.8;
    s.addShape(p.shapes.RECTANGLE, { x, y, w: 2.9, h: 2.55, fill: { color: "FFFFFF" }, line: { color: C.rule, width: 0.75 } });
    icon(s, ic, x + 0.2, y + 0.2, 0.5);
    T(s, h, { x: x + 0.82, y: y + 0.2, w: 2.0, h: 0.5, fontSize: 14, bold: true, color: C.navy, valign: "middle" });
    T(s, t, { x: x + 0.2, y: y + 0.85, w: 2.55, h: 1.2, fontSize: 11.5, color: C.ink });
    T(s, m, { x: x + 0.2, y: y + 2.08, w: 2.55, h: 0.35, fontSize: 10.5, color: COL.ring, bold: true });
  });
  table(s, [[bold("方法"), cell("设置")],
    [bold("自由场计算"), cell("理想平面波 + 各向同性扩散噪声；含麦克风误差；频率到 8 kHz，说话人仰角到 −30°")],
    [bold("房间仿真 1（摆放）"), cell("80 个长桌会议室（65 / 86 英寸），13 种摆放方案在同一批房间、同一批人里同时仿真；扬声器在屏幕下方 / 两侧")],
    [bold("房间仿真 2（波束方向、数量）"), cell("120 个会议室（长桌 + 小会议室），含麦克风误差；测向用 SRP-PHAT 实际测出的方位；另做 360 次换人发言")],
    [bold("干扰"), cell("吊顶空调（15 dB）、扬声器回声（回声消除后残留与人声同样响）、麦克风自噪声（30 dB）、另一位说话人、房间混响")]],
    0.6, 4.55, [2.6, 9.53], [0.34, 0.4, 0.4, 0.4, 0.4]);
}

// 附录 B：换人、高频、上下
{
  const fx = (n) => Object.fromEntries(Object.entries(HE.fixed5[n]).map(([k, v]) => [k, v.map(f1)]));
  const ri = A2("下方", RING6, "理想"), rc = A2("下方", RING6, "连续 · 测向"), ri0 = A2("无回声", RING6, "理想"), rc0 = A2("无回声", RING6, "连续 · 测向");
  const s = newSlide("附录 B：换人、高频、上下", "左：房间仿真 2，360 次换人（A 说 2 s → 停 0.3 s → B 说 2 s），每 0.1 s 决策；右：自由场计算，稳健超指向",
    `换人：测向跟踪每 0.1 s 测一次，连续 3 次一致才切换。B 开口后头 0.5 s：理想 ${f1(ri0["0–0.5s"].mean)} / ${f1(ri["0–0.5s"].mean)} dB，按测向连续指向 ${f1(rc0["0–0.5s"].mean)} / ${f1(rc["0–0.5s"].mean)} dB（远端安静 / 双讲）。`
    + `高频：5 个预设波束在 4–8 kHz 的平均损失 环形 ${fx("6 麦环形 r5 cm")["4–8 kHz"][0]} dB、线阵 ${fx("6 麦线阵 17.5 cm")["4–8 kHz"][0]} dB。栅瓣（转到 45° 时出现与主瓣相当的假波束）：4 麦线阵 17.5 cm（间距 5.8 cm）约 4 kHz 起，6 麦线阵 17.5 cm（3.5 cm）约 6 kHz 起，4 麦小环 r5（边长 7.1 cm）3–4 kHz 起。`
    + `上下：摄像头模组看说话人的仰角 10 / 50 / 90% 分位 ${HE.elev_dist[RING6].p10} / ${HE.elev_dist[RING6].p50} / ${HE.elev_dist[RING6].p90}°。`);
  key(s, "换人后约 0.3 s 对准；4–8 kHz 波束很窄，5 个预设波束不够、对测向误差也更敏感；上下方向不用转");
  img(s, FIG("fig_steer_switch.png"), 0.45, 1.7, 7.7);
  const dl = f1(rc0["延迟中位s"]) === f1(rc["延迟中位s"]) ? f1(rc0["延迟中位s"]) : `${f1(rc0["延迟中位s"])}–${f1(rc["延迟中位s"])}`;
  para(s, [`换人后约 ${dl} s 对准；头 0.5 s 波束还朝着上一个人，比理想低 ${f1(ri["0–0.5s"].mean - rc["0–0.5s"].mean)}–${f1(ri0["0–0.5s"].mean - rc0["0–0.5s"].mean)} dB`,
    `${Math.round(rc0["2s内未对上%"])}–${Math.round(rc["2s内未对上%"])}% 的换人 2 s 内没对准（测向误差 >10°）→ 可用摄像头人脸提示加快`],
    0.6, 4.85, 7.5, 1.4, { fontSize: 11 });
  T(s, "4–8 kHz：5 个预设波束的损失（平均 / 最大，dB）", { x: 8.45, y: 1.75, w: 4.4, h: 0.35, fontSize: 12, bold: true, color: C.navy });
  table(s, [[bold("阵列"), ctr("0.5–4 kHz"), ctr("4–8 kHz")],
    [bold("6 麦环形 r5", { color: COL.ring }), ctr(`${fx("6 麦环形 r5 cm")["0.5–4 kHz"][0]} / ${fx("6 麦环形 r5 cm")["0.5–4 kHz"][1]}`), ctr(`${fx("6 麦环形 r5 cm")["4–8 kHz"][0]} / ${fx("6 麦环形 r5 cm")["4–8 kHz"][1]}`, { bold: true })],
    [bold("4 麦小环 r5", { color: COL.ring }), ctr(`${fx("4 麦小环 r5 cm")["0.5–4 kHz"][0]} / ${fx("4 麦小环 r5 cm")["0.5–4 kHz"][1]}`), ctr(`${fx("4 麦小环 r5 cm")["4–8 kHz"][0]} / ${fx("4 麦小环 r5 cm")["4–8 kHz"][1]}`, { bold: true })],
    [bold("6 麦线阵 17.5 cm", { color: COL.bot }), ctr(`${fx("6 麦线阵 17.5 cm")["0.5–4 kHz"][0]} / ${fx("6 麦线阵 17.5 cm")["0.5–4 kHz"][1]}`), ctr(`${fx("6 麦线阵 17.5 cm")["4–8 kHz"][0]} / ${fx("6 麦线阵 17.5 cm")["4–8 kHz"][1]}`, { bold: true, color: COL.red })]],
    8.45, 2.15, [1.7, 1.3, 1.3], [0.36, 0.38, 0.38, 0.38]);
  const fiR = FI["6 麦环形 r5 cm"]["等宽（保持 2 kHz 宽度）"], fiL = FI["6 麦线阵 17.5 cm"]["等宽（保持 2 kHz 宽度）"];
  para(s, [`指向偏 10°：0.5–4 kHz 少 ${f1(pe("6 麦环形 r5 cm", "0.5–4 kHz", 10))} dB，4–8 kHz 少 ${f1(pe("6 麦环形 r5 cm", "4–8 kHz", 10))} dB（环形）→ 高频段需要约 10 个预设波束，测向误差最好 ≤5°（偏 5° 少 ${f1(pe("6 麦环形 r5 cm", "4–8 kHz", 5))} dB）`,
    `等宽设计（最小二乘拟合 2 kHz 的方向图）：线阵可行（${fiL["K≤1dB"]} 个波束、增益 ${f1(fiL.steer_gain_dB)} dB）；6 麦环形不行（增益只剩 ${f1(fiR.steer_gain_dB)} dB、假方向比主瓣高 ${f1(fiR.worst_sidelobe_dB_at60)} dB）`,
    `栅瓣（假方向，转到 ±60°）：6 麦线阵 17.5 cm 约 ${f1(bc("candidates", "6 麦线阵 17.5 cm").grating_free_hz / 1000)} kHz 起，6 麦环形 r5 约 ${f1(bc("candidates", "6 麦环形 r5 cm").grating_free_hz / 1000)} kHz 起（r4 推到 ${f1(bc("ring6_radius", "6 麦环形 r4 cm").grating_free_hz / 1000)} kHz），4 麦小环 r5 约 ${f1(bc("candidates", "4 麦小环 r5 cm").grating_free_hz / 1000)} kHz 起`,
    `上下：说话人仰角中位 ${HE.elev_dist[RING6].p50}°，环形按水平面设计、仰角到 −20° 损失 ≤0.7 dB；只有离屏很近（−30°）的人在 8 kHz 少 2–4 dB`],
    8.45, 3.8, 4.4, 2.95, { fontSize: 10, paraSpaceAfter: 3 });
}

// 附录 C：13 种摆放方案
{
  const s = newSlide("附录 C：13 种摆放方案的完整结果（房间仿真 1）", "房间仿真 1：80 个长桌会议室，每方案 480 个样本，理想麦克风；拾音为稳健超指向、可转向（端射为固定朝前），扬声器在屏幕下方",
    "完整逐样本结果：code/ssl_baseline/out/screen_placement.json；汇总：screen_placement_summary.json。*MVDR（理想噪声）：噪声协方差用真实值，同时把说话人的早期语音压低约 4–9 dB（房间仿真 2），只作参照。");
  const all = ["上边框 · 2 麦 6 cm", TOP4, TOP6, "下边框 · 2 麦 6 cm", BOT4, BOT6, "两端 · 2 麦", END4, END6, RING4, RING6, EF2, EF4];
  const rows = [[bold("方案"), ctr("测向 空调"), ctr("测向 +回声下方"), ctr("拾音 扬声器下方"), ctr("拾音 扬声器两侧"), ctr("固定 5 个"), ctr("MVDR（理想噪声）*")]];
  all.forEach((c) => {
    const q = P(c), ef = q.form === "端射";
    rows.push([cell(tag(c), { fontSize: 9.5 }), ctr(ef ? "—" : pc(q["doa_acc10_空调"]), { fontSize: 9.5 }), ctr(ef ? "—" : pc(q["doa_acc10_回声下方"]), { fontSize: 9.5 }),
      ctr(f1(steerG(c, "合计下方")), { fontSize: 9.5 }), ctr(f1(steerG(c, "合计两侧")), { fontSize: 9.5 }), ctr(ef ? "—" : f1(g(c, "固定5 SD0", "合计下方")), { fontSize: 9.5 }),
      ctr(f1(g(c, "MVDR（回声下方）", "合计下方")), { fontSize: 9.5, color: C.gray })]);
  });
  table(s, rows, 0.6, 1.3, [3.4, 1.3, 1.5, 1.6, 1.6, 1.3, 1.43], [0.36, ...all.map(() => 0.36)]);
}

// 附录 D：计算量与回声消除的位置
{
  const s = newSlide("附录 D：计算量估算与回声消除的位置", "估算：16 kHz，STFT 512 / 256（62.5 帧/s、257 个频点）；测向 119 个频点 × 180 个方位、每 0.1 s；回声消除子带 NLMS，尾长 200 ms",
    "MVDR 按每 0.1 s 每频点特征分解（约 10·M³ 次复数乘加）的保守估计；6 麦改用固定对角加载 + Cholesky 约 2.5 M 次/s。回声消除位置的三种做法见 Kellermann, Strategies for combining acoustic echo cancellation and adaptive beamforming microphone arrays, ICASSP 1997。");
  key(s, "6 麦阶段一约 26 M 次乘加/s，其中回声消除（每麦一路）约一半；回声消除放在波束之前，转向时不用重新收敛");
  const ks = Object.keys(CMP[0]).filter((k) => k !== "M");
  table(s, [[bold("模块（M 次乘加/s）"), ctr("2 麦"), ctr("4 麦"), ctr("6 麦")], ...ks.map((k) => [k.startsWith("合计") ? bold(k) : cell(k), ...[2, 4, 6].map((M) => ctr(f1(cmp(M, k)), k.startsWith("合计") ? { bold: true } : {}))])],
    0.6, 1.8, [4.4, 0.9, 0.9, 0.9], [0.38, ...ks.map(() => 0.38)]);
  table(s, [[bold("回声消除放哪"), ctr("路数"), ctr("6 麦计算量"), cell("波束切换时")],
    [bold("波束之前（每麦一路）"), ctr("6"), ctr(`${f1(cmp(6, "回声消除：每个麦克风一路"))}`), cell("不受影响；适合 MVDR")],
    [bold("每个预设波束一路"), ctr("5"), ctr(`${f1(cmp(6, "回声消除：每个预设波束一路（5 路）"))}`), cell("不受影响；适合预设波束")],
    [bold("波束之后（一路）"), ctr("1"), ctr(`${f1(cmp(6, "回声消除：波束后一路"))}`), cell("回声路径一变就要重新收敛", { color: COL.red })]],
    7.9, 1.8, [2.0, 0.6, 1.0, 1.23], [0.38, 0.5, 0.5, 0.5]);
}

save(OUT).then(() => require("./zh_notes").fixFile(OUT)).then(() => console.log("已生成：" + OUT));
