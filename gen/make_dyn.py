"""Быстрый стиль dyn (решение Нади от 28.12.2026: «динамичнее, имя никому не важно, сразу инфо, фоном мои видео и генерации»).
python3 gen/make_dyn.py spec.json v [ИМЯ...]
Видео: {"name","music": файл из gen/music, "seed", "scenes":[...]}, 7–10 секунд, сцены по 1.2–1.8 с.
Сцена: {"text": "*акцент*", "sec", "bg": "v/W_winter.mp4" (видео, его нижняя подпись закрывается размытой плашкой) или "gen/my/фото.jpg", "at": секунда начала в видео (по желанию), "cta": true для финала}.
Шрифты Unbounded Black + золотой курсив Cormorant (как в make_fx). Слова вылетают быстро, между сценами вспышка и наезд.
"""
import json, os, sys, random, subprocess, math
import numpy as np, cv2
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_fx as fx
SPLIT = 1060; CREAM = (248, 243, 235); TERRA = (168, 84, 52)
CARD = (40, 1010, 1040, 1610)
FD = f'{os.path.dirname(os.path.abspath(__file__))}/fonts/dela-gothic-one-400.ttf'; FR = f'{os.path.dirname(os.path.abspath(__file__))}/fonts/rubik-900.ttf'
PALS = [((255, 46, 126), (255, 122, 0)), ((47, 107, 255), (155, 60, 255)), ((214, 22, 52), (140, 10, 60)), ((0, 150, 110), (0, 95, 140)), ((255, 90, 60), (210, 30, 120))]
PAL = PALS[0]
D = fx.D; R = os.path.normpath(os.path.join(D, '..')); W, H, FPS = 1080, 1920, 30
BAND = (int(H * .54), int(H * .84))
_r = np.arange(H, dtype=np.float32); _f = 110
MASK = (np.clip((_r - (BAND[0] - _f)) / _f, 0, 1) * np.clip(((BAND[1] + _f) - _r) / _f, 0, 1))[:, None, None]
def vlen(p): return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p]))
def clip_frames(path, at, n, top=False):
    vf = f'scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},crop={W}:{int(H*.53)}:0:0,scale=-2:{H}:flags=lanczos,crop={W}:{H},unsharp=5:5:0.6,fps={FPS}' if top else f'scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS}'
    p = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{at:.2f}', '-i', path, '-frames:v', str(n), '-vf', vf, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    a = np.frombuffer(p, np.uint8).reshape(-1, H, W, 3)
    while len(a) < n: a = np.concatenate([a, a[-1:]])
    return a[:n]
def photo_frames(path, n, seed):
    im = Image.open(path).convert('RGB'); sc = max(W * 1.12 / im.width, H * 1.12 / im.height); im = np.array(im.resize((int(im.width * sc), int(im.height * sc))))
    out = []; d = 1 if seed % 2 else -1
    for i in range(n):
        z = 1 + .1 * i / n; cw, ch = int(W * 1.12 / z), int(H * 1.12 / z); x = (im.shape[1] - cw) // 2 + int(d * 25 * i / n); y = (im.shape[0] - ch) // 2
        out.append(cv2.resize(im[y:y + ch, x:x + cw], (W, H)))
    return np.array(out)
def _card():
    from PIL import ImageFilter
    im = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(im); x0, y0, x1, y1 = CARD
    d.rounded_rectangle((x0, y0 + 14, x1, y1 + 14), 46, fill=(0, 0, 0, 110)); im = im.filter(ImageFilter.GaussianBlur(22)); d = ImageDraw.Draw(im)
    d.rounded_rectangle(CARD, 46, fill=CREAM + (246,)); d.rounded_rectangle((x0 + 14, y0 + 14, x1 - 14, y1 - 14), 36, outline=TERRA + (90,), width=2)
    return np.array(im).astype(np.float32)
CARDL = None
def split_bg(a):
    global CARDL
    return a.astype(np.float32) * (.97 if STYLE == 'pop' else .86)
def grade(a, video):
    a = a.astype(np.float32) * .93
    if video:
        bl = cv2.GaussianBlur(a, (0, 0), 22) * .82
        a = a * (1 - MASK) + bl * MASK
    g = (np.linspace(0, 1, H) ** 3 * 30)[:, None, None]; a -= g
    return np.clip(a, 0, 255)
