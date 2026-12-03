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
  ANG = J("beam_steering_angle.json"), CMP = J("bf_compute.json").rows, HE = J("bf_highfreq_elevation.json"), BC = J("bf_beam_count.json"), FI = J("bf_fi_highband.json"), FS = J("bf_form_summary.json");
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
// 研究 A（含麦克风误差、中型（长桌）+ 小会议室 120 个房间）
const A = (arr, m, k) => BS.A1["全部|" + arr][m][k].mean;
const Adoa = (arr, c) => BS.A1["全部|" + arr]["_测向" + c]["≤10°"];
const A2 = (cond, arr, m) => BS.A2[`全部|${cond}|${arr}`][m];
const ang = (arr, nm, bin) => ANG[`${arr}|${nm}|${bin}`];
const angGain = (arr, nm, bin) => ang(arr, nm, bin)["转"] - ang(arr, nm, bin)["不转"];
const cmp = (M, k) => CMP.find((r) => r.M === M)[k];
const ST1 = "合计 · 阶段一（5 个固定波束 + 测向 + 每麦回声消除）", ST2 = "合计 · 阶段二（再加 MVDR）";
const tag = (n) => (/模组|摄像头/.test(n) ? "① " : /上边框/.test(n) ? "② " : /下边框/.test(n) ? "③ " : /两端/.test(n) ? "④ " : "") + n;   // 与位置示意图的编号一致
const icon = (s, name, x, y, w) => s.addImage({ path: AB(`icon_${name}.png`), x, y, w, h: w });
const TAGC = { "自由场计算": "8C96A3", "初筛 · 理想麦克风": COL.top, "仿真 · 中、小会议室": COL.ring, "仿真 · 小、中、大会议室": "7B5EA7" };
const simTag = (s, name) => {
  s.addShape(p.shapes.ROUNDED_RECTANGLE, { x: 10.55, y: 0.47, w: 2.2, h: 0.36, rectRadius: 0.08, fill: { color: "FFFFFF" }, line: { color: TAGC[name], width: 1.25 } });
  T(s, name, { x: 10.55, y: 0.47, w: 2.2, h: 0.36, fontSize: 11, bold: true, color: TAGC[name], align: "center", valign: "middle" });
};
const SIMSRC = "初筛仿真：80 个中型会议室（长桌）（65 / 86 英寸各 40 个，RT60 0.3–0.6 s），每个方案 480 个样本；理想麦克风；空调 15 dB、回声残留 0 dB、自噪声比人声低 30 dB";
const SIMA_S = "房间仿真：120 个会议室（中型（长桌）+ 小会议室），麦克风误差 1 dB / 5°";
const SIMA = "房间仿真：120 个会议室（中型（长桌）、小会议室各 60，RT60 0.3–0.6 s），每方案 720 个样本；麦克风误差 1 dB / 5°；空调 15 dB、回声残留 0 dB、自噪声比人声低 30 dB";
// 研究 G（方案复核）：11 种方案，三种会议室（小 / 中型（长桌）/ 大）各 40 间，含麦克风误差；噪声按屏前 2.5 m 参考说话人定标
const RV = J("scheme_review_summary.json");
const RA = (n) => RV.main.all[n], RD = (n, b) => RV.main.by_dist[n][b]["doa10[无回声]"], RL = (n, l) => RV.main.by_layout[n][l];
const RV6 = "摄像头模组 · 6 麦水平环形 r5";
const RVSRC = "仿真：小 / 中型（长桌）/ 大会议室各 40 间，每方案 720 个样本，麦克风误差 1 dB / 5°；噪声按屏前 2.5 m 定标";
const SP = RV._span75 ? RV._span75.all : null, SPM = RV._span75 ? RV._span75.main_same_rooms : null;
const RADIUS_TXT = RADIUS_TEXT();
function RADIUS_TEXT() {
  const r4 = RA("摄像头模组 · 6 麦水平环形 r4"), r5 = RA(RV6), r75 = RA("摄像头模组 · 6 麦水平环形 r7.5");
  const s4 = SP ? SP["摄像头模组 · 6 麦水平环形 r4"] : r4, s5 = SP ? SP[RV6] : r5;
  return `r5 测向 ${Math.round(r5["doa10[无回声]"])} vs ${Math.round(r4["doa10[无回声]"])}%；扬声器在两侧 r4 更稳（${Math.round(s4["doa10[两侧]"])} vs ${Math.round(s5["doa10[两侧]"])}%）；r7.5 双讲测向低 ${Math.round(r5["doa10[下方]"] - RA("摄像头模组 · 6 麦水平环形 r7.5")["doa10[下方]"])} 个点、直径 15 cm，不选`;
}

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
  const s = newSlide("结论：形态、位置、数量、波束方向", "数字来自房间仿真（第 3 页），未实测；双讲 = 远端在说话、扬声器回声残留进麦克风；拾音 = 比单个麦克风提高的信噪比",
    "拾音数字为波束输出比单个麦克风提高的信噪比；双讲 = 远端在说话、扬声器回声残留与人声同样响（扬声器在屏幕下方）；远端安静 = 只有空调与自噪声。"
    + "测向为 SRP-PHAT（规划阶段一基线）开口后 0.5 s 误差 ≤10° 的比例。计算量为估算（16 kHz、STFT 512 / 256）。"
    + "方法：自由场计算（理想平面波 + 各向同性扩散噪声，含麦克风误差 1 dB / 5°）；初筛仿真（摆放）：80 个中型会议室（长桌），13 种方案同时仿真，理想麦克风；房间仿真（波束方向、数量）：120 个会议室（中型（长桌）+ 小会议室），含麦克风误差，测向用实际测出的方位，另做 360 次换人。"
    + "核对：延迟求和白噪声增益 = 10·lg N、指向性与理论一致；消声对照与自由场一致；无反射时测向误差为 0。");
  simTag(s, "仿真 · 中、小会议室");
  key(s, "推荐：摄像头模组里放 6 麦环形（半径 4–5 cm），5 个预设波束按测向切换；阶段二加稳健自适应（MVDR）");
  img(s, AB("fig_reco.png"), 0.9, 1.85, 4.4);
  // 发言人开口后：测向 → 波束切换 + 摄像头转向 → 锁定放大
  T(s, "发言人开口后", { x: 0.55, y: 5.2, w: 5.5, h: 0.28, fontSize: 10.5, bold: true, color: C.gray });
  const flow = [["record_voice_over_2A9D8F", "① 测向", "0.5 s 给出方位", COL.ring],
    ["mic_2A9D8F", "② 转向", "波束 + 摄像头", COL.ring],
    ["videocam_134074", "③ 放大", "人脸细调", C.navy]];
  flow.forEach(([ic, h, t, c], i) => {
    const x = 0.55 + i * 1.88, y = 5.52;
    s.addShape(p.shapes.RECTANGLE, { x, y, w: 1.68, h: 1.0, fill: { color: C.bg }, line: { color: c, width: 1 } });
    icon(s, ic, x + 0.1, y + 0.1, 0.32);
    T(s, h, { x: x + 0.48, y: y + 0.1, w: 1.15, h: 0.32, fontSize: 11.5, bold: true, color: c, valign: "middle" });
    T(s, t, { x: x + 0.1, y: y + 0.52, w: 1.5, h: 0.38, fontSize: 10.5, color: C.ink });
    if (i < flow.length - 1) T(s, "→", { x: x + 1.68, y: y + 0.34, w: 0.2, h: 0.32, fontSize: 13, bold: true, color: COL.ring, align: "center", valign: "middle" });
  });
  const ag = (arr) => angGain(arr, "会议室", "40-66");
  const rows = [
    ["mic_2A9D8F", "形态", "环形，不用线阵", `环形能分开上下（屏下扬声器、吊顶空调压 ${f1(-FS["6 麦环形 r5 cm"].up_1000)}–${f1(-FS["6 麦环形 r5 cm"].up_2000)} dB），线阵分不开（第 7 页）`],
    ["videocam_134074", "位置", "摄像头模组里水平放一圈", `双讲拾音 ${f1(A(RING6, "离散5 · 测向", "合计下方"))} dB，下边框线阵只有 ${f1(A(BOT6, "离散5 · 测向", "合计下方"))} dB；代价：测向 ${Math.round(Adoa(RING6, "无回声"))}%，低于下边框线阵 ${Math.round(Adoa(BOT6, "无回声"))}%（第 8 页）`],
    ["mic_134074", "数量", "6 麦；4 麦可做低成本；2 麦不够", `6 比 4 麦：测向 ${Math.round(Adoa(RING6, "无回声"))} vs ${Math.round(Adoa(RING4, "无回声"))}%，拾音多 ≤0.8 dB，计算量 ${Math.round(cmp(6, ST1))} vs ${Math.round(cmp(4, ST1))} M 次/s；2 麦波束 <1 dB（第 9 页）`],
    ["record_voice_over_134074", "波束", "可转向：5 个预设波束，按测向切换", `人偏 40° 以上不转少 ${f1(ag(RING6))}–${f1(ag(BOT6))} dB；5 个与连续指向差 ≤0.1 dB；阶段二稳健 MVDR 再 +${f1(A(RING6, "MVDR · 实际", "合计下方") - A(RING6, "连续 · 测向", "合计下方"))}–${f1(A(RING6, "MVDR · 实际", "合计无回声") - A(RING6, "连续 · 测向", "合计无回声"))} dB（第 10、11 页）`],
    ["speaker_C0392B", "风险", "扬声器在两侧时测向、回声残留", `与竞品同类配置比较：扬声器在屏下仍选此方案；在两侧时测向只有 ${Math.round(RA(RV6)["doa10[两侧]"])}%，需屏蔽扬声器方向或改 r4（第 12 页）；需样机实测（附录 E）`],
  ];
  rows.forEach(([ic, h, t, d], i) => {
    const y = 1.72 + i * 1.0;
    icon(s, ic, 6.3, y + 0.14, 0.42);
    T(s, h, { x: 6.85, y, w: 0.85, h: 0.7, fontSize: 14, bold: true, color: i === 4 ? COL.red : C.navy, valign: "middle" });
    T(s, [{ text: t, options: { bold: true, color: C.ink, fontSize: 13, breakLine: true } }, { text: d, options: { color: C.gray, fontSize: 10.5 } }],
      { x: 7.7, y: y - 0.02, w: 5.1, h: 0.92, valign: "middle" });
    if (i < rows.length - 1) s.addShape(p.shapes.LINE, { x: 6.3, y: y + 0.94, w: 6.5, h: 0, line: { color: C.rule, width: 0.75 } });
  });
}

