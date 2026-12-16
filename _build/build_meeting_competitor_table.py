# -*- coding: utf-8 -*-
"""会议产品竞品详表（麦数 / 拾音距离 / 定位与降噪功能 / 痛点）。

一份数据生成：
  01_场景一_摄像头声源定位/竞品调研/会议产品竞品详表_麦数距离痛点.xlsx
  figures/fig_meeting_mic_count.png      各产品麦克风数量（按类别着色）
  figures/fig_meeting_mic_vs_range.png   麦克风数量 vs 厂商宣称拾音距离
信息截至 2026-12-09，只记公开资料原文；查不到的写“未公开”。
"""
import os
import statistics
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
    "M4": ("B", "MAXHUB 官网：XBoard for Microsoft Teams Rooms（V7）：16 麦、180°、最佳 8 m / 最大 15 m；55/65/75/86 英寸 + 92 英寸 21:9；音频围栏 + 视频围栏", "https://www.maxhub.com/en/xboard-for-mtr"),
    "Y1": ("B", "Yealink MeetingBoard 数据表（Teams / Zoom 版）", "https://cdn.shopify.com/s/files/1/0338/6245/1337/files/Yealink_MeetingBoard_Teams_Zoom_Edition_Datasheet.pdf"),
    "Y2": ("B", "Yealink MeetingBoard Pro 数据表", "https://www.provu.co.uk/products/yealink-video/MeetingBoard65-PRO/MeetingBoard65-PRO.pdf"),
    "Y3": ("B", "Yealink MeetingBar A40 数据表", "https://www.ipphone-warehouse.com/content/product-datasheets/A40-031.pdf"),
    "Y6": ("B", "Yealink 官网 MeetingBar A50 产品页与 MeetingBar 对比表（12-14 读）：A50 16 MEMS、10 m 全双工、高通 8550；A40 8 MEMS、6 m；A25 8 MEMS、5 m；三款均列 Audio Fence、Video Fence、Speaker Tracking、混响抑制", "https://www.yealink.com/en/product-detail/microsoft-teams-rooms-meetingbar-a50"),
    "Y4": ("C", "AVI-SPL：Yealink MeetingBar A10 / A20 方案手册", "https://avispl.com/yealink-device-solution-for-microsoft-teams"),
    "Y5": ("C", "Q-SYS 帮助文档：集成 Yealink 视频条的 Audio Fence 设置", "https://help.qsys.com/Content/RoomSuite-CollaborationBar/Audio_Settings.htm"),
    "L1": ("B", "Logitech Rally Bar 数据表", "https://www.logitech.com/content/dam/logitech/en_in/video-collaboration/pdf/rallybar.pdf"),
    "L2": ("B", "Logitech 产品中心：Rally Bar Mini 规格", "https://hub.sync.logitech.com/rallybarmini/post/specifications---rally-bar-mini-K3ptSACa3kgpz8h"),
    "L3": ("B", "Logitech 产品中心：Rally Bar Huddle 规格", "https://hub.sync.logitech.com/rallybarhuddle/post/rally-bar-huddle-technical-specifications-tswoyEOkgn1Aja7"),
    "L4": ("B", "Logitech Rally Bar 2 数据表", "https://www.logitech.com/content/dam/logitech/en/business/pdf/rally-bar-2-datasheet.pdf"),
    "P1": ("B", "Poly Studio X70 数据表", "https://www.ipphone-warehouse.com/content/pdf/poly/Poly-Studio-X70-Datasheet.pdf"),
    "P2": ("B", "Poly Studio X52 数据表", "https://www.ipphone-warehouse.com/content/pdf/poly/Poly-Studio-X52-Datasheet.pdf"),
    "P3": ("B", "Poly Studio X30 数据表", "https://www.ipphone-warehouse.com/content/pdf/poly/Poly-Studio-X30-Datasheet.pdf"),
    "P4": ("A", "Polycom 技术公告 3725-84091-001（2015-11）：Acoustic Fence 比较围栏麦与主麦处的声音强弱，主麦处更强判为围栏内；围栏吸顶阵列做约 ±45° 零陷。Beam Shaping 用单个阵列（3 个麦）比较波束方向麦与另两麦的能量形成波束，宽度 ±10° 至 ±60°，灵敏度 0–10 对应宽度", "https://h30434.www3.hp.com/psg/attachments/psg/Meeting_Room_Solutions/5802/1/Acoustic%20Beam%20Fence%20Technology%20Tech%20Bulletin.pdf"),
    "N1": ("B", "Neat 官网：Neat Bar 2", "https://neat.no/bar-2"),
    "N2": ("B", "Neat 官方文章：How Neat rethought speech quality for large rooms", "https://neat.no/stories/how-neat-rethought-speech-quality-for-large-rooms/"),
    "N3": ("B", "Zoom 硬件页：Neat Board 50；Neat 官网 Bar Pro", "https://www.zoom.com/en/hardware/neat-board-50/"),
    "S1": ("A", "Microsoft Learn：Surface Hub 3 技术规格", "https://learn.microsoft.com/en-us/surface-hub/surface-hub-3-techspecs"),
    "S2": ("A", "Microsoft Learn：Surface Hub 的 Teams 认证（50\"/85\" 分别认证到 2.3 m / 3.5 m）", "https://learn.microsoft.com/en-us/surface-hub/surface-hub-certifications"),
    "DH": ("C", "大华 98 英寸智慧会议平板 LPH98-MC470-P 产品页（16 阵列麦克风、8–12 m 远场拾音、声源定位、语音追踪；网站拒绝云端访问，仅见检索摘要）", "https://www.dahuasecurity.com/mena/products/All-Products/Interactive-Whiteboards/Business-Series/MC470-P-Series/LPH98-MC470-P=S2A"),
    "S3": ("A", "Microsoft Learn：混合会议设备选型（每位参会者 2.3 m 内应有一支麦克风）", "https://learn.microsoft.com/microsoftteams/hybrid-meetings-device-select"),
    "J1": ("B", "Jabra PanaCast 50 技术规格", "https://www.jabra.com/_/media/Jabra_VXi_Product-Documentation/Jabra-PanaCast-50/Tech-specs/RevJ/EN-PanaCast-50-TechSpec_EMEA-SKUs_28082025.pdf"),
    "C1": ("B", "Cisco Room Bar 数据表（2026-04-28 更新）：“4-element beamforming microphone array”，另有“front-facing microphones to support speaker tracking”（未写数量）；内置阵列适用 ≤ 5 人、3 m 内；speaker tracking“uses audio triangulation to detect the active speaker”。Webex 产品页写 16 元，与数据表不符，按数据表", "https://www.cisco.com/c/en/us/products/collateral/collaboration-endpoints/webex-room-series/webex-room-bar-ds.html"),
    "C2": ("B", "Cisco Room Bar Pro 数据表（2026-11-19 更新）：“16-element beamforming microphone array for speech pick-up and support for speaker tracking”；内置阵列适用 4 m 内，跟踪最远参会者 6 m", "https://www.cisco.com/c/en/us/products/collateral/collaboration-endpoints/webex-room-series/room-bar-pro-ds.html"),
    "C3": ("A", "Cisco 支持文档 226725（2026-12-04 更新）：RoomOS 发言人跟踪不准的排查。跟踪用 Quad Camera 跟踪麦（拾音范围最宽 5 m、最深 8 m、视场 83°）及吸顶 / 桌面麦；主因是人在麦克风范围外、远处麦克风自动校准距离不准、混响大；诊断可看发言人大致距离、拾音质量和检测到的人脸", "https://www.cisco.com/c/en/us/support/docs/conferencing/telepresence-management-suite-extensions/226725-roomos-speaker-tracking-is-poor-off.html"),
    "AV": ("C", "AVIXA Xchange：How AI camera tracking gets confused by reflections", "https://xchange.avixa.org/posts/how-ai-camera-tracking-gets-confused-by-reflections"),
    "O1": ("B", "Owl Labs 官网 Meeting Owl 3 产品页：360° 全向 8 麦阵列、拾音半径 5.5 m（18 ft）；处理器规格栏写 Snapdragon 605、对比表写 650（同页不一致）；扩展麦再加 2.5 m", "https://owllabs.com/products/meeting-owl-3"),
    "I1": ("A", "Insta360 Connect 官网规格页（浏览器保存原文，2026-12-16）：广角 110° + 云台长焦 40°（水平 ±35°、垂直 ±20°），内置 14 颗全向麦克风，拾音 10 米，机身 685 × 77 × 86.1 mm", "https://www.insta360.com/cn/specs/connect"),
    "I2": ("B", "Insta360 Connect 官网（检索引擎收录摘要；浏览器保存的规格页中未见此句）：声源 + 声纹 + 人脸 + 身体 + 唇动融合跟踪", "https://www.insta360.com/cn/specs/connect"),
    "X1": ("C", "DoNews：讯飞智能全向麦克风 M2 上线", "https://www.donews.com/news/detail/5/3197926.html"),
    "A1": ("A", "思必驰招股说明书（申报稿，2026）：AI 阵列模组 ±5°、会议方向检测率 >98%、C40/C60", "https://dataclouds.cninfo.com.cn/sjother2/documents/2026/2026-05-25/1d4b495ace513224eeffac7f7ab4bfbf.pdf"),
    "A2": ("C", "中关村在线：思必驰会议麦克风 M12（12 单元，5 m 半径）", "https://dcdv.zol.com.cn/795/7952395.html"),
    "G1": ("A", "视源股份 WO2023066213A1：麦克风阵列及其信号处理方法（Google Patents 原文）", "https://patents.google.com/patent/WO2023066213A1/zh"),
    "G2": ("A", "Plantronics US20210112334A1：Second-order gradient microphone system with baffles for teleconferencing", "https://patents.google.com/patent/US20210112334A1/en"),
    "G3": ("A", "Yealink CN112363112A：基于线性麦克风阵列的声源定位方法及装置", "https://patents.google.com/patent/CN112363112A/zh"),
    "G4": ("A", "华为 WO2019033968A1：摄像机跟踪方法、装置及设备", "https://patents.google.com/patent/WO2019033968A1/zh"),
    "G5": ("A", "Polycom US10134414B1：Interference-free audio pickup in a video conference", "https://patents.google.com/patent/US10134414B1/en"),
    "G6": ("A", "华为 CN112859000B：一种声源定位方法以及装置（麦克风阵列 + 雷达）", "https://patents.google.com/patent/CN112859000B/zh"),
    "H3": ("B", "华为 IdeaHub S3 数据表（2025，经销商托管的官方 PDF）：24 麦、180°、15 m；65/75/86 英寸；双摄广角 80° / 长焦 65°", "https://download.discomp.cz//Huawei/Datasheets/Huawei%20Ideahub%20S3%20Datasheet.pdf"),
    "H4": ("B", "华为新闻稿：IdeaHub ES3/S3 发布（MWC 2025）；“智能音幕 2.0，可调圆形音幕范围”（站点拦截自动访问，仅见检索摘要）", "https://e.huawei.com/cn/news/2025/solutions/enterprise-collaboration/ideahub-everywhere"),
    "HV": ("A", "华为 VPT300 安装调测指南（单 VPT300，Issue 04，2020-02-11，ManualsLib 第 31 页）：讲话持续 3–5 s（高灵敏度）/ 5–8 s（中）/ 10–20 s（低）后切到发言人特写；测试条件：安静环境、发言人距 VPT300 > 2 m、正常音量连续说话、秒表计时；超过上限 150% 需校准", "https://www.manualslib.com/manual/2138690/Huawei-Vpt300.html?page=31"),
    "L5": ("B", "Logitech RightSight 2 说明：视觉 + 声音方向定发言人；4.5 m 内检测；反应 2–7 s", "https://hub.sync.logitech.com/collabosguides/post/3-4-rightsight-2-speaker-view-group-view-PXdfb8qcHkzCMwb"),
    "X2": ("A", "科大讯飞 C4203-N02C 双麦降噪芯片产品规格书 V1.1：声源定位精度 ±10°（可选功能）；360° 远场 5 m；适用场景含会议室", "https://cdn.iflyos.cn/public/C4203-N02C%E5%8F%8C%E9%BA%A6%E9%99%8D%E5%99%AA%E8%8A%AF%E7%89%87%E4%BA%A7%E5%93%81%E8%A7%84%E6%A0%BC%E4%B9%A6V1.1_Brief.pdf"),
    "X3": ("A", "科大讯飞 C4203-L02C 双麦离线语音交互芯片产品规格书 V1.0（CSK4002）：声源定位精度 ±10°", "https://cdn.iflyos.cn/public/C4203-L02C%E5%8F%8C%E9%BA%A6%E7%A6%BB%E7%BA%BF%E8%AF%AD%E9%9F%B3%E4%BA%A4%E4%BA%92%E8%8A%AF%E7%89%87%E4%BA%A7%E5%93%81%E8%A7%84%E6%A0%BC%E4%B9%A6-Brief_V1.0.pdf"),
    "X4": ("C", "发现报告转载：科大讯飞《机器人交互现状与趋势展望》（线性 2 麦至环形 6 麦；前四后四麦阵 ±10° 定位准确率 90%）", "https://www.fxbaogao.com/detail/5555925"),
    "X5": ("C", "IT之家：科大讯飞发布 AI 投影仪 AP10 / AP10W、AI 麦克风投屏器 MC10（全向麦克风阵列，最远 10 m 拾音）", "https://www.ithome.com/0/577/961.htm"),
    "X6": ("B", "科大讯飞官网：A.I. Speakerphone M2（4 麦，5 m 半径）", "https://www.iflytek.com/en/products/microphone/m2.html"),
    "T1": ("C", "C114：腾讯会议天籁语音模组（12 m 拾音、多讲话人实时追踪、多人自动取景；2021）", "https://m.c114.com.cn/w2684-1167185.html"),
    "CS1": ("B", "Cisco Board Pro G2 数据表（2025-09）：14-element beamforming microphone array；内置阵列按 4 m 内优化；speaker tracking 用 audio triangulation 检测发言人", "https://www.cisco.com/c/en/us/products/collateral/collaboration-endpoints/webex-board/board-pro-g2-ds.html"),
    "CS2": ("B", "Cisco Board Pro G3 数据表：14-element 阵列、4 m；NVIDIA AI chipset；1080p 取景最远 7 m", "https://www.cisco.com/c/en/us/products/collateral/collaboration-endpoints/webex-board/board-pro-g3-ds.html"),
    "CS3": ("B", "Cisco Board Pro（第一代）数据表：14 element second-generation microphone array", "https://www.cisco.com/c/en/us/products/collateral/collaboration-endpoints/webex-board/webex-board-pro-ds.html"),
    "N4": ("B", "Neat Board Pro 官网规格：5 microphones angled in an end-fire array + 5 sensor / audio localization mics；适用空间 33 ft / 10 m", "https://neat.no/board-pro/?specs"),
    "DT": ("B", "DTEN 官网 D7X AI Board 产品页与规格书 v1.1（2025）：15 元波束成形麦克风阵列、speaker tracking 跟随移动发言人；55 / 75 英寸；双 4K 深度传感器 160°，InclusiZone 自动划定会议区，路过玻璃墙的人不进画面；3D 降噪、语音分离。拾音距离官网与规格书未写（约 30 ft 只见检索摘要）", "https://www.dten.com/products/d7x-ai/"),
    "GO": ("C", "CDW / SHI 零售商规格：Google Meet Series One Board 65（Avocor）8 microphones；Avocor 预发布数据表：TrueVoice、专用 TPU 降噪", "https://cdw.com/product/avocor-google-meet-series-one-board-65-interactive-display/6955508"),
    "SH": ("A", "Sharp PN-CD701（Windows Collaboration Display，70 英寸）官方规格表（已停产）：Array microphone x 4，拾音 4–6 m，Camera Field of View 120；阵列定位发言人并指向", "https://sharpone.sharp.co.uk/api/pim/download/3b6c0a3d-c58d-453b-9a05-5996f2d044ca"),
    "HX1": ("C", "快科技：海信 AI 会议平板 XW5F 发布（2025-03-10）：8 麦克风阵列、12 m 拾音、140° 摄像头；京海系列（2025-12-10）承袭同配置", "https://news.mydrivers.com/1/1034/1034929.htm"),
    "HX2": ("C", "中华网（2026-07-17，经销商推广文）：海信 MR6E 8 阵列环形麦克风、天籁 Inside 2.0、最远 14 m；MR6D 12 m（手机版、电脑版网页 12-14 再查均返回 404，已删除；仅见检索摘要）", "https://tech.china.com/articles/20260717/202607171920052.html"),
    "NL1": ("C", "快科技：Newline（鸿合旗下）NCM3 系列云会议平板（2025-11-18）：16 阵列麦克风、15 m、180°、天籁 inside、自动框选全员", "https://news.mydrivers.com/1/1087/1087187.htm"),
    "NL2": ("C", "快科技 / 智东西：Newline TC65A（腾讯会议认证，65 英寸，2022-04）：8 通道线性麦克风阵列、12 m、天籁 inside；顶部 800 万像素摄像头", "https://news.mydrivers.com/1/827/827504.htm"),
    "HH": ("C", "太平洋电脑网产品库（云端无法直接打开，仅见检索摘要）：鸿合 HD-75CE / HD-86CE 内置 4 系列麦克风、全向拾音 12 m", "https://product.pconline.com.cn/multi/meeting_system/156925/c22571/"),
    "LN1": ("C", "快科技：联想 thinkplus T86pro（腾讯会议合作款，2022-07）：12 阵列智能降噪麦克风、8 m；发言人画面居中放大", "https://news.mydrivers.com/1/849/849016.htm"),
    "LN2": ("C", "快科技：联想 thinkplus 会议平板 P65+（2023-12）：8 阵列智能降噪麦克风；可插拔 4K 120° 摄像头", "https://news.mydrivers.com/1/952/952472.htm"),
    "HR": ("A", "皓丽海外官网 M6APro EDLA 规格：48MP 摄像头、Auto-framing、Speaker Tracking、8 Mic Array；同系列 M8A（8 阵列、12 m、180°）与 M6APro V2（12 m、180°）官网页；旧 M6A Pro 页检索摘要写 AI 声源定位结合发言人追踪与人脸识别", "https://global.horion.com/m6apro-edla/"),
    "HK": ("A", "海康威视会议平板官网规格参数（65 / 75 / 86 英寸）：全指向 8 阵列排布、回声消除、智能降噪、拾音 8 m、32 kHz / 16 bit；WonderHub V7 尊享款页：内置 800 万像素摄像头、8 阵列麦克风 360°", "https://ifpd.hikvision.com/specifications.html"),
    "KD": ("C", "智东西：科达发布会（2020-11）：协作式会议屏，波束阵列麦克风、180°、8 m；自动取景、发言人跟踪", "https://zhidx.com/p/244999.html"),
    "XY": ("B", "小鱼易连官网 智能会议平板：4K 摄像头支持人脸识别、智能取景、声源定位；自动切换发言人特写（麦数未写）", "https://www.xylink.com/hardware/meetingBoard"),
    "HB3": ("B", "华为 IdeaHub Board 3 官网（云端无法直接打开，仅见检索摘要）：发言人语音追踪、8 m 远距拾音（麦数未写）", "https://e.huawei.com/cn/products/enterprise-collaboration/ideahub-board/ideahub-board3"),
    "HB3P": ("A", "华为 IdeaHub Board 3 Pro 产品概述 24.0（文档版本 01，2024-12-24，华为企业业务资料下载）：内置 6 麦，48 kHz / 24 bit，拾音 10 米、180°；前视图标注麦克风在上边框中部；摄像机为外接（USB / HDMI + COM 控制，32 个预置位）；可按落地支架 / 挂墙 / 嵌墙选择配置项", "https://e.huawei.com/cn/products/enterprise-collaboration/ideahub-board/ideahub-board3"),
    "MX5": ("C", "快科技：MAXHUB 新品媒体品鉴会（2026-10-23）：新一代专业视讯终端 16 阵列天籁阵列麦克风、四摄三焦段、多模态 AI 运镜、发言人追踪", "https://news.mydrivers.com/1/1159/1159873.htm"),
    "TL": ("C", "快科技：腾讯天籁 inside 3.0（2024-04）：16 mic 多模态方案、智能音幕；天籁 inside 已用于 MAXHUB、Newline、海信商显、TCL、皓丽、大华等", "https://news.mydrivers.com/1/974/974937.htm"),
    "ZX": ("C", "快科技（2025-06-30）：中兴 AI 智会屏 TCS510 PRO：16 mic 阵列、16 m 拾音；四摄（1 全景 + 3 长焦）；腾讯天籁 inside 多模态（人脸、声纹、唇部、动作）追踪发言人；屏幕尺寸未写", "https://news.mydrivers.com/1/1056/1056969.htm"),
    "BC": ("B", "Barco ClickShare X-Display 65\" 规格书（Last updated 29 May 2025）：16 beamforming MEMS microphones、up to 12 m、180°；AI soundscreen 30°/60°/90°/180° 四档；speaker framing / group framing", "https://assets.barco.com/m/521fdcd78a4ca8f7/original/ClickShare-X-Display-65-en-Spec-sheet.pdf"),
    "XM1": ("C", "我爱音频网拆解（2025-05-09）：小米音视频会议扬声器（HYYTJME01）包装参数“主机线阵 6 麦、扩展麦环阵 3 麦；主机 5 米、扩展麦 3 米”；拆解：摄像头旁指示灯 / 麦克风小板背面 6 颗 MEMS；语音前端芯片国芯 GX8008（NPU + DSP），主控高通 APQ8053", "https://www.52audio.com/archives/237618.html"),
    "P5": ("B", "Polycom G7500 管理员手册第 74 页（manualslib 转载）：Acoustic Fence 需在主麦外至少再接 1 个麦（桌面 / 吸顶麦，最多 3 个 IP 麦）；灵敏度 0–10，越高以主麦为中心的围栏半径越大；开启立体声环绕时不可用", "https://www.manualslib.com/manual/1720876/Polycom-G7500.html?page=74"),
    "SN": ("C", "新浪（2026-08-15）七款会议平板横评：创维 MT 系列、TCL V50E 等入门安卓款无摄像头，未写麦克风规格", "https://news.sina.cn/sx/2026-08-15/detail-ininkfht2351384.d.html"),
    "UV": ("C", "宇视 Unear A30 产品页：4 麦全向、5 m（仅见检索摘要；非会议平板）", "https://www.uniview.com/us/Uniarch/VCD/IoT-Unear_A30/"),
    "SW": ("C", "界面新闻（记者稿）：视源股份 2009 年创立希沃（教育交互平板）、2017 年创立 MAXHUB（会议交互平板）；洛图科技：2024 年中国商用交互平板 MAXHUB 市占 28%", "https://m.jiemian.com/article/13637434.html"),
    "XM2": ("C", "IT之家（2022-08-12）：小米会议宝 mini：4 阵列麦克风、360° 拾音、最大 10 m；A35 四核处理器", "https://www.ithome.com/0/634/665.htm"),
    "TV": ("A", "TCL V66N 会议平板官网：8 阵列波束成形麦克风、8 m，AI 降噪 / 混响抑制 / 回声消除；5000 万像素、105° 无畸变镜头", "https://www.tcl.com/cn/zh/tclbusiness/v66n"),
    "TC": ("C", "IT之家（2026-10-12）：TCL 商显 2026 秋季新品：会议电视“4 阵列 AI 降噪麦克风 8 米拾音”；会议平板“4K 专业摄像头、8 阵列 AI 降噪麦克风”", "https://www.ithome.com/1/011/820.htm"),
    "JV": ("C", "知乎推广文：JAV H289 会议平板（65/75/86/100 英寸）12 阵列麦克风（仅见检索摘要）", "https://www.zhihu.com/tardis/jm/art/2052417600898995163"),
    "MT": ("内部", "mentor《SSL 声源定位技术洞察》（11-18）第 13–14 页；《2027 技术规划 v2》（11-30）第 8–9 页", "01_场景一_摄像头声源定位/资料/"),
}