def shadow(l):
    al = cv2.GaussianBlur(l[..., 3], (0, 0), 14) * .85; al2 = cv2.GaussianBlur(l[..., 3], (0, 0), 4) * .9
    sh = np.maximum(al, al2); out = np.zeros_like(l); a = l[..., 3:4] / 255
    out[..., :3] = l[..., :3] * a; out[..., 3] = np.clip(l[..., 3] + sh * (1 - a[..., 0]), 0, 255)
    with np.errstate(invalid='ignore', divide='ignore'): out[..., :3] = np.nan_to_num(out[..., :3] / (out[..., 3:4] / 255))
    return out
def pop_layers(sc):
    from PIL import ImageFont, ImageFilter
    c1, c2 = PAL; x0, y0, x1, y1 = CARD
    cw, chh = x1 - x0, y1 - y0
    tk = []
    for w, a in fx.toks(sc['text']): tk.append((w.upper(), a))
    size = sc.get('size', 80 if not sc.get('cta') else 64)
    def lay(sz):
        f = ImageFont.truetype(FD, sz); sp = f.getlength(' ') * 1.1; pad = sz * .22; lines = [[]]; maxw = cw - 110
        for w, a in tk:
            ww = f.getlength(w); cur = sum(x[2] for x in lines[-1]) + sp * len(lines[-1])
            if lines[-1] and cur + ww + (2 * pad if a else 0) > maxw: lines.append([])
            lines[-1].append((w, a, ww))
        return f, lines, sp, pad
    while True:
        f, lines, sp, pad = lay(size)
        if (len(lines) <= (4 if not sc.get('cta') else 3) and all(sum(x[2] for x in l) + sp * (len(l) - 1) + 2 * pad * sum(1 for j, x in enumerate(l) if x[1] and (j == 0 or not l[j - 1][1])) <= cw - 110 for l in lines)) or size < 40: break
        size -= 4
    lh = int(size * 1.5); th = lh * len(lines) + (130 if sc.get('cta') else 0)
    if sc.get('_clean'):
        chh = th + 130; y0 = 1330 - chh // 2; y1 = y0 + chh
    ty = (chh - th) / 2
    base = Image.new('RGBA', (cw, chh)); g = np.zeros((chh, cw, 4), np.uint8); tt = np.linspace(0, 1, cw)[None, :, None] * .6 + np.linspace(0, 1, chh)[:, None, None] * .4
    g[..., :3] = (np.array(c1) * (1 - tt) + np.array(c2) * tt).astype(np.uint8); g[..., 3] = 255
    m = Image.new('L', (cw, chh)); ImageDraw.Draw(m).rounded_rectangle((0, 0, cw, chh), 44, fill=255)
    base.paste(Image.fromarray(g), (0, 0), m)
    out = []; n = sum(len(l) for l in lines)
    for k in range(1, n + 1):
        card = base.copy(); d = ImageDraw.Draw(card); c = 0
        for i, l in enumerate(lines):
            tw = sum(x[2] for x in l) + sp * (len(l) - 1) + sum(2 * pad for j, x in enumerate(l) if x[1] and (j == 0 or not l[j - 1][1]))
            x = (cw - tw) / 2; y = ty + i * lh; bb = f.getbbox('ЁЙ'); bt = f.getbbox('А')[3]
            # pills for runs of accent words
            j = 0; xs = []
            xx = x
            for jj, (w, a, ww) in enumerate(l):
                if a and (jj == 0 or not l[jj - 1][1]): xx += pad
                xs.append(xx); xx += ww
                if a and (jj == len(l) - 1 or not l[jj + 1][1]): xx += pad
                xx += sp
            jj = 0
            while jj < len(l):
                if l[jj][1]:
                    st = jj
                    while jj + 1 < len(l) and l[jj + 1][1]: jj += 1
                    vis = [q for q in range(st, jj + 1) if c + q < k]
                    if vis:
                        e = vis[-1]; d.rounded_rectangle((xs[st] - pad, y + bb[1] - size * .2, xs[e] + l[e][2] + pad, y + bt + size * .2), int(size * .2), fill=(255, 255, 255, 255))
                jj += 1
            for jj, (w, a, ww) in enumerate(l):
                if c < k:
                    if a: d.text((xs[jj], y), w, font=f, fill=c1)
                    else:
                        d.text((xs[jj] + 3, y + 4), w, font=f, fill=(0, 0, 0, 70)); d.text((xs[jj], y), w, font=f, fill=(255, 255, 255))
                c += 1
        if sc.get('cta') and k == n:
            cf = ImageFont.truetype(FR, 46); t = 'Ссылка в профиле'; bw = cf.getlength(t) + 150; by = ty + lh * len(lines) + 30
            d.rounded_rectangle(((cw - bw) / 2, by, (cw + bw) / 2, by + 100), 50, fill=(255, 255, 255))
            d.text(((cw - bw) / 2 + 45, by + 22), t, font=cf, fill=c1); e = fx.emoji('👆', 52); card.paste(e, (int((cw + bw) / 2 - 95), int(by + 22)), e)
        full = Image.new('RGBA', (W, H)); sh = Image.new('RGBA', (W, H)); ImageDraw.Draw(sh).rounded_rectangle((x0 + 6, y0 + 20, x1 + 6, y1 + 20), 44, fill=(0, 0, 0, 120))
        full.alpha_composite(sh.filter(ImageFilter.GaussianBlur(20))); full.paste(card, (x0, y0), card)
        full = full.rotate(sc.get('tilt', -2.5), resample=Image.BICUBIC, center=((x0 + x1) / 2, (y0 + y1) / 2))
        out.append(np.array(full).astype(np.float32))
    return out
