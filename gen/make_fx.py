"""Динамичный стиль fx (решение Нади от 28.12.2026: «продвинутее, классный шрифт, эффекты как матрица, динамичнее»).
python3 gen/make_fx.py spec.json v [ИМЯ...]
Видео: {"name","music": файл из gen/music, "seed", "scenes":[сцены]}, 9–13 секунд.
Сцены ("type"):
 matrix   - цифровой дождь, текст «расшифровывается» из случайных символов. "text", "label" (мелкая строка сверху).
 terminal - экран терминала: агент печатает команды "lines" (строки), потом счётчик "counter": N и прогресс "counter_label".
 grid     - сетка из настоящих рилз из v/ быстро заполняет экран, поверх "text".
 punch    - крупные слова вылетают по одному с отскоком на цветном фоне. "text".
 cta      - финал: "text" + плашка с "cta" (по умолчанию «Ссылка в профиле 👆»).
*звёздочки* = акцент цветом. Переходы: глитч и наезд. Все сцены: "sec".
"""
import json, os, sys, random, subprocess, glob, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
D = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(D, '..')
W, H, FPS = 1080, 1920, 30
FU = f'{D}/fonts/Unbounded.ttf'; FM = '/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf'
FE = '/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf'
FA = f'{D}/fonts/cormorant-garamond-600-italic.ttf'
GOLD = (255, 205, 110); ICE = (190, 225, 255)
GREEN = (57, 255, 136); CORAL = (255, 90, 54); YEL = (255, 216, 77); INK = (10, 14, 12); WHITE = (245, 245, 240)
GLYPHS = list('ИИАГЕНТРИЛЗ0123456789ABCDEFЖЯЮΣΔ<>/{}#*+=')
_fc = {}
def font(path, size, var=None):
    k = (path, size, var)
    if k not in _fc:
        f = ImageFont.truetype(path, size)
        if var:
            try: f.set_variation_by_name(var)
            except Exception: pass
        _fc[k] = f
    return _fc[k]
def toks(txt):
    out = []; acc = False
    for part in txt.split('*'):
        for w in part.split():
            if out and w[0] in '.,!?:;)»' : out[-1] = (out[-1][0] + w, out[-1][1])
            else: out.append((w, acc))
        acc = not acc
    return out
def afont(f): return font(FA, int(f.size * 1.32)) if f.path == FU else f
def wl(w, a, f): return (afont(f) if a else f).getlength(w)
def lwidth(l, f): return sum(wl(x, a, f) for x, a in l) + f.getlength(' ') * (len(l) - 1)
def wrap(tk, f, maxw):
    lines = [[]]; sp = f.getlength(' ')
    for w, a in tk:
        cur = sum(wl(x, b, f) for x, b in lines[-1]) + sp * len(lines[-1])
        if lines[-1] and cur + wl(w, a, f) > maxw: lines.append([])
        lines[-1].append((w, a))
    return lines
def fit(tk, path, var, maxw, maxlines, start):
    s = start
    while s > 30:
        f = font(path, s, var); L = wrap(tk, f, maxw)
        if len(L) <= maxlines and all(lwidth(l, f) <= maxw for l in L): return f, L
        s -= 4
    return font(path, 30, var), wrap(tk, font(path, 30, var), maxw)
_em = {}
def emoji(ch, size):
    if (ch, size) not in _em:
        f = ImageFont.truetype(FE, 109); im = Image.new('RGBA', (150, 150)); ImageDraw.Draw(im).text((10, 10), ch, font=f, embedded_color=True)
        im = im.crop(im.getbbox()); _em[(ch, size)] = im.resize((int(im.width * size / im.height), size), Image.LANCZOS)
    return _em[(ch, size)]
