#!/usr/bin/env bash
# 会议中屏方案 3：IPDnet2-Tiny 按 6 麦线阵（17.5 cm）从零训练（服务器 GPU，自动转到后台）。
#   先用 1 块卡跑 1 分钟左右的小规模检查 → 生成带逐帧说话标记的会议室数据 → 每个"数据量 × 种子"占一块空闲 GPU 训练 → 与小网络同一测试集对比。
# 可与 two_speaker.sh 同时跑（只挑空闲的卡）。硬盘：1.2 万约 3.5 GB，6 万约 17.5 GB，训练完可删。
# 用法（在 code/ssl_baseline 下）：bash server_kit/ipdnet2.sh
#   TAGS="_act" SEEDS="0" bash server_kit/ipdnet2.sh       只跑 1.2 万、一个种子
#   SIZE=small TAGS="_60k_act" BS=32 bash server_kit/ipdnet2.sh   放大版（开发版）
#   GPUS="0 1" …                                          指定用哪几块 GPU（排队程序会自动设置）
# 看进度：tail -f work/logs/ipdnet2.log      结果：cat out/meeting_compare.txt
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p work/logs out
LOG=work/logs/ipdnet2.log; PIDF=work/logs/ipdnet2.pid
if [ "${_SSL_INNER:-0}" != "1" ]; then
  if [ -f "$PIDF" ] && kill -0 "$(cat "$PIDF")" 2>/dev/null; then echo "已在运行（进程 $(cat "$PIDF")），看进度：tail -f $LOG"; exit 1; fi
  _SSL_INNER=1 nohup bash "$0" "$@" > "$LOG" 2>&1 &
  echo $! > "$PIDF"
  echo "已在后台启动（进程 $!）。看进度：tail -f $LOG    跑完后：cat out/meeting_compare.txt"
  exit 0
fi

PY=${PY:-python3}
TAGS=${TAGS:-"_act _60k_act"}
SEEDS=${SEEDS:-"0 1"}
EPOCHS=${EPOCHS:-30}
WORKERS=${WORKERS:-32}
BS=${BS:-64}                         # 每批样本数；64 约占 15–20 GB 显存，显存不够时设 32
DEVICE=${DEVICE:-cuda}
SMOKE_N=${SMOKE_N:-1920}
NAME_SFX=${NAME_SFX:-}                # 模型名后缀，区分同一大小的不同训练设置（如 _e60）
SIZE=${SIZE:-tiny}                  # tiny（0.39 M）/ small（1.26 M，显存约两倍，用 BS=32）
VAL_ROOMS=${VAL_ROOMS:-100}
log() { echo "[$(date '+%m-%d %H:%M:%S')] $*"; }
free_gpus() { if [ -n "${GPUS:-}" ]; then printf '%s\n' $GPUS; elif [ "$DEVICE" = cpu ]; then echo 0; else nvidia-smi --query-gpu=index,memory.used,utilization.gpu --format=csv,noheader,nounits | awk -F', *' '$2<1000 && $3<10 {print $1}'; fi; }

[ -f work/train_data/test/test.npz ] || { log "缺少固定测试集，先生成"; $PY scripts/gen_meeting_test_data.py; }
FIRST=${TAGS%% *}
log "1/4 数据：$FIRST（已有的分片跳过）；硬盘："; df -h work | tail -1
rooms_of() { case "$1" in *60k*) echo 6000;; *) echo "${ROOMS:-1200}";; esac; }
gen() { $PY scripts/gen_meeting_train_data.py --split val --rooms "$VAL_ROOMS" --workers "$WORKERS" --tag "$1" | tail -1
        $PY scripts/gen_meeting_train_data.py --split train --rooms "$(rooms_of "$1")" --workers "$WORKERS" --tag "$1" | tail -1; }
gen "$FIRST"

log "2/4 小规模检查（$SMOKE_N 个样本训练 1 轮）"
mapfile -t G < <(free_gpus); [ "${#G[@]}" -gt 0 ] || { log "没有空闲 GPU，已停止"; exit 1; }
CUDA_VISIBLE_DEVICES=${G[0]} $PY scripts/train_ipdnet2.py --data "train_data$FIRST" --device "$DEVICE" --size "$SIZE" --epochs 1 --bs "$BS" --limit "$SMOKE_N" --name "ipdnet2_check_${SIZE}${NAME_SFX}" --no-test
log "检查通过"

log "3/4 其余数据"
for t in $TAGS; do [ "$t" = "$FIRST" ] || { log "  $t"; gen "$t"; }; done

log "4/4 训练：数据 [$TAGS] × 种子 [$SEEDS]，$EPOCHS 轮"
sleep "${WAIT:-10}"
mapfile -t G < <(free_gpus); [ "${#G[@]}" -gt 0 ] || { log "没有空闲 GPU，已停止；有空卡时重跑即可（数据不会重新生成）"; exit 1; }
log "空闲 GPU：${G[*]}"
i=0; PIDS=()
for t in $TAGS; do for s in $SEEDS; do
  g=${G[$(( i % ${#G[@]} ))]}; name=ipdnet2_${SIZE}${t%_act}${NAME_SFX}_seed${s}
  log "  启动 $name → GPU $g（日志 work/logs/train_${name}.log）"
  CUDA_VISIBLE_DEVICES=$g $PY scripts/train_ipdnet2.py --data "train_data$t" --seed "$s" --size "$SIZE" --epochs "$EPOCHS" --bs "$BS" --device "$DEVICE" --name "$name" > "work/logs/train_${name}.log" 2>&1 &
  PIDS+=($!); i=$((i + 1))
done; done
FAIL=0; for p in "${PIDS[@]}"; do wait "$p" || FAIL=$((FAIL + 1)); done
log "训练结束，失败 $FAIL 个"
$PY server_kit/compare_meeting.py
log "全部完成"