# ---------------------------------------------------------------- 产品
# 字段：类别, 产品, 形态/屏幕, 麦数(int 或 None), 麦克风形态（原文）, 宣称拾音距离, 距离口径,
#       定位相关, 区域外人声 / 降噪, 跟人方式, 算力 / 芯片, 来源
P = [
    # ---- 中屏（会议平板 / 一体机）
    ("中屏", "华为 IdeaHub S2", "65/75/86 英寸一体机", 6, "6 麦阵列，前向 180°", "12 m", "华为实验室理论值（官网脚注）",
     "声源定位；DNN 去混响", "智能音幕（英文规格写 acoustic baffle）；AEC、AGC", "发言人跟踪、智能导播、人脸自动唤醒；4K 摄像头 80°", "未公开", "H1 H2"),
    ("中屏", "华为 IdeaHub B2", "65/86 英寸一体机", 6, "6 麦，前向 180°", "10 m", "厂商宣称", "未列", "未列", "未列发言人跟踪", "未公开", "H1"),
    ("中屏", "华为 IdeaHub S1 / S1 Pro", "65/86 英寸一体机", 12, "12 麦，前向 180°", "8 m", "厂商宣称", "未列", "AEC、NS、AGC", "发言人跟踪（仅 Pro）", "未公开", "H1"),
    ("中屏", "华为 智能协同大屏", "65/86 英寸", 6, "6 个内置麦克风", "8 m", "厂商宣称", "未列", "未列", "未列", "未公开", "H1"),
    ("中屏", "华为 CloudLink Board 65", "65 英寸", 13, "“12+1 内置阵列麦克风”", "6 m", "厂商宣称", "未列", "未列", "未列", "未公开", "H1"),
    ("中屏", "MAXHUB V7 标准款 / 经典款", "会议平板（多尺寸）", 8, "“天籁 8 阵列麦克风”", "未给数值（“远距离清晰拾音”）", "—",
     "未列", "经典款：AI 智能音幕（“隔绝环境噪声”）、智能降噪", "Auto-Framing 智能取景、发言人自动追踪", "未公开", "M1"),
    ("中屏", "MAXHUB V7 视讯款 / 视讯智真款", "会议平板（55–92 英寸）", 16, "“天籁 16 麦克风阵列”，180°", "15 m", "官网宣称最大距离（XBoard MTR 版：最佳 8 m / 最大 15 m）",
     "未列", "智能降噪；“Intelligent audio fence”（MTR 版）", "多模态发言人追踪、智能画廊；三摄；MTR 版“实时定位声源”，支持两人同时发言双画面", "未公开", "M1 M2 M4"),
    ("中屏", "MAXHUB U4 / V6", "会议平板", 8, "8 个阵列麦克风，180°", "12 m", "官网宣称（V6 86 英寸零售商写 8 m）", "未列", "未列", "未列", "未公开", "M3"),
    ("中屏", "Yealink MeetingBoard", "65/86 英寸一体机", 16, "16 麦 MEMS 波束成形阵列", "8 m", "全双工拾音距离（厂商）",
     "未列", "Enhanced Noise Proof、AI 降噪", "发言人跟踪", "未公开", "Y1"),
    ("中屏", "Yealink MeetingBoard Pro", "65/75/86 英寸一体机", 16, "16 麦 MEMS 阵列", "12 m", "全双工拾音距离（厂商）",
     "未列", "AI Audio 2.1；Video Fence + Audio Fence（数据表）", "发言人跟踪、IntelliFocus", "AI 算力 13.2 TFLOPS（厂商）", "Y2"),
    ("中屏", "华为 IdeaHub S3（2025）", "65/75/86 英寸一体机", 24, "24 麦阵列，拾音角度 180°", "15 m", "厂商宣称",
     "DNN 去混响", "智能音幕 2.0（可调圆形音幕范围，新闻稿摘要）；AI 降噪、多路语音增强", "发言人跟踪、Auto-Framing、Auto-Crop；双摄 广角 80° / 长焦 65°", "未公开", "H3 H4"),
    ("中屏", "Cisco Board Pro（G1 / G2 / G3）", "55/75 英寸一体机", 14, "“14-element beamforming microphone array”", "4 m", "内置阵列优化距离（数据表；更远建议加外接麦）",
     "speaker tracking：“uses audio triangulation to detect the active speaker”", "AI noise removal；Meeting zones（按画面排除区外人员）", "声音三角定位 + 人物检测取景；1080p 取景最远 7 m", "G3：NVIDIA AI chipset", "CS1 CS2 CS3"),
    ("中屏", "Neat Board Pro", "65 英寸一体机", 5, "5 麦端射阵列 + 5 个 audio localization 麦", "10 m", "官网适用空间（33 ft）",
     "5 个 audio localization 麦", "回声消除、降噪、去混响", "Neat Symmetry：按人取景、dynamic speaker focus", "未公开", "N4"),
    ("中屏", "DTEN D7X AI", "55/75 英寸一体机", 15, "15 元波束成形麦克风阵列（官网；原 D7X 资料写 12 麦）", "约 9 m（30 ft）", "仅见检索摘要（官网与规格书未写距离）",
     "未列", "3D 降噪、语音分离、AEC、AGC；InclusiZone 用深度传感器自动划定会议区（视频）", "speaker tracking 跟随移动发言人（未写依据）；双深度传感器 + 4800 万像素摄像头按人取景", "未公开（写有独立 AI 处理器）", "DT"),
    ("中屏", "Google Meet Series One Board 65", "65 英寸一体机", 8, "8 microphones（零售商规格）", "未公开", "—",
     "未列", "TrueVoice：专用 TPU 降噪", "未列", "TPU（降噪）", "GO"),
    ("中屏", "Sharp PN-CD701（已停产）", "70 英寸 Windows Collaboration Display", 4, "Array microphone x 4", "4–6 m", "厂商规格表",
     "阵列定位发言人并把拾音指向发言人", "未列", "未列", "未公开", "SH"),
    ("中屏", "海信 AI 会议平板 XW5F / 京海系列", "会议平板", 8, "8 麦克风阵列", "12 m", "厂商发布稿（媒体刊发）",
     "未列", "未列", "未列（5000 万像素 140° 摄像头）", "未公开", "HX1"),
    ("中屏", "海信 MR6C / MR6E", "会议平板", 8, "“8 阵列环形麦克风”（经销商推广文）", "14 m（MR6E）", "经销商推广文",
     "未列", "腾讯天籁 Inside 2.0 降噪", "麦克风阵列联动摄像头（推广文）", "未公开", "HX2"),
    ("中屏", "Newline NCM3 系列（鸿合）", "云会议平板", 16, "16 阵列麦克风", "15 m", "厂商发布稿（媒体刊发）",
     "未列", "天籁 inside：300 多种噪声、回声消除", "自动框选全员（多人入会 / 离开自动调整）", "未公开", "NL1 TL"),
    ("中屏", "Newline TC65A（鸿合，腾讯会议认证）", "65 英寸会议平板", 8, "“8 通道线性麦克风阵列”", "12 m", "厂商发布稿（媒体刊发）",
     "未列", "天籁 inside：AI 降噪、回声消除", "未列", "未公开", "NL2"),
    ("中屏", "鸿合 HD-75CE / HD-86CE", "75/86 英寸会议平板", 4, "内置 4 系列麦克风（检索摘要）", "12 m", "参数库（检索摘要）",
     "未列", "未列", "未列", "未公开", "HH"),
    ("中屏", "联想 thinkplus T86pro", "86 英寸会议平板", 12, "12 阵列智能降噪麦克风", "8 m", "厂商发布稿（媒体刊发）",
     "未列", "屏蔽讨论杂音、白噪音", "发言人画面居中放大", "未公开", "LN1"),
    ("中屏", "联想 thinkplus P65+", "65 英寸会议平板", 8, "8 阵列智能降噪麦克风", "未公开", "—",
     "未列", "智能降噪", "未列（可插拔 4K 120° 摄像头）", "未公开", "LN2"),
    ("中屏", "皓丽 M6A Pro", "会议平板", 8, "8 Mic Array（官网规格）", "12 m", "同系列 M8A / M6APro V2 官网",
     "AI 声源定位", "未列", "声源定位 + 发言人追踪 + 人脸识别", "未公开", "HR"),
    ("中屏", "海康威视 WonderHub 会议平板", "会议平板", 8, "全指向 8 阵列排布", "8 m", "官网规格",
     "未列", "回声消除、智能降噪", "未列（V7 尊享款内置 800 万像素摄像头）", "未公开", "HK"),
    ("中屏", "科达 协作式会议屏（2020）", "会议屏", None, "波束阵列麦克风，180°", "8 m", "发布会（媒体报道）",
     "未列", "未列", "自动取景、发言人跟踪", "未公开", "KD"),
    ("中屏", "小鱼易连 智能会议平板", "会议平板", None, "未写麦数", "未公开", "—",
     "“4K 超高清摄像头，满足人脸识别、智能取景、声源定位”", "未列", "自动切换发言人特写", "“内置专用编解码芯片”", "XY"),
    ("中屏", "华为 IdeaHub Board 3 Pro", "会议平板（65 / 75 / 86 英寸）", 6, "内置 6 个麦克风，48 kHz / 24 bit，拾音角度 180°（产品概述）", "10 m", "产品概述（官方文档）",
     "官网：发言人语音追踪（检索摘要）", "AEC、ANS、AGC、混响抑制；可按落地 / 挂墙 / 嵌墙选择配置项", "无内置摄像头，外接摄像机（32 个预置位）；官网写发言人语音追踪", "未公开", "HB3P HB3"),
    ("中屏", "MAXHUB 新一代专业视讯终端（2026-10）", "会议平板", 16, "16 阵列天籁阵列麦克风", "未公开", "—",
     "未列", "双向 AI 降噪、本地声音处理（玻璃墙混响、远近音量）", "四摄三焦段 + 多模态 AI 运镜：发言人追踪、多人画面、移动发言", "未公开", "MX5 TL"),
    ("中屏", "中兴 AI 智会屏 TCS510 PRO", "会议一体机（尺寸未写）", 16, "16 mic 阵列", "16 m", "厂商发布稿（媒体刊发）",
     "未列", "天籁 inside 多模态降噪：300 多类突发噪声", "四摄（1 全景 + 3 长焦）+ 人脸、声纹、唇部、动作多模态识别追踪发言人", "未公开", "ZX TL"),
    ("中屏", "Barco ClickShare X-Display 65", "65 英寸一体机", 16, "16 个波束成形 MEMS 麦克风，拾音 180°", "12 m", "厂商规格书",
     "未列", "AI 音幕 30° / 60° / 90° / 180° 四档；300 多类噪声抑制、AEC、去混响", "发言人取景（全景 + 发言人画面）、群组取景（未写依据）", "写“硬件加速音频处理”，芯片未公开", "BC"),
    ("中屏", "TCL 会议平板（2026 秋季新品）", "会议平板", 8, "8 阵列波束成形麦克风（V66N 官网）", "8 m", "官网（V66N）", "未列", "AI 降噪、混响抑制、回声消除", "未列（V66N 105° 无畸变镜头）", "未公开", "TV TC TL"),
    ("中屏", "TCL 会议电视（2026 秋季新品）", "会议电视（尺寸未写）", 4, "4 阵列 AI 降噪麦克风", "8 m", "厂商发布稿（媒体刊发）", "未列", "AI 降噪", "未列", "未公开", "TC"),
    ("中屏", "JAV H289", "65/75/86/100 英寸会议平板", 12, "12 阵列麦克风（检索摘要）", "未公开", "—", "未列", "未列", "未列", "未公开", "JV"),
    ("中屏", "Neat Board 50", "50 英寸一体机", 5, "5 麦端射阵列 + 5 个传感麦克风", "未公开", "—", "未列", "未列", "未列", "未公开", "N3"),
    ("中屏", "Microsoft Surface Hub 3（85\"）", "85 英寸一体机", 8, "1 个全频 8 元 MEMS 阵列（形状未公开）", "3.5 m", "Teams 认证距离（第三方口径）",
     "未列", "未列", "无内置跟踪摄像头", "未公开", "S1 S2"),
    # ---- 视频条
    ("中屏", "Microsoft Surface Hub 3（50\"）", "50 英寸一体机", 16, "2 个全频 8 元 MEMS 阵列（2 × 8）", "2.3 m", "Teams 认证距离（第三方口径）",
     "未列", "未列", "无内置跟踪摄像头（选配 Smart Camera，水平 136°）", "未公开", "S1 S2"),
    ("中屏", "大华 98 英寸智慧会议平板", "98 英寸一体机", 16, "16 阵列麦克风（检索摘要）", "8–12 m", "仅见检索摘要",
     "声源定位、语音追踪", "未列", "自动取景、语音追踪（内置 AI 摄像头）", "未公开", "DH"),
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
     "未列", "AI 降噪；Audio Fence、混响抑制（官网对比表）", "发言人跟踪（列在摄像头功能下）；Video Fence", "未公开", "Y3 Y6"),
    ("视频条", "Yealink MeetingBar A50", "中大会议室视频条（三摄 5000 万像素）", 16, "16 MEMS 麦克风阵列", "10 m", "全双工拾音距离（官网）",
     "未列", "AI Audio 2.0：降噪、Audio Fence、混响抑制", "Speaker Tracking、IntelliFocus、Video Fence（未写依据）", "高通 8550（QCS8550）", "Y6"),
    ("视频条", "Yealink MeetingBar A25", "小会议室视频条（≤ 5 人）", 8, "8 MEMS 麦克风阵列", "5 m", "厂商宣称（官网对比表）",
     "未列", "AI Audio 2.0：降噪、Audio Fence、混响抑制", "Speaker Tracking、Video Fence（未写依据）", "未公开", "Y6"),
    ("视频条", "Yealink MeetingBar A10 / A20", "小会议室视频条", 8, "8 个 MEMS 阵列", "6 m", "厂商宣称", "未列", "未列", "未列", "未公开", "Y4"),
    ("视频条", "Neat Bar 2", "小会议室视频条", 5, "5 麦端射阵列 + 4 个声源跟踪麦克风", "未公开", "—", "4 个跟踪麦克风做声源跟踪（voice tracking）", "降噪", "声源跟踪辅助取景", "未公开", "N1"),
    ("视频条", "Neat Bar Pro", "大会议室视频条", 16, "16 麦阵列，多波束同时形成，“3D 波束成形”", "未公开", "—",
     "多波束覆盖房间不同区域", "原“最强波束胜出 + 迟滞”，后改多麦混音（NeatOS 26.1.0）", "未列", "未公开", "N2 N3"),
    ("视频条", "Jabra PanaCast 50", "中会议室视频条", 8, "8 麦波束成形阵列", "未公开", "—", "自动发言人检测", "未列", "Virtual Director", "未公开", "J1"),
    ("视频条", "Cisco Room Bar", "中小会议室视频条", 4, "4 元波束成形阵列 + 前向发言人跟踪麦（数量未写）（数据表）", "3 m", "内置阵列适用距离（≤ 5 人，数据表）",
     "speaker tracking：“uses audio triangulation to detect the active speaker”", "AI 降噪、去混响、AEC", "声音三角定位找发言人 + 摄像头取景", "未公开", "C1"),
    ("视频条", "Cisco Room Bar Pro", "大会议室视频条", 16, "16 元波束成形阵列（拾音 + 发言人跟踪）", "4 m", "内置阵列适用距离（数据表；跟踪最远 6 m）", "阵列支持发言人跟踪", "AI 降噪", "发言人跟踪（未写是否结合视觉）", "未公开", "C2"),
    ("视频条", "小米音视频会议扬声器", "“回音壁”式视频条（4K 摄像头 120°）", 6, "主机线阵 6 麦（摄像头旁小板上 6 颗 MEMS）+ 扩展麦环阵 3 麦", "5 m", "包装参数（拆解实拍；扩展麦 3 m）",
     "“6 阵列麦克风多角度定向拾音，搭配波束成形算法”", "AI 降噪，抑制混响", "未列", "语音前端国芯 GX8008（NPU + DSP）；主控高通 APQ8053", "XM1"),
    # ---- 360° 桌面 / 会议麦
    ("360°桌面", "Owl Labs Meeting Owl 3", "360° 桌面一体机", 8, "8 个全向波束成形麦克风", "5.5 m（半径）", "厂商宣称",
     "声源驱动 360° 摄像头", "未列", "切换发言人约 3 s 内（厂商称）", "Snapdragon（官网两页型号不一致）", "O1 MT"),
    ("视频条", "Insta360 Connect", "视频会议一体机（条形，宽 685 mm）", 14, "内置 14 颗全向麦克风", "10 m", "官网规格页",
     "声源定位", "未列", "声源定位 + 声纹 + 人脸 + 身体 + 唇动融合（检索摘要）；广角 110° + 云台长焦 40°", "未公开", "I1 I2"),
    ("360°桌面", "讯飞 智能全向麦克风 M2", "桌面全向麦", 4, "4 麦阵列，360°", "5 m", "新闻稿", "未列", "AEC、降噪、人声增益（内置 DSP）", "—", "内置 DSP", "X1 X6"),
    ("360°桌面", "讯飞 AI 麦克风投屏器 MC10 / AI 投影仪 AP10", "桌面麦 + 投屏 / 投影", None, "“高性能全向麦克风阵列”（麦数未给）", "10 m", "新闻稿（最远拾音）",
     "未列", "智能降噪；离线分角色转写", "—（无摄像头跟踪）", "未公开", "X5"),
    ("360°桌面", "思必驰 会议麦克风 M12", "桌面全向麦", 12, "12 单元全向阵列", "5 m（半径）", "媒体评测转述", "未列", "未列", "—", "未公开", "A2"),
    ("360°桌面", "MAXHUB 会议扬声器", "桌面全向麦", 6, "6 麦", "5 m", "厂商宣称（mentor 规划转引）", "未列", "未列", "—", "未公开", "MT"),
    ("360°桌面", "小米会议宝 mini", "桌面全向麦", 4, "4 阵列麦克风，360°", "10 m", "新闻稿（最大拾音距离）", "未列", "抑制环境噪声、回声消除", "—", "A35 四核处理器", "XM2"),
    # ---- 模组 / 芯片
    ("模组 / 芯片", "思必驰 AI 阵列模组", "可定制模组", 6, "2 / 4 / 6 麦可选（此处按 6 麦计）", "3–5 m", "招股书披露",
     "±5°（招股书）；mentor PPT 转述：线阵约 ±5°、六麦环形约 ±10°", "未列", "—（同公司 C40/C60 摄像头：语音定位 + 视觉锁定发言人）", "未公开", "A1 MT"),
    ("模组 / 芯片", "讯飞 C4203-N02C 双麦降噪芯片", "语音芯片方案", 2, "双麦", "5 m", "规格书（360° 远场拾音）",
     "声源定位 ±10°（可选功能）", "环境噪声抑制 > 20 dB；波束增强", "—", "讯飞语音芯片", "X2 X3"),
    ("模组 / 芯片", "讯飞 机器人麦克风阵列（前四后四 8 麦）", "机器人交互模组", 8, "前 4 后 4；同系列有线性 2 麦至环形 6 麦", "未公开", "—",
     "±10° 内定位准确率 90%（厂商资料）", "分级降噪", "—（另有多模态套件）", "未公开", "X4"),
    ("模组 / 芯片", "腾讯会议 天籁语音模组", "授权给会议硬件厂商", None, "未公开", "12 m", "新闻（2021）",
     "多讲话人实时追踪", "消除 200 余种会议噪声", "多人自动取景", "未公开", "T1"),
    ("模组 / 芯片", "XMOS XVF3800", "语音处理芯片", 4, "4 麦线阵（33 mm）或方阵（66 mm）", "未公开", "—",
     "1 个扫描波束 + 2 个跟踪波束；主机可读说话人方位", "AEC、降噪", "—", "专用语音芯片，约 400 mW（mentor PPT）", "MT"),
]

