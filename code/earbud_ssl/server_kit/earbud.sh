#!/usr/bin/env bash
# 耳机定位小网络 v4：加训练数据（1 万 / 3 万 / 6 万）与放大一档（xs → s），服务器 GPU，自动转到后台。
#   生成仿真特征（v3 输入：含"减背景相位差"）→ 小规模检查 → 每个"大小 × 数据量 × 种子"一个训练 → 加唇动融合 → 与 GEVD-MUSIC 同一测试集对比。
# 人声用 ../ssl_baseline/work/librispeech/ 里已有的 LibriSpeech。硬盘：6 万个样本约 47 GB，训练完可删 work/feat_v4。
# 用法（在 code/earbud_ssl 下）：bash server_kit/earbud.sh
# 看进度：tail -f work/logs/earbud.log      结果：cat out/earbud_v4.txt
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p work/logs out
LOG=work/logs/earbud.log; PIDF=work/logs/earbud.pid
if [ "${_SSL_INNER:-0}" != "1" ]; then
  if [ -f "$PIDF" ] && kill -0 "$(cat "$PIDF")" 2>/dev/null; then echo "已在运行（进程 $(cat "$PIDF")），看进度：tail -f $LOG"; exit 1; fi
  _SSL_INNER=1 nohup bash "$0" "$@" > "$LOG" 2>&1 &
  echo $! > "$PIDF"
  echo "已在后台启动（进程 $!）。看进度：tail -f $LOG    跑完后：cat out/earbud_v4.txt"
  exit 0
fi

PY=${PY:-python3}
RUNS=${RUNS:-"xs:10000 xs:30000 xs:60000 s:60000"}      # 网络大小:训练样本数
SEEDS=${SEEDS:-"0 1"}
EPOCHS=${EPOCHS:-20}
N_TRAIN=${N_TRAIN:-60000}; N_VAL=${N_VAL:-1000}; N_DEV=${N_DEV:-200}; N_TEST=${N_TEST:-500}
WORKERS=${WORKERS:-32}
DEVICE=${DEVICE:-cuda}
SMOKE_N=${SMOKE_N:-1920}
NEED_GB=${NEED_GB:-60}
FEAT=feat_v4
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1      # 生成数据时每个进程只用 1 个线程
log() { echo "[$(date '+%m-%d %H:%M:%S')] $*"; }
free_gpus() { if [ -n "${GPUS:-}" ]; then printf '%s\n' $GPUS; elif [ "$DEVICE" = cpu ]; then echo 0; else nvidia-smi --query-gpu=index,memory.used,utilization.gpu --format=csv,noheader,nounits | awk -F', *' '$2<1000 && $3<10 {print $1}'; fi; }

for s in dev-clean test-clean; do
  [ -d "../ssl_baseline/work/librispeech/LibriSpeech/$s" ] || { log "缺少人声数据 LibriSpeech/$s，已停止"; exit 1; }
done
$PY -c "import torch, scipy, soundfile, numpy; print('环境正常：torch', torch.__version__)"

log "1/4 生成特征（已生成的跳过）"
for item in dev:$N_DEV test:$N_TEST val:$N_VAL train:$N_TRAIN; do
  s=${item%%:*}
  if [ -f "work/$FEAT/${s}_meta.npz" ]; then log "  $s 已有"; continue; fi      # _meta.npz 最后写，有它说明这一份已完整
  if [ "$s" = train ]; then
    FREE=$(df -Pk work | awk 'NR==2 {print int($4 / 1048576)}')
    [ "$FREE" -ge "$NEED_GB" ] || { log "硬盘只剩 ${FREE} GB，不足 ${NEED_GB} GB，已停止"; exit 1; }
  fi
  $PY scripts/gen_earbud_train_data.py --fv 3 --out "$FEAT" --splits "$s" --n-dev "$N_DEV" --n-test "$N_TEST" --n-val "$N_VAL" --n-train "$N_TRAIN" --workers "$WORKERS" | tail -1
done

log "2/4 小规模检查（$SMOKE_N 个样本训练 1 轮）"
mapfile -t G < <(free_gpus); [ "${#G[@]}" -gt 0 ] || { log "没有空闲 GPU，已停止；有空卡时重跑即可（数据不会重新生成）"; exit 1; }
CUDA_VISIBLE_DEVICES=${G[0]} $PY scripts/train_earbud_doa_net.py --size xs --epochs 1 --feat "$FEAT" --limit "$SMOKE_N" --device "$DEVICE" --tag check > work/logs/train_check.log 2>&1 || { tail -20 work/logs/train_check.log; log "检查没通过，已停止"; exit 1; }
sed -n 1,3p work/logs/train_check.log
log "检查通过"

log "3/4 训练：[$RUNS] × 种子 [$SEEDS]，$EPOCHS 轮"
sleep "${WAIT:-10}"
mapfile -t G < <(free_gpus); [ "${#G[@]}" -gt 0 ] || { log "没有空闲 GPU，已停止；有空卡时重跑即可（数据不会重新生成）"; exit 1; }
log "空闲 GPU：${G[*]}"
i=0; PIDS=()
for r in $RUNS; do for sd in $SEEDS; do
  size=${r%%:*}; n=${r##*:}; tag="v4_${n}_seed${sd}"; g=${G[$(( i % ${#G[@]} ))]}
  log "  启动 $size、$n 个样本、种子 $sd → GPU $g（日志 work/logs/train_${size}_${tag}.log）"
  CUDA_VISIBLE_DEVICES=$g $PY scripts/train_earbud_doa_net.py --size "$size" --epochs "$EPOCHS" --feat "$FEAT" --limit "$n" --seed "$sd" --device "$DEVICE" --tag "$tag" > "work/logs/train_${size}_${tag}.log" 2>&1 &
  PIDS+=($!); i=$((i + 1))
done; done
FAIL=0; for p in "${PIDS[@]}"; do wait "$p" || FAIL=$((FAIL + 1)); done
log "训练结束，失败 $FAIL 个"

log "4/4 加唇动融合，汇总"
$PY scripts/eval_earbud_fusion.py --feat "$FEAT" --models "earbud_crnn_*_v4_*" --name earbud_v4
log "全部完成"
