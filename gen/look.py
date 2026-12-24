"""Новый дизайн (с 24.12.2026): фото Нади во весь кадр, затемнение в тёплых тонах, рваная бумага, изящные шрифты.
Здесь только отрисовка одного кадра; сборка видео в make2.py."""
import os, math, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W, H = 1080, 1920
D = os.path.dirname(os.path.abspath(__file__)); F = f'{D}/fonts/'
INK = (34, 30, 27); TERRA = (168, 84, 52); PAPER = (244, 237, 225); WHITE = (255, 252, 246); PEACH = (241, 196, 160)
def font(name, size): return ImageFont.truetype(F + name + '.ttf', size)
SERIF = lambda s: font('cormorant-garamond-600-normal', s)
SERIF_I = lambda s: font('cormorant-garamond-600-italic', s)
SANS = lambda s, w=500: font(f'manrope-{w}-normal', s)
HAND = lambda s: font('caveat-500-normal', s)
_EM = None
def emoji(ch, s):
    global _EM
    if _EM is None: _EM = ImageFont.truetype('/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf', 109)
    im = Image.new('RGBA', (136, 128), (0, 0, 0, 0)); ImageDraw.Draw(im).text((0, 0), ch, font=_EM, embedded_color=True)
    return im.resize((int(s * 1.06), s), Image.LANCZOS)
EMO = '🙂🙃👆'

# ---------- фото ----------
_PH = {}
def photo(name):
    if name not in _PH: _PH[name] = cv2.cvtColor(cv2.imread(f'{D}/photos/{name}.jpg'), cv2.COLOR_BGR2RGB).astype(np.float32)
    return _PH[name]
def frame_photo(name, rng_vals, u):
    """rng_vals: (zoom, cx, cy, dx, dy, dark, warm); u: 0..1 прогресс экрана (медленный наезд)"""
    z, cx, cy, dx, dy, dark, warm = rng_vals
    im = photo(name); h, w = im.shape[:2]
    s = max(W / w, H / h) * (z + .13 * u)
    cw, ch = W / s, H / s
    x = np.clip(cx * w + dx * u * w * .04 - cw / 2, 0, w - cw); y = np.clip(cy * h + dy * u * h * .04 - ch / 2, 0, h - ch)
    M = np.float32([[s, 0, -x * s], [0, s, -y * s]])
    fr = cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    g = fr.mean(axis=2, keepdims=True); fr = fr * .78 + g * .22  # чуть приглушить цвет
    fr = fr * np.array([1 + .06 * warm, 1, 1 - .08 * warm], np.float32)  # тепло
    fr = fr * dark
    return fr
_VIG = None
def vignette():
    global _VIG
    if _VIG is None:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); r = np.sqrt(((xx - W / 2) / (W * .75)) ** 2 + ((yy - H / 2) / (H * .7)) ** 2)
        _VIG = (1 - np.clip(r - .35, 0, 1) * .55)[..., None]
    return _VIG