# ---------------------------------------------------------------- 屏幕档与麦克风摆放
# 屏幕档：小屏 ≤ 55 英寸，中屏 65–86 英寸，大屏 ≥ 98 英寸（含 LED、投影）；视频条与桌面设备不带屏，按面向的会议室写。
# 摆放：原文能看到的写原文；由渲染图、专利或形态推断的标【判断】；其余写“未公开”。
PLACE = {
    "华为 IdeaHub S2": ("中屏（65/75/86）", "前向阵列，拾音 180°；孔位未公开"),
    "华为 IdeaHub B2": ("中屏（65/86）", "前向阵列，拾音 180°；孔位未公开"),
    "华为 IdeaHub S1 / S1 Pro": ("中屏（65/86）", "前向阵列，拾音 180°；孔位未公开"),
    "华为 智能协同大屏": ("中屏（65/86）", "未公开"),
    "华为 CloudLink Board 65": ("中屏（65）", "未公开（12 + 1）"),
    "MAXHUB V7 标准款 / 经典款": ("中屏（多尺寸）", "未公开"),
    "MAXHUB V7 视讯款 / 视讯智真款": ("小屏–中屏（55–92）", "前向阵列，拾音 180°；孔位未公开"),
    "MAXHUB U4 / V6": ("中屏", "前向阵列，拾音 180°；孔位未公开"),
    "Yealink MeetingBoard": ("中屏（65/86）", "未公开"),
    "Yealink MeetingBoard Pro": ("中屏（65/75/86）", "未公开；官方图中云台摄像头装在屏幕顶部中央"),
    "华为 IdeaHub S3（2025）": ("中屏（65/75/86）", "前向阵列，拾音 180°；【判断】官方渲染图上边框中部有一排等间距小孔、在摄像头模组下方断开，疑为上边框线阵（孔数无法从渲染图确定）"),
    "Neat Board 50": ("小屏（50）", "5 麦端射阵列 + 5 个传感麦"),
    "Microsoft Surface Hub 3（85\"）": ("中屏（85）", "1 个 8 元 MEMS 阵列；形状、位置未公开"),
    "Cisco Board Pro（G1 / G2 / G3）": ("小屏–中屏（55/75）", "形状、位置未公开；speaker tracking 用阵列做声音三角定位"),
    "Neat Board Pro": ("中屏（65）", "5 麦端射阵列 + 5 个定位麦；位置未公开"),
    "DTEN D7X AI": ("小屏–中屏（55/75）", "未公开"),
    "Google Meet Series One Board 65": ("中屏（65）", "未公开"),
    "Sharp PN-CD701（已停产）": ("中屏（70）", "未公开"),
    "海信 AI 会议平板 XW5F / 京海系列": ("中屏【尺寸未写】", "未公开"),
    "海信 MR6C / MR6E": ("中屏【尺寸未写】", "“环形”（经销商推广文）；位置未公开"),
    "Newline NCM3 系列（鸿合）": ("中屏【尺寸未写】", "未公开"),
    "Newline TC65A（鸿合，腾讯会议认证）": ("中屏（65）", "“线性”阵列（原文写明 8 通道线性）；摄像头在顶部；麦位置未公开"),
    "鸿合 HD-75CE / HD-86CE": ("中屏（75/86）", "未公开"),
    "联想 thinkplus T86pro": ("中屏（86）", "未公开"),
    "联想 thinkplus P65+": ("中屏（65）", "未公开"),
    "皓丽 M6A Pro": ("中屏【尺寸未写】", "未公开"),
    "海康威视 WonderHub 会议平板": ("中屏【尺寸未写】", "未公开"),
    "科达 协作式会议屏（2020）": ("中屏【尺寸未写】", "未公开"),
    "小鱼易连 智能会议平板": ("中屏【尺寸未写】", "未公开"),
    "华为 IdeaHub Board 3 Pro": ("中屏（65/75/86）", "6 麦；前视图标注在上边框中部（两组各 3 孔，产品概述图 3-2）"),
    "MAXHUB 新一代专业视讯终端（2026-10）": ("中屏【尺寸未写】", "未公开"),
    "Microsoft Surface Hub 3（50\"）": ("小屏（50）", "2 个 8 元 MEMS 阵列；位置未公开"),
    "大华 98 英寸智慧会议平板": ("大屏（98）", "未公开"),
    "中兴 AI 智会屏 TCS510 PRO": ("中屏【尺寸未写】", "未公开"),
    "Barco ClickShare X-Display 65": ("中屏（65）", "前向阵列，拾音 180°；孔位未公开"),
    "TCL 会议平板（2026 秋季新品）": ("中屏【尺寸未写】", "未公开"),
    "TCL 会议电视（2026 秋季新品）": ("中屏【尺寸未写】", "未公开"),
    "JAV H289": ("中屏（65–86，另有 100）", "未公开"),
    "Logitech Rally Bar": ("视频条（配外接屏，中大会议室）", "6 麦，侧射（broadside）波束【判断：即沿机身横向排列的线阵】"),
    "Logitech Rally Bar Mini": ("视频条（配外接屏，中小会议室）", "6 麦，侧射波束（机身宽 719 mm）【判断：横向线阵】"),
    "Logitech Rally Bar Huddle": ("视频条（配外接屏，小会议室）", "6 麦，侧射波束【判断：横向线阵】"),
    "Logitech Rally Bar 2": ("视频条（配外接屏，中大会议室）", "横向线阵【判断：同系列】"),
    "Poly Studio X30": ("视频条（配外接屏，小会议室）", "4 MEMS；位置未公开"),
    "Poly Studio X52": ("视频条（配外接屏，中会议室）", "【判断，按专利】2 全向 + 2 二阶麦，二阶麦在机身两侧、向内斜 ±20°"),
    "Poly Studio X70": ("视频条（配外接屏，中大会议室）", "【判断，按专利】同 X52"),
    "Yealink MeetingBar A40": ("视频条（配外接屏，中小会议室）", "8 MEMS；【判断，按专利】均匀线阵"),
    "Yealink MeetingBar A50": ("视频条（配外接屏，中大会议室）", "16 MEMS；位置未公开"),
    "Yealink MeetingBar A25": ("视频条（配外接屏，小会议室）", "8 MEMS；位置未公开"),
    "Yealink MeetingBar A10 / A20": ("视频条（配外接屏，小会议室）", "8 MEMS；【判断，按专利】均匀线阵"),
    "Neat Bar 2": ("视频条（配外接屏，小会议室）", "5 麦端射阵列（斜置）+ 4 个声源跟踪麦"),
    "Neat Bar Pro": ("视频条（配外接屏，大会议室）", "16 麦，“3D 波束成形”；位置未公开"),
    "Jabra PanaCast 50": ("视频条（配外接屏，中会议室）", "8 麦；位置未公开"),
    "Cisco Room Bar": ("视频条（配外接屏，中小会议室）", "4 元波束成形阵列 + 前向跟踪麦；位置未公开"),
    "Cisco Room Bar Pro": ("视频条（配外接屏，大会议室）", "16 元；位置未公开"),
    "小米音视频会议扬声器": ("视频条（配外接屏，小会议室）", "线阵 6 麦（包装参数原文“线阵”）；拆解：6 颗 MEMS 在机身中部摄像头旁的小板上，孔径受小板限制（尺寸未写）"),
    "Owl Labs Meeting Owl 3": ("桌面（不带屏）", "环形 8 麦，360°"),
    "Insta360 Connect": ("视频条（配外接屏）", "14 个全向麦；机身宽 685 mm；位置未公开"),
    "讯飞 智能全向麦克风 M2": ("桌面（不带屏）", "4 麦，360°"),
    "讯飞 AI 麦克风投屏器 MC10 / AI 投影仪 AP10": ("桌面 / 投影", "全向阵列；麦数未公开"),
    "思必驰 会议麦克风 M12": ("桌面（不带屏）", "12 单元全向，360°"),
    "MAXHUB 会议扬声器": ("桌面（不带屏）", "6 麦，360°"),
    "小米会议宝 mini": ("桌面（不带屏）", "4 麦，360°"),
    "思必驰 AI 阵列模组": ("模组", "2 / 4 / 6 麦；mentor PPT 转述：线阵约 ±5°、六麦环形约 ±10°"),
    "讯飞 C4203-N02C 双麦降噪芯片": ("芯片", "双麦"),
    "讯飞 机器人麦克风阵列（前四后四 8 麦）": ("模组（机器人）", "前 4 后 4；同系列线性 2 麦至环形 6 麦"),
    "腾讯会议 天籁语音模组": ("模组（授权给会议平板厂商）", "未公开"),
    "XMOS XVF3800": ("芯片", "4 麦线阵（33 mm）或方阵（66 mm）"),
}

