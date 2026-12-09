# -*- coding: utf-8 -*-
"""会议产品竞品详表（麦数 / 拾音距离 / 定位与降噪功能 / 痛点）。

一份数据生成：
  01_场景一_摄像头声源定位/竞品调研/会议产品竞品详表_麦数距离痛点.xlsx
  figures/fig_meeting_mic_count.png      各产品麦克风数量（按类别着色）
  figures/fig_meeting_mic_vs_range.png   麦克风数量 vs 厂商宣称拾音距离
信息截至 2026-12-09，只记公开资料原文；查不到的写“未公开”。
"""
import os
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "01_场景一_摄像头声源定位", "竞品调研")
FIG_DIR = os.path.join(ROOT, "figures")
XLSX = os.path.join(OUT_DIR, "会议产品竞品详表_麦数距离痛点.xlsx")

# ---------------------------------------------------------------- 来源
SRC = {
    "H1": ("A", "华为云会议：硬件终端规格参数（IdeaHub S2/B2/S1、智能协同大屏、CloudLink Board 等）", "https://support.huaweicloud.com/productdesc-meeting/equip.html"),
    "H2": ("B", "华为企业业务：IdeaHub S2 产品页（12 m 脚注：华为实验室理论值）", "https://e.huawei.com/en/products/enterprise-collaboration/ideahub/ideahub-s2"),
    "M1": ("B", "MAXHUB V7 电子产品册（2025–2026，第 27–28 页）", "https://mindlinker.maxhub.com/downloads/MAXHUB%20V7%20%E7%94%B5%E5%AD%90%E4%BA%A7%E5%93%81%E5%86%8C"),
    "M2": ("C", "富士胶片商业创新（韩国，经销商）：MAXHUB V7 产品页", "https://www.fujifilm.com/fbkr/ko/products/supplies-and-more/unified-communications/interactive-display/maxhub-v7"),
    "M3": ("B", "MAXHUB 官网：U4 系列", "https://www.maxhub.com/en/u4_series"),
    "Y1": ("B", "Yealink MeetingBoard 数据表（Teams / Zoom 版）", "https://cdn.shopify.com/s/files/1/0338/6245/1337/files/Yealink_MeetingBoard_Teams_Zoom_Edition_Datasheet.pdf"),
    "Y2": ("B", "Yealink MeetingBoard Pro 数据表", "https://www.provu.co.uk/products/yealink-video/MeetingBoard65-PRO/MeetingBoard65-PRO.pdf"),
    "Y3": ("B", "Yealink MeetingBar A40 数据表", "https://www.ipphone-warehouse.com/content/product-datasheets/A40-031.pdf"),
    "Y4": ("C", "AVI-SPL：Yealink MeetingBar A10 / A20 方案手册", "https://avispl.com/yealink-device-solution-for-microsoft-teams"),
    "Y5": ("C", "Q-SYS 帮助文档：集成 Yealink 视频条的 Audio Fence 设置", "https://help.qsys.com/Content/RoomSuite-CollaborationBar/Audio_Settings.htm"),
    "L1": ("B", "Logitech Rally Bar 数据表", "https://www.logitech.com/content/dam/logitech/en_in/video-collaboration/pdf/rallybar.pdf"),
    "L2": ("B", "Logitech 产品中心：Rally Bar Mini 规格", "https://hub.sync.logitech.com/rallybarmini/post/specifications---rally-bar-mini-K3ptSACa3kgpz8h"),
    "L3": ("B", "Logitech 产品中心：Rally Bar Huddle 规格", "https://hub.sync.logitech.com/rallybarhuddle/post/rally-bar-huddle-technical-specifications-tswoyEOkgn1Aja7"),
    "L4": ("B", "Logitech Rally Bar 2 数据表", "https://www.logitech.com/content/dam/logitech/en/business/pdf/rally-bar-2-datasheet.pdf"),
    "P1": ("B", "Poly Studio X70 数据表", "https://www.ipphone-warehouse.com/content/pdf/poly/Poly-Studio-X70-Datasheet.pdf"),
    "P2": ("B", "Poly Studio X52 数据表", "https://www.ipphone-warehouse.com/content/pdf/poly/Poly-Studio-X52-Datasheet.pdf"),
    "P3": ("B", "Poly Studio X30 数据表", "https://www.ipphone-warehouse.com/content/pdf/poly/Poly-Studio-X30-Datasheet.pdf"),
    "P4": ("A", "Polycom 技术公告：Acoustic Fence / Beam Shaping（3725-84091-001，2015；仅见检索摘要）", "https://h30434.www3.hp.com/psg/attachments/psg/Meeting_Room_Solutions/5802/1/Acoustic%20Beam%20Fence%20Technology%20Tech%20Bulletin.pdf"),
    "N1": ("B", "Neat 官网：Neat Bar 2", "https://neat.no/bar-2"),
    "N2": ("B", "Neat 官方文章：How Neat rethought speech quality for large rooms", "https://neat.no/stories/how-neat-rethought-speech-quality-for-large-rooms/"),
    "N3": ("B", "Zoom 硬件页：Neat Board 50；Neat 官网 Bar Pro", "https://www.zoom.com/en/hardware/neat-board-50/"),
    "S1": ("A", "Microsoft Learn：Surface Hub 3 技术规格", "https://learn.microsoft.com/en-us/surface-hub/surface-hub-3-techspecs"),
    "S2": ("A", "Microsoft Learn：Surface Hub 的 Teams 认证（50\"/85\" 分别认证到 2.3 m / 3.5 m）", "https://learn.microsoft.com/en-us/surface-hub/surface-hub-certifications"),
    "S3": ("A", "Microsoft Learn：混合会议设备选型（每位参会者 2.3 m 内应有一支麦克风）", "https://learn.microsoft.com/microsoftteams/hybrid-meetings-device-select"),
    "J1": ("B", "Jabra PanaCast 50 技术规格", "https://www.jabra.com/_/media/Jabra_VXi_Product-Documentation/Jabra-PanaCast-50/Tech-specs/RevJ/EN-PanaCast-50-TechSpec_EMEA-SKUs_28082025.pdf"),
    "C1": ("B", "Cisco Room Bar 数据表（站点拦截自动访问，仅见检索摘要）", "https://www.cisco.com/c/en/us/products/collateral/collaboration-endpoints/webex-room-series/webex-room-bar-ds.html"),
    "C2": ("B", "Cisco Room Bar Pro 数据表（同上，仅见检索摘要）", "https://www.cisco.com/c/en/us/products/collateral/collaboration-endpoints/webex-room-series/room-bar-pro-ds.html"),
    "C3": ("A", "Cisco 支持文档 226725：RoomOS 发言人跟踪不准的排查（仅见检索摘要）", "https://www.cisco.com/c/en/us/support/docs/conferencing/telepresence-management-suite-extensions/226725-roomos-speaker-tracking-is-poor-off.html"),
    "AV": ("C", "AVIXA Xchange：How AI camera tracking gets confused by reflections", "https://xchange.avixa.org/posts/how-ai-camera-tracking-gets-confused-by-reflections"),
    "O1": ("B", "Owl Labs：Meeting Owl 3 规格表（仅见检索摘要）", "https://resources.owllabs.com/hubfs/Spec%20Sheets/Meeting%20Owl%203%20Spec%20Sheet.pdf"),
    "I1": ("B", "Insta360 Connect 规格页（站点人机验证，仅见检索摘要）", "https://www.insta360.com/cn/specs/connect"),
    "X1": ("C", "DoNews：讯飞智能全向麦克风 M2 上线", "https://www.donews.com/news/detail/5/3197926.html"),
    "A1": ("A", "思必驰招股说明书（申报稿，2026）：AI 阵列模组 ±5°、会议方向检测率 >98%、C40/C60", "https://dataclouds.cninfo.com.cn/sjother2/documents/2026/2026-05-25/1d4b495ace513224eeffac7f7ab4bfbf.pdf"),
    "A2": ("C", "中关村在线：思必驰会议麦克风 M12（12 单元，5 m 半径）", "https://dcdv.zol.com.cn/795/7952395.html"),
    "G1": ("A", "视源股份 WO2023066213A1：麦克风阵列及其信号处理方法（Google Patents 原文）", "https://patents.google.com/patent/WO2023066213A1/zh"),
    "G2": ("A", "Plantronics US20210112334A1：Second-order gradient microphone system with baffles for teleconferencing", "https://patents.google.com/patent/US20210112334A1/en"),
    "G3": ("A", "Yealink CN112363112A：基于线性麦克风阵列的声源定位方法及装置", "https://patents.google.com/patent/CN112363112A/zh"),
    "G4": ("A", "华为 WO2019033968A1：摄像机跟踪方法、装置及设备", "https://patents.google.com/patent/WO2019033968A1/zh"),
    "G5": ("A", "Polycom US10134414B1：Interference-free audio pickup in a video conference", "https://patents.google.com/patent/US10134414B1/en"),
    "G6": ("A", "华为 CN112859000B：一种声源定位方法以及装置（麦克风阵列 + 雷达）", "https://patents.google.com/patent/CN112859000B/zh"),
    "MT": ("内部", "mentor《SSL 声源定位技术洞察》（11-18）第 13–14 页；《2027 技术规划 v2》（11-30）第 8–9 页", "01_场景一_摄像头声源定位/资料/"),
}

