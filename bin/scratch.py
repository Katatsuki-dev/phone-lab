#!/usr/bin/env python3
"""草稿纸：把长活的过程放进本地 md，不进上下文。

用法:
  scratch.py new 任务名 "第一条"   开一张
  scratch.py note "一句话"          即时写（没有草稿会自动开）
  scratch.py log "试了 A，不行"     记过程
  scratch.py show / list           看
  scratch.py close "结论"           收尾：结论进 conclusions.md，草稿归档

数据目录：$PLAB_DATA（默认 ~/.phone-lab）
"""
import argparse, datetime, os, sys

DATA = os.environ.get('PLAB_DATA') or os.path.expanduser('~/.phone-lab')
SCRATCH = os.path.join(DATA, 'scratch')
ARCHIVE = os.path.join(SCRATCH, 'archive')
CURRENT = os.path.join(SCRATCH, '.current')
CONCLUSIONS = os.path.join(DATA, 'conclusions.md')


def ensure():
    os.makedirs(ARCHIVE, exist_ok=True)


def cur():
    ensure()
    if os.path.exists(CURRENT):
        n = open(CURRENT).read().strip()
        if n:
            return n
    n = 'tmp-' + datetime.datetime.now().strftime('%m%d-%H%M')
    new(n)
    return n


def path(n):
    return os.path.join(SCRATCH, n + '.md')


def new(name, first=None):
    ensure()
    p = path(name)
    if not os.path.exists(p):
        open(p, 'w').write(f'# 草稿：{name}\n\n开始于 {datetime.datetime.now():%Y-%m-%d %H:%M}\n\n## 过程\n\n')
    open(CURRENT, 'w').write(name)
    print(f'草稿：{p}')
    if first:
        log(first)


def log(text):
    n = cur()
    with open(path(n), 'a') as f:
        f.write(f'- [{datetime.datetime.now():%H:%M}] {text}\n')
    print('记下了。')


def show():
    print(open(path(cur())).read())


def ls():
    ensure()
    for f in sorted(os.listdir(SCRATCH)):
        if f.endswith('.md'):
            print(' ', f[:-3])


def close(conclusion):
    n = cur()
    p = path(n)
    os.makedirs(os.path.dirname(CONCLUSIONS), exist_ok=True)
    with open(CONCLUSIONS, 'a') as f:
        f.write(f'- [{datetime.datetime.now():%Y-%m-%d}] **{n}** — {conclusion}\n')
    body = open(p).read()
    open(os.path.join(ARCHIVE, f'{n}.md'), 'w').write(body)
    os.remove(p)
    open(CURRENT, 'w').write('')
    print(f'结论已记；草稿归档到 {ARCHIVE}/{n}.md')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest='c', required=True)
    a = sub.add_parser('new'); a.add_argument('name'); a.add_argument('first', nargs='?')
    for n in ('note', 'log'):
        x = sub.add_parser(n); x.add_argument('text')
    sub.add_parser('show'); sub.add_parser('list')
    c = sub.add_parser('close'); c.add_argument('conclusion')
    v = ap.parse_args()
    {'new': lambda: new(v.name, v.first), 'note': lambda: log(v.text), 'log': lambda: log(v.text),
     'show': show, 'list': ls, 'close': lambda: close(v.conclusion)}[v.c]()
