// 会议中屏麦克风阵列与波束（mentor 12-01 / 12-02 任务）：数量（2 / 4 / 6 麦）、形态、摆放位置、固定 / 可转向。
// 数字全部读自 code/ssl_baseline/out/bf_array_geometry.json（自由场计算）与 screen_placement_summary.json（房间仿真）；
// 图来自 figures/（plot_bf_array_geometry.py、plot_screen_placement.py、_build/make_array_bf_figures.py）。
// 风格按 CLAUDE.md（12-02）：简洁、重点突出、图标与示意图；颜色含义固定——环形 青绿、上边框 深蓝、下边框 钢蓝、两端 灰、端射 琥珀、回声 / 风险 红。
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
const PL = JSON.parse(fs.readFileSync(path.join(OUTD, "screen_placement_summary.json"), "utf-8"));
const BF = JSON.parse(fs.readFileSync(path.join(OUTD, "bf_array_geometry.json"), "utf-8")).results;
const P = (cfg) => PL["全部|" + cfg];
const PS = (size, cfg) => PL[size + "|" + cfg];
const f1 = (v) => (Math.round(v * 10 + 1e-9) / 10).toFixed(1);
const pc = (v) => `${Math.round(100 * v)}%`;
const COL = { ring: "2A9D8F", top: "134074", bot: "5B8DB8", ends: "8C96A3", endfire: "E9A23B", red: "C0392B", screen: "134074", bar: "5B8DB8" };
const RING6 = "摄像头模组 · 6 麦环形 r5 cm", RING4 = "摄像头模组 · 4 麦小环 r5 cm", TOP6 = "上边框 · 6 麦线阵 17.5 cm", TOP4 = "上边框 · 4 麦线阵 17.5 cm",
  BOT6 = "下边框 · 6 麦线阵 17.5 cm", BOT4 = "下边框 · 4 麦线阵 17.5 cm", END6 = "两端 · 6 麦", END4 = "两端 · 4 麦", EF4 = "摄像头模组 · 4 麦端射 4.5 cm";
const g = (cfg, beam, k) => P(cfg)[`g[${beam}][${k}]`];
const steerG = (cfg, k) => g(cfg, P(cfg).form === "端射" ? "固定朝前 SD0" : "可转向 SD0", k);
const icon = (s, name, x, y, w) => s.addImage({ path: AB(`icon_${name}.png`), x, y, w, h: w });
const SIMSRC = "房间仿真：80 个会议室（65 / 86 英寸各 40 个，RT60 0.3–0.6 s），每个方案 480 个样本；空调 15 dB、回声残留 0 dB、自噪声 30 dB";

// 1 封面
{
  const s = p.addSlide({ masterName: "COVER" });
  T(s, "会议中屏麦克风阵列与波束", { x: 0.9, y: 2.2, w: 11.5, h: 0.8, fontSize: 32, bold: true, color: C.navy, valign: "middle" });
  T(s, "数量 · 形态 · 摆放位置 · 固定 / 可转向（2 / 4 / 6 麦）", { x: 0.9, y: 3.05, w: 11.5, h: 0.5, fontSize: 18, color: C.gray, valign: "middle" });
  s.addShape(p.shapes.LINE, { x: 0.9, y: 3.75, w: 11.5, h: 0, line: { color: C.navy, width: 1 } });
  T(s, "2026 年 12 月", { x: 0.9, y: 3.9, w: 4, h: 0.4, fontSize: 13, color: C.light, valign: "middle" });
  ["tv_134074", "videocam_134074", "mic_2A9D8F", "speaker_C0392B", "record_voice_over_134074"].forEach((n, i) => icon(s, n, 0.9 + i * 0.75, 4.75, 0.5));
  s.addNotes("会议室中屏（屏幕上集成麦克风阵列、摄像头、扬声器）的麦克风阵列研究：数量只看 2 / 4 / 6 麦，结合波束方向（固定 / 可转向）。方法：自由场计算（形态与聚焦）+ 会议室房间仿真（摆放位置）+ 公开竞品资料。");
}