// 3 麦克风装在哪、扬声器放哪
{
  const s = newSlide("麦克风装在哪、扬声器放哪", "65 / 86 英寸中屏挂前墙；RT60 0.3–0.6 s，空调信噪比 15 dB；简化：空房间、点声源，影响绝对数值，预计不改变排序",
    "位置 ① 摄像头模组：一圈 4 或 6 个麦克风水平放（环形，半径约 5 cm），或前后排成一排（端射，朝房间方向）；② 上边框正中、③ 下边框正中：沿屏幕横排一排麦克风（线阵），4 或 6 个时总长 17.5 cm，2 个时相距 6 cm；④ 上边框两个角：左右各 1–3 个。扬声器：A 屏幕下方左右两角、B 屏幕左右两侧，每次只有其中一种（2 个扬声器）。"
    + "会议室（右栏）：每间房的长、宽、高、RT60 和 6 个人的座位都在范围内随机抽取。初筛仿真 只有中型会议室（长桌）（80 间，65 / 86 英寸各 40）；房间仿真 为中型（长桌）、小会议室各 60 间。长桌会议室按规划第 4 页的分法属中型会议室（座位约 7–15 个，中位 13；80% 的说话人离屏 2–6 m，9% 近于 2 m，10% 远于 6 m）；小会议室属小型。"
    + "长桌：长桌两侧每 0.8 m 一个座位，桌尾一个，从中随机坐 6 人；小会议室：6 人在 ±65°、离屏 1.3–3.5 m 内随机，人与人相距 0.6 m 以上。人离屏距离、方位的分位数为按房间生成规则各抽 400 间统计（离屏距离按到摄像头模组的水平距离）。吊顶空调出风口 1 个，位置随机。"
    + "简化：房间为空的长方体（桌椅、人体不挡声），扬声器与人按点声源，回声消除后的残留固定为与人声同样响；这些影响绝对数值，预计不改变各方案的排序。");
  key(s, "按常见会议室布置：中屏挂前墙、摄像头在顶上、人围坐长桌；比较 4 处麦克风位置 × 2 种扬声器摆法");
  img(s, AB("fig_layout_simple.png"), 0.45, 1.75, 8.7);
  // 右栏：仿真的会议室尺寸
  const RX = 9.35, RW = 3.38;
  T(s, "仿真的会议室（尺寸随机抽取）", { x: RX, y: 1.62, w: RW, h: 0.35, fontSize: 13, bold: true, color: C.navy });
  const rooms = [
    ["中型会议室（长桌，主场景）", "即规划中的中型（6–12 人，2–6 m）", [["5–9 × 4–7 m", "约 40 m²，层高 2.7–3.2 m"], ["坐 6 人", "离屏 2–6 m 为主，方位 ±40°"]]],
    ["小会议室", "即规划中的小型（2–6 人，1–3 m）", [["3.5–5.5 m 见方", "约 21 m²，层高 2.6–3.0 m"], ["坐 6 人", "离屏 1.3–3.5 m，方位 ±65°"]]],
  ];
  rooms.forEach(([h, src, kv], i) => {
    const y = 2.02 + i * 1.5;
    s.addShape(p.shapes.RECTANGLE, { x: RX, y, w: RW, h: 1.38, fill: { color: C.bg }, line: { type: "none" } });
    s.addShape(p.shapes.RECTANGLE, { x: RX, y, w: 0.06, h: 1.38, fill: { color: i ? COL.bot : COL.top }, line: { type: "none" } });
    T(s, h, { x: RX + 0.18, y: y + 0.08, w: RW - 0.25, h: 0.3, fontSize: 12, bold: true, color: C.ink });
    T(s, src, { x: RX + 0.18, y: y + 0.36, w: RW - 0.25, h: 0.25, fontSize: 9, color: C.light });
    kv.forEach(([v, d], j) => T(s, [{ text: v + "　", options: { bold: true, color: C.navy, fontSize: 11 } }, { text: d, options: { color: C.gray, fontSize: 10.5 } }],
      { x: RX + 0.18, y: y + 0.62 + j * 0.36, w: RW - 0.25, h: 0.34, valign: "top" }));
  });
  // 仿真说明：正文数字来自同一个房间仿真；复核页另加大会议室
  T(s, "怎么仿真", { x: RX, y: 5.08, w: RW, h: 0.3, fontSize: 11.5, bold: true, color: C.navy });
  [["仿真 · 中、小会议室", "中型 + 小会议室 120 间，含麦克风误差；第 8–11、13 页"], ["仿真 · 小、中、大会议室", `再加大会议室（9–13 m）与竞品同类配置：排序不变，8 m 外测向约 ${Math.round(RV.main.by_dist[RV6]["8–20 m"]["doa10[无回声]"])}%；定标更严，只比排序（第 12 页、附录 C）`]].forEach(([n, d], i) =>
    T(s, [{ text: n + "　", options: { bold: true, color: TAGC[n] } }, { text: d, options: { color: C.gray } }],
      { x: RX, y: 5.42 + i * 0.62, w: RW, h: 0.58, fontSize: 10, valign: "top" }));
  T(s, [{ text: "怎么比：", options: { bold: true, color: C.navy } },
    { text: "测向 = 开口 0.5 s 内方向误差 ≤10° 的比例；拾音 = 比单个麦克风提高的信噪比（dB，+3 dB ≈ 噪声减半）；双讲 = 远端也在说话，扬声器回声残留进麦克风", options: { color: C.ink } }],
    { x: 0.6, y: 6.15, w: 8.5, h: 0.6, fontSize: 11, valign: "top" });
}

// 4 竞品
{
  const s = newSlide("竞品：麦克风数量与波束做法", "厂商官网与数据表（来源见备注）；麦克风在机身上的位置、孔径各家均未公开；专利与安装建议见附录 F",
    "IdeaHub S2：6 麦，拾音 12 m（华为实验室理论值），声源定位、DNN 去混响。MAXHUB U4：8 个阵列麦克风，180°、12 m。Yealink MeetingBoard：16 麦 MEMS 阵列，Pro 版 12 m。Neat Board 50：5 麦端射阵列（差分，朝摄像头视野）+ 5 个传感麦克风。Logitech Rally Bar：6 个全向 MEMS，5 个自适应侧射波束，7 m。Poly Studio X70：2 个 MEMS + 2 个二阶麦克风，7.62 m。Neat Bar 2：5 麦端射 + 4 个声源跟踪麦克风。Jabra PanaCast 50：8 麦。Yealink MeetingBar A20：8 个 MEMS，6 m。XMOS XVF3800：4 个 PDM 麦克风，1 个扫描波束 + 2 个跟踪波束（xmos.com XVF3800 文档）。Sennheiser TCC2：动态波束自动跟随说话人。\n来源：e.huawei.com/eu/products/enterprise-collaboration/ideahub/ideahub-s2 ；maxhub.com/en/u4_series ；Yealink MeetingBoard 数据表 ；zoom.com/en/hardware/neat-board-50 ；neat.no/bar-2 ；logitech.com Rally Bar 数据表 ；Poly Studio X70 数据表 ；Jabra PanaCast 50 技术规格 ；avispl.com（Yealink A20）。");
  key(s, "中屏多为 6–8 麦（IdeaHub S2 为 6 麦）；波束有三种做法：固定一组波束、端射朝向摄像头、跟随说话人");
  const items = [["Yealink MeetingBoard", 16, "中屏"], ["MAXHUB U4 / V6", 8, "中屏"], ["华为 IdeaHub S2", 6, "中屏"], ["Neat Board 50", 5, "中屏"],
    ["Jabra PanaCast 50", 8, "视频条"], ["Yealink MeetingBar A20", 8, "视频条"], ["Logitech Rally Bar", 6, "视频条"], ["Neat Bar（第 2 代）", 5, "视频条"], ["Poly Studio X70", 4, "视频条"]];
  hbars(s, items.map(([n, v, k]) => ({ name: n, value: v, label: `${v} 麦`, color: k === "中屏" ? COL.top : COL.bar })), 0.6, 1.95, 6.6, 0.46, { vmax: 16, nameW: 2.5 });
  T(s, "■ 中屏　", { x: 3.1, y: 6.2, w: 1.0, h: 0.3, fontSize: 10.5, color: COL.top, bold: true });
  T(s, "■ 视频条", { x: 4.0, y: 6.2, w: 1.2, h: 0.3, fontSize: 10.5, color: COL.bar, bold: true });
  const ways = [["固定一组波束", "Rally Bar：6 麦 → 5 个侧射波束", COL.top],
    ["端射，朝摄像头视野", "Neat：5 麦前后排，差分，不左右转", COL.endfire],
    ["跟随说话人", "XMOS XVF3800：4 麦，1 扫描 + 2 跟踪波束", C.gray]];
  ways.forEach(([h, t, c], i) => {
    const y = 1.85 + i * 1.08;
    s.addShape(p.shapes.RECTANGLE, { x: 7.75, y, w: 0.09, h: 0.92, fill: { color: c }, line: { type: "none" } });
    T(s, h, { x: 8.0, y, w: 4.7, h: 0.36, fontSize: 12.5, bold: true, color: C.ink, valign: "middle" });
    T(s, t, { x: 8.0, y: y + 0.37, w: 4.7, h: 0.58, fontSize: 10.5, color: C.gray });
  });
  s.addShape(p.shapes.RECTANGLE, { x: 7.75, y: 5.1, w: 5.0, h: 1.1, fill: { color: "E8F5F3" }, line: { color: COL.ring, width: 1 } });
  T(s, "我们：先测向，再挑一个预设波束", { x: 7.9, y: 5.16, w: 4.8, h: 0.34, fontSize: 12, bold: true, color: COL.ring, valign: "middle" });
  T(s, "三类同类配置已放进同一批房间比较（第 12 页）；XMOS 双跟踪暂不采用（附录 D）",
    { x: 7.9, y: 5.55, w: 4.75, h: 0.6, fontSize: 11, color: C.ink });
}

// 4a 学术界：麦克风怎么摆
{
  const s = newSlide("学术界：麦克风怎么摆", "公开论文与数据集文档（来源见备注）；图为俯视示意，未按比例",
    "AMI 会议语料：8 麦圆阵，半径 10 cm，放在会议桌中央（groups.inf.ed.ac.uk/ami/corpus/meetingrooms.shtml）。AliMeeting：8 通道定向麦克风阵列放在桌上，人围坐，距离 0.3–5 m；论文正文未写明阵列形状与尺寸（arXiv 2110.07393），故图中未列。"
    + "LibriCSS：7 通道圆阵（含圆心麦克风），扬声器离阵列 33–409 cm（arXiv 2001.11482）；DiPCo：6 麦均布在半径 35 mm 的圆上、第 7 个在圆心（arXiv 1909.13447）；NOTSOFAR-1：桌面设备为圆心 1 个 + 周围 6 个（arXiv 2401.08887）。"
    + "CHiME-5：每台 Kinect 为 4 麦线阵（arXiv 1803.10609）。LOCATA：DICIT（欧盟电视语音控制项目）为 15 麦平面阵，水平孔径 2.24 m，含 4 组嵌套均匀线阵，间距 4 / 8 / 16 / 32 cm；Eigenmike 32 麦球阵，直径 84 mm（arXiv 1909.01008）。DCASE SELD（STARSS23）：从 Eigenmike 取 4 麦近似四面体，半径 4.2 cm。"
    + "分布式：Project Denmark 用会议参与者的手机、笔记本组成虚拟阵列，7 路时词错误率 22.3%（arXiv 1905.02545）。"
    + "设计原则：相邻麦克风间距 ≤ 半波长，否则出现假方向（4 kHz 对应 4.3 cm）；环形不出现混叠所需麦数约 ≥ 2kR + 1。阵列离墙近时，墙面反射与自由场模型不符，会降低波束与测向效果（Reflection-Aware 波束，EUSIPCO 2018）。");
  key(s, "学术界常把一圈麦克风放在桌子中央（人围坐）；中屏的人在前方、干扰在上下方，所以我们把一圈缩小、水平放在摄像头模组上");
  img(s, AB("fig_academic_arrays.png"), 1.5, 1.6, 10.3);
  // 学术界 vs 我们：逐项对比（人在哪 / 干扰在哪 / 怎么摆 / 离墙）
  const gf = f1(bc("candidates", "6 麦环形 r5 cm").grating_free_hz / 1000);
  const H = (t, c) => cell(t, { bold: true, color: "FFFFFF", fill: { color: c } });
  const rows = [[H("", C.navy), H("学术界常见：会议桌中央一圈", C.navy), H("我们：中屏摄像头模组上", COL.ring)],
    [bold("人在哪"), cell("围着桌子坐，四面都有 → 要听 360°"), cell("都在屏幕前方 ±65° → 不需要听背后")],
    [bold("干扰在哪"), cell("其他说话人、房间噪声，没有固定方向"), cell("扬声器在屏下 / 两侧、空调在顶上，都在阵列上下方 → 要分得开上下；线阵分不开")],
    [bold("怎么摆"), cell("6–8 麦一圈，半径 3.5–10 cm，常加圆心 1 麦"), cell(`6 麦水平一圈，半径 4–5 cm；再大则相邻间距超过半波长，高频出现假方向（r5 约 ${gf} kHz 起，附录 A）`)],
    [bold("离墙"), cell("在房间中间，离墙远；前墙设备最接近的是电视上的线阵（DICIT）"), cell("贴着前墙：墙面反射会干扰测向（4 麦小环测向偏低）")]];
  rows.forEach((r) => r.forEach((c) => { c.options.fontSize = 10.5; }));
  table(s, rows, 0.6, 4.62, [1.05, 4.25, 6.8], [0.34, 0.36, 0.42, 0.42, 0.36]);
}

