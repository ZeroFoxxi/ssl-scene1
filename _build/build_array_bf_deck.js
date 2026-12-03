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
const SIMSRC = "房间仿真 1：80 个中型会议室（长桌）（65 / 86 英寸各 40 个，RT60 0.3–0.6 s），每个方案 480 个样本；理想麦克风；空调 15 dB、回声残留 0 dB、自噪声比人声低 30 dB";
const SIMA_S = "房间仿真 2：120 个会议室（中型（长桌）+ 小会议室），麦克风误差 1 dB / 5°";
const SIMA = "房间仿真 2：120 个会议室（中型（长桌）、小会议室各 60，RT60 0.3–0.6 s），每方案 720 个样本；麦克风误差 1 dB / 5°；空调 15 dB、回声残留 0 dB、自噪声比人声低 30 dB";
// 研究 G（方案复核）：11 种方案，三种会议室（小 / 中型（长桌）/ 大）各 40 间，含麦克风误差；噪声按屏前 2.5 m 参考说话人定标
const RV = J("scheme_review_summary.json");
const RA = (n) => RV.main.all[n], RD = (n, b) => RV.main.by_dist[n][b]["doa10[无回声]"], RL = (n, l) => RV.main.by_layout[n][l];
const RV6 = "摄像头模组 · 6 麦水平环形 r5";
const RVSRC = "房间仿真 3（复核）：小 / 中型（长桌）/ 大会议室各 40 间（大会议室 9–13 × 6–8.5 m，人离屏 2–11 m），每方案 720 个样本；麦克风误差 1 dB / 5°；噪声按屏前 2.5 m 的参考说话人定标（远处的人信噪比更低）";
const SP = RV._span75 ? RV._span75.all : null, SPM = RV._span75 ? RV._span75.main_same_rooms : null;
const RADIUS_TXT = RADIUS_TEXT();
function RADIUS_TEXT() {
  const r4 = RA("摄像头模组 · 6 麦水平环形 r4"), r5 = RA(RV6), r75 = RA("摄像头模组 · 6 麦水平环形 r7.5");
  const s4 = SP ? SP["摄像头模组 · 6 麦水平环形 r4"] : r4, s5 = SP ? SP[RV6] : r5;
  return `r5 远端安静测向略好（${Math.round(r5["doa10[无回声]"])} vs ${Math.round(r4["doa10[无回声]"])}%）；扬声器在两侧时 r4 更稳（${SP ? "屏蔽后 " : ""}${Math.round(s4["doa10[两侧]"])} vs ${Math.round(s5["doa10[两侧]"])}%）。r7.5：MVDR 高 ${f1(RA("摄像头模组 · 6 麦水平环形 r7.5")["g[MVDR · 实际][无回声]"] - r5["g[MVDR · 实际][无回声]"])} dB，但双讲测向低 ${Math.round(r5["doa10[下方]"] - RA("摄像头模组 · 6 麦水平环形 r7.5")["doa10[下方]"])} 个点、直径 15 cm`;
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
  const s = newSlide("结论：数量、位置、波束方向", SIMA + "；房间仿真 1（摆放）为理想麦克风",
    "拾音数字为波束输出比单个麦克风提高的信噪比；双讲 = 远端在说话、扬声器回声残留与人声同样响（扬声器在屏幕下方）；远端安静 = 只有空调与自噪声。"
    + "测向为 SRP-PHAT（规划阶段一基线）开口后 0.5 s 误差 ≤10° 的比例。计算量为估算（16 kHz、STFT 512 / 256）。"
    + "方法：自由场计算（理想平面波 + 各向同性扩散噪声，含麦克风误差 1 dB / 5°）；房间仿真 1（摆放）：80 个中型会议室（长桌），13 种方案同时仿真，理想麦克风；房间仿真 2（波束方向、数量）：120 个会议室（中型（长桌）+ 小会议室），含麦克风误差，测向用实际测出的方位，另做 360 次换人。"
    + "核对：延迟求和白噪声增益 = 10·lg N、指向性与理论一致；消声对照与自由场一致；无反射时测向误差为 0。");
  key(s, "推荐：摄像头模组里放 6 麦环形（半径 4–5 cm），5 个预设波束按测向切换；阶段二加稳健自适应（MVDR）");
  img(s, AB("fig_reco.png"), 1.1, 1.85, 4.4);
  // 发言人开口后：测向 → 波束切换 + 摄像头转向 → 锁定放大
  T(s, "发言人开口后", { x: 0.55, y: 5.2, w: 5.5, h: 0.28, fontSize: 10.5, bold: true, color: C.gray });
  const flow = [["record_voice_over_2A9D8F", "① 测向", "0.5 s 给出方位 + 置信度", COL.ring],
    ["mic_2A9D8F", "② 同时转向", "波束切到最近的预设，摄像头转过去", COL.ring],
    ["videocam_134074", "③ 锁定放大", "人脸检测细调后放大到半身", C.navy]];
  flow.forEach(([ic, h, t, c], i) => {
    const x = 0.55 + i * 1.88, y = 5.52;
    s.addShape(p.shapes.RECTANGLE, { x, y, w: 1.68, h: 1.08, fill: { color: C.bg }, line: { color: c, width: 1 } });
    icon(s, ic, x + 0.1, y + 0.1, 0.32);
    T(s, h, { x: x + 0.48, y: y + 0.1, w: 1.15, h: 0.32, fontSize: 11, bold: true, color: c, valign: "middle" });
    T(s, t, { x: x + 0.1, y: y + 0.48, w: 1.5, h: 0.55, fontSize: 9.5, color: C.ink });
    if (i < flow.length - 1) T(s, "→", { x: x + 1.68, y: y + 0.36, w: 0.2, h: 0.32, fontSize: 13, bold: true, color: COL.ring, align: "center", valign: "middle" });
  });
  const d64 = A(RING6, "离散5 · 测向", "合计下方") - A(RING4, "离散5 · 测向", "合计下方"), dmv = A(RING6, "MVDR · 实际", "合计下方") - A(RING4, "MVDR · 实际", "合计下方");
  const rows = [
    ["mic_134074", "数量", `6 麦为主，4 麦可做低成本：6 比 4 麦拾音多 ${f1(Math.min(d64, dmv))}–${f1(Math.max(d64, dmv))} dB，环形测向 ${Math.round(Adoa(RING6, "无回声"))}% vs ${Math.round(Adoa(RING4, "无回声"))}%，计算量 ${Math.round(cmp(6, ST1))} vs ${Math.round(cmp(4, ST1))} M 次乘加/s；6 个麦克风不等于 6 个波束：环形用 5 个预设波束（个数看尺寸不看麦数）；2 麦不够用`],
    ["videocam_134074", "位置与形态", `摄像头模组里的水平环形能压住屏幕下方 / 两侧扬声器的回声，双讲时拾音比下边框线阵高 ${f1(A(RING6, "离散5 · 测向", "合计下方") - A(BOT6, "离散5 · 测向", "合计下方"))} dB；测向最好的是下边框线阵；复核 11 种方案（含 XMOS / Rally Bar / Neat 同类配置）结论不变（第 11 页）`],
    ["record_voice_over_134074", "波束方向", `要可转向：人坐偏 40° 以上时不转向少 ${f1(angGain(RING6, "会议室", "40-66"))}–${f1(angGain(BOT6, "会议室", "40-66"))} dB；5 个预设波束按测向切换就够（与连续指向差 ≤0.1 dB）；阶段二稳健 MVDR 再 +${f1(A(RING6, "MVDR · 实际", "合计下方") - A(RING6, "连续 · 测向", "合计下方"))}–${f1(A(RING6, "MVDR · 实际", "合计无回声") - A(RING6, "连续 · 测向", "合计无回声"))} dB`],
    ["speaker_C0392B", "风险", `自适应最怕说话人混进噪声估计：比不转向还差，说话人被压 ${f1(-A(RING6, "MPDR · 含说话人", "早期损失无回声"))} dB；4–8 kHz 波束很窄，指向偏 10° 就少 ${f1(pe("6 麦环形 r5 cm", "4–8 kHz", 10))} dB，高频段需要约 10 个预设波束、测向误差最好 ≤5°（附录 A）`],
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
  const s = newSlide("麦克风装在哪、扬声器放哪", "仿真设置：65 / 86 英寸中屏挂在前墙；4 处麦克风位置 × 2 种扬声器摆法在同一批会议室里分别仿真。简化：空房间（桌椅、人体不挡声）、点声源，影响绝对数值，预计不改变排序",
    "位置 ① 摄像头模组：一圈 4 或 6 个麦克风水平放（环形，半径约 5 cm），或前后排成一排（端射，朝房间方向）；② 上边框正中、③ 下边框正中：沿屏幕横排一排麦克风（线阵），4 或 6 个时总长 17.5 cm，2 个时相距 6 cm；④ 上边框两个角：左右各 1–3 个。扬声器：A 屏幕下方左右两角、B 屏幕左右两侧，每次只有其中一种（2 个扬声器）。"
    + "会议室（右栏）：每间房的长、宽、高、RT60 和 6 个人的座位都在范围内随机抽取。房间仿真 1 只有中型会议室（长桌）（80 间，65 / 86 英寸各 40）；房间仿真 2 为中型（长桌）、小会议室各 60 间。长桌会议室按规划第 4 页的分法属中型会议室（座位约 7–15 个，中位 13；80% 的说话人离屏 2–6 m，9% 近于 2 m，10% 远于 6 m）；小会议室属小型。"
    + "长桌：长桌两侧每 0.8 m 一个座位，桌尾一个，从中随机坐 6 人；小会议室：6 人在 ±65°、离屏 1.3–3.5 m 内随机，人与人相距 0.6 m 以上。人离屏距离、方位的分位数为按房间生成规则各抽 400 间统计（离屏距离按到摄像头模组的水平距离）。吊顶空调出风口 1 个，位置随机。"
    + "简化：房间为空的长方体（桌椅、人体不挡声），扬声器与人按点声源，回声消除后的残留固定为与人声同样响；这些影响绝对数值，预计不改变各方案的排序。");
  key(s, "按常见会议室布置：中屏挂前墙、摄像头在顶上、人围坐长桌；比较 4 处麦克风位置 × 2 种扬声器摆法");
  img(s, AB("fig_layout_simple.png"), 0.45, 1.75, 8.7);
  // 右栏：仿真的会议室尺寸
  const RX = 9.35, RW = 3.38;
  T(s, "仿真的会议室（尺寸随机抽取）", { x: RX, y: 1.62, w: RW, h: 0.35, fontSize: 13, bold: true, color: C.navy });
  const rooms = [
    ["中型会议室（长桌，主场景）", "即规划中的中型（6–12 人，2–6 m）", [["5–9 × 4–7 m", "长 × 宽，平均 7.2 × 5.6 m（约 40 m²）"], ["2.7–3.2 m", "层高"], ["坐 6 人", "长桌约 13 座，离屏 1.6–8.4 m（八成在 2–6 m），方位 ±40° 内"]]],
    ["小会议室", "即规划中的小型（2–6 人，1–3 m）", [["3.5–5.5 m 见方", "平均 4.6 × 4.6 m（约 21 m²）"], ["2.6–3.0 m", "层高"], ["坐 6 人", "围坐，离屏 1.3–3.5 m（中位 2.2 m），方位 ±65° 内"]]],
  ];
  rooms.forEach(([h, src, kv], i) => {
    const y = 2.05 + i * 2.0;
    s.addShape(p.shapes.RECTANGLE, { x: RX, y, w: RW, h: 1.88, fill: { color: C.bg }, line: { type: "none" } });
    s.addShape(p.shapes.RECTANGLE, { x: RX, y, w: 0.06, h: 1.88, fill: { color: i ? COL.bot : COL.top }, line: { type: "none" } });
    T(s, h, { x: RX + 0.18, y: y + 0.08, w: RW - 0.25, h: 0.3, fontSize: 12, bold: true, color: C.ink });
    T(s, src, { x: RX + 0.18, y: y + 0.36, w: RW - 0.25, h: 0.25, fontSize: 9, color: C.light });
    kv.forEach(([v, d], j) => T(s, [{ text: v + "　", options: { bold: true, color: C.navy, fontSize: 11 } }, { text: d, options: { color: C.gray, fontSize: 9.5 } }],
      { x: RX + 0.18, y: y + 0.66 + j * 0.37, w: RW - 0.25, h: j === 2 ? 0.5 : 0.34, valign: "top" }));
  });
  T(s, [{ text: "两种房间相同：", options: { bold: true, color: C.ink } },
    { text: "RT60 0.3–0.6 s；屏幕下沿离地 0.85–0.95 m；人嘴离地 1.15–1.3 m；吊顶空调信噪比 15 dB；自噪声比人声低 30 dB。大会议室只在复核里仿真（第 11 页）", options: { color: C.gray } }],
    { x: RX, y: 6.06, w: RW, h: 0.7, fontSize: 9 });
}

// 4 竞品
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
    ["端射，朝摄像头视野", "Neat：5 麦沿垂直屏幕方向排列，差分波束，不左右转向；另配声源跟踪麦克风", COL.endfire],
    ["跟随说话人", "XMOS XVF3800：4 麦，1 个扫描波束 + 2 个跟踪波束；Sennheiser 吊顶阵列（28 单元）动态跟随", C.gray]];
  ways.forEach(([h, t, c], i) => {
    const y = 1.85 + i * 1.08;
    s.addShape(p.shapes.RECTANGLE, { x: 7.75, y, w: 0.09, h: 0.92, fill: { color: c }, line: { type: "none" } });
    T(s, h, { x: 8.0, y, w: 4.7, h: 0.36, fontSize: 12.5, bold: true, color: C.ink, valign: "middle" });
    T(s, t, { x: 8.0, y: y + 0.37, w: 4.7, h: 0.58, fontSize: 10.5, color: C.gray });
  });
  s.addShape(p.shapes.RECTANGLE, { x: 7.75, y: 5.1, w: 5.0, h: 1.48, fill: { color: "E8F5F3" }, line: { color: COL.ring, width: 1 } });
  T(s, "我们：先测向，再从预设波束里挑一个（离散跟随）", { x: 7.9, y: 5.16, w: 4.8, h: 0.34, fontSize: 12, bold: true, color: COL.ring, valign: "middle" });
  T(s, "测向（SRP-PHAT）相当于 XMOS 的扫描波束；跟随靠 5 个预设波束切换，阶段二加 MVDR。XMOS 类、Rally Bar 类、Neat 类配置已放进同一批房间仿真对比（第 11 页）；XMOS 的双跟踪波束经仿真暂不采用（附录 D）",
    { x: 7.9, y: 5.52, w: 4.75, h: 1.02, fontSize: 10.5, color: C.ink });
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
  key(s, "线阵左右更窄，但上下不压；环形左右稍宽，但上下左右都压、低频也聚焦——中屏有吊顶空调和屏幕下方扬声器，选环形");
  img(s, AB("fig_forms.png"), 0.45, 1.62, 9.3);
  const RX5 = 10.0;
  T(s, "对应规划“形态与聚焦”", { x: RX5, y: 1.7, w: 2.8, h: 0.3, fontSize: 10.5, color: C.gray });
  T(s, "为什么选环形", { x: RX5, y: 2.0, w: 2.8, h: 0.35, fontSize: 13, bold: true, color: C.navy });
  const why = [["线阵上下不压", "沿屏幕横排时，上方、正前方、下方来的声音时间差一样，分不出来：吊顶空调、屏幕下方扬声器都收进来", COL.red],
    ["环形上下都压", `水平一圈能分上下：6 麦环形压 ${f1(-FS["6 麦环形 r5 cm"].up_1000)}–${f1(-FS["6 麦环形 r5 cm"].up_2000)} dB；低频（500 Hz）也聚焦 ${f1(FS["6 麦环形 r5 cm"].di500)} dB，线阵只有 ${f1(FS["6 麦线阵 17.5 cm"].di500)} dB`, COL.ring],
    ["宽窄看尺寸", "同为 17.5 cm 线阵，4 麦与 6 麦一样宽；2 麦基本不聚焦。环形左右稍宽，靠 5 个预设波束覆盖", C.navy]];
  why.forEach(([h, t, c], i) => {
    const y = 2.45 + i * 1.45;
    s.addShape(p.shapes.RECTANGLE, { x: RX5, y, w: 0.06, h: 1.05, fill: { color: c }, line: { type: "none" } });
    T(s, h, { x: RX5 + 0.16, y, w: 2.6, h: 0.3, fontSize: 11.5, bold: true, color: c });
    T(s, t, { x: RX5 + 0.16, y: y + 0.32, w: 2.62, h: 0.96, fontSize: 9.5, color: C.ink });
  });
}

