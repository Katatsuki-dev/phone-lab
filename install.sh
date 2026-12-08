#!/bin/bash
# phone-lab 安装：检查依赖 → 生成 config.env → 链接命令到 ~/.local/bin
set -uo pipefail
HERE=$(cd "$(dirname "$0")" && pwd); FAIL=0
say(){ printf '%-28s %s\n' "$1" "$2"; }

echo "== 1/4 依赖检查"
for c in python3 ffmpeg zstd adb; do
  if command -v "$c" >/dev/null 2>&1; then say "$c" "OK $(command -v $c)"; else say "$c" "缺（需要装）"; FAIL=1; fi
done
python3 - <<'PY' || FAIL=1
import sqlite3,sys
ok = sqlite3.sqlite_version_info >= (3,34,0)
print("%-28s %s"%("sqlite FTS5 trigram","OK %s"%sqlite3.sqlite_version if ok else "版本过低（需 ≥3.34）"))
sys.exit(0 if ok else 1)
PY

echo "== 2/4 配置"
if [ -f "$HERE/config.env" ]; then say "config.env" "已存在，保留不动"
else cp "$HERE/config.env.example" "$HERE/config.env"; say "config.env" "已生成，按需改 PL_TOKEN / PL_SERIAL"; fi
. "$HERE/config.env"

echo "== 3/4 命令链接"
mkdir -p "$HOME/.local/bin"
for t in mem img vpipe; do
  ln -sfn "$HERE/bin/$([ $t = vpipe ] && echo vpipe.sh || echo $t.py)" "$HOME/.local/bin/pl-$t"
done
say "pl-mem / pl-img / pl-vpipe" "→ $HOME/.local/bin"
case ":$PATH:" in *":$HOME/.local/bin:"*) say "PATH" "已包含";; *) say "PATH" "请把 ~/.local/bin 加进 PATH";; esac

echo "== 4/4 存储与索引"
python3 - <<PY
import os,sqlite3
db=os.path.expanduser("$PL_MEMDB"); os.makedirs(os.path.dirname(db),exist_ok=True)
c=sqlite3.connect(db); c.execute("create table if not exists meta(k text primary key,v text)"); c.commit()
print("%-28s %s"%("索引库",db))
PY
[ "$FAIL" = "0" ] && echo "安装完成：下一步 bash selftest.sh" || echo "有缺项，先补齐再跑 selftest.sh"
exit $FAIL