# ---------------------------------------------------------------- 产品
# 字段：类别, 产品, 形态/屏幕, 麦数(int 或 None), 麦克风形态（原文）, 宣称拾音距离, 距离口径,
#       定位相关, 区域外人声 / 降噪, 跟人方式, 算力 / 芯片, 来源
P = [
    # ---- 中屏（会议平板 / 一体机）
    ("中屏", "华为 IdeaHub S2", "65/75/86 英寸一体机", 6, "6 麦阵列，前向 180°；声学挡板", "12 m", "华为实验室理论值（官网脚注）",
     "声源定位；DNN 去混响", "智能音幕；AEC、AGC", "发言人跟踪、智能导播、人脸自动唤醒；4K 摄像头 80°", "未公开", "H1 H2"),
    ("中屏", "华为 IdeaHub B2", "65/86 英寸一体机", 6, "6 麦，前向 180°", "10 m", "厂商宣称", "未列", "未列", "未列发言人跟踪", "未公开", "H1"),
    ("中屏", "华为 IdeaHub S1 / S1 Pro", "65/86 英寸一体机", 12, "12 麦，前向 180°", "8 m", "厂商宣称", "未列", "AEC、NS、AGC", "发言人跟踪（仅 Pro）", "未公开", "H1"),
    ("中屏", "华为 智能协同大屏", "65/86 英寸", 6, "6 个内置麦克风", "8 m", "厂商宣称", "未列", "未列", "未列", "未公开", "H1"),
    ("中屏", "华为 CloudLink Board 65", "65 英寸", 13, "“12+1 内置阵列麦克风”", "6 m", "厂商宣称", "未列", "未列", "未列", "未公开", "H1"),
    ("中屏", "MAXHUB V7 标准款 / 经典款", "会议平板（多尺寸）", 8, "“天籁 8 阵列麦克风”", "未给数值（“远距离清晰拾音”）", "—",
     "未列", "经典款：AI 智能音幕（“隔绝环境噪声”）、智能降噪", "Auto-Framing 智能取景、发言人自动追踪", "未公开", "M1"),
    ("中屏", "MAXHUB V7 视讯款 / 视讯智真款", "会议平板（55–92 英寸）", 16, "“天籁 16 麦克风阵列”，180°", "15 m", "经销商页面宣传，非原厂规格",
     "未列", "智能降噪", "多模态发言人追踪、智能画廊；三摄", "未公开", "M1 M2"),
    ("中屏", "MAXHUB U4 / V6", "会议平板", 8, "8 个阵列麦克风，180°", "12 m", "官网宣称（V6 86 英寸零售商写 8 m）", "未列", "未列", "未列", "未公开", "M3"),
    ("中屏", "Yealink MeetingBoard", "65/86 英寸一体机", 16, "16 麦 MEMS 波束成形阵列", "8 m", "全双工拾音距离（厂商）",
     "未列", "Enhanced Noise Proof、AI 降噪", "发言人跟踪", "未公开", "Y1"),
    ("中屏", "Yealink MeetingBoard Pro", "65/75/86 英寸一体机", 16, "16 麦 MEMS 阵列", "12 m", "全双工拾音距离（厂商）",
     "未列", "AI Audio 2.1；Video Fence", "发言人跟踪、IntelliFocus", "AI 算力 13.2 TFLOPS（厂商）", "Y2"),
    ("中屏", "Neat Board 50", "50 英寸一体机", 5, "5 麦端射阵列 + 5 个传感麦克风", "未公开", "—", "未列", "未列", "未列", "未公开", "N3"),
    ("中屏", "Microsoft Surface Hub 3（85\"）", "85 英寸一体机", 8, "1 个全频 8 元 MEMS 线阵", "3.5 m", "Teams 认证距离（第三方口径）",
     "未列", "未列", "无内置跟踪摄像头", "未公开", "S1 S2"),
    # ---- 视频条
    ("视频条", "Logitech Rally Bar", "中大会议室视频条", 6, "6 个全向数字 MEMS，形成 5 个自适应侧射波束", "7 m", "厂商宣称（早期数据表 4.5 m）",
     "未列", "RightSound：AI 降噪、AEC、VAD", "RightSight：人形检测自动取景 / 发言人取景", "未公开", "L1"),
    ("视频条", "Logitech Rally Bar Mini", "中小会议室视频条，宽 719 mm", 6, "6 个全向数字 MEMS，5 个自适应侧射波束", "7 m", "厂商宣称",
     "未列", "RightSound：区分语音与其他声音、自动电平", "RightSight：持续感知房间、检测人形", "未公开", "L2"),
    ("视频条", "Logitech Rally Bar Huddle", "小会议室视频条", 6, "6 DMIC 阵列，5 个自适应侧射波束", "7 m", "厂商宣称", "未列", "AI 降噪、AEC、VAD", "未列", "未公开", "L3"),
    ("视频条", "Logitech Rally Bar 2", "中大会议室视频条", 6, "6 DMIC 阵列", "7 m", "厂商宣称",
     "“Beamforming with AI Beam Selection”", "RightSound 3：AI 语音增强、AEC + 残余回声抑制", "RightSight 2", "未公开", "L4"),
    ("视频条", "Poly Studio X30", "小会议室视频条", 4, "4 个 MEMS", "4.57 m", "厂商宣称", "未列", "噪声阻断（noise blocking）", "自动人物取景、自动发言人跟踪", "未公开", "P3"),
    ("视频条", "Poly Studio X52", "中会议室视频条", 4, "2 个 MEMS + 2 个二阶麦克风", "6.09 m", "厂商宣称",
     "未列", "NoiseBlockAI；Acoustic Fence", "DirectorAI：群组 / 人物 / 发言人取景", "未公开", "P2"),
    ("视频条", "Poly Studio X70", "中大会议室视频条（双摄）", 4, "2 个 MEMS + 2 个二阶麦克风", "7.62 m", "厂商宣称",
     "未列", "NoiseBlockAI；Acoustic Fence（屏蔽区域外噪声与旁人交谈）", "DirectorAI：群组 / 人物 / 发言人取景", "未公开", "P1"),
    ("视频条", "Yealink MeetingBar A40", "中小会议室视频条", 8, "8 个 MEMS 阵列", "6 m", "拾音 6 m；高质量拾音 4 m；全双工 3 m（厂商）",
     "未列", "AI 降噪", "发言人跟踪（列在摄像头功能下）", "未公开", "Y3"),
    ("视频条", "Yealink MeetingBar A10 / A20", "小会议室视频条", 8, "8 个 MEMS 阵列", "6 m", "厂商宣称", "未列", "未列", "未列", "未公开", "Y4"),
    ("视频条", "Neat Bar 2", "小会议室视频条", 5, "5 麦端射阵列 + 4 个声源跟踪麦克风", "未公开", "—", "4 个跟踪麦克风做声源跟踪（voice tracking）", "降噪", "声源跟踪辅助取景", "未公开", "N1"),
    ("视频条", "Neat Bar Pro", "大会议室视频条", 16, "16 麦阵列，多波束同时形成，“3D 波束成形”", "未公开", "—",
     "多波束覆盖房间不同区域", "原“最强波束胜出 + 迟滞”，后改多麦混音（NeatOS 26.1.0）", "未列", "未公开", "N2 N3"),
    ("视频条", "Jabra PanaCast 50", "中会议室视频条", 8, "8 麦波束成形阵列", "未公开", "—", "自动发言人检测", "未列", "Virtual Director", "未公开", "J1"),
    ("视频条", "Cisco Room Bar", "中小会议室视频条", 4, "4 点波束成形阵列 + 专用发言人检测阵列（数据表）；Webex 页另写 16 元", "未公开", "—",
     "专用阵列做发言人检测", "降噪", "发言人跟踪", "未公开", "C1"),
    ("视频条", "Cisco Room Bar Pro", "大会议室视频条", 16, "16 元波束成形阵列", "未公开", "—", "未列", "降噪（波束成形阵列）", "未列", "未公开", "C2"),
    # ---- 360° 桌面 / 会议麦
    ("360°桌面", "Owl Labs Meeting Owl 3", "360° 桌面一体机", 8, "8 个全向波束成形麦克风", "5.5 m（半径）", "厂商宣称",
     "声源驱动 360° 摄像头", "未列", "切换发言人约 3 s 内（厂商称）", "Snapdragon（官网两页型号不一致）", "O1 MT"),
    ("360°桌面", "Insta360 Connect", "会议一体机", 14, "14 个全向麦克风", "10 m", "厂商宣称（仅见检索摘要）",
     "声源定位", "未列", "声源定位 + 声纹 + 人脸 + 身体 + 唇动融合", "未公开", "I1"),
    ("360°桌面", "讯飞 智能全向麦克风 M2", "桌面全向麦", 4, "4 麦阵列，360°", "5 m", "新闻稿", "未列", "AEC、降噪、人声增益（内置 DSP）", "—", "内置 DSP", "X1"),
    ("360°桌面", "思必驰 会议麦克风 M12", "桌面全向麦", 12, "12 单元全向阵列", "5 m（半径）", "媒体评测转述", "未列", "未列", "—", "未公开", "A2"),
    ("360°桌面", "MAXHUB 会议扬声器", "桌面全向麦", 6, "6 麦", "5 m", "厂商宣称（mentor 规划转引）", "未列", "未列", "—", "未公开", "MT"),
    # ---- 模组 / 芯片
    ("模组 / 芯片", "思必驰 AI 阵列模组", "可定制模组", 6, "2 / 4 / 6 麦可选（此处按 6 麦计）", "3–5 m", "招股书披露",
     "±5°（招股书）；mentor PPT 转述：线阵约 ±5°、六麦环形约 ±10°", "未列", "—（同公司 C40/C60 摄像头：语音定位 + 视觉锁定发言人）", "未公开", "A1 MT"),
    ("模组 / 芯片", "XMOS XVF3800", "语音处理芯片", 4, "4 麦线阵（33 mm）或方阵（66 mm）", "未公开", "—",
     "1 个扫描波束 + 2 个跟踪波束；主机可读说话人方位", "AEC、降噪", "—", "专用语音芯片，约 400 mW（mentor PPT）", "MT"),
]

