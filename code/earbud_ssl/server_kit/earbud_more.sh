#!/usr/bin/env bash
# 耳机：12 万数据之后接着做（按"开发版放大约 10 倍再压缩"的路线）
#   由排队程序调用（GPUS 给出可用的卡），也可手动：GPUS="4 5 6 7" bash server_kit/earbud_more.sh
#   第一批（按优先级，按可用内存一个个启动；已训过的跳过）：
#     m（1.47 M，乘加约 xs 的 10 倍，开发版大模型）全部数据 40 轮；xs 全部数据 40 轮；xs 6 万 40 轮（训练轮数够不够）；
#     xxs（0.06 M，乘加约 xs 的 1/3）6 万 20 轮、全部数据 40 轮（还能压多小）
#   第二批：从 m 两个种子里按验证集选一个当老师，蒸馏到 xs、xxs（全部数据 40 轮）
#   最后：GEVD-MUSIC 与以上全部模型同一测试集、只用声音 / 加唇动 → out/earbud_more.txt
#   每个都 × 种子 0、1。只写新文件，不删除任何文件。
set -uo pipefail
cd "$(dirname "$0")/.."
mkdir -p work/logs out
PY=${PY:-python3}; SEEDS=${SEEDS:-"0 1"}; DEVICE=${DEVICE:-cuda}; NCAP=${NCAP:-120000}
MEM_MARGIN_GB=${MEM_MARGIN_GB:-24}; MAX_WAIT_H=${MAX_WAIT_H:-48}; SETTLE=${SETTLE:-900}
FEAT=feat_v4
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
log() { echo "[$(date '+%m-%d %H:%M:%S')] $*"; }
mem_gb() { awk '/MemAvailable/ {print int($2 / 1048576)}' /proc/meminfo; }
read -ra G <<< "${GPUS:-0}"
[ -f "work/$FEAT/train_meta.npz" ] || { log "缺少 work/$FEAT 训练特征，已停止"; exit 1; }
TOTAL=$($PY -c "import numpy as np,glob,os; print(sum(np.load(f, mmap_mode='r').shape[0] for f in glob.glob('work/$FEAT/train*.npy') if os.path.exists(f[:-4] + '_meta.npz')))")
GB_PER=$($PY -c "import numpy as np; x=np.load('work/$FEAT/train.npy', mmap_mode='r'); print(x[0].nbytes / 2**30)")
N=$(( TOTAL < NCAP ? TOTAL : NCAP ))
log "训练样本共 $TOTAL 个，“全部数据”按 $N 个；硬盘剩余：$(df -Ph work | awk 'NR==2 {print $4}')；可用内存：$(mem_gb) GB；GPU ${G[*]}"

i=0; PIDS=()
launch() {   # 大小 样本数 轮数 标签前缀 种子 [老师]
  local size=$1 n=$2 ep=${EPOCHS_OVERRIDE:-$3} pfx=$4 sd=$5 teacher=${6:-}   # EPOCHS_OVERRIDE 只在测试流程时用
  local tag="${pfx}_${n}_seed${sd}"; local name="earbud_crnn_${size}_${tag}"
  if [ -f "out/earbud_nn_test_${name}.json" ]; then log "  $name 已训练过，跳过"; return; fi
  if [ "$n" -gt "$TOTAL" ]; then log "  $name 需要 $n 个训练样本，只有 $TOTAL 个，跳过"; return; fi
  local need; need=$(awk -v g="$GB_PER" -v t="$n" -v m="$MEM_MARGIN_GB" 'BEGIN{print int(g * t + m + 0.5)}')
  local waited=0
  while [ "$(mem_gb)" -lt "$need" ]; do
    [ "$waited" -ge $((MAX_WAIT_H * 3600)) ] && { log "  等了 $MAX_WAIT_H 小时可用内存仍不足 ${need} GB，$name 不再启动"; return; }
    [ $((waited % 3600)) = 0 ] && log "  $name 需要约 ${need} GB 内存，现在可用 $(mem_gb) GB，等待中"
    sleep 300; waited=$((waited + 300))
  done
  local g=${G[$(( i % ${#G[@]} ))]}
  log "  启动 $name（$ep 轮${teacher:+，老师 $teacher}）→ GPU $g（可用内存 $(mem_gb) GB；日志 work/logs/train_${size}_${tag}.log）"
  CUDA_VISIBLE_DEVICES=$g $PY scripts/train_earbud_doa_net.py --size "$size" --epochs "$ep" --feat "$FEAT" --limit "$n" --seed "$sd" \
    --device "$DEVICE" --tag "$tag" ${teacher:+--teacher "$teacher"} > "work/logs/train_${size}_${tag}.log" 2>&1 &
  PIDS+=($!); i=$((i + 1))
  sleep "$SETTLE"            # 等它把数据读进内存，再看下一个能不能启动
}
finish() { local f=0; for p in "${PIDS[@]}"; do wait "$p" || f=$((f + 1)); done; PIDS=(); log "$1结束，失败 $f 个"; }

log "1/3 第一批"
for spec in "m:$N:40:v4e40" "xs:$N:40:v4e40" "xs:60000:40:v4e40" "xxs:60000:20:v4" "xxs:$N:40:v4e40"; do
  IFS=: read -r size n ep pfx <<< "$spec"
  for sd in $SEEDS; do launch "$size" "$n" "$ep" "$pfx" "$sd"; done
done
finish "第一批"

log "2/3 蒸馏"
T=$($PY - "$N" <<'PY'
import json, os, sys
c = [(json.load(open(f))["best_val_acc10"], n) for s in (0, 1) for n in [f"earbud_crnn_m_v4e40_{sys.argv[1]}_seed{s}"]
     for f in [f"out/earbud_nn_test_{n}.json"] if os.path.exists(f) and os.path.exists(f"work/models/{n}.pt")]
print(max(c)[1] if c else "")
PY
)
if [ -z "$T" ]; then log "  没有训好的 m 模型，跳过蒸馏"; else
  log "  老师（按验证集选）：$T"
  for size in xs xxs; do for sd in $SEEDS; do launch "$size" "$N" 40 v4kd "$sd" "$T"; done; done
  finish "蒸馏"
fi

log "3/3 评测"
PAT="earbud_crnn_*_v4_60000_seed? earbud_crnn_*_v4e40_*_seed? earbud_crnn_*_v4kd_*_seed?"; [ "$N" != 60000 ] && PAT="$PAT earbud_crnn_*_v4_${N}_seed?"
CUDA_VISIBLE_DEVICES=${G[0]} $PY scripts/eval_earbud_fusion.py --feat "$FEAT" --device "$DEVICE" --name earbud_more --models "$PAT"
log "全部完成"
