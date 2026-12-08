"""Audio 100 % original, sintetizado por código: no hay derechos de terceros.

- 3 pistas musicales navideñas (dembow, tropical, pop) con campanitas y cascabeles.
- Librería de efectos: whoosh, swish, pop, tick, conteo + ding, brillo, fuegos, rodillos, clics y tecleo.
Salida: WAV estéreo 48 kHz, que render.py mezcla en el MP4 como AAC.
"""
import math
import numpy as np
from scipy.signal import butter, sosfilt

SR = 48000
rng = np.random.default_rng(7)

def _t(d): return np.arange(int(d * SR)) / SR
def _f(x, kind, fc, order=2):
    fc = np.clip(np.atleast_1d(np.asarray(fc, float)) / (SR / 2), 1e-4, 0.999)
    wn = float(fc[0]) if fc.size == 1 else [float(v) for v in fc]
    return sosfilt(butter(order, wn, kind, output="sos"), x)
def lp(x, fc, o=2): return _f(x, "lowpass", fc, o)
def hp(x, fc, o=2): return _f(x, "highpass", fc, o)
def bp(x, lo, hi, o=2): return _f(x, "bandpass", [lo, hi], o)
def env(n, a=0.002, d=0.2, curve=1.0):
    t = np.arange(n) / SR
    att = np.clip(t / max(a, 1e-4), 0, 1)
    dec = np.exp(-np.maximum(t - a, 0) / max(d, 1e-4) * curve)
    return att * dec
def noise(d): return rng.standard_normal(int(d * SR))
def _t(d): return np.arange(int(d * SR)) / SR
def midi(m): return 440 * 2 ** ((m - 69) / 12)

# ------------------------------------------------------------------ instrumentos
def kick(g=1.0):
    t = _t(0.45); f = 48 + 110 * np.exp(-t / 0.035)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(len(t), 0.001, 0.22)
    s += lp(noise(0.45), 3000) * env(len(t), 0.0005, 0.006) * 0.35
    return np.tanh(s * 1.6) * 0.95 * g

def snare(g=1.0):
    t = _t(0.25)
    body = np.sin(2 * np.pi * 190 * t) * env(len(t), 0.001, 0.05)
    nz = bp(noise(0.25), 1200, 7000) * env(len(t), 0.001, 0.09)
    return (body * 0.5 + nz * 0.9) * g

def clap(g=1.0):
    n = int(0.3 * SR); out = np.zeros(n)
    for k, dt in enumerate((0, 0.011, 0.022)):
        i = int(dt * SR); seg = bp(rng.standard_normal(n - i), 900, 5000) * env(n - i, 0.0008, 0.02 if k < 2 else 0.12)
        out[i:] += seg
    return out * 0.7 * g

def hat(g=1.0, open_=False):
    d = 0.18 if open_ else 0.05
    return hp(noise(d), 7000, 2) * env(int(d * SR), 0.0005, 0.06 if open_ else 0.014) * 0.45 * g

def jingle(g=1.0):
    """Cascabel navideño: ruido agudo + parciales metálicos breves."""
    d = 0.12; t = _t(d)
    s = hp(noise(d), 6000) * env(len(t), 0.001, 0.03) * 0.5
    for f in rng.uniform(5200, 8800, 4): s += np.sin(2 * np.pi * f * t) * env(len(t), 0.0005, 0.025) * 0.12
    return s * g

def bass(m, d, g=1.0):
    t = _t(d); f = midi(m)
    s = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(4 * np.pi * f * t) + 0.12 * np.sin(6 * np.pi * f * t)
    e = env(len(t), 0.004, d * 0.7) * (1 - np.clip((t - d + 0.03) / 0.03, 0, 1))
    return lp(np.tanh(s * 1.3) * e, 900) * 0.55 * g

def marimba(m, g=1.0, d=0.6):
    t = _t(d); f = midi(m)
    s = np.sin(2 * np.pi * f * t) * env(len(t), 0.001, 0.28) + 0.4 * np.sin(2 * np.pi * f * 4 * t) * env(len(t), 0.0005, 0.04)
    s += 0.12 * np.sin(2 * np.pi * f * 9.2 * t) * env(len(t), 0.0005, 0.015)
    return s * 0.32 * g

def bell(m, g=1.0, d=1.4):
    """Glockenspiel / campanita."""
    t = _t(d); f = midi(m); s = np.zeros_like(t)
    for r, a, dd in ((1, 1.0, 0.9), (2.76, 0.45, 0.35), (5.4, 0.25, 0.15), (8.9, 0.1, 0.06)):
        s += a * np.sin(2 * np.pi * f * r * t) * env(len(t), 0.0008, dd)
    return s * 0.22 * g

def pad(ms, d, g=1.0):
    t = _t(d); s = np.zeros_like(t)
    for m in ms:
        for det in (-0.08, 0.0, 0.08):
            ph = 2 * np.pi * midi(m + det) * t
            s += (2 * ((ph / (2 * np.pi)) % 1) - 1) * 0.25
    s = lp(s, 1800) * np.clip(t / 0.25, 0, 1) * np.clip((d - t) / 0.3, 0, 1)
    return s * 0.06 * g