CAT_COLOR = {"中屏": "#134074", "视频条": "#2E86AB", "360°桌面": "#F18F01", "模组 / 芯片": "#8E8E8E"}

# ---------------------------------------------------------------- 痛点
PAIN = [
    ("1 拾音距离口径不统一，宣称值不可横比",
     "华为 S2 写 12 m，脚注为实验室理论值；Yealink A40 同一页写拾音 6 m、高质量 4 m、全双工 3 m；Surface Hub 3（85\"，8 麦）Teams 认证只到 3.5 m；Microsoft 建议每位参会者 2.3 m 内有一支麦克风。",
     "部分厂商分“拾音 / 高质量 / 全双工”三档报；Teams 认证给出第三方口径。",
     "对标时只用同口径数字；我们的指标写成“距离 d、RT60、SNR 下的定位误差”。我们仿真会议室发言人距离中位 2.7 m（5–95%：1.6–6.0 m）。",
     "H2 Y3 S2 S3"),
    ("2 区域外人声：走廊、隔壁、玻璃墙外、旁人交谈",
     "Poly 把 Acoustic Fence 写成屏蔽“outside noise and side conversations”；华为 S2、MAXHUB V7 经典款列“智能音幕”；Yealink 有 Audio Fence / Video Fence；Cisco 排障文档建议设“会议区域”避免跟踪到房间外的人。",
     "Poly：比较主麦与“围栏麦”信号判断声音在围栏内外，另有单阵列 Beam Shaping 版本（2015 公告摘要）；Yealink（Q-SYS 集成）：设定拾音方向范围、按角度排除噪声源；Cisco：限定跟踪区域。",
     "单阵列定位只能可靠给方位，距离难估：输出“方位 + 置信度 + 是否在设定扇区内”，扇区外不转摄像头；区域判断与视觉（画面内是否有人）结合。【待确认】华为智能音幕的原理未公开。",
     "P1 P4 H1 M1 Y2 Y5 C3"),
    ("3 墙面 / 桌面反射导致跟踪错人、切换慢",
     "Cisco 排障文档：玻璃墙、混凝土地面等会造成问题；AVIXA 文章：天花、桌面、玻璃反射使麦克风“以为有多个说话人”，导致跟错人和切换慢。",
     "Cisco：设会议区域、改用外置麦跟踪、重新校准；诊断模式显示检测到的人脸是否在说话。AVIXA：吸音挡板、桌垫、窗帘。",
     "测试条件必须包含强反射墙（前墙为屏幕、侧墙玻璃）；方位结果与人脸位置交叉校验，不一致时降置信度、不转向。",
     "C3 AV"),
    ("4 多人交替 / 重叠发言时切换不及时或不稳定",
     "Neat 官方文章：大房间用“最强波束胜出”时，重叠讲话会让一个人清楚、另一个人模糊，局部噪声会“抢焦点”；为防抖引入的切换延迟让交流不自然。Owl 3 厂商称切换发言人约 3 s 内。",
     "Neat：从迟滞选麦改为多波束混音（NeatOS 26.1.0）。",
     "转向逻辑在“保持（防抖）”与“快速切换”之间取舍，需给出切换时延指标；我们已有两人相隔近、唤醒锁定的仿真，可沿用为测试项。",
     "N2 O1 MT"),
    ("5 定位精度几乎不公开",
     "本表 30 余款产品中，只有思必驰公开 ±5°（AI 阵列模组，招股书），mentor PPT 转述其六麦环形约 ±10°；思必驰会议拾音写“方向检测率 >98%”，萤石写公司级“高精度声源定位识别率 86.0%”（见《竞品规格调研_萤石与思必驰.xlsx》），均未给角度阈值与测试条件。",
     "厂商多只公布麦数与拾音距离。",
     "精度要自己测；统一用 MAE 与 Acc@10°（或 @5°），写明距离、混响、噪声与是否有远端回放。",
     "A1 MT"),
    ("6 声音只给方向，最终取景靠视觉融合",
     "Insta360 Connect：声源定位 + 声纹 + 人脸 + 身体 + 唇动；MAXHUB：多模态发言人追踪；Logitech RightSight：人形检测；思必驰 C40/C60：语音定位 + 视觉锁定；Cisco 诊断显示人脸是否在说话。",
     "声学给大致方位，视觉精确取景。",
     "我们的交付是“方位 + 置信度”给摄像头 / 视觉模块；视觉由视觉同事负责，接口（角度坐标系、更新率、置信度含义）需对齐。",
     "I1 M1 L1 A1 C3"),
    ("7 远端回放与全双工：设备自己的扬声器干扰定位",
     "Yealink A40：拾音 6 m，但全双工只到 3 m；MeetingBoard / Pro 以全双工距离报 8 m / 12 m；Rally Bar 2 写 AEC + 残余回声抑制。",
     "各家都把 AEC 与残余回声抑制列为标配。",
     "定位应在 AEC 之后做，或远端说话期间降低置信度 / 冻结方位；测试中加入“远端讲话 + 本地讲话”双讲条件。",
     "Y1 Y2 Y3 L4"),
    ("8 麦克风数量：视频条 4–8 麦为主，中屏多为 6–16 麦",
     "Poly X30 / X52 / X70 均为 4 麦；Logitech Rally 全系 6 麦（Mini / Huddle / Bar / Bar 2）；Yealink A 系列 8 麦；中屏多为 6–16 麦（Neat Board 50 为 5 麦端射 + 5 传感麦）。华为 IdeaHub 从 S1 的 12 麦到 S2 的 6 麦，宣称距离 8 m → 12 m。",
     "麦数与宣称距离不成正比（见麦数–距离散点图）。",
     "与 mentor 12-08 结论一致：先做 6 麦，再看 4 麦；麦数之外，孔径、孔位与算法同样决定效果。",
     "H1 L1 L2 L3 L4 P1 P2 P3 Y3"),
]

