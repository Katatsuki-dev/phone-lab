#!/bin/bash
# browser_ok.sh —— 新浏览器装完后的验收，一条命令看四件事
# 用法：bash /root/tools/browser_ok.sh [包名]
#   默认 org.cromite.cromite
# 退出码：0 全部通过 · 1 没装 · 2 装了但调试口没开 · 3 调试口开了但连不通

set -uo pipefail
PKG=${1:-org.cromite.cromite}
ADB="adb -s ${ANDROID_SERIAL:-emulator-5554}"

echo "== 1. 是否装了 =="
if ! $ADB shell pm list packages 2>/dev/null | grep -q "^package:${PKG}$"; then
  echo "没装：$PKG 不在包列表里"
  echo "（装全新 App 必须人工点一次安装，这是系统规则）"
  exit 1
fi
VER=$($ADB shell dumpsys package "$PKG" 2>/dev/null | grep -m1 versionName | tr -d '\r')
echo "已装 $PKG  $VER"

echo "== 2. 有没有调试口 =="
SOCK=$($ADB shell cat /proc/net/unix 2>/dev/null | grep -oE '@[A-Za-z0-9_]*devtools_remote[A-Za-z0-9_]*' | tr -d '@' | sort -u)
if [ -z "$SOCK" ]; then
  echo "没有任何 devtools socket —— 该构建把远程调试关掉了"
  echo "结论：这个浏览器不能做自动化，退回自带 com.android.browser"
  exit 2
fi
echo "找到的 socket："
echo "$SOCK" | sed 's/^/  /'

echo "== 3. 连不连得上 =="
if bash /root/tools/cdp.py setup "$PKG" 2>&1; then :; fi
VERINFO=$(bash /root/tools/cdp.py eval '1+1' 2>/dev/null | tr -d '[:space:]')
if [ "$VERINFO" != "2" ]; then
  echo "CDP 连上了但执行 JS 失败"
  exit 3
fi
echo "CDP 可执行 JS（1+1=2）"

echo "== 4. 读一次页面 =="
$ADB shell am start -a android.intent.action.VIEW -d "about:blank" "$PKG" >/dev/null 2>&1
sleep 3
T=$(bash /root/tools/cdp.py eval 'location.href' 2>/dev/null)
echo "当前页面：$T"

echo
echo "全部通过。可以停用自带浏览器了（可逆）："
echo "  $ADB shell pm disable-user --user 0 com.android.browser"
echo "恢复："
echo "  $ADB shell pm enable com.android.browser"