// 4b 学术界主流方法 → 我们怎么做
{
  const CN = fs.existsSync(path.join(OUTD, "scheme_review_center_summary.json")) ? J("scheme_review_center_summary.json") : null;
  const c51 = CN ? CN.pairs : null;
  const c51n = (k) => CN.pairs[k].diff;
  const s = newSlide("主流方法与我们的做法", "学术方法：公开论文与综述（来源见备注）；“5 + 圆心”为小 / 中 / 大会议室同一批 120 间房、同一批说话人配对比较",
    "测向：Grumiaux 等 2022 年综述（JASA）回顾 2011–2021 年 156 篇深度学习声源定位论文；传统方法以 GCC-PHAT / SRP-PHAT、MUSIC 为主，LOCATA 挑战赛中有 SRP-PHAT 开源实现的评测（arXiv 1812.05901）。"
    + "固定波束：延迟求和、超指向；小孔径圆阵的差分波束见 Benesty、Chen、Cohen《Design of Circular Differential Microphone Arrays》（Springer 2015）。"
    + "自适应：MVDR / GEV；神经网络估计时频掩码、再算 MVDR / GEV 的空间协方差（Heymann 等 ICASSP 2016；Erdogan 等 Interspeech 2016），在 CHiME-4 参赛系统中广泛使用（官方基线为延迟求和 BeamformIt）。"
    + "构型优化：遗传算法（Yu、Donohue，JASA 2013）、贝叶斯优化（Zhang、Li、Yiu，Sensors 2024, 24(8):2434）、神经网络联合优化线阵几何与固定波束（Yan 等 ICASSP 2023），多用于固定场景定制。"
    + "2025–2026 端侧进展：SRP-PHAT 特征图 + 精简 CNN（Cross3D-Edge），127.1 MFLOPS、树莓派 4B 每帧 8.59 ms（arXiv 2503.02046）；LABNet 轻量注意力波束网络，5.2 万参数、6 麦 0.316 GMACs，可处理任意麦克风数与几何（arXiv 2507.16190）；神经方向滤波：3 麦圆阵 + 圆心 1 麦（直径 3 cm），87.4 万参数（arXiv 2511.07185，JASA 预印本）。"
    + (CN ? `5 + 圆心 vs 6 麦一圈（同房间同说话人配对，95% 区间按房间重抽样）：测向 ≤10° 远端安静 ${f1(c51n("doa10[无回声]"))} 个点 ${JSON.stringify(CN.pairs["doa10[无回声]"].ci)}，扬声器在下方 ${f1(c51n("doa10[下方]"))} ${JSON.stringify(CN.pairs["doa10[下方]"].ci)}，在两侧 ${f1(c51n("doa10[两侧]"))} ${JSON.stringify(CN.pairs["doa10[两侧]"].ci)}；双讲拾音（5 个预设波束）扬声器在下方 ${f1(c51n("g[离散5 · 测向][下方]"))} dB、在两侧 ${f1(c51n("g[离散5 · 测向][两侧]"))} dB；MVDR 远端安静 ${f1(c51n("g[MVDR · 实际][无回声]"))} dB。圆心麦克风让阵列在两侧扬声器方向的回声下测向更稳，但远端安静时测向略差。` : ""));
  key(s, "我们用的就是学术界的经典基线（SRP-PHAT + 超指向固定波束 + MVDR）；升级方向也一致：神经网络测向、神经网络估计噪声");
  const cenTxt = CN ? `5 + 圆心 已仿真：远端安静测向低 ${Math.round(-c51["doa10[无回声]"].diff)} 个点，扬声器在两侧高 ${Math.round(c51["doa10[两侧]"].diff)} 个点 → 等扬声器位置定了再选` : "【待确认】";
  const rows = [[bold(""), bold("学术界主流"), bold("我们（中屏）")],
    [bold("测向"), cell("SRP-PHAT、MUSIC → 神经网络；端侧：SRP-PHAT 特征 + 小 CNN，树莓派每帧 8.6 ms（2025）"), cell("SRP-PHAT 基线 → 小网络（已有预研）")],
    [bold("固定波束"), cell("延迟求和、超指向 / 差分（小孔径圆阵）"), cell("5 个稳健超指向预设波束，按测向切换")],
    [bold("自适应波束"), cell("MVDR；神经网络估计掩码再做 MVDR；轻量神经波束 5.2 万参数（2025）"), cell("阶段二稳健 MVDR；以后可加掩码估计")],
    [bold("构型"), cell("桌面一圈，或一圈 + 圆心（7 麦）；紧凑阵也有加圆心的（2025：3 麦 + 圆心）"), cell(`6 麦一圈；${cenTxt}`)]];
  rows.forEach((r) => r.forEach((c) => { c.options.fontSize = 12; }));
  table(s, rows, 0.6, 1.8, [1.8, 5.2, 5.1], [0.45, 0.75, 0.75, 0.75, 0.75]);
  T(s, "可借鉴：", { x: 0.6, y: 5.55, w: 12.1, h: 0.32, fontSize: 12.5, bold: true, color: COL.ring });
  para(s, ["测向小网络：多数按固定阵列训练，阵列定型后用我们的几何仿真生成训练数据；也有可处理任意几何的网络（LABNet 2025），需验证；定型前先用 SRP-PHAT",
    "构型：学术上有自动优化几何的方法（贝叶斯优化、神经网络联合优化）；我们只有 6 麦、尺寸受模组限制，先在仿真里比几个候选（半径 4 / 5 cm、5 + 圆心），不需要自动优化（判断）"],
    0.75, 5.9, 12.0, 0.9, { fontSize: 11.5, paraSpaceAfter: 3 });
}

// 5 形态与聚焦：线阵还是环形
{
  const b = (n, beam, f) => BF[n][beam][String(f)];
  const s = newSlide("形态与聚焦：线阵还是环形", "自由场计算（理想平面波、各向同性扩散噪声）；稳健超指向（白噪声增益 ≥ 0 dB），指向正前方；500 Hz 指向性含麦克风误差（增益 1 dB、相位 5°）",
    `对应 2027 规划第 8 页“形态与聚焦”一行（4 麦：线阵或小环，波束较宽；6 麦：线阵或环形，聚焦中等）。`
    + `指向性（对扩散噪声）500 Hz / 1 kHz / 2 kHz：6 麦环形 ${f1(b("6 麦环形 r5 cm", "SD0", 500).DI_err["1dB5°"])} / ${f1(b("6 麦环形 r5 cm", "SD0", 1000).DI_err["1dB5°"])} / ${f1(b("6 麦环形 r5 cm", "SD0", 2000).DI_err["1dB5°"])} dB；`
    + `4 麦小环 ${f1(b("4 麦小环 r5 cm", "SD0", 500).DI_err["1dB5°"])} / ${f1(b("4 麦小环 r5 cm", "SD0", 1000).DI_err["1dB5°"])} / ${f1(b("4 麦小环 r5 cm", "SD0", 2000).DI_err["1dB5°"])} dB；`
    + `6 麦线阵 17.5 cm ${f1(b("6 麦线阵 17.5 cm", "SD0", 500).DI_err["1dB5°"])} / ${f1(b("6 麦线阵 17.5 cm", "SD0", 1000).DI_err["1dB5°"])} / ${f1(b("6 麦线阵 17.5 cm", "SD0", 2000).DI_err["1dB5°"])} dB；`
    + `4 麦线阵 17.5 cm ${f1(b("4 麦线阵 17.5 cm", "SD0", 500).DI_err["1dB5°"])} / ${f1(b("4 麦线阵 17.5 cm", "SD0", 1000).DI_err["1dB5°"])} / ${f1(b("4 麦线阵 17.5 cm", "SD0", 2000).DI_err["1dB5°"])} dB。`
    + `2 麦端射（前后放，差分）1 kHz ${f1(b("2 麦端射 2.5 cm", "SD0", 1000).DI_err["1dB5°"])} dB，只能固定朝前。激进超指向（白噪声增益 −10 dB）6 麦环形 1 kHz 无误差 ${f1(b("6 麦环形 r5 cm", "SD−10", 1000).DI_dB)} dB，加误差后降到 ${f1(b("6 麦环形 r5 cm", "SD−10", 1000).DI_err["1dB5°"])} dB，所以采用稳健设计。`
    + "沿屏幕的线阵对正上方、正前方、正下方的时间差都相同，分不出来；水平环形对略低于阵列的说话人只损失 0.2–1.7 dB。");
  simTag(s, "自由场计算");
  key(s, "选环形：线阵左右更窄但上下不压；环形上下左右都压，低频也聚焦");
  img(s, AB("fig_forms.png"), 0.45, 1.62, 9.3);
  const RX5 = 10.0;
  T(s, "对应规划“形态与聚焦”", { x: RX5, y: 1.7, w: 2.8, h: 0.3, fontSize: 10.5, color: C.gray });
  T(s, "为什么选环形", { x: RX5, y: 2.0, w: 2.8, h: 0.35, fontSize: 13, bold: true, color: C.navy });
  const why = [["线阵上下不压", "上方、正前、下方分不出：空调和屏下扬声器都收进来", COL.red],
    ["环形上下都压", `上下压 ${f1(-FS["6 麦环形 r5 cm"].up_1000)}–${f1(-FS["6 麦环形 r5 cm"].up_2000)} dB；500 Hz 聚焦 ${f1(FS["6 麦环形 r5 cm"].di500)} dB（线阵 ${f1(FS["6 麦线阵 17.5 cm"].di500)}）`, COL.ring],
    ["宽窄看尺寸", "17.5 cm 线阵 4 麦与 6 麦一样宽；2 麦基本不聚焦", C.navy]];
  why.forEach(([h, t, c], i) => {
    const y = 2.45 + i * 1.45;
    s.addShape(p.shapes.RECTANGLE, { x: RX5, y, w: 0.06, h: 1.05, fill: { color: c }, line: { type: "none" } });
    T(s, h, { x: RX5 + 0.16, y, w: 2.6, h: 0.3, fontSize: 11.5, bold: true, color: c });
    T(s, t, { x: RX5 + 0.16, y: y + 0.34, w: 2.62, h: 0.9, fontSize: 11, color: C.ink });
  });
}

// 6 摆放位置：拾音与测向（房间仿真，与第 9–11、13 页同一批房间）
{
  const PG = (c, k) => A(c, P(c).form === "端射" ? "不可转向" : "离散5 · 测向", k);    // 端射只能固定朝前
  const pick = [[RING6, "模组 · 6 麦环形", COL.ring], [RING4, "模组 · 4 麦小环", COL.ring], [EF4, "模组 · 4 麦端射", COL.endfire],
    [BOT6, "下边框 · 6 麦线阵", COL.bot], [BOT4, "下边框 · 4 麦线阵", COL.bot], [TOP6, "上边框 · 6 麦线阵", COL.top], [TOP4, "上边框 · 4 麦线阵", COL.top], [END6, "两端 · 6 麦", COL.ends]]
    .sort((a, b) => PG(b[0], "合计下方") - PG(a[0], "合计下方"));
  const doa = [[BOT6, "下边框 · 6 麦线阵", COL.bot], [BOT4, "下边框 · 4 麦线阵", COL.bot], [RING6, "模组 · 6 麦环形", COL.ring], [TOP6, "上边框 · 6 麦线阵", COL.top],
    [TOP4, "上边框 · 4 麦线阵", COL.top], [END6, "两端 · 6 麦", COL.ends], [RING4, "模组 · 4 麦小环", COL.ring]]
    .sort((a, b) => Adoa(b[0], "无回声") - Adoa(a[0], "无回声"));
  const quiet = pick.map(([c]) => PG(c, "合计无回声"));
  const s = newSlide("摆放位置：拾音与测向", SIMA_S + `；拾音 = 5 个预设波束按测向选（端射固定朝前），双讲、扬声器在屏幕下方；远端安静时各方案只差 ${f1(Math.min(...quiet))}–${f1(Math.max(...quiet))} dB；13 种方案的初筛（理想麦克风）见附录 B，排序基本一致`,
    `拾音（双讲，扬声器在屏幕两侧）：6 麦环形 ${f1(PG(RING6, "合计两侧"))} dB、下边框 6 麦线阵 ${f1(PG(BOT6, "合计两侧"))} dB、上边框 6 麦线阵 ${f1(PG(TOP6, "合计两侧"))} dB、两端 6 麦 ${f1(PG(END6, "合计两侧"))} dB。`
    + `分项（扬声器在下方）：回声 环形 ${f1(PG(RING6, "回声下方"))} dB、下边框线阵 ${f1(PG(BOT6, "回声下方"))} dB、上边框线阵 ${f1(PG(TOP6, "回声下方"))} dB；吊顶空调 环形 ${f1(PG(RING6, "空调"))} dB、下边框线阵 ${f1(PG(BOT6, "空调"))} dB。`
    + `测向（双讲、扬声器在下方）：下边框 6 麦 ${Math.round(Adoa(BOT6, "下方"))}%、6 麦环形 ${Math.round(Adoa(RING6, "下方"))}%、上边框 6 麦 ${Math.round(Adoa(TOP6, "下方"))}%、两端 6 麦 ${Math.round(Adoa(END6, "下方"))}%、4 麦小环 ${Math.round(Adoa(RING4, "下方"))}%。`
    + "原因：线阵测的是与阵列轴线的夹角，人比上边框低时方位被拉向正前方；4 麦小环能分前后，屏幕后的前墙反射成为单独的“声源”；两端分开间距 1.3–1.8 m，近场 + 栅瓣。无反射时各阵列测向误差为 0（已核实）。"
    + "上边框 4 麦线阵、两端 6 麦为补跑（同一批房间与座位，开口时刻等随机量不同）。初筛仿真（理想麦克风、只有中型会议室，附录 B）绝对数字更高，排序基本一致（4 麦小环测向在初筛中排最后，本仿真与上边框 6 麦持平）。");
  simTag(s, "仿真 · 中、小会议室");
  key(s, `拾音看 ① 摄像头模组环形（双讲 ${f1(PG(RING6, "合计下方"))} dB，压住扬声器回声）；测向看 ③ 下边框线阵（${Math.round(Adoa(BOT6, "无回声"))}–${Math.round(Adoa(BOT4, "无回声"))}%）；② 上边框线阵、④ 两角不推荐`);
  T(s, "拾音：双讲时比单个麦克风提高的信噪比（+3 dB ≈ 噪声减半）", { x: 0.6, y: 1.7, w: 6.0, h: 0.35, fontSize: 12, bold: true, color: C.navy });
  hbars(s, pick.map(([c, n, col]) => ({ name: tag(n), value: Math.max(0.05, PG(c, "合计下方")), label: `${PG(c, "合计下方") >= 0 ? "+" : "−"}${f1(Math.abs(PG(c, "合计下方")))} dB`, color: col })),
    0.6, 2.1, 6.0, 0.47, { vmax: 8, nameW: 2.4, fs: 10 });
  T(s, "测向：开口 0.5 s 内方向误差 ≤10° 的比例", { x: 6.85, y: 1.7, w: 6.0, h: 0.35, fontSize: 12, bold: true, color: C.navy });
  hbars(s, doa.map(([c, n, col]) => ({ name: tag(n), value: Adoa(c, "无回声"), label: `${Math.round(Adoa(c, "无回声"))}%`, color: col })),
    6.85, 2.1, 5.95, 0.47, { vmax: 100, nameW: 2.4, fs: 10 });
  const why = [["环形能压上下", `屏下扬声器回声：环形压 ${f1(PG(RING6, "回声下方"))} dB，下边框线阵 ${f1(PG(BOT6, "回声下方"))}、上边框 ${f1(PG(TOP6, "回声下方"))} dB`],
    ["上边框线阵测偏", "人比阵列低，方位被拉向正前方"],
    ["4 麦小环测向差", "前墙反射被当成另一个声源"]];
  why.forEach(([h, t], i) => {
    const x = 0.6 + i * 4.1;
    T(s, h, { x, y: 5.95, w: 3.9, h: 0.3, fontSize: 11, bold: true, color: C.ink });
    T(s, t, { x, y: 6.25, w: 3.9, h: 0.5, fontSize: 10, color: C.gray });
  });
}