// 2 结论
{
  const s = newSlide("结论", SIMSRC,
    "数字：测向为 SRP-PHAT（规划阶段一基线）开口后 0.5 s 误差 ≤10° 的比例；拾音为波束输出比单个麦克风提高的信噪比（空调 + 回声残留 + 自噪声合计，扬声器在屏幕下方）。可转向 = 按真实方位指向；固定 5 个波束 = ±60° 均匀分布、取离说话人最近的一个。");
  key(s, `推荐 6 麦环形（半径约 5 cm）装在摄像头模组：测向 ${pc(P(RING6)["doa_acc10_空调"])}、拾音 +${f1(steerG(RING6, "合计下方"))} dB；固定 5 个波束即可`);
  s.addImage({ path: FIG("fig_place_layout.png"), x: 0.4, y: 1.95, w: 5.9, h: 5.9 * 892 / 1700 });
  T(s, "推荐：摄像头模组里的环形", { x: 0.6, y: 5.2, w: 5.5, h: 0.4, fontSize: 13, bold: true, color: COL.ring, align: "center" });
  const rows = [
    ["mic_134074", "数量", `聚焦看孔径，不看麦数：同为 17.5 cm，4 麦与 6 麦主瓣都约 40°（2 kHz）。6 麦的好处是测向更稳（环形 ${pc(P(RING6)["doa_acc10_空调"])} vs 4 麦 ${pc(P(RING4)["doa_acc10_空调"])}）`],
    ["mic_2A9D8F", "形态", `环形能压上下：屏幕下方扬声器的回声压 ${f1(g(RING6, "可转向 SD0", "回声下方"))} dB；沿屏幕的线阵上下分不清，只压 ${f1(g(TOP6, "可转向 SD0", "回声下方"))} dB`],
    ["videocam_134074", "摆放", `摄像头模组环形拾音最好（+${f1(steerG(RING6, "合计下方"))} dB）；下边框线阵测向最好（${pc(P(BOT6)["doa_acc10_空调"])}），拾音 +${f1(steerG(BOT6, "合计下方"))} dB；上边框线阵、两端分开都不推荐`],
    ["speaker_C0392B", "波束", `固定 5 个波束与可转向只差 ${f1(g(RING6, "可转向 SD0", "合计下方") - g(RING6, "固定5 SD0", "合计下方"))} dB（环形）；再加自适应（MVDR）上限 +${f1(g(RING6, "MVDR（回声下方）", "合计下方"))} dB`],
  ];
  rows.forEach(([ic, h, t], i) => {
    const y = 1.85 + i * 1.22;
    icon(s, ic, 6.45, y + 0.12, 0.45);
    T(s, h, { x: 7.05, y, w: 1.0, h: 0.7, fontSize: 14, bold: true, color: C.navy, valign: "middle" });
    T(s, t, { x: 7.95, y, w: 4.8, h: 1.05, fontSize: 11.5, color: C.ink, valign: "middle" });
    if (i < rows.length - 1) s.addShape(p.shapes.LINE, { x: 6.45, y: y + 1.12, w: 6.3, h: 0, line: { color: C.rule, width: 0.75 } });
  });
}

