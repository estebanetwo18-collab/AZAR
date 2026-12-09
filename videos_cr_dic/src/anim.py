"""Tutoriales animados con Keyla ilustrada (estilo explicativo 3D low-poly en tendencia).

Cada video es una lista de "beats": una línea de voz en off + un plano (close / wide / phone / card) +
pose de Keyla + elementos. La voz se sintetiza con Piper (voz femenina es_MX "claude", licencia Apache-2.0),
los tiempos de todo (subtítulos, cortes, efectos) salen de la duración real de cada línea y la boca de Keyla
se mueve con la envolvente de la voz.
"""
import hashlib, math, os, random, re, subprocess, wave
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.signal import resample_poly

import motion as M
from motion import paste, shadow, rrect, text_img, wrap, log, pill, pop_in, phone, ui_text, ui_status, ui_field, ui_button, ui_tap, typed, PW, PH
from reel import EXPO, IO, prog, clamp, font, ORANGE, WHITE
import audio
import char

ROOT = M.ROOT
TTS_MODEL = os.path.join(ROOT, "assets", "tts", "es_MX-claude-high.onnx")
VO_CACHE = os.path.join(ROOT, "out", "_vo")
YELLOW = (255, 214, 64); DARK = (22, 18, 34); FPS = M.FPS

# ------------------------------------------------------------------ efectos cómicos (sintetizados)
def _boing(g=1.0):
    t = audio._t(0.55); f = (320 * np.exp(-t / 0.35) + 120) * (1 + 0.12 * np.sin(2 * np.pi * 16 * t))
    return np.sin(2 * np.pi * np.cumsum(f) / audio.SR) * audio.env(len(t), 0.002, 0.25) * 0.55 * g
def _slide(g=1.0, up=True):
    t = audio._t(0.5); p = t / 0.5; f = 380 + 1100 * (p if up else 1 - p) ** 1.3
    return np.sin(2 * np.pi * np.cumsum(f * (1 + 0.01 * np.sin(2 * np.pi * 6 * t))) / audio.SR) * np.sin(np.pi * p) ** 0.6 * 0.35 * g
def _scratch(g=1.0):
    out = np.zeros(int(0.36 * audio.SR))
    for k, (a0, d) in enumerate(((0.0, 0.14), (0.17, 0.16))):
        n = int(d * audio.SR); t = np.arange(n) / audio.SR
        x = audio.bp(audio.noise(d), 600, 4000) * np.sin(np.pi * t / d)
        x = x * (0.6 + 0.4 * np.sin(2 * np.pi * (25 if k else 40) * t))
        i = int(a0 * audio.SR); out[i:i + n] += x[: len(out) - i]
    return out * 0.7 * g
def _tom(f0):
    t = audio._t(0.25); f = f0 * (1 + 0.6 * np.exp(-t / 0.02))
    return np.sin(2 * np.pi * np.cumsum(f) / audio.SR) * audio.env(len(t), 0.001, 0.12)
def _rimshot(g=1.0):
    out = np.zeros(int(1.3 * audio.SR))
    for t0, x in ((0.0, _tom(210)), (0.16, _tom(150)), (0.34, audio.hp(audio.noise(0.9), 5000) * audio.env(int(0.9 * audio.SR), 0.002, 0.35) * 0.6)):
        i = int(t0 * audio.SR); out[i:i + len(x)] += x[: len(out) - i]
    return out * 0.6 * g
audio.FX.update(boing=_boing, slide=_slide, slidedown=lambda g=1.0: _slide(g, False), scratch=_scratch, rimshot=_rimshot)

# ------------------------------------------------------------------ voz en off
def clean(s): return s.replace("*", "")

def tts(text, length_scale=0.95):
    """Sintetiza una línea (cacheada por hash). Devuelve float32 mono a 48 kHz."""
    os.makedirs(VO_CACHE, exist_ok=True)
    h = hashlib.md5(f"{text}|{length_scale}".encode()).hexdigest()[:12]
    p = os.path.join(VO_CACHE, h + ".wav")
    if not os.path.exists(p):
        tmp = p + f".{os.getpid()}.tmp.wav"
        subprocess.run(["python3", "-m", "piper", "-m", TTS_MODEL, "-f", tmp, "--length-scale", str(length_scale)],
                       input=text.encode(), check=True, capture_output=True)
        os.replace(tmp, p)
    with wave.open(p) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float32) / 32768; sr = w.getframerate()
    x = resample_poly(x, 320, 147) if sr == 22050 else x
    # recorte de silencios al inicio y al final
    a = np.abs(x); thr = 0.02 * a.max(); idx = np.where(a > thr)[0]
    x = x[max(0, idx[0] - 600): idx[-1] + 2400]
    return x / (np.abs(x).max() + 1e-9) * 0.9

