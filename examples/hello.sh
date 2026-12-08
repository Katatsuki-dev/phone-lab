#!/bin/bash
# 最小示例：一条检索 + 一条出图，粘进终端就能跑
set -e
echo "== 1/2 检索本文（索引里应有 quickstart 相关记录）"
pl-mem search "quickstart" -k 2 || true
echo "== 2/2 出一张小图（512×512，24 步）"
pl-img gen "a quiet desk lamp on a wooden table, soft light, photo" --size 512 --steps 24 -o /tmp/pl-example
ls -la /tmp/pl-example | tail -2