// 9 数量：2 / 4 / 6 麦
{
  const arrs = [[BOT2, "2 麦 · 下边框 6 cm", COL.bot], [RING4, "4 麦 · 小环 r5（模组）", COL.ring], [BOT4, "4 麦 · 线阵 17.5 cm（下边框）", COL.bot],
    [RING6, "6 麦 · 环形 r5（模组）", COL.ring], [BOT6, "6 麦 · 线阵 17.5 cm（下边框）", COL.bot]];
  const M = (n) => Number(n.match(/^(\d)/)[1]);
  const s = newSlide("数量：2 / 4 / 6 麦", SIMA_S + "；计算量为估算（16 kHz，STFT 512 / 256；回声消除子带 NLMS 200 ms；MVDR 按保守估计）",
    `端射（只能朝前、不能测向）：2 麦 2.5 cm 拾音 ${f1(A(EF2, "不可转向", "合计无回声"))} / ${f1(A(EF2, "不可转向", "合计下方"))} dB，4 麦 4.5 cm ${f1(A(EF4, "不可转向", "合计无回声"))} / ${f1(A(EF4, "不可转向", "合计下方"))} dB（远端安静 / 双讲）。`
    + "计算量：阶段一 = 5 个预设波束 + SRP-PHAT 测向 + 每个麦克风一路回声消除；阶段二再加 MVDR（按每 0.1 s 特征分解的保守估计）。6 麦比 4 麦多出的主要是回声消除（每麦一路）、测向（麦克风对 15 vs 6）和 MVDR。");
  simTag(s, "仿真 · 中、小会议室");
  key(s, `6 比 4 麦：拾音只多 ≤0.8 dB，环形测向 ${Math.round(Adoa(RING6, "无回声"))}% vs ${Math.round(Adoa(RING4, "无回声"))}%，计算量约 ${f1(cmp(6, ST1) / cmp(4, ST1))}–${f1(cmp(6, ST2) / cmp(4, ST2))} 倍；2 麦波束不到 1 dB，不够用`);
  const rows = [[bold("方案"), ctr("测向 ≤10°\n远端安静 / 双讲"), ctr("拾音（dB）\n5 波束按测向"), ctr("拾音（dB）\n稳健 MVDR"), ctr("换人 2 s 内未对准\n（远端安静）"), ctr("计算量（M 次/s）\n阶段一 / 二")]];
  arrs.forEach(([a, n, c]) => {
    rows.push([bold(tag(n), { color: c }), ctr(`${Math.round(Adoa(a, "无回声"))}% / ${Math.round(Adoa(a, "下方"))}%`),
      ctr(`${f1(A(a, "离散5 · 测向", "合计无回声"))} / ${f1(A(a, "离散5 · 测向", "合计下方"))}`), ctr(`${f1(A(a, "MVDR · 实际", "合计无回声"))} / ${f1(A(a, "MVDR · 实际", "合计下方"))}`),
      ctr(`${Math.round(A2("无回声", a, "连续 · 测向")["2s内未对上%"])}%`), ctr(`${Math.round(cmp(M(n), ST1))} / ${Math.round(cmp(M(n), ST2))}`)]);
  });
  table(s, rows, 0.6, 1.8, [3.1, 1.9, 1.75, 1.75, 1.45, 2.18], [0.62, 0.48, 0.48, 0.48, 0.48, 0.48]);
  T(s, "远端安静 = 只有空调与自噪声；双讲 = 远端也在说话，扬声器回声残留进麦克风", { x: 0.6, y: 4.88, w: 12.1, h: 0.4, fontSize: 10, color: C.gray });
  const pts = [["mic_134074", "2 麦", "波束提升 ≤0.9 dB，只能判断大致方向"],
    ["mic_2A9D8F", "4 麦", "拾音接近 6 麦；测向弱，需摄像头辅助"],
    ["mic_2A9D8F", "6 麦", "测向、拾音都稳，换人对准最快"]];
  pts.forEach(([ic, h, t], i) => {
    const x = 0.6 + i * 4.1;
    icon(s, ic, x, 5.35, 0.4);
    T(s, h, { x: x + 0.5, y: 5.33, w: 3.4, h: 0.4, fontSize: 13, bold: true, color: C.navy, valign: "middle" });
    T(s, t, { x: x + 0.5, y: 5.78, w: 3.5, h: 0.7, fontSize: 12, color: C.ink });
  });
}

// 7 波束方向①：要不要转
{
  const R = (arr, b) => angGain(arr, "会议室", b), Q = (arr, b) => angGain(arr, "消声", b);
  const avg = (arr, lay) => ANG[`${arr}|${lay}|平均`]["转"] - ANG[`${arr}|${lay}|平均`]["不转"];
  const s = newSlide("波束方向①：要不要转", SIMA_S + "；消声对照 20 个房间；指标：早期语音（直达声 + 50 ms）对扩散噪声的提升",
    `按布局平均（转向比不转向多出的 dB）：中型（长桌） 环形 ${f1(avg(RING6, "长桌"))}、线阵 ${f1(avg(BOT6, "长桌"))}；小会议室 环形 ${f1(avg(RING6, "小会议室"))}、线阵 ${f1(avg(BOT6, "小会议室"))}。`
    + `说话人方位分布：中型（长桌） 中位 ${BS.az_dist["长桌"].p50}°，>30° 只占 ${BS.az_dist["长桌"][">30°%"]}%；小会议室 中位 ${BS.az_dist["小会议室"].p50}°，>30° 占 ${BS.az_dist["小会议室"][">30°%"]}%。`
    + "房间里收益只有消声时的 40–60%：早期语音里含前墙、桌面、地面的反射，来自不同方向，波束对准直达声也只拿到一部分。");
  simTag(s, "仿真 · 中、小会议室");
  key(s, `要能转：人偏 40° 以上时不转向少 ${f1(R(RING6, "40-66"))}–${f1(R(BOT6, "40-66"))} dB；长桌会议室多数人在 ±30° 内，差别小`);
  img(s, FIG("fig_steer_angle.png"), 0.45, 1.75, 8.6);
  const rows = [["消声（理论）", `偏 40–65°：环形少 ${f1(Q(RING6, "40-66"))} dB、线阵少 ${f1(Q(BOT6, "40-66"))} dB`, C.gray],
    ["会议室（混响）", `偏 40–65°：环形少 ${f1(R(RING6, "40-66"))} dB、线阵少 ${f1(R(BOT6, "40-66"))} dB`, COL.ring],
    ["中型会议室（长桌）", `${Math.round(100 - BS.az_dist["长桌"][">30°%"])}% 的人在 ±30° 内，平均差 ≤${f1(Math.max(avg(RING6, "长桌"), avg(BOT6, "长桌")))} dB`, C.navy],
    ["小会议室 / 靠前坐", `${Math.round(BS.az_dist["小会议室"][">30°%"])}% 的人偏过 30°，平均差 ${f1(avg(RING6, "小会议室"))}–${f1(avg(BOT6, "小会议室"))} dB`, C.navy]];
  rows.forEach(([h, t, c], i) => {
    const y = 1.85 + i * 1.12;
    s.addShape(p.shapes.RECTANGLE, { x: 9.3, y, w: 0.08, h: 0.92, fill: { color: c }, line: { type: "none" } });
    T(s, h, { x: 9.5, y, w: 3.3, h: 0.36, fontSize: 12.5, bold: true, color: C.ink });
    T(s, t, { x: 9.5, y: y + 0.38, w: 3.3, h: 0.6, fontSize: 11, color: C.gray });
  });
  T(s, "→ 要覆盖 ±60° 的座位，波束必须能转；怎么转见下一页", { x: 0.6, y: 6.25, w: 12.1, h: 0.4, fontSize: 12, bold: true, color: COL.ring });
}

