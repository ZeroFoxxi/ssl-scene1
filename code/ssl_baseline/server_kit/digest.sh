#!/usr/bin/env bash
# 等列出的排队任务都结束（成功、失败或跳过都算），把各项结果汇总到一个文件，回来后只看这一个。
#   在 code/ssl_baseline 下运行：bash server_kit/digest.sh      结果：out/summary_1224.txt
cd "$(dirname "$0")/.."
TASKS=${TASKS:-"earbud_video earbud_onset earbud_v5_fusion earbud_video_v5 earbud_look earbud_120k ipdnet2_small_e60 small_e60_summary ipdnet2_tiny_e60_s23 tiny_e60_4seed_summary ipdnet2_small_e60_s23 small_e60_4seed_summary"}
OUT=${OUT:-out/summary_1224.txt}; MAX_H=${MAX_H:-96}; w=0
while :; do
  left=""; for t in $TASKS; do [ -f "work/queue/$t.rc" ] || left="$left $t"; done
  [ -z "$left" ] && break
  [ "$w" -ge $((MAX_H * 3600)) ] && break
  sleep 600; w=$((w + 600))
done
E=../earbud_ssl/out
{
  echo "汇总时间：$(date '+%m-%d %H:%M')；还没结束的任务：${left:-无}"
  echo
  bash server_kit/queue.sh status 2>/dev/null | awk '/===== 已有结果/ {exit} {print}'
  for f in $E/scene60_net.txt $E/earbud_onset.txt $E/earbud_v5.txt $E/scene60_net_v5.txt $E/scene60_net_look.txt $E/earbud_120k.txt \
           out/ipdnet2_small_e60_redecide.txt out/ipdnet2_tiny_e60_4seed_redecide.txt out/ipdnet2_small_e60_4seed_redecide.txt out/meeting_compare.txt; do
    echo; echo "===== ${f#../}"; if [ -f "$f" ]; then cat "$f"; else echo "（没有生成）"; fi
  done
  echo; echo "===== 画图数据表（每个约 6 KB，回来后逐个贴回）"; ls $E/*_rows_*.csv 2>/dev/null
  echo; echo "===== 演示视频（在服务器上）"; ls $E/*_video_*.mp4 $E/*_video_*.gif 2>/dev/null
  echo; echo "===== 声音文件左右声道 RMS（重建视频时核对用）"
  for f in $E/*_audio_*.wav; do [ -f "$f" ] && python3 -c "import sys,wave,numpy as np; w=wave.open(sys.argv[1]); x=np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,2)/32767.0; print(sys.argv[1].split('/')[-1], ','.join(f'{v:.5f}' for v in np.sqrt((x**2).mean(0))))" "$f"; done
} > "$OUT" 2>&1
echo "已写入 $OUT"
