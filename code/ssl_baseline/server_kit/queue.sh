#!/usr/bin/env bash
# 训练排队：按 server_kit/queue.txt 的顺序自动接着跑，GPU 空出来就开始下一个；关电脑、下班都不影响。
# 用法（在 code/ssl_baseline 下）：
#   bash server_kit/queue.sh              启动排队程序（自动转到后台；已在运行时只提示）
#   bash server_kit/queue.sh status       看每个任务的状态，以及已经出来的结果
#   bash server_kit/queue.sh retry 名称   让失败或跳过的任务重新排队
#   bash server_kit/queue.sh stop         停掉排队程序（已开始的任务继续跑完，不会再开新任务）
# 加任务：往 queue.txt 末尾加一行（或解压新的更新包覆盖 queue.txt）；排队程序每分钟重读一次，自动接上。
# queue.txt 每行：名称|GPU 块数|依赖（逗号分隔，可空）|说明|命令（在 code/ssl_baseline 下执行）
# 只用空闲的 GPU（显存 <1 GB 且利用率 <10%），别人在用的卡不会碰；KEEP_FREE=2 可再给别人留 2 块。
# 服务器重启后排队程序会停，重新运行 bash server_kit/queue.sh 即可，已完成的任务不会重跑。
set -uo pipefail
cd "$(dirname "$0")/.."
Q=${QUEUE_FILE:-server_kit/queue.txt}; S=work/queue; mkdir -p "$S" work/logs
LOG=work/logs/queue.log; PIDF=work/logs/queue.pid
KEEP_FREE=${KEEP_FREE:-0}; POLL=${POLL:-60}
log() { echo "[$(date '+%m-%d %H:%M:%S')] $*"; }

