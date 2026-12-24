#!/usr/bin/env bash
# 耳机：训练数据从 6 万加到 12 万（在 feat_v4 里追加 6 万个新场景），看选定的小网络还能涨多少（1 万 → 3 万 → 6 万一直在涨）。
#   由排队程序调用（GPUS 给出可用的卡），也可手动：GPUS="4 5 6 7" bash server_kit/earbud_120k.sh
#   1) 追加 6 万个训练样本（样本编号 60000–119999，与前 6 万不重复；float16 约 45 GB；硬盘剩余不足 NEED_GB 就停止，不删任何文件）
#   2) 训练 xs 12 万、s 12 万、xs 9 万 × 种子 0、1，20 轮；训练脚本会把整份训练数据读进内存（12 万约 88 GB），
#      所以按可用内存一个一个启动：可用内存够"本次所需 + 余量"才启动下一个，等不到就一直等（最多 MAX_WAIT_H 小时）
#   3) 评测：GEVD-MUSIC、6 万 / 9 万 / 12 万的小网络，同一测试集，只用声音 / 加唇动 → out/earbud_120k.txt
set -uo pipefail
cd "$(dirname "$0")/.."
mkdir -p work/logs out
PY=${PY:-python3}; WORKERS=${WORKERS:-32}; ADD=${ADD:-60000}; OFF=${OFF:-60000}
RUNS=${RUNS:-"xs:120000 s:120000 xs:90000"}; SEEDS=${SEEDS:-"0 1"}; EPOCHS=${EPOCHS:-20}; DEVICE=${DEVICE:-cuda}
NEED_GB=${NEED_GB:-60}; MEM_MARGIN_GB=${MEM_MARGIN_GB:-24}; MAX_WAIT_H=${MAX_WAIT_H:-24}; SETTLE=${SETTLE:-900}
FEAT=feat_v4
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
log() { echo "[$(date '+%m-%d %H:%M:%S')] $*"; }
mem_gb() { awk '/MemAvailable/ {print int($2 / 1048576)}' /proc/meminfo; }
read -ra G <<< "${GPUS:-0}"
[ -f "work/$FEAT/train_meta.npz" ] || { log "缺少 work/$FEAT 的前 6 万训练特征，已停止"; exit 1; }

log "1/3 追加训练特征：编号 $OFF 起 $ADD 个；硬盘剩余：$(df -Ph work | awk 'NR==2 {print $4}')；可用内存：$(mem_gb) GB"
if [ -f "work/$FEAT/train_${OFF}_meta.npz" ]; then log "  已有，跳过"; else
  FREE=$(df -Pk work | awk 'NR==2 {print int($4 / 1048576)}')
  [ "$FREE" -ge "$NEED_GB" ] || { log "硬盘只剩 ${FREE} GB，不足 ${NEED_GB} GB，已停止（没有删除任何已有文件）"; exit 1; }
  $PY scripts/gen_earbud_train_data.py --fv 3 --out "$FEAT" --splits train --n-train "$ADD" --offset "$OFF" --workers "$WORKERS" | tail -1
  [ -f "work/$FEAT/train_${OFF}_meta.npz" ] || { log "追加特征没有生成完整，已停止"; exit 1; }
fi
TOTAL=$($PY -c "import numpy as np,glob; print(sum(np.load(f, mmap_mode='r').shape[0] for f in glob.glob('work/$FEAT/train*.npy')))")
GB_PER=$($PY -c "import numpy as np; x=np.load('work/$FEAT/train.npy', mmap_mode='r'); print(x[0].nbytes / 2**30)")
log "  训练样本共 $TOTAL 个；每个样本 $(awk -v g="$GB_PER" 'BEGIN{printf "%.2f", g*1024}') MB"

log "2/3 训练：[$RUNS] × 种子 [$SEEDS]，$EPOCHS 轮，GPU ${G[*]}"
i=0; PIDS=()
for r in $RUNS; do for sd in $SEEDS; do
  size=${r%%:*}; n=${r##*:}; tag="v4_${n}_seed${sd}"; name="earbud_crnn_${size}_${tag}"
  if [ -f "out/earbud_nn_test_${name}.json" ]; then log "  $name 已训练过，跳过"; continue; fi
  need=$(awk -v g="$GB_PER" -v t="$TOTAL" -v m="$MEM_MARGIN_GB" 'BEGIN{print int(g * t + m + 0.5)}')   # 训练脚本先读入全部训练数据再截取
  waited=0
  while [ "$(mem_gb)" -lt "$need" ]; do
    [ "$waited" -ge $((MAX_WAIT_H * 3600)) ] && { log "  等了 $MAX_WAIT_H 小时可用内存仍不足 ${need} GB，$name 不再启动"; continue 2; }
    [ $((waited % 3600)) = 0 ] && log "  $name 需要约 ${need} GB 内存，现在可用 $(mem_gb) GB，等待中"
    sleep 300; waited=$((waited + 300))
  done
  g=${G[$(( i % ${#G[@]} ))]}
  log "  启动 $name → GPU $g（可用内存 $(mem_gb) GB；日志 work/logs/train_${size}_${tag}.log）"
  CUDA_VISIBLE_DEVICES=$g $PY scripts/train_earbud_doa_net.py --size "$size" --epochs "$EPOCHS" --feat "$FEAT" --limit "$n" --seed "$sd" --device "$DEVICE" --tag "$tag" > "work/logs/train_${size}_${tag}.log" 2>&1 &
  PIDS+=($!); i=$((i + 1))
  sleep "$SETTLE"            # 等它把数据读进内存，再看下一个能不能启动
done; done
FAIL=0; for p in "${PIDS[@]}"; do wait "$p" || FAIL=$((FAIL + 1)); done
log "训练结束，失败 $FAIL 个"

log "3/3 评测"
CUDA_VISIBLE_DEVICES=${G[0]} $PY scripts/eval_earbud_fusion.py --feat "$FEAT" --device "$DEVICE" --name earbud_120k \
  --models "earbud_crnn_*_v4_60000_seed? earbud_crnn_*_v4_90000_seed? earbud_crnn_*_v4_120000_seed?"
log "全部完成"
[ "$FAIL" = 0 ]