// 3 研究问题与方法
{
  const s = newSlide("研究问题与方法", "自由场计算：理想平面波、各向同性扩散噪声、含麦克风误差；房间仿真：镜像源法，13 种摆放方案在同一批房间、同一批人里同时仿真",
    "麦克风误差：每个麦克风增益误差标准差 1 dB、相位误差 5°（300 次随机抽样）。波束：延迟求和、稳健超指向（白噪声增益 ≥ 0 dB；差分阵列是它的特例）、自适应 MVDR（噪声协方差用真实值，作为上限）。\n代码已用理论值核对：延迟求和白噪声增益 = 10·lg N；半波长间距侧射指向性 = 10·lg N；小间距 2 麦端射超指向 → 6.0 dB；无反射时测向误差为 0。");
  key(s, "四个问题：竞品怎么做、形态与聚焦、固定还是可转向、装在哪里");
  const qs = [["tv_134074", "① 竞品", "中屏 / 视频条用几个麦克风、什么形态、波束固定还是跟随", "公开资料"],
    ["mic_2A9D8F", "② 形态与聚焦", "2 / 4 / 6 麦 × 线阵 / 环形 / 端射：波束多宽、能压哪些方向、麦克风误差的影响", "自由场计算"],
    ["record_voice_over_134074", "③ 固定还是可转向", "固定几个波束才够；可转向要靠测向，测不准损失多少", "计算 + 房间仿真"],
    ["videocam_134074", "④ 摆放位置", "上边框、下边框、两端分开、摄像头模组；扬声器在屏幕下方或两侧；65 / 86 英寸", "房间仿真"]];
  qs.forEach(([ic, h, t, m], i) => {
    const x = 0.6 + i * 3.08, y = 1.85;
    s.addShape(p.shapes.RECTANGLE, { x, y, w: 2.9, h: 2.75, fill: { color: "FFFFFF" }, line: { color: C.rule, width: 0.75 } });
    icon(s, ic, x + 0.2, y + 0.2, 0.5);
    T(s, h, { x: x + 0.82, y: y + 0.2, w: 2.0, h: 0.5, fontSize: 14, bold: true, color: C.navy, valign: "middle" });
    T(s, t, { x: x + 0.2, y: y + 0.85, w: 2.55, h: 1.3, fontSize: 11.5, color: C.ink });
    T(s, m, { x: x + 0.2, y: y + 2.25, w: 2.55, h: 0.35, fontSize: 10.5, color: COL.ring, bold: true });
  });
  table(s, [[bold("房间仿真"), cell("设置")],
    [bold("房间"), cell("会议室 5–9 × 4–7 × 2.7–3.2 m，RT60 0.3–0.6 s；中屏挂前墙（65 / 86 英寸，下沿离地约 0.9 m）；6 人围坐会议桌（嘴高 1.15–1.3 m）")],
    [bold("干扰"), cell("吊顶空调（15 dB）、扬声器回声（回声消除后残留与人声同样响）、麦克风自噪声（30 dB）、另一位说话人")],
    [bold("指标"), cell("测向：SRP-PHAT 开口后 0.5 s，误差 ≤10° 的比例；拾音：波束输出比单个麦克风提高的信噪比")]],
    0.6, 4.85, [1.4, 10.73], [0.36, 0.5, 0.38, 0.38]);
}

// 4 竞品
{
  const s = newSlide("竞品：麦克风数量与波束做法", "厂商官网与数据表（来源见备注）；麦克风在机身上的位置、孔径各家均未公开",
    "IdeaHub S2：6 麦，拾音 12 m（华为实验室理论值），声源定位、DNN 去混响。MAXHUB U4：8 个阵列麦克风，180°、12 m。Yealink MeetingBoard：16 麦 MEMS 阵列，Pro 版 12 m。Neat Board 50：5 麦端射阵列（差分，朝摄像头视野）+ 5 个传感麦克风。Logitech Rally Bar：6 个全向 MEMS，5 个自适应侧射波束，7 m。Poly Studio X70：2 个 MEMS + 2 个二阶麦克风，7.62 m。Neat Bar 2：5 麦端射 + 4 个声源跟踪麦克风。Jabra PanaCast 50：8 麦。Yealink MeetingBar A20：8 个 MEMS，6 m。XMOS XVF3800：1 个扫描波束 + 2 个跟踪波束。Sennheiser TCC2：动态波束自动跟随说话人。\n来源：e.huawei.com/eu/products/enterprise-collaboration/ideahub/ideahub-s2 ；maxhub.com/en/u4_series ；Yealink MeetingBoard 数据表 ；zoom.com/en/hardware/neat-board-50 ；neat.no/bar-2 ；logitech.com Rally Bar 数据表 ；Poly Studio X70 数据表 ；Jabra PanaCast 50 技术规格 ；avispl.com（Yealink A20）。");
  key(s, "中屏多为 6–8 麦（IdeaHub S2 为 6 麦）；波束有三种做法：固定一组波束、端射朝向摄像头、跟随说话人");
  const items = [["Yealink MeetingBoard", 16, "中屏"], ["MAXHUB U4 / V6", 8, "中屏"], ["华为 IdeaHub S2", 6, "中屏"], ["Neat Board 50", 5, "中屏"],
    ["Jabra PanaCast 50", 8, "视频条"], ["Yealink MeetingBar A20", 8, "视频条"], ["Logitech Rally Bar", 6, "视频条"], ["Neat Bar（第 2 代）", 5, "视频条"], ["Poly Studio X70", 4, "视频条"]];
  hbars(s, items.map(([n, v, k]) => ({ name: n, value: v, label: `${v} 麦`, color: k === "中屏" ? COL.top : COL.bar })), 0.6, 1.95, 6.6, 0.46, { vmax: 16, nameW: 2.5 });
  T(s, "■ 中屏　", { x: 3.1, y: 6.2, w: 1.0, h: 0.3, fontSize: 10.5, color: COL.top, bold: true });
  T(s, "■ 视频条", { x: 4.0, y: 6.2, w: 1.2, h: 0.3, fontSize: 10.5, color: COL.bar, bold: true });
  const ways = [["固定一组波束", "Rally Bar：6 麦形成 5 个侧射波束，自适应选择", COL.top],
    ["端射，朝摄像头视野", "Neat：5 麦沿垂直屏幕方向排列，差分波束，不左右转向", COL.endfire],
    ["跟随说话人", "XMOS XVF3800：扫描波束 + 2 个跟踪波束；Sennheiser 吊顶阵列动态跟随", COL.ring]];
  ways.forEach(([h, t, c], i) => {
    const y = 2.0 + i * 1.4;
    s.addShape(p.shapes.RECTANGLE, { x: 7.75, y, w: 0.09, h: 1.1, fill: { color: c }, line: { type: "none" } });
    T(s, h, { x: 8.0, y, w: 4.7, h: 0.4, fontSize: 13, bold: true, color: C.ink, valign: "middle" });
    T(s, t, { x: 8.0, y: y + 0.42, w: 4.7, h: 0.65, fontSize: 11, color: C.gray });
  });
}

