#!/usr/bin/env python3
"""phone-lab · mem —— 本地会话记忆索引（SQLite FTS5，trigram 分词，中文可搜）

不联网、不起服务。只读会话文件，建索引到 PL_MEMDB。

用法:
  mem.py build [--only 会话名片段] [--sidlist 文件]
  mem.py search "词" [-k 8] [-s 会话片段] [-r 我|AI]
  mem.py latest [-n 20] [-s 会话片段]
  mem.py stats
"""
import re, argparse, glob, json, os, sqlite3, subprocess, sys, time

SESS = os.environ.get('PL_SESSIONS', os.path.expanduser('~/.dsh/sessions'))
DB = os.environ.get('PL_MEMDB') or os.environ.get('MEM_DB') or os.path.expanduser('~/.dsh/mem/phone-lab.sqlite')
NOISE = ('<system-reminder>', 'Current runtime context', 'Time sampled',
         'A skill is a reusable', '<available_skills>',
         'This is an automatically generated checkpoint')
SNIP = 240
CJK = re.compile(r'([\u4e00-\u9fff])')

def cjk_space(s):
    """把中文逐字拆开，解决 trigram 把整句当短语、2 字词搜不到的问题。"""
    return ' '.join(CJK.sub(r' \1 ', s or '').split())



def conn():
    os.makedirs(os.path.dirname(DB) or '.', exist_ok=True)
    c = sqlite3.connect(DB)
    c.execute('PRAGMA journal_mode=WAL')
    c.executescript("""
    CREATE TABLE IF NOT EXISTS files(path TEXT PRIMARY KEY, mtime REAL, size INT, sid TEXT);
    CREATE TABLE IF NOT EXISTS msgs(rid INTEGER PRIMARY KEY AUTOINCREMENT, sid TEXT, seq REAL, role TEXT, t REAL, body TEXT);
    CREATE VIRTUAL TABLE IF NOT EXISTS fts USING fts5(body_ix, tokenize='unicode61');
    CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY, v TEXT);
    """)
    return c


def text_of(d):
    m = d.get('message') if isinstance(d.get('message'), dict) else None
    cands = [d.get('text'), (m or {}).get('text')]
    for src in (d.get('content'), (m or {}).get('content')):
        if isinstance(src, list):
            parts = [x.get('text') or '' for x in src
                     if isinstance(x, dict) and (x.get('type') in (None, 'text') or x.get('text'))]
            if any(parts):
                cands.append(''.join(parts))
    return max((c for c in cands if isinstance(c, str)), key=len, default='').strip()


def build(full=False, only=None, sidlist=None):
    c = conn()
    if full:
        c.execute('DELETE FROM msgs'); c.execute('DELETE FROM fts'); c.execute('DELETE FROM files')
    pat = os.path.join(SESS, '*', f'*{only}*', 'session*.jsonl.zstd') if only else os.path.join(SESS, '*', '*', 'session*.jsonl.zstd')
    files = glob.glob(pat)
    if sidlist:
        keep = {l.strip() for l in open(sidlist) if l.strip()}
        files = [f for f in files if os.path.basename(os.path.dirname(f)) in keep]
    have = {p: (m, s) for p, m, s in c.execute('select path,mtime,size from files')}
    n_new = 0
    for f in files:
        try:
            st = os.stat(f)
        except OSError:
            continue
        if not full and f in have and have[f] == (st.st_mtime, st.st_size):
            continue
        sid = os.path.basename(os.path.dirname(f))
        try:
            raw = subprocess.run(['zstd', '-dc', '--', f], capture_output=True, timeout=600).stdout.decode('utf-8', 'replace')
        except Exception:
            continue
        rows = []
        for line in raw.splitlines():
            if '"user/message"' not in line and '"assistant/message"' not in line:
                continue
            try:
                e = json.loads(line)
            except Exception:
                continue
            body = text_of(e.get('data') or {})
            if not body or body.startswith(NOISE):
                continue
            role = '我' if e.get('type', '').endswith('user/message') else 'AI'
            rows.append((sid, float(e.get('seq') or 0), role, float(e.get('time') or 0), body, cjk_space(body)))
        old=[r[0] for r in c.execute('SELECT rid FROM msgs WHERE sid=?', (sid,))]
        for rid in old:
            c.execute('DELETE FROM fts WHERE rowid=?', (rid,))
        c.execute('DELETE FROM msgs WHERE sid=?', (sid,))
        for sid_, seq_, role_, t_, body_, *_ in rows:
            cur=c.execute('INSERT INTO msgs(sid,seq,role,t,body) VALUES(?,?,?,?,?)',(sid_,seq_,role_,t_,body_))
            c.execute('INSERT INTO fts(rowid, body_ix) VALUES(?,?)',(cur.lastrowid, cjk_space(body_)))
        c.execute('INSERT OR REPLACE INTO files(path,mtime,size,sid) VALUES(?,?,?,?)', (f, st.st_mtime, st.st_size, sid))
        n_new += 1
    c.execute("INSERT OR REPLACE INTO meta(k,v) VALUES('built_at',?)", (str(int(time.time())),))
    c.commit()
    n = c.execute('select count(*) from msgs').fetchone()[0]
    return n_new, n


