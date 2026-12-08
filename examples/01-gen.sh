#!/bin/bash
# 最小出图示例：一句提示词 → 一张 512×512 的图
# 用法: bash examples/01-gen.sh "a red apple on a wooden table"
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
PROMPT="${1:-a red apple on a wooden table, soft light}"
[ -f "$ROOT/config.env" ] && . "$ROOT/config.env"

python3 "$ROOT/bin/img.py" gen "$PROMPT" --size 512 --steps 20 -o "$ROOT/out"
echo "图片在: $ROOT/out"