CAT_COLOR = {"中屏": "#134074", "视频条": "#2E86AB", "360°桌面": "#F18F01", "模组 / 芯片": "#8E8E8E"}

# ---------------------------------------------------------------- 痛点
PAIN = [
    ("1 拾音距离口径不统一，宣称值不可横比",
     "华为 S2 写 12 m，脚注为实验室理论值；Yealink A40 同一页写拾音 6 m、高质量 4 m、全双工 3 m；Surface Hub 3（85\"，8 麦）Teams 认证只到 3.5 m；Microsoft 建议每位参会者 2.3 m 内有一支麦克风。",
     "部分厂商分“拾音 / 高质量 / 全双工”三档报；Teams 认证给出第三方口径。",
     "对标时只用同口径数字；我们的指标写成“距离 d、RT60、SNR 下的定位误差”。我们仿真会议室发言人距离中位 2.7 m（5–95%：1.6–6.0 m）。",
     "H2 Y3 S2 S3"),
    ("2 区域外人声：走廊、隔壁、玻璃墙外、旁人交谈",
     "Poly 把 Acoustic Fence 写成屏蔽“outside noise and side conversations”；华为 S2、MAXHUB V7 经典款列“智能音幕”，华为 S3 为“智能音幕 2.0，可调圆形音幕范围”（新闻稿摘要）；Yealink 有 Audio Fence / Video Fence；Cisco 排障文档建议设“会议区域”避免跟踪到房间外的人。",
     "Poly：比较主麦与“围栏麦”信号判断声音在围栏内外，另有单阵列 Beam Shaping 版本（2015 公告摘要）；Yealink（Q-SYS 集成）：设定拾音方向范围、按角度排除噪声源；Cisco：限定跟踪区域。",
     "单阵列定位只能可靠给方位，距离难估：输出“方位 + 置信度 + 是否在设定扇区内”，扇区外不转摄像头；区域判断与视觉（画面内是否有人）结合。【待确认】华为智能音幕的原理未公开。",
     "P1 P4 H1 H4 M1 Y2 Y5 Y6 C3"),
    ("3 墙面 / 桌面反射导致跟踪错人、切换慢",
     "Cisco 排障文档：玻璃墙、混凝土地面等会造成问题；AVIXA 文章：天花、桌面、玻璃反射使麦克风“以为有多个说话人”，导致跟错人和切换慢。",
     "Cisco：设会议区域、改用外置麦跟踪、重新校准；诊断模式显示检测到的人脸是否在说话。AVIXA：吸音挡板、桌垫、窗帘。",
     "测试条件必须包含强反射墙（前墙为屏幕、侧墙玻璃）；方位结果与人脸位置交叉校验，不一致时降置信度、不转向。",
     "C3 AV"),
    ("4 多人交替 / 重叠发言时切换不及时或不稳定",
     "Neat 官方文章：大房间用“最强波束胜出”时，重叠讲话会让一个人清楚、另一个人模糊，局部噪声会“抢焦点”；为防抖引入的切换延迟让交流不自然。华为 VPT300 切到特写 3–5 / 5–8（默认）/ 10–20 s；Logitech RightSight 2 对新发言人反应 2–4 / 4–5（默认）/ 5–7 s，官方说明有意设门限“避免镜头快速移动”；Owl 3 厂商称约 3 s 内。",
     "Neat：从迟滞选麦改为多波束混音（NeatOS 26.1.0）。",
     "转向逻辑在“保持（防抖）”与“快速切换”之间取舍，需给出切换时延指标；我们已有两人相隔近、唤醒锁定的仿真，可沿用为测试项。",
     "N2 HV L5 O1 MT"),
    ("5 定位精度几乎不公开：只有思必驰 ±5°、讯飞 ±10°",
     "本表约 40 款产品中，只有两家公开角度：思必驰 ±5°（AI 阵列模组，招股书；mentor PPT 转述其六麦环形约 ±10°）；讯飞双麦芯片规格书写“声源定位精度 ±10°”，讯飞机器人资料写前四后四麦阵“±10° 内定位准确率 90%”。mentor 记得的“约 10°”可能出自讯飞【判断】。另外，思必驰会议拾音写“方向检测率 >98%”，萤石写公司级“高精度声源定位识别率 86.0%”（见《竞品规格调研_萤石与思必驰.xlsx》），均未给角度阈值与测试条件。",
     "厂商多只公布麦数与拾音距离。",
     "精度要自己测；统一用 MAE 与 Acc@10°（或 @5°），写明距离、混响、噪声与是否有远端回放。",
     "A1 X2 X3 X4 MT"),
    ("6 声音只给方向，最终取景靠视觉融合",
     "Insta360 Connect：声源定位 + 声纹 + 人脸 + 身体 + 唇动；MAXHUB：多模态发言人追踪；Logitech RightSight 2：“计算机视觉 + 声音方向”定发言人；思必驰 C40/C60：语音定位 + 视觉锁定；Cisco 诊断显示人脸是否在说话。",
     "声学给大致方位，视觉精确取景。",
     "我们的交付是“方位 + 置信度”给摄像头 / 视觉模块；视觉由视觉同事负责，接口（角度坐标系、更新率、置信度含义）需对齐。",
     "I1 M1 L5 A1 C3"),
    ("7 远端回放与全双工：设备自己的扬声器干扰定位",
     "Yealink A40：拾音 6 m，但全双工只到 3 m；MeetingBoard / Pro 以全双工距离报 8 m / 12 m；Rally Bar 2 写 AEC + 残余回声抑制。",
     "各家都把 AEC 与残余回声抑制列为标配。",
     "定位应在 AEC 之后做，或远端说话期间降低置信度 / 冻结方位；测试中加入“远端讲话 + 本地讲话”双讲条件。",
     "Y1 Y2 Y3 L4"),
    ("8 麦克风数量：视频条 4–8 麦为主，中屏 4–24 麦、中位 8 麦",
     "Poly X30 / X52 / X70 均为 4 麦；Logitech Rally 全系 6 麦（Mini / Huddle / Bar / Bar 2）；Yealink A 系列 8 麦；中屏 35 款中 33 款公开麦数，8 麦最多（11 款），其次 16 麦（7 款）；Neat Board 50 / Board Pro 为 5 麦端射 + 5 定位麦，Sharp PN-CD701、鸿合 HD-75CE 为 4 麦。华为 IdeaHub 三代：S1 12 麦（8 m）→ S2 6 麦（12 m）→ S3 24 麦（15 m）。",
     "麦数与宣称距离不成正比（见麦数–距离散点图）。",
     "与 mentor 12-08 结论一致：先做 6 麦，再看 4 麦；麦数之外，孔径、孔位与算法同样决定效果。",
     "H1 H3 L1 L2 L3 L4 P1 P2 P3 Y3"),
]

