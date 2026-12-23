#!/usr/bin/env bash
# 耳机：网络 + 摄像头一起训练（由排队程序在耳机 v4 训完后调用；也可手动运行，在前台跑）。
#   用 v4 已生成的特征（work/feat_v4），不重新生成数据；每个"大小 × 种子"一个训练，分到 GPUS 指定的卡上并行。
# 用法（在 code/earbud_ssl 下）：GPUS="4 5 6 7" bash server_kit/earbud_cam.sh
#   RUNS="xs s" SEEDS="0 1" N=60000 EPOCHS=20 可改。结果：out/earbud_cam.txt
set -uo pipefail
cd "$(dirname "$0")/.."
mkdir -p work/logs out
PY=${PY:-python3}; RUNS=${RUNS:-"xs s"}; SEEDS=${SEEDS:-"0 1"}; N=${N:-60000}; EPOCHS=${EPOCHS:-20}
FEAT=${FEAT:-feat_v4}; FEAT_EVAL=${FEAT_EVAL:-}; DEVICE=${DEVICE:-cuda}
log() { echo "[$(date '+%m-%d %H:%M:%S')] $*"; }
[ -f "work/$FEAT/train_meta.npz" ] || { log "缺少 work/$FEAT 的训练特征（耳机 v4 没跑完？），已停止"; exit 1; }
read -ra G <<< "${GPUS:-0}"
log "网络 + 摄像头：[$RUNS] × 种子 [$SEEDS]，$N 个样本，$EPOCHS 轮，GPU ${G[*]}"
i=0; PIDS=()
for r in $RUNS; do for s in $SEEDS; do
  g=${G[$(( i % ${#G[@]} ))]}; tag="v4_${N}_seed${s}"
  log "  启动 earbud_cam_${r}_${tag} → GPU $g（日志 work/logs/train_cam_${r}_${tag}.log）"
  CUDA_VISIBLE_DEVICES=$g $PY scripts/train_earbud_cam_net.py --feat "$FEAT" ${FEAT_EVAL:+--feat-eval "$FEAT_EVAL"} --size "$r" --limit "$N" --epochs "$EPOCHS" --seed "$s" --device "$DEVICE" --tag "$tag" ${BS:+--bs "$BS"} > "work/logs/train_cam_${r}_${tag}.log" 2>&1 &
  PIDS+=($!); i=$((i + 1))
done; done
FAIL=0; for p in "${PIDS[@]}"; do wait "$p" || FAIL=$((FAIL + 1)); done
log "训练结束，失败 $FAIL 个"
$PY scripts/summarize_earbud_cam.py
log "全部完成"
[ "$FAIL" = 0 ]