def draw_text(img, lines, f, y0, col, acc, center=True, shown=None, scramble=None, glow=None, lh=1.18):
    """рисует строки; shown = сколько слов видно (для punch), scramble = доля расшифровки (matrix)"""
    d = ImageDraw.Draw(img); h = int(f.size * lh); sp = f.getlength(' '); n = 0; rnd = random.Random(int((scramble or 0) * 1000))
    layer = Image.new('RGBA', img.size); dl = ImageDraw.Draw(layer)
    for i, l in enumerate(lines):
        tw = lwidth(l, f); x = (W - tw) / 2 if center else 90; y = y0 + i * h
        for w, a in l:
            if shown is not None and n >= shown: return
            t = w
            if scramble is not None:
                t = ''.join(c if (rnd.random() < scramble or not c.isalnum()) else rnd.choice(GLYPHS) for c in w)
            c = acc if a else col
            if shown is not None and n == int(shown) - 1 and shown % 1:
                pass
            if t.startswith('👆'):
                e = emoji('👆', int(f.size * 1.0)); img.paste(e, (int(x), int(y + f.size * .05)), e); x += e.width + sp; n += 1; continue
            ff = afont(f) if a else f; dl.text((x, y - (ff.size - f.size) * .62 if a else y), t, font=ff, fill=c + (255,)); x += wl(w, a, f) + sp; n += 1
    if glow:
        g = layer.filter(ImageFilter.GaussianBlur(glow)); img.alpha_composite(g); img.alpha_composite(g)
    img.alpha_composite(layer)
def text_block_h(lines, f, lh=1.18): return int(f.size * lh) * len(lines)
class Rain:
    def __init__(s, seed):
        s.r = random.Random(seed); s.cw = 34; s.cols = W // s.cw + 1; s.buf = Image.new('RGBA', (W, H), INK + (255,))
        s.y = [s.r.uniform(-H, 0) for _ in range(s.cols)]; s.v = [s.r.uniform(28, 60) for _ in range(s.cols)]; s.f = font(FM, 30)
    def step(s, dim=1.0):
        a = np.array(s.buf).astype(np.float32); a[..., :3] = a[..., :3] * 0.86 + np.array(INK) * 0.14; s.buf = Image.fromarray(a.astype(np.uint8))
        d = ImageDraw.Draw(s.buf)
        for i in range(s.cols):
            s.y[i] += s.v[i]
            if s.y[i] > H + 200: s.y[i] = s.r.uniform(-400, 0)
            for k in range(2):
                d.text((i * s.cw, s.y[i] - k * 34), s.r.choice(GLYPHS), font=s.f, fill=(int(GREEN[0] * .6), int(GREEN[1] * dim), int(GREEN[2] * .7 * dim)) if k else (200, 255, 220))
        return s.buf.copy()
class Winter:
    """затемнённое фото Нади с наездом, синий тон, снег и золотые огоньки"""
    def __init__(s, seed, photos):
        s.r = random.Random(seed); s.ph = photos; s.cache = {}
        s.flakes = [[s.r.uniform(0, W), s.r.uniform(0, H), s.r.uniform(2, 7), s.r.uniform(1.5, 5)] for _ in range(170)]
        s.bok = [[s.r.uniform(0, W), s.r.uniform(0, H), s.r.uniform(25, 80), s.r.uniform(0, 6.28)] for _ in range(22)]
    def photo(s, k):
        if k not in s.cache:
            n = k if isinstance(k, str) else s.ph[k % len(s.ph)]; im = Image.open(f"{D}/{n}" if "/" in n else f"{D}/photos/{n}.jpg").convert('RGB'); sc = max(W * 1.15 / im.width, H * 1.15 / im.height)
            s.cache[k] = im.resize((int(im.width * sc), int(im.height * sc)), Image.LANCZOS)
        return s.cache[k]
    def frame(s, k, t, T, dark=0.42):
        im = s.photo(k); z = 1 + 0.08 * t / max(T, .1); w, h = int(W * 1.15 / z * z), 0
        cw, ch = int(im.width / (1 + 0.08 * t / max(T, .1))), int(im.height / (1 + 0.08 * t / max(T, .1)))
        kk = k if isinstance(k, int) else 1; x = (im.width - cw) // 2 + int((kk % 2 * 2 - 1) * 30 * t / max(T, .1)); y = (im.height - ch) // 2
        bg = im.crop((x, y, x + cw, y + ch)).resize((W, H)).convert('RGBA')
        a = np.array(bg).astype(np.float32); a[..., :3] *= (1 - dark); a[..., 2] += 28; a[..., 1] += 8
        g = np.linspace(0, 1, H)[:, None] ** 2 * 90; a[..., :3] -= g[..., None] * .6
        img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
        lay = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(lay)
        for b in s.bok:
            al = int(60 + 50 * math.sin(t * 2 + b[3])); r = b[2]; yy = (b[1] - t * 25) % H
            d.ellipse((b[0] - r, yy - r, b[0] + r, yy + r), fill=GOLD + (al,))
        img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(14)))
        sn = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(sn)
        for f in s.flakes:
            yy = (f[1] + t * 60 * f[3]) % H; xx = (f[0] + 40 * math.sin(t * 1.3 + f[1])) % W; r = f[2]
            d.ellipse((xx - r, yy - r, xx + r, yy + r), fill=(255, 255, 255, 200))
        img.alpha_composite(sn.filter(ImageFilter.GaussianBlur(1.2))); return img