# ---------------------------------------------------------------- 孔位 / 孔径 / 算法（专利原文）
# 专利实施例不等于量产产品；“对应产品”一列为判断。
GEO = [
    ("视源股份（MAXHUB 母公司）", "WO2023066213A1（优先权 2021-10-21）", "会议大屏、智能黑板",
     "8 麦非均匀线阵：中心一对 d0 = 30 mm（原文：阵列常与摄像头模组一起用，d0 按实际尺寸预留），向两侧依次 d1 = 25、d2 = 35、d3 = 90 mm，越往外越疏",
     "总孔径 30 + 2 ×（25 + 35 + 90）= 330 mm（按原文间距计算；原文另写首尾“3300mm”，与间距之和及原文 500 Hz 设计频段不符，应为 330 mm【判断】）",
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
    ("麦克风在机身上的位置与间距（孔径）", "量产产品均未公开；视源、Poly 专利给出实施例数值（见“孔位与算法（专利）”表）；华为 S3 官方渲染图上边框可见一排等间距小孔、在摄像头下方断开（判断：疑为上边框线阵）；FCC 内部照片（Poly X30：M72-P018；Yealink A20 / A30：T2C-A20 / T2C-A30）在浏览器中可看，云端访问被拦截", "决定 4 / 6 麦摆放方案"),
    ("定位精度与测试条件", "只有思必驰 ±5°、讯飞 ±10°（芯片规格书）公开角度，均未给测试条件；需实测或向供应商索取", "定指标"),
    ("切换时延", "华为 VPT300 三档 3–20 s、Logitech 三档 2–7 s、Owl 3 约 3 s；其余未公开（已用于价值层第 7.5 节定指标）", "定转向逻辑指标"),
    ("智能音幕 / 声学围栏的效果", "原理只有 Poly 公开（2015 技术公告：多麦版比较围栏麦与主麦处声音强弱；单阵列 3 麦版比较波束方向麦与另两麦能量，波束 ±10° 至 ±60°）；Barco 单阵列 30° / 60° / 90° / 180° 四档；华为、MAXHUB 未公开。各家区外人声压多少 dB、区内误伤多少均未公开", "区域外人声屏蔽方案；需实测"),
    ("定位与波束在哪块芯片上运行、占多少算力", "厂商均未公开。拆解可见 1 例：小米音视频会议扬声器（6 麦线阵）用独立语音前端芯片国芯 GX8008（NPU + DSP + 多通道 ADC），主控高通 APQ8053 管视频（拆解，C）；Yealink 只给整机 AI 算力 13.2 TFLOPS；占用多少算力仍无公开数据", "端侧资源预算"),
    ("国内会议平板的阵列规格", "12-15 放行后核对官网：皓丽 M6APro EDLA、海康会议平板、TCL V66N 均为 8 麦（官网原文），Sharp PN-CD701 取得官方规格表（4 麦）；中兴、科达官网未写会议屏麦数；大华、海信、鸿合仍未取得官方规格。12-14 两轮补查：官网（希沃、鸿合、皓丽、海康、大华、宇视、中兴、科达、海信、联想）与太平洋电脑网参数库拒绝云端访问，改用媒体刊发的厂商稿、拆解与检索摘要补入。第二轮补到：中兴 TCS510 PRO 16 麦 16 m、TCL 会议平板 8 麦 / 会议电视 4 麦 8 m、JAV H289 12 麦（检索摘要）、小米音视频会议扬声器线阵 6 麦 5 m（拆解）、小米会议宝 mini 4 麦 10 m、Barco X-Display 65 16 麦 12 m（规格书）。核实后不属于对标的：希沃是视源的教育品牌，会议平板用 MAXHUB 品牌（教学款 X 系列官网写“8 阵列等间距 MIC、8 米”）；创维 MT 系列、TCL V50E 为无摄像头入门款（新浪 2026-08 横评）；宇视只查到 Unear A30 全向麦（4 麦 5 m，非会议平板）。仍查不到麦数：康佳、长虹、大华 65–86 英寸、AOC T33Z；讯飞会议产品以转写为主（M2 4 麦 5 m；MC10 / AP10 10 m）", "补全国内对标；需在浏览器或向厂商索取规格书"),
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


def screen_summary():
    groups = [("小屏（≤ 55 英寸一体机）", lambda p: PLACE[p[1]][0].startswith("小屏（")),
              ("中屏（65–86 英寸一体机）", lambda p: PLACE[p[1]][0].startswith("中屏") or PLACE[p[1]][0].startswith("小屏–中屏")),
              ("大屏（≥ 98 英寸）", lambda p: PLACE[p[1]][0].startswith("大屏")),
              ("视频条（配外接屏）", lambda p: p[0] == "视频条"),
              ("桌面全向（不带屏）", lambda p: p[0] == "360°桌面")]
    layout = {"小屏（≤ 55 英寸一体机）": "Neat Board 50：5 麦端射 + 5 传感麦；Surface Hub 3 50\"：2 个 8 元阵列；MAXHUB 16 麦款也有 55 英寸（计入中屏）",
              "中屏（65–86 英寸一体机）": "前向阵列、拾音 180°（华为 / MAXHUB 原文）；孔位均未公开；视源专利：8 麦非均匀线阵、摄像头夹在中心一对之间；华为 S3 渲染图：上边框一排孔【判断】",
              "大屏（≥ 98 英寸）": "未公开（大华仅见检索摘要）",
              "视频条（配外接屏）": "横向线阵（Logitech 侧射波束原文；Yealink 专利均匀线阵）；Poly 2 全向 + 2 斜置二阶麦；Neat 端射 5 麦 + 跟踪麦",
              "桌面全向（不带屏）": "环形 / 全向，360°"}
    out = []
    for name, f in groups:
        ps = [p for p in P if f(p)]
        mics = sorted(p[3] for p in ps if p[3] is not None)
        ds = [p[5] for p in ps if p[5][0].isdigit()]
        mic_txt = ("—" if not mics else "、".join(map(str, mics)) if len(mics) <= 2
                   else f"{mics[0]}–{mics[-1]}（中位 {statistics.median(mics):g}）")
        out.append((name, len(ps), mic_txt, "、".join(ds) if ds else "—", layout[name],
                    "；".join(p[1] for p in ps) if ps else "本表未收录：公开资料里大屏会议产品多为 LED / 投影 + 外置吊顶或桌面麦【判断】"))
    return out


# 功能分类（只按"产品详表"原文归类，不做推断）：区域外人声 / 波束 / 跟人依据
F_FENCE = ["有（音幕 / 声学围栏）", "只有视频围栏", "未列"]
F_BEAM = ["写明自适应 / 多波束", "写了波束成形，未写是否自适应", "未写"]
F_TRACK = ["声音 + 视觉（原文写明）", "只写人形 / 人脸检测", "写了发言人跟踪，未写依据", "声音驱动 360° 摄像头", "无跟踪 / 未列"]
FEAT = {
    "华为 IdeaHub S2": (0, 2, 0), "华为 IdeaHub B2": (2, 2, 4), "华为 IdeaHub S1 / S1 Pro": (2, 2, 2),
    "华为 智能协同大屏": (2, 2, 4), "华为 CloudLink Board 65": (2, 2, 4),
    "MAXHUB V7 标准款 / 经典款": (0, 2, 2), "MAXHUB V7 视讯款 / 视讯智真款": (0, 2, 0), "MAXHUB U4 / V6": (2, 2, 4),
    "Yealink MeetingBoard": (2, 1, 2), "Yealink MeetingBoard Pro": (0, 2, 2), "华为 IdeaHub S3（2025）": (0, 2, 2),
    "Neat Board 50": (2, 2, 4), "Microsoft Surface Hub 3（85\"）": (2, 2, 4),
    "Cisco Board Pro（G1 / G2 / G3）": (1, 1, 0), "Neat Board Pro": (2, 2, 0), "DTEN D7X AI": (1, 1, 2),
    "Google Meet Series One Board 65": (2, 2, 4), "Sharp PN-CD701（已停产）": (2, 0, 4),
    "海信 AI 会议平板 XW5F / 京海系列": (2, 2, 4), "海信 MR6C / MR6E": (2, 2, 0), "Newline NCM3 系列（鸿合）": (2, 2, 1),
    "Newline TC65A（鸿合，腾讯会议认证）": (2, 2, 4), "鸿合 HD-75CE / HD-86CE": (2, 2, 4), "联想 thinkplus T86pro": (2, 2, 2),
    "联想 thinkplus P65+": (2, 2, 4), "皓丽 M6A Pro": (2, 2, 0), "海康威视 WonderHub 会议平板": (2, 2, 4),
    "科达 协作式会议屏（2020）": (2, 1, 2), "小鱼易连 智能会议平板": (2, 2, 0), "华为 IdeaHub Board 3 Pro": (2, 2, 2),
    "MAXHUB 新一代专业视讯终端（2026-10）": (2, 2, 0),
    "Microsoft Surface Hub 3（50\"）": (2, 2, 4), "大华 98 英寸智慧会议平板": (2, 2, 0),
    "中兴 AI 智会屏 TCS510 PRO": (2, 2, 0), "Barco ClickShare X-Display 65": (0, 1, 2), "TCL 会议平板（2026 秋季新品）": (2, 2, 4),
    "TCL 会议电视（2026 秋季新品）": (2, 2, 4), "JAV H289": (2, 2, 4), "小米音视频会议扬声器": (2, 1, 4),
    "Logitech Rally Bar": (2, 0, 1), "Logitech Rally Bar Mini": (2, 0, 1), "Logitech Rally Bar Huddle": (2, 0, 4),
    "Logitech Rally Bar 2": (2, 0, 0), "Poly Studio X30": (2, 2, 2), "Poly Studio X52": (0, 2, 2), "Poly Studio X70": (0, 2, 2),
    "Yealink MeetingBar A40": (0, 2, 2), "Yealink MeetingBar A50": (0, 2, 2), "Yealink MeetingBar A25": (0, 2, 2), "Yealink MeetingBar A10 / A20": (2, 2, 4), "Neat Bar 2": (2, 2, 0),
    "Neat Bar Pro": (2, 0, 4), "Jabra PanaCast 50": (2, 1, 2), "Cisco Room Bar": (2, 1, 0), "Cisco Room Bar Pro": (2, 1, 2),
    "Owl Labs Meeting Owl 3": (2, 1, 3), "Insta360 Connect": (2, 2, 0), "讯飞 智能全向麦克风 M2": (2, 2, 4),
    "讯飞 AI 麦克风投屏器 MC10 / AI 投影仪 AP10": (2, 2, 4), "思必驰 会议麦克风 M12": (2, 2, 4), "MAXHUB 会议扬声器": (2, 2, 4), "小米会议宝 mini": (2, 2, 4),
}


def feature_summary():
    prods = [p for p in P if p[0] != "模组 / 芯片"]
    assert set(FEAT) == {p[1] for p in prods}, set(FEAT) ^ {p[1] for p in prods}
    out = []
    for k, (title, cats) in enumerate([("区域外人声抑制（走廊 / 隔壁 / 旁人）", F_FENCE),
                                       ("波束：固定还是自适应", F_BEAM), ("跟人靠什么", F_TRACK)]):
        for ci, c in enumerate(cats):
            names = [p[1] for p in prods if FEAT[p[1]][k] == ci]
            out.append((title, c, len(names), "；".join(names)))
    return out


def build_xlsx():
    wb = Workbook()
    ws = wb.active
    ws.title = "产品详表"
    hdr = ["类别", "产品", "形态 / 屏幕", "屏幕档", "麦克风数量", "麦克风形态（原文）", "阵列形态 / 安装位置", "宣称拾音距离", "距离口径",
           "定位相关", "区域外人声 / 降噪", "跟人方式", "算力 / 芯片", "来源编号"]
    rows = [(c, n, f, PLACE[n][0], (m if m is not None else "未公开"), mf, PLACE[n][1], d, dk, loc, ns, tr, hw, s)
            for (c, n, f, m, mf, d, dk, loc, ns, tr, hw, s) in P]
    write_sheet(ws, hdr, rows, [9, 24, 18, 16, 8, 30, 34, 12, 22, 24, 30, 28, 18, 10])

    ws2 = wb.create_sheet("痛点与对应")
    write_sheet(ws2, ["痛点", "公开证据（事实）", "厂商做法（事实）", "对我们的含义（判断）", "来源编号"], PAIN, [26, 60, 44, 52, 16])

    wsg = wb.create_sheet("孔位与算法（专利）")
    write_sheet(wsg, ["申请人", "专利号", "用途", "麦克风布置（原文）", "孔径", "处理流程（原文）", "与产品的对应（判断）", "来源编号"],
                GEO, [16, 22, 16, 48, 22, 60, 36, 8])

    wss = wb.create_sheet("按屏幕档汇总")
    write_sheet(wss, ["屏幕档 / 形态", "产品数", "麦克风数量（个）", "宣称拾音距离", "常见摆放（公开资料）", "包含产品"], screen_summary(), [22, 8, 18, 20, 44, 70])

    wsf = wb.create_sheet("功能汇总")
    write_sheet(wsf, ["功能", "公开资料写法（分类）", "产品数", "包含产品"], feature_summary(), [30, 30, 8, 90])

    ws3 = wb.create_sheet("公开资料查不到")
    write_sheet(ws3, ["缺口", "现状 / 获取途径", "用途"], GAPS, [32, 60, 24])

    ws4 = wb.create_sheet("来源")
    write_sheet(ws4, ["编号", "证据等级", "来源", "链接"], [(k, v[0], v[1], v[2]) for k, v in SRC.items()], [7, 9, 70, 90])
    ws4.append([])
    ws4.append(["", "", "证据等级：A 官方技术文档 / 监管披露；B 官方产品页、数据表、新闻稿；C 媒体、经销商、评测、二手整理。信息截至 2026-12-09。", ""])
    ws4.cell(ws4.max_row, 3).font = Font(name=FONT, size=9, italic=True)
    for w in (ws, ws2, wsg, wss, ws3, ws4):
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
            .replace("（85\"）", " 85\"").replace("（50\"）", " 50\"").replace("智慧会议平板", "会议平板").replace(" / 经典款", "/经典").replace(" / 视讯智真款", "/智真"))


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
    ax.set_xlim(0, 26)
    ax.spines[["top", "right"]].set_visible(False)
    handles = [plt.Rectangle((0, 0), 1, 1, color=CAT_COLOR[c]) for c in order]
    ax.legend(handles, ["带屏一体机（50–98 英寸）", "视频条", "360°桌面"], loc="lower right", frameon=False)
    ax.set_title("会议产品麦克风数量：视频条 4–8 麦为主，带屏一体机 4–24 麦、差异大", fontsize=12, fontweight="bold")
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
              "Yealink MeetingBar A40": (8, 6), "Insta360 Connect": (14, 10), "华为 IdeaHub S3（2025）": (24, 15)}
    offs = {"Poly Studio X70": (-7, 3, "right"), "Poly Studio X30": (-4, -12, "left"),
            "华为 IdeaHub S3（2025）": (-5, 6, "right")}
    for n, (x, yv) in labels.items():
        nm = short(n).replace("华为 ", "").replace(" / S1 Pro", "").replace(" 视讯款/智真", " 16麦")
        dx, dy, ha = offs.get(n, (5, 4, "left"))
        ax.annotate(nm, (x, yv), xytext=(dx, dy), textcoords="offset points", fontsize=8, ha=ha)
    ax.set_xlabel("麦克风数量（个）")
    ax.set_ylabel("宣称拾音距离（m）")
    ax.set_xlim(1, 26)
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