// 8 波束方向②：怎么转
{
  const s = newSlide("波束方向②：怎么转", SIMA_S + "；测向 SRP-PHAT 开口后 0.5 s；自适应的噪声在开口前 1 s 估计",
    `5 个预设波束（±60° 均匀）：按真实方位选 ${f1(A(RING6, "离散5 · 理想", "合计下方"))} dB、按测向选 ${f1(A(RING6, "离散5 · 测向", "合计下方"))} dB、按能量选 ${f1(A(RING6, "离散5 · 能量", "合计下方"))} dB（环形，双讲）；`
    + `8 个预设波束 ${f1(A(RING6, "离散8 · 测向", "合计下方"))} dB、连续指向 ${f1(A(RING6, "连续 · 测向", "合计下方"))} dB。指向偏 10° / 20°：环形少 ${f1(A(RING6, "连续 · 理想", "合计下方") - A(RING6, "连续 · 偏10°", "合计下方"))} / ${f1(A(RING6, "连续 · 理想", "合计下方") - A(RING6, "连续 · 偏20°", "合计下方"))} dB，线阵少 ${f1(A(BOT6, "连续 · 理想", "合计下方") - A(BOT6, "连续 · 偏10°", "合计下方"))} / ${f1(A(BOT6, "连续 · 理想", "合计下方") - A(BOT6, "连续 · 偏20°", "合计下方"))} dB。`
    + `理想噪声估计的 MVDR：环形 ${f1(A(RING6, "MVDR · 理想", "合计下方"))} dB，但早期语音被压 ${f1(-A(RING6, "MVDR · 理想", "早期损失下方"))} dB——指向按水平面、无误差设计，与真实（仰角、麦克风误差、前墙反射）不一致，MVDR 把一部分说话人当干扰压掉；加白噪声增益约束（稳健）后语音损失 ${f1(-A(RING6, "MVDR · 实际", "早期损失无回声"))} dB。`
    + `用预设波束中心代替测向方位做 MVDR：${f1(A(RING6, "MVDR · 离散5", "合计下方"))} vs ${f1(A(RING6, "MVDR · 实际", "合计下方"))} dB。`);
  simTag(s, "仿真 · 中、小会议室");
  key(s, "5 个预设波束按测向切换就够；再往上的增益在稳健 MVDR，前提是只在没人说话时估计噪声");
  img(s, FIG("fig_steer_methods.png"), 0.45, 1.7, 8.3);
  const ok = [`预设波束 = 事先算好的固定朝向；5 个 ≈ 连续指向，只差 ${f1(Math.abs(A(RING6, "连续 · 测向", "合计下方") - A(RING6, "离散5 · 测向", "合计下方")))} dB`,
    `指向偏 10° 只少 ${f1(A(RING6, "连续 · 理想", "合计下方") - A(RING6, "连续 · 偏10°", "合计下方"))} dB → 测向 ±10° 够用`,
    `按能量选波束：双讲时少 ${f1(A(RING6, "离散5 · 测向", "合计下方") - A(RING6, "离散5 · 能量", "合计下方"))} dB，要按测向选`,
    `稳健 MVDR：再 +${f1(A(RING6, "MVDR · 实际", "合计下方") - A(RING6, "连续 · 测向", "合计下方"))}–${f1(A(RING6, "MVDR · 实际", "合计无回声") - A(RING6, "连续 · 测向", "合计无回声"))} dB（上限）`];
  para(s, ok, 8.95, 1.8, 3.85, 3.2, { fontSize: 12, paraSpaceAfter: 8 });
  s.addShape(p.shapes.RECTANGLE, { x: 8.95, y: 5.3, w: 3.85, h: 1.2, fill: { color: "FDEDEC" }, line: { color: COL.red, width: 0.75 } });
  T(s, "风险", { x: 9.1, y: 5.37, w: 3.6, h: 0.32, fontSize: 12, bold: true, color: COL.red });
  T(s, `说话人混进噪声估计：MVDR 反把说话人压低 ${f1(-A(RING6, "MPDR · 含说话人", "早期损失无回声"))} dB，需可靠的语音检测`,
    { x: 9.1, y: 5.72, w: 3.6, h: 0.75, fontSize: 11, color: C.ink });
}

// 12 方案复核：与竞品同类配置比较（同一批房间，含大会议室）
{
  const CN = fs.existsSync(path.join(OUTD, "scheme_review_center_summary.json")) ? J("scheme_review_center_summary.json") : null;
  const C51 = CN ? CN.all["摄像头模组 · 5 麦环形 r5 + 圆心 1 麦"] : null;
  const R4 = "摄像头模组 · 6 麦水平环形 r4", XM = "摄像头模组 · 4 麦方阵 6.6 cm", RB = "下边框 · 6 麦线阵 17.5 cm", NE = "摄像头模组 · 4 麦端射 4.5 cm";
  const sp = (n) => (SP && SP[n] ? Math.round(SP[n]["doa10[两侧]"]) : null);
  const s = newSlide("与竞品同类配置比较", RVSRC + "；竞品同类配置按公开资料（麦克风数、孔径）搭建，非竞品实测；含大会议室、回声按屏前 2.5 m 的人定标，绝对数字低于第 8–11 页，只比排序",
    `测向 ≤10°（远端安静 / 双讲扬声器在下方 / 双讲扬声器在两侧）：${[RV6, R4, "摄像头模组 · 6 麦水平环形 r7.5", XM, RB, "下边框 · 4 麦线阵 17.5 cm", "上边框 · 6 麦线阵 17.5 cm", "摄像头前脸 · 6 麦竖直环形 r5", "摄像头前脸 · 6 麦 2×3 平面阵"].map((n) => `${n} ${Math.round(RA(n)["doa10[无回声]"])} / ${Math.round(RA(n)["doa10[下方]"])} / ${Math.round(RA(n)["doa10[两侧]"])}%`).join("；")}。`
    + (SP ? `测向只搜 ±75°（屏蔽扬声器方向）后扬声器在两侧：${Object.keys(SP).map((n) => `${n} ${sp(n)}%`).join("；")}。` : "")
    + (C51 ? `5 麦环形 r5 + 圆心 1 麦（同一批房间）：测向 ${Math.round(C51["doa10[无回声]"])} / ${Math.round(C51["doa10[下方]"])} / ${Math.round(C51["doa10[两侧]"])}%，双讲拾音下方 ${f1(C51["g[离散5 · 测向][下方]"])}、两侧 ${f1(C51["g[离散5 · 测向][两侧]"])} dB。` : "")
    + `Neat 类（4 麦端射只朝前拾音，不能测向；Neat 另配测向麦克风）：双讲下方 ${f1(RA(NE)["g[不可转向][下方]"])}、两侧 ${f1(RA(NE)["g[不可转向][两侧]"])} dB。`
    + "竞品同类配置的孔径：XMOS XVF3800 官方方阵 66 mm；Rally Bar 孔径未公开，按 17.5 cm 设定；扬声器按中屏装在屏幕上，与 Rally Bar 扬声器在条内不同。");
  simTag(s, "仿真 · 小、中、大会议室");
  key(s, `扬声器在屏下：只有 6 麦环形拾音、测向都靠前；扬声器在两侧：环形测向只有 ${Math.round(RA(RV6)["doa10[两侧]"])}%，要屏蔽扬声器方向或改半径 4 cm`, { h: 0.5 });
  const G = (v, c) => ctr(f1(v), c ? { bold: true, color: c } : {});
  const D = (v, c, extra) => ctr(`${Math.round(v)}%` + (extra || ""), c ? { bold: true, color: c } : {});
  const GOOD = COL.ring, BAD = COL.red;
  const H = (t) => ctr(t, {});
  const rows = [[cell("方案"), H("双讲拾音（dB）\n扬声器在下方"), H("双讲拾音（dB）\n扬声器在两侧"), H("测向\n远端安静"), H("测向\n扬声器在下方"), H("测向\n扬声器在两侧"), cell("缺什么")],
    [bold("我们：6 麦环形 r5", { color: COL.ring }), G(RA(RV6)["g[离散5 · 测向][下方]"], GOOD), G(RA(RV6)["g[离散5 · 测向][两侧]"], GOOD), D(RA(RV6)["doa10[无回声]"]), D(RA(RV6)["doa10[下方]"]),
      D(RA(RV6)["doa10[两侧]"], BAD, sp(RV6) != null ? `\n屏蔽后 ${sp(RV6)}%` : ""), cell("扬声器在两侧时测向低")],
    [bold("备选：6 麦环形 r4", { color: COL.ring }), G(RA(R4)["g[离散5 · 测向][下方]"], GOOD), G(RA(R4)["g[离散5 · 测向][两侧]"], GOOD), D(RA(R4)["doa10[无回声]"]), D(RA(R4)["doa10[下方]"]),
      D(RA(R4)["doa10[两侧]"], null, sp(R4) != null ? `\n屏蔽后 ${sp(R4)}%` : ""), cell(`远端安静测向略低（${Math.round(RA(R4)["doa10[无回声]"])} vs ${Math.round(RA(RV6)["doa10[无回声]"])}%）`)],
    [bold("备选：5 麦环形 + 圆心", { color: COL.ring }), ...(C51 ? [G(C51["g[离散5 · 测向][下方]"], GOOD), G(C51["g[离散5 · 测向][两侧]"], GOOD), D(C51["doa10[无回声]"]), D(C51["doa10[下方]"]), D(C51["doa10[两侧]"]), cell("远端安静测向略低")] : [ctr("—"), ctr("—"), ctr("—"), ctr("—"), ctr("—"), cell("—")])],
    [bold("Rally Bar 类：屏下 6 麦线阵", { color: COL.bot }), G(RA(RB)["g[离散5 · 测向][下方]"], BAD), G(RA(RB)["g[离散5 · 测向][两侧]"], BAD), D(RA(RB)["doa10[无回声]"], GOOD), D(RA(RB)["doa10[下方]"], GOOD), D(RA(RB)["doa10[两侧]"], GOOD), cell("压不住扬声器回声，双讲拾音低")],
    [bold("XMOS 类：4 麦方阵 6.6 cm", { color: C.gray }), G(RA(XM)["g[离散5 · 测向][下方]"], GOOD), G(RA(XM)["g[离散5 · 测向][两侧]"], GOOD), D(RA(XM)["doa10[无回声]"], BAD), D(RA(XM)["doa10[下方]"], BAD), D(RA(XM)["doa10[两侧]"]), cell(`测向低；6 m 外只剩 ${Math.round(RD(XM, "6–8 m"))}%`)],
    [bold("Neat 类：4 麦端射", { color: COL.endfire }), G(RA(NE)["g[不可转向][下方]"]), G(RA(NE)["g[不可转向][两侧]"]), ctr("—"), ctr("—"), ctr("—"), cell("只朝前，不能测向（另配测向麦）")]];
  rows.forEach((r, i) => r.forEach((c) => { c.options.fontSize = i ? 11 : 10.5; }));
  table(s, rows, 0.6, 1.8, [2.75, 1.45, 1.45, 1.1, 1.25, 1.3, 2.8], [0.6, 0.52, 0.52, 0.4, 0.4, 0.4, 0.4]);
  T(s, [{ text: "■ ", options: { color: GOOD } }, { text: "该项靠前　", options: { color: C.gray } }, { text: "■ ", options: { color: BAD } }, { text: "该项明显落后；拾音 = 5 个预设波束按测向切换（Neat 类为固定朝前）；全部 11 种方案见附录 H", options: { color: C.gray } }],
    { x: 0.6, y: 5.12, w: 12.1, h: 0.28, fontSize: 10 });
  const box2 = [["扬声器在屏下", COL.ring, `选 6 麦环形 r5：拾音比屏下线阵高 ${f1(RA(RV6)["g[离散5 · 测向][下方]"] - RA(RB)["g[离散5 · 测向][下方]"])} dB，测向 ${Math.round(RA(RV6)["doa10[无回声]"])}% vs ${Math.round(RA(RB)["doa10[无回声]"])}%，略低；测向差距可由摄像头人脸细调补上（判断）`],
    ["扬声器在两侧", COL.red, `环形拾音仍高（${f1(RA(RV6)["g[离散5 · 测向][两侧]"])}–${f1(RA(R4)["g[离散5 · 测向][两侧]"])} vs ${f1(RA(RB)["g[离散5 · 测向][两侧]"])} dB），测向 ${Math.round(RA(RV6)["doa10[两侧]"])}%：屏蔽扬声器方向后 ${sp(RV6)}%，改 r4 为 ${sp(R4)}%，仍低于屏下线阵 ${Math.round(RA(RB)["doa10[两侧]"])}% → 由摄像头人脸补（判断）`]];
  box2.forEach(([h, c, t], i) => {
    const x = 0.6 + i * 6.15;
    s.addShape(p.shapes.RECTANGLE, { x, y: 5.48, w: 5.95, h: 0.92, fill: { color: C.bg }, line: { type: "none" } });
    s.addShape(p.shapes.RECTANGLE, { x, y: 5.48, w: 0.07, h: 0.92, fill: { color: c }, line: { type: "none" } });
    T(s, h, { x: x + 0.18, y: 5.5, w: 5.7, h: 0.3, fontSize: 12, bold: true, color: c });
    T(s, t, { x: x + 0.18, y: 5.8, w: 5.7, h: 0.58, fontSize: 10.5, color: C.ink });
  });
  T(s, `→ 扬声器位置【待确认】决定半径（r5 / r4）；环形多出的双讲拾音取决于回声残留，只剩晚期混响时从 ${f1(RA(RV6)["g[离散5 · 测向][下方]"] - RA(RB)["g[离散5 · 测向][下方]"])} dB 降到约 ${f1(RA(RV6)["g[离散5 · 测向][下方·晚期]"] - RA(RB)["g[离散5 · 测向][下方·晚期]"])} dB，需样机实测`,
    { x: 0.6, y: 6.47, w: 12.2, h: 0.4, fontSize: 11, bold: true, color: COL.red });
}