# ---------------------------------------------------------------- 孔位 / 孔径 / 算法（专利原文）
# 专利实施例不等于量产产品；“对应产品”一列为判断。
GEO = [
    ("视源股份（MAXHUB 母公司）", "WO2023066213A1（优先权 2021-10-21）", "会议大屏、智能黑板",
     "8 麦非均匀线阵：中心一对 d0 = 30 mm（原文：阵列常与摄像头模组一起用，d0 按实际尺寸预留），向两侧依次 d1 = 25、d2 = 35、d3 = 90 mm，越往外越疏",
     "总孔径 30 + 2 ×（25 + 35 + 90）= 330 mm（按原文数值计算）",
     "低 / 中 / 高三段分别优化固定波束权重（导向矩阵 8 × 181 方向，512 频点），可只选部分对称或非对称通道形成多个波束",
     "判断：与 MAXHUB V7 标准款 / 经典款“8 阵列麦克风”同麦数，是否为量产布局【待确认】", "G1"),
    ("Plantronics（Poly）", "US20210112334A1（优先权 2019-10-11）", "会议视频条（带摄像头）",
     "2 个全向麦 + 2 个二阶麦；二阶麦 = 心形驻极体装在约 1.5 英寸（38 mm）直径的挡板上，挡板离外壳约 0.45 英寸（11 mm）；两个二阶麦装在机身两侧、分别向内斜 +20° / −20°",
     "未给全向麦间距",
     "二阶麦信号约 4 kHz 以下低通、全向麦信号高通，两路相加（挡板与壳面间距会在约 4 kHz 以上引起频响异常）",
     "判断：对应 Studio X50 / X52 / X70 的“2 MEMS + 2 二阶麦”；4 麦靠指向性麦克风拉远拾音，不是为细定位设计", "G2"),
    ("Yealink", "CN112363112A（优先权 2020-10-13）", "视频会议设备（线阵）",
     "均匀线阵，任取间距合适的两麦为一组，取多组",
     "未给具体间距",
     "每组 GCC-PHAT，每 10 ms 帧取互相关前 3 个峰转为角度 → 0–180° 分 18 个 10° 区间，0.5 s 时间窗内计数 → 票数最多的区间若置信度过阈值，取区间内角度均值，否则沿用上一窗 → 有强稳态噪声时，用 VAD 判为噪声的帧同样统计出噪声角，目标与噪声落在同一区间则改取第二多的区间（再过阈值）",
     "判断：业界视频会议定位输出为 10° 一档、0.5 s 更新、带置信度门限，可作定指标参照；流程留到算法阶段再展开", "G3"),
    ("华为", "WO2019033968A1（优先权 2017-08-16）", "会议室导播（双目摄像头 + 麦克风阵列）",
     "麦克风阵列给出声源的水平角与垂直角（阵列形态未给）",
     "未给",
     "双目摄像头算每张人脸的三维坐标 → 换算为水平 / 垂直角，与声源角匹配确定说话人；按过去一段时间（例：30 s–5 min）的发言历史判断单人 / 两人交替 / 多人讨论模式再控制导播；两人距离近时同框",
     "判断：声音给方向、视觉精确定位到人脸的融合结构，与我们“方位 + 置信度给视觉”的接口一致", "G4"),
    ("Polycom（Poly）", "US10134414B1（优先权 2017-06-30）", "视频会议终端",
     "—", "—",
     "检测到声音后看声源方向上是否有人脸：有则发送；无则再做运动检查，判断是人在说话还是噪声，噪声不发送",
     "判断：与痛点 2（区域外人声）对应的公开做法之一：用视觉确认声源处有人", "G5"),
    ("华为", "CN112859000B（优先权 2020-12-31）", "声源定位（麦克风阵列 + 雷达）",
     "实施例写“例如每个麦克风间隔 10 cm，组成圆阵”",
     "—",
     "雷达回波给目标角度，麦克风阵列给入射角，两者融合得到声源位置",
     "判断：多传感器融合方向之一，不是会议产品专用", "G6"),
]