def snip(body, kw=None):
    b = (body or '').replace('\n', ' ').strip()
    if kw:
        i = b.lower().find(kw.lower())
        if i > 60:
            b = '…' + b[max(0, i - 60):]
    return b[:SNIP] + ('…' if len(b) > SNIP else '')


def search(q, k=8, sid=None, role=None):
    c = conn()
    sql = ("select m.sid,m.seq,m.role,m.body from fts f join msgs m on m.rowid=f.rowid where fts match ? ")
    args = ['"%s"' % cjk_space(q).strip()]
    if sid:
        sql += 'and m.sid like ? '; args.append(f'%{sid}%')
    if role:
        sql += 'and m.role=? '; args.append(role)
    sql += 'order by rank limit ?'; args.append(k)
    try:
        rows = c.execute(sql, args).fetchall()
    except sqlite3.OperationalError:
        rows = c.execute(sql, ['"%s"' % cjk_space(q).replace('"', ' ')] + args[1:]).fetchall()
    return [{'sid': s[8:16] if len(s) > 8 else s, 'seq': int(seq), 'role': r, 'text': snip(b, q)}
            for s, seq, r, b in rows]


def latest(sid=None, n=20):
    c = conn()
    if sid:
        rows = c.execute('select sid,seq,role,body from msgs where sid like ? order by seq desc limit ?',
                         (f'%{sid}%', n)).fetchall()
    else:
        rows = c.execute('select sid,seq,role,body from msgs order by t desc limit ?', (n,)).fetchall()
    return [{'sid': s[8:16] if len(s) > 8 else s, 'seq': int(q), 'role': r, 'text': snip(b)}
            for s, q, r, b in reversed(rows)]


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    b = sub.add_parser('build'); b.add_argument('--full', action='store_true'); b.add_argument('--only', default=None); b.add_argument('--sidlist', default=None)
    s = sub.add_parser('search'); s.add_argument('q'); s.add_argument('-k', type=int, default=8); s.add_argument('-s', default=None); s.add_argument('-r', choices=['我', 'AI'], default=None)
    l = sub.add_parser('latest'); l.add_argument('-n', type=int, default=20); l.add_argument('-s', default=None)
    sub.add_parser('stats')
    a = ap.parse_args()
    if a.cmd == 'build':
        new, n = build(a.full, a.only, a.sidlist)
        print(json.dumps({'processed_files': new, 'indexed_msgs': n, 'db': DB}, ensure_ascii=False))
    elif a.cmd == 'search':
        print(json.dumps(search(a.q, a.k, a.s, a.r), ensure_ascii=False, indent=1))
    elif a.cmd == 'latest':
        print(json.dumps(latest(a.s, a.n), ensure_ascii=False, indent=1))
    else:
        c = conn()
        n = c.execute('select count(*) from msgs').fetchone()[0]
        f = c.execute('select count(*) from files').fetchone()[0]
        sz = os.path.getsize(DB) if os.path.exists(DB) else 0
        b0 = c.execute("select v from meta where k='built_at'").fetchone()
        print(json.dumps({'session_files': f, 'msgs': n, 'db_mb': round(sz / 1e6, 1),
                          'built_at': time.strftime('%F %T', time.localtime(int(b0[0]))) if b0 else None},
                         ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