class Beat:
    def __init__(self, vo, shot="close", pose=None, gap=0.22, draw=None, sfx=(), caption=None, hold=0.0, gags=()):
        self.vo, self.shot, self.pose, self.gap, self.draw, self.sfx_ = vo, shot, pose or {}, gap, draw, sfx
        self.gags = gags          # [(t relativo, tipo, texto/arg)] → chistes visuales con su sonido
        self.caption = caption; self.hold = hold

class Video:
    """beats + fondo + música → frame(t, fmt), sfx(), audio_bed."""
    def __init__(self, name, beats, bg, music="pop", seed=1, lead=0.15, tail=1.6):
        self.name, self.beats, self.bg, self.MUSIC, self.SEED = name, beats, bg, music, seed
        self.platform = (255, 226, 204)
        t = lead; self.vo = []
        for b in beats:
            x = tts(clean(b.vo)); b.t0 = t; b.dur = len(x) / audio.SR; b.t1 = t + b.dur
            b.gags = [((b.dur + 0.02) if g[0] == "END" else g[0],) + tuple(g[1:]) for g in b.gags]
            for g in b.gags:
                if g[0] >= b.dur - 0.05: b.hold = max(b.hold, {"rimshot": 0.9, "sweat": 0.6, "scratch": 0.35}.get(g[1], 0.3))
            self.vo.append((t, x)); t = b.t1 + b.gap + b.hold
            b.end = t
        beats[-1].end = t + tail
        self.DUR = round(beats[-1].end, 2)
        self.COVER_T = 0.9
        n = int(self.DUR * audio.SR) + 1; self.vo_track = np.zeros(n, np.float32)
        for t0, x in self.vo:
            i = int(t0 * audio.SR); self.vo_track[i:i + len(x)] += x[: n - i]
        # envolvente por fotograma para la boca
        hop = audio.SR // FPS; nf = int(self.DUR * FPS) + 2
        e = np.array([np.sqrt(np.mean(self.vo_track[i * hop:(i + 1) * hop] ** 2)) if i * hop < n else 0 for i in range(nf)])
        e = e / (np.percentile(e[e > 0.01], 90) + 1e-9) if (e > 0.01).any() else e
        self.mouth = np.clip(e * 1.15, 0, 1)
        self.captions = []
        for b in beats:
            for (c0, c1, s) in chunk_caption(b.caption or b.vo, b.t0, b.t1):
                self.captions.append((c0, c1, s))
        for b in beats: log(clean(b.vo))

    def beat_at(self, t):
        for b in self.beats:
            if t < b.end: return b
        return self.beats[-1]

    def sfx(self):
        ev = []
        for i, b in enumerate(self.beats):
            if i and b.shot != self.beats[i - 1].shot: ev.append((b.t0 - 0.12, "swish", 0.5))
            for e in b.sfx_: ev.append((b.t0 + e[0],) + tuple(e[1:]))
            for g in b.gags:
                s = GAG_SFX.get(g[1])
                if s: ev.append((b.t0 + g[0], s[0], s[1]))
        return ev

    def frame(self, t, fmt):
        b = self.beat_at(t); lt = t - b.t0
        cv = self.bg.draw(fmt, t)
        m = float(self.mouth[min(len(self.mouth) - 1, int(t * FPS))])
        m = round(m * 3) / 3                                   # boca en 4 posiciones (look de animación)
        # entrada de cada plano: pequeño zoom de cámara
        k = EXPO(prog(t, b.t0 - 0.15, b.t0 + 0.35)) if b is not self.beats[0] else EXPO(prog(t, 0, 0.4))
        ctx = dict(t=t, lt=lt, b=b, fmt=fmt, mouth=m, k=k, video=self)
        gz, gs = gag_pose(ctx)
        SHOTS[b.shot](cv, ctx)
        if b.draw: b.draw(cv, ctx)
        draw_gags(cv, ctx)
        draw_caption(cv, self.captions, t, fmt)
        z = 1.0 + 0.035 * (1 - k) + gz
        return M.finish(cv, z, gs, t)

# ------------------------------------------------------------------ subtítulos (píldoras oscuras arriba, palabra clave en amarillo)
def chunk_caption(s, t0, t1, maxw=3):
    words = s.split(); chunks, cur = [], []
    for w in words:
        cur.append(w)
        if (len(cur) == 1 and chunks and re.search(r"[.,?!:]$", w) and len(chunks[-1]) <= 3
                and not re.search(r"[.,?!:]$", chunks[-1][-1].replace("*", ""))):
            chunks[-1].append(w); cur = []; continue
        if len(cur) >= maxw or re.search(r"[.,?!:]$", w.replace("*", "")):
            chunks.append(cur); cur = []
    if cur:
        if chunks and len(cur) == 1 and len(chunks[-1]) < 4: chunks[-1] += cur
        else: chunks.append(cur)
    tot = sum(len(clean(" ".join(c))) + 3 for c in chunks); out = []; t = t0
    for c in chunks:
        d = (t1 - t0) * (len(clean(" ".join(c))) + 3) / tot
        out.append((t, t + d, " ".join(c))); t += d
    return out

