"""Своя музыка для каждого видео: мягкий фон, собирается по seed (тональность, темп, аккорды, тембр).
python3 gen/music.py SEED СЕКУНД out.wav"""
import numpy as np, sys, wave
SR = 48000
PROG = [[0, 7, 9, 5], [0, 5, 9, 7], [9, 5, 0, 7], [0, 9, 5, 7], [5, 7, 0, 9], [0, 4, 9, 5], [2, 7, 0, 9]]
def chord(root, minor):
    return [root, root + (3 if minor else 4), root + 7, root + (10 if minor else 11)]
def note(f, n, dec, bright, det):
    t = np.arange(n) / SR
    env = np.exp(-t * dec) * np.minimum(1, t / 0.012)
    s = sum(a * np.sin(2 * np.pi * f * h * t * (1 + det * (k % 2 * 2 - 1))) for k, (h, a) in enumerate([(1, 1), (2, .45 * bright), (3, .18 * bright), (4, .08 * bright)]))
    return s * env
def reverb(x, rng, sec=1.6, mix=.22):
    n = int(sec * SR); ir = rng.standard_normal(n) * np.exp(-np.arange(n) / SR * 4.2); ir[0] = 0
    L = len(x) + n; N = 1 << (L - 1).bit_length()
    w = np.fft.irfft(np.fft.rfft(x, N) * np.fft.rfft(ir, N), N)[:len(x)]
    w /= np.abs(w).max() + 1e-9
    return x * (1 - mix) + w * mix * np.abs(x).max()
def make(seed, dur):
    r = np.random.default_rng(seed)
    key = int(r.integers(0, 12)); bpm = float(r.uniform(78, 104)); beat = 60 / bpm
    prog = PROG[int(r.integers(len(PROG)))]; bright = float(r.uniform(.4, 1.2)); dec = float(r.uniform(1.6, 3.2))
    det = float(r.uniform(.0005, .003)); swing = float(r.uniform(0, .12)); kick_on = r.random() < .7; hat = float(r.uniform(.03, .08))
    n = int((dur + 1.0) * SR); out = np.zeros((2, n))
    base = 220 * 2 ** ((key - 9) / 12)
    hz = lambda st, o=0: base * 2 ** (st / 12 + o)
    bar = beat * 4; t = 0.0; i = 0
    while t < dur + .5:
        deg = prog[i % 4]; minor = deg in (2, 4, 9); notes = chord(deg, minor)
        # аккорд: два удара на такт, с небольшим арпеджио
        for hit in (0, 2.5 if r.random() < .5 else 2):
            for j, st in enumerate(notes):
                s0 = int((t + hit * beat + j * r.uniform(.005, .03)) * SR)
                ln = min(int(bar * SR), n - s0)
                if ln <= 0: continue
                v = note(hz(st), ln, dec, bright, det) * (.15 if hit else .2)
                pan = .5 + (j - 1.5) * .12
                out[0, s0:s0 + ln] += v * (1 - pan); out[1, s0:s0 + ln] += v * pan
        # мелодия: несколько нот из аккорда сверху
        for b in range(8):
            if r.random() < .45:
                s0 = int((t + b * beat / 2 + (swing * beat / 2 if b % 2 else 0)) * SR); ln = min(int(beat * SR), n - s0)
                if ln > 0:
                    v = note(hz(notes[int(r.integers(0, 4))], 1), ln, dec * 2.2, bright * .6, det) * .09
                    out[:, s0:s0 + ln] += v
        # бас
        s0 = int(t * SR); ln = min(int(bar * SR), n - s0)
        if ln > 0:
            tt = np.arange(ln) / SR; out[:, s0:s0 + ln] += np.sin(2 * np.pi * hz(deg, -2) * tt) * np.exp(-tt * 1.4) * np.minimum(1, tt / .02) * .22
        for b in range(4):
            s0 = int((t + b * beat) * SR)
            if kick_on and b in (0, 2) and s0 < n:
                ln = min(int(.25 * SR), n - s0); tt = np.arange(ln) / SR
                out[:, s0:s0 + ln] += np.sin(2 * np.pi * (48 + 70 * np.exp(-tt * 30)) * tt) * np.exp(-tt * 14) * .35
            for h in (0, .5):
                s1 = int((t + (b + h) * beat + (swing * beat / 2 if h else 0)) * SR)
                if s1 < n:
                    ln = min(int(.06 * SR), n - s1); nz = r.standard_normal(ln); nz = np.diff(nz, prepend=0)
                    out[:, s1:s1 + ln] += nz * np.exp(-np.arange(ln) / SR * 70) * hat * (1 if h else .6)
        t += bar; i += 1
    out = np.stack([reverb(out[0], r), reverb(out[1], r)])
    n = int(dur * SR); out = out[:, :n]
    fade = np.ones(n); f = int(.08 * SR); fade[:f] = np.linspace(0, 1, f); g = int(.7 * SR); fade[-g:] = np.linspace(1, 0, g)
    out *= fade; out *= .5 / (np.abs(out).max() + 1e-9)
    return out
def save(seed, dur, path):
    a = (make(seed, dur).T * 32767).astype(np.int16)
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(a.tobytes())
if __name__ == '__main__':
    save(int(sys.argv[1]), float(sys.argv[2]), sys.argv[3])
