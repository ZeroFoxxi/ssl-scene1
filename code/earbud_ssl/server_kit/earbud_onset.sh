#!/usr/bin/env bash
# 耳机：没有唇动时开口时刻不准，测向掉多少；并训练一版容忍开口误差的网络（v5，训练时开口误差 ±0.3 s）。
#   由排队程序调用（GPUS 给出可用的卡），也可手动在前台跑：GPUS="0 1 2 3" bash server_kit/earbud_onset.sh
#   1) 生成 4 个测试集：同一批声音，开口误差 ±0.1 / 0.2 / 0.3 / 0.5 s（各场景 500 个）
#   2) 生成 v5 训练、验证特征（开口误差 ±0.3 s，6 万个）
#   3) 训练 v5：xs、s × 种子 0、1，20 轮
#   4) 评测：GEVD-MUSIC、v4、v5 在 4 个测试集上 → out/earbud_onset.txt
set -uo pipefail
cd "$(dirname "$0")/.."
mkdir -p work/logs out
PY=${PY:-python3}; WORKERS=${WORKERS:-32}; N_TRAIN=${N_TRAIN:-60000}; N_VAL=${N_VAL:-1000}; N_TEST=${N_TEST:-500}
RUNS=${RUNS:-"xs s"}; SEEDS=${SEEDS:-"0 1"}; EPOCHS=${EPOCHS:-20}; DEVICE=${DEVICE:-cuda}; NEED_GB=${NEED_GB:-60}
log() { echo "[$(date '+%m-%d %H:%M:%S')] $*"; }
read -ra G <<< "${GPUS:-0}"

log "1/4 测试集（开口误差 ±0.1 / 0.2 / 0.3 / 0.5 s；已有的跳过）"
for j in 01 02 03 05; do
  d=feat_on$j
  if [ -f "work/$d/test_meta.npz" ]; then log "  $d 已有"; continue; fi
  $PY scripts/gen_earbud_train_data.py --fv 3 --onset-jitter "0.${j#0}" --out "$d" --splits test --n-test "$N_TEST" --workers "$WORKERS" | tail -1
done
[ "${TEST_ONLY:-0}" = 1 ] && { log "只生成测试集，结束"; exit 0; }

log "2/4 v5 训练、验证特征（开口误差 ±0.3 s，$N_TRAIN 个）；硬盘："; df -h work | tail -1
for s in val train; do
  if [ -f "work/feat_on03/${s}_meta.npz" ]; then log "  $s 已有"; continue; fi
  if [ "$s" = train ]; then
    FREE=$(df -Pk work | awk 'NR==2 {print int($4 / 1048576)}')
    [ "$FREE" -ge "$NEED_GB" ] || { log "硬盘只剩 ${FREE} GB，不足 ${NEED_GB} GB，已停止"; exit 1; }
  fi
  $PY scripts/gen_earbud_train_data.py --fv 3 --onset-jitter 0.3 --out feat_on03 --splits "$s" --n-val "$N_VAL" --n-train "$N_TRAIN" --workers "$WORKERS" | tail -1
done

log "3/4 训练 v5：[$RUNS] × 种子 [$SEEDS]，$EPOCHS 轮，GPU ${G[*]}"
i=0; PIDS=()
for r in $RUNS; do for sd in $SEEDS; do
  g=${G[$(( i % ${#G[@]} ))]}; tag="on03_${N_TRAIN}_seed${sd}"
  log "  启动 earbud_crnn_${r}_${tag} → GPU $g（日志 work/logs/train_${r}_${tag}.log）"
  CUDA_VISIBLE_DEVICES=$g $PY scripts/train_earbud_doa_net.py --size "$r" --epochs "$EPOCHS" --feat feat_on03 --limit "$N_TRAIN" --seed "$sd" --device "$DEVICE" --tag "$tag" > "work/logs/train_${r}_${tag}.log" 2>&1 &
  PIDS+=($!); i=$((i + 1))
done; done
FAIL=0; for p in "${PIDS[@]}"; do wait "$p" || FAIL=$((FAIL + 1)); done
log "训练结束，失败 $FAIL 个"

log "4/4 评测"
CUDA_VISIBLE_DEVICES=${G[0]} $PY scripts/eval_onset_tolerance.py --device "$DEVICE" --models "earbud_crnn_*_v4_${N_TRAIN}_* earbud_crnn_*_on03_${N_TRAIN}_*"
log "全部完成"
[ "$FAIL" = 0 ]