// 13 推荐方案与下一步
{
  const s = newSlide("推荐方案与下一步", SIMA_S + "；两端分开取自初筛仿真；振动、遮挡与衍射未建模，需样机实测",
    "推荐理由：一个阵列同时满足测向与拾音；环形各方位聚焦一致，5 个预设波束即可，不依赖精确测向；回声来自屏幕下方或两侧都能压住。"
    + "回声消除放在波束之前（每个麦克风一路）或每个预设波束一路：波束切换时回声路径不变，不需要重新收敛；放在波束之后只需一路，但每次转向都要重新收敛（公开资料：Kellermann, ICASSP 1997；Crestron 专利 US10854216B2 写明常规做法是回声消除放在波束之前、固定波束可每个波束一路；Interspeech 2024 Schwartz、Gannot 指出放在前面回声效果更好、放在后面省算力，见附录 F）。");
  simTag(s, "仿真 · 中、小会议室");
  key(s, "主方案：摄像头模组 6 麦环形 + 5 个预设波束（按测向切换）+ 回声消除在前；阶段二加稳健 MVDR");
  const r = (a) => [`${Math.round(Adoa(a, "无回声"))}%`, `${f1(A(a, "离散5 · 测向", "合计下方"))} / ${f1(A(a, "MVDR · 实际", "合计下方"))}`];
  table(s, [[bold("方案"), cell("配置"), ctr("测向"), ctr("拾音（双讲，dB）\n5 波束 / MVDR"), ctr("计算量（M 次/s）\n阶段一 / 二"), cell("适用")],
    [bold("主方案", { color: COL.ring }), cell("6 麦环形，半径 4–5 cm，水平放在摄像头模组（底座不随云台转）"), ctr(r(RING6)[0], { bold: true, color: COL.ring }), ctr(r(RING6)[1], { bold: true, color: COL.ring }), ctr(`${Math.round(cmp(6, ST1))} / ${Math.round(cmp(6, ST2))}`), cell("测向与拾音都要")],
    [bold("低成本", { color: COL.endfire }), cell("4 麦小环，半径约 5 cm；方向由摄像头（人脸）辅助"), ctr(r(RING4)[0]), ctr(r(RING4)[1]), ctr(`${Math.round(cmp(4, ST1))} / ${Math.round(cmp(4, ST2))}`), cell("拾音优先、成本敏感")],
    [bold("测向优先"), cell("下边框 4–6 麦线阵 17.5 cm（接近嘴高）"), ctr(`${Math.round(Adoa(BOT4, "无回声"))}% / ${Math.round(Adoa(BOT6, "无回声"))}%`), ctr(r(BOT6)[1]), ctr(`${Math.round(cmp(4, ST1))}–${Math.round(cmp(6, ST1))}`), cell("主要用于转摄像头")],
    [bold("不推荐", { color: COL.red }), cell("上边框线阵、两角分开、2 麦"), ctr("—"), ctr("—"), ctr("—"), cell("—")]],
    0.6, 1.75, [1.2, 4.55, 0.95, 1.95, 1.85, 1.63], [0.6, 0.48, 0.48, 0.48, 0.62]);
  T(s, [{ text: "竞品同类配置比较：", options: { bold: true, color: TAGC["仿真 · 小、中、大会议室"] } },
    { text: `加入大会议室与竞品同类配置（XMOS 类 4 麦方阵、Rally Bar 类屏下线阵）后，扬声器在屏下时仍只有此方案双讲拾音与测向都靠前；扬声器在两侧时需屏蔽扬声器方向或改半径 4 cm。大会议室：排序不变，但 8 m 外测向降到约 ${Math.round(RV.main.by_dist[RV6]["8–20 m"]["doa10[无回声]"])}%（2–4 m 为 ${Math.round(RV.main.by_dist[RV6]["2–4 m"]["doa10[无回声]"])}%，附录 C），是否加扩展麦克风【待确认】`, options: { color: C.ink } }],
    { x: 0.6, y: 4.36, w: 12.1, h: 0.56, fontSize: 11, valign: "middle" });
  const cols = [["系统配置", C.navy, ["5 个预设波束（4–8 kHz 约 10 个），按测向选",
      "回声消除放在波束之前（切换波束不用重新收敛）",
      "测向屏蔽扬声器方向，远端说话时冻结",
      "阶段二：稳健 MVDR（没人说话时更新噪声）"]],
    ["与结构 / 硬件确认【待确认】", COL.endfire, ["模组能否放下直径 8–10 cm 的一圈",
      "扬声器位置与隔振（业界做法见附录 F）",
      "麦克风一致性 ≤1 dB / 5°；云台转动时阵列不动"]],
    ["下一步", COL.ring, ["实物录音验证（与 XMOS 评估板对比）",
      "声源定位：SRP-PHAT 基线 → 小网络",
      "MVDR 与语音 / 双讲检测联调"]]];
  cols.forEach(([h, c, items], i) => {
    const x = 0.6 + i * 4.1;
    s.addShape(p.shapes.RECTANGLE, { x, y: 5.0, w: 0.07, h: 1.75, fill: { color: c }, line: { type: "none" } });
    T(s, h, { x: x + 0.18, y: 4.98, w: 3.8, h: 0.35, fontSize: 12.5, bold: true, color: c === C.navy ? C.navy : c });
    para(s, items, x + 0.15, 5.35, 3.85, 1.45, { fontSize: 11.5, paraSpaceAfter: 4 });
  });
}

