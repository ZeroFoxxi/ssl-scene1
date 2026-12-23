# TTS 小模型统一试听：生成与测评脚本

产出：`03_TTS大模型/选型调研/选型页/`（`index.html` 试听页、`audio/*.mp3`、`客观测评.json`），页面由 `_build/build_tts_select_page.py` 生成。

## 目录约定

脚本里的 `/path/to/work` 换成本地工作目录，其下：

- `weights/`：从 Hugging Face 下载的权重（M5-VoiceClone、M5-CustomVoice、M5-Tokenizer、Libra-TTS、Hojo-V2、Hojo-40M-V2、CuteTTS-distill、Qwen3-TTS-0.6B-Base、ZipVoice/zipvoice_distill、Vocos）。网络不通 xet 时设 `HF_HUB_DISABLE_XET=1`。
- `repos/`：各模型官方仓库（M5-TTS、Libra-TTS、Hojo-TTS-Light-V2、Hojo-TTS-Light、CuteTTS、ZipVoice）。
- `listen/`：本目录脚本 + 参考音 `ref_zh.wav`（Audio8_TTS 仓库 `docs/realistic-0.6b/audio/sample-18-reference.wav`，Apache-2.0）。

## 环境

Python 3.13，torch 2.7.1（Hojo V2 需要 `torch.jit.script`，新版 torch 已移除），transformers 4.57.x，onnxruntime、onnx（Hojo-40M 的 BF16 ONNX 要先用 onnx 升到 FP32），qwen-tts 0.1.1（`--no-deps`），funasr（Paraformer-zh），pyloudnorm、librosa、pypinyin。

- M5：关闭文本正规化（测试句已写成汉字，WeTextProcessing 依赖 pynini 装不上）。
- ZipVoice：中文不走 espeak，用 `piper_phonemize.py` 占位（调用即报错，保证没有英文片段漏过）；`PYTHONPATH` 加本目录。

## 步骤

1. 前 5 句：`gen_libra.py aliya`、`gen_m5.py clone`、`gen_m5.py custom 1`、`gen_qwen.py`、`gen_cute.py`、`run_hojov2.sh`，Hojo-40M 和 ZipVoice 的命令见 `run_hard.sh`。
2. 后 3 句难句：`run_hard.sh`（`START=5`）。
3. `post.py`：转单声道 24 kHz、-20 LUFS、峰值 0.95。
4. `asr.py`（Paraformer-zh 识别）→ `pyerr.py`（逐字比对，同音字不算错）；`sim.py`（WavLM-base-plus-sv 余弦）。
5. ffmpeg 转 MP3 128 kbps 放到 `选型页/audio/`，结果汇总到 `选型页/客观测评.json`，再运行 `_build/build_tts_select_page.py`。

## 为什么和官网样例听起来不一样（12-23 核对）

- **参考录音的影响最大（实测）**：之前统一用的 `sample-18-reference.wav` 是慢速说书（约 3 字 / 秒，8.7 秒）。换成 M5 官方默认参考录音（约 4.2 字 / 秒，4.3 秒）后，同 4 句的语速和 DNSMOS 总体分：M5 3.7 → 4.9 字 / 秒、3.40 → 3.34；Hojo V2 4.4 → 4.6、3.16 → 3.39；CuteTTS 4.7 → 5.1、3.05 → 3.16；ZipVoice 3.0 → 4.6、3.37 → 3.41。
- **推理没有跑错（实测）**：M5 权重与官方在线演示的文件 SHA256 相同，温度 0.9、top-k 10 相同；用官网 6 条普通话样例的参考录音和文字重跑，语速 4.9 / 4.7（两个种子）对官网 4.8 字 / 秒，DNSMOS 3.48 对 3.52。Libra 官网中文样例同句重跑：3.39–3.49 对 3.50。
- **官网样例是挑选过的（事实）**：M5 页面注明 “Curated listening examples, not an unbiased benchmark”。
- **设置差异（事实）**：Hojo V2 发布的 ONNX 只有 1 步版；ZipVoice 我们用蒸馏版 4 步，官方默认是未蒸馏版，并建议参考录音短于 3 秒。
- **影响**：克隆类 4 个小模型的听感（含“Hojo V2 有机械噪声”）是在旧参考录音上得到的，换参考录音后需要复听【待复听】。每组只有 4 句，DNSMOS 只反映干净程度，不代表自然度。
- 脚本：`swap_reference.py`、`rerun_official_m5.py`。官网音频不入库。