def finish(fr, seed):
    fr = fr * vignette()
    n = np.random.default_rng(seed).normal(0, 6, (H // 2, W // 2)).astype(np.float32)
    fr = fr + cv2.resize(n, (W, H))[..., None]
    return np.clip(fr, 0, 255).astype(np.uint8)

# ---------- рваная бумага ----------
def torn(w, h, seed, color=PAPER, sides='tb', rot=0.0, amp=(16, 12)):
    r = np.random.default_rng(seed); S = 60; ww, hh = w + 2 * S, h + 2 * S
    def edge(n, amp):
        x = np.cumsum(r.normal(0, 1, n)); x -= np.linspace(x[0], x[-1], n); x = x / (np.abs(x).max() + 1e-6) * amp
        return x + r.normal(0, amp * .12, n)
    m = Image.new('L', (ww, hh), 0); d = ImageDraw.Draw(m)
    top = edge(ww, amp[0]) if 't' in sides else np.zeros(ww); bot = edge(ww, amp[0]) if 'b' in sides else np.zeros(ww)
    lef = edge(hh, amp[1]) if 'l' in sides else np.zeros(hh); rig = edge(hh, amp[1]) if 'r' in sides else np.zeros(hh)
    pts = [(x, S + top[x]) for x in range(S, ww - S, 3)] + [(ww - S + rig[y], y) for y in range(S, hh - S, 3)] + \
          [(x, hh - S + bot[x]) for x in range(ww - S, S, -3)] + [(S + lef[y], y) for y in range(hh - S, S, -3)]
    d.polygon(pts, fill=255)
    mask = np.array(m, np.float32) / 255
    inner = cv2.erode(mask, np.ones((9, 9), np.uint8))  # белая волокнистая кромка
    fib = np.clip(r.normal(.5, .5, mask.shape), 0, 1).astype(np.float32); fib = cv2.GaussianBlur(fib, (0, 0), 1.2)
    edge_band = np.clip(mask - inner, 0, 1)
    alpha = np.clip(inner + edge_band * (fib * .9 + .1), 0, 1)
    tex = cv2.GaussianBlur(r.normal(0, 1, (hh, ww)).astype(np.float32), (0, 0), 2.5) * 5 + cv2.GaussianBlur(r.normal(0, 1, (hh, ww)).astype(np.float32), (0, 0), 30) * 22
    rgb = np.array(color, np.float32)[None, None] + tex[..., None]
    rgb = rgb * (1 - edge_band[..., None] * .0) + edge_band[..., None] * 12  # кромка светлее
    sh = cv2.GaussianBlur(mask, (0, 0), 14) * .45; sh = np.roll(sh, (10, 4), (0, 1))
    out = np.zeros((hh, ww, 4), np.float32)
    a = alpha + sh * (1 - alpha)
    out[..., :3] = np.where(a[..., None] > 0, rgb * (alpha / np.maximum(a, 1e-4))[..., None], 0)
    out[..., 3] = a * 255
    im = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), 'RGBA')
    if rot: im = im.rotate(rot, resample=Image.BICUBIC, expand=True)
    return im, S

# ---------- текст ----------
def tokens(txt):
    out = []
    for k, part in enumerate(txt.split('*')):
        for w in part.split():
            if out and w[0] in ',.?!:»)' and not w[0] in EMO: out[-1] = (out[-1][0] + w, out[-1][1])
            else: out.append((w, k % 2 == 1))
    return out
def layout(txt, size, maxw, f1, f2):
    tk = tokens(txt); a, b = f1(size), f2(int(size * 1.02)); sp = size * .26
    wd = lambda t: size * 1.06 if t[0] in EMO else (b if t[1] else a).getlength(t[0])
    def wrap(mw):
        ls = [[]]; x = 0
        for t in tk:
            w = wd(t)
            if ls[-1] and x + w > mw: ls.append([]); x = 0
            ls[-1].append(t); x += w + sp
        return ls
    n = len(wrap(maxw)); mw = maxw
    while mw > 300 and len(wrap(mw - 20)) == n: mw -= 20
    return [(ln, sum(wd(t) for t in ln) + sp * (len(ln) - 1)) for ln in wrap(mw)], a, b, sp, wd
def draw_text(img, txt, cx, cy, size, maxw, col, acc, f1=SERIF, f2=SERIF_I, lh=1.12, align='c', x0=None, appear=None):
    """appear(i)->0..1 для строки i (анимация). Возвращает высоту блока."""
    lines, a, b, sp, wd = layout(txt, size, maxw, f1, f2); L = int(size * lh); y = cy - L * len(lines) / 2
    for i, (ln, w) in enumerate(lines):
        p = 1 if appear is None else appear(i)
        if p <= 0: continue
        layer = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
        x = (cx - w / 2) if align == 'c' else x0
        yy = y + i * L + (1 - p) * 28
        for t in ln:
            if t[0] in EMO: layer.alpha_composite(emoji(t[0], int(size * .9)), (int(x), int(yy + size * .12)))
            else: d.text((x, yy + size * .92), t[0], font=b if t[1] else a, fill=acc if t[1] else col, anchor='ls')
            x += wd(t) + sp
        if p < 1: layer.putalpha(layer.getchannel('A').point(lambda v: int(v * p)))
        img.alpha_composite(layer)
    return L * len(lines)
def label(img, txt, x, y, col, size=30, track=.18, anchor='l'):
    d = ImageDraw.Draw(img); f = SANS(size, 600); txt = txt.upper()
    w = sum(f.getlength(c) + size * track for c in txt) - size * track
    if anchor == 'c': x = x - w / 2
    for c in txt: d.text((x, y), c, font=f, fill=col); x += f.getlength(c) + size * track
    return w