// 6 摆放位置：拾音与测向
{
  const pick = [[RING6, "模组 · 6 麦环形", COL.ring], [RING4, "模组 · 4 麦小环", COL.ring], [EF4, "模组 · 4 麦端射", COL.endfire],
    [BOT6, "下边框 · 6 麦线阵", COL.bot], [BOT4, "下边框 · 4 麦线阵", COL.bot], [TOP6, "上边框 · 6 麦线阵", COL.top], [TOP4, "上边框 · 4 麦线阵", COL.top], [END6, "两端 · 6 麦", COL.ends]];
  const doa = [[BOT6, "下边框 · 6 麦线阵", COL.bot], [BOT4, "下边框 · 4 麦线阵", COL.bot], [RING6, "模组 · 6 麦环形", COL.ring], [TOP6, "上边框 · 6 麦线阵", COL.top],
    [TOP4, "上边框 · 4 麦线阵", COL.top], [END6, "两端 · 6 麦", COL.ends], [RING4, "模组 · 4 麦小环", COL.ring]];
  const s = newSlide("摆放位置：拾音与测向", "房间仿真 1：80 个中型会议室（长桌），每方案 480 个样本，理想麦克风；第 9、11 页计入麦克风误差、含小 / 大会议室，绝对数字不同，本页只比排序（与复核一致）；完整结果见附录 B",
    `拾音（扬声器在屏幕两侧时）：6 麦环形 ${f1(steerG(RING6, "合计两侧"))} dB、上边框 6 麦线阵 ${f1(steerG(TOP6, "合计两侧"))} dB、下边框 6 麦线阵 ${f1(steerG(BOT6, "合计两侧"))} dB。`
    + `分项（扬声器在下方）：回声 环形 ${f1(g(RING6, "可转向 SD0", "回声下方"))} dB、下边框线阵 ${f1(g(BOT6, "可转向 SD0", "回声下方"))} dB、上边框线阵 ${f1(g(TOP6, "可转向 SD0", "回声下方"))} dB；吊顶空调各方案 0.1–1.3 dB。`
    + `自适应 MVDR 用理想噪声估计时：环形 ${f1(g(RING6, "MVDR（回声下方）", "合计下方"))} dB，但同时把说话人的早期语音压低约 4–9 dB（第 8 页），不能当可达收益。`
    + `测向（有回声、扬声器在下方）：下边框 6 麦 ${pc(P(BOT6)["doa_acc10_回声下方"])}、6 麦环形 ${pc(P(RING6)["doa_acc10_回声下方"])}、上边框 6 麦 ${pc(P(TOP6)["doa_acc10_回声下方"])}、两端 6 麦 ${pc(P(END6)["doa_acc10_回声下方"])}、4 麦小环 ${pc(P(RING4)["doa_acc10_回声下方"])}；`
    + `86 英寸比 65 英寸装在顶部的方案低 5–10 个百分点（如 6 麦环形 ${pc(PS("65 英寸", RING6)["doa_acc10_空调"])} → ${pc(PS("86 英寸", RING6)["doa_acc10_空调"])}），下边框不受影响。`
    + "原因：线阵测的是与阵列轴线的夹角，人比上边框低时方位被拉向正前方；4 麦小环能分前后，屏幕后的前墙反射成为单独的“声源”；两端分开间距 1.3–1.8 m，近场 + 栅瓣。无反射时各阵列测向误差为 0（已核实）。"
    + "本页为理想麦克风、中型会议室（长桌）；计入麦克风误差（1 dB / 5°）并加入小会议室后，环形拾音低 1.3–2.2 dB、线阵变化 ≤0.8 dB，测向数字也更低，排序不变（第 9 页）。");
  key(s, `拾音看 ① 摄像头模组环形（+${f1(steerG(RING6, "合计下方"))} dB，压住扬声器回声）；测向看 ③ 下边框线阵（${pc(P(BOT6)["doa_acc10_空调"])}）；② 上边框线阵、④ 两角不推荐`);
  T(s, "拾音：比单个麦克风提高的信噪比（+3 dB ≈ 噪声减半）", { x: 0.6, y: 1.7, w: 6.0, h: 0.35, fontSize: 12, bold: true, color: C.navy });
  hbars(s, pick.map(([c, n, col]) => ({ name: tag(n), value: Math.max(0.05, steerG(c, "合计下方")), label: `+${f1(steerG(c, "合计下方"))} dB`, color: col })),
    0.6, 2.1, 6.0, 0.47, { vmax: 11, nameW: 2.4, fs: 10 });
  T(s, "测向：开口 0.5 s 内方向误差 ≤10° 的比例", { x: 6.85, y: 1.7, w: 6.0, h: 0.35, fontSize: 12, bold: true, color: C.navy });
  hbars(s, doa.map(([c, n, col]) => ({ name: tag(n), value: 100 * P(c)["doa_acc10_空调"], label: pc(P(c)["doa_acc10_空调"]), color: col })),
    6.85, 2.1, 5.95, 0.47, { vmax: 100, nameW: 2.4, fs: 10 });
  const why = [["环形能压上下", "屏幕下方 / 两侧扬声器的回声压 9–11 dB；线阵只压 0.5–3 dB"],
    ["上边框线阵测偏", "人比阵列低，方位被拉向正前方"],
    ["4 麦小环测向差", "前墙反射被当成另一个声源"]];
  why.forEach(([h, t], i) => {
    const x = 0.6 + i * 4.1;
    T(s, h, { x, y: 5.95, w: 3.9, h: 0.3, fontSize: 11, bold: true, color: C.ink });
    T(s, t, { x, y: 6.25, w: 3.9, h: 0.5, fontSize: 10, color: C.gray });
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
  key(s, `要能转：人坐偏 40° 以上时，不转向少 ${f1(R(RING6, "40-66"))} dB（环形）/ ${f1(R(BOT6, "40-66"))} dB（线阵）；中型会议室（长桌）多数人在 ±30° 内，差别小`);
  img(s, FIG("fig_steer_angle.png"), 0.45, 1.75, 8.6);
  const rows = [["消声（理论）", `偏 40–65°：环形少 ${f1(Q(RING6, "40-66"))} dB、线阵少 ${f1(Q(BOT6, "40-66"))} dB`, C.gray],
    ["会议室（混响）", `变小：环形 ${f1(R(RING6, "40-66"))} dB、线阵 ${f1(R(BOT6, "40-66"))} dB（消声时的 ${Math.round(100 * R(RING6, "40-66") / Q(RING6, "40-66"))}% / ${Math.round(100 * R(BOT6, "40-66") / Q(BOT6, "40-66"))}%）`, COL.ring],
    ["中型会议室（长桌）", `${f1(100 - BS.az_dist["长桌"][">30°%"])}% 的人在 ±30° 内，平均只差 ${f1(avg(RING6, "长桌"))} / ${f1(avg(BOT6, "长桌"))} dB`, C.navy],
    ["小会议室 / 靠前坐", `${f1(BS.az_dist["小会议室"][">30°%"])}% 的人偏过 30°，平均差 ${f1(avg(RING6, "小会议室"))} / ${f1(avg(BOT6, "小会议室"))} dB`, C.navy]];
  rows.forEach(([h, t, c], i) => {
    const y = 1.85 + i * 1.12;
    s.addShape(p.shapes.RECTANGLE, { x: 9.3, y, w: 0.08, h: 0.92, fill: { color: c }, line: { type: "none" } });
    T(s, h, { x: 9.5, y, w: 3.3, h: 0.36, fontSize: 12.5, bold: true, color: C.ink });
    T(s, t, { x: 9.5, y: y + 0.38, w: 3.3, h: 0.6, fontSize: 11, color: C.gray });
  });
  T(s, "→ 中屏要覆盖 ±60° 的座位，波束必须能转；但“转”本身的收益有限，见下一页", { x: 0.6, y: 6.25, w: 12.1, h: 0.4, fontSize: 12, bold: true, color: COL.ring });
}

// 8 波束方向②：怎么转
{
  const s = newSlide("波束方向②：怎么转", SIMA_S + "；测向 SRP-PHAT 开口后 0.5 s；自适应的噪声在开口前 1 s 估计",
    `5 个预设波束（±60° 均匀）：按真实方位选 ${f1(A(RING6, "离散5 · 理想", "合计下方"))} dB、按测向选 ${f1(A(RING6, "离散5 · 测向", "合计下方"))} dB、按能量选 ${f1(A(RING6, "离散5 · 能量", "合计下方"))} dB（环形，双讲）；`
    + `8 个预设波束 ${f1(A(RING6, "离散8 · 测向", "合计下方"))} dB、连续指向 ${f1(A(RING6, "连续 · 测向", "合计下方"))} dB。指向偏 10° / 20°：环形少 ${f1(A(RING6, "连续 · 理想", "合计下方") - A(RING6, "连续 · 偏10°", "合计下方"))} / ${f1(A(RING6, "连续 · 理想", "合计下方") - A(RING6, "连续 · 偏20°", "合计下方"))} dB，线阵少 ${f1(A(BOT6, "连续 · 理想", "合计下方") - A(BOT6, "连续 · 偏10°", "合计下方"))} / ${f1(A(BOT6, "连续 · 理想", "合计下方") - A(BOT6, "连续 · 偏20°", "合计下方"))} dB。`
    + `理想噪声估计的 MVDR：环形 ${f1(A(RING6, "MVDR · 理想", "合计下方"))} dB，但早期语音被压 ${f1(-A(RING6, "MVDR · 理想", "早期损失下方"))} dB——指向按水平面、无误差设计，与真实（仰角、麦克风误差、前墙反射）不一致，MVDR 把一部分说话人当干扰压掉；加白噪声增益约束（稳健）后语音损失 ${f1(-A(RING6, "MVDR · 实际", "早期损失无回声"))} dB。`
    + `用预设波束中心代替测向方位做 MVDR：${f1(A(RING6, "MVDR · 离散5", "合计下方"))} vs ${f1(A(RING6, "MVDR · 实际", "合计下方"))} dB。`);
  key(s, "5 个预设波束按测向切换就够；再往上的增益在稳健 MVDR，前提是只在没人说话时估计噪声");
  img(s, FIG("fig_steer_methods.png"), 0.45, 1.7, 8.3);
  const ok = [`预设波束 = 事先算好的固定朝向，按测出的方向挑一个；5 个 ≈ 连续指向：环形差 ${f1(Math.abs(A(RING6, "连续 · 测向", "合计下方") - A(RING6, "离散5 · 测向", "合计下方")))} dB`,
    `指向偏 10° 只少 ${f1(A(RING6, "连续 · 理想", "合计下方") - A(RING6, "连续 · 偏10°", "合计下方"))} dB（环形）→ 测向 ±10° 够用`,
    `按能量选：远端安静时与按测向相当（${f1(A(RING6, "离散5 · 能量", "合计无回声"))} vs ${f1(A(RING6, "离散5 · 测向", "合计无回声"))} dB），双讲时少 ${f1(A(RING6, "离散5 · 测向", "合计下方") - A(RING6, "离散5 · 能量", "合计下方"))} dB（回声残留让“最响的波束”不一定朝着说话人）`,
    `稳健 MVDR：再 +${f1(A(RING6, "MVDR · 实际", "合计无回声") - A(RING6, "连续 · 测向", "合计无回声"))} dB（远端安静）/ +${f1(A(RING6, "MVDR · 实际", "合计下方") - A(RING6, "连续 · 测向", "合计下方"))} dB（双讲），压住空调出风口、扬声器这类有方向的噪声；指向用预设波束中心即可`];
  para(s, ok, 8.95, 1.8, 3.85, 3.3, { fontSize: 11 });
  s.addShape(p.shapes.RECTANGLE, { x: 8.95, y: 5.2, w: 3.85, h: 1.45, fill: { color: "FDEDEC" }, line: { color: COL.red, width: 0.75 } });
  T(s, "风险", { x: 9.1, y: 5.27, w: 3.6, h: 0.32, fontSize: 12, bold: true, color: COL.red });
  T(s, `噪声估计里混进说话人（静音检测失效）：比不转向还差，说话人被压 ${f1(-A(RING6, "MPDR · 含说话人", "早期损失无回声"))} dB。去掉稳健约束：说话人被压 ${f1(-A(RING6, "MVDR · 实际无约束", "早期损失无回声"))} dB`,
    { x: 9.1, y: 5.6, w: 3.6, h: 1.0, fontSize: 10.5, color: C.ink });
}

// 9 数量：2 / 4 / 6 麦
{
  const arrs = [[BOT2, "2 麦 · 下边框 6 cm", COL.bot], [RING4, "4 麦 · 小环 r5（模组）", COL.ring], [BOT4, "4 麦 · 线阵 17.5 cm（下边框）", COL.bot],
    [RING6, "6 麦 · 环形 r5（模组）", COL.ring], [BOT6, "6 麦 · 线阵 17.5 cm（下边框）", COL.bot]];
  const M = (n) => Number(n.match(/^(\d)/)[1]);
  const s = newSlide("数量：2 / 4 / 6 麦", SIMA_S + "；计算量为估算（16 kHz，STFT 512 / 256；回声消除子带 NLMS 200 ms；MVDR 按保守估计）",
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
  T(s, "拾音数字：远端安静 / 双讲。远端安静 = 对方会场没人说话，只有空调与自噪声；双讲 = 对方也在说话，屏幕下方扬声器的回声（回声消除后的残留）也进了麦克风", { x: 0.6, y: 4.88, w: 12.1, h: 0.4, fontSize: 10, color: C.gray });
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

// 10 数量、摆放与波束个数
{
  const ring = (n) => bc("ring_r5", `${n} 麦环形 r5 cm`), lin = (n) => bc("fixed_aperture", `${n} 麦线阵 17.5 cm`), sp = (n) => bc("fixed_spacing", `${n} 麦线阵 间距 4.3 cm`);
  const K = (r, b) => r[`SD0|${b || "0.5–4 kHz"}`]["K≤1dB"], Gn = (r) => r["SD0|0.5–4 kHz"].steer_gain_dB;
  const room = (arr, k) => A(arr, "连续 · 理想", "合计下方") - A(arr, `离散${k} · 理想`, "合计下方");
  const s = newSlide("数量、摆放与波束个数", "左：自由场计算，稳健超指向，0.5–4 kHz，预设波束在 ±60° 均匀分布，最差位置比正对说话人的波束损失 ≤1 dB；下：房间仿真 2（扬声器在屏幕下方，按真实方位选波束）",
    `波束个数（≤1 dB）：17.5 cm 线阵 3–6 麦 ${K(lin(3))}–${K(lin(6))} 个；环形 r5 3–6 麦 ${K(ring(3))}–${K(ring(6))} 个；间距固定 4.3 cm 的线阵 2 / 4 / 6 麦 ${K(sp(2))} / ${K(sp(4))} / ${K(sp(6))} 个（孔径随麦数变大）。`
    + `4–8 kHz：环形 r5 ${K(ring(6), "4–8 kHz")} 个、6 麦线阵 17.5 cm ${K(lin(6), "4–8 kHz")} 个。偶数个麦克风的环形在个别频率有对称的假方向（6 麦 r5 约 ${f1(ring(6).grating_free_hz / 1000)} kHz 起），5 / 7 麦环形到 8 kHz 都没有。`
    + `N 个麦克风最多形成 N 个线性独立的波束，自适应（MVDR）最多压 N−1 个干扰方向（阵列信号处理的基本结论）。`);
  key(s, `6 个麦克风 ≠ 6 个波束：环形选 5 个预设波束，17.5 cm 线阵要 ${K(lin(4))}–${K(lin(6))} 个；个数看阵列尺寸，麦数决定波束好不好`);
  img(s, FIG("fig_beam_count.png"), 0.45, 1.7, 8.55);
  T(s, "房间里：只用 3 / 5 / 8 个预设波束，比波束正对说话人少多少（dB，双讲）", { x: 0.6, y: 4.6, w: 8.2, h: 0.32, fontSize: 11.5, bold: true, color: C.navy });
  const rr = (arr, n, c) => [bold(n, { color: c }), ...[3, 5, 8].map((k) => ctr(f1(Math.max(0, room(arr, k))), room(arr, k) > 1 ? { color: COL.red, bold: true } : {}))];
  table(s, [[bold("方案"), ctr("3 个"), ctr("5 个"), ctr("8 个")], rr(RING4, "4 麦小环 r5", COL.ring), rr(RING6, "6 麦环形 r5", COL.ring), rr(BOT4, "4 麦线阵 17.5 cm", COL.bot), rr(BOT6, "6 麦线阵 17.5 cm", COL.bot)],
    0.6, 4.97, [2.6, 1.0, 1.0, 1.0], [0.32, 0.32, 0.32, 0.32, 0.32]);
  T(s, `→ 环形选 5 个：房间里与正对说话人只差 ${f1(Math.max(0, room(RING6, 5)))} dB；自由场按最差位置算要 ${K(ring(6))} 个，也只比 5 个少损失 ${f1(ring(6)["SD0|0.5–4 kHz"].loss_by_K["5"] - ring(6)["SD0|0.5–4 kHz"].loss_by_K["6"])} dB。线阵要 5–8 个`, { x: 6.4, y: 4.97, w: 2.6, h: 1.6, fontSize: 10.5, bold: true, color: COL.ring });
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

// 11 方案复核：同一批房间比 11 种方案（含竞品同类配置）
{
  const s = newSlide("方案复核：11 种方案同场比较（含竞品同类配置）", RVSRC,
    `测向 ≤10°（远端安静 / 双讲扬声器在下方 / 双讲扬声器在两侧）：${["摄像头模组 · 6 麦水平环形 r5", "摄像头模组 · 6 麦水平环形 r4", "摄像头模组 · 6 麦水平环形 r7.5", "摄像头模组 · 4 麦方阵 6.6 cm", "下边框 · 6 麦线阵 17.5 cm", "下边框 · 4 麦线阵 17.5 cm", "上边框 · 6 麦线阵 17.5 cm", "摄像头前脸 · 6 麦竖直环形 r5", "摄像头前脸 · 6 麦 2×3 平面阵"].map((n) => `${n} ${Math.round(RA(n)["doa10[无回声]"])} / ${Math.round(RA(n)["doa10[下方]"])} / ${Math.round(RA(n)["doa10[两侧]"])}%`).join("；")}。`
    + `拾音（5 个预设波束按测向，远端安静 / 双讲下方 / 回声残留低 10 dB / 双讲两侧，dB）：${["摄像头模组 · 6 麦水平环形 r5", "摄像头模组 · 4 麦方阵 6.6 cm", "下边框 · 6 麦线阵 17.5 cm", "摄像头前脸 · 6 麦竖直环形 r5"].map((n) => `${n} ${["无回声", "下方", "下方−10", "两侧"].map((c) => f1(RA(n)[`g[离散5 · 测向][${c}]`])).join(" / ")}`).join("；")}。`
    + `Neat 类（4 麦端射只朝前拾音）：稳健 MVDR 远端安静 ${f1(RA("摄像头模组 · 4 麦端射 4.5 cm")["g[MVDR · 实际][无回声]"])} dB，不能测向，Neat 另配测向麦克风。`
    + "竞品同类配置的孔径：XMOS XVF3800 官方方阵 66 mm；Rally Bar 孔径未公开，按 17.5 cm 设定；扬声器按中屏装在屏幕上，与 Rally Bar 扬声器在条内不同。"
    + "竖直阵列（屏幕平面内、环绕镜头）没有垂直屏幕方向的孔径，形不成朝前的心形波束：自由场下对屏下扬声器方向 300–1000 Hz 不压反增（+1.8 dB），水平环形压 8.7 dB。");
  key(s, `复核后仍选摄像头模组水平环形：它是唯一同时拿到双讲拾音（+${f1(RA(RV6)["g[离散5 · 测向][下方·晚期]"])}–${f1(RA(RV6)["g[离散5 · 测向][下方]"])} dB）和较好测向（${Math.round(RA(RV6)["doa10[无回声]"])}%）的方案；竞品同类配置各缺一项`);
  img(s, FIG("fig_review_map.png"), 0.4, 1.7, 8.9);
  T(s, [{ text: "怎么读：", options: { bold: true, color: C.ink } }, { text: `越靠右上越好。左图看阶段一（双讲，回声残留按完整回声路径；只剩 50 ms 后的残留时环形 +${f1(RA(RV6)["g[离散5 · 测向][下方·晚期]"])} dB、屏下线阵 +${f1(RA("下边框 · 6 麦线阵 17.5 cm")["g[离散5 · 测向][下方·晚期]"])} dB，排序不变），右图看阶段二（MVDR，噪声统计理想时的上限）。远端安静时 5 个预设波束本身只提升约 ${f1(RA(RV6)["g[离散5 · 测向][无回声]"])} dB。本页噪声按屏前 2.5 m 定标、含大会议室，远处的人信噪比更低，所以数字低于第 2、12 页，只比排序`, options: { color: C.gray } }],
    { x: 0.6, y: 5.4, w: 8.7, h: 0.75, fontSize: 10 });
  const RX = 9.5, cards = [
    ["竖直放（环绕镜头）不行", `没有前后孔径，压不住屏下扬声器：双讲 ${f1(RA("摄像头前脸 · 6 麦竖直环形 r5")["g[离散5 · 测向][下方]"])} dB，测向 ${Math.round(RA("摄像头前脸 · 6 麦竖直环形 r5")["doa10[无回声]"])}%`, COL.red],
    ["XMOS 类（4 麦方阵）", `拾音与 6 麦相同，测向低 ${Math.round(RA(RV6)["doa10[无回声]"]) - Math.round(RA("摄像头模组 · 4 麦方阵 6.6 cm")["doa10[无回声]"])} 个点；6 m 外只剩 ${Math.round(RD("摄像头模组 · 4 麦方阵 6.6 cm", "6–8 m"))}%（XMOS 标称工作距离 5 m）`, COL.ring],
    ["Rally Bar 类（屏下线阵）", `测向最好（${Math.round(RA("下边框 · 6 麦线阵 17.5 cm")["doa10[无回声]"])}%），但扬声器在屏上时双讲拾音只有 ${f1(RA("下边框 · 6 麦线阵 17.5 cm")["g[离散5 · 测向][下方]"])} dB`, COL.bot],
    ["半径 4–5 cm", RADIUS_TXT, COL.ring]];
  cards.forEach(([h, t, c], i) => {
    const y = 1.7 + i * 1.15;
    s.addShape(p.shapes.RECTANGLE, { x: RX, y, w: 0.07, h: 1.0, fill: { color: c }, line: { type: "none" } });
    T(s, h, { x: RX + 0.18, y, w: 3.2, h: 0.32, fontSize: 11.5, bold: true, color: c === C.gray ? C.ink : c });
    T(s, t, { x: RX + 0.18, y: y + 0.33, w: 3.2, h: 0.75, fontSize: 9.5, color: C.ink });
  });
  T(s, `→ 风险：① 环形比屏下线阵多出的双讲拾音取决于回声消除后的残留（约 ${Math.round(RA(RV6)["g[离散5 · 测向][下方·晚期]"] - RA("下边框 · 6 麦线阵 17.5 cm")["g[离散5 · 测向][下方·晚期]"])}–${Math.round(RA(RV6)["g[离散5 · 测向][下方]"] - RA("下边框 · 6 麦线阵 17.5 cm")["g[离散5 · 测向][下方]"])} dB），需样机实测；② 2 m 外测向不如屏下线阵（中型会议室 ${Math.round(RL(RV6, "长桌")["doa10[无回声]"])} vs ${Math.round(RL("下边框 · 6 麦线阵 17.5 cm", "长桌")["doa10[无回声]"])}%），双讲时回声把测向拉向扬声器：屏蔽扬声器方向（两侧 ${SP ? Math.round(SPM[RV6]["doa10[两侧]"]) + " → " + Math.round(SP[RV6]["doa10[两侧]"]) + "%" : ""}）+ 远端说话时冻结测向（附录 C）`, { x: 0.6, y: 6.3, w: 12.2, h: 0.5, fontSize: 10.5, bold: true, color: COL.red });
}

// 12 推荐方案与下一步
{
  const s = newSlide("推荐方案与下一步", SIMA_S + "；两端分开取自房间仿真 1；振动、遮挡与衍射未建模，需样机实测",
    "推荐理由：一个阵列同时满足测向与拾音；环形各方位聚焦一致，5 个预设波束即可，不依赖精确测向；回声来自屏幕下方或两侧都能压住。"
    + "回声消除放在波束之前（每个麦克风一路）或每个预设波束一路：波束切换时回声路径不变，不需要重新收敛；放在波束之后只需一路，但每次转向都要重新收敛（公开资料：Kellermann, ICASSP 1997）。");
  key(s, "主方案：摄像头模组 6 麦环形 + 5 个预设波束（按测向切换）+ 回声消除在前；阶段二加稳健 MVDR");
  const r = (a) => [`${Math.round(Adoa(a, "无回声"))}%`, `${f1(A(a, "离散5 · 测向", "合计下方"))} / ${f1(A(a, "MVDR · 实际", "合计下方"))}`];
  table(s, [[bold("方案"), cell("配置"), ctr("测向"), ctr("拾音（双讲，dB）\n5 波束 / MVDR"), ctr("计算量（M 次/s）\n阶段一 / 二"), cell("适用")],
    [bold("主方案", { color: COL.ring }), cell("6 麦环形，半径 4–5 cm，水平放在摄像头模组（底座不随云台转）"), ctr(r(RING6)[0], { bold: true, color: COL.ring }), ctr(r(RING6)[1], { bold: true, color: COL.ring }), ctr(`${Math.round(cmp(6, ST1))} / ${Math.round(cmp(6, ST2))}`), cell("测向与拾音都要")],
    [bold("低成本", { color: COL.endfire }), cell("4 麦小环，半径约 5 cm；方向由摄像头（人脸）辅助"), ctr(r(RING4)[0]), ctr(r(RING4)[1]), ctr(`${Math.round(cmp(4, ST1))} / ${Math.round(cmp(4, ST2))}`), cell("拾音优先、成本敏感")],
    [bold("测向优先"), cell("下边框 4–6 麦线阵 17.5 cm（接近嘴高）"), ctr(`${Math.round(Adoa(BOT4, "无回声"))}% / ${Math.round(Adoa(BOT6, "无回声"))}%`), ctr(r(BOT6)[1]), ctr(`${Math.round(cmp(4, ST1))}–${Math.round(cmp(6, ST1))}`), cell("主要用于转摄像头")],
    [bold("不推荐", { color: COL.red }), cell(`上边框线阵（测向 ${Math.round(Adoa(TOP6, "无回声"))}%、拾音 ${f1(A(TOP6, "离散5 · 测向", "合计下方"))} dB）；两端分开（有回声时测向 ${pc(P(END6)["doa_acc10_回声下方"])}）；2 麦（拾音 <1 dB）`), ctr("—"), ctr("—"), ctr("—"), cell("—")]],
    0.6, 1.75, [1.2, 4.55, 0.95, 1.95, 1.85, 1.63], [0.6, 0.48, 0.48, 0.48, 0.62]);
  const cols = [["系统配置", C.navy, ["波束：0.5–4 kHz 5 个预设（±60°），4–8 kHz 约 10 个；按测向（SRP-PHAT + 平滑）选波束",
      "回声消除：每个麦克风（或每个预设波束）一路，不放在波束之后（一切换就要重新收敛）",
      "测向：屏蔽扬声器方向，远端说话时冻结（附录 C）",
      "阶段二：稳健 MVDR，只在没人说话时更新噪声"]],
    ["与结构 / 硬件确认【待确认】", COL.endfire, ["摄像头模组能否放下直径 8–10 cm 的水平环形；外壳对后半圈的遮挡",
      "扬声器位置与振动传导，麦克风是否加减振套",
      "麦克风一致性（≤1 dB / 5°）与开孔声道；云台转动时阵列是否不动"]],
    ["下一步", COL.ring, ["实物录音验证仿真，与 XMOS 评估板同场对比（附录 E）",
      "进入声源定位算法：SRP-PHAT + 时间平滑基线 → 小网络（已有预研）",
      "阶段二：MVDR 与语音 / 双讲检测联调"]]];
  cols.forEach(([h, c, items], i) => {
    const x = 0.6 + i * 4.1;
    s.addShape(p.shapes.RECTANGLE, { x, y: 4.8, w: 0.07, h: 1.9, fill: { color: c }, line: { type: "none" } });
    T(s, h, { x: x + 0.18, y: 4.78, w: 3.8, h: 0.35, fontSize: 12.5, bold: true, color: c === C.navy ? C.navy : c });
    para(s, items, x + 0.15, 5.15, 3.85, 1.6, { fontSize: 10.5 });
  });
}

// 附录 A：换人、高频、上下
{
  const fx = (n) => Object.fromEntries(Object.entries(HE.fixed5[n]).map(([k, v]) => [k, v.map(f1)]));
  const ri = A2("下方", RING6, "理想"), rc = A2("下方", RING6, "连续 · 测向"), ri0 = A2("无回声", RING6, "理想"), rc0 = A2("无回声", RING6, "连续 · 测向");
  const s = newSlide("附录 A：换人、高频、上下", "左：房间仿真 2，360 次换人（A 说 2 s → 停 0.3 s → B 说 2 s），每 0.1 s 决策；右：自由场计算，稳健超指向",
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

// 附录 B：13 种摆放方案
{
  const s = newSlide("附录 B：13 种摆放方案的完整结果（房间仿真 1）", "房间仿真 1：80 个中型会议室（长桌），每方案 480 个样本，理想麦克风；拾音为稳健超指向、可转向（端射为固定朝前），扬声器在屏幕下方",
    "完整逐样本结果：code/ssl_baseline/out/screen_placement.json；汇总：screen_placement_summary.json。*MVDR（理想噪声）：噪声协方差用真实值，同时把说话人的早期语音压低约 4–9 dB（房间仿真 2），只作参照。");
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
    `房间统计（复核仿真）：小会议室 ${RV.main.room_stats["小会议室"].L.join("–")} × ${RV.main.room_stats["小会议室"].W.join("–")} m，人离阵列 10 / 50 / 90% 分位 ${RV.main.room_stats["小会议室"].dist_p10_50_90.join(" / ")} m；`
    + `中型（长桌）${RV.main.room_stats["长桌"].L.join("–")} × ${RV.main.room_stats["长桌"].W.join("–")} m，${RV.main.room_stats["长桌"].dist_p10_50_90.join(" / ")} m；`
    + `大会议室 ${RV.main.room_stats["大会议室"].L.join("–")} × ${RV.main.room_stats["大会议室"].W.join("–")} m，${RV.main.room_stats["大会议室"].dist_p10_50_90.join(" / ")} m。`
    + `测向误差 ≤20°（摄像头粗转向够用，人脸检测再细调）：6 麦水平环形 ${Math.round(RA(n6)["doa20[无回声]"])}%、屏下 6 麦线阵 ${Math.round(RA(b6)["doa20[无回声]"])}%、4 麦方阵 ${Math.round(RA(x4)["doa20[无回声]"])}%。`
    + `头部朝向（亚心形，背面 −6 dB；朝向在面向屏幕 ±100° 内均匀）：测向 ≤10° 6 麦水平环形 ${Math.round(HD[n6]["doa10[无回声]"])}%、屏下 6 麦线阵 ${Math.round(HD[b6]["doa10[无回声]"])}%、4 麦方阵 ${Math.round(HD[x4]["doa10[无回声]"])}%；双讲拾音 ${f1(HD[n6]["g[离散5 · 测向][下方]"])} / ${f1(HD[b6]["g[离散5 · 测向][下方]"])} / ${f1(HD[x4]["g[离散5 · 测向][下方]"])} dB。`
    + (SP ? `测向只搜 ±75°（屏蔽扬声器方向；中屏扬声器在摄像头看来都在 ±90° 附近），同一批 120 间房，测向 ≤10° 远端安静 / 双讲下方 / 双讲两侧：${[[n6, "6 麦水平环形 r5"], ["摄像头模组 · 6 麦水平环形 r4", "r4"], ["摄像头模组 · 6 麦水平环形 r7.5", "r7.5"], [x4, "4 麦方阵"], [b6, "屏下 6 麦线阵"]].map(([n, l]) => `${l} ${["无回声", "下方", "两侧"].map((c) => Math.round(SPM[n][`doa10[${c}]`])).join(" / ")} → ${["无回声", "下方", "两侧"].map((c) => Math.round(SP[n][`doa10[${c}]`])).join(" / ")}%`).join("；")}。` : ""));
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

save(OUT).then(() => require("./zh_notes").fixFile(OUT)).then(() => console.log("已生成：" + OUT));