// 5 形态与聚焦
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

// 6 线阵 vs 环形：上下方向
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
  T(s, "→ 扬声器装在屏幕下方、空调在吊顶时，线阵在空间上压不住，环形可以（房间仿真见第 8 页）", { x: 8.25, y: 4.85, w: 4.5, h: 0.9, fontSize: 11.5, color: COL.ring, bold: true });
}

// 7 固定还是可转向
{
  const items = ["4 麦小环 r5 cm", "6 麦环形 r5 cm", "4 麦线阵 10.5 cm", "6 麦线阵 10.5 cm", "4 麦线阵 17.5 cm", "6 麦线阵 17.5 cm"];
  const s = newSlide("固定还是可转向", "左：自由场计算，说话人在 ±60° 内，固定波束均匀分布在 ±60°；右：房间仿真（扬声器在屏幕下方，信噪比提升）",
    "固定波束需要的个数：说话人在 ±60° 内任意位置时，取最好的一个固定波束，与正对说话人的波束（可转向）比较对说话人方向的阵列增益，最坏损失 ≤1 dB 所需的个数（稳健超指向）。端射阵列不能左右转向，侧 60° 的说话人比正前方低约 4 dB（4 麦）。");
  key(s, "波束越窄，固定波束要越多；环形用 5–6 个固定波束就与可转向相差 ≤1 dB");
  T(s, "固定波束要几个才与可转向相差 ≤1 dB", { x: 0.6, y: 1.75, w: 6.2, h: 0.35, fontSize: 12.5, bold: true, color: C.navy });
  hbars(s, items.map((n) => ({ name: n, value: BF[n]["SD0_beams_for_1dB"], label: `${BF[n]["SD0_beams_for_1dB"]} 个`, color: n.includes("环") ? COL.ring : COL.top })),
    0.6, 2.2, 6.0, 0.5, { vmax: 9, nameW: 2.2 });
  T(s, "房间仿真：信噪比提升（dB）", { x: 7.2, y: 1.75, w: 5.5, h: 0.35, fontSize: 12.5, bold: true, color: C.navy });
  const r = (cfg) => [bold(cfg.replace("摄像头模组 · ", "模组 ").replace(" r5 cm", "").replace(" 17.5 cm", "")),
    ctr(f1(g(cfg, "可转向 SD0", "合计下方"))), ctr(f1(g(cfg, "测向转向 SD0", "合计下方"))), ctr(f1(g(cfg, "固定5 SD0", "合计下方")))];
  table(s, [[bold("方案"), ctr("可转向（真实方位）"), ctr("可转向（测出的方位）"), ctr("固定 5 个")], r(RING6), r(RING4), r(BOT6), r(TOP6)],
    7.2, 2.2, [1.9, 1.2, 1.25, 1.0], [0.55, 0.45, 0.45, 0.45, 0.45]);
  para(s, ["环形：固定 5 个与可转向只差 0.1–0.3 dB → 固定多波束即可",
    "可转向按测出的方位指向，比按真实方位低 0.2–0.7 dB（测向误差的代价）",
    "端射只能固定朝前，侧面的人约低 4 dB"], 7.2, 4.75, 5.5, 1.8, { fontSize: 11.5 });
}