THUMBS = []
def thumbs(n=40):
    if THUMBS: return THUMBS
    cache = f'{D}/../.fx_thumbs'; os.makedirs(cache, exist_ok=True)
    vids = sorted(glob.glob(f'{R}/v/*.mp4'))[:n]
    for v in vids:
        p = f'{cache}/{os.path.basename(v)}.jpg'
        if not os.path.exists(p): subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', '1.5', '-i', v, '-frames:v', '1', '-vf', 'scale=216:384', p])
        if os.path.exists(p): THUMBS.append(Image.open(p).convert('RGBA'))
    return THUMBS
def ease(x): x = max(0, min(1, x)); return 1 - (1 - x) ** 3
def pop(x): x = max(0, min(1, x)); return 1 + 0.35 * math.sin(x * math.pi) * (1 - x) if x < 1 else 1
def scene_frame(sc, t, T, st):
    ty = sc['type']
    if ty == 'matrix':
        img = st['rain'].step(0.75).convert('RGBA'); ov = Image.new('RGBA', (W, H), INK + (120,)); img.alpha_composite(ov)
        tk = toks(sc['text']); f, L = fit(tk, FU, 'Black', W - 150, 6, 92); bh = text_block_h(L, f); y0 = (H - bh) / 2
        if sc.get('label'):
            lf = font(FM, 38); lw = lf.getlength(sc['label']); ImageDraw.Draw(img).text(((W - lw) / 2, y0 - 110), sc['label'], font=lf, fill=GREEN)
        draw_text(img, L, f, y0, WHITE, GREEN, scramble=min(1, t / 0.75), glow=14)
        return img
    if ty == 'winter':
        img = st['winter'].frame(sc['photo'] if 'photo' in sc else st['k'], t, T, sc.get('dark', .42))
        low = sc.get('pos') == 'low'
        if sc.get('label'):
            lf = font(FU, 40, 'Bold'); lw = lf.getlength(sc['label']); d = ImageDraw.Draw(img); e = ease(t / .3)
            ly = 1180 if low else 520; d.rounded_rectangle(((W - lw) / 2 - 34, ly, (W + lw) / 2 + 34, ly + 80), 40, fill=GOLD + (int(255 * e),)); d.text(((W - lw) / 2, ly + 12), sc['label'], font=lf, fill=INK + (int(255 * e),))
        tk = toks(sc['text']); f, L = fit(tk, FU, 'Black', W - 160, 4 if low else 6, 84 if low else 90); bh = text_block_h(L, f); y0 = 1300 if low else (H - bh) / 2 + 40
        nw = len(tk); per = min(.16, (T * .45) / max(1, nw)); shown = min(nw, int(t / per) + 1) if sc.get('fx', 'rise') == 'pop' else None
        txt = Image.new('RGBA', (W, H)); draw_text(txt, L, f, y0, WHITE, GOLD, shown=shown, scramble=min(1, t / .7) if sc.get('fx') == 'decode' else None, glow=12)
        if sc.get('fx', 'rise') == 'rise':
            e = ease(t / .45); txt = Image.fromarray((np.array(txt) * np.array([1, 1, 1, e])).astype(np.uint8)); txt = txt.transform(txt.size, Image.AFFINE, (1, 0, 0, 0, 1, -int(80 * (1 - e))))
        img.alpha_composite(txt); return img
    if ty == 'card':
        img = st['winter'].frame(st['k'], t, T, .6); x0, y0c, x1, y1 = 90, 560, W - 90, 1360
        reg = img.crop((x0, y0c, x1, y1)).filter(ImageFilter.GaussianBlur(28)); a = np.array(reg).astype(np.float32); a[..., :3] = a[..., :3] * .7 + 255 * .12
        m = Image.new('L', reg.size); ImageDraw.Draw(m).rounded_rectangle((0, 0) + reg.size, 48, fill=255); img.paste(Image.fromarray(a.astype(np.uint8)), (x0, y0c), m)
        d = ImageDraw.Draw(img); d.rounded_rectangle((x0, y0c, x1, y1), 48, outline=GOLD + (200,), width=3)
        hf = font(FU, 34, 'Bold'); d.text((x0 + 60, y0c + 50), sc.get('head', 'ИИ-агент работает'), font=hf, fill=GOLD)
        f = font(f'{D}/fonts/manrope-700-normal.ttf', 50); y = y0c + 140; per = .45; tot = len(sc['lines'])
        for j, ln in enumerate(sc['lines']):
            tj = t - .15 - j * per
            if tj < 0: break
            e = ease(tj / .3); col = tuple(int(c * e + 20 * (1 - e)) for c in WHITE)
            d.text((x0 + 60 + int(30 * (1 - e)), y), ln, font=f, fill=col)
            if tj > .3: d.text((x1 - 110, y - 4), '✓', font=font('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 56), fill=GOLD)
            y += 92
        if 'counter' in sc:
            p0 = .15 + tot * per; pr = ease((t - p0) / max(.4, T - p0 - .3)); n = int(round(pr * sc['counter']))
            d.rounded_rectangle((x0 + 60, y1 - 110, x1 - 60, y1 - 80), 15, fill=(255, 255, 255, 60))
            if pr > 0: d.rounded_rectangle((x0 + 60, y1 - 110, x0 + 60 + max(30, int((x1 - x0 - 120) * pr)), y1 - 80), 15, fill=GOLD)
            lab = f"{sc.get('counter_label', 'рилз готово')}: {n}"; F2 = font(FU, 58, 'Black'); d.text(((W - F2.getlength(lab)) / 2, y1 - 210), lab, font=F2, fill=WHITE)
        if sc.get('text'):
            tk = toks(sc['text']); f2, L = fit(tk, FU, 'Black', W - 160, 3, 74); e = ease(t / .4)
            txt = Image.new('RGBA', (W, H)); draw_text(txt, L, f2, 300, WHITE, GOLD, glow=10)
            txt = Image.fromarray((np.array(txt) * np.array([1, 1, 1, e])).astype(np.uint8)); img.alpha_composite(txt)
        return img
    if ty == 'terminal':
        img = Image.new('RGBA', (W, H), (6, 10, 8, 255)); d = ImageDraw.Draw(img)
        d.rounded_rectangle((60, 300, W - 60, 1500), 36, fill=(16, 24, 20), outline=(40, 80, 60), width=3)
        for k, c in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]): d.ellipse((100 + k * 56, 340, 136 + k * 56, 376), fill=c)
        d.text((330, 340), 'ИИ-агент', font=font(FM, 32), fill=(120, 170, 140))
        f = font(FM, 50); y = 450; chars = int(t * 32); left = chars
        for ln in sc['lines']:
            s = ln[:max(0, left)]; left -= len(ln)
            if not s: break
            for part in wrap([(w, False) for w in s.split(' ')], f, W - 220):
                d.text((110, y), ' '.join(w for w, _ in part), font=f, fill=GREEN if ln.startswith('>') else WHITE); y += 66
            y += 18
        tot = sum(len(l) for l in sc['lines'])
        if left >= 0 and 'counter' in sc:
            p = ease((t - tot / 32) / max(.4, T - tot / 32 - .35)); n = int(round(p * sc['counter']))
            d.rounded_rectangle((110, 1300, W - 110, 1350), 25, fill=(30, 45, 38)); d.rounded_rectangle((110, 1300, 110 + max(50, int((W - 220) * p)), 1350), 25, fill=GREEN)
            lab = f"{sc.get('counter_label', 'рилз готово')}: {n}"; F2 = font(FU, 64, 'Black'); d.text(((W - F2.getlength(lab)) / 2, 1160), lab, font=F2, fill=YEL)
        elif (int(t * 3) % 2) == 0: d.rectangle((110, y, 140, y + 50), fill=GREEN)
        return img
    if ty == 'grid':
        img = st['winter'].frame(st['k'], t, T, .7); th = thumbs(); r = random.Random(st['seed'])
        order = list(range(30)); r.shuffle(order); k = int(ease(t / max(.5, T * .6)) * 30)
        for j in order[:k]:
            im = th[j % len(th)]; x, y = (j % 5) * 216, (j // 5) * 320 - 0
            tile = im.crop((6, 38, 210, 346)); m = Image.new('L', tile.size); ImageDraw.Draw(m).rounded_rectangle((0, 0) + tile.size, 18, fill=200); img.paste(tile, (x + 6, y + 6), m)
        ov = Image.new('RGBA', (W, H), (8, 14, 30, 120)); img.alpha_composite(ov)
        tk = toks(sc['text']); f, L = fit(tk, FU, 'Black', W - 170, 5, 88); bh = text_block_h(L, f); y0 = (H - bh) / 2
        pad = Image.new('RGBA', (W, H)); ImageDraw.Draw(pad).rounded_rectangle((50, y0 - 60, W - 50, y0 + bh + 50), 40, fill=(10, 18, 36, 215), outline=GOLD + (200,), width=3); img.alpha_composite(pad)
        s = pop(t / .35); txt = Image.new('RGBA', (W, H)); draw_text(txt, L, f, y0, WHITE, GOLD)
        if s != 1: txt = txt.resize((int(W * s), int(H * s))).crop((int((W * s - W) / 2), int((H * s - H) / 2), int((W * s - W) / 2) + W, int((H * s - H) / 2) + H))
        img.alpha_composite(txt); return img
    if ty == 'punch':
        cols = [CORAL, (24, 24, 28), (40, 90, 255), (20, 120, 80)]; bg = cols[st['idx'] % len(cols)]
        img = Image.new('RGBA', (W, H), bg + (255,)); d = ImageDraw.Draw(img); r = random.Random(st['seed'] + st['idx'])
        for k in range(6):
            yy = int((r.random() * H + t * 900 * (1 + k % 3)) % H); d.rectangle((0, yy, W, yy + 6), fill=tuple(min(255, c + 30) for c in bg))
        tk = toks(sc['text']); f, L = fit(tk, FU, 'Black', W - 150, 6, 104); bh = text_block_h(L, f); y0 = (H - bh) / 2
        nw = len(tk); per = min(.22, (T * .55) / max(1, nw)); shown = min(nw, int(t / per) + 1)
        acc = YEL if bg != YEL else INK
        txt = Image.new('RGBA', (W, H)); draw_text(txt, L, f, y0, WHITE, acc, shown=shown)
        s = pop(((t % per) / per) * .9) if shown < nw else pop((t - per * (nw - 1)) / .3)
        z = 1 + (s - 1) * .25
        txt = txt.resize((int(W * z), int(H * z))).crop((int((W * z - W) / 2), int((H * z - H) / 2), int((W * z - W) / 2) + W, int((H * z - H) / 2) + H))
        img.alpha_composite(txt); return img
    if ty == 'cta':
        if sc.get('bg') == 'winter': img = st['winter'].frame(st['k'] + 1, t, T, .62)
        else: img = st['rain'].step(0.35).convert('RGBA'); img.alpha_composite(Image.new('RGBA', (W, H), INK + (175,)))
        tk = toks(sc['text']); f, L = fit(tk, FU, 'Black', W - 150, 5, 84); bh = text_block_h(L, f); y0 = (H - bh) / 2 - 120
        draw_text(img, L, f, y0, WHITE, GOLD if sc.get('bg') == 'winter' else GREEN, glow=10)
        cta = sc.get('cta', 'Ссылка в профиле 👆'); cf = font(FU, 52, 'Bold'); cw = cf.getlength(cta.replace('👆', '')) + 80
        pul = 1 + .04 * math.sin(t * 9); bw, bhh = int((cw + 80) * pul), int(120 * pul); x0 = (W - bw) // 2; yb = int(y0 + bh + 90)
        d = ImageDraw.Draw(img); d.rounded_rectangle((x0, yb, x0 + bw, yb + bhh), bhh // 2, fill=GOLD if sc.get('bg') == 'winter' else GREEN)
        tx = Image.new('RGBA', (W, H)); draw_text(tx, [[(w, False) for w in cta.split()]], cf, yb + (bhh - cf.size * 1.18) / 2 + 8, INK, INK); img.alpha_composite(tx)
        return img
    raise ValueError(ty)
def glitch(a, r, k):
    a = a.copy(); s = int(18 * k)
    a[..., 0] = np.roll(a[..., 0], s, 1); a[..., 2] = np.roll(a[..., 2], -s, 1)
    for _ in range(int(10 * k)):
        y = r.randrange(0, H - 80); h = r.randrange(20, 120); a[y:y + h] = np.roll(a[y:y + h], r.randrange(-140, 140), 1)
    return a
def zoom(a, z):
    if z <= 1.001: return a
    im = Image.fromarray(a).resize((int(W * z), int(H * z))); x = (im.width - W) // 2; y = (im.height - H) // 2
    return np.array(im.crop((x, y, x + W, y + H)))
def run(v, out):
    seed = v.get('seed', 1); r = random.Random(seed); st = {'rain': Rain(seed), 'seed': seed}
    ph = v.get('photos') or random.Random(seed).sample([os.path.basename(x)[:-4] for x in glob.glob(f'{D}/photos/*.jpg')], 4); st['winter'] = Winter(seed, ph); st['k'] = 0
    dur = sum(s['sec'] for s in v['scenes']); m = f"{D}/music/{v['music']}"
    L = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', m]))
    ms = v.get('music_start', r.uniform(5, max(5, L - dur - 5)))
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-ss', f'{ms:.2f}', '-i', m,
                          '-map', '0:v', '-map', '1:a', '-af', f'afade=t=in:d=0.3,afade=t=out:st={dur - .6:.2f}:d=0.6', '-t', f'{dur:.3f}', '-c:v', 'libx264', '-profile:v', 'high', '-preset', 'fast', '-crf', '19',
                          '-maxrate', '9M', '-bufsize', '18M', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-movflags', '+faststart', f"{out}/{v['name']}.mp4"], stdin=subprocess.PIPE)
    pi = 0; prev = None; last = None
    for i, sc in enumerate(v['scenes']):
        st['idx'] = pi if sc['type'] == 'punch' else st.get('idx', 0)
        if sc['type'] == 'punch': pi += 1
        T = sc['sec']; n = int(round(T * FPS))
        if sc['type'] in ('winter', 'card', 'grid') and i and sc.get('newphoto', True) and sc['type'] == 'winter': st['k'] += 1
        prev = last
        for fi in range(n):
            t = fi / FPS; a = np.array(scene_frame(sc, t, T, st).convert('RGB'))
            if v.get('glitch'):
                if i and t < .2: a = glitch(a, r, 1 - t / .2)
            elif i and t < .35 and prev is not None:
                e = ease(t / .35); a = (a.astype(np.float32) * e + prev.astype(np.float32) * (1 - e)).astype(np.uint8)
            if t < .4: a = zoom(a, 1 + .04 * (1 - ease(t / .4)))
            last = a
            p.stdin.write(a.tobytes())
    p.stdin.close(); assert p.wait() == 0; print(v['name'], 'ok', flush=True)
if __name__ == '__main__':
    S = json.load(open(sys.argv[1])); os.makedirs(sys.argv[2], exist_ok=True)
    for v in S:
        if len(sys.argv) < 4 or v['name'] in sys.argv[3:]: run(v, sys.argv[2])
