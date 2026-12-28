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
D = fx.D; R = os.path.normpath(os.path.join(D, '..')); W, H, FPS = 1080, 1920, 30
BAND = (int(H * .54), int(H * .84))
_r = np.arange(H, dtype=np.float32); _f = 110
MASK = (np.clip((_r - (BAND[0] - _f)) / _f, 0, 1) * np.clip(((BAND[1] + _f) - _r) / _f, 0, 1))[:, None, None]
def vlen(p): return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p]))
def clip_frames(path, at, n):
    p = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{at:.2f}', '-i', path, '-frames:v', str(n), '-vf', f'scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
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
def text_layers(sc):
    tk = fx.toks(sc['text']); f, L = fx.fit(tk, fx.FU, 'Black', W - 140, 5, sc.get('size', 96 if not sc.get('cta') else 80))
    bh = fx.text_block_h(L, f); y0 = (BAND[0] + BAND[1]) / 2 - bh / 2 - (60 if sc.get('cta') else 0)
    layers = []
    for k in range(1, len(tk) + 1):
        im = Image.new('RGBA', (W, H)); fx.draw_text(im, L, f, y0, fx.WHITE, fx.GOLD, shown=k); layers.append(shadow(np.array(im).astype(np.float32)))
    if sc.get('cta'):
        im = Image.fromarray(layers[-1].astype(np.uint8)); d = ImageDraw.Draw(im)
        cta = 'Ссылка в профиле 👆'; cf = fx.font(fx.FU, 50, 'Bold'); cw = cf.getlength('Ссылка в профиле') + 150; yb = int(y0 + bh + 50)
        d.rounded_rectangle(((W - cw) / 2, yb, (W + cw) / 2, yb + 112), 56, fill=fx.GOLD); fx.draw_text(im, [[(w, False) for w in cta.split()]], cf, yb + 22, fx.INK, fx.INK)
        layers[-1] = shadow(np.array(im).astype(np.float32))
    return layers
def comp(bg, lay):
    a = lay[..., 3:4] / 255; return bg * (1 - a) + lay[..., :3] * a
def zoom(a, z):
    if z <= 1.001: return a
    h, w = int(H / z), int(W / z); y, x = (H - h) // 2, (W - w) // 2
    return cv2.resize(a[y:y + h, x:x + w], (W, H))
def run(v, out):
    seed = v.get('seed', 1); r = random.Random(seed); dur = sum(s['sec'] for s in v['scenes']); m = f"{D}/music/{v['music']}"
    ms = v.get('music_start', r.uniform(8, max(8, vlen(m) - dur - 5)))
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-ss', f'{ms:.2f}', '-i', m,
                          '-map', '0:v', '-map', '1:a', '-af', f'afade=t=in:d=0.2,afade=t=out:st={dur - .5:.2f}:d=0.5', '-t', f'{dur:.3f}', '-c:v', 'libx264', '-profile:v', 'high', '-preset', 'fast', '-crf', '19',
                          '-maxrate', '9M', '-bufsize', '18M', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-movflags', '+faststart', f"{out}/{v['name']}.mp4"], stdin=subprocess.PIPE)
    for i, sc in enumerate(v['scenes']):
        n = int(round(sc['sec'] * FPS)); src = os.path.join(R, sc['bg']); video = src.endswith('.mp4')
        frames = clip_frames(src, sc.get('at', r.uniform(.3, max(.3, vlen(src) - sc['sec'] - .3))), n) if video else photo_frames(src, n, seed + i)
        layers = text_layers(sc); nw = len(layers); per = min(.09, sc['sec'] * .35 / nw)
        for fi in range(n):
            t = fi / FPS; bg = grade(frames[fi], video)
            if t < .3: bg = zoom(bg, 1 + .08 * (1 - fx.ease(t / .3)))
            k = min(nw, int(t / per) + 1); a = comp(bg, layers[k - 1])
            if i and t < .1: a = a + (255 - a) * (.55 * (1 - t / .1))
            p.stdin.write(np.clip(a, 0, 255).astype(np.uint8).tobytes())
    p.stdin.close(); assert p.wait() == 0; print(v['name'], 'ok', round(dur, 1), flush=True)
if __name__ == '__main__':
    S = json.load(open(sys.argv[1])); os.makedirs(sys.argv[2], exist_ok=True)
    for v in S:
        if len(sys.argv) < 4 or v['name'] in sys.argv[3:]: run(v, sys.argv[2])
