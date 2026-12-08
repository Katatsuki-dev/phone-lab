#!/usr/bin/env bash
# 本地心跳：纯本地自检，不调模型、不花钱。异常才写告警文件。
# 环境变量：PLAB_DATA 数据目录（默认 ~/.phone-lab）· PLAB_MEM_MB 内存下限（1500）
#           PLAB_DISK_GB 磁盘下限（3）· PLAB_PORTS 要探的端口（如 "8892 8901"）
set -uo pipefail
DATA="${PLAB_DATA:-$HOME/.phone-lab}"
MEM_MIN="${PLAB_MEM_MB:-1500}"; DISK_MIN="${PLAB_DISK_GB:-3}"; PORTS="${PLAB_PORTS:-}"
mkdir -p "$DATA/log"
LOG="$DATA/log/heartbeat.log"; STATE="$DATA/HEARTBEAT.md"
TS=$(date '+%F %T'); ALERTS=()
mem=$(awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo 2>/dev/null || echo 99999)
[ "${mem:-99999}" -lt "$MEM_MIN" ] && ALERTS+=("可用内存 ${mem} MB < ${MEM_MIN}")
disk=$(df -Pk "$DATA" | awk 'NR==2{print int($4/1048576)}')
[ "${disk:-99}" -lt "$DISK_MIN" ] && ALERTS+=("磁盘只剩 ${disk}G < ${DISK_MIN}G")
leak=$(ps -eo etimes,args 2>/dev/null | awk '/screenrecord/ && !/awk/ && $1>120' | wc -l)
[ "$leak" -gt 0 ] && ALERTS+=("screenrecord 泄漏 ${leak} 个")
for p in $PORTS; do
  code=$(curl -s -o /dev/null -m 3 -w '%{http_code}' "http://127.0.0.1:$p/" 2>/dev/null || echo 000)
  [ "$code" = "000" ] && ALERTS+=("端口 $p 无响应")
done
printf '%s mem=%sMB disk=%sG leak=%s alerts=%s\n' "$TS" "$mem" "$disk" "$leak" "${#ALERTS[@]}" >> "$LOG"
if [ ${#ALERTS[@]} -gt 0 ]; then
  { printf '# 心跳告警 %s\n\n' "$TS"; printf -- '- %s\n' "${ALERTS[@]}"; } > "$STATE"
  echo "ALERT: ${ALERTS[*]}"
else
  printf '# 心跳正常 %s\n\n内存 %s MB · 磁盘 %sG · 无进程泄漏\n' "$TS" "$mem" "$disk" > "$STATE"
  echo "OK mem=${mem}MB disk=${disk}G"
fi
