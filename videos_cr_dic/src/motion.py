"""Motor de animación para los tutoriales animados de Costa Rica (dic. 2026).

Estilo "en tendencia": subtítulos grandes que entran palabra por palabra con la palabra activa resaltada,
Keyla como sticker recortado con borde blanco, celular con la pantalla del registro y toques, zoom punches,
tarjetas, burbujas de comentario y cronómetro. Un mismo escenario se renderiza en 9:16 y 1:1.

Reutiliza las tipografías, el easing y el audio original de reels-diciembre/src.
"""
import math, os, random, subprocess, sys
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REELS = os.path.join(os.path.dirname(ROOT), "reels-diciembre")
sys.path.insert(0, os.path.join(REELS, "src"))
import reel                      # tipografías (Montserrat itálica), easing
import audio                     # música y efectos originales sintetizados
from reel import EXPO, IO, prog, clamp, font, ORANGE, GOLD, WHITE, BLACK

FPS = 30
CREAM = (246, 238, 226); INK = (18, 16, 14); SOFT = (255, 214, 190)

# ------------------------------------------------------------------ formatos
class Fmt:
    """Lienzo + escenario. En 9:16 el escenario (donde va todo lo importante) respeta las zonas seguras
    de Reels (14 % arriba, 35 % abajo, 6 % a los lados). En 1:1 ocupa casi todo el cuadro."""
    def __init__(self, name):
        self.name = name
        if name == "9x16":
            self.W, self.H = 1080, 1920
            self.stage = (64, 268, 1016, 1248)
        else:
            self.W, self.H = 1080, 1080
            self.stage = (56, 56, 1024, 1024)
        x0, y0, x1, y1 = self.stage
        self.sx, self.sy, self.sw, self.sh = x0, y0, x1 - x0, y1 - y0
        self.cx = (x0 + x1) / 2
        self.tall = name == "9x16"

    def X(self, u): return self.sx + u * self.sw          # coordenadas relativas al escenario (0..1)
    def Y(self, v): return self.sy + v * self.sh

FMTS = [Fmt("9x16"), Fmt("1x1")]

# ------------------------------------------------------------------ registro de texto (para el checklist)
TEXT_LOG = set()          # todo texto escrito en pantalla
BOXES = []                # cajas de texto por fotograma (control de zonas seguras)

def log(s): TEXT_LOG.add(s)

# ------------------------------------------------------------------ utilidades de dibujo
def paste(cv, img, x, y, alpha=1.0, scale=1.0, rot=0.0, anchor="c", text=False):
    if img is None or alpha <= 0.003 or scale <= 0.01: return
    if abs(scale - 1) > 1e-3:
        img = img.resize((max(1, int(img.width * scale)), max(1, int(img.height * scale))), Image.BILINEAR)
    if rot: img = img.rotate(rot, resample=Image.BICUBIC, expand=True)
    if alpha < 0.999:
        img = img.copy(); img.putalpha(img.getchannel("A").point(lambda v: int(v * alpha)))
    w, h = img.size
    x0, y0 = {"c": (x - w / 2, y - h / 2), "tl": (x, y), "bc": (x - w / 2, y - h), "tc": (x - w / 2, y),
              "lc": (x, y - h / 2), "rc": (x - w, y - h / 2), "bl": (x, y - h), "br": (x - w, y - h)}[anchor]
    x0, y0 = int(round(x0)), int(round(y0))
    if text and alpha > 0.6:
        bb = img.getchannel("A").point(lambda v: 255 if v > 90 else 0).getbbox()
        if bb: BOXES.append((x0 + bb[0], y0 + bb[1], x0 + bb[2], y0 + bb[3]))
    W, H = cv.size
    sx, sy, ex, ey = max(0, -x0), max(0, -y0), min(w, W - x0), min(h, H - y0)
    if ex <= sx or ey <= sy: return
    part = img.crop((sx, sy, ex, ey)) if (sx or sy or ex < w or ey < h) else img
    cv.alpha_composite(part, (x0 + sx, y0 + sy))

def shadow(img, blur=14, off=(0, 10), op=0.35, color=(0, 0, 0)):
    pad = blur * 3
    out = Image.new("RGBA", (img.width + pad * 2, img.height + pad * 2), (0, 0, 0, 0))
    sh = Image.new("RGBA", img.size, color + (0,)); sh.putalpha(img.getchannel("A").point(lambda v: int(v * op)))
    out.alpha_composite(sh, (pad + off[0], pad + off[1])); out = out.filter(ImageFilter.GaussianBlur(blur))
    out.alpha_composite(img, (pad, pad))
    return out

