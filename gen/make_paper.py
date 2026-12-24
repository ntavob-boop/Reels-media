"""python3 gen/make_paper.py spec.json v [ИМЯ...] — стиль paper: фото Нади (gen/photos) с затемнением + рваная бумага. Формат: README.md, раздел «Стиль paper»."""
import sys, os, json, subprocess, random, glob
from look import *
FPS = 30; CTA = 'Подробнее в шапке профиля 👆'
USAGE = f'{D}/photos/usage.json'
def ease(t): t = min(1, max(0, t)); return 1 - (1 - t) ** 3
def pick_photos(n, rng):
    names = sorted(os.path.basename(p)[:-4] for p in glob.glob(f'{D}/photos/*.jpg'))
    use = json.load(open(USAGE)) if os.path.exists(USAGE) else {}
    names.sort(key=lambda x: (use.get(x, 0), rng.random()))
    return names[:n]
def note_use(names):
    use = json.load(open(USAGE)) if os.path.exists(USAGE) else {}
    for n in names: use[n] = use.get(n, 0) + 1
    json.dump(use, open(USAGE, 'w'), ensure_ascii=False, indent=1, sort_keys=True)

LAYOUTS = ['paper_low', 'paper_top', 'onphoto']
def overlay(b, k, last, t, seed):
    """RGBA-слой поверх фото для экрана b в момент t (сек от начала экрана)."""
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); r = random.Random(seed * 31 + k)
    pin = ease(t / .45)  # появление бумаги
    ap = lambda i, d=.18: ease((t - .25 - i * d) / .35)
    lay = b['_layout']
    if 'chat' in b:
        y = 620
        if b.get('title'):
            p, s = torn(520, 110, seed + k, rot=r.uniform(-3, 3)); pp = p.copy(); pp.putalpha(pp.getchannel('A').point(lambda v: int(v * pin)))
            im.alpha_composite(pp, (int(W / 2 - p.width / 2), int(380 - p.height / 2 + (1 - pin) * 30)))
            draw_text(im, b['title'], W / 2, 380, 56, 480, INK, TERRA, appear=lambda i: pin)
        for j, (who, txt) in enumerate(b['chat']):
            u = ease((t - .35 - j * b.get('gap', .8)) / .3)
            if u <= 0: continue
            lines, a, bb, sp, wd = layout(txt, 56, 720, lambda s: SANS(s, 500), lambda s: SANS(s, 700))
            bw = max(w for _, w in lines) + 84; bh = len(lines) * 72 + 60
            x = 70 if who == 'client' else W - 70 - bw
            col = (250, 246, 240, int(240 * u)) if who == 'client' else (TERRA[0], TERRA[1], TERRA[2], int(240 * u))
            layer = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
            yy = y + (1 - u) * 30
            d.rounded_rectangle((x, yy, x + bw, yy + bh), 36, fill=col)
            im.alpha_composite(layer)
            draw_text(im, txt, x + 42, yy + bh / 2, 56, 720, INK if who == 'client' else WHITE, TERRA if who == 'client' else PEACH,
                      f1=lambda s: SANS(s, 500), f2=lambda s: SANS(s, 700), lh=1.28, align='l', x0=x + 42, appear=lambda i: u)
            y += bh + 30
        return im
    if 'notes' in b:
        hs = [len(layout(ln, 76, 600, HAND, HAND)[0]) * 80 for ln in b['notes'][1:]]
        ph = 150 + 80 + sum(max(h, 80) + 30 for h in hs) + 40
        p, s = torn(880, ph, seed + k, rot=r.uniform(-2.5, 2.5)); pp = p.copy(); pp.putalpha(pp.getchannel('A').point(lambda v: int(v * pin)))
        px, py = int(W / 2 - p.width / 2), int(1150 - ph / 2 - s + (1 - pin) * 40); im.alpha_composite(pp, (px, py))
        x0 = px + s + 80; y = py + s + 110
        draw_text(im, b['notes'][0], W / 2, y, 74, 720, INK, TERRA, appear=lambda i: pin); y += 130
        for j, ln in enumerate(b['notes'][1:]):
            u = ease((t - .4 - j * b.get('gap', .6)) / .3); h = max(hs[j], 80)
            if u > 0:
                d = ImageDraw.Draw(im); d.ellipse((x0, y - 16, x0 + 28, y + 12), outline=(*TERRA, int(255 * u)), width=4)
                draw_text(im, ln, 0, y - 6 + (h - 80) / 2, 76, 600, INK, TERRA, f1=HAND, f2=HAND, lh=1.05, align='l', x0=x0 + 54, appear=lambda i: u)
            y += h + 30
        return im
    size = 84 if last else 92
    if lay == 'paper_low':
        lines = layout(b['text'], size, 780, SERIF, SERIF_I)[0]; th = len(lines) * int(size * 1.12)
        ph = th + (280 if last else 220); p, s = torn(900, ph, seed + k, rot=r.uniform(-2.5, 2.5))
        pp = p.copy(); pp.putalpha(pp.getchannel('A').point(lambda v: int(v * pin)))
        top = 1250 - ph // 2; py = int(top - s + (1 - pin) * 40); im.alpha_composite(pp, (int(W / 2 - p.width / 2), py))
        cy = top + 60 + th / 2 + (10 if b.get('label') else 0)
        if b.get('label'): label(im, b['label'], W / 2, top + 26, TERRA, 30, anchor='c')
        draw_text(im, b['text'], W / 2, cy + 20, size, 780, INK, TERRA, appear=ap)
        if last: draw_text(im, CTA, W / 2, cy + th / 2 + 90, 42, 780, INK, INK, f1=lambda s: SANS(s, 500), f2=lambda s: SANS(s, 500), appear=lambda i: ap(3))
    elif lay == 'paper_top':
        lines = layout(b['text'], size + 4, 880, SERIF, SERIF_I)[0]; th = len(lines) * int((size + 4) * 1.12)
        ph = th + (330 if last else 270); p, s = torn(W + 60, ph + 60, seed + k, sides='b')
        pp = p.copy(); pp.putalpha(pp.getchannel('A').point(lambda v: int(v * pin)))
        im.alpha_composite(pp, (-s - 30, int(-s - 60 - (1 - pin) * 60)))
        if b.get('label'): label(im, b['label'], 90, 140, TERRA, 32)
        draw_text(im, b['text'], 0, 210 + th / 2, size + 4, 880, INK, TERRA, align='l', x0=90, appear=ap)
        if last: draw_text(im, CTA, 0, 210 + th + 60, 42, 880, INK, INK, f1=lambda s: SANS(s, 500), f2=lambda s: SANS(s, 500), align='l', x0=90, appear=lambda i: ap(3))
    else:  # onphoto
        cy = 1000
        band = Image.new('L', (W, H), 0); ImageDraw.Draw(band).rectangle((0, cy - 330, W, cy + 330), fill=int(120 * pin)); band = band.filter(ImageFilter.GaussianBlur(120))
        dark = Image.new('RGBA', (W, H), (12, 10, 8, 0)); dark.putalpha(band); im.alpha_composite(dark)
        if b.get('label'):
            p, s = torn(400, 100, seed + k, rot=r.uniform(-4, 4)); pp = p.copy(); pp.putalpha(pp.getchannel('A').point(lambda v: int(v * pin)))
            lines = layout(b['text'], size + 10, 880, SERIF, SERIF_I)[0]; th = len(lines) * int((size + 10) * 1.12)
            ly = int(cy - th / 2 - 150); im.alpha_composite(pp, (int(W / 2 - p.width / 2), ly - s + int((1 - pin) * 20)))
            label(im, b['label'], W / 2, ly + 34, INK, 26, anchor='c')
        draw_text(im, b['text'], W / 2, cy, size + 10, 880, WHITE, PEACH, appear=ap)
        if last:
            lines = layout(b['text'], size + 10, 880, SERIF, SERIF_I)[0]; th = len(lines) * int((size + 10) * 1.12)
            draw_text(im, CTA, W / 2, cy + th / 2 + 100, 44, 880, WHITE, WHITE, f1=lambda s: SANS(s, 500), f2=lambda s: SANS(s, 500), appear=lambda i: ap(3))
    return im

