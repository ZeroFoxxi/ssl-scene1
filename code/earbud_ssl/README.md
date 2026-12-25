# earbud_ssl：耳机声源定位仿真与小网络

**小网络（12-22 起，现在的主线）**

| 做什么 | 文件 |
|---|---|
| 生成训练数据 | `scripts/gen_earbud_train_data.py` |
| 网络结构 | `earbud_ssl/nn_doa_bin.py` |
| 训练 | `scripts/train_earbud_doa_net.py`（只用声音）、`scripts/train_earbud_cam_net.py`（声音 + 摄像头） |
| 和 GEVD-MUSIC 同口径对比、加唇动 | `scripts/eval_earbud_fusion.py`、`scripts/eval_lip_sensitivity.py`、`scripts/eval_onset_tolerance.py` |
| 60 s 效果演示 | `scripts/run_scene60_net.py`、`scripts/rebuild_scene60_media.py` |
| 服务器脚本 | `server_kit/` |

全部工作和成果的对照见仓库根目录 `00_工作总览.md`。下面是 11 月的仿真代码。

## 仿真代码

无障碍听觉辅助场景下，耳机声源定位的仿真代码（与场景一的 `ssl_baseline` 分开）。

- `earbud_ssl/sphere.py`：刚性球头部模型（Duda & Martens 1998）——点声源到球面附近麦克风的传递函数；自由场对照；耳机麦克风位置。
- `earbud_ssl/sim.py`：STFT 域双耳仿真：直达声 + 多方向扩散混响尾 + 语音谱形扩散噪声；两耳同步误差。
- `earbud_ssl/doa.py`：路线 A（两耳组阵，4 麦 SRP-PHAT，头部模板）、路线 B（每耳本地 2 麦 + 耳间电平差，只传参数）及对照方法。
- `earbud_ssl/methods.py`：算法选型的候选方法（SRP-PHAT、MUSIC、GEVD-MUSIC、起始段加权）与音视频融合（硬规则、软融合）；扩散场协方差与 IMU 旋转背景。
- `scripts/run_min_validation.py`：最小验证主脚本；`scripts/plot_min_validation.py`：画图。
- `earbud_ssl/room.py`：鞋盒房间镜像声源法 + 头部模型查表（表缓存在 `cache/`，不进仓库，首次运行约 10 秒生成）。
- `scripts/run_robustness.py --test turn|turntaking|room|vision`：稳健性验证（各约 8–12 分钟）；`scripts/plot_robustness.py`、`scripts/plot_robustness2.py`：画图。
- `scripts/run_mic_count.py --config 2+1|2+2|3+1|3+3|4+4`：麦克风数量对比（各约 2.5 分钟）；`scripts/plot_mic_count.py`：画图。
- `scripts/beam_rejection.py`、`scripts/null_rejection.py`：增强一侧的空间分辨力（固定超指向与已知干扰方位的自适应置零，理论计算，用于明显问题排查，不是增强算法实现）。
- `earbud_ssl/scene60.py`、`scripts/make_scene60.py`：60 s 多人对话场景生成器（剧本与真值 + 按头部模型表渲染；两类：轮流说话 `turns`、情况 2 `case2`），说明见 `02_耳机声源定位/仿真与设计记录/60s场景生成器.md`。
- `scripts/run_algo_selection.py`：算法选型主脚本（约 6 分钟）；`scripts/tune_fusion.py`：在开发种子上调软融合参数；`scripts/plot_algo_selection.py`：画图。

```bash
pip install numpy scipy matplotlib
python tests/test_basic.py
python scripts/run_min_validation.py --reps 2     # 约 3 分钟
python scripts/plot_min_validation.py
```

结果与解读见 `02_耳机声源定位/仿真与设计记录/最小验证_刚性球模型.md`、`02_耳机声源定位/仿真与设计记录/算法选型.md`、`02_耳机声源定位/仿真与设计记录/稳健性验证.md`。