FS = f'{os.path.dirname(os.path.abspath(__file__))}/fonts/manrope-600-normal.ttf'; FP = f'{os.path.dirname(os.path.abspath(__file__))}/fonts/playfair-display-500.ttf'
STYLE = 'pop'
def elegant_layers(sc):
    from PIL import ImageFont, ImageFilter
    segs = []
    for w, a in fx.toks(sc['text']):
        if segs and segs[-1][1] == a: segs[-1][0].append(w)
        else: segs.append(([w], a))
    maxw = W - 150; lines = []
    for words, a in segs:
        sz = 128 if a else 62; font = FP if a else FS
        while True:
            f = ImageFont.truetype(font, sz); sp = f.getlength(' '); cur = [[]]
            for w in words:
                if cur[-1] and f.getlength(' '.join(cur[-1] + [w])) > maxw: cur.append([])
                cur[-1].append(w)
            if (all(f.getlength(' '.join(l)) <= maxw for l in cur) and len(cur) <= (2 if a else 3)) or sz < 40: break
            sz -= 6
        for l in cur: lines.append((' '.join(l), f, a))
    hs = [int(f.size * (1.12 if a else 1.18)) for _, f, a in lines]; th = sum(hs) + (140 if sc.get('cta') else 0)
    y = H * .56 - th / 2; out = []
    base = Image.new('RGBA', (W, H)); gl = Image.new('L', (W, H)); ImageDraw.Draw(gl).ellipse((-80, y - 200, W + 80, y + th + 200), fill=150)
    gl = gl.filter(ImageFilter.GaussianBlur(120)); base.putalpha(gl)
    pos = []; yy = y
    for (t, f, a), h in zip(lines, hs): pos.append((t, f, a, (W - f.getlength(t)) / 2, yy)); yy += h
    for k in range(1, len(pos) + 1):
        im = base.copy(); d = ImageDraw.Draw(im)
        for t, f, a, x, y1 in pos[:k]:
            col = (250, 246, 238) if a else (240, 222, 190)
            d.text((x + 2, y1 + 3), t, font=f, fill=(0, 0, 0, 120)); d.text((x, y1), t, font=f, fill=col)
        if sc.get('cta') and k == len(pos):
            cf = ImageFont.truetype(FS, 46); tt = 'Ссылка в профиле'; bw = cf.getlength(tt) + 140; by = yy + 40
            d.rounded_rectangle(((W - bw) / 2, by, (W + bw) / 2, by + 104), 52, outline=(240, 222, 190), width=3)
            d.text(((W - bw) / 2 + 42, by + 24), tt, font=cf, fill=(250, 246, 238)); e = fx.emoji('👆', 54); im.paste(e, (int((W + bw) / 2 - 95), int(by + 24)), e)
        out.append(np.array(im).astype(np.float32))
    return out
