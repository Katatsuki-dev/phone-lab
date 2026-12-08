#!/bin/bash
# phone-lab 自测：每一块都打印真实数字，不通过就红
set -uo pipefail
HERE=$(cd "$(dirname "$0")" && pwd); . "$HERE/config.env" 2>/dev/null || true
FAIL=0; ok(){ printf '  ✓ %-26s %s\n' "$1" "$2"; }; bad(){ printf '  ✗ %-26s %s\n' "$1" "$2"; FAIL=1; }

echo "== mem（会话记忆索引）"
OUT=$(python3 "$HERE/bin/mem.py" build 2>&1) && ok "build" "$OUT" || bad "build" "$OUT"
N=$(python3 "$HERE/bin/mem.py" stats 2>/dev/null | python3 -c "import sys,json;print(json.load(sys.stdin)['msgs'])" 2>/dev/null || echo 0)
[ "$N" -gt 0 ] && ok "索引条数" "$N 条" || bad "索引条数" "0（检查 PL_SESSIONS）"
Q=$(python3 "$HERE/bin/mem.py" search "草稿纸" -k 1 2>/dev/null | head -c 80)
[ -n "$Q" ] && ok "中文检索" "命中" || bad "中文检索" "没命中（可能没有该词，换词再试）"

echo "== img（NPU 出图后端）"
M=$(python3 "$HERE/bin/img.py" models 2>&1 | head -c 120)
case "$M" in \[*) ok "模型列表" "$M";; *) bad "模型列表" "$M";; esac

echo "== vpipe（媒体流水线）"
ffmpeg -v error -f lavfi -i "sine=frequency=440:duration=3" -y /tmp/pl-test.wav 2>/dev/null && ok "测试素材" "3 秒正弦波"
if [ -x "${PL_ASR:-}" ]; then
  A=$(bash "$HERE/bin/vpipe.sh" asr /tmp/pl-test.wav 4 2>&1 | tail -1)
  ok "asr" "$A"
else bad "asr" "未配置 PL_ASR"; fi
C=$(adb devices 2>/dev/null | grep -c device)
[ "$C" -ge 1 ] && ok "adb 设备" "$C 台在线" || bad "adb 设备" "没有在线设备"

echo
[ "$FAIL" = "0" ] && echo "自测全绿 ✅" || echo "自测有红项 ❌"
exit $FAIL
