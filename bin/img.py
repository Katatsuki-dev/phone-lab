#!/usr/bin/env python3
"""phone-lab · img —— 走手机 NPU 后端出图 / 超分（A1111 兼容口，本地 HTTP）

用法:
  img.py gen "提示词" [-n 1] [--size 512] [--steps 30] [--cfg 7] [--seed -1] [-o 目录]
  img.py models
  img.py up <图片> [--out x.png]      # 需要 Local Dream 后端（PL_LOCAL）
"""
import argparse, base64, json, os, sys, time, urllib.request

URL = os.environ.get('PL_TXT2IMG', 'http://127.0.0.1:18820/sdapi/v1/txt2img')
TOKEN = os.environ.get('PL_TOKEN', '')
LOCAL = os.environ.get('PL_LOCAL', 'http://127.0.0.1:8081')
BASE = URL.split('/sdapi')[0]
NEG = ('worst quality, low quality, lowres, bad anatomy, bad hands, extra digits, '
       'watermark, censored, mosaic, loli, child, childlike, kid')


def _token_ok(t):
    """令牌必须是纯 ASCII；config.env 里的中文占位文本不算。"""
    return bool(t) and all(ord(c) < 128 for c in t)


def req(url, data=None, headers=None, timeout=300, method=None):
    h = {'Content-Type': 'application/json'}
    if _token_ok(TOKEN):
        h['Authorization'] = 'Bearer ' + TOKEN
    h.update(headers or {})
    r = urllib.request.Request(url, data=data, headers=h, method=method)
    try:
        return urllib.request.urlopen(r, timeout=timeout).read()
    except urllib.error.HTTPError as e:
        if e.code in (401, 403) and not _token_ok(TOKEN):
            sys.exit('PL_TOKEN 未配置：请在 config.env 里填 Nightmare 设置页的 36 位令牌')
        raise


def gen(prompt, neg=None, steps=30, cfg=7.0, size=512, seed=-1, outdir='.', n=1):
    made = []
    for i in range(n):
        body = json.dumps({'prompt': prompt, 'negative_prompt': neg or NEG, 'steps': steps,
                           'cfg_scale': cfg, 'width': size, 'height': size,
                           'sampler_name': 'Euler A', 'seed': seed}).encode()
        t0 = time.time()
        d = json.loads(req(URL, body))
        dt = round(time.time() - t0, 1)
        img = d['images'][0].split(',')[-1]
        os.makedirs(outdir, exist_ok=True)
        p = os.path.join(outdir, 'pl-%s-%d.png' % (time.strftime('%Y%m%d-%H%M%S'), i))
        open(p, 'wb').write(base64.b64decode(img))
        info = d.get('info')
        info = json.loads(info) if isinstance(info, str) else (info or {})
        made.append({'file': p, 'seconds': dt, 'seed': info.get('seed'), 'model': info.get('model_name') or info.get('sd_model_name')})
    return made


def models():
    return json.loads(req(BASE + '/sdapi/v1/sd-models', timeout=15))


def up(src, out=None):
    data = open(src, 'rb').read()
    h = {'Content-Type': 'application/octet-stream', 'X-Image-Width': '0', 'X-Image-Height': '0'}
    r = req(LOCAL + '/upscale', data, h, method='POST')
    out = out or os.path.splitext(src)[0] + '.up.png'
    open(out, 'wb').write(r)
    return {'file': out, 'bytes': len(r)}


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    g = sub.add_parser('gen'); g.add_argument('prompt'); g.add_argument('-n', type=int, default=1)
    g.add_argument('--size', type=int, default=512); g.add_argument('--steps', type=int, default=30)
    g.add_argument('--cfg', type=float, default=7.0); g.add_argument('--seed', type=int, default=-1)
    g.add_argument('--neg', default=''); g.add_argument('-o', '--outdir', default='.')
    sub.add_parser('models')
    u = sub.add_parser('up'); u.add_argument('src'); u.add_argument('--out', default=None)
    a = ap.parse_args()
    try:
        if a.cmd == 'gen':
            print(json.dumps(gen(a.prompt, a.neg.strip() or None, a.steps, a.cfg, a.size, a.seed, a.outdir, a.n), ensure_ascii=False, indent=1))
        elif a.cmd == 'models':
            print(json.dumps([m.get('model_name') or m.get('title') for m in models()], ensure_ascii=False))
        else:
            print(json.dumps(up(a.src, a.out), ensure_ascii=False))
    except Exception as e:
        print(json.dumps({'error': str(e)}, ensure_ascii=False)); sys.exit(1)


if __name__ == '__main__':
    main()
