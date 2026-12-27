"""python3 gen/make_paper.py spec.json v [ИМЯ...] — стиль paper: фото Нади (gen/photos) с затемнением, рваная бумага в движении:
лист врывается с эффектом отрыва, ключевые слова на бумажных заплатках, скотч и обрывки, экраны сменяются разрывом кадра.
Формат: README.md, раздел «Стиль paper»."""
import sys, os, json, subprocess, random, glob, math
from look import *
<<<<<<< Updated upstream
FPS = 30; CTA0 = CTA = 'Подробнее в шапке профиля 👆'  # в spec можно задать свой "cta" (лента: «Подпишись, чтобы не пропустить старт»)
=======
FPS = 30; CTA0 = CTA = 'Подробнее в шапке профиля 👆'
>>>>>>> Stashed changes
USAGE = f'{D}/photos/usage.json'
KRAFT = (196, 162, 118); GREEN = (38, 76, 62); TAPE = (234, 224, 200)

def ease(t): t = min(1, max(0, t)); return 1 - (1 - t) ** 3
def back(t, s=1.9): t = min(1, max(0, t)) - 1; return 1 + (s + 1) * t ** 3 + s * t ** 2

# ---------- служебное ----------
def pick_photos(n, rng):
    names = sorted(os.path.basename(p)[:-4] for p in glob.glob(f'{D}/photos/*.jpg'))
    use = json.load(open(USAGE)) if os.path.exists(USAGE) else {}
    names.sort(key=lambda x: (use.get(x, 0), rng.random()))
    return names[:n]
def note_use(names):
    use = json.load(open(USAGE)) if os.path.exists(USAGE) else {}
    for n in names: use[n] = use.get(n, 0) + 1
    json.dump(use, open(USAGE, 'w'), ensure_ascii=False, indent=1, sort_keys=True)
def npa(img): return np.asarray(img, dtype=np.float32).copy()
def paste(fr, el, cx, cy, a=1.0):
    h, w = el.shape[:2]; x = int(round(cx - w / 2)); y = int(round(cy - h / 2))
    x0, y0 = max(0, x), max(0, y); x1, y1 = min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0 or a <= 0: return
    s = el[y0 - y:y1 - y, x0 - x:x1 - x]; al = s[..., 3:4] * (a / 255.)
    roi = fr[y0:y1, x0:x1]; roi *= (1 - al); roi += s[..., :3] * al
def xform(el, scale=1.0, rot=0.0):
    if abs(scale - 1) < 1e-3 and abs(rot) < 1e-2: return el
    h, w = el.shape[:2]; M = cv2.getRotationMatrix2D((w / 2, h / 2), rot, scale)
    c, s = abs(M[0, 0]), abs(M[0, 1]); nw, nh = int(h * s + w * c) + 4, int(h * c + w * s) + 4
    M[0, 2] += nw / 2 - w / 2; M[1, 2] += nh / 2 - h / 2
    pm = el.copy(); pm[..., :3] *= pm[..., 3:4] / 255.
    o = cv2.warpAffine(pm, M, (nw, nh), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))
    a = o[..., 3:4]; o[..., :3] = np.where(a > .5, o[..., :3] * 255. / np.maximum(a, 1e-3), 0)
    return o
def piece(w, h, seed, color, sides='tblr', amp=(16, 12), alpha=1.0):
    im, S = torn(int(w), int(h), seed, color=color, sides=sides, amp=amp)
    a = npa(im)
    if alpha < 1: a[..., 3] *= alpha
    return a, S