def build_layout_fig():
    """四种公开可查的麦克风摆放：专利实施例按原文尺寸画，其余为示意。"""
    import numpy as np
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle, Circle, FancyBboxPatch
    set_font()
    MIC, CAM, BODY = "#C0392B", "#134074", "#D9E2EC"
    fig, axs = plt.subplots(2, 2, figsize=(12, 7.2))

    # 1 中屏上边框：视源专利 8 麦非均匀线阵（mm）
    ax = axs[0, 0]
    xs = [-165, -75, -40, -15, 15, 40, 75, 165]
    ax.add_patch(Rectangle((-200, -12), 400, 24, color=BODY, zorder=1))
    ax.add_patch(Rectangle((-6, -8), 12, 16, color=CAM, zorder=2))
    ax.text(0, -22, "摄像头", ha="center", va="top", fontsize=9, color=CAM)
    ax.scatter(xs, [0] * 8, s=36, color=MIC, zorder=3)
    for a, b, t in [(-15, 15, "30"), (15, 40, "25"), (40, 75, "35"), (75, 165, "90")]:
        ax.annotate("", (a, 22), (b, 22), arrowprops=dict(arrowstyle="<->", lw=0.8))
        ax.text((a + b) / 2, 26, t, ha="center", va="bottom", fontsize=9)
    ax.annotate("", (-165, -40), (165, -40), arrowprops=dict(arrowstyle="<->", lw=0.8))
    ax.text(0, -44, "总孔径 330 mm（左右对称，越往外越疏）", ha="center", va="top", fontsize=9)
    ax.set_xlim(-210, 210); ax.set_ylim(-70, 50)
    ax.set_title("中屏上边框：8 麦非均匀线阵，摄像头夹在中心一对之间\n视源专利 WO2023066213A1，尺寸按原文（mm）",
                 fontsize=10.5, fontweight="bold")

    # 2 视频条：Poly 专利 2 全向 + 2 二阶麦（示意，角度按原文）
    ax = axs[0, 1]
    ax.add_patch(FancyBboxPatch((-100, -8), 200, 16, boxstyle="round,pad=2", color=BODY, zorder=1))
    ax.add_patch(Rectangle((-8, -6), 16, 12, color=CAM, zorder=2))
    ax.scatter([-25, 25], [0, 0], s=60, color=MIC, zorder=3)
    for x0, sgn in [(-88, 1), (88, -1)]:
        ax.scatter([x0], [0], s=110, marker="s", color="#7B2D26", zorder=3)
        ang = np.deg2rad(90 - sgn * 20)
        ax.annotate("", (x0 + 40 * np.cos(ang), 40 * np.sin(ang)), (x0, 4),
                    arrowprops=dict(arrowstyle="->", lw=1.2, color="#7B2D26"))
        ax.text(x0 + sgn * 18, 20, "向内 20°", ha="left" if sgn > 0 else "right", fontsize=9, color="#7B2D26")
    ax.text(0, -18, "● 全向 MEMS（> 4 kHz）     ■ 二阶指向麦（< 4 kHz，装在约 38 mm 挡板上）",
            ha="center", va="top", fontsize=9)
    ax.text(0, -34, "4 麦靠指向性麦克风拉远拾音（X52 6.09 m / X70 7.62 m）", ha="center", va="top", fontsize=9)
    ax.set_xlim(-115, 115); ax.set_ylim(-48, 50)
    ax.set_title("视频条（Poly）：2 全向 + 2 二阶指向麦，两端向内斜 ±20°\nPoly 专利 US20210112334A1，位置为示意",
                 fontsize=10.5, fontweight="bold")

    # 3 视频条横向均匀线阵（Yealink 专利；Logitech 侧射波束【判断】）
    ax = axs[1, 0]
    ax.add_patch(FancyBboxPatch((-100, -8), 200, 16, boxstyle="round,pad=2", color=BODY, zorder=1))
    ax.add_patch(Rectangle((-8, -6), 16, 12, color=CAM, zorder=2))
    mx = [-75, -50, -25, 25, 50, 75]
    ax.scatter(mx, [0] * 6, s=60, color=MIC, zorder=3)
    for th in [50, 70, 90, 110, 130]:
        r = np.deg2rad(th)
        ax.annotate("", (60 * np.cos(r), 8 + 30 * np.sin(r)), (0, 10),
                    arrowprops=dict(arrowstyle="->", lw=0.8, color="#2E86AB"))
    ax.text(0, -18, "6 麦（Logitech Rally 全系）/ 8 麦（Yealink A 系列），间距未公开", ha="center", va="top", fontsize=9)
    ax.text(0, -34, "Logitech：5 个自适应侧射波束朝前；Yealink 专利：均匀线阵逐对 GCC-PHAT", ha="center", va="top", fontsize=9)
    ax.set_xlim(-115, 115); ax.set_ylim(-48, 50)
    ax.set_title("视频条：横向线阵，波束朝前方扇区\n均匀线阵见 Yealink 专利 CN112363112A；Logitech 为【判断】，位置为示意",
                 fontsize=10.5, fontweight="bold")

    # 4 桌面环形（俯视，示意）
    ax = axs[1, 1]
    ax.add_patch(Circle((0, 0), 40, color=BODY, zorder=1))
    ang = np.deg2rad(np.arange(8) * 45 + 22.5)
    ax.scatter(30 * np.cos(ang), 30 * np.sin(ang), s=60, color=MIC, zorder=3)
    ax.add_patch(Circle((0, 0), 9, color=CAM, zorder=2))
    ax.text(0, -50, "Owl 3 环形 8 麦、思必驰 M12 12 单元、讯飞 M2 4 麦：360° 覆盖", ha="center", va="top", fontsize=9)
    ax.text(0, -64, "放会议桌中央，离每人都近；不挂屏幕，不能直接复用到中屏", ha="center", va="top", fontsize=9)
    ax.set_xlim(-115, 115); ax.set_ylim(-78, 50)
    ax.set_title("桌面全向：环形阵列放桌子中间（俯视）\n位置为示意", fontsize=10.5, fontweight="bold")

    for a in axs.flat:
        a.set_aspect("equal"); a.axis("off")
    fig.suptitle("竞品麦克风怎么摆：能看出摆法的中屏与视频条多为横向线阵 + 摄像头居中；环形主要见于桌面设备",
                 fontsize=13, fontweight="bold")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG_DIR, "fig_meeting_mic_layouts.png"), dpi=200)
    plt.close(fig)
    print("layout fig saved")


