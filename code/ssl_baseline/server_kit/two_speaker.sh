#!/usr/bin/env bash
# 会议中屏两人版小网络（服务器 GPU，自动转到后台）：同时输出"新发言人"和"仍在说话的上一位"的方位。
#   会议室数据（6 麦线阵 17.5 cm）→ 特征 → 每个"数据量 × 种子"一个实验，放在空闲 GPU 上并行 → 同一个固定测试集上评测 → 汇总。
#   之前跑过 start.sh 时，数据与特征直接复用；没有时自动生成。
# 用法（在 code/ssl_baseline 下）：
#   bash server_kit/two_speaker.sh                              默认：12,000 与 60,000 两份数据 × 种子 0、1，共 4 个实验
#   TAGS="none" SEEDS="0" bash server_kit/two_speaker.sh        只跑 12,000（none = 无后缀的 work/train_data）
#   SIZE=l TAGS="_60k" bash server_kit/two_speaker.sh          放大版（结果在 out/two_speaker_server_l.txt）
# 看进度：tail -f work/logs/two_speaker.log      结果：cat out/two_speaker_server.txt
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p work/logs out
LOG=work/logs/two_speaker.log; PIDF=work/logs/two_speaker.pid
if [ "${_SSL_INNER:-0}" != "1" ]; then
  if [ -f "$PIDF" ] && kill -0 "$(cat "$PIDF")" 2>/dev/null; then echo "已在运行（进程 $(cat "$PIDF")），看进度：tail -f $LOG"; exit 1; fi
  _SSL_INNER=1 nohup bash "$0" "$@" > "$LOG" 2>&1 &
  echo $! > "$PIDF"
  echo "已在后台启动（进程 $!）。看进度：tail -f $LOG    跑完后：cat out/two_speaker_server.txt"
  exit 0
fi

PY=${PY:-python3}
TAGS=${TAGS:-"none _60k"}
SEEDS=${SEEDS:-"0 1"}
EPOCHS=${EPOCHS:-30}
WORKERS=${WORKERS:-32}
DEVICE=${DEVICE:-cuda}
SIZE=${SIZE:-s}                      # s（0.29 M）/ m / l（放大版）
SFX=""; [ "$SIZE" = s ] || SFX="_$SIZE"
log() { echo "[$(date '+%m-%d %H:%M:%S')] $*"; }

log "1/3 数据与特征（已有的跳过）；硬盘："; df -h work | tail -1
[ -f work/train_data/test/test.npz ] || [ -f work/feat/test.npz ] || $PY scripts/gen_meeting_test_data.py
for t in $TAGS; do
  [ "$t" = none ] && { tag=""; rooms=1200; } || { tag="$t"; rooms=6000; }
  d=train_data$tag; ftr=work/feat/${d}_train.npz; fva=work/feat/${d}_val.npz
  [ "$t" = none ] && { ftr=work/feat/train.npz; fva=work/feat/val.npz; }
  if [ -f "$ftr" ] && [ -f "$fva" ]; then log "  $d：特征已有，直接用"; else
    log "  $d：生成数据（训练 $((rooms * 10))）"
    $PY scripts/gen_meeting_train_data.py --split val --rooms 100 --workers "$WORKERS" --tag "$tag"
    $PY scripts/gen_meeting_train_data.py --split train --rooms "$rooms" --workers "$WORKERS" --tag "$tag"
  fi
  D=$d $PY -c "import os,sys; sys.path[:0]=['.','scripts']; from train_doa_net import build_features as b; [print(s, b(s, os.environ['D'])['feat'].shape, flush=True) for s in ('train','val')]; print('test', b('test')['feat'].shape)"
done

log "2/3 训练：数据 [$TAGS] × 种子 [$SEEDS]，$EPOCHS 轮"
if [ -n "${GPUS:-}" ]; then FREE=($GPUS); elif [ "$DEVICE" = cpu ]; then FREE=(""); else
  mapfile -t FREE < <(nvidia-smi --query-gpu=index,memory.used,utilization.gpu --format=csv,noheader,nounits | awk -F', *' '$2<1000 && $3<10 {print $1}')
fi
if [ "${#FREE[@]}" -eq 0 ]; then log "没有空闲 GPU，已停止；等有空卡时重跑（数据不会重新生成）"; exit 1; fi
log "空闲 GPU：${FREE[*]}"
i=0; PIDS=(); NAMES=()
for t in $TAGS; do
  [ "$t" = none ] && tag="" || tag="$t"
  for s in $SEEDS; do
    g=${FREE[$(( i % ${#FREE[@]} ))]}; name=crnn_2spk${tag}${SFX}_seed${s}
    log "  启动 $name → GPU ${g:-无（CPU）}（日志 work/logs/train_${name}.log）"
    CUDA_VISIBLE_DEVICES=$g $PY scripts/train_doa_2spk.py --data "train_data$tag" --seed "$s" --epochs "$EPOCHS" --size "$SIZE" --device "$DEVICE" --threads 8 \
      --name "$name" > "work/logs/train_${name}.log" 2>&1 &
    PIDS+=($!); NAMES+=("$name"); i=$((i + 1))
  done
done
FAIL=0
for p in "${PIDS[@]}"; do wait "$p" || FAIL=$((FAIL + 1)); done
log "训练结束，失败 $FAIL 个"

log "3/3 汇总 → out/two_speaker_server${SFX}.txt"
$PY - "${NAMES[@]}" <<'PY' | tee "out/two_speaker_server${SFX}.txt"
import json, os, sys
p = lambda v: f"{v * 100:.1f}%"
print("会议中屏两人版小网络：固定测试集（仿真 800 个样本，开口后 0.5 s 判决，误差 ≤10° 的比例）")
for n in sys.argv[1:]:
    f = f"out/nn_test_results_{n}.json"
    if not os.path.exists(f):
        print(f"{n}：没有结果，看 work/logs/train_{n}.log"); continue
    d = json.load(open(f, encoding="utf-8")); r = d["test"]["平均"]
    print(f"{n}：训练 {d['n_train']} 个样本，{d['params'] / 1e6:.3f} M，{d['train_minutes']} 分钟")
    print("  新发言人  " + "  ".join(f"{k[3:]} {p(r[k])}" for k in ("C1 换人", "C2 抢话", "C3 远端扬声器", "C4 空调噪声")) + f"  平均 {p(r['四种条件平均'])}")
    print(f"  抢话      两人都对 {p(r['抢话：两人都对'])}  检出第二个人 {p(r['抢话：检出第二个人'])}  上一位方位正确 {p(r['抢话：上一位方位正确'])}")
    print("  误报第二个人  " + "  ".join(f"{k[3:]} {p(v)}" for k, v in r["非抢话：误报第二个人"].items()))
PY
log "全部完成"