GAPS = [
    ("麦克风在机身上的位置与间距（孔径）", "量产产品均未公开；视源、Poly 专利给出实施例数值（见“孔位与算法（专利）”表）；FCC 内部照片（Poly X30：M72-P018；Yealink A20 / A30：T2C-A20 / T2C-A30）在浏览器中可看，云端访问被拦截", "决定 4 / 6 麦摆放方案"),
    ("定位精度与测试条件", "除思必驰 ±5° 外均未公开；需实测或向供应商索取", "定指标"),
    ("切换时延", "只有 Owl 3 厂商称约 3 s；其余未公开", "定转向逻辑指标"),
    ("智能音幕 / 声学围栏的算法", "华为、MAXHUB 未公开；Poly 有 2015 技术公告（仅见摘要）", "区域外人声屏蔽方案"),
    ("定位与波束在哪块芯片上运行、占多少算力", "均未公开；Yealink 只给整机 AI 算力 13.2 TFLOPS", "端侧资源预算"),
    ("国内会议平板（讯飞、小鱼易连、腾讯 / 飞书生态）的阵列规格", "官方页面未查到麦数与距离", "补全国内对标"),
]

# ---------------------------------------------------------------- Excel
HDR_FILL = PatternFill("solid", fgColor="134074")
ALT_FILL = PatternFill("solid", fgColor="EAF2F8")
WHITE = PatternFill("solid", fgColor="FFFFFF")
THIN = Side(style="thin", color="BFBFBF")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
FONT = "Microsoft YaHei"