// 8 摆放位置：拾音
{
  const cfgs = [[RING6, "模组 · 6 麦环形", COL.ring], [RING4, "模组 · 4 麦小环", COL.ring], [EF4, "模组 · 4 麦端射（固定朝前）", COL.endfire],
    [BOT6, "下边框 · 6 麦线阵", COL.bot], [BOT4, "下边框 · 4 麦线阵", COL.bot], [TOP6, "上边框 · 6 麦线阵", COL.top], [TOP4, "上边框 · 4 麦线阵", COL.top], [END6, "两端 · 6 麦", COL.ends]];
  const s = newSlide("摆放位置：拾音", SIMSRC + "；稳健超指向，可转向（端射为固定朝前）",
    `扬声器在屏幕两侧时：6 麦环形 ${f1(steerG(RING6, "合计两侧"))} dB、上边框 6 麦线阵 ${f1(steerG(TOP6, "合计两侧"))} dB、下边框 6 麦线阵 ${f1(steerG(BOT6, "合计两侧"))} dB。`
    + `分项（扬声器在下方）：回声 环形 ${f1(g(RING6, "可转向 SD0", "回声下方"))} dB、下边框线阵 ${f1(g(BOT6, "可转向 SD0", "回声下方"))} dB、上边框线阵 ${f1(g(TOP6, "可转向 SD0", "回声下方"))} dB；吊顶空调各方案 0.1–1.3 dB；另一位说话人 −0.5 ~ 1.5 dB（混响房间里固定波束分不开人）。`
    + `自适应 MVDR（噪声协方差用真实值）上限：环形 ${f1(g(RING6, "MVDR（回声下方）", "合计下方"))} dB、上边框线阵 ${f1(g(TOP6, "MVDR（回声下方）", "合计下方"))} dB。`);
  key(s, `摄像头模组里的环形拾音最好（+${f1(steerG(RING6, "合计下方"))} dB），比线阵高 6–9 dB，主要是压住了扬声器回声`);
  T(s, "扬声器在屏幕下方：波束比单个麦克风提高的信噪比（空调 + 回声残留 + 自噪声）", { x: 0.6, y: 1.72, w: 8.0, h: 0.35, fontSize: 12, bold: true, color: C.navy });
  hbars(s, cfgs.map(([c, n, col]) => ({ name: n, value: Math.max(0.05, steerG(c, "合计下方")), label: `+${f1(steerG(c, "合计下方"))} dB`, color: col })),
    0.6, 2.15, 7.6, 0.5, { vmax: 11, nameW: 2.9 });
  s.addImage({ path: FIG("fig_place_layout.png"), x: 8.55, y: 1.8, w: 4.2, h: 4.2 * 892 / 1700 });
  para(s, [`环形对回声：下方 ${f1(g(RING6, "可转向 SD0", "回声下方"))} dB、两侧 ${f1(g(RING6, "可转向 SD0", "回声两侧"))} dB`,
    `上边框线阵对下方扬声器只压 ${f1(g(TOP6, "可转向 SD0", "回声下方"))} dB（上下分不清），扬声器放两侧时 ${f1(g(TOP6, "可转向 SD0", "回声两侧"))} dB`,
    "两端分开（间距 1.3–1.8 m）：近场与栅瓣，波束几乎无效"], 8.55, 4.2, 4.2, 2.5, { fontSize: 11 });
}

