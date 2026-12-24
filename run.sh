#!/usr/bin/env bash
# M5-TTS 浮点版 / 量化版 ONNX 完整推理对比（公司服务器，离线，只用 CPU）
#   bash run.sh         浮点、第三方量化、全部量化三个版本，各合成 13 句，约 5 分钟
#   bash run.sh chip    模拟芯片：中间数据 16 位（预测头 8 位）和全部 8 位，约 15 分钟（先跑过上一条）
#   THREADS=8 bash run.sh   改线程数，默认 4
# 自带 Python 3.10 和依赖，只写本文件夹，不改服务器原有环境；不用显卡，不影响正在训练的任务。
set -euo pipefail
cd "$(dirname "$0")"
export CUDA_VISIBLE_DEVICES="" PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 LC_ALL=C.UTF-8 PYTHONUTF8=1
unset PYTHONPATH PYTHONHOME || true
THREADS=${THREADS:-4}; MODE=${1:-basic}; PY=$PWD/python/bin/python3; mkdir -p log out
exec > >(tee "log/$MODE.log") 2>&1
say() { echo; echo "[$(date +%H:%M:%S)] $*"; }
trap 'echo "第 $LINENO 行出错，已停止。把上面几行发回来"' ERR

say "1/4 检查服务器"
[ "$(uname -m)" = x86_64 ] || { echo "这台机器不是 x86_64（$(uname -m)），自带的 Python 用不了"; exit 1; }
G=$(ldd --version 2>&1 | sed -n 1p | grep -oE '[0-9]+\.[0-9]+$')      # 不用 head：它提前关管道，ldd 偶尔会报错，整个脚本就悄悄退出
echo "CPU：$(grep -m1 'model name' /proc/cpuinfo | cut -d: -f2)，$(nproc) 核；glibc $G；剩余空间 $(df -Ph . | tail -1 | awk '{print $4}')"
[ "$(printf '%s\n2.27\n' "$G" | sort -V | head -1)" = 2.27 ] || { echo "系统的 glibc 是 $G，低于 2.27，onnxruntime 装不上。把这一行发回来，换做法。"; exit 1; }
NEED=2000; [ -d python ] && NEED=500; [ "$MODE" = chip ] && NEED=$((NEED + 2000))
[ "$(df -Pm . | tail -1 | awk '{print $4}')" -ge $NEED ] || { echo "剩余空间不够，还需要 $NEED MB"; exit 1; }
for f in models/float/checksums.json models/quant_raw/checksums.json; do
  [ -s "$f" ] || { echo "缺文件 $f：运行包里没有模型，见 README.md 的下载方法"; exit 1; }
done

say "2/4 准备 Python（只在第一次）"
if ! "$PY" -c "import onnxruntime, onnx, onnx_ir, soundfile, scipy, tokenizers, huggingface_hub" 2>/dev/null; then
  rm -rf python; tar -xzf runtime/python310.tar.gz
  "$PY" -c "import glob, site, zipfile; [zipfile.ZipFile(w).extractall(site.getsitepackages()[0]) for w in glob.glob('runtime/wheels/*.whl')]"   # wheel 就是 zip，直接解开，不联网
fi
"$PY" -c "import sys, onnxruntime as o; print('Python', sys.version.split()[0], '| onnxruntime', o.__version__)"

say "3/4 核对模型文件，准备各个版本"
[ -s M5-TTS/infer_onnx.py ] && [ -s M5-TTS/text_normalization.py ] && [ -s M5-TTS/assets/aslp_default_voice.wav ] || "$PY" code/get_official.py
for p in models/*/*.part_00; do                    # 大文件为了放上 GitHub 切成了几块，拼回去，拼好一个删一个的分块
  [ -e "$p" ] || continue
  f=${p%.part_00}; cat "$f".part_* > "$f.tmp"; mv "$f.tmp" "$f"; rm -f "$f".part_*; echo "拼好 ${f#models/}"
done
"$PY" code/check_files.py models
[ -f models/quant/text_embeddings.npy ] || "$PY" code/prepare_models.py models
[ -f models/quant_full/audio_embeddings.npy ] || "$PY" code/quantize_encoder.py models 2>&1 | { grep -v "matmul_nbits_quantizer" || true; }

if [ "$MODE" = chip ]; then
  [ -f models/calib_codec_encoder.pkl ] || "$PY" code/simulate_chip_quant.py capture M5-TTS models refs/calib.jsonl
  for m in backbone depth_frame codec_decoder_cached codec_encoder; do for b in 8 16; do
    [ "$m$b" = depth_frame16 ] || [ -f models/chip_a$b/$m.onnx ] || "$PY" code/simulate_chip_quant.py build models $m $b
  done; done
  ln -f models/chip_a8/depth_frame.onnx models/chip_a16/depth_frame.onnx      # 推荐配置：预测头 8 位，其余 16 位
  VERS="chip_a16 chip_a8"
else
  VERS="float quant quant_full"
fi

say "4/4 合成 13 句：$VERS（每个版本 $THREADS 线程）"
for v in $VERS; do "$PY" code/run_compare.py --repo M5-TTS --models models --versions $v --out out --threads "$THREADS" 2>&1 | grep --line-buffered -v WETEXT; done
"$PY" code/report.py
say "完成。结果表是 out/result.txt；语音在 out/<版本>/，拷回自己电脑听"