# ---------- текст ----------
def text_els(txt, size, maxw, col, f1, f2, patch_col, patch_ink, align, x0, top, t0, seed, gap=.13, lh=1.26):
    """Строки текста + заплатки под выделенными *словами*. Возвращает (элементы, высота блока)."""
    tk = tokens(txt); fa, fb = f1(size), f2(int(size * 1.02)); sp = size * .27; pad = size * .24
    wd = lambda t: size * 1.06 if t[0] in EMO else (fb if t[1] else fa).getlength(t[0])
    units = []  # выделенные слова держим вместе, если группа помещается в строку
    for t in tk:
        if t[1] and units and units[-1][0][1]: units[-1].append(t)
        else: units.append([t])
    fixed = []
    for u in units:
        uw = sum(wd(t) for t in u) + sp * (len(u) - 1) + (2 * pad if u[0][1] else 0)
        if u[0][1] and uw > maxw: fixed += [[t] for t in u]
        else: fixed.append(u)
    lines = [[]]; x = 0
    for u in fixed:
        w = sum(wd(t) for t in u) + sp * (len(u) - 1) + (2 * pad if u[0][1] else 0)
        if lines[-1] and x + w > maxw: lines.append([]); x = 0
        lines[-1] += u; x += w + sp
    L = int(size * lh); els = []; r = random.Random(seed)
    for i, ln in enumerate(lines):
        pos = []; x = 0; prev_acc = False
        for j, t in enumerate(ln):
            if t[1] and not prev_acc: x += pad
            if not t[1] and prev_acc: x += pad - sp * .3
            pos.append(x); x += wd(t) + sp; prev_acc = t[1]
        lw = x - sp + (pad if ln[-1][1] else 0)
        left = (W / 2 - lw / 2) if align == 'c' else x0; cy = top + i * L + L / 2; ti = t0 + i * gap
        img = Image.new('RGBA', (int(lw) + 30, int(size * 1.4)), (0, 0, 0, 0)); d = ImageDraw.Draw(img); base = int(size * 1.02)
        has_plain = False
        for t, px in zip(ln, pos):
            if t[1]: continue
            has_plain = True
            if t[0] in EMO: img.alpha_composite(emoji(t[0], int(size * .9)), (int(px + 12), int(base - size * .82)))
            else: d.text((px + 12, base), t[0], font=fa, fill=col, anchor='ls')
        if has_plain: els.append(dict(img=npa(img), cx=left - 12 + img.width / 2, cy=cy, t0=ti, kind='pop'))
        # заплатки: подряд идущие выделенные слова в строке = одна заплатка
        j = 0
        while j < len(ln):
            if not ln[j][1]: j += 1; continue
            k = j
            while k + 1 < len(ln) and ln[k + 1][1]: k += 1
            s_txt = ' '.join(t[0] for t in ln[j:k + 1]); sx = pos[j] - pad * .6; ex = pos[k] + wd(ln[k]) + pad * .6
            pw, ph = ex - sx, size * 1.12
            p, S = piece(pw, ph, r.randrange(1 << 30), patch_col, 'tblr', amp=(4, 9))
            pi = Image.fromarray(p.astype(np.uint8), 'RGBA'); ImageDraw.Draw(pi).text((S + pw / 2, S + ph / 2 + size * .05), s_txt, font=fb, fill=patch_ink, anchor='mm')
            rot = r.uniform(-2.2, 2.2)
            els.append(dict(img=xform(npa(pi), 1, rot), cx=left + (sx + ex) / 2, cy=cy + r.uniform(-3, 3), t0=ti + .1, kind='slap', rot=rot))
            j = k + 1
    return els, L * len(lines)
def plain_img(txt, size, maxw, col, acc, f1, f2, lh=1.24):
    lines = layout(txt, size, maxw, f1, f2)[0]; h = int(len(lines) * size * lh + size * .6); w = int(max(lw for _, lw in lines) + 40)
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); draw_text(im, txt, 0, h / 2, size, maxw, col, acc, f1=f1, f2=f2, lh=lh, align='l', x0=20)
    return im