def text_layers(sc):
    return elegant_layers(sc) if STYLE == 'elegant' else pop_layers(sc)
def text_layers_old(sc):
    tk = fx.toks(sc['text']); f, L = fx.fit(tk, fx.FU, 'Black', CARD[2] - CARD[0] - 110, 4, sc.get('size', 68 if not sc.get('cta') else 58))
    bh = fx.text_block_h(L, f); y0 = (CARD[1] + CARD[3]) / 2 - bh / 2 - (60 if sc.get('cta') else 8)
    layers = []
    for k in range(1, len(tk) + 1):
        im = Image.new('RGBA', (W, H)); fx.draw_text(im, L, f, y0, fx.INK, TERRA, shown=k); layers.append(np.array(im).astype(np.float32))
    if sc.get('cta'):
        im = Image.fromarray(layers[-1].astype(np.uint8)); d = ImageDraw.Draw(im)
        cta = 'Ссылка в профиле 👆'; cf = fx.font(fx.FU, 44, 'Bold'); cw = cf.getlength('Ссылка в профиле') + 140; yb = int(y0 + bh + 50)
        d.rounded_rectangle(((W - cw) / 2, yb, (W + cw) / 2, yb + 100), 50, fill=TERRA); fx.draw_text(im, [[(w, False) for w in cta.split()]], cf, yb + 20, CREAM, CREAM)
        layers[-1] = np.array(im).astype(np.float32)
    return layers
def comp(bg, lay):
    a = lay[..., 3:4] / 255; return bg * (1 - a) + lay[..., :3] * a
def zoom(a, z):
    if z <= 1.001: return a
    h, w = int(H / z), int(W / z); y, x = (H - h) // 2, (W - w) // 2
    return cv2.resize(a[y:y + h, x:x + w], (W, H))
def run(v, out):
    global PAL, STYLE; STYLE = v.get('style', 'pop'); seed = v.get('seed', 1); r = random.Random(seed); PAL = PALS[v.get('pal', seed) % len(PALS)]; dur = sum(s['sec'] for s in v['scenes']); m = f"{D}/music/{v['music']}"
    ms = v.get('music_start', r.uniform(8, max(8, vlen(m) - dur - 5)))
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-ss', f'{ms:.2f}', '-i', m,
                          '-map', '0:v', '-map', '1:a', '-af', f'afade=t=in:d=0.2,afade=t=out:st={dur - .5:.2f}:d=0.5', '-t', f'{dur:.3f}', '-c:v', 'libx264', '-profile:v', 'high', '-preset', 'fast', '-crf', '19',
                          '-maxrate', '9M', '-bufsize', '18M', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-movflags', '+faststart', f"{out}/{v['name']}.mp4"], stdin=subprocess.PIPE)
    for i, sc in enumerate(v['scenes']):
        n = int(round(sc['sec'] * FPS)); src = os.path.join(R, sc['bg']); video = src.endswith('.mp4')
        frames = clip_frames(src, sc.get('at', r.uniform(.3, max(.3, vlen(src) - sc['sec'] - .3))), n, top=(STYLE == 'elegant' and sc['bg'].startswith('v/'))) if video else photo_frames(src, n, seed + i)
        sc['_clean'] = not sc['bg'].startswith('v/'); layers = text_layers(sc); nw = len(layers); per = min((.1 if i == 0 else .08) if STYLE == 'pop' else .28, sc['sec'] * .4 / nw)
        for fi in range(n):
            t = fi / FPS; fr = frames[fi]
            if t < .3: fr = zoom(fr, 1 + .06 * (1 - fx.ease(t / .3)))
            bg = split_bg(fr)
            pass
            k = min(nw, int(t / per) + 1); a = comp(bg, layers[k - 1])
            if i and t < .1: a = a + (255 - a) * (.35 * (1 - t / .1))
            p.stdin.write(np.clip(a, 0, 255).astype(np.uint8).tobytes())
    p.stdin.close(); assert p.wait() == 0; print(v['name'], 'ok', round(dur, 1), flush=True)
if __name__ == '__main__':
    S = json.load(open(sys.argv[1])); os.makedirs(sys.argv[2], exist_ok=True)
    for v in S:
        if len(sys.argv) < 4 or v['name'] in sys.argv[3:]: run(v, sys.argv[2])