def write_sheet(ws, header, rows, widths):
    ws.append(header)
    for r in rows:
        ws.append(list(r))
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[ws.cell(1, i).column_letter].width = w
    for ri, row in enumerate(ws.iter_rows(), 1):
        for c in row:
            c.border = BORDER
            c.alignment = Alignment(wrap_text=True, vertical="top")
            if ri == 1:
                c.fill = HDR_FILL
                c.font = Font(name=FONT, bold=True, color="FFFFFF", size=10)
            else:
                c.fill = ALT_FILL if ri % 2 == 0 else WHITE
                c.font = Font(name=FONT, size=10)
    ws.freeze_panes = "C2" if len(header) > 6 else "A2"


def build_xlsx():
    wb = Workbook()
    ws = wb.active
    ws.title = "产品详表"
    hdr = ["类别", "产品", "形态 / 屏幕", "麦克风数量", "麦克风形态（原文）", "宣称拾音距离", "距离口径",
           "定位相关", "区域外人声 / 降噪", "跟人方式", "算力 / 芯片", "来源编号"]
    rows = [(c, n, f, (m if m is not None else "未公开"), mf, d, dk, loc, ns, tr, hw, s)
            for (c, n, f, m, mf, d, dk, loc, ns, tr, hw, s) in P]
    write_sheet(ws, hdr, rows, [9, 24, 18, 8, 30, 12, 22, 24, 30, 28, 18, 10])

    ws2 = wb.create_sheet("痛点与对应")
    write_sheet(ws2, ["痛点", "公开证据（事实）", "厂商做法（事实）", "对我们的含义（判断）", "来源编号"], PAIN, [26, 60, 44, 52, 16])

    wsg = wb.create_sheet("孔位与算法（专利）")
    write_sheet(wsg, ["申请人", "专利号", "用途", "麦克风布置（原文）", "孔径", "处理流程（原文）", "与产品的对应（判断）", "来源编号"],
                GEO, [16, 22, 16, 48, 22, 60, 36, 8])

    ws3 = wb.create_sheet("公开资料查不到")
    write_sheet(ws3, ["缺口", "现状 / 获取途径", "用途"], GAPS, [32, 60, 24])

    ws4 = wb.create_sheet("来源")
    write_sheet(ws4, ["编号", "证据等级", "来源", "链接"], [(k, v[0], v[1], v[2]) for k, v in SRC.items()], [7, 9, 70, 90])
    ws4.append([])
    ws4.append(["", "", "证据等级：A 官方技术文档 / 监管披露；B 官方产品页、数据表、新闻稿；C 媒体、经销商、评测、二手整理。信息截至 2026-12-09。", ""])
    ws4.cell(ws4.max_row, 3).font = Font(name=FONT, size=9, italic=True)
    for w in (ws, ws2, wsg, ws3, ws4):
        w.sheet_view.zoomScale = 90
    wb.save(XLSX)
    print("saved", XLSX)


