#!/usr/bin/env bash
# 每小时把当前进度和 12-24 以来的新结果汇总到一个文件；排队清单里的任务全部结束后写最后一次并退出。
#   在 code/ssl_baseline 下运行：bash server_kit/digest_all.sh      结果：out/summary_weekend.txt
cd "$(dirname "$0")/.."
OUT=${OUT:-out/summary_weekend.txt}; SINCE=${SINCE:-"2026-12-24 12:00"}; MAX_H=${MAX_H:-168}; Q=server_kit/queue.txt; E=../earbud_ssl/out
snap() {
  {
    echo "汇总时间：$(date '+%m-%d %H:%M')；还没结束的任务：${1:-无}"
    echo "硬盘剩余：$(df -Ph work | awk 'NR==2 {print $4}')；可用内存：$(awk '/MemAvailable/ {print int($2 / 1048576)}' /proc/meminfo) GB"
    echo
    bash server_kit/queue.sh status 2>/dev/null | awk '/===== 已有结果/ {exit} {print}'
    for f in $(find out $E -maxdepth 1 -name '*.txt' -newermt "$SINCE" ! -name 'summary_*' 2>/dev/null | sort); do
      echo; echo "===== ${f#../}"; cat "$f"
    done
    echo; echo "===== 画图数据表（每个约 6 KB，回来后逐个贴回）"; ls $E/*_rows_*.csv 2>/dev/null
    echo; echo "===== 图和视频（在服务器上）"; ls $E/scene60_net*.png $E/*_video_*.mp4 $E/*_video_*.gif 2>/dev/null
    echo; echo "===== 声音文件左右声道 RMS（重建视频时核对用）"
    for f in $E/*_audio_*.wav; do [ -f "$f" ] && python3 -c "import sys,wave,numpy as np; w=wave.open(sys.argv[1]); x=np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,2)/32767.0; print(sys.argv[1].split('/')[-1], ','.join(f'{v:.5f}' for v in np.sqrt((x**2).mean(0))))" "$f"; done
    echo; echo "===== 失败任务的日志最后 15 行"
    for r in work/queue/*.rc; do
      n=$(basename "$r" .rc); c=$(cat "$r")
      case "$c" in 0|跳过) ;; *) [ "$(find "$r" -newermt "$SINCE" 2>/dev/null)" ] && { echo "--- $n（返回 $c）"; tail -15 "work/logs/queue_$n.log" 2>/dev/null; } ;; esac
    done
  } > "$OUT.tmp" 2>&1 && mv "$OUT.tmp" "$OUT"
}
w=0
while :; do
  left=""
  for n in $(grep -v '^#' "$Q" | cut -d'|' -f1 | grep -v '^digest' | grep -v '^$'); do [ -f "work/queue/$n.rc" ] || left="$left $n"; done
  snap "$left"
  [ -z "$left" ] && break
  [ "$w" -ge $((MAX_H * 3600)) ] && break
  sleep 3600; w=$((w + 3600))
done
echo "已写入 $OUT"
