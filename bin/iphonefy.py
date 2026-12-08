#!/usr/bin/env python3
"""iphonefy.py —— 给 AI 图加上"手机实拍"的缺陷：噪点、色差、暗角、轻微模糊、JPEG 压缩
用法: iphonefy.py <图片> [-o 输出] [--grain 1.0] [--vl 1.0] [--q 72]
"""
import argparse, os, numpy as np
from PIL import Image, ImageFilter

def go(src, out, grain=1.0, vl=1.0, q=72, seed=7):
    rng = np.random.default_rng(seed)
    im = Image.open(src).convert('RGB')
    w, h = im.size
    # 1) 镜头轻微失焦 + 再锐化：像手机小底的"锐但发虚"
    im = im.filter(ImageFilter.GaussianBlur(0.6))
    im = im.filter(ImageFilter.UnsharpMask(radius=2, percent=110, threshold=3))
    a = np.asarray(im).astype(np.float32)
    # 2) 色差：R/B 通道各偏移 1 px
    r = np.roll(a[:, :, 0], 1, axis=1); b = np.roll(a[:, :, 2], -1, axis=1)
    a[:, :, 0] = r; a[:, :, 2] = b
    # 3) 暗角
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
    a *= (1 - 0.28 * vl * np.clip(d ** 2, 0, 1))[:, :, None]
    # 4) 噪点（亮度噪声 + 轻微色噪）
    a += rng.normal(0, 4.5 * grain, a.shape)
    a += rng.normal(0, 1.5 * grain, (h, w, 1))
    # 5) 轻微色温偏移 + 提亮阴影（手机 HDR 的味道）
    a[:, :, 0] *= 1.02; a[:, :, 2] *= 0.985
    a = 12 + a * 0.97
    out_im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    out_im.save(out, 'JPEG', quality=q, subsampling=2)
    return out, os.path.getsize(out)

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('src'); ap.add_argument('-o', '--out', default=None)
    ap.add_argument('--grain', type=float, default=1.0)
    ap.add_argument('--vl', type=float, default=1.0)
    ap.add_argument('--q', type=int, default=72)
    a = ap.parse_args()
    out = a.out or os.path.splitext(a.src)[0] + '.phone.jpg'
    p, sz = go(a.src, out, a.grain, a.vl, a.q)
    print(f'{p}  {sz/1024:.0f} KB  q={a.q} grain={a.grain}')