@lru_cache(None)
def caption_img(s, size):
    words = s.split(); f = font("monti-Black", size); sp = f.getlength(" ")
    imgs = []
    hi = False
    for w in words:
        st = w.startswith("*"); en = w.endswith("*")
        if st: hi = True
        imgs.append(text_img(clean(w).upper(), "monti-Black", size, YELLOW if hi else WHITE))
        if en: hi = False
    tw = int(sum(i.width for i in imgs) + sp * 0.7 * (len(imgs) - 1)); th = max(i.height for i in imgs)
    padx, pady = int(size * 0.55), int(size * 0.34)
    im = rrect(tw + padx * 2, th + pady * 2, int(size * 0.45), DARK + (225,))
    x = padx
    for i in imgs:
        im.alpha_composite(i, (int(x), pady + (th - i.height) // 2)); x += i.width + sp * 0.7
    return shadow(im, 14, (0, 8), 0.3)

def draw_caption(cv, caps, t, fmt):
    size = 68 if fmt.tall else 56
    y = fmt.sy + 70 if fmt.tall else fmt.sy + 50
    for (c0, c1, s) in caps:
        if c0 - 0.02 <= t < c1 + 0.02:
            im = caption_img(s, size)
            while im.width > fmt.sw + 20 and size > 36:
                size -= 4; im = caption_img(s, size)
            p = EXPO(prog(t, c0, c0 + 0.18))
            paste(cv, im, fmt.cx, y + (1 - p) * 14, min(1, p * 2.5), 0.86 + 0.14 * p, text=True)
            log(clean(s))

# ------------------------------------------------------------------ fondos: degradé tipo atardecer con bokeh
class Gradient:
    def __init__(self, stops, seed=1, bokeh=14, floor=True, room=None):
        self.stops, self.floor, self.room = stops, floor, room
        R = random.Random(seed)
        self.bk = [(R.random(), R.random() * 0.75, R.uniform(0.02, 0.07), R.uniform(0, 6.3), R.uniform(0.1, 0.35), R.uniform(25, 70)) for _ in range(bokeh)]
        self.cache = {}

    def base(self, fmt):
        key = fmt.name
        if key in self.cache: return self.cache[key]
        W, H = fmt.W, fmt.H; y = np.linspace(0, 1, H)[:, None]
        pos = [p for p, _ in self.stops]; cols = np.array([c for _, c in self.stops], np.float32)
        arr = np.stack([np.interp(y[:, 0], pos, cols[:, i]) for i in range(3)], -1)[:, None, :].repeat(W, 1)
        rng = np.random.default_rng(5); arr = arr + rng.normal(0, 2.2, (H, W, 1))
        im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
        if self.room: self.room(im, fmt)
        self.cache[key] = im
        return im

    def draw(self, fmt, t):
        cv = self.base(fmt).copy(); W, H = fmt.W, fmt.H
        q = 4; lay = Image.new("RGBA", (W // q, H // q), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        for (x, y, r, ph, sp, a) in self.bk:
            xx = (x + 0.03 * math.sin(t * sp + ph)) * W / q; yy = (y + 0.02 * math.cos(t * sp + ph)) * H / q; rr = r * W / q
            al = int(a * (0.75 + 0.25 * math.sin(t * 1.3 + ph)))
            d.ellipse((xx - rr, yy - rr, xx + rr, yy + rr), fill=(255, 236, 214, al))
        lay = lay.filter(ImageFilter.GaussianBlur(3)).resize((W, H), Image.BILINEAR)
        cv.alpha_composite(lay)
        return cv

SUNSET = [(0, (74, 52, 150)), (0.45, (206, 92, 150)), (0.78, (255, 140, 96)), (1, (255, 186, 120))]
LAGOON = [(0, (30, 70, 140)), (0.5, (70, 150, 190)), (0.85, (255, 170, 130)), (1, (255, 200, 150))]
DUSK = [(0, (40, 30, 80)), (0.5, (120, 60, 150)), (0.85, (250, 120, 110)), (1, (255, 170, 120))]

def floor_shadow(cv, x, y, w):
    lay = Image.new("RGBA", cv.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.ellipse((x - w / 2, y - w * 0.09, x + w / 2, y + w * 0.09), fill=(40, 10, 40, 70))
    cv.alpha_composite(lay.filter(ImageFilter.GaussianBlur(14)))

# ------------------------------------------------------------------ Keyla en cada plano
def pose_for(ctx, extra=None):
    b = ctx["b"]; base = dict(b.pose); base.update(extra or {})
    P = char.auto_pose(ctx["t"], ctx["mouth"], base, seed=hash(b.vo) % 7)
    for k, v in ctx.get("gpose", {}).items(): setattr(P, k, v)
    return P

# ------------------------------------------------------------------ gags cómicos
GAG_SFX = {"shock": ("boom", 0.5), "boing": ("boing", 0.8), "burst": ("pop", 0.8), "sweat": ("slidedown", 0.7),
           "stars": ("sparkle", 0.6), "speed": ("whip", 0.8), "scratch": ("scratch", 0.8), "rimshot": ("rimshot", 0.8),
           "slide": ("slide", 0.7), "hearts": ("sparkle", 0.5)}

def _act(ctx, kind, dur):
    for g in ctx["b"].gags:
        if g[1] == kind and 0 <= ctx["lt"] - g[0] < dur: return (ctx["lt"] - g[0]) / dur, g
    return None, None

def gag_pose(ctx):
    """Modifica la pose de Keyla (ojos gigantes, boca abierta, rebote) y devuelve (zoom extra, temblor)."""
    gp = {}; z = 0.0; sh = 0.0
    p, _ = _act(ctx, "shock", 1.0)
    if p is not None:
        e = math.sin(math.pi * min(1, p * 1.6)) if p < 0.62 else max(0, 1 - (p - 0.62) / 0.38)
        gp.update(eyes=1 + 0.6 * e, brow=1.4 * e, mouth=max(ctx["mouth"], 0.9 * e), squash=1 + 0.08 * e)
        z += 0.10 * math.sin(math.pi * min(1, p * 3)) if p < 0.33 else 0.10 * max(0, 1 - (p - 0.33) * 1.5)
        sh += 10 * max(0, 1 - p * 2.5)
    p, _ = _act(ctx, "boing", 0.9)
    if p is not None: gp["squash"] = 1 + 0.16 * math.sin(p * 18) * (1 - p)
    p, _ = _act(ctx, "speed", 0.7)
    if p is not None: z += 0.05 * math.sin(math.pi * p)
    p, _ = _act(ctx, "rimshot", 1.2)
    if p is not None: gp.update(eyes=1.15, mouth=max(ctx["mouth"], 0.5)); z += 0.04 * math.sin(math.pi * min(1, p * 2))
    ctx["gpose"] = gp
    return z, sh

def head_xy(ctx):
    fmt = ctx["fmt"]; x, y, s = layout(fmt, ctx["b"].shot)
    up = 640 if ctx["b"].pose.get("sit") else 790
    return x, y - up * s, s

@lru_cache(None)
def burst_img(text, size, color, bg):
    """Estallido de cómic con texto (estrella de picos irregular)."""
    t = text_img(text.upper(), "monti-Black", size, color, max(3, size // 12), DARK)
    w, h = int(t.width * 1.55), int(t.height * 2.3)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    R = random.Random(len(text)); pts = []
    for i in range(22):
        ang = 2 * math.pi * i / 22; r = 1.0 if i % 2 == 0 else 0.74 + 0.08 * R.random()
        pts.append((w / 2 + math.cos(ang) * w / 2 * r * 0.98, h / 2 + math.sin(ang) * h / 2 * r * 0.98))
    d.polygon(pts, fill=DARK); 
    pts2 = [(w / 2 + (px - w / 2) * 0.9, h / 2 + (py - h / 2) * 0.86) for px, py in pts]
    d.polygon(pts2, fill=bg)
    im.alpha_composite(t, ((w - t.width) // 2, (h - t.height) // 2))
    log(text)
    return shadow(im, 12, (0, 8), 0.3)

def draw_gags(cv, ctx):
    fmt, t = ctx["fmt"], ctx["t"]; hx, hy, s = head_xy(ctx)
    lay = None
    for g in ctx["b"].gags:
        lt = ctx["lt"] - g[0]; kind = g[1]
        if kind == "burst" and 0 <= lt < 1.6:
            p, sc = pop_in(t, ctx["b"].t0 + g[0], 0.35); out = IO(prog(lt, 1.35, 1.6))
            size = 64 if fmt.tall else 52
            im = burst_img(g[2], size, WHITE if len(g) < 4 else g[3][0], ORANGE if len(g) < 4 else g[3][1])
            while im.width > fmt.sw - 60 and size > 36:
                size -= 4; im = burst_img(g[2], size, WHITE if len(g) < 4 else g[3][0], ORANGE if len(g) < 4 else g[3][1])
            dx, dy = (0.3, 0.24) if ctx["b"].shot == "close" else (0.5, 0.22)
            bx = fmt.X(dx) if len(g) < 5 else fmt.X(g[4][0]); by = fmt.Y(dy) if len(g) < 5 else fmt.Y(g[4][1])
            half = im.width * 0.56; bx = min(max(bx, fmt.sx + half), fmt.sx + fmt.sw - half)
            paste(cv, im, bx, by, p * (1 - out), sc * (1 + 0.03 * math.sin(lt * 20)), -6 + 3 * math.sin(lt * 7), text=True)
        elif kind == "sweat" and 0 <= lt < 1.6:
            q = prog(lt, 0, 1.6); lay = lay or Image.new("RGBA", cv.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
            x = hx + 120 * s; y = hy - 110 * s + 90 * s * q * q; r = 24 * s; a = int(255 * (1 - IO(prog(lt, 1.2, 1.6))))
            d.polygon([(x, y - r * 2.2), (x - r, y), (x + r, y)], fill=(130, 200, 255, a)); d.ellipse((x - r, y - r, x + r, y + r), fill=(130, 200, 255, a))
            d.ellipse((x - r * 0.45, y - r * 0.5, x - r * 0.05, y - r * 0.05), fill=(255, 255, 255, a))
        elif kind in ("stars", "hearts") and 0 <= lt < 1.4:
            lay = lay or Image.new("RGBA", cv.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
            a = int(255 * (1 - IO(prog(lt, 1.0, 1.4))))
            for i in range(5):
                ang = lt * 2.6 + i * 2 * math.pi / 5; x = hx + math.cos(ang) * 170 * s; y = hy - 150 * s + math.sin(ang) * 44 * s
                r = (20 + 6 * math.sin(lt * 9 + i)) * s
                if kind == "stars":
                    pts = [(x + math.cos(k * math.pi / 5 - math.pi / 2) * (r if k % 2 == 0 else r * 0.45), y + math.sin(k * math.pi / 5 - math.pi / 2) * (r if k % 2 == 0 else r * 0.45)) for k in range(10)]
                    d.polygon(pts, fill=YELLOW + (a,))
                else:
                    d.ellipse((x - r, y - r, x, y), fill=(255, 80, 110, a)); d.ellipse((x - 2, y - r, x + r - 2, y), fill=(255, 80, 110, a))
                    d.polygon([(x - r, y - r / 2), (x + r - 2, y - r / 2), (x, y + r * 0.7)], fill=(255, 80, 110, a))
        elif kind == "speed" and 0 <= lt < 0.7:
            lay = lay or Image.new("RGBA", cv.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
            a = int(170 * math.sin(math.pi * lt / 0.7)); R = random.Random(int(lt * 30))
            cx, cy = fmt.W / 2, fmt.H / 2
            for i in range(28):
                ang = R.uniform(0, 2 * math.pi); r0 = R.uniform(0.45, 0.6) * fmt.W; r1 = r0 + R.uniform(0.25, 0.5) * fmt.W
                d.line((cx + math.cos(ang) * r0, cy + math.sin(ang) * r0, cx + math.cos(ang) * r1, cy + math.sin(ang) * r1), fill=(255, 255, 255, a), width=R.randint(3, 8))
        elif kind == "shock" and 0 <= lt < 0.9:
            lay = lay or Image.new("RGBA", cv.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
            a = int(255 * (1 - prog(lt, 0.5, 0.9)))
            for i, ang in enumerate((-2.2, -1.57, -0.94)):                       # líneas de sorpresa sobre la cabeza
                x0 = hx + math.cos(ang) * 170 * s; y0 = hy - 40 * s + math.sin(ang) * 190 * s
                x1 = hx + math.cos(ang) * 230 * s; y1 = hy - 40 * s + math.sin(ang) * 260 * s
                d.line((x0, y0, x1, y1), fill=(30, 20, 16, a), width=max(3, int(10 * s)))
    if lay is not None: cv.alpha_composite(lay)

def layout(fmt, shot):
    """(x pies, y pies, escala) de Keyla por plano y formato."""
    if fmt.tall:
        return {"close": (fmt.cx, 2330, 1.75), "wide": (fmt.cx, 1560, 0.98), "phone": (250, 1980, 0.95),
                "card": (fmt.X(0.78), 1690, 0.8), "side": (fmt.X(0.27), 1640, 0.9)}[shot]
    return {"close": (fmt.cx, 1600, 1.3), "wide": (fmt.cx, 1060, 0.74), "phone": (205, 1330, 0.75),
            "card": (fmt.X(0.82), 1170, 0.62), "side": (fmt.X(0.25), 1110, 0.7)}[shot]

def draw_keyla(cv, ctx, shot=None, extra=None, dx=0):
    fmt = ctx["fmt"]; x, y, s = layout(fmt, shot or ctx["b"].shot)
    P = pose_for(ctx, extra); sh = shot or ctx["b"].shot
    if sh in ("wide", "side", "card") and not P.sit:
        floor_shadow(cv, x + dx, y - 6, 300 * s)
    char.draw_keyla(cv, x + dx, y, s, P)

def shot_close(cv, ctx): draw_keyla(cv, ctx, "close")
def shot_wide(cv, ctx): draw_keyla(cv, ctx, "wide")
def shot_side(cv, ctx): draw_keyla(cv, ctx, "side")
def shot_card(cv, ctx): draw_keyla(cv, ctx, "card")
def shot_none(cv, ctx): pass

def shot_phone(cv, ctx):
    """Celular grande al centro-derecha con la pantalla del paso; Keyla de cuerpo medio en la esquina."""
    fmt, b, lt = ctx["fmt"], ctx["b"], ctx["lt"]
    screen = b.pose.get("screen")
    sc = (0.86 if fmt.tall else 0.66)
    x = fmt.X(0.64) if fmt.tall else fmt.X(0.66); y = fmt.Y(0.64) if fmt.tall else fmt.Y(0.6)
    k = ctx["k"]
    im = phone(lambda img, tt: SCREENS[screen](img, lt, b), ctx["t"])
    paste(cv, im, x, y + (1 - k) * 90, 1, sc * (0.94 + 0.06 * k), -3 + 3 * k)
    draw_keyla(cv, ctx, "phone", dict(arm_r=(70, 40), hand_r="point", look=1, tilt=-4))
    n = b.pose.get("step")
    if n:
        p, s = pop_in(ctx["t"], b.t0 + 0.1)
        paste(cv, num_badge(str(n), 120 if fmt.tall else 90), x - 290 * sc, y - 440 * sc, p, s, text=True)

SHOTS = {"close": shot_close, "wide": shot_wide, "phone": shot_phone, "side": shot_side, "card": shot_card, "none": shot_none}

@lru_cache(None)
def num_badge(s, size):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse((0, 0, size - 1, size - 1), fill=YELLOW)
    d.text((size / 2, size / 2 + 2), s, font=font("monti-Black", int(size * 0.6)), fill=DARK, anchor="mm"); log(s)
    return shadow(im, 10, (0, 6), 0.3)

# ------------------------------------------------------------------ pantallas del registro (maqueta genérica, sin marca)
def scr_header(d, title):
    ui_status(d)
    ui_text(d, (44, 120), title, 44, "monti-Black", M.INK)

def scr_inicio(img, lt, b):
    d = ImageDraw.Draw(img); ui_status(d)
    d.rounded_rectangle((40, 120, PW - 40, 470), 36, fill=(255, 226, 206))
    for i, c in enumerate([(255, 160, 110), (250, 120, 90), (255, 200, 150)]):
        d.ellipse((90 + i * 120, 220, 190 + i * 120, 320), fill=c)
    ui_text(d, (PW / 2, 400), "Deportes en vivo", 34, "monti-Black", M.INK, "mm")
    ui_text(d, (PW / 2, 560), "Creá tu cuenta", 40, "monti-Black", M.INK, "mm")
    ui_text(d, (PW / 2, 612), "en unos pocos pasos", 28, "mont-SemiBold", (110, 106, 100), "mm")
    tp = b.pose.get("tap", 1.2); pressed = tp < lt < tp + 0.25
    ui_button(d, 700, "Registrate", pressed)
    ui_tap(img, PW / 2 + 60, 746, prog(lt, tp, tp + 0.6))

def scr_datos(img, lt, b):
    d = ImageDraw.Draw(img); scr_header(d, "Tus datos")
    sp = b.pose.get("speed", 1.0)
    vals = [("Nombre", "Keyla", 0.3), ("Correo", "keyla@correo.com", 1.0), ("Teléfono", "8888 8888", 2.0)]
    for i, (lab, v, t0) in enumerate(vals):
        t0 *= sp; dur = 0.6 * sp
        ui_field(d, 210 + i * 150, lab, typed(v, lt, t0, dur), focus=t0 <= lt < t0 + dur + 0.2, done=lt > t0 + dur + 0.2)
    ui_button(d, 720, "Continuar", pressed=lt > 3.0 * sp)
    ui_tap(img, PW / 2, 766, prog(lt, 3.0 * sp, 3.0 * sp + 0.6))

def scr_terminos(img, lt, b):
    d = ImageDraw.Draw(img); scr_header(d, "Casi listo")
    ui_text(d, (44, 220), "Revisá y aceptá para", 30, "mont-SemiBold", (90, 86, 80))
    ui_text(d, (44, 262), "crear tu cuenta.", 30, "mont-SemiBold", (90, 86, 80))
    on = lt > 0.9
    d.rounded_rectangle((44, 360, 100, 416), 12, fill=(46, 170, 90) if on else WHITE, outline=(46, 170, 90) if on else (200, 196, 190), width=4)
    if on:
        d.line((58, 388, 70, 402), fill=WHITE, width=6); d.line((70, 402, 90, 374), fill=WHITE, width=6)
    ui_text(d, (124, 368), "Acepto los términos", 30, "mont-Bold", M.INK)
    ui_text(d, (124, 406), "y condiciones", 30, "mont-Bold", M.INK)
    ui_tap(img, 72, 388, prog(lt, 0.8, 1.4))
    ui_button(d, 720, "Crear cuenta", pressed=lt > 2.0)
    ui_tap(img, PW / 2, 766, prog(lt, 2.0, 2.6))

def scr_verif(img, lt, b):
    d = ImageDraw.Draw(img); scr_header(d, "Verificá tu cuenta")
    ui_text(d, (44, 220), "Te enviamos un mensaje.", 30, "mont-SemiBold", (90, 86, 80))
    ui_text(d, (44, 262), "Ingresá los 6 dígitos:", 30, "mont-SemiBold", (90, 86, 80))
    digs = "482913"; n = int(clamp(prog(lt, 0.7, 2.0)) * 6)
    for i in range(6):
        x = 44 + i * 74
        d.rounded_rectangle((x, 340, x + 62, 430), 14, fill=WHITE, outline=ORANGE if i == n else (220, 216, 210), width=4 if i == n else 2)
        if i < n: d.text((x + 31, 386), digs[i], font=font("mont-ExtraBold", 44), fill=M.INK, anchor="mm")
    ui_button(d, 720, "Verificar", pressed=lt > 2.3)
    ui_tap(img, PW / 2, 766, prog(lt, 2.3, 2.9))

def scr_listo(img, lt, b):
    d = ImageDraw.Draw(img); ui_status(d)
    p = EXPO(prog(lt, 0.1, 0.6)); r = 110 * p
    d.ellipse((PW / 2 - r, 380 - r, PW / 2 + r, 380 + r), fill=(46, 170, 90))
    if p > 0.6:
        d.line((PW / 2 - 50, 382, PW / 2 - 12, 420), fill=WHITE, width=16); d.line((PW / 2 - 12, 420, PW / 2 + 56, 340), fill=WHITE, width=16)
    ui_text(d, (PW / 2, 580), "¡Cuenta creada!", 44, "monti-Black", M.INK, "mm")
    ui_text(d, (PW / 2, 636), "Ya podés entrar", 30, "mont-SemiBold", (110, 106, 100), "mm")

def scr_vivo(img, lt, b):
    """Sección de deportes en vivo (genérica): marcadores con minuto corriendo, sin cuotas ni montos."""
    d = ImageDraw.Draw(img); scr_header(d, "En vivo")
    games = [("SAP", "HER", "1 - 0", 23), ("CAR", "ALA", "0 - 0", 41), ("CRC", "PAN", "2 - 1", 67)]
    for i, (a, bb, sc_, mn) in enumerate(games):
        y = 210 + i * 170
        d.rounded_rectangle((40, y, PW - 40, y + 140), 26, fill=WHITE, outline=(230, 226, 220), width=2)
        d.ellipse((60, y + 22, 84, y + 46), fill=(230, 50, 50))
        ui_text(d, (96, y + 22), f"EN VIVO · {mn + int(lt)}'", 22, "mont-Bold", (230, 50, 50))
        ui_text(d, (64, y + 70), f"{a}", 36, "monti-Black", M.INK)
        ui_text(d, (PW / 2, y + 90), sc_, 40, "monti-Black", M.INK, "mm")
        ui_text(d, (PW - 64, y + 70), f"{bb}", 36, "monti-Black", M.INK, "ra")

SCREENS = {"inicio": scr_inicio, "datos": scr_datos, "terminos": scr_terminos, "verif": scr_verif, "listo": scr_listo, "vivo": scr_vivo}

# ------------------------------------------------------------------ piezas de la referencia
def label(cv, ctx, t0, s, x, y, px, py, t_out=None, size=None):
    """Etiqueta blanca con texto oscuro y una línea que apunta al objeto (px, py)."""
    fmt = ctx["fmt"]; t = ctx["t"]; size = size or (44 if fmt.tall else 36)
    p, sc = pop_in(t, t0, 0.35)
    if p <= 0: return
    out = IO(prog(t, t_out, t_out + 0.25)) if t_out else 0
    a = p * (1 - out)
    lay = Image.new("RGBA", cv.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    q = EXPO(prog(t, t0 + 0.1, t0 + 0.45))
    d.line((x, y, x + (px - x) * q, y + (py - y) * q), fill=(255, 255, 255, int(230 * a)), width=5)
    if q > 0.95: d.ellipse((px - 9, py - 9, px + 9, py + 9), fill=(255, 255, 255, int(255 * a)))
    cv.alpha_composite(lay)
    paste(cv, tag_img(s, size), x, y, a, sc, text=True)

@lru_cache(None)
def tag_img(s, size):
    t = text_img(s.upper(), "monti-Black", size, DARK)
    im = rrect(t.width + size, t.height + int(size * 0.6), int(size * 0.4), (255, 255, 255, 245))
    im.alpha_composite(t, (size // 2, int(size * 0.3)))
    return shadow(im, 10, (0, 6), 0.25)

@lru_cache(None)
def glass_card(title, items, w, size):
    """Tarjeta translúcida con lista numerada (como en la referencia)."""
    lh = int(size * 1.9); h = int(size * 1.6) + lh * len(items) + int(size * 0.9)
    im = rrect(w, h, int(size * 0.9), (255, 255, 255, 70), outline=(255, 255, 255, 170), width=3)
    d = ImageDraw.Draw(im)
    d.text((size, int(size * 0.55)), title.upper(), font=font("monti-Black", int(size * 0.85)), fill=WHITE); log(title)
    for i, s in enumerate(items):
        y = int(size * 1.7) + i * lh
        d.ellipse((size, y, size + int(size * 1.3), y + int(size * 1.3)), fill=YELLOW)
        d.text((size + size * 0.65, y + size * 0.67), str(i + 1), font=font("monti-Black", int(size * 0.8)), fill=DARK, anchor="mm")
        d.text((size * 2.8, y + size * 0.67), s, font=font("monti-Black", size), fill=WHITE, anchor="lm"); log(s)
    return shadow(im, 20, (0, 12), 0.2)

def glass(cv, ctx, t0, title, items, x, y, reveal=None, w=None, size=None):
    fmt = ctx["fmt"]; t = ctx["t"]
    w = w or (int(fmt.sw * 0.9) if fmt.tall else 560); size = size or (50 if fmt.tall else 38)
    reveal = reveal or [t0 + 0.3 + 0.5 * i for i in range(len(items))]
    n = sum(1 for r in reveal if t >= r)
    im = glass_card(title, tuple(items[:n]) + tuple("" for _ in items[n:]), w, size)
    p, sc = pop_in(t, t0, 0.4)
    paste(cv, im, x, y, p, sc, text=True)

def stopwatch(cv, ctx, x, y, size, t_start, t_stop, secs_stop, fast=True):
    """Cronómetro: arranca en t_start y se congela en secs_stop al llegar a t_stop (corre acelerado: se avisa)."""
    t = ctx["t"]
    el = 0 if t < t_start else secs_stop * clamp((t - t_start) / (t_stop - t_start))
    im = M.stopwatch(0, 0, 999, size) if False else None
    S = size; im = Image.new("RGBA", (S + 40, S + 80), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    cx, cy, r = (S + 40) / 2, 40 + S / 2, S / 2
    d.rounded_rectangle((cx - 26, 6, cx + 26, 36), 8, fill=DARK)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=WHITE, outline=DARK, width=12)
    d.pieslice((cx - r + 18, cy - r + 18, cx + r - 18, cy + r - 18), -90, -90 + 6 * el, fill=ORANGE)
    d.ellipse((cx - r + 44, cy - r + 44, cx + r - 44, cy + r - 44), fill=WHITE)
    s = f"0:{int(el):02d}"; log("0:00")
    d.text((cx, cy + 4), s, font=font("monti-Black", int(S * 0.26)), fill=DARK, anchor="mm")
    im = shadow(im, 16, (0, 10), 0.3)
    p, sc = pop_in(t, ctx["video"].beats[0].t0 + 0.2, 0.4)
    stopped = t >= t_stop
    pulse = 1 + 0.08 * math.sin(math.pi * prog(t, t_stop, t_stop + 0.35))
    paste(cv, im, x, y, p, sc * pulse, text=True)
    if fast and t_start < t < t_stop:
        paste(cv, tag_img("▶▶ acelerado", int(size * 0.13)), x, y + size * 0.72, 1, 1, text=True)

def cta(cv, ctx, t0, y=None):
    fmt = ctx["fmt"]
    y = y or (fmt.Y(0.86) if fmt.tall else fmt.Y(0.8))
    M.cta(cv, ctx["t"], t0, fmt, y)

# ------------------------------------------------------------------ audio final: voz + cama musical con ducking
def mix_final(video):
    bed = audio.mix(video.MUSIC, video.DUR, video.sfx(), seed=video.SEED, music_gain=0.5)
    n = min(bed.shape[1], len(video.vo_track)); bed = bed[:, :n]; vo = video.vo_track[:n]
    env = audio.lp(np.abs(vo), 6); env = np.clip(env / (env.max() + 1e-9) * 3, 0, 1)
    bed = bed * (0.30 * (1 - 0.55 * env))
    out = bed + vo[None, :] * 0.95
    out = np.tanh(out * 1.2) / np.tanh(1.2)
    return (out / (np.abs(out).max() + 1e-9) * 0.89).astype(np.float32)

def render(video, fmt, out_path, cover_path=None):
    W, H = fmt.W, fmt.H; n = int(round(video.DUR * FPS))
    tmp = out_path + ".sinaudio.mp4"; wav = out_path + ".wav"
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-maxrate", "10M", "-bufsize", "20M",
           "-pix_fmt", "yuv420p", "-profile:v", "high", "-movflags", "+faststart", "-an", tmp]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE); viol = []
    for i in range(n):
        t = i / FPS; M.BOXES.clear()
        im = video.frame(t, fmt)
        for (x0, y0, x1, y1) in M.BOXES:
            sx0, sy0, sx1, sy1 = fmt.stage
            if x0 < sx0 - 24 or x1 > sx1 + 24 or y0 < sy0 - 24 or y1 > sy1 + 24: viol.append((round(t, 2), (x0, y0, x1, y1)))
        if cover_path and i == int(video.COVER_T * FPS): im.save(cover_path)
        pr.stdin.write(im.tobytes())
    pr.stdin.close(); pr.wait()
    audio.write_wav(wav, mix_final(video))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-i", wav, "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
                    "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", "-movflags", "+faststart", out_path], check=True)
    os.remove(tmp); os.remove(wav)
    return viol