def build_feature_fig():
    set_font()
    import matplotlib.pyplot as plt
    summ = feature_summary()
    groups = [("区域外人声抑制", F_FENCE, ["#2A9D8F", "#8AC6BE", "#CCCCCC"]),
              ("波束：固定还是自适应", F_BEAM, ["#2A9D8F", "#8AC6BE", "#CCCCCC"]),
              ("跟人靠什么", F_TRACK, ["#2A9D8F", "#E9C46A", "#8AC6BE", "#F18F01", "#CCCCCC"])]
    fig, axs = plt.subplots(3, 1, figsize=(9, 6.6), gridspec_kw={"height_ratios": [3, 3, 5]})
    n = len([p for p in P if p[0] != "模组 / 芯片"])
    for ax, (t, cats, cols) in zip(axs, groups):
        cnt = [r[2] for r in summ if r[1] in cats and r[0].startswith(t[:4])]
        y = list(range(len(cats)))[::-1]
        ax.barh(y, cnt, color=cols, height=0.65)
        for yi, c in zip(y, cnt):
            ax.text(c + 0.3, yi, str(c), va="center", fontsize=9)
        ax.set_yticks(y)
        ax.set_yticklabels(cats, fontsize=9)
        ax.set_xlim(0, n)
        ax.set_title(t, fontsize=10.5, loc="left", fontweight="bold")
        ax.spines[["top", "right"]].set_visible(False)
    axs[-1].set_xlabel(f"产品数（共 {n} 款会议产品，按公开资料原文归类）")
    fig.suptitle("只有 6 款写了区域外人声抑制、6 款写明自适应 / 多波束；跟人多为“声音 + 视觉”或未写依据",
                 fontsize=12, fontweight="bold")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG_DIR, "fig_meeting_features.png"), dpi=200)
    plt.close(fig)
    print("feature fig saved")


if __name__ == "__main__":
    build_xlsx()
    build_figs()
    build_layout_fig()
    build_feature_fig()
