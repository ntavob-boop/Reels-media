"""Карусели в зимнем стиле (решение Нади от 28.12.2026). python3 gen/make_carousel.py spec.json c [ИМЯ...]
Карусель: {"name","photos":[фоны, по кругу], "slides":[{"label"?, "text", "sub"?, "pos": "low"|"mid"}]}. 1080x1350 (4:5), до 10 слайдов.
*звёздочки* = золотой курсив. Последний слайд получает плашку «Ссылка в профиле 👆». На всех, кроме последнего, стрелка «листай».
Готовые jpg: c/ИМЯ/01.jpg ...
"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_fx as fx
D = fx.D; W, H = 1080, 1350
def bg(path, dark):
    im = Image.open(f'{D}/{path}').convert('RGB'); sc = max(W / im.width, H / im.height)
    im = im.resize((int(im.width * sc) + 1, int(im.height * sc) + 1), Image.LANCZOS); x = (im.width - W) // 2; y = max(0, (im.height - H) // 3)
    a = np.array(im.crop((x, y, x + W, y + H))).astype(np.float32); a *= (1 - dark); a[..., 2] += 18
    g = np.linspace(0, 1, H)[:, None] ** 1.6 * 150; a -= g[..., None] * .7
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert('RGBA')
def slide(sl, path, i, n, last):
    low = sl.get('pos', 'low' if i == 0 else 'mid') == 'low'
    img = bg(path, sl.get('dark', .28 if low else .42)); d = ImageDraw.Draw(img)
    tk = fx.toks(sl['text']); f, L = fx.fit(tk, fx.FU, 'Black', W - 150, 5, 84 if i == 0 else 74); bh = fx.text_block_h(L, f)
    y0 = H - bh - (260 if last else 190) if low else (H - bh) / 2 - (60 if last else 0)
    if sl.get('label'):
        lf = fx.font(fx.FU, 34, 'Bold'); lw = lf.getlength(sl['label']); ly = y0 - 110
        d.rounded_rectangle(((W - lw) / 2 - 30, ly, (W + lw) / 2 + 30, ly + 70), 35, fill=fx.GOLD); d.text(((W - lw) / 2, ly + 11), sl['label'], font=lf, fill=fx.INK)
    fx.W = W; fx.draw_text(img, L, f, y0, fx.WHITE, fx.GOLD, glow=10)
    if sl.get('sub'):
        sf = fx.font(f'{D}/fonts/manrope-600-normal.ttf', 40); sL = fx.wrap([(w, False) for w in sl['sub'].split()], sf, W - 200)
        fx.draw_text(img, sL, sf, y0 + bh + 30, (230, 230, 225), fx.GOLD, lh=1.3)
    if last:
        cta = 'Ссылка в профиле 👆'; cf = fx.font(fx.FU, 46, 'Bold'); cw = cf.getlength('Ссылка в профиле') + 140; yb = H - 170
        d.rounded_rectangle(((W - cw) / 2, yb, (W + cw) / 2, yb + 104), 52, fill=fx.GOLD)
        fx.draw_text(img, [[(w, False) for w in cta.split()]], cf, yb + 20, fx.INK, fx.INK)
    else:
        af = fx.font(fx.FU, 30, 'Bold'); t = 'листай →'; d.text((W - 70 - af.getlength(t), H - 80), t, font=af, fill=(255, 255, 255, 220))
    for k in range(n):
        x = 70 + k * 26; d.ellipse((x, H - 66, x + 12, H - 54), fill=fx.GOLD if k == i else (255, 255, 255, 110))
    return img.convert('RGB')
def run(c, out):
    o = f"{out}/{c['name']}"; os.makedirs(o, exist_ok=True); n = len(c['slides']); assert 2 <= n <= 10
    for i, sl in enumerate(c['slides']):
        slide(sl, c['photos'][i % len(c['photos'])], i, n, i == n - 1).save(f'{o}/{i + 1:02d}.jpg', quality=92)
    print(c['name'], 'ok', n)
if __name__ == '__main__':
    S = json.load(open(sys.argv[1]))
    for c in S:
        if len(sys.argv) < 4 or c['name'] in sys.argv[3:]: run(c, sys.argv[2])