# ---------------------------------------------------------------- 图
def set_font():
    for name in ["Microsoft YaHei", "Noto Sans CJK SC", "WenQuanYi Zen Hei", "SimHei"]:
        if any(name == f.name for f in font_manager.fontManager.ttflist):
            plt.rcParams["font.sans-serif"] = [name]
            break
    plt.rcParams["axes.unicode_minus"] = False


def short(name):
    return (name.replace("Microsoft ", "").replace("Logitech ", "").replace("Yealink ", "").replace("Owl Labs ", "")
            .replace("（85\"）", " 85\"").replace(" / 经典款", "/经典").replace(" / 视讯智真款", "/智真"))


def build_figs():
    set_font()
    rows = [p for p in P if p[3] is not None and p[0] != "模组 / 芯片"]
    order = ["中屏", "视频条", "360°桌面"]
    rows.sort(key=lambda p: (order.index(p[0]), p[3]))
    fig, ax = plt.subplots(figsize=(9, 9.5))
    y = list(range(len(rows)))[::-1]
    ax.barh(y, [p[3] for p in rows], color=[CAT_COLOR[p[0]] for p in rows], height=0.7)
    for yi, p in zip(y, rows):
        ax.text(p[3] + 0.2, yi, str(p[3]), va="center", fontsize=9)
    ax.set_yticks(y)
    ax.set_yticklabels([short(p[1]) for p in rows], fontsize=9)
    for v in (4, 6):
        ax.axvline(v, color="#C0392B", lw=0.8, ls="--")
    ax.text(4, len(rows) - 0.2, "4 麦", color="#C0392B", ha="center", fontsize=9)
    ax.text(6, len(rows) - 0.2, "6 麦", color="#C0392B", ha="center", fontsize=9)
    ax.set_xlabel("麦克风数量（个，公开资料）")
    ax.set_xlim(0, 18)
    ax.spines[["top", "right"]].set_visible(False)
    handles = [plt.Rectangle((0, 0), 1, 1, color=CAT_COLOR[c]) for c in order]
    ax.legend(handles, order, loc="lower right", frameon=False)
    ax.set_title("会议产品麦克风数量：视频条 4–8 麦为主，中屏多为 6–16 麦", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG_DIR, "fig_meeting_mic_count.png"), dpi=200)
    plt.close(fig)

    # 麦数 vs 宣称距离（只取厂商宣称、单一数字的）
    pts = []
    for p in P:
        if p[3] is None or p[0] == "模组 / 芯片":
            continue
        d = p[5].split(" ")[0].replace("m", "").replace("（半径）", "")
        try:
            pts.append((p, float(d)))
        except ValueError:
            pass
    fig, ax = plt.subplots(figsize=(9, 5.5))
    for p, d in pts:
        mk = "s" if ("认证" in p[6]) else ("^" if ("经销商" in p[6] or "实验室" in p[6]) else "o")
        ax.scatter(p[3], d, color=CAT_COLOR[p[0]], s=60, marker=mk, zorder=3)
    labels = {"华为 IdeaHub S2": (6, 12), "华为 IdeaHub S1 / S1 Pro": (12, 8), "Poly Studio X70": (4, 7.62),
              "Microsoft Surface Hub 3（85\"）": (8, 3.5), "Logitech Rally Bar": (6, 7), "Yealink MeetingBoard Pro": (16, 12),
              "MAXHUB V7 视讯款 / 视讯智真款": (16, 15), "Owl Labs Meeting Owl 3": (8, 5.5), "Poly Studio X30": (4, 4.57),
              "Yealink MeetingBar A40": (8, 6), "Insta360 Connect": (14, 10)}
    for n, (x, yv) in labels.items():
        nm = short(n).replace("华为 ", "").replace(" / S1 Pro", "").replace(" 视讯款/智真", " 16麦")
        ax.annotate(nm, (x, yv), xytext=(5, 4), textcoords="offset points", fontsize=8)
    ax.set_xlabel("麦克风数量（个）")
    ax.set_ylabel("宣称拾音距离（m）")
    ax.set_xlim(2, 18)
    ax.set_ylim(0, 16.5)
    ax.grid(alpha=0.3)
    ax.spines[["top", "right"]].set_visible(False)
    from matplotlib.lines import Line2D
    h = [Line2D([], [], marker="o", ls="", color="gray", label="厂商宣称"),
         Line2D([], [], marker="^", ls="", color="gray", label="实验室理论值 / 经销商宣传"),
         Line2D([], [], marker="s", ls="", color="gray", label="Teams 认证距离")]
    h += [Line2D([], [], marker="o", ls="", color=CAT_COLOR[c], label=c) for c in ["中屏", "视频条", "360°桌面"]]
    ax.legend(handles=h, loc="upper left", fontsize=8, frameon=False, ncol=2)
    ax.set_title("麦克风数量与宣称拾音距离不成正比；口径不同的数字不能横比", fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG_DIR, "fig_meeting_mic_vs_range.png"), dpi=200)
    plt.close(fig)
    print("figs saved; n points", len(pts))


if __name__ == "__main__":
    build_xlsx()
    build_figs()
