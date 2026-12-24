# 声源定位小网络：模型、方法、数据、来源

2026-12-24

| 项目 | 模型 | 方法 | 数据 | 来源 |
|---|---|---|---|---|
| 会议中屏（6 麦线阵，17.5 cm） | 两人版 CRNN（0.29 / 1.10 / 2.16 M） | 各麦相位差 + 能量 → 卷积 + 双向 GRU → 输出新发言人和上一位的方位 | 仿真会议室 6 万个样本（pyroomacoustics）；人声 LibriSpeech | 自研 |
| 会议中屏 | IPDnet2（0.39 / 1.26 M） | 先估计直达声相位差，再与各方位模板匹配得到方位 | 同上 | 论文 arXiv 2509.21900 + 官方代码 FN-SSL，按其重写 |
| 耳机 HiFocus Bud（两耳各 2 麦） | 小网络 xs（0.22 M，选定） | 唇动给出开口时刻；取开口前后各 0.5 s 的两耳相位差、电平差等 → 卷积 + 双向 GRU → 360° 方位 | 仿真（刚性球头部 + 混响 / 噪声）6 万个样本；人声 LibriSpeech | 自研 |
| 耳机（对照） | GEVD-MUSIC | 用开口前的背景声消掉干扰，再扫描方位 | 不需要训练 | 经典方法，自研实现 |

外部来源及许可：LibriSpeech（openslr.org/12，CC BY 4.0）、pyroomacoustics（github.com/LCAV/pyroomacoustics，MIT）、FN-SSL（github.com/Audio-WestlakeU/FN-SSL，MIT）、PyTorch（BSD）。均允许商用、须保留出处【判断】，正式使用前走公司开源合规流程【待确认】。
