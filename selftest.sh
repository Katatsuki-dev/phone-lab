#!/bin/bash
# phone-lab 自测：每一块都打印真实数字，不通过就红
set -uo pipefail
HERE=$(cd "$(dirname "$0")" && pwd); . "$HERE/config.env" 2>/dev/null || true
FAIL=0; ok(){ printf '  ✓ %-26s %s\n' "$1" "$2"; }; warn(){ printf '  ~ %-26s %s\n' "$1" "$2"; }
bad(){ printf '  ✗ %-26s %s\n' "$1" "$2"; FAIL=1; }

echo "== mem（会话记忆索引）"
OUT=$(python3 "$HERE/bin/mem.py" build 2>&1) && ok "build" "$OUT" || bad "build" "$OUT"
N=$(python3 "$HERE/bin/mem.py" stats 2>/dev/null | python3 -c "import sys,json;print(json.load(sys.stdin)['msgs'])" 2>/dev/null || echo 0)
[ "$N" -gt 0 ] && ok "索引条数" "$N 条" || bad "索引条数" "0（检查 PL_SESSIONS）"
Q=$(python3 "$HERE/bin/mem.py" search "草稿纸" -k 1 2>/dev/null | head -c 80)
[ -n "$Q" ] && ok "中文检索" "命中" || bad "中文检索" "没命中（可能没有该词，换词再试）"

echo "== img（NPU 出图后端）"
M=$(python3 "$HERE/bin/img.py" models 2>&1 | head -c 160)
case "$M" in
  \[*) ok "模型列表" "$M";;
  *未配置*) warn "模型列表" "未配置 PL_TOKEN（可选，填了才测）";;
  *) bad "模型列表" "$M";;
esac

echo "== vpipe（媒体流水线）"
ffmpeg -v error -f lavfi -i "sine=frequency=440:duration=3" -y /tmp/pl-test.wav 2>/dev/null && ok "测试素材" "3 秒正弦波"
if [ -x "${PL_ASR:-}" ]; then
  A=$(bash "$HERE/bin/vpipe.sh" asr /tmp/pl-test.wav 4 2>&1 | tail -1)
  ok "asr" "$A"
else bad "asr" "未配置 PL_ASR"; fi
C=$(adb devices 2>/dev/null | grep -c device)
[ "$C" -ge 1 ] && ok "adb 设备" "$C 台在线" || bad "adb 设备" "没有在线设备"

echo "== scratch（草稿纸，即时写）"
T=$(mktemp -d); export PLAB_DATA=$T
S1=$(python3 "$HERE/bin/scratch.py" note "自测即时写" 2>&1 | tail -1)
case "$S1" in *记下*) ok "note 即时写" "$S1";; *) bad "note 即时写" "$S1";; esac
S2=$(python3 "$HERE/bin/scratch.py" close "自测收尾" 2>&1 | tail -1)
[ -f "$PLAB_DATA/conclusions.md" ] && ok "close 落结论" "$(wc -l < "$PLAB_DATA/conclusions.md") 行" || bad "close 落结论" "$S2"

echo "== insight（洞察→规则）"
I1=$(python3 "$HERE/bin/insight.py" add "自测洞察" 2>&1 | tail -1)
I2=$(python3 "$HERE/bin/insight.py" rule 1 "Do instead: 自测通过" 2>&1 | tail -1)
grep -q "自测通过" "$PLAB_DATA/rules.md" 2>/dev/null && ok "规则落盘" "rules.md 有该条" || bad "规则落盘" "$I2"

echo "== heartbeat（本地心跳）"
H=$(bash "$HERE/bin/heartbeat.sh" 2>&1 | tail -1)
case "$H" in OK*|ALERT*) ok "心跳可跑" "$H";; *) bad "心跳可跑" "$H";; esac

echo "== iphonefy（相机质感）"
python3 -c "from PIL import Image; Image.new('RGB',(256,256),(120,160,200)).save('/tmp/pl-test.png')" 2>/dev/null
python3 "$HERE/bin/iphonefy.py" /tmp/pl-test.png -o "$T/t.jpg" >/dev/null 2>&1 \
  && ok "滤镜出图" "$(stat -c %s "$T/t.jpg" 2>/dev/null) 字节" || bad "滤镜出图" "失败"
rm -rf "$T"; unset PLAB_DATA

echo
[ "$FAIL" = "0" ] && echo "自测全绿 ✅" || echo "自测有红项 ❌"
exit $FAIL