# ---------- сцена ----------
def decor(els, r, box, t0, n, top_only=False):
    """Обрывки бумаги и скотч вокруг прямоугольника box=(x0,y0,x1,y1)."""
    x0, y0, x1, y1 = box
    corners = [(x0 + 40, y0), (x1 - 40, y0), (x0 + 30, y1), (x1 - 30, y1), (x0 - 10, y0 + 20), (x1 + 10, y1 - 20)] if not top_only else [(x0, y0), (x1, y0), (x0 + 120, y0 - 40), (x1 - 120, y0 - 40)]
    r.shuffle(corners)
    for i in range(n):
        cx, cy = corners[i]
        if r.random() < .55:  # скотч
            p, S = piece(r.uniform(150, 210), r.uniform(44, 54), r.randrange(1 << 30), TAPE, 'lr', amp=(2, 7), alpha=.78); rot = r.uniform(-35, 35)
        else:  # обрывок
            col = r.choice([KRAFT, TERRA, GREEN, PAPER]); p, S = piece(r.uniform(110, 230), r.uniform(70, 150), r.randrange(1 << 30), col, 'tblr', amp=(10, 10)); rot = r.uniform(-25, 25)
        els.append(dict(img=xform(p, 1, rot), cx=cx + r.uniform(-20, 20), cy=cy + r.uniform(-15, 15), t0=t0 + i * .09, kind='slap', rot=rot, decor=True))
def paper_el(w, h, seed, r, cx, cy, t0, sides='tblr', rot=None):
    p, S = piece(w, h, seed, PAPER, sides)
    rot = r.uniform(-2.2, 2.2) if rot is None else rot
    H_ = p.shape[0]; jag = np.cumsum(np.random.default_rng(seed).normal(0, 1, H_)); jag = (jag - jag.mean()) / (np.abs(jag - jag.mean()).max() + 1e-6) * 34
    return dict(img=xform(p, 1, rot), base=p, rot=rot, jag=jag, cx=cx, cy=cy, t0=t0, kind='paper', dir=r.choice([-1, 1]))

