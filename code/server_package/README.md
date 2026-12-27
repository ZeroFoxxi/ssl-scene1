# 声源定位与 TTS 代码包

三个项目的代码、训练好的模型和结果。整个文件夹可以直接拷走（`cp -r`），里面都用相对路径。

| 项目 | 做什么 | 代码 | 说明文档 |
|---|---|---|---|
| 会议中屏声源定位 | 6 麦线阵（17.5 cm），开口后 0.5 s 测出新发言人的方位；两人抢话时同时给出上一位的方位 | `code/ssl_baseline/` | `docs/meeting_model.docx` |
| HiFocus Bud 耳机声源定位 | 两耳共 4 麦，开口后 0.5 s 测出正在说话的人在 360° 里的方位，可以加唇动结果 | `code/earbud_ssl/` | `docs/earbud_model.docx` |
| M5-TTS | 开源语音合成模型的量化对比（没有训练） | `code/tts_llm/` | `docs/m5_tts_model.docx` |

## 现在用哪个模型

准确率是误差不超过 10° 的比例，在自己的仿真测试集上测，两个随机种子平均。

| 项目 | 模型文件（`_seed0`、`_seed1` 各一个） | 大小 | 结果 |
|---|---|---|---|
| 会议中屏 | `code/ssl_baseline/work/models/crnn_2spk_60k_seed*.pt` | 0.29 M 参数 | 新发言人 98.1%，抢话两人都对 86.5% |
| 耳机 | `code/earbud_ssl/work/models/earbud_crnn_xs_v4_60000_seed*.pt` | 0.22 M 参数 | 只用声音 92.6%，加唇动 95.2%（唇动为模拟） |

全部模型和各自的结果见 `MODELS.txt`。两个网络都还没有用目标设备的真实录音验证。

## 先检查能不能跑

```bash
python3 selfcheck.py
```

依次检查 Python 包、两套单元测试，并把现有模型逐个加载跑一次，约 2–5 分钟，不用显卡。缺包时按提示安装，依赖列在 `code/ssl_baseline/server_kit/requirements_train.txt`；PyTorch 要按服务器的 CUDA 版本装。

## 从头训练

训练脚本都会自动转到后台，只用空闲的显卡；已经生成的数据会跳过。

1. **人声数据**：把 LibriSpeech 的 `dev-clean.tar.gz`、`test-clean.tar.gz`（<https://www.openslr.org/12>，CC BY 4.0）解压到 `code/ssl_baseline/work/librispeech/`，两个声源定位项目共用。其余训练数据都由脚本仿真生成。
2. **会议中屏**（6 万份数据）：

   ```bash
   cd code/ssl_baseline
   TAGS=_60k bash server_kit/two_speaker.sh
   ```

   结果在 `out/two_speaker_server.txt`。
3. **耳机**（6 万份数据，特征约占 47 GB）：

   ```bash
   cd code/earbud_ssl
   RUNS=xs:60000 bash server_kit/earbud.sh
   ```

   结果在 `out/earbud_v4.txt`。

## 主要代码

| 步骤 | 会议中屏 `code/ssl_baseline/` | 耳机 `code/earbud_ssl/` |
|---|---|---|
| 生成训练数据 | `scripts/gen_meeting_train_data.py` | `scripts/gen_earbud_train_data.py` |
| 网络结构 | `ssl_baseline/nn_doa.py`（CRNN）、`ssl_baseline/ipdnet2.py`（IPDnet2，对比用） | `earbud_ssl/nn_doa_bin.py` |
| 训练 | `scripts/train_doa_2spk.py`、`scripts/train_ipdnet2.py` | `scripts/train_earbud_doa_net.py` |
| 评测 | `server_kit/compare_meeting.py` | `scripts/eval_earbud_fusion.py`（含唇动融合） |
| 不用训练的对照方法 | `ssl_baseline/doa.py`（SRP-PHAT）、`ssl_baseline/turn.py`（GEVD-MUSIC） | `earbud_ssl/methods.py`（GEVD-MUSIC） |
| 真实录音 | `scripts/build_realman_test.py`、`scripts/finetune_doa_net.py`（RealMAN，单人版） | 还没有 |
| 效果演示 | `scripts/run_stream_demo.py` | `scripts/run_scene60_net.py` |

`scripts/` 里其余的 `run_*`、`bf_*`、`plot_*` 是前期的方法选型、麦克风阵列和波束仿真，重新训练用不到。

TTS：`code/tts_llm/m5/quant/` 是量化对比，`code/tts_llm/m5/server_kit/` 是离线运行包的脚本（不含模型文件），`chotu/`、`listening_test/`、`linear_upsample/` 是选型时的试验。