def audio(v, dur, out):
    m = v.get('music', 'synth')
    if m == 'synth':
        sys.path.insert(0, D); import music; music.save(v['_seed'], dur + .2, out); return
    src = f'{D}/music/{m}' if os.path.exists(f'{D}/music/{m}') else f'{D}/../v/{m}.mp4'; L = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', src], capture_output=True, text=True).stdout)
    st = v.get('music_start', random.Random(v['_seed']).uniform(0, max(0, L - dur - 1)) if L > dur + 1 else 0)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{st:.2f}', '-i', src, '-t', f'{dur + .2:.2f}', '-af', f'afade=t=in:d=0.3,afade=t=out:st={dur - .7:.2f}:d=0.7,loudnorm=I=-16', '-ar', '48000', '-ac', '2', out], check=True)

def run(v, outdir):
    seed = v.get('seed') or sum(map(ord, v['name'])); v['_seed'] = seed; rng = random.Random(seed)
    bs = v['beats']; dur = round(sum(b['sec'] for b in bs), 2); assert 8 <= dur <= 12, ('длина', dur)
    ph = v.get('photos') or pick_photos(len(bs), rng); assert len(set(ph)) == len(bs), 'фото на экранах должны быть разные'
    start = rng.randrange(3)
    for k, b in enumerate(bs):
        b['_layout'] = b.get('layout') or LAYOUTS[(start + k) % 3]
        b['_ph'] = ph[k]; b['_cam'] = (rng.uniform(1.05, 1.45), rng.uniform(.35, .65), rng.uniform(.35, .65), rng.choice([-1, 1]), rng.choice([-1, 1]), rng.uniform(.5, .66), rng.uniform(.3, .9))
        for key in ('text', 'title'):
            if b.get(key): assert len(layout(b[key], 92, 780, SERIF, SERIF_I)[0]) <= 5, ('слишком длинный текст', b[key])
    tmp = f'{outdir}/.{v["name"]}.wav'; audio(v, dur, tmp)
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', tmp, '-map', '0:v', '-map', '1:a', '-t', f'{dur:.3f}',
                          '-c:v', 'libx264', '-profile:v', 'high', '-preset', 'fast', '-crf', '19', '-maxrate', '9M', '-bufsize', '18M', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', f'{outdir}/{v["name"]}.mp4'], stdin=subprocess.PIPE)
    n = 0; acc = 0; prev = None
    for k, b in enumerate(bs):
        last = k == len(bs) - 1; acc += b['sec']; m = int(round(acc * FPS)) - n; cache = None
        for q in range(m):
            t = q / FPS + (1.4 if k == 0 else 0)  # первый кадр уже с текстом (обложка)
            bg = finish(frame_photo(b['_ph'], b['_cam'], q / max(1, m)), seed * 1000 + n + q)
            if t > 2.6 and cache is not None: ov = cache
            else:
                ov = overlay(b, k, last, t, seed)
                if t > 2.5: cache = ov
            fr = Image.fromarray(bg).convert('RGBA'); fr.alpha_composite(ov); fr = np.asarray(fr.convert('RGB'))
            if prev is not None and q < 6: a = (q + 1) / 7; fr = (fr * a + prev * (1 - a)).astype(np.uint8)
            p.stdin.write(np.ascontiguousarray(fr).tobytes())
        prev = fr.astype(np.float32); n += m
    p.stdin.close(); assert p.wait() == 0; os.remove(tmp); note_use(ph); print(v['name'], 'ok', ph, flush=True)

if __name__ == '__main__':
    S = json.load(open(sys.argv[1])); os.makedirs(sys.argv[2], exist_ok=True)
    for v in S:
        if len(sys.argv) < 4 or v['name'] in sys.argv[3:]: run(v, sys.argv[2])