def build(b, k, last, seed):
    r = random.Random(seed * 97 + k); els = []; lay = b['_layout']; band = None
    if 'chat' in b:
        y = 600
        if b.get('title'):
            els.append(paper_el(540, 120, seed + k, r, W / 2, 400, 0, rot=r.uniform(-3, 3)))
            ti = plain_img(b['title'], 56, 480, INK, TERRA, SERIF, SERIF_I); els.append(dict(img=npa(ti), cx=W / 2, cy=400, t0=.12, kind='pop'))
            decor(els, r, (W / 2 - 270, 340, W / 2 + 270, 460), .25, 1)
        for j, (who, txt) in enumerate(b['chat']):
            ti = plain_img(txt, 56, 720, INK if who == 'client' else WHITE, TERRA if who == 'client' else PEACH, lambda s: SANS(s, 500), lambda s: SANS(s, 700), lh=1.28)
            bw, bh = ti.width + 50, ti.height + 24; bub = Image.new('RGBA', (bw + 10, bh + 10), (0, 0, 0, 0))
            ImageDraw.Draw(bub).rounded_rectangle((5, 5, bw + 5, bh + 5), 38, fill=(250, 246, 240, 245) if who == 'client' else (*TERRA, 245))
            bub.alpha_composite(ti, (30, 17)); x = 70 + bw / 2 if who == 'client' else W - 70 - bw / 2
            els.append(dict(img=npa(bub), cx=x, cy=y + bh / 2, t0=.35 + j * b.get('gap', .75), kind='pop')); y += bh + 30
        return els, band
    if 'notes' in b:
        items = [plain_img(ln, 76, 620, INK, TERRA, HAND, HAND, lh=1.05) for ln in b['notes'][1:]]
        ph = 260 + sum(max(i.height, 90) + 18 for i in items); top = 1120 - ph / 2
        els.append(paper_el(880, ph, seed + k, r, W / 2, 1120, 0))
        ti = plain_img(b['notes'][0], 74, 720, INK, TERRA, SERIF, SERIF_I); els.append(dict(img=npa(ti), cx=W / 2, cy=top + 120, t0=.15, kind='pop'))
        y = top + 230
        for j, it in enumerate(items):
            h = max(it.height, 90); c = Image.new('RGBA', (it.width + 70, h), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
            d.ellipse((6, h / 2 - 16, 34, h / 2 + 12), outline=(*TERRA, 255), width=4); c.alpha_composite(it, (56, int((h - it.height) / 2)))
            els.append(dict(img=npa(c), cx=W / 2 - 360 + c.width / 2, cy=y + h / 2, t0=.4 + j * b.get('gap', .55), kind='pop')); y += h + 18
        decor(els, r, (W / 2 - 440, top, W / 2 + 440, top + ph), .3, 2)
        return els, band
    size = 84 if last else 92
    if lay == 'paper_low':
        tels, th = text_els(b['text'], size, 780, INK, SERIF, SERIF_I, r.choice([TERRA, TERRA, GREEN]), PAPER, 'c', 0, 0, .22, seed + k)
        extra = (60 if b.get('label') else 0) + (95 if last else 0); ph = th + 200 + extra; cy = 1240; top = cy - ph / 2
        els.append(paper_el(900, ph, seed + k, r, W / 2, cy, 0))
        ty = top + 100 + (60 if b.get('label') else 0)
        for e in tels: e['cy'] += ty
        if b.get('label'):
            li = Image.new('RGBA', (900, 60), (0, 0, 0, 0)); label(li, b['label'], 450, 10, TERRA, 30, anchor='c'); els.append(dict(img=npa(li), cx=W / 2, cy=top + 115, t0=.15, kind='pop'))
        els += tels
        if last: ci = plain_img(CTA, 42, 780, INK, INK, lambda s: SANS(s, 500), lambda s: SANS(s, 500)); els.append(dict(img=npa(ci), cx=W / 2, cy=ty + th + 55, t0=.9, kind='pop'))
        decor(els, r, (W / 2 - 450, top, W / 2 + 450, top + ph), .45, r.choice([1, 2]))
    elif lay == 'paper_top':
        tels, th = text_els(b['text'], size + 4, 880, INK, SERIF, SERIF_I, r.choice([TERRA, TERRA, GREEN]), PAPER, 'l', 90, 0, .22, seed + k)
        top = 200 + (70 if b.get('label') else 0); ph = top + th + (150 if last else 90)
        els.append(paper_el(W + 60, ph + 70, seed + k, r, W / 2, (ph + 70) / 2 - 70, 0, sides='b', rot=r.uniform(-1, 1)))
        for e in tels: e['cy'] += top
        if b.get('label'):
            li = Image.new('RGBA', (900, 60), (0, 0, 0, 0)); label(li, b['label'], 0, 10, TERRA, 32); els.append(dict(img=npa(li), cx=90 + 450, cy=top - 45, t0=.15, kind='pop'))
        els += tels
        if last: ci = plain_img(CTA, 42, 880, INK, INK, lambda s: SANS(s, 500), lambda s: SANS(s, 500)); els.append(dict(img=npa(ci), cx=70 + ci.width / 2, cy=top + th + 50, t0=.9, kind='pop'))
        decor(els, r, (60, ph - 40, W - 60, ph + 10), .45, r.choice([1, 2]))
    else:  # onphoto: белый текст на фото, выделенное на светлых заплатках
        tels, th = text_els(b['text'], size + 8, 880, WHITE, SERIF, SERIF_I, r.choice([PAPER, PAPER, KRAFT]), INK, 'c', 0, 0, .15, seed + k)
        cy = 980; top = cy - th / 2
        for e in tels: e['cy'] += top
        yy = np.arange(H, dtype=np.float32)[:, None, None]; band = 1 - .5 * np.exp(-((yy - cy) / (th / 2 + 260)) ** 4)
        if b.get('label'):
            els.append(paper_el(420, 104, seed + k, r, W / 2, top - 110, 0, rot=r.uniform(-4, 4)))
            li = Image.new('RGBA', (420, 60), (0, 0, 0, 0)); label(li, b['label'], 210, 14, INK, 28, anchor='c'); els.append(dict(img=npa(li), cx=W / 2, cy=top - 108, t0=.12, kind='pop'))
        els += tels
        if last: ci = plain_img(CTA, 44, 880, WHITE, WHITE, lambda s: SANS(s, 500), lambda s: SANS(s, 500)); els.append(dict(img=npa(ci), cx=W / 2, cy=top + th + 70, t0=.9, kind='pop'))
        decor(els, r, (90, top - (190 if b.get('label') else 110), W - 90, top + th), .5, r.choice([1, 2]), top_only=True)
    return els, band

def draw(fr, els, t, drift):
    for e in els:
        dt = t - e['t0']
        if dt <= 0: continue
        cx, cy = e['cx'], e['cy'] + drift
        if e['kind'] == 'paper':
            if dt >= .42: paste(fr, e['img'], cx, cy); continue
            p = ease(dt / .32); base = e['base'].copy(); h, w = base.shape[:2]
            front = p * (w + 120) - 60 + e['jag'][:, None]
            xs = np.arange(w, dtype=np.float32)[None, :]; xs = xs if e['dir'] > 0 else (w - 1 - xs)
            m = np.clip((front - xs) / 6, 0, 1); base[..., 3] *= m
            edge = np.clip(1 - np.abs(front - xs) / 5, 0, 1) * (m > 0); base[..., :3] += (255 - base[..., :3]) * edge[..., None] * .7  # белая кромка отрыва
            k = ease(dt / .42); paste(fr, xform(base, 1.07 - .07 * k, e['rot'] + e['dir'] * 5 * (1 - k)), cx, cy + 26 * (1 - k))
        elif e['kind'] == 'pop':
            if dt >= .32: paste(fr, e['img'], cx, cy); continue
            paste(fr, xform(e['img'], .86 + .14 * back(dt / .32)), cx, cy + 18 * (1 - ease(dt / .25)), ease(dt / .16))
        else:  # slap
            if dt >= .2: paste(fr, e['img'], cx, cy); continue
            k = ease(dt / .18); paste(fr, xform(e['img'], 1.45 - .45 * k, 7 * (1 - k)), cx, cy, ease(dt / .07))

def rip(prev, rng):
    """Готовит разрыв кадра: две половины старого экрана с белой рваной кромкой."""
    kind = rng.choice(['h', 'v', 'd']); n = 1920 if kind == 'v' else 1080
    jag = np.cumsum(rng.normal(0, 1, n)); jag = (jag - np.linspace(jag[0], jag[-1], n)); jag = jag / (np.abs(jag).max() + 1e-6) * 45 + rng.normal(0, 3, n)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    if kind == 'v': dist = xx - (W / 2 + rng.uniform(-80, 80) + (yy - H / 2) * rng.uniform(-.08, .08) + jag[yy.astype(int)])
    else:
        sl = rng.uniform(-.35, .35) if kind == 'd' else rng.uniform(-.08, .08)
        dist = yy - (H / 2 + rng.uniform(-120, 120) + (xx - W / 2) * sl + jag[xx.astype(int)])
    A = np.clip(.5 - dist / 1.5, 0, 1)  # верх/лево
    fib = np.clip(rng.normal(.6, .4, (H, W)), 0, 1).astype(np.float32)
    rgb = prev.copy(); e = np.clip(1 - np.abs(dist) / 7, 0, 1) * fib; rgb += (np.array(PAPER, np.float32) - rgb) * e[..., None]
    pa = np.dstack([rgb, A * 255]); pb = np.dstack([rgb, (1 - A) * 255])
    d = (0, -1) if kind != 'v' else (-1, 0)
    return pa, pb, d, rng.uniform(6, 11) * rng.choice([-1, 1])
def warp_full(p, dx, dy, rot):
    M = cv2.getRotationMatrix2D((W / 2, H / 2), rot, 1.0); M[0, 2] += dx; M[1, 2] += dy
    pm = p.copy(); pm[..., :3] *= pm[..., 3:4] / 255.
    return cv2.warpAffine(pm, M, (W, H), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))

