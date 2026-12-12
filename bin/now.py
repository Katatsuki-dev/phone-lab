#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""now.py —— 开工第一件事：一条命令知道「我是谁、现在几点、做到哪、下一步、要你决定什么」

为什么有它（2026-12-12）：
  原来 AGENTS 要求开工读八份文件、1032 行（我是谁 / TOOLS / manifest / 开工包 /
  档案·关系 / 发现 / 教训 / 洞察规则），其中三份还在讲已经不存在的工具。
  这份脚本不复制那些内容，只**指路 + 摘最近发生了什么**，把"读八份"降到"读一份 + 按需深挖"。

用法：
  now.py              默认输出（约 25 行）
  now.py --full       连"还挂在"的完整段落一起打
  now.py --check      体检：文档里提到的工具是否真实存在（死链扫描）

退出码：0 正常 / 1 有死链（--check 模式）
"""
import os
import re
import sys
import time

ROOT = "/root"
PAPERS = os.path.join(ROOT, "papers")
TOOLS = os.path.join(ROOT, "tools")


def _read_tail(path, n, max_bytes=400000):
    if not os.path.exists(path):
        return []
    try:
        with open(path, "rb") as f:
            f.seek(0, 2)
            size = f.tell()
            f.seek(max(0, size - max_bytes))
            text = f.read().decode("utf-8", "replace")
    except Exception:
        return []
    lines = [l.rstrip() for l in text.splitlines() if l.strip()]
    return lines[-n:]


def today_log():
    d = time.strftime("%Y-%m-%d")
    p = os.path.join(PAPERS, f"日志-{d}.md")
    if os.path.exists(p):
        return p, _read_tail(p, 3)
    # 退回最近一份日志
    cands = sorted(
        [f for f in os.listdir(PAPERS) if re.match(r"日志-20\d\d-\d\d-\d\d\.md$", f)]
    ) if os.path.isdir(PAPERS) else []
    if cands:
        p = os.path.join(PAPERS, cands[-1])
        return p, _read_tail(p, 3)
    return None, []


def pending_block(full=False):
    """从 当前进度.md 里抓『还挂着 / 卡住 / 待办』那几行"""
    p = os.path.join(PAPERS, "当前进度.md")
    if not os.path.exists(p):
        return []
    lines = _read_tail(p, 4000 if full else 600)
    heads = [i for i, l in enumerate(lines)
             if re.match(r"^#{2,3} .*(还挂着|还挂在|卡住|待办|下一步|remaining)", l)]
    if not heads:
        return []
    start = heads[-1]          # 只认最后一个，最近的
    out = []
    for l in lines[start + 1:]:
        if l.startswith("#"):
            break
        if l.strip().startswith(("-", "*")) or re.match(r"^\d+\.", l.strip()):
            out.append(l.strip())
    return out[:12] if not full else out


def proactive():
    p = os.path.join(PAPERS, "待主动汇报.md")
    if not os.path.exists(p):
        return []
    lines = [l.rstrip() for l in open(p, encoding="utf-8", errors="replace") if l.strip()]
    body = [l for l in lines if not l.startswith("#") and "原队列丢失" not in l and "重建" not in l]
    return body[:5]


def cur_sid():
    d = os.path.join(ROOT, ".dsh", "storages", "session_projcache", "sessions")
    try:
        fs = [os.path.join(d, f) for f in os.listdir(d) if f.startswith("session-") and f.endswith(".json")]
        if not fs:
            return ""
        newest = max(fs, key=os.path.getmtime)
        return os.path.basename(newest)[:-5]
    except Exception:
        return ""


def meminfo():
    try:
        for l in open("/proc/meminfo"):
            if l.startswith("MemAvailable:"):
                return int(l.split()[1]) // 1024
    except Exception:
        pass
    return None


DEAD_SCAN = [
    ("AGENTS 里的工具引用", os.path.join(ROOT, ".dsh", "AGENTS.md")),
]


def check_dead():
    """扫文档里出现的 /root/tools/xxx 与 tools/xxx，看文件在不在"""
    pat = re.compile(r"(?:/root/)?tools/([A-Za-z0-9_.\-]+\.(?:py|sh))")
    bad = {}
    files = [os.path.join(ROOT, ".dsh", "AGENTS.md"),
             os.path.join(PAPERS, "TOOLS.md"),
             os.path.join(TOOLS, "README.md")]
    for f in files:
        if not os.path.exists(f):
            continue
        try:
            text = open(f, encoding="utf-8", errors="replace").read()
        except Exception:
            continue
        for m in set(pat.findall(text)):
            if os.path.exists(os.path.join(TOOLS, m)):
                continue
            if os.path.exists(os.path.join(PAPERS, "tools", m)):
                continue
            if os.path.exists(os.path.join(ROOT, "phone-lab", "bin", m)):
                continue
            bad.setdefault(m, []).append(os.path.basename(f))
    return bad


def main():
    full = "--full" in sys.argv
    if "--check" in sys.argv:
        bad = check_dead()
        if not bad:
            print("没有死链：文档里提到的 tools/ 脚本都存在")
            return 0
        print(f"发现 {len(bad)} 个死链（文档提到、磁盘上没有）：")
        for name, where in sorted(bad.items()):
            print(f"  {name:28s} ← {', '.join(sorted(set(where)))}")
        return 1

    print("=" * 46)
    print(f"现在　　{time.strftime('%Y-%m-%d %H:%M')}　（会话 {cur_sid().replace('session-','')[:8] or '未识别'}）")
    m = meminfo()
    if m:
        warn = "  ⚠ 低于 2.5G，别起重活" if m < 2500 else ""
        print(f"内存　　{m} MB 可用{warn}")
    print("=" * 46)

    lp, tail = today_log()
    print("\n▍最近做了什么")
    if tail:
        for l in tail:
            print("  " + l[:150])
        print(f"  （出自 {os.path.basename(lp)}）")
    else:
        print("  （今天还没有日志）")

    blk = pending_block(full)
    print("\n▍还挂着 / 下一步")
    if blk:
        for l in blk:
            print("  " + l[:150])
    else:
        print("  （当前进度里没写；去 papers/当前进度.md 末尾补上）")

    q = proactive()
    print("\n▍要你决定的")
    if q:
        for l in q:
            print("  " + l[:150])
    else:
        print("  无")

    print("\n▍深挖（按需，不要一次全读）")
    print("  papers/我是谁.md        底线与习惯（真正的宪法）")
    print("  papers/教训.md          踩过的坑（动手前对着看）")
    print("  tools/now.py --check    文档里有没有指向不存在的工具")
    print("=" * 46)


if __name__ == "__main__":
    sys.exit(main())
