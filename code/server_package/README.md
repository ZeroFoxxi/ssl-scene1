# 声源定位与 TTS 代码包

三个项目的代码、训练好的模型和结果。整个文件夹可以直接拷走（`cp -r`），里面都用相对路径。

| 项目 | 做什么 | 代码 | 说明文档 |
|---|---|---|---|
| 会议中屏声源定位 | 6 麦线阵（17.5 cm），开口后 0.5 s 测出新发言人的方位；两人抢话时同时给出上一位的方位 | `code/ssl_baseline/` | `docs/meeting_model.docx` |
| HiFocus Bud 耳机声源定位 | 两耳共 4 麦，开口后 0.5 s 测出正在说话的人在 360° 里的方位，可以加唇动结果 | `code/earbud_ssl/` | `docs/earbud_model.docx` |
| M5-TTS | 开源语音合成模型的量化对比（没有训练） | `code/tts_llm/` | `docs/m5_tts_model.docx` |

## 文件夹

```
ssl_code/
  README.md      先看这份
  MODELS.txt     全部模型和各自的结果
  selfcheck.py   自检：包、单元测试、模型能不能加载
  docs/          三份说明文档：方法、训练数据、结果、代码来源
  code/
    ssl_baseline/   会议中屏
    earbud_ssl/     耳机
    tts_llm/        TTS（只有脚本，模型在单独的推理文件夹 m5_onnx_compare/）
```

两个声源定位项目里都一样：`scripts/` 是可以直接运行的脚本，`server_kit/` 是一条命令跑完的训练流程，`work/models/` 是训练好的模型，`out/` 是结果。

## 现在用哪个模型

准确率是误差不超过 10° 的比例，在自己的仿真测试集上测，多次训练平均（会议 4 次，耳机 2 次）。

| 项目 | 模型文件 | 大小 | 结果 |
|---|---|---|---|
| 会议中屏 | `code/ssl_baseline/work/models/crnn_2spk_60k_seed*.pt` | 0.29 M 参数 | 新发言人 98.0%，抢话两人都对 88.3% |
| 耳机 | `code/earbud_ssl/work/models/earbud_crnn_xs_v4_60000_seed*.pt` | 0.22 M 参数 | 只用声音 92.6%，加唇动 95.2%（唇动为模拟） |

全部模型和各自的结果见 `MODELS.txt`。会议两人版在 `MODELS.txt` 里是门限 0.5 的结果；上表是在验证集上重选门限后的（种子 0–3 依次为 0.04、0.12、0.5、0.44）。两个网络都还没有用目标设备的真实录音验证。

耳机小网络放进 60 s 连续对话后还不如传统方法 GEVD-MUSIC（摄像头常开 75.5% 对 86.6%），效果演示先用 GEVD-MUSIC 加唇动；下一步改用连续对话的数据训练。

## 先检查能不能跑

```bash
python3 selfcheck.py
```

依次检查 Python 包、两套单元测试，并把现有模型逐个加载跑一次，一般一两分钟，不用显卡。缺包时按提示安装，依赖列在 `code/ssl_baseline/server_kit/requirements_train.txt`；PyTorch 要按服务器的 CUDA 版本装。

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

   结果在 `out/earbud_v4.txt`。训练样本编号要小于 10 万（避免和验证集重复），要加到 10 万以上先改 `scripts/gen_earbud_train_data.py` 的编号规则。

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

## M5-TTS

M5-TTS 直接用开源模型推理，没有训练。模型约 2.5 GB，放在单独的推理文件夹 `m5_onnx_compare/`，不在这个代码包里。在那个文件夹里运行：

```bash
./python/bin/python3 -I infer.py "大家好，这是一句测试语音。"
```

结果存为 `out/infer.wav`，只用 CPU。代码包里对应的脚本：

| 脚本（`code/tts_llm/m5/` 下） | 做什么 |
|---|---|
| `server_kit/infer.py` | 单句推理（和推理文件夹里的是同一份） |
| `server_kit/run.sh`、`quant/run_compare.py` | 三个版本各合成 13 句做对比 |
| `quant/quantize_encoder.py` | 补量化编码器和音频表，得到 460 MB 版 |
| `quant/simulate_chip_quant.py` | 模拟芯片：中间数据也定点 |

`chotu/`、`listening_test/`、`linear_upsample/` 是选型时的试验。