// 附录 A：换人、高频、上下
{
  const fx = (n) => Object.fromEntries(Object.entries(HE.fixed5[n]).map(([k, v]) => [k, v.map(f1)]));
  const ri = A2("下方", RING6, "理想"), rc = A2("下方", RING6, "连续 · 测向"), ri0 = A2("无回声", RING6, "理想"), rc0 = A2("无回声", RING6, "连续 · 测向");
  const s = newSlide("附录 A：换人、高频、上下", "左：房间仿真，360 次换人（A 说 2 s → 停 0.3 s → B 说 2 s），每 0.1 s 决策；右：自由场计算，稳健超指向",
    `换人：测向跟踪每 0.1 s 测一次，连续 3 次一致才切换。B 开口后头 0.5 s：理想 ${f1(ri0["0–0.5s"].mean)} / ${f1(ri["0–0.5s"].mean)} dB，按测向连续指向 ${f1(rc0["0–0.5s"].mean)} / ${f1(rc["0–0.5s"].mean)} dB（远端安静 / 双讲）。`
    + `高频：5 个预设波束在 4–8 kHz 的平均损失 环形 ${fx("6 麦环形 r5 cm")["4–8 kHz"][0]} dB、线阵 ${fx("6 麦线阵 17.5 cm")["4–8 kHz"][0]} dB。栅瓣（转到 45° 时出现与主瓣相当的假波束）：4 麦线阵 17.5 cm（间距 5.8 cm）约 4 kHz 起，6 麦线阵 17.5 cm（3.5 cm）约 6 kHz 起，4 麦小环 r5（边长 7.1 cm）3–4 kHz 起。`
    + `上下：摄像头模组看说话人的仰角 10 / 50 / 90% 分位 ${HE.elev_dist[RING6].p10} / ${HE.elev_dist[RING6].p50} / ${HE.elev_dist[RING6].p90}°。`);
  simTag(s, "仿真 · 中、小会议室");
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

// 附录 B：13 种摆放方案
{
  const s = newSlide("附录 B：13 种摆放方案的完整结果（初筛仿真）", "初筛仿真：80 个中型会议室（长桌），每方案 480 个样本，理想麦克风；拾音为稳健超指向、可转向（端射为固定朝前），扬声器在屏幕下方",
    "完整逐样本结果：code/ssl_baseline/out/screen_placement.json；汇总：screen_placement_summary.json。*MVDR（理想噪声）：噪声协方差用真实值，同时把说话人的早期语音压低约 4–9 dB（房间仿真），只作参照。");
  simTag(s, "初筛 · 理想麦克风");
  const all = ["上边框 · 2 麦 6 cm", TOP4, TOP6, "下边框 · 2 麦 6 cm", BOT4, BOT6, "两端 · 2 麦", END4, END6, RING4, RING6, EF2, EF4];
  const rows = [[bold("方案"), ctr("测向 空调"), ctr("测向 +回声下方"), ctr("拾音 扬声器下方"), ctr("拾音 扬声器两侧"), ctr("固定 5 个"), ctr("MVDR（理想噪声）*")]];
  all.forEach((c) => {
    const q = P(c), ef = q.form === "端射";
    rows.push([cell(tag(c), { fontSize: 10.5 }), ctr(ef ? "—" : pc(q["doa_acc10_空调"]), { fontSize: 10.5 }), ctr(ef ? "—" : pc(q["doa_acc10_回声下方"]), { fontSize: 10.5 }),
      ctr(f1(steerG(c, "合计下方")), { fontSize: 10.5 }), ctr(f1(steerG(c, "合计两侧")), { fontSize: 10.5 }), ctr(ef ? "—" : f1(g(c, "固定5 SD0", "合计下方")), { fontSize: 10.5 }),
      ctr(f1(g(c, "MVDR（回声下方）", "合计下方")), { fontSize: 10.5, color: C.gray })]);
  });
  table(s, rows, 0.6, 1.35, [3.4, 1.3, 1.5, 1.6, 1.6, 1.3, 1.43], [0.42, ...all.map(() => 0.38)]);
}

// 附录 C：房间大小、距离、双讲与头部朝向
{
  const HD = RV._head.all, HM = RV._head.main_same_rooms, n6 = RV6, b6 = "下边框 · 6 麦线阵 17.5 cm", x4 = "摄像头模组 · 4 麦方阵 6.6 cm";
  const s = newSlide("附录 C：房间大小、距离、双讲与头部朝向", RVSRC + "；头部朝向：中型（长桌）+ 小会议室各 20 间单独仿真",
    `房间统计（第 12 页仿真）：小会议室 ${RV.main.room_stats["小会议室"].L.join("–")} × ${RV.main.room_stats["小会议室"].W.join("–")} m，人离阵列 10 / 50 / 90% 分位 ${RV.main.room_stats["小会议室"].dist_p10_50_90.join(" / ")} m；`
    + `中型（长桌）${RV.main.room_stats["长桌"].L.join("–")} × ${RV.main.room_stats["长桌"].W.join("–")} m，${RV.main.room_stats["长桌"].dist_p10_50_90.join(" / ")} m；`
    + `大会议室 ${RV.main.room_stats["大会议室"].L.join("–")} × ${RV.main.room_stats["大会议室"].W.join("–")} m，${RV.main.room_stats["大会议室"].dist_p10_50_90.join(" / ")} m。`
    + `测向误差 ≤20°（摄像头粗转向够用，人脸检测再细调）：6 麦水平环形 ${Math.round(RA(n6)["doa20[无回声]"])}%、屏下 6 麦线阵 ${Math.round(RA(b6)["doa20[无回声]"])}%、4 麦方阵 ${Math.round(RA(x4)["doa20[无回声]"])}%。`
    + `头部朝向（亚心形，背面 −6 dB；朝向在面向屏幕 ±100° 内均匀）：测向 ≤10° 6 麦水平环形 ${Math.round(HD[n6]["doa10[无回声]"])}%、屏下 6 麦线阵 ${Math.round(HD[b6]["doa10[无回声]"])}%、4 麦方阵 ${Math.round(HD[x4]["doa10[无回声]"])}%；双讲拾音 ${f1(HD[n6]["g[离散5 · 测向][下方]"])} / ${f1(HD[b6]["g[离散5 · 测向][下方]"])} / ${f1(HD[x4]["g[离散5 · 测向][下方]"])} dB。`
    + (SP ? `测向只搜 ±75°（屏蔽扬声器方向；中屏扬声器在摄像头看来都在 ±90° 附近），同一批 120 间房，测向 ≤10° 远端安静 / 双讲下方 / 双讲两侧：${[[n6, "6 麦水平环形 r5"], ["摄像头模组 · 6 麦水平环形 r4", "r4"], ["摄像头模组 · 6 麦水平环形 r7.5", "r7.5"], [x4, "4 麦方阵"], [b6, "屏下 6 麦线阵"]].map(([n, l]) => `${l} ${["无回声", "下方", "两侧"].map((c) => Math.round(SPM[n][`doa10[${c}]`])).join(" / ")} → ${["无回声", "下方", "两侧"].map((c) => Math.round(SP[n][`doa10[${c}]`])).join(" / ")}%`).join("；")}。` : ""));
  simTag(s, "仿真 · 小、中、大会议室");
  key(s, `环形测向随距离下降（2 m 内 ${Math.round(RD(n6, "0–2 m"))}% → 8 m 外 ${Math.round(RD(n6, "8–20 m"))}%）；小会议室与屏下线阵接近（${Math.round(RL(n6, "小会议室")["doa10[无回声]"])} vs ${Math.round(RL(b6, "小会议室")["doa10[无回声]"])}%），中型、大会议室低 ${Math.round(RL(b6, "长桌")["doa10[无回声]"] - RL(n6, "长桌")["doa10[无回声]"])}–${Math.round(RL(b6, "大会议室")["doa10[无回声]"] - RL(n6, "大会议室")["doa10[无回声]"])} 个点`);
  img(s, FIG("fig_review_rooms.png"), 0.4, 1.7, 8.7);
  const pts = [["大会议室", `环形 ${Math.round(RL(n6, "大会议室")["doa10[无回声]"])}%、屏下线阵 ${Math.round(RL(b6, "大会议室")["doa10[无回声]"])}%：6 麦内可加大环形半径（r7.5 在 6–8 m 测向 ${Math.round(RD("摄像头模组 · 6 麦水平环形 r7.5", "6–8 m"))}%），或靠摄像头人脸辅助`, C.navy],
    ["双讲测向", SP ? `回声把方向拉向扬声器（环形 r5 扬声器在两侧 ${Math.round(SPM[n6]["doa10[两侧]"])}%、下方 ${Math.round(SPM[n6]["doa10[下方]"])}%）；只搜 ±75° 后 ${Math.round(SP[n6]["doa10[两侧]"])}% / ${Math.round(SP[n6]["doa10[下方]"])}%，远端安静只少 ${Math.round(SPM[n6]["doa10[无回声]"] - SP[n6]["doa10[无回声]"])} 个点。再加远端说话时冻结测向` : "", COL.red],
    ["头部朝向", `人不朝屏幕说话时测向都下降（同一批房间）：环形 ${Math.round(HM[n6]["doa10[无回声]"])} → ${Math.round(HD[n6]["doa10[无回声]"])}%、线阵 ${Math.round(HM[b6]["doa10[无回声]"])} → ${Math.round(HD[b6]["doa10[无回声]"])}%，拾音基本不变，排序不变`, C.navy],
    ["摄像头够用吗", `粗转向看 ≤20°：环形 ${Math.round(RA(n6)["doa20[无回声]"])}%、线阵 ${Math.round(RA(b6)["doa20[无回声]"])}%，剩下的由人脸检测细调`, COL.ring]];
  pts.forEach(([h, t, c], i) => {
    const y = 1.75 + i * 1.2;
    s.addShape(p.shapes.RECTANGLE, { x: 9.35, y, w: 0.07, h: 1.02, fill: { color: c }, line: { type: "none" } });
    T(s, h, { x: 9.53, y, w: 3.3, h: 0.3, fontSize: 11.5, bold: true, color: c });
    T(s, t, { x: 9.53, y: y + 0.31, w: 3.3, h: 0.75, fontSize: 9.5, color: C.ink });
  });
}

// 附录 D：双跟踪波束（XMOS 的做法）
{
  const d = (c) => RV.main.A2[RV6][c];
  const v = (c, m, g) => d(c)[`gER[${m}][${g}][0–0.5s]`], ms = (c, m, g) => d(c)[`miss2s[${m}][${g}]`], dl = (c, m, g) => d(c)[`delay_med[${m}][${g}]`];
  const s = newSlide("附录 D：双跟踪波束（XMOS 的做法）值不值得做", RVSRC + "；对话 A → B → A → B（各 2 s，间隔 0.3 s），每 0.1 s 决策，每间 2 组",
    "单跟踪（现方案）：测向每 0.1 s 测一次，最近 3 次相差 ≤10° 且偏离当前方向 >10° 才切换。双跟踪 · 快切：另外记住最近两位已确认说话人的方向，某次测向落在已知方向 12° 内就立刻切过去。"
    + "双跟踪 · 能量：两个波束分别对着两位已知说话人，比较两束能量（减去各自静音时的底噪），高 1 dB 即切换；新说话人仍由测向确认。"
    + "指标为早期语音（直达 + 50 ms）对 噪声 + 晚期混响 + 另一位说话人 的提升。");
  simTag(s, "仿真 · 小、中、大会议室");
  key(s, `双跟踪只对“说过话的人再开口”有用：头 0.5 s 多 ${f1(v("无回声", "双跟踪 · 能量", "再次") - v("无回声", "连续 · 测向", "再次"))} dB、对准快一倍，但对错的次数也变多——暂不采用，改用摄像头的人脸位置当“已知说话人”`);
  img(s, FIG("fig_review_dual.png"), 0.4, 1.7, 9.0);
  const pts = [[`对准时间（中位，再次开口）`, `单跟踪 ${f1(dl("无回声", "连续 · 测向", "再次"))} s → 快切 ${f1(dl("无回声", "双跟踪 · 快切", "再次"))} s`],
    ["代价", `2 s 内没对准：单跟踪 ${Math.round(ms("无回声", "连续 · 测向", "再次"))}% → 快切 ${Math.round(ms("无回声", "双跟踪 · 快切", "再次"))}% / 能量 ${Math.round(ms("无回声", "双跟踪 · 能量", "再次"))}%（一次测偏就切到另一个人）；双讲时能量法 ${Math.round(ms("下方", "双跟踪 · 能量", "再次"))}%`],
    ["新说话人", "第一次开口时“记忆”里没有他，双跟踪与单跟踪相同"],
    ["下一步（建议）", "已知说话人位置改由摄像头人脸位置提供（更可靠），测向只需在几个人脸方向里选；与视觉同事确认接口"]];
  pts.forEach(([h, t], i) => {
    const y = 1.75 + i * 1.2;
    T(s, h, { x: 9.65, y, w: 3.2, h: 0.3, fontSize: 11.5, bold: true, color: i === 1 ? COL.red : C.navy });
    T(s, t, { x: 9.65, y: y + 0.31, w: 3.2, h: 0.85, fontSize: 9.5, color: C.ink });
  });
}

// 附录 E：仿真局限与验证计划
{
  const s = newSlide("附录 E：仿真局限与验证计划", "本页为对仿真条件的说明；竞品公开资料均未给出测向精度、跟踪速度等效果指标（XMOS 只给工作距离 0.3–5 m）",
    "公开资料核对：XMOS XVF3800 数据表给出波束覆盖 360°、工作距离 0.3–5 m，未给测向精度；Logitech、Poly、Neat、Yealink、MAXHUB、华为 IdeaHub 的公开规格只有麦克风数量、拾音距离（如 IdeaHub S2 的 12 m 为华为实验室理论值），没有测向精度或切换时间。"
    + "来源：xmos.com XVF3800 用户指南；各厂商数据表（第 4 页备注）。");
  key(s, "所有效果数字来自仿真与计算，没有实测；竞品没有公开效果指标，只能在仿真里按同类配置比较——下一步用实物录音验证");
  const cols = [["已建模", COL.ring, ["房间混响与前墙反射（镜像源法，鞋盒房间，RT60 0.3–0.7 s）",
      "小 / 中 / 大三种会议室，65 / 86 英寸屏，屏幕下方 / 两侧扬声器",
      "吊顶空调、扬声器回声残留（0 / −10 dB；完整回声路径 / 只含 50 ms 后的部分）、麦克风自噪声与失配（1 dB / 5°）",
      "换人、A→B→A→B 对话；敏感性测试：说话人头部朝向、测向屏蔽扬声器方向（只搜 ±75°）"]],
    ["未建模（可能影响结论的程度）", COL.red, ["回声残留用远端语音按固定比例代替真实回声消除输出：环形双讲拾音比屏下线阵多约 2–6 dB，取决于残留的性质",
      "摄像头模组外壳遮挡与衍射、开孔声道、扬声器振动传导（影响环形后半圈麦克风）",
      "桌椅与人体的遮挡和散射；说话人走动；两人同时说话",
      "噪声只有空调一类（MVDR 的噪声统计偏理想，阶段二增益为上限）；测向只用 SRP-PHAT 基线，未加远端说话时冻结测向"]],
    ["验证计划", C.navy, ["向 mentor 确认能否拿到 IdeaHub S2（6 麦）的阵列布局与测试数据作为基线【待确认】",
      "买 XMOS XVF3800 评估板（4 麦）与一块 6 麦环形板，在真实会议室同场录音：对照仿真的测向 ≤10° 比例与拾音提升【待确认】",
      "结构确认摄像头模组能放下直径 8–10 cm 的水平环形；样机实测回声与振动"]]];
  cols.forEach(([h, c, items], i) => {
    const x = 0.6 + i * 4.1;
    s.addShape(p.shapes.RECTANGLE, { x, y: 1.85, w: 0.07, h: 4.75, fill: { color: c }, line: { type: "none" } });
    T(s, h, { x: x + 0.18, y: 1.8, w: 3.8, h: 0.4, fontSize: 13, bold: true, color: c });
    para(s, items, x + 0.15, 2.3, 3.8, 4.3, { fontSize: 11, paraSpaceAfter: 6 });
  });
}

// 附录 F：业界专利与厂商资料
{
  const s = newSlide("附录 F：业界怎么在前墙设备上放麦克风", "厂商数据表、美国专利、微软 Teams Rooms 文档、Interspeech 2024 论文（来源见备注）；只列与摆放、扬声器、覆盖有关的信息",
    "厂商数据表：Logitech Rally Bar 数据表（logitech.com rallybar.pdf）：Six omnidirectional digital MEMS microphones forming five adaptive acoustic broadside beams；Pickup Range 4.5 m（早期数据表）；Logitech 规格页（hub.sync.logitech.com Rally Bar Specifications）现为 Pickup Range: 7m / 23 ft；2 speakers；patented speaker suspension system to eliminate vibration-induced camera shake and audio interference。"
    + "Rally Mic Pod（logitech.com rally-accessories-datasheet.pdf）：Four omnidirectional microphones forming eight acoustic beams，4.5 m。"
    + "Yealink MeetingBar A40 数据表（support.yealink.com）：Built-in 8 MEMS microphone array，6-meter pickup distance，4-meter high-quality pickup distance，3-meter full-duplex，supports 2 additional expansion microphones。"
    + "Neat Bar 2（us.neat.no/bar-2）：5-microphone end-fire array, four voice localization tracking mics。"
    + "Cisco Room Bar 数据表（cisco.com webex-room-bar-ds.pdf，经检索摘要核对）：4-element beamforming microphone array；speaker tracking 用阵列的 audio triangulation；内置阵列适合约 5 人、距设备 3 m 内，大房间建议加外接麦克风。"
    + "微软（learn.microsoft.com/microsoftteams/hybrid-meetings-device-select）：At least one microphone should be within 7.5 feet (2.3 meters) of each participant (some microphones may have more specific requirements)；Microphone arrays need to be positioned to provide coverage for all meeting room participants within the certified range of the device。"
    + "专利（patents.google.com）：US9232185B2（ClearOne，优先权 2012）：some AIO displays include a microphone array in the bezel of the display。"
    + "US20230224631A1（Shure，2022）：loudspeaker housing is configured to minimize acoustic coupling between the loudspeaker and the microphone array, and at least a portion of the loudspeaker housing is positioned outside of the system housing。"
    + "US12250526B2（Shure，2022）：particularly exacerbated when a loudspeaker is in close physical proximity to the microphone elements；nulls steered towards loudspeakers。"
    + "US10854216B2（Crestron，2019）：The more conventional and typically used approach is to position echo cancellers before the beamformer；computationally intensive since an AEC is required for each mic element；Since the beams are fixed, each AEC can adapt to the echo path each beam contains；The echo path changes drastically for each beam position。"
    + "US7852369B2（微软，2002）：microphones located as close to the desktop as possible to eliminate sound reflections from the table。US8526632B2（微软，2007）：six microphones equally spaced on the perimeter of base。"
    + "论文：Schwartz、Gannot，Efficient Joint Beamforming and Acoustic Echo Cancellation Structure for Conference Call Scenarios，Interspeech 2024（isca-archive.org）：6 麦线阵，远端信号由设备两侧的两个扬声器播放；AEC first 在回声方面更优但每个麦克风需一路，AEC 放在波束之后以降低复杂度，适合端侧。");
  key(s, "业界把阵列、摄像头、扬声器装在同一机身；专利集中解决“扬声器离麦太近”；大房间靠加麦克风，不靠把阵列做大");
  const cols = [["videocam_134074", "放在哪：与摄像头、扬声器同机身", C.navy, [
      "Logitech Rally Bar：6 麦 → 5 个侧射波束，拾音 7 m（早期数据表 4.5 m）；同机身 2 个扬声器，悬挂减振",
      "Yealink A40：8 麦，拾音 6 m（高质量 4 m），全双工 3 m",
      "Neat Bar 2：5 麦端射负责拾音，另有 4 个麦克风专做声源跟踪",
      "Cisco Room Bar：4 麦，三角定位跟踪说话人；建议 3 m 内、约 5 人",
      "专利：一体机把阵列放进显示器边框（ClearOne，2012）"]],
    ["speaker_C0392B", "难点：扬声器离麦太近", COL.red, [
      "同机身扬声器让回声消除更难 → 扬声器单独腔体、部分伸出机身（Shure 专利，2022）",
      "扬声器越近越严重 → 波束零点对准扬声器（Shure 专利，2022）",
      "回声消除常规放在波束之前，每麦一路、算力大；固定波束回声路径稳定，可每个波束一路（Crestron 专利，2019）",
      "6 麦线阵 + 两侧扬声器：回声消除在前效果好，在后省算力（Interspeech 2024）"]],
    ["mic_2A9D8F", "覆盖：大房间加麦克风", COL.ring, [
      "微软 Teams Rooms：每人 2.3 m 内至少一个麦克风（设备有认证范围时按认证范围）",
      "Logitech 加 Mic Pod（4 麦、8 个波束、4.5 m）；Yealink A40 可加 2 个扩展麦",
      "Cisco：大房间建议加外接麦克风",
      "桌面阵列尽量贴近桌面，避开桌面反射（微软专利，2002）"]]];
  cols.forEach(([ic, h, c, items], i) => {
    const x = 0.6 + i * 4.1;
    icon(s, ic, x, 1.78, 0.38);
    T(s, h, { x: x + 0.48, y: 1.78, w: 3.5, h: 0.38, fontSize: 12.5, bold: true, color: c, valign: "middle" });
    s.addShape(p.shapes.RECTANGLE, { x, y: 2.26, w: 3.9, h: 0.03, fill: { color: c }, line: { type: "none" } });
    para(s, items, x, 2.38, 3.9, 2.7, { fontSize: 11, paraSpaceAfter: 5 });
  });
  s.addShape(p.shapes.RECTANGLE, { x: 0.6, y: 5.25, w: 12.1, h: 1.45, fill: { color: "E8F5F3" }, line: { color: COL.ring, width: 1 } });
  T(s, "对我们（判断）", { x: 0.78, y: 5.33, w: 4, h: 0.32, fontSize: 12, bold: true, color: COL.ring, valign: "middle" });
  para(s, ["模组里放 6 麦一圈，与业界同量级（Rally Bar 6 麦、IdeaHub S2 6 麦、A40 8 麦），方案不变",
    "业界难点与我们的主要风险一致（扬声器回声）→ 结构上扬声器隔振；测向屏蔽扬声器方向 / 波束零点；回声消除放在 5 个固定波束之前（第 13 页）",
    "大会议室（超出单台设备标称的 3–7 m）靠扩展麦克风，不把模组阵列做大【待确认 产品形态】"], 0.78, 5.7, 11.8, 0.95, { fontSize: 11.5, paraSpaceAfter: 3 });
}

// 附录 G 波束个数
{
  const ring = (n) => bc("ring_r5", `${n} 麦环形 r5 cm`), lin = (n) => bc("fixed_aperture", `${n} 麦线阵 17.5 cm`), sp = (n) => bc("fixed_spacing", `${n} 麦线阵 间距 4.3 cm`);
  const K = (r, b) => r[`SD0|${b || "0.5–4 kHz"}`]["K≤1dB"], Gn = (r) => r["SD0|0.5–4 kHz"].steer_gain_dB;
  const room = (arr, k) => A(arr, "连续 · 理想", "合计下方") - A(arr, `离散${k} · 理想`, "合计下方");
  const s = newSlide("附录 G：波束个数（6 个麦克风 ≠ 6 个波束）", "左：自由场，0.5–4 kHz，预设波束在 ±60° 均匀分布，最差位置损失 ≤1 dB 所需个数；下：房间仿真，双讲，按真实方位选波束",
    `波束个数（≤1 dB）：17.5 cm 线阵 3–6 麦 ${K(lin(3))}–${K(lin(6))} 个；环形 r5 3–6 麦 ${K(ring(3))}–${K(ring(6))} 个；间距固定 4.3 cm 的线阵 2 / 4 / 6 麦 ${K(sp(2))} / ${K(sp(4))} / ${K(sp(6))} 个（孔径随麦数变大）。`
    + `4–8 kHz：环形 r5 ${K(ring(6), "4–8 kHz")} 个、6 麦线阵 17.5 cm ${K(lin(6), "4–8 kHz")} 个。偶数个麦克风的环形在个别频率有对称的假方向（6 麦 r5 约 ${f1(ring(6).grating_free_hz / 1000)} kHz 起），5 / 7 麦环形到 8 kHz 都没有。`
    + `N 个麦克风最多形成 N 个线性独立的波束，自适应（MVDR）最多压 N−1 个干扰方向（阵列信号处理的基本结论）。`);
  simTag(s, "自由场计算");
  key(s, `6 个麦克风 ≠ 6 个波束：环形选 5 个预设波束，17.5 cm 线阵要 ${K(lin(4))}–${K(lin(6))} 个；个数看阵列尺寸，麦数决定波束好不好`);
  img(s, FIG("fig_beam_count.png"), 0.45, 1.7, 8.55);
  T(s, "房间里：只用 3 / 5 / 8 个预设波束，比波束正对说话人少多少（dB，双讲）", { x: 0.6, y: 4.6, w: 8.2, h: 0.32, fontSize: 11.5, bold: true, color: C.navy });
  const rr = (arr, n, c) => [bold(n, { color: c }), ...[3, 5, 8].map((k) => ctr(f1(Math.max(0, room(arr, k))), room(arr, k) > 1 ? { color: COL.red, bold: true } : {}))];
  table(s, [[bold("方案"), ctr("3 个"), ctr("5 个"), ctr("8 个")], rr(RING4, "4 麦小环 r5", COL.ring), rr(RING6, "6 麦环形 r5", COL.ring), rr(BOT4, "4 麦线阵 17.5 cm", COL.bot), rr(BOT6, "6 麦线阵 17.5 cm", COL.bot)],
    0.6, 4.97, [2.6, 1.0, 1.0, 1.0], [0.32, 0.32, 0.32, 0.32, 0.32]);
  T(s, `→ 环形选 5 个：与正对说话人只差 ${f1(Math.max(0, room(RING6, 5)))} dB；线阵要 5–8 个`, { x: 6.4, y: 4.97, w: 2.6, h: 1.4, fontSize: 12, bold: true, color: COL.ring });
  const pts = [["尺寸 → 个数", `同为 17.5 cm 线阵，3–6 麦都要 ${K(lin(3))}–${K(lin(6))} 个`],
    ["麦数 → 质量", `环形 4 → 6 麦：增益 ${f1(Gn(ring(4)))} → ${f1(Gn(ring(6)))} dB，假方向 ${f1(ring(4).grating_free_hz / 1000)} → ${f1(ring(6).grating_free_hz / 1000)} kHz 起`],
    ["高频", `4–8 kHz 个数约翻倍（环形 ${K(ring(6), "4–8 kHz")} 个），只算选中的一个，不增加计算量`]];
  pts.forEach(([h, t], i) => {
    const y = 1.8 + i * 1.3;
    T(s, h, { x: 9.25, y, w: 3.55, h: 0.34, fontSize: 13, bold: true, color: C.navy });
    T(s, t, { x: 9.25, y: y + 0.38, w: 3.55, h: 0.8, fontSize: 11.5, color: C.ink });
  });
}

// 附录 H：11 种方案全貌（散点图）
{
  const s = newSlide("附录 H：11 种方案全貌", RVSRC,
    `测向 ≤10°（远端安静 / 双讲扬声器在下方 / 双讲扬声器在两侧）：${["摄像头模组 · 6 麦水平环形 r5", "摄像头模组 · 6 麦水平环形 r4", "摄像头模组 · 6 麦水平环形 r7.5", "摄像头模组 · 4 麦方阵 6.6 cm", "下边框 · 6 麦线阵 17.5 cm", "下边框 · 4 麦线阵 17.5 cm", "上边框 · 6 麦线阵 17.5 cm", "摄像头前脸 · 6 麦竖直环形 r5", "摄像头前脸 · 6 麦 2×3 平面阵"].map((n) => `${n} ${Math.round(RA(n)["doa10[无回声]"])} / ${Math.round(RA(n)["doa10[下方]"])} / ${Math.round(RA(n)["doa10[两侧]"])}%`).join("；")}。`
    + `拾音（5 个预设波束按测向，远端安静 / 双讲下方 / 回声残留低 10 dB / 双讲两侧，dB）：${["摄像头模组 · 6 麦水平环形 r5", "摄像头模组 · 4 麦方阵 6.6 cm", "下边框 · 6 麦线阵 17.5 cm", "摄像头前脸 · 6 麦竖直环形 r5"].map((n) => `${n} ${["无回声", "下方", "下方−10", "两侧"].map((c) => f1(RA(n)[`g[离散5 · 测向][${c}]`])).join(" / ")}`).join("；")}。`
    + `Neat 类（4 麦端射只朝前拾音）：稳健 MVDR 远端安静 ${f1(RA("摄像头模组 · 4 麦端射 4.5 cm")["g[MVDR · 实际][无回声]"])} dB，不能测向，Neat 另配测向麦克风。`
    + "竞品同类配置的孔径：XMOS XVF3800 官方方阵 66 mm；Rally Bar 孔径未公开，按 17.5 cm 设定；扬声器按中屏装在屏幕上，与 Rally Bar 扬声器在条内不同。"
    + "竖直阵列（屏幕平面内、环绕镜头）没有垂直屏幕方向的孔径，形不成朝前的心形波束：自由场下对屏下扬声器方向 300–1000 Hz 不压反增（+1.8 dB），水平环形压 8.7 dB。");
  simTag(s, "仿真 · 小、中、大会议室");
  key(s, "11 种方案的全貌：水平环形、4 麦方阵在拾音上靠前，屏下线阵在测向上靠前；竖直放、2×3 平面阵两头都不占（正文第 12 页只列主要几种）");
  img(s, FIG("fig_review_map.png"), 0.4, 1.7, 8.9);
  T(s, [{ text: "怎么读：", options: { bold: true, color: C.ink } }, { text: "越靠右上越好；左：5 个预设波束（双讲），右：MVDR（上限）。本页含大会议室、回声定标更严，绝对数字低于正文中、小会议室的仿真，只比排序", options: { color: C.gray } }],
    { x: 0.6, y: 5.45, w: 8.7, h: 0.6, fontSize: 11 });
  const RX = 9.5, cards = [
    ["竖直放（环绕镜头）不行", `压不住屏下扬声器：双讲 ${f1(RA("摄像头前脸 · 6 麦竖直环形 r5")["g[离散5 · 测向][下方]"])} dB`, COL.red],
    ["XMOS 类（4 麦方阵）", `测向低 ${Math.round(RA(RV6)["doa10[无回声]"]) - Math.round(RA("摄像头模组 · 4 麦方阵 6.6 cm")["doa10[无回声]"])} 个点；6 m 外只剩 ${Math.round(RD("摄像头模组 · 4 麦方阵 6.6 cm", "6–8 m"))}%`, COL.ring],
    ["Rally Bar 类（屏下线阵）", `测向最好 ${Math.round(RA("下边框 · 6 麦线阵 17.5 cm")["doa10[无回声]"])}%，双讲拾音只有 ${f1(RA("下边框 · 6 麦线阵 17.5 cm")["g[离散5 · 测向][下方]"])} dB`, COL.bot],
    ["半径 4–5 cm", RADIUS_TXT, COL.ring]];
  cards.forEach(([h, t, c], i) => {
    const y = 1.7 + i * 1.15;
    s.addShape(p.shapes.RECTANGLE, { x: RX, y, w: 0.07, h: 1.0, fill: { color: c }, line: { type: "none" } });
    T(s, h, { x: RX + 0.18, y, w: 3.2, h: 0.32, fontSize: 11.5, bold: true, color: c === C.gray ? C.ink : c });
    T(s, t, { x: RX + 0.18, y: y + 0.34, w: 3.2, h: 0.72, fontSize: 10.5, color: C.ink });
  });
  T(s, "竖直放（环绕镜头）与 2×3 平面阵没有垂直屏幕方向的孔径，形不成朝前的波束，压不住屏下扬声器，不考虑", { x: 0.6, y: 6.25, w: 12.2, h: 0.5, fontSize: 11, bold: true, color: COL.red });
}

save(OUT).then(() => require("./zh_notes").fixFile(OUT)).then(() => console.log("已生成：" + OUT));