jobs_list() { grep -v '^[[:space:]]*#' "$Q" | grep -v '^[[:space:]]*$'; }
state() {                       # 完成 / 失败 / 跳过 / 运行中 / 中断 / 等待
  local n=$1
  if [ -f "$S/$n.rc" ]; then
    case "$(cat "$S/$n.rc")" in 0) echo 完成 ;; 跳过) echo 跳过 ;; *) echo 失败 ;; esac
  elif [ -f "$S/$n.pid" ]; then
    if kill -0 "$(cat "$S/$n.pid")" 2>/dev/null; then echo 运行中; else echo 中断; fi
  else echo 等待; fi
}
idle_gpus() {
  if [ -n "${TEST_GPUS+x}" ]; then printf '%s\n' $TEST_GPUS; return; fi
  nvidia-smi --query-gpu=index,memory.used,utilization.gpu --format=csv,noheader,nounits 2>/dev/null | awk -F', *' '$2<1000 && $3<10 {print $1}'
}
reserved() { for f in "$S"/*.gpus; do [ -f "$f" ] || continue; n=$(basename "$f" .gpus); [ "$(state "$n")" = 运行中 ] && cat "$f"; done | tr ' ' '\n' | grep -v '^$'; }

case "${1:-start}" in
status)
  printf '%-22s %-6s %-14s %-14s %s\n' 任务 状态 开始 结束 说明
  while IFS='|' read -r n g dep desc cmd; do
    st=$(state "$n"); t0=$(cat "$S/$n.start" 2>/dev/null || echo -); t1=$(cat "$S/$n.end" 2>/dev/null || echo -)
    [ "$st" = 运行中 ] && st="$st(GPU $(cat "$S/$n.gpus" 2>/dev/null))"
    printf '%-22s %-6s %-14s %-14s %s\n' "$n" "$st" "$t0" "$t1" "$desc"
  done < <(jobs_list)
  if [ -f "$PIDF" ] && kill -0 "$(cat "$PIDF")" 2>/dev/null; then echo "排队程序：运行中"; else echo "排队程序：没有运行（bash server_kit/queue.sh 启动）"; fi
  echo; echo "===== 已有结果 ====="
  for f in out/two_speaker_server*.txt out/ipdnet2*redecide.txt out/meeting_compare.txt ../earbud_ssl/out/earbud_v4.txt ../earbud_ssl/out/earbud_cam.txt ../earbud_ssl/out/earbud_onset.txt ../earbud_ssl/out/scene60_net.txt; do
    [ -f "$f" ] && { echo "--- $f"; cat "$f"; }
  done
  exit 0 ;;
retry)
  [ -n "${2:-}" ] || { echo "用法：bash server_kit/queue.sh retry 名称"; exit 1; }
  rm -f "$S/$2".{rc,pid,gpus,start,end}; echo "$2 已重新排队"; exit 0 ;;
stop)
  if [ -f "$PIDF" ] && kill -0 "$(cat "$PIDF")" 2>/dev/null; then kill "$(cat "$PIDF")" && echo "排队程序已停（已开始的任务继续跑完）"; else echo "排队程序没有运行"; fi
  exit 0 ;;
start) ;;
*) echo "用法：bash server_kit/queue.sh [status|retry 名称|stop]"; exit 1 ;;
esac

if [ "${_QUEUE_INNER:-0}" != "1" ]; then
  if [ -f "$PIDF" ] && kill -0 "$(cat "$PIDF")" 2>/dev/null; then echo "排队程序已在运行（进程 $(cat "$PIDF")）。看状态：bash server_kit/queue.sh status"; exit 0; fi
  _QUEUE_INNER=1 setsid nohup bash "$0" start >> "$LOG" 2>&1 < /dev/null &
  echo $! > "$PIDF"
  echo "排队程序已在后台启动（进程 $!）。看状态：bash server_kit/queue.sh status"
  exit 0
fi

log "排队程序启动：$Q；每 ${POLL}s 检查一次；给别人留 ${KEEP_FREE} 块 GPU"
while true; do
  blocked=0                                   # 前面有任务在等 GPU 时，后面要 GPU 的任务不插队
  while IFS='|' read -r n g dep desc cmd; do
    st=$(state "$n")
    if [ "$st" = 中断 ]; then sleep 2; [ -f "$S/$n.rc" ] && continue; echo 中断 > "$S/$n.rc"; date '+%m-%d %H:%M' > "$S/$n.end"; log "$n 中断（进程已不在）"; continue; fi
    [ "$st" = 等待 ] || continue
    ok=1
    for d in ${dep//,/ }; do
      ds=$(state "$d")
      case "$ds" in
        完成) ;;
        失败|跳过|中断) echo 跳过 > "$S/$n.rc"; date '+%m-%d %H:%M' > "$S/$n.end"; log "$n 跳过：依赖 $d $ds"; ok=0; break ;;
        *) ok=0 ;;
      esac
    done
    [ "$ok" = 1 ] || continue
    pick=""
    if [ "$g" -gt 0 ]; then
      [ "$blocked" = 1 ] && continue
      mapfile -t free < <(comm -23 <(idle_gpus | sort) <(reserved | sort))
      if [ $(( ${#free[@]} - KEEP_FREE )) -lt "$g" ]; then blocked=1; continue; fi
      pick=$(printf '%s\n' "${free[@]}" | sort -n | head -n "$g" | tr '\n' ' ' | sed 's/ $//')
    fi
    echo "$pick" > "$S/$n.gpus"; date '+%m-%d %H:%M' > "$S/$n.start"
    GPUS="$pick" CUDA_VISIBLE_DEVICES="${pick// /,}" _SSL_INNER=1 JOB_CMD="$cmd" JOB_RC="$S/$n.rc" JOB_END="$S/$n.end" \
      setsid nohup bash -c '( eval "$JOB_CMD" ); rc=$?; date "+%m-%d %H:%M" > "$JOB_END"; echo $rc > "$JOB_RC"' > "work/logs/queue_$n.log" 2>&1 < /dev/null &
    echo $! > "$S/$n.pid"
    log "开始 $n（GPU ${pick:-无}）：$desc    日志 work/logs/queue_$n.log"
  done < <(jobs_list)
  for f in "$S"/*.rc; do                       # 报告刚结束的任务
    [ -f "$f" ] || continue; n=$(basename "$f" .rc)
    [ -f "$S/$n.reported" ] || { log "结束 $n：$(state "$n")（返回 $(cat "$f")）"; touch "$S/$n.reported"; }
  done
  sleep "$POLL"
done