def rrect(w, h, r, fill, outline=None, width=0):
    im = Image.new("RGBA", (int(w), int(h)), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((0, 0, int(w) - 1, int(h) - 1), int(r), fill=fill, outline=outline, width=width)
    return im

@lru_cache(None)
def text_img(s, kind="monti-Black", size=80, color=WHITE, stroke=0, stroke_color=INK, track=0.0):
    log(s)
    f = font(kind, size)
    l, t, r, b = f.getbbox(s, stroke_width=stroke)
    pad = stroke + 6 + int(size * 0.12)
    w = int(f.getlength(s) + track * max(0, len(s) - 1)) + pad * 2 + int(size * 0.2)
    h = int(size * 1.35) + pad * 2
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if track:
        x = pad
        for ch in s:
            d.text((x, pad - t + int(size * 0.05)), ch, font=f, fill=color, stroke_width=stroke, stroke_fill=stroke_color)
            x += f.getlength(ch) + track
    else:
        d.text((pad, pad - t + int(size * 0.05)), s, font=f, fill=color, stroke_width=stroke, stroke_fill=stroke_color)
    bb = im.getbbox()
    return im.crop(bb) if bb else im

def wrap(words, kind, size, maxw):
    f = font(kind, size); lines, cur = [], []
    for w in words:
        test = " ".join(cur + [w])
        if cur and f.getlength(test) > maxw: lines.append(cur); cur = [w]
        else: cur.append(w)
    if cur: lines.append(cur)
    return lines

# ------------------------------------------------------------------ fondos (cada video con el suyo)
class Background:
    """Fondos planos con movimiento sutil: manchas de color que derivan, grano y una grilla tenue.
    styles: cream (papel claro), ink (negro cálido), orange (naranja pleno)."""
    def __init__(self, style="ink", seed=1, grid=False):
        self.style, self.grid = style, grid
        R = random.Random(seed)
        self.blobs = [(R.uniform(0, 1), R.uniform(0, 1), R.uniform(0.35, 0.6), R.uniform(0, 6.28), R.uniform(0.15, 0.3)) for _ in range(3)]
        self.cache = {}

    def base(self, W, H):
        if (W, H) in self.cache: return self.cache[(W, H)]
        c = {"cream": CREAM, "ink": (20, 16, 13), "orange": (255, 96, 40)}[self.style]
        im = Image.new("RGB", (W, H), c)
        if self.grid:
            d = ImageDraw.Draw(im); gc = tuple(max(0, v - 14) for v in c) if self.style != "ink" else (36, 30, 26)
            for x in range(0, W, 90): d.line((x, 0, x, H), fill=gc, width=2)
            for y in range(0, H, 90): d.line((0, y, W, y), fill=gc, width=2)
        rng = np.random.default_rng(3)
        g = rng.normal(0, 5 if self.style == "ink" else 4, (H // 2, W // 2, 1))
        arr = np.asarray(im, np.float32) + np.repeat(np.repeat(g, 2, 0), 2, 1)
        im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
        self.cache[(W, H)] = im
        return im

    def draw(self, W, H, t):
        cv = self.base(W, H).copy()
        q = 8; lay = Image.new("RGBA", (W // q, H // q), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        col = {"cream": (255, 140, 80), "ink": (255, 90, 31), "orange": (255, 190, 90)}[self.style]
        op = {"cream": 70, "ink": 95, "orange": 110}[self.style]
        for i, (bx, by, r, ph, sp) in enumerate(self.blobs):
            x = (bx + 0.08 * math.sin(t * sp + ph)) * W / q; y = (by + 0.06 * math.cos(t * sp * 1.3 + ph)) * H / q
            rr = r * W / q
            d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=(col if i != 1 else GOLD) + (op if i != 1 else op // 2,))
        lay = lay.filter(ImageFilter.GaussianBlur(14)).resize((W, H), Image.BILINEAR)
        cv.alpha_composite(lay)
        return cv

# ------------------------------------------------------------------ Keyla como sticker
CUTS = {"P1": "P1_microfono.png", "P2": "P2_casino_lentes.png", "P3": "P3_selva_senalando.png"}

@lru_cache(None)
def sticker(pose, outline=12):
    """Recorte de Keyla con borde blanco tipo sticker y sombra suave (sin alterar su cara ni su cuerpo)."""
    im = Image.open(os.path.join(REELS, "assets", "keyla", "cutouts", CUTS[pose])).convert("RGBA")
    im = im.crop(im.getbbox())
    a = im.getchannel("A").point(lambda v: 255 if v > 110 else 0)
    pad = outline + 4
    big = Image.new("L", (im.width + pad * 2, im.height + pad * 2), 0); big.paste(a, (pad, pad))
    edge = big.filter(ImageFilter.MaxFilter(outline * 2 + 1)).filter(ImageFilter.GaussianBlur(1.2))
    out = Image.new("RGBA", big.size, (255, 255, 255, 0)); out.putalpha(edge)
    out.alpha_composite(im, (pad, pad))
    return out

def keyla(cv, pose, t, x, y_bottom, height, t_in=0.0, frm="bottom", bob=1.0, rot=0.0, alpha=1.0):
    """Dibuja el sticker con entrada expo-out y un vaivén leve (respira)."""
    p = EXPO(prog(t, t_in, t_in + 0.55))
    if p <= 0: return
    st = sticker(pose); s = height / st.height
    dy = (1 - p) * {"bottom": 420, "none": 0}.get(frm, 420)
    dx = (1 - p) * {"left": -700, "right": 700}.get(frm, 0)
    sway = math.sin(t * 1.6) * 6 * bob; r = rot + math.sin(t * 1.1) * 1.2 * bob
    sc = s * (0.92 + 0.08 * p) * (1 + 0.012 * math.sin(t * 2.2) * bob)
    paste(cv, shadow(st, 18, (0, 14), 0.28), x + dx, y_bottom + dy + sway + 18 * sc, alpha * min(1, p * 1.6), sc, r, anchor="bc")

# ------------------------------------------------------------------ subtítulos palabra por palabra
class Caption:
    """Subtítulo grande estilo CapCut: cada palabra salta (escala expo-out) al ritmo indicado y la palabra
    activa se pinta de color. lines: lista de (t_inicio, t_fin, texto). '*palabra*' = destacada siempre."""
    def __init__(self, items, size=86, color=WHITE, hi=GOLD, stroke=7, maxw=None, wps=3.2):
        self.items, self.size, self.color, self.hi, self.stroke, self.maxw, self.wps = items, size, color, hi, stroke, maxw, wps
        for _, _, s in items: log(s.replace("*", ""))

    def draw(self, cv, t, fmt, cy, maxw=None):
        maxw = maxw or self.maxw or fmt.sw - 20
        for t0, t1, s in self.items:
            if not (t0 <= t < t1 + 0.25): continue
            words = s.split(" "); clean = [w.replace("*", "") for w in words]
            size = self.size
            while True:
                lines = wrap(clean, "monti-Black", size, maxw)
                if len(lines) <= 3 or size < 50: break
                size -= 6
            lh = size * 1.12; y = cy - lh * len(lines) / 2
            k = 0; out = IO(prog(t, t1, t1 + 0.2))
            step = min(1 / self.wps, (t1 - t0 - 0.3) / max(1, len(words)))
            f = font("monti-Black", size); sp = f.getlength(" ")
            for ln in lines:
                imgs = []
                for w in ln:
                    raw = words[k]; ti = t0 + k * step; k += 1
                    active = ti <= t < ti + step + 0.05 or raw.startswith("*")
                    col = self.hi if active else self.color
                    imgs.append((text_img(w, "monti-Black", size, col, self.stroke, INK), ti))
                tw = sum(im.width for im, _ in imgs) + sp * 0.6 * (len(imgs) - 1)
                x = fmt.cx - tw / 2
                for im, ti in imgs:
                    p = EXPO(prog(t, ti, ti + 0.28))
                    if p > 0:
                        sc = 0.6 + 0.4 * p + 0.08 * math.sin(math.pi * min(1, p * 1.2))
                        paste(cv, im, x + im.width / 2, y + lh / 2 + (1 - p) * 16 - out * 30, min(1, p * 2) * (1 - out), sc, text=True)
                    x += im.width + sp * 0.6
                y += lh

# ------------------------------------------------------------------ piezas gráficas
@lru_cache(None)
def pill(s, size=44, fill=ORANGE, color=WHITE, padx=34, pady=18, kind="monti-Black"):
    t = text_img(s, kind, size, color)
    im = rrect(t.width + padx * 2, t.height + pady * 2, (t.height + pady * 2) / 2, fill + (255,))
    im.alpha_composite(t, (padx, pady)); return im

def pop_in(t, t0, d=0.4):
    p = EXPO(prog(t, t0, t0 + d))
    return p, (0.4 + 0.6 * p) + 0.1 * math.sin(math.pi * min(1, p * 1.15))

def tag(cv, t, t0, s, x, y, size=40, fill=ORANGE, color=WHITE, rot=-3, t_out=None, anchor_left=False):
    p, sc = pop_in(t, t0)
    if p <= 0: return
    out = IO(prog(t, t_out, t_out + 0.3)) if t_out else 0
    im = shadow(pill(s, size, fill, color), 10, (0, 6), 0.3)
    if anchor_left: x = x + im.width * sc / 2
    paste(cv, im, x, y, p * (1 - out), sc * (1 - 0.3 * out), rot, text=True)

def arrow(cv, t, t0, x0, y0, x1, y1, color=WHITE, width=9, bend=0.25):
    """Flecha dibujada a mano que se traza (expo)."""
    p = EXPO(prog(t, t0, t0 + 0.5))
    if p <= 0: return
    mx, my = (x0 + x1) / 2 - (y1 - y0) * bend, (y0 + y1) / 2 + (x1 - x0) * bend
    u = np.linspace(0, p, 40)
    pts = [((1 - a) ** 2 * x0 + 2 * (1 - a) * a * mx + a * a * x1, (1 - a) ** 2 * y0 + 2 * (1 - a) * a * my + a * a * y1) for a in u]
    d = ImageDraw.Draw(cv); d.line(pts, fill=color, width=width, joint="curve")
    if p > 0.95:
        (ax, ay), (bx, by) = pts[-2], pts[-1]; ang = math.atan2(by - ay, bx - ax)
        for s in (2.5, -2.5):
            d.line((bx, by, bx - 34 * math.cos(ang + s * 0.25 / 0.5 * 0.5), by - 34 * math.sin(ang + s * 0.25 / 0.5 * 0.5)), fill=color, width=width)

def zoom_punch(t, times, amt=0.06, d=0.35):
    z = 1.0
    for t0 in times:
        p = prog(t, t0, t0 + d)
        if 0 < p < 1: z += amt * math.sin(math.pi * p) * (1 - p * 0.3)
    return z

def finish(cv, z=1.0, shake=0.0, t=0.0):
    """Zoom punch y temblor de cámara sobre el cuadro completo + viñeta suave."""
    W, H = cv.size
    if abs(z - 1) > 1e-3 or shake:
        dx = math.sin(t * 37) * shake; dy = math.cos(t * 29) * shake
        cw, ch = W / z, H / z; x0 = (W - cw) / 2 - dx; y0 = (H - ch) / 2 - dy
        x0 = min(max(0, x0), W - cw); y0 = min(max(0, y0), H - ch)
        cv = cv.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch))
    return cv.convert("RGB")

# ------------------------------------------------------------------ celular con la app (genérica, sin marca)
PW, PH = 520, 1040          # tamaño base del celular (se escala según el formato)

@lru_cache(None)
def phone_frame():
    im = Image.new("RGBA", (PW + 40, PH + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, PW + 39, PH + 39), 78, fill=(14, 14, 16))
    d.rounded_rectangle((6, 6, PW + 33, PH + 33), 72, outline=(70, 70, 76), width=3)
    return im

def phone(screen_fn, t):
    """screen_fn(img, t) dibuja la pantalla (PW x PH). Devuelve el celular con sombra."""
    scr = Image.new("RGBA", (PW, PH), (250, 248, 245, 255)); screen_fn(scr, t)
    m = Image.new("L", (PW, PH), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, PW - 1, PH - 1), 60, fill=255)
    scr.putalpha(m)
    im = phone_frame().copy(); im.alpha_composite(scr, (20, 20))
    d = ImageDraw.Draw(im); d.rounded_rectangle((PW / 2 - 70 + 20, 34, PW / 2 + 70 + 20, 70), 18, fill=(14, 14, 16))   # isla
    return shadow(im, 30, (0, 26), 0.4)

def ui_text(d, xy, s, size=30, kind="mont-Bold", fill=INK, anchor="la"):
    log(s); d.text(xy, s, font=font(kind, size), fill=fill, anchor=anchor)

def ui_status(d):
    ui_text(d, (54, 46), "9:41", 26, "mont-Bold")
    d.rounded_rectangle((PW - 104, 50, PW - 58, 72), 6, outline=INK, width=3); d.rectangle((PW - 100, 54, PW - 72, 68), fill=INK)

def ui_field(d, y, label, value, focus=False, done=False):
    ui_text(d, (44, y), label, 24, "mont-SemiBold", (110, 106, 100))
    d.rounded_rectangle((40, y + 36, PW - 40, y + 104), 18, fill=(255, 255, 255), outline=ORANGE if focus else (224, 220, 214), width=4 if focus else 2)
    if value: ui_text(d, (62, y + 54), value, 28, "mont-SemiBold", INK)
    if done:
        d.ellipse((PW - 96, y + 52, PW - 60, y + 88), fill=(46, 170, 90))
        d.line((PW - 87, y + 70, PW - 80, y + 78), fill=WHITE, width=4); d.line((PW - 80, y + 78, PW - 68, y + 62), fill=WHITE, width=4)

def ui_button(d, y, label, pressed=False, color=ORANGE):
    c = tuple(int(v * 0.85) for v in color) if pressed else color
    d.rounded_rectangle((40, y, PW - 40, y + 92), 46, fill=c)
    log(label); d.text((PW / 2, y + 46), label, font=font("mont-ExtraBold", 32), fill=WHITE, anchor="mm")

def ui_tap(img, x, y, p):
    """Toque: círculo que se expande y desvanece."""
    if not 0 < p < 1: return
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    r = 20 + 60 * EXPO(p); a = int(150 * (1 - p))
    d.ellipse((x - r, y - r, x + r, y + r), fill=(20, 20, 20, a))
    d.ellipse((x - 22, y - 22, x + 22, y + 22), fill=(20, 20, 20, int(110 * (1 - p))))
    img.alpha_composite(lay)

def typed(s, t, t0, dur):
    n = int(clamp(prog(t, t0, t0 + dur)) * len(s)); return s[:n]

# ------------------------------------------------------------------ cronómetro
def stopwatch(t, t0, t_stop, size=260):
    """Cronómetro circular con aguja y segundos: corre desde t0 y se detiene en t_stop."""
    el = clamp(t - t0, 0, t_stop - t0)
    S = size; im = Image.new("RGBA", (S + 40, S + 80), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    cx, cy, r = (S + 40) / 2, 40 + S / 2, S / 2
    d.rounded_rectangle((cx - 26, 6, cx + 26, 36), 8, fill=INK)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=WHITE, outline=INK, width=12)
    frac = (el % 60) / 60
    d.pieslice((cx - r + 18, cy - r + 18, cx + r - 18, cy + r - 18), -90, -90 + 360 * frac, fill=ORANGE)
    d.ellipse((cx - r + 44, cy - r + 44, cx + r - 44, cy + r - 44), fill=WHITE)
    s = f"0:{int(el):02d}"
    log("0:00"); d.text((cx, cy + 4), s, font=font("monti-Black", int(S * 0.24)), fill=INK, anchor="mm")
    return shadow(im, 16, (0, 10), 0.3)

# ------------------------------------------------------------------ burbujas y tarjetas
@lru_cache(None)
def comment_bubble(user, s, w=760):
    """Burbuja de 'Respondiendo al comentario de…' (formato de respuesta a comentario)."""
    log(user); log(s)
    f1, f2 = font("mont-Bold", 30), font("mont-ExtraBold", 40)
    lines = wrap(s.split(" "), "mont-ExtraBold", 40, w - 80)
    h = 70 + 54 * len(lines) + 40
    im = rrect(w, h, 34, (255, 255, 255, 255)); d = ImageDraw.Draw(im)
    d.ellipse((30, 22, 70, 62), fill=SOFT); d.text((84, 28), user, font=f1, fill=(120, 116, 110))
    for i, ln in enumerate(lines): d.text((36, 78 + i * 54), " ".join(ln), font=f2, fill=INK)
    tail = Image.new("RGBA", (w, h + 30), (0, 0, 0, 0)); tail.alpha_composite(im)
    ImageDraw.Draw(tail).polygon([(60, h - 2), (100, h - 2), (52, h + 28)], fill=WHITE)
    return shadow(tail, 18, (0, 12), 0.3)

@lru_cache(None)
def card(title, body, w=840, fill=(255, 255, 255), accent=ORANGE, badge=None, title_color=INK, body_color=(70, 66, 60)):
    log(title); log(body)
    lines = wrap(body.split(" "), "mont-SemiBold", 34, w - 80 - (110 if badge else 0)) if body else []
    tl = wrap(title.split(" "), "monti-Black", 50, w - 80 - (110 if badge else 0))
    h = 50 + 62 * len(tl) + 46 * len(lines) + 40
    im = rrect(w, h, 36, fill + (255,)); d = ImageDraw.Draw(im)
    x0 = 40
    if badge:
        d.ellipse((34, 40, 118, 124), fill=accent)
        d.text((76, 83), badge, font=font("monti-Black", 50), fill=WHITE, anchor="mm"); x0 = 146
    y = 40
    for ln in tl: d.text((x0, y), " ".join(ln), font=font("monti-Black", 50), fill=title_color); y += 62
    y += 6
    for ln in lines: d.text((x0, y), " ".join(ln), font=font("mont-SemiBold", 34), fill=body_color); y += 46
    return shadow(im, 20, (0, 12), 0.25)

def cta(cv, t, t0, fmt, y, label="REGISTRATE"):
    """Botón final 'Registrate' con toque y brillo."""
    p, sc = pop_in(t, t0, 0.5)
    if p <= 0: return
    b = pill(label, 76, ORANGE, WHITE, 70, 34)
    ph = prog(t, t0 + 0.6, t0 + 1.3)
    if 0 < ph < 1:
        b = b.copy(); g = Image.new("L", b.size, 0); gd = ImageDraw.Draw(g); x = -200 + (b.width + 400) * IO(ph)
        gd.polygon([(x, 0), (x + 70, 0), (x - 30, b.height), (x - 100, b.height)], fill=130)
        g = ImageChops.multiply(g.filter(ImageFilter.GaussianBlur(10)), b.getchannel("A"))
        wl = Image.new("RGBA", b.size, (255, 255, 255, 0)); wl.putalpha(g); b.alpha_composite(wl)
    press = 1 - 0.06 * math.sin(math.pi * prog(t, t0 + 1.0, t0 + 1.25))
    paste(cv, shadow(b, 18, (0, 12), 0.35), fmt.cx, y, p, sc * press, text=True)
    tp = prog(t, t0 + 1.0, t0 + 1.5)
    if 0 < tp < 1:
        lay = Image.new("RGBA", cv.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        r = 24 + 70 * EXPO(tp); a = int(160 * (1 - tp)); x, yy = fmt.cx + b.width * 0.22, y + 10
        d.ellipse((x - r, yy - r, x + r, yy + r), outline=(255, 255, 255, a), width=8); cv.alpha_composite(lay)

# ------------------------------------------------------------------ render
def render(video, fmt, out_path, cover_path=None):
    """video: objeto con DUR, frame(t, fmt) -> Image RGBA/RGB, sfx(), MUSIC, SEED."""
    W, H = fmt.W, fmt.H; n = int(round(video.DUR * FPS))
    tmp = out_path + ".sinaudio.mp4"; wav = out_path + ".wav"
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-maxrate", "10M", "-bufsize", "20M",
           "-pix_fmt", "yuv420p", "-profile:v", "high", "-movflags", "+faststart", "-an", tmp]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE); viol = []
    for i in range(n):
        t = i / FPS; BOXES.clear()
        im = video.frame(t, fmt)
        if im.mode != "RGB": im = im.convert("RGB")
        for (x0, y0, x1, y1) in BOXES:
            sx0, sy0, sx1, sy1 = fmt.stage
            if x0 < sx0 - 24 or x1 > sx1 + 24 or y0 < sy0 - 24 or y1 > sy1 + 24: viol.append((round(t, 2), (x0, y0, x1, y1)))
        if cover_path and i == int(video.COVER_T * FPS): im.save(cover_path)
        pr.stdin.write(im.tobytes())
    pr.stdin.close(); pr.wait()
    audio.write_wav(wav, audio.mix(video.MUSIC, video.DUR, video.sfx(), seed=video.SEED, music_gain=0.55))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-i", wav, "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
                    "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", "-movflags", "+faststart", out_path], check=True)
    os.remove(tmp); os.remove(wav)
    return viol