def audio(v, dur, out):
    m = v.get('music', 'synth')
    if m == 'synth':
        sys.path.insert(0, D); import music; music.save(v['_seed'], dur + .2, out); return
    src = f'{D}/music/{m}' if os.path.exists(f'{D}/music/{m}') else f'{D}/../v/{m}.mp4'
    L = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', src], capture_output=True, text=True).stdout)
    st = v.get('music_start', random.Random(v['_seed']).uniform(3, max(3, L - dur - 3)) if L > dur + 6 else 0)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{st:.2f}', '-i', src, '-t', f'{dur + .2:.2f}', '-af', f'afade=t=in:d=0.25,afade=t=out:st={dur - .7:.2f}:d=0.7,loudnorm=I=-15', '-ar', '48000', '-ac', '2', out], check=True)

LAYOUTS = ['paper_low', 'paper_top', 'onphoto']
def run(v, outdir):
    global CTA; CTA = v.get('cta', CTA0)  # своя последняя строка, например для прогрева
    seed = v.get('seed') or sum(map(ord, v['name'])) * 7; v['_seed'] = seed; rng = random.Random(seed); nrng = np.random.default_rng(seed)
    bs = v['beats']; dur = round(sum(b['sec'] for b in bs), 2); assert 8 <= dur <= 12, ('длина', dur)
    ph = v.get('photos') or pick_photos(len(bs), rng); assert len(set(ph)) == len(bs), 'фото на экранах должны быть разные'
    start = rng.randrange(3); scenes = []
    for k, b in enumerate(bs):
        b['_layout'] = b.get('layout') or LAYOUTS[(start + k) % 3]
        for key in ('text', 'title'):
            if b.get(key): assert len(layout(b[key], 92, 760, SERIF, SERIF_I)[0]) <= 5, ('слишком длинный текст', b[key])
        cam = (rng.uniform(1.04, 1.3), rng.uniform(.38, .62), rng.uniform(.38, .62), rng.choice([-1, 1]), rng.choice([-1, 1]), rng.uniform(.52, .66), rng.uniform(.3, .9))
        els, band = build(b, k, k == len(bs) - 1, seed); scenes.append((ph[k], cam, els, band))
    tmp = f'{outdir}/.{v["name"]}.wav'; audio(v, dur, tmp)
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', tmp, '-map', '0:v', '-map', '1:a', '-t', f'{dur:.3f}',
                          '-c:v', 'libx264', '-profile:v', 'high', '-preset', 'fast', '-crf', '19', '-maxrate', '9M', '-bufsize', '18M', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', f'{outdir}/{v["name"]}.mp4'], stdin=subprocess.PIPE)
    n = 0; acc = 0; prev = None; RIP = 11
    for k, b in enumerate(bs):
        acc += b['sec']; m = int(round(acc * FPS)) - n; name, cam, els, band = scenes[k]
        if k == 0:  # обложка: текст уже на месте, обрывки и скотч прилетают в первые доли секунды
            for e in els: e['t0'] = e['t0'] - .15 if e.get('decor') else -3.0
        rp = rip(prev, nrng) if prev is not None else None
        for q in range(m):
            t = q / FPS - (.12 if k else 0)
            fr = frame_photo(name, cam, q / max(1, m))
            if band is not None: fr *= band
            fr = fr * vignette(); fr += cv2.resize(nrng.normal(0, 6, (H // 2, W // 2)).astype(np.float32), (W, H))[..., None]
            draw(fr, els, t, -14 * q / max(1, m))
            if rp is not None and q < RIP:
                pa, pb, d, rot = rp; e = (q / (RIP - 1)) ** 1.7
                for pp, sgn in ((pa, 1), (pb, -1)):
                    w = warp_full(pp, d[0] * sgn * W * 1.05 * e, d[1] * sgn * H * .75 * e, rot * sgn * e)
                    fr = fr * (1 - w[..., 3:4] / 255.) + w[..., :3]
            out = np.clip(fr, 0, 255).astype(np.uint8); p.stdin.write(out.tobytes())
        prev = out.astype(np.float32); n += m
    p.stdin.close(); assert p.wait() == 0; os.remove(tmp); note_use(ph); print(v['name'], 'ok', ph, flush=True)

if __name__ == '__main__':
    S = json.load(open(sys.argv[1])); os.makedirs(sys.argv[2], exist_ok=True)
    for v in S:
        CTA = v.get('cta', CTA0)
        if len(sys.argv) < 4 or v['name'] in sys.argv[3:]: run(v, sys.argv[2])