// 9 摆放位置：测向
{
  const cfgs = [[BOT6, "下边框 · 6 麦线阵", COL.bot], [BOT4, "下边框 · 4 麦线阵", COL.bot], [RING6, "模组 · 6 麦环形", COL.ring], [TOP6, "上边框 · 6 麦线阵", COL.top],
    [TOP4, "上边框 · 4 麦线阵", COL.top], [END6, "两端 · 6 麦", COL.ends], [RING4, "模组 · 4 麦小环", COL.ring]];
  const s = newSlide("摆放位置：测向", "房间仿真：80 个会议室、每个方案 480 个样本；SRP-PHAT 开口后 0.5 s，误差 ≤10° 的比例（95% 置信区间约 ±3–4 个百分点）",
    `有回声（扬声器在下方）时：下边框 6 麦 ${pc(P(BOT6)["doa_acc10_回声下方"])}、6 麦环形 ${pc(P(RING6)["doa_acc10_回声下方"])}、上边框 6 麦 ${pc(P(TOP6)["doa_acc10_回声下方"])}、两端 6 麦 ${pc(P(END6)["doa_acc10_回声下方"])}、4 麦小环 ${pc(P(RING4)["doa_acc10_回声下方"])}。`
    + `屏幕尺寸：86 英寸比 65 英寸装在顶部的方案低 5–10 个百分点（屏幕更高，仰角更大），如 6 麦环形 ${pc(PS("65 英寸", RING6)["doa_acc10_空调"])} → ${pc(PS("86 英寸", RING6)["doa_acc10_空调"])}；下边框不受影响。`
    + "核实：无反射时各阵列误差为 0（线阵只有理论上的仰角投影偏差）；4 麦小环的下降只在有混响时出现。");
  key(s, `下边框线阵测向最好（${pc(P(BOT6)["doa_acc10_空调"])}），6 麦环形次之（${pc(P(RING6)["doa_acc10_空调"])}）；上边框线阵受仰角影响，4 麦小环不适合单独测向`);
  T(s, "测向误差 ≤10° 的比例（空调噪声）", { x: 0.6, y: 1.72, w: 7.5, h: 0.35, fontSize: 12, bold: true, color: C.navy });
  hbars(s, cfgs.map(([c, n, col]) => ({ name: n, value: 100 * P(c)["doa_acc10_空调"], label: pc(P(c)["doa_acc10_空调"]), color: col })),
    0.6, 2.15, 7.4, 0.55, { vmax: 100, nameW: 2.6 });
  const why = [["线阵测的是与阵列轴线的夹角", "人比上边框低时方位被拉向正前方，越近越偏侧越明显（仰角 >15° 时只有 58%）；下边框接近嘴高"],
    ["4 麦小环受前墙反射影响", "能分前后，屏幕后的墙反射成为单独的“声源”，4 个麦克风压不住；6 麦可以"],
    ["两端分开", "间距 1.3–1.8 m，近场 + 栅瓣，有回声时降到 37–38%"]];
  why.forEach(([h, t], i) => {
    const y = 1.95 + i * 1.5;
    T(s, h, { x: 8.45, y, w: 4.3, h: 0.4, fontSize: 12.5, bold: true, color: C.ink });
    T(s, t, { x: 8.45, y: y + 0.42, w: 4.3, h: 0.95, fontSize: 11, color: C.gray });
  });
}

