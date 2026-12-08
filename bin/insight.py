#!/usr/bin/env python3
"""洞察必须落成规则：想法不进上下文，只进文件；只有"规则"会被下次开工读到。

用法:
  insight.py add "发现 X 会这样"          记一条洞察（进 insights.md）
  insight.py rule 3 "下次先做 Y"          变成规则（进 rules.md），并标记已吸收
  insight.py list                         看还没消化的

数据目录：$PLAB_DATA（默认 ~/.phone-lab）
"""
import argparse, datetime, os, re

DATA = os.environ.get('PLAB_DATA') or os.path.expanduser('~/.phone-lab')
PENDING = os.path.join(DATA, 'insights.md')
RULES = os.path.join(DATA, 'rules.md')
HDR = '# 待消化洞察\n\n> 每条洞察都必须变成一条规则，否则不算吸收。\n\n'
RHDR = '# 洞察规则（开工必读）\n\n> 每条都是可执行动作。\n\n'


def load():
    os.makedirs(os.path.dirname(PENDING), exist_ok=True)
    if not os.path.exists(PENDING):
        open(PENDING, 'w').write(HDR)
    return open(PENDING).read()


def add(text):
    s = load().rstrip() + '\n'
    n = len(re.findall(r'^- \[', s, re.M)) + 1
    s += f'- [{datetime.date.today()}] **{n}.** {text}\n'
    open(PENDING, 'w').write(s)
    print(f'洞察 #{n}：{text}')


def rule(idx, do):
    s = load(); lines = s.splitlines(); hit = None
    for i, l in enumerate(lines):
        if re.match(rf'^- \[.*\] \*\*{idx}\.\*\*', l):
            hit = i; break
    if hit is None:
        print(f'没有洞察 #{idx}'); return
    text = re.sub(r'^- \[[^\]]*\] \*\*\d+\.\*\* ', '', lines[hit])
    lines[hit] += '  → **已吸收**'
    open(PENDING, 'w').write('\n'.join(lines) + '\n')
    r = RHDR if not os.path.exists(RULES) else open(RULES).read().rstrip() + '\n'
    r += f'\n## {idx}. [{datetime.date.today()}] {text[:60]}\n{do}\n'
    open(RULES, 'w').write(r)
    print(f'规则 #{idx}：{do}')


def ls():
    pend = [l for l in load().splitlines() if re.match(r'^- \[', l) and '已吸收' not in l]
    print(f'待消化 {len(pend)} 条' if pend else '没有待消化洞察')
    for l in pend:
        print(' ', l)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest='c', required=True)
    a = sub.add_parser('add'); a.add_argument('text')
    r = sub.add_parser('rule'); r.add_argument('idx', type=int); r.add_argument('do')
    sub.add_parser('list')
    v = ap.parse_args()
    {'add': lambda: add(v.text), 'rule': lambda: rule(v.idx, v.do), 'list': ls}[v.c]()