# ------------------------------------------------------------------ pistas
CHORDS = {  # (raíz midi, notas del acorde)
    "Am": (45, [57, 60, 64]), "F": (41, [57, 60, 65]), "C": (48, [55, 60, 64]), "G": (43, [55, 59, 62]),
    "Dm": (50, [57, 62, 65]), "Bb": (46, [58, 62, 65]), "Em": (40, [55, 59, 64]), "D": (50, [54, 57, 62]),
}
TRACKS = {
    "dembow":   dict(bpm=96,  prog=["Am", "F", "C", "G"]),
    "tropical": dict(bpm=110, prog=["F", "C", "Dm", "Bb"]),
    "pop":      dict(bpm=118, prog=["C", "G", "Am", "F"]),
}

def _place(buf, x, t, g=1.0, pan=0.0):
    i = int(t * SR)
    if i >= buf.shape[1] or i + len(x) <= 0: return
    x = x[max(0, -i):]; i = max(0, i); n = min(len(x), buf.shape[1] - i)
    l, r = math.cos((pan + 1) * math.pi / 4), math.sin((pan + 1) * math.pi / 4)
    buf[0, i:i + n] += x[:n] * g * l * 1.414; buf[1, i:i + n] += x[:n] * g * r * 1.414

def music(style, dur, seed=1):
    cfg = TRACKS[style]; R = np.random.default_rng(seed)
    st = 60 / cfg["bpm"] / 4                       # semicorchea
    buf = np.zeros((2, int((dur + 2) * SR)))
    nbars = int(dur / (st * 16)) + 2
    K, J, C, B, M, BL, P = kick(), jingle(), clap(), None, None, None, None
    S = snare(); Hh = hat(); Ho = hat(open_=True)
    mel_patterns = [[0, 2, 1, 2, 0, 1, 2, 1], [2, 1, 0, 1, 2, 2, 1, 0], [0, 1, 2, 1, 0, 2, 1, 2]]
    for b in range(nbars):
        root, notes = CHORDS[cfg["prog"][b % 4]]; t0 = b * 16 * st
        _place(buf, pad(notes, 16 * st, 1.0), t0, 1.0)
        for s in range(16):
            t = t0 + s * st; sw = st * 0.12 if s % 2 else 0       # leve swing
            if style == "dembow":
                if s in (0, 4, 8, 12): _place(buf, K, t, 0.9)
                if s in (3, 6, 11, 14): _place(buf, S, t + sw, 0.55, 0.1)
                if s % 2 == 0: _place(buf, Hh, t, 0.5, 0.3)
                if s in (0, 3, 6, 8, 11, 14): _place(buf, bass(root, st * 2.6), t, 0.9)
                if s in (2, 6, 10, 14): _place(buf, marimba(notes[s // 4 % 3] + 12, 0.8), t + sw, 1.0, -0.3)
            elif style == "tropical":
                if s % 4 == 0: _place(buf, K, t, 0.85)
                if s in (4, 12): _place(buf, C, t, 0.5)
                if s % 4 == 2: _place(buf, Ho, t, 0.4, 0.3); _place(buf, bass(root + 12, st * 1.8), t, 0.8)
                if s in (0, 3, 6, 10, 12): _place(buf, marimba(notes[(s // 3) % 3] + 12, 0.9), t + sw, 1.0, -0.25)
            else:
                if s in (0, 8, 10): _place(buf, K, t, 0.85)
                if s in (4, 12): _place(buf, S, t, 0.6); _place(buf, C, t, 0.3)
                _place(buf, Hh, t, 0.32 if s % 2 else 0.45, 0.25)
                if s in (0, 2, 4, 6, 8, 10, 12, 14): _place(buf, bass(root, st * 1.7), t, 0.75)
            _place(buf, J, t + sw, 0.35 if s % 2 else 0.22, 0.45)                  # cascabeles navideños
        pat = mel_patterns[b % 3]
        for k, idx in enumerate(pat):                                             # campanitas (melodía)
            if R.random() < 0.82:
                _place(buf, bell(notes[idx] + 24, 0.9), t0 + k * 2 * st, 1.0, -0.15 + 0.3 * (k % 2))
    buf = buf[:, : int(dur * SR)]
    fade = np.clip((dur - np.arange(buf.shape[1]) / SR) / 0.35, 0, 1)
    return buf * fade

# ------------------------------------------------------------------ efectos
def whoosh(d=0.45, up=True, g=1.0):
    n = int(d * SR); x = noise(d); t = np.arange(n) / SR; out = np.zeros(n)
    segs = 12
    for k in range(segs):
        a, b = int(k * n / segs), int((k + 1) * n / segs)
        p = (k + 0.5) / segs; fc = 400 + (5000 if up else 2500) * (math.sin(math.pi * p) ** 1.2)
        seg = bp(x, fc * 0.5, min(fc * 1.6, 20000))[a:b]
        out[a:b] = seg
    e = np.sin(np.pi * np.clip(t / d, 0, 1)) ** 1.6
    return out * e * 0.9 * g

def swish(g=1.0): return whoosh(0.22, True, 0.45 * g)

def whip(g=1.0):
    return whoosh(0.32, True, 1.2 * g) + 0.3 * hp(noise(0.32), 2000) * env(int(0.32 * SR), 0.12, 0.05)

def riser(d=0.45, g=1.0):
    t = _t(d); f = 200 + 1600 * (t / d) ** 2
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.25 + bp(noise(d), 1500, 9000) * 0.5
    return s * (t / d) ** 1.5 * g

def pop(g=1.0, f0=900):
    t = _t(0.12); f = f0 * np.exp(-t / 0.03) + 300
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(len(t), 0.001, 0.04) * 0.6 * g

def tick(g=1.0, f=2400):
    t = _t(0.03); return np.sin(2 * np.pi * f * t) * env(len(t), 0.0005, 0.006) * 0.5 * g

def click(g=1.0):
    return hp(noise(0.02), 2500) * env(int(0.02 * SR), 0.0003, 0.004) * 0.8 * g

def ding(g=1.0):
    return (bell(84, 1.2, 1.2) + bell(91, 0.6, 1.2)) * g

def sparkle(g=1.0, d=0.9):
    out = np.zeros(int(d * SR))
    for k in range(9):
        s = bell(int(rng.choice([84, 86, 88, 91, 93, 96])), 0.5, 0.5); i = int(k * 0.07 * SR)
        out[i:i + len(s)] += s[: len(out) - i]
    return out * g

def boom(g=1.0):
    t = _t(1.6); f = 40 + 60 * np.exp(-t / 0.08)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * env(len(t), 0.002, 0.5)
    s += lp(noise(1.6), 800) * env(len(t), 0.002, 0.25) * 0.6
    cr = np.zeros(len(t))                                       # chisporroteo
    for i in rng.integers(int(0.3 * SR), int(1.5 * SR), 70): cr[i:i + 200] += hp(noise(200 / SR), 3000)[:len(cr[i:i + 200])] * 0.25
    return (s * 0.8 + cr) * g

def clunk(g=1.0):
    t = _t(0.18)
    s = np.sin(2 * np.pi * 110 * t) * env(len(t), 0.001, 0.05)
    s[: int(0.02 * SR)] += click(0.7)[: int(0.02 * SR)]
    return s * 0.8 * g

def crowd(d, g=1.0):
    x = bp(noise(d), 300, 2500); t = _t(d)
    return x * (0.5 + 0.5 * np.sin(2 * np.pi * t / 3.5) ** 2) * 0.12 * g

FX = dict(whoosh=whoosh, swish=swish, whip=whip, riser=riser, pop=pop, tick=tick, click=click, ding=ding,
          sparkle=sparkle, boom=boom, clunk=clunk)

def mix(style, dur, events, seed=1, music_gain=0.5):
    """events: [(t, nombre, ganancia, pan)] o (t,'roll',dur) o (t,'spin',dur) o (t,'type',n,dur) o (t,'crowd',dur)."""
    m = music(style, dur, seed)
    rms = np.sqrt(np.mean(m ** 2)) + 1e-9; m = m / rms * 0.1 * music_gain / 0.5
    fx = np.zeros_like(m)
    for e in events:
        t, k = e[0], e[1]
        if k == "roll":                                        # conteo: ticks que se aceleran y ding final
            d = e[2]; n = 16
            for i in range(n):
                p = i / n; tt = t + d * (1 - (1 - p) ** 2)
                _place(fx, tick(0.5, 1800 + 900 * p), tt, 0.8)
            _place(fx, ding(), t + d, 0.55)
        elif k == "spin":
            d = e[2]; tt = t
            while tt < t + d: _place(fx, click(0.35), tt, 0.7, 0.2); tt += 0.045
        elif k == "type":
            n, d = e[2], e[3]
            for i in range(n): _place(fx, click(0.5), t + d * i / n, 0.6, -0.2)
        elif k == "crowd":
            _place(fx, crowd(e[2]), t, 1.0)
        else:
            g = e[2] if len(e) > 2 else 1.0; pan = e[3] if len(e) > 3 else 0.0
            _place(fx, FX[k](), t, g, pan)
    # ducking suave de la música bajo los efectos
    envl = np.abs(fx).max(0); envl = lp(envl, 8)
    duck = 1 - 0.35 * np.clip(envl / (envl.max() + 1e-9), 0, 1)
    out = m * duck + fx * 0.9
    out = np.tanh(out * 1.4) / np.tanh(1.4)                    # limitador suave
    out = out / (np.abs(out).max() + 1e-9) * 0.89              # pico ~ -1 dBFS
    return out.astype(np.float32)

def write_wav(path, stereo):
    import wave
    x = (np.clip(stereo.T, -1, 1) * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(x.tobytes())