// 10 推荐方案
{
  const s = newSlide("推荐方案与下一步", "推荐基于自由场计算与房间仿真；振动耦合、边框遮挡与衍射未建模，需样机实测",
    "推荐理由：一个阵列同时满足测向（88%）与拾音（+9.5 dB）；环形各方位聚焦一致，固定 5 个波束即可，不依赖测向精度；回声来自下方或两侧都能压住。");
  key(s, "主方案：摄像头模组 6 麦环形；低成本：4 麦小环 + 摄像头辅助定位");
  table(s, [[bold("方案"), cell("配置"), ctr("测向"), ctr("拾音"), cell("适用")],
    [bold("主方案", { color: COL.ring }), cell("6 麦环形，半径约 5 cm，水平放在摄像头模组；固定 5 个波束 + 自适应"), ctr(pc(P(RING6)["doa_acc10_空调"]), { bold: true, color: COL.ring }), ctr(`+${f1(steerG(RING6, "合计下方"))} dB`, { bold: true, color: COL.ring }), cell("测向与拾音都要")],
    [bold("低成本", { color: COL.endfire }), cell("4 麦小环，半径约 5 cm；方向由摄像头（人脸）辅助"), ctr(pc(P(RING4)["doa_acc10_空调"])), ctr(`+${f1(steerG(RING4, "合计下方"))} dB`), cell("拾音优先、成本敏感")],
    [bold("测向优先"), cell("下边框 4–6 麦线阵 17.5 cm（接近嘴高）"), ctr(pc(P(BOT6)["doa_acc10_空调"])), ctr(`+${f1(steerG(BOT6, "合计下方"))} dB`), cell("主要用于转摄像头")],
    [bold("不推荐", { color: COL.red }), cell("上边框线阵（仰角偏差、压不住下方回声）；两端分开（近场、栅瓣）；2 麦"), ctr(`${pc(P(TOP6)["doa_acc10_空调"])} / ${pc(P(END6)["doa_acc10_空调"])}`), ctr(`+${f1(steerG(TOP6, "合计下方"))} / +${f1(steerG(END6, "合计下方"))} dB`), cell("—")]],
    0.6, 1.8, [1.3, 5.4, 1.2, 1.5, 2.73], [0.42, 0.62, 0.55, 0.55, 0.62]);
  T(s, "下一步", { x: 0.6, y: 4.75, w: 3, h: 0.35, fontSize: 13, bold: true, color: C.navy });
  para(s, ["样机实测：环形装在摄像头模组时的振动耦合、模组遮挡；与扬声器的实际距离和回声消除后残留",
    "波束：固定 5 个波束 + 自适应（MVDR，上限 +14.7 dB）在实录上验证；扬声器位置与结构同事对齐",
    "之后进入声源定位算法：SRP-PHAT + 时间平滑基线 → 小网络（已有预研结果）"], 0.6, 5.15, 12.1, 1.6, { fontSize: 11.5 });
}

// 11 附录
{
  const s = newSlide("附录：13 种方案的完整结果", SIMSRC + "；拾音为稳健超指向、可转向（端射为固定朝前）",
    "完整逐样本结果：code/ssl_baseline/out/screen_placement.json；汇总：screen_placement_summary.json。");
  const all = ["上边框 · 2 麦 6 cm", TOP4, TOP6, "下边框 · 2 麦 6 cm", BOT4, BOT6, "两端 · 2 麦", END4, END6, RING4, RING6, "摄像头模组 · 2 麦端射 2.5 cm", EF4];
  const rows = [[bold("方案"), ctr("测向 空调"), ctr("测向 +回声下方"), ctr("拾音 扬声器下方"), ctr("拾音 扬声器两侧"), ctr("固定 5 个"), ctr("MVDR 上限")]];
  all.forEach((c) => {
    const q = P(c), ef = q.form === "端射";
    rows.push([cell(c, { fontSize: 9.5 }), ctr(ef ? "—" : pc(q["doa_acc10_空调"]), { fontSize: 9.5 }), ctr(ef ? "—" : pc(q["doa_acc10_回声下方"]), { fontSize: 9.5 }),
      ctr(f1(steerG(c, "合计下方")), { fontSize: 9.5 }), ctr(f1(steerG(c, "合计两侧")), { fontSize: 9.5 }), ctr(ef ? "—" : f1(g(c, "固定5 SD0", "合计下方")), { fontSize: 9.5 }),
      ctr(f1(g(c, "MVDR（回声下方）", "合计下方")), { fontSize: 9.5 })]);
  });
  table(s, rows, 0.6, 1.3, [3.4, 1.3, 1.5, 1.6, 1.6, 1.3, 1.43], [0.36, ...all.map(() => 0.36)]);
}

save(OUT).then(() => require("./zh_notes").fixFile(OUT)).then(() => console.log("已生成：" + OUT));
