#!/bin/bash
# phone-lab · vpipe —— 媒体流水线（VPU 转码 / 抽帧 / 转写 / 超分）
# 依赖 config.env 里的 PL_SERIAL / PL_SHRINK / PL_ASR / PL_LOCAL
set -uo pipefail
HERE=$(cd "$(dirname "$0")/.." && pwd)
[ -f "$HERE/config.env" ] && . "$HERE/config.env"
export ANDROID_SERIAL="${PL_SERIAL:-$ANDROID_SERIAL}"
cmd="${1:-}"; shift || true
case "$cmd" in
  shrink) IN="${1:?用法: vpipe shrink <视频> [高度]}"; H="${2:-480}"
          [ -x "${PL_SHRINK:-}" ] || { echo "未配置 PL_SHRINK（视频转码脚本）"; exit 2; }
          exec sh "$PL_SHRINK" "$IN" "" "$H" ;;
  asr)    IN="${1:?用法: vpipe asr <文件> [线程]}"; T="${2:-6}"
          [ -x "${PL_ASR:-}" ] || { echo "未配置 PL_ASR（转写脚本）"; exit 2; }
          exec bash "$PL_ASR" "$IN" "$T" ;;
  frames) IN="${1:?用法: vpipe frames <视频> [目录]}"; D="${2:-frames}"
          mkdir -p "$D"; ffmpeg -v error -i "$IN" -vf "fps=2,scale=320:-1" "$D/f_%05d.jpg" -y
          echo "$(ls "$D" | wc -l) 帧 → $D" ;;
  up)     exec "$HERE/bin/img.py" up "$@" ;;
  status) for u in "${PL_LOCAL:-http://127.0.0.1:8081}/health" "${PL_TXT2IMG%%/sdapi*}"; do
            printf '%-42s %s\n' "$u" "$(curl -s -o /dev/null -m 4 -w '%{http_code}' "$u" || echo 000)"; done
          adb devices | tail -n +2 ;;
  *) echo "用法: vpipe {shrink|asr|frames|up|status} ..."; exit 64 ;;
esac
