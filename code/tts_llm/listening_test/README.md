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
