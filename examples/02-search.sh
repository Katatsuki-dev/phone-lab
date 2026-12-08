#!/bin/bash
# 最小检索示例：一句中文 → 历史会话里最相关的 5 条
# 用法: bash examples/02-search.sh "草稿纸"
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
Q="${1:-草稿纸}"
[ -f "$ROOT/config.env" ] && . "$ROOT/config.env"

# 库还不存在就先建一次（之后是增量的）
[ -f "${PL_MEMDB:-$HOME/.dsh/mem/phone-lab.sqlite}" ] || python3 "$ROOT/bin/mem.py" build >/dev/null

python3 "$ROOT/bin/mem.py" search "$Q" -k 5
