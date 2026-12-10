"""Motor de render de los Reels de diciembre (v2).

Componentes reutilizables:
  Line / Block        -> titular en bloque (texto blanco, franja naranja, dorado, sub, monto con conteo)
  end_card            -> botón REGISTRATE + código + pie legal
  Keyla               -> recorte integrado (color, rim light, sombra de contacto, motion blur)
  Post                -> cámara en mano, whip / zoom-through, light leak, LUT cálido, viñeta, grano
Easing: expo-out cubic-bezier(0.22,1,0.36,1) e in-out cubic-bezier(0.65,0,0.35,1).
"""
import json, math, os, random, subprocess
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = lambda *p: os.path.join(ROOT, "assets", *p)
CFG = json.load(open(os.path.join(ROOT, "config.json"), encoding="utf-8"))

W, H, FPS = 1080, 1920, 30
SAFE_TOP, SAFE_BOT = int(H * 0.14), int(H * 0.65)   # 268 .. 1248
SAFE_X = int(W * 0.06)                                  # 64 px de margen lateral
ORANGE, BLACK, WHITE, GOLD = (255, 90, 31), (11, 11, 11), (255, 255, 255), (245, 197, 66)
LX, RX = 76, 1004            # márgenes de la columna de texto

# ------------------------------------------------------------------ easing
def _bezier(x1, y1, x2, y2, n=2001):
    s = np.linspace(0, 1, n)
    bx = 3 * (1 - s) ** 2 * s * x1 + 3 * (1 - s) * s ** 2 * x2 + s ** 3
    by = 3 * (1 - s) ** 2 * s * y1 + 3 * (1 - s) * s ** 2 * y2 + s ** 3
    return lambda p: float(np.interp(min(1.0, max(0.0, p)), bx, by))
EXPO = _bezier(0.22, 1, 0.36, 1)
IO = _bezier(0.65, 0, 0.35, 1)

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def prog(t, a, b): return clamp((t - a) / (b - a)) if b > a else float(t >= a)
def lerp(a, b, p): return a + (b - a) * p

def money(v): return f"{CFG['MONEDA']}{int(round(v)):,}".replace(",", ".")
def count_value(t, t0, dur=1.0):
    return round(CFG["BONO_MAX"] * EXPO(prog(t, t0, t0 + dur)) / 1000) * 1000

# ------------------------------------------------------------------ fuentes y texto
@lru_cache(None)
def font(kind, size):
    if kind == "anton": return ImageFont.truetype(A("fonts", "Anton-Regular.ttf"), size)
    if kind == "bebas": return ImageFont.truetype(A("fonts", "BebasNeue-Regular.ttf"), size)
    if kind.startswith("monti"):     # Montserrat itálica (tipografía de la campaña de referencia de Keyla)
        f = ImageFont.truetype(A("fonts", "Montserrat-Italic-VF.ttf"), size)
        f.set_variation_by_name((kind.split("-")[1] if "-" in kind else "Black") + " Italic"); return f
    f = ImageFont.truetype(A("fonts", "Montserrat-VF.ttf"), size)
    f.set_variation_by_name(kind.split("-")[1] if "-" in kind else "Bold")
    return f

def soft_shadow(img, blur=5, off=3, op=0.35):
    pad = blur * 3
    out = Image.new("RGBA", (img.width + pad * 2, img.height + pad * 2), (0, 0, 0, 0))
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0)); sh.putalpha(img.getchannel("A").point(lambda v: int(v * op)))
    out.alpha_composite(sh, (pad, pad + off)); out = out.filter(ImageFilter.GaussianBlur(blur))
    out.alpha_composite(img, (pad, pad))
    return out, pad

@lru_cache(4096)
def word_img(w, kind, size, color, track, shadow=True, outline=False):
    """Palabra con tracking ajustado. Devuelve (img, pad, advance, top_offset)."""
    f = font(kind, size)
    asc, desc = f.getmetrics()
    xs, x = [], 0.0
    for ch in w:
        xs.append(x); x += f.getlength(ch) + track
    adv = x - track
    im = Image.new("RGBA", (int(adv) + 14 + (int(size * 0.2) if kind.startswith("monti") else 0), asc + desc + 10), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    sw = max(2, size // 38) if outline else 0
    for ch, cx in zip(w, xs):
        if outline: d.text((cx + 6, 4), ch, font=f, fill=(0, 0, 0, 0), stroke_width=sw, stroke_fill=color)
        else: d.text((cx + 6, 4), ch, font=f, fill=color)
    if outline == "neon":            # tubo de neón: contorno + núcleo claro + resplandor
        pad = 40
        big = Image.new("RGBA", (im.width + pad * 2, im.height + pad * 2), (0, 0, 0, 0)); big.alpha_composite(im, (pad, pad))
        a = big.getchannel("A")
        glow = Image.new("RGBA", big.size, color + (0,)); glow.putalpha(a.filter(ImageFilter.GaussianBlur(14)).point(lambda v: min(255, v * 3)))
        glow2 = Image.new("RGBA", big.size, color + (0,)); glow2.putalpha(a.filter(ImageFilter.GaussianBlur(5)).point(lambda v: min(255, v * 2)))
        core = Image.new("RGBA", big.size, (255, 246, 220, 0)); core.putalpha(a.filter(ImageFilter.MinFilter(3)).point(lambda v: int(v * 0.7)))
        out = Image.new("RGBA", big.size, (0, 0, 0, 0))
        for l in (glow, glow2, big, core): out.alpha_composite(l)
        return out, pad, adv
    if shadow: im, pad = soft_shadow(im, 7, 5, 0.62) if kind.startswith("monti") else soft_shadow(im)
    else: pad = 0
    return im, pad, adv

STYLE = {  # kind -> (fuente, color, tracking relativo)
    # Titulares: Montserrat Black Italic en mayúsculas, como el reel de referencia de Keyla (pedido del cliente, 2026-12-08)
    "h": ("monti-Black", WHITE, -0.02), "band": ("monti-Black", WHITE, -0.02), "gold": ("monti-ExtraBold", GOLD, 0.0),
    "sub": ("monti-ExtraBold", WHITE, -0.005), "subb": ("monti-ExtraBold", WHITE, -0.005), "amt": ("monti-Black", WHITE, -0.03),
    "bandamt": ("monti-Black", WHITE, -0.03), "list": ("monti-ExtraBold", WHITE, -0.01), "goldh": ("monti-Black", GOLD, -0.02),
    "outline": ("monti-Black", WHITE, -0.02), "neon": ("monti-Black", GOLD, -0.01), "neonor": ("monti-Black", (255, 140, 60), -0.01),
}

def _layout(s, kind, size):
    fk, col, tr = STYLE[kind]
    f = font(fk, size)
    asc, desc = f.getmetrics()
    words = s.split(" ")
    imgs = [word_img(w, fk, size, col, round(tr * size, 2), kind not in ("band", "bandamt", "outline", "neon", "neonor"), "neon" if kind in ("neon", "neonor") else kind == "outline") for w in words]
    sp = f.getlength(" ") * 0.85
    xs, x = [], 0.0
    for im, pad, adv in imgs:
        xs.append(x); x += adv + sp
    width = x - sp
    # caja de tinta real (mayúsculas): desde el tope de la "H" hasta la línea base
    l, t, r, b = f.getbbox("HÁ" if kind in ("h", "band", "goldh", "outline", "neon", "neonor") else "HÁgp")
    return imgs, xs, width, t, b

TEXT_BOXES = []
FLAGS = {}   # por fotograma: cta / legal completamente visibles

def paste(cv, img, x, y, alpha=1.0, scale=1.0, anchor="c", text=False, rot=0):
    """Pega img RGBA. anchor: c, tl, bc, lc (izquierda-centro), rc (derecha-centro)."""
    if img is None or alpha <= 0.003: return
    if rot: img = img.rotate(rot, resample=Image.BICUBIC, expand=True)
    if abs(scale - 1) > 1e-3:
        img = img.resize((max(1, int(img.width * scale)), max(1, int(img.height * scale))), Image.BILINEAR)
    if alpha < 0.999:
        img = img.copy(); img.putalpha(img.getchannel("A").point(lambda v: int(v * alpha)))
    w, h = img.size
    x0, y0 = {"c": (x - w / 2, y - h / 2), "bc": (x - w / 2, y - h), "lc": (x, y - h / 2),
              "rc": (x - w, y - h / 2), "tl": (x, y)}[anchor]
    x0, y0 = int(round(x0)), int(round(y0))
    if text and alpha > 0.5: TEXT_BOXES.append((x0 + 26, y0 + 26, x0 + w - 26, y0 + h - 26))   # sin la sombra/pad de la imagen
    sx, sy, ex, ey = max(0, -x0), max(0, -y0), min(w, W - x0), min(h, H - y0)
    if ex <= sx or ey <= sy: return
    part = img.crop((sx, sy, ex, ey)) if (sx or sy or ex < w or ey < h) else img
    cv.alpha_composite(part, (x0 + sx, y0 + sy))

def diag_mask(w, h, p, slant=0.35, reverse=False):
    """Máscara de franja diagonal: p=0 nada, p=1 todo."""
    m = Image.new("L", (w, h), 0); d = ImageDraw.Draw(m)
    sl = h * slant; x = -sl + (w + sl) * p
    if not reverse: d.polygon([(0, 0), (x + sl, 0), (x, h), (0, h)], fill=255)
    else: d.polygon([(x + sl, 0), (w, 0), (w, h), (x, h)], fill=255)
    return m

class Line:
    """Una línea de titular. Las palabras suben desde detrás de una línea (máscara) con stagger de 70 ms."""
    def __init__(self, s, kind="h", size=110, count=None, maxw=860):
        self.kind, self.size, self.count = kind, size, count
        self.band = kind in ("band", "bandamt")
        self.s = None; self._lay(s)
        # maxw por defecto 860: márgenes laterales de seguridad (6 %) + holgura para el zoom de cámara
        for _ in range(6):
            w = self.size_wh()[0] if not count else self.size_wh()[0] * 1.08
            if w <= maxw: break
            self.size = max(16, int(self.size * maxw / w) - 1); self.s = None; self._lay(s)

    def _lay(self, s):
        if s == self.s: return
        self.s = s
        self.imgs, self.xs, self.width, self.top, self.base = _layout(s, self.kind, self.size)
        self.hgt = self.base - self.top
        self.padx = int(self.size * 0.14) if self.band else 0
        self.pady = int(self.size * 0.11) if self.band else 0

    def size_wh(self): return int(self.width + 2 * self.padx), int(self.hgt + 2 * self.pady)

    def render(self, t, t_in, t_out=None, stagger=0.07):
        if self.count: self._lay(self.count[2](count_value(t, self.count[0], self.count[1])))
        if t < t_in: return None
        if t_out is not None and t > t_out + 0.6: return None
        bw, bh = self.size_wh(); pad = 30
        canvas = Image.new("RGBA", (bw + pad * 2, bh + pad * 2), (0, 0, 0, 0))
        out_p = IO(prog(t, t_out, t_out + 0.42)) if t_out is not None else 0
        if self.band:
            p = EXPO(prog(t, t_in, t_in + 0.45))
            m = diag_mask(bw, bh, p)
            if out_p > 0: m = ImageChops.multiply(m, diag_mask(bw, bh, out_p, reverse=True))
            rect = Image.new("RGBA", (bw, bh), ORANGE + (255,)); rect.putalpha(m)
            sh, sp = soft_shadow(rect, 8, 4, 0.28)
            canvas.alpha_composite(sh, (pad - sp, pad - sp))
            w0 = t_in + 0.1
        else:
            w0 = t_in
        words = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        travel = self.hgt * 1.18
        for i, (im, wp, adv) in enumerate(self.imgs):
            p = EXPO(prog(t, w0 + i * stagger, w0 + i * stagger + 0.5))
            q = IO(prog(t, t_out + i * 0.05, t_out + i * 0.05 + 0.36)) if t_out is not None else 0
            if p <= 0 or q >= 1: continue
            dy = (1 - p) * travel - q * travel
            words.alpha_composite(im, (int(pad + self.padx + self.xs[i] - 6 - wp), int(pad + self.pady - self.top - 4 + dy - wp)))
        cm = Image.new("L", canvas.size, 0)   # ventana del renglón (la "línea" detrás de la que sale el texto)
        ex = 26 if self.kind in ('neon', 'neonor') else 0
        ImageDraw.Draw(cm).rectangle((0, pad + self.pady - int(self.size * 0.14) - ex, canvas.width, pad + self.pady + self.hgt + int(self.size * 0.2) + ex), fill=255)
        words.putalpha(ImageChops.multiply(words.getchannel("A"), cm))
        canvas.alpha_composite(words)
        return canvas

class Block:
    """Bloque de titular: líneas apiladas, alineadas a la izquierda (l), derecha (r) o centro (c)."""
    def __init__(self, lines, x, y, align="l", t_in=0.0, t_out=None, gap=16, line_stagger=0.09):
        self.lines, self.x, self.y, self.align = lines, x, y, align
        self.t_in, self.t_out, self.gap, self.ls = t_in, t_out, gap, line_stagger

    def draw(self, cv, t, dx=0, dy=0, alpha=1.0):
        if t < self.t_in: return
        y = self.y
        for i, ln in enumerate(self.lines):
            img = ln.render(t, self.t_in + i * self.ls, None if self.t_out is None else self.t_out + i * 0.04)
            bw, bh = ln.size_wh()
            if img is not None:
                x0 = self.x if self.align == "l" else self.x - bw if self.align == "r" else self.x - bw / 2
                paste(cv, img, x0 - 30 + dx, y - 30 + dy, alpha, anchor="tl")
                if t >= self.t_in + i * self.ls + 0.2 and (self.t_out is None or t < self.t_out):
                    TEXT_BOXES.append((int(x0 + dx), int(y + dy), int(x0 + bw + dx), int(y + bh + dy)))
            y += bh + self.gap

    def height(self): return sum(l.size_wh()[1] for l in self.lines) + self.gap * (len(self.lines) - 1)

# ------------------------------------------------------------------ CTA, código y legal
@lru_cache(None)
def pill_img(s, kind="cta", size=46, minw=0):
    f = font("monti-ExtraBold", size)
    l, t, r, b = f.getbbox(s)
    padx, pady = int(size * 1.05), int(size * 0.55)
    w, h = max(minw, r - l + padx * 2), b - t + pady * 2
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if kind == "cta": d.rounded_rectangle((0, 0, w - 1, h - 1), h // 2, fill=ORANGE + (255,))
    else: d.rounded_rectangle((0, 0, w - 1, h - 1), h // 2, fill=(14, 12, 10, 225), outline=GOLD + (255,), width=4)
    d.text(((w - (r - l)) / 2 - l, pady - t + 1), s, font=f, fill=WHITE)
    return im

@lru_cache(None)
def legal_img(size=34, maxw=928):
    s = CFG["LEGAL"]; f = font("monti-Bold", size); l, t, r, b = f.getbbox(s)
    while r - l + 44 > maxw:
        size -= 1; f = font("monti-Bold", size); l, t, r, b = f.getbbox(s)
    w, h = r - l + 44, b - t + 26
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, h - 1), 12, fill=(8, 8, 8, 185))
    d.text((22 - l, 13 - t), s, font=f, fill=WHITE)
    return im

def reveal_pill(img, t, t0, dur=0.45):
    """Entrada de botón: franja diagonal + leve escala (expo-out). Sin rebote."""
    p = EXPO(prog(t, t0, t0 + dur))
    if p <= 0: return None, 0
    if p >= 0.999: return img, 1.0
    im = img.copy(); im.putalpha(ImageChops.multiply(im.getchannel("A"), diag_mask(im.width, im.height, p, 0.6)))
    return im, 0.96 + 0.04 * p

def shimmer(img, t, t0, period=2.8):
    """Brillo que cruza el CTA de vez en cuando (sutil, un solo elemento brilla)."""
    if t < t0: return img
    ph = ((t - t0) % period) / 0.6
    if ph > 1: return img
    w, h = img.size
    g = Image.new("L", (w, h), 0); d = ImageDraw.Draw(g)
    x = -120 + (w + 240) * IO(ph)
    d.polygon([(x, 0), (x + 56, 0), (x + 16, h), (x - 40, h)], fill=95)
    g = ImageChops.multiply(g.filter(ImageFilter.GaussianBlur(9)), img.getchannel("A"))
    out = img.copy(); wl = Image.new("RGBA", (w, h), (255, 255, 255, 0)); wl.putalpha(g)
    out.alpha_composite(wl); return out

def end_card(cv, t, t0, x, y, align="l", minw=430, code_size=32, legal_x=None, legal_align=None, gap=20, dx=0):
    """CTA + código + legal. y = borde superior del CTA. Devuelve el y inferior."""
    cta = pill_img(CFG["CTA"], "cta", 48, minw)
    code = pill_img(f"CÓDIGO: {CFG['CODIGO']}", "code", code_size)
    lg = legal_img()
    ax = lambda w, al, xx: xx if al == "l" else xx - w if al == "r" else xx - w / 2
    im, s = reveal_pill(cta, t, t0)
    if im is not None:
        FLAGS["cta"] = s >= 0.999
        paste(cv, shimmer(im, t, t0 + 0.9), ax(cta.width, align, x) + cta.width / 2 + dx, y + cta.height / 2, 1, s, text=True)
    yc = y + cta.height + gap
    im, s = reveal_pill(code, t, t0 + 0.1)
    if im is not None: paste(cv, im, ax(code.width, align, x) + code.width / 2 + dx, yc + code.height / 2, 1, s, text=True)
    yl = yc + code.height + gap
    p = EXPO(prog(t, t0 + 0.28, t0 + 0.75))
    if not CFG.get("LEGAL"): return yl
    if p > 0:
        la = legal_align or align; lx = legal_x if legal_x is not None else x
        paste(cv, lg, ax(lg.width, la, lx) + dx, yl + (1 - p) * 22, p, anchor="tl", text=True)
        FLAGS["legal"] = p >= 0.999
    return yl + lg.height

# ------------------------------------------------------------------ partículas y luces
@lru_cache(None)
def soft_dot(r, color, core=0.0, hard=0.0):
    """Punto de luz. hard>0: bokeh de lente con borde definido. core>0: centro caliente."""
    r = max(1, int(r)); s = int(r * 4 + 8); c = s / 2
    m = Image.new("L", (s, s), 0); d = ImageDraw.Draw(m)
    if hard:
        d.ellipse((c - r, c - r, c + r, c + r), fill=int(255 * hard)); m = m.filter(ImageFilter.GaussianBlur(max(1, r * 0.09)))
    else:
        d.ellipse((c - r, c - r, c + r, c + r), fill=255); m = m.filter(ImageFilter.GaussianBlur(r * 0.55))
    im = Image.new("RGBA", (s, s), color + (0,)); im.putalpha(m)
    if core:
        cr = max(1.5, r * 0.28); k = Image.new("L", (s, s), 0)
        ImageDraw.Draw(k).ellipse((c - cr, c - cr, c + cr, c + cr), fill=int(255 * core))
        k = k.filter(ImageFilter.GaussianBlur(max(1, cr * 0.6)))
        hot = Image.new("RGBA", (s, s), (255, 246, 225, 0)); hot.putalpha(k); im.alpha_composite(hot)
    return im

class Field:
    """Capa de partículas con profundidad (bokeh, polvo, luciérnagas)."""
    def __init__(self, n, seed, rr, colors, area=(-60, -60, W + 60, H + 60), vel=(0, -12), sway=10, hard=0.0, core=0.0,
                 op=(0.35, 0.8), twinkle=1.0):
        R = random.Random(seed)
        self.p = [dict(x=R.uniform(area[0], area[2]), y=R.uniform(area[1], area[3]), r=R.uniform(*rr), c=R.choice(colors),
                       vx=vel[0] * R.uniform(0.5, 1.5), vy=vel[1] * R.uniform(0.5, 1.5), ph=R.uniform(0, 6.28),
                       op=R.uniform(*op), tw=R.uniform(0.6, 1.8) * twinkle) for _ in range(n)]
        self.area, self.sway, self.hard, self.core = area, sway, hard, core

    def draw(self, cv, t, dx=0, dy=0, op=1.0):
        x0, y0, x1, y1 = self.area
        for q in self.p:
            x = x0 + (q["x"] - x0 + q["vx"] * t + math.sin(t * 0.7 + q["ph"]) * self.sway) % (x1 - x0)
            y = y0 + (q["y"] - y0 + q["vy"] * t) % (y1 - y0)
            a = q["op"] * (0.7 + 0.3 * math.sin(t * q["tw"] + q["ph"])) * op
            paste(cv, soft_dot(q["r"], q["c"], self.core, self.hard), x + dx, y + dy, a)

class Garland:
    """Guirnalda de luces cálidas con cable y titileo suave desfasado."""
    def __init__(self, x0, y0, x1, y1, sag, n, seed=1, r=10, colors=((255, 196, 120), GOLD, (255, 150, 70), (255, 230, 190))):
        R = random.Random(seed); self.wire, self.b = [], []
        for i in range(n + 1):
            u = i / n; x = x0 + (x1 - x0) * u; y = y0 + (y1 - y0) * u + sag * 4 * u * (1 - u)
            self.wire.append((x, y)); self.b.append((x, y + r * 0.9, R.choice(colors), R.uniform(0, 6.28), R.uniform(0.8, 2.0)))
        self.r = r

    def draw(self, cv, t, dx=0, dy=0, op=1.0):
        ImageDraw.Draw(cv).line([(x + dx, y + dy) for x, y in self.wire], fill=(25, 18, 12, int(170 * op)), width=max(2, self.r // 4))
        for x, y, c, ph, sp in self.b:
            paste(cv, soft_dot(self.r, c, 0.9), x + dx, y + dy, op * (0.72 + 0.28 * math.sin(t * sp + ph)))

# ------------------------------------------------------------------ texturas
def value_noise(w, h, scale, seed, octaves=4):
    R = np.random.default_rng(seed); acc = np.zeros((h, w), np.float32); amp, tot = 1.0, 0.0
    for o in range(octaves):
        sw, sh = max(2, int(w / scale * 2 ** o)), max(2, int(h / scale * 2 ** o))
        small = (R.random((sh, sw)) * 255).astype(np.uint8)
        acc += np.asarray(Image.fromarray(small).resize((w, h), Image.BICUBIC), np.float32) / 255 * amp
        tot += amp; amp *= 0.5
    return acc / tot

def grad_img(w, h, stops, axis="y"):
    """Degradado con varias paradas: stops=[(pos,(r,g,b)),...]"""
    n = h if axis == "y" else w; pos = np.linspace(0, 1, n)
    cols = np.stack([np.interp(pos, [s[0] for s in stops], [s[1][i] for s in stops]) for i in range(3)], -1)
    arr = np.broadcast_to(cols[:, None, :], (h, w, 3)) if axis == "y" else np.broadcast_to(cols[None, :, :], (h, w, 3))
    return Image.fromarray(np.ascontiguousarray(arr).astype(np.uint8), "RGB")

def radial_l(w, h, cx, cy, rx, ry=None, gamma=1.0):
    """Máscara radial 0..1 (1 en el centro)."""
    ry = ry or rx; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2)
    return np.clip(1 - d, 0, 1) ** gamma

def add_light(arr, mask, color, k=1.0):
    """Suma luz de color (screen) sobre arr float32 HxWx3."""
    L = mask[..., None] * np.array(color, np.float32)[None, None, :] * k
    return 255 - (255 - arr) * (255 - np.clip(L, 0, 255)) / 255

class Plate:
    """Fondo estático más grande que el cuadro: push-in lento y parallax."""
    def __init__(self, img, over=1.12):
        self.img = img.convert("RGB").resize((int(W * over), int(H * over)), Image.LANCZOS)

    def get(self, t, dur, dx=0.0, dy=0.0, push=0.05):
        z = 1 + push * (t / dur)
        cw, ch = W / z, H / z
        cx, cy = self.img.width / 2 - dx, self.img.height / 2 - dy
        return self.img.resize((W, H), Image.BILINEAR, box=(cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2)).convert("RGBA")

# ------------------------------------------------------------------ Keyla integrada
def _hblur(arr, k):
    """Motion blur horizontal (promedio de 2k px)."""
    if k < 2: return arr
    c = np.cumsum(np.pad(arr, ((0, 0), (k, k), (0, 0))), axis=1, dtype=np.float32)
    return (c[:, 2 * k:] - c[:, :-2 * k])[:, : arr.shape[1]] / (2 * k)

class Keyla:
    """Recorte de Keyla integrado al fondo: borde suavizado 1-2 px (sin halo), temperatura igualada,
    rim light del color del fondo, luz trasera difusa, sombra de contacto y motion blur en la entrada."""
    def __init__(self, name, scale=1.0, tint=(255, 200, 160), tint_amt=0.10, rim=(255, 150, 80), rim_side="r",
                 rim_amt=0.55, bright=1.0, back=0.16, crop=None):
        im = Image.open(A("keyla", "cutouts", name)).convert("RGBA")
        a = im.getchannel("A").point(lambda v: 0 if v < 12 else v)
        a = a.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(1.1))
        im.putalpha(a); bb = im.getbbox()
        if crop: bb = (bb[0], bb[1], bb[2], min(bb[3], bb[1] + crop))
        self.orig = bb
        im = im.crop(bb)
        if scale != 1: im = im.resize((int(im.width * scale), int(im.height * scale)), Image.LANCZOS)
        arr = np.asarray(im, np.float32)
        rgb = arr[..., :3] / 255.0; al = arr[..., 3:] / 255.0
        tn = np.array(tint, np.float32) / 255.0; tn = tn / tn.mean()
        rgb = rgb * (1 + tint_amt * (tn - 1)) * bright
        lum = rgb.mean(-1, keepdims=True); rgb = lum + (rgb - lum) * 0.95
        A8 = Image.fromarray((al[..., 0] * 255).astype(np.uint8))
        inner = np.asarray(A8.filter(ImageFilter.MinFilter(11)).filter(ImageFilter.GaussianBlur(5)), np.float32) / 255
        edge = np.clip(al[..., 0] - inner, 0, 1)
        gx = np.linspace(0, 1, edge.shape[1])[None, :]
        side = gx if rim_side == "r" else (1 - gx) if rim_side == "l" else np.full_like(gx, 0.7)
        e = (edge * (0.2 + 0.8 * side) * rim_amt)[..., None]
        rc = np.array(rim, np.float32) / 255
        rgb = rgb * (1 - e) + (1 - (1 - rgb) * (1 - rc)) * e
        out = np.concatenate([np.clip(rgb, 0, 1) * 255, al * 255], -1).astype(np.uint8)
        self.img = Image.fromarray(out, "RGBA")
        pm = np.asarray(self.img, np.float32).copy(); pm[..., :3] *= pm[..., 3:] / 255
        self.blurs = {0: self.img}
        for k in (10, 24, 48):
            b = _hblur(pm, k); al_ = b[..., 3:]
            rgb_ = np.where(al_ > 0.5, b[..., :3] * 255 / np.clip(al_, 1e-3, 255), 0)
            self.blurs[k] = Image.fromarray(np.concatenate([np.clip(rgb_, 0, 255), al_], -1).astype(np.uint8), "RGBA")
        pad = 130
        g = Image.new("L", (self.img.width + pad * 2, self.img.height + pad * 2), 0); g.paste(self.img.getchannel("A"), (pad, pad))
        g = g.filter(ImageFilter.GaussianBlur(70)).point(lambda v: int(min(255, v * 1.5) * back))
        self.back = Image.new("RGBA", g.size, tuple(rim) + (0,)); self.back.putalpha(g); self.pad = pad
        cs = Image.new("L", (int(self.img.width * 0.95), 100), 0)
        ImageDraw.Draw(cs).ellipse((0, 30, cs.width, 74), fill=185)
        self.shadow = Image.new("RGBA", cs.size, (0, 0, 0, 0)); self.shadow.putalpha(cs.filter(ImageFilter.GaussianBlur(14)))

    def draw(self, cv, t, x, y_bottom, t_in=-0.3, frm="right", dur=0.6, scale=1.0, alpha=1.0, float_amp=6, dx=0, dy=0,
             feet_y=None, blur_force=0):
        p = EXPO(prog(t, t_in, t_in + dur))
        dist = {"left": -760, "right": 760}.get(frm, 0)
        ox = (1 - p) * dist
        v = abs(EXPO(prog(t + 1 / FPS, t_in, t_in + dur)) - p) * abs(dist)
        k = 48 if v > 40 else 24 if v > 18 else 10 if v > 6 else 0
        k = max(k, blur_force)
        s = scale * (0.95 + 0.05 * p)
        fy = math.sin(t * 2 * math.pi / 3.2) * float_amp
        a = clamp(p * 1.8) * alpha
        X, Y = x + ox + dx, y_bottom + fy + dy
        paste(cv, self.back, X, Y + self.pad * s, a, s, anchor="bc")
        if feet_y is not None:
            paste(cv, self.shadow, X + 6, feet_y + dy + fy * 0.6, a * 0.9, s * (1 - 0.0005 * fy), anchor="c")
        paste(cv, self.blurs[min((0, 10, 24, 48), key=lambda q: abs(q - k))], X, Y, a, s, anchor="bc")

# ------------------------------------------------------------------ transiciones (overlay)
def diag_sweep(cv, t, t0, dur=0.5, color=ORANGE, width=640):
    """Franja diagonal naranja que barre la pantalla; el cambio de escena ocurre a mitad (t0+dur/2)."""
    p = IO(prog(t, t0, t0 + dur))
    if p <= 0 or p >= 1: return
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    sl = H * 0.42; x = -width - sl + (W + width + sl * 2) * p
    d.polygon([(x + sl, 0), (x + sl + width, 0), (x + width, H), (x, H)], fill=color + (255,))
    d.polygon([(x + sl + width, 0), (x + sl + width + 26, 0), (x + width + 26, H), (x + width, H)], fill=GOLD + (255,))
    cv.alpha_composite(lay)

def whip(t, t0, dur=0.45, dist=520):
    """Whip pan: devuelve (dx, blur_x). Cambio de escena a mitad."""
    p = prog(t, t0, t0 + dur)
    if p <= 0 or p >= 1: return 0.0, 0
    e = IO(p)
    dx = -dist * e * 2 if e < 0.5 else dist * (1 - e) * 2
    sp = abs(IO(min(1, p + 0.03)) - IO(max(0, p - 0.03))) / 0.06
    return dx, int(min(70, sp * 42))

def zoom_through(t, t0, dur=0.42, amt=0.22):
    """Zoom-through: devuelve (zoom, blur_z). Cambio de escena a mitad."""
    p = prog(t, t0, t0 + dur)
    if p <= 0 or p >= 1: return 1.0, 0.0
    e = IO(p)
    z = 1 + amt * e * 2 if e < 0.5 else 1 + amt * (1 - e) * 2 * 0.6
    return z, 0.06 * math.sin(math.pi * p)

# ------------------------------------------------------------------ post: cámara + acabado
class Post:
    """Cámara en mano + whip/zoom + light leak + LUT cálido + viñeta + grano. Un solo look para la serie."""
    def __init__(self, seed=0):
        x = np.arange(256, dtype=np.float32) / 255
        s = np.clip(0.5 + (x - 0.5) * 1.05 - 0.035 * np.sin(2 * np.pi * x), 0, 1)
        r = np.clip(s * 1.02 + 0.020 * (1 - x), 0, 1)
        g = np.clip(s * 1.00 + 0.010 * (1 - x), 0, 1)
        b = np.clip(s * 0.93 + 0.016 * (1 - x), 0, 1)
        self.lut = (np.stack([r, g, b], -1) * 255).astype(np.float32)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        d = np.sqrt(((xx - W / 2) / (W * 0.72)) ** 2 + ((yy - H / 2) / (H * 0.66)) ** 2)
        self.vig = np.clip(1 - 0.36 * np.clip(d - 0.38, 0, 1) ** 1.5, 0, 1)[..., None].astype(np.float32)
        self.rng = np.random.default_rng(seed)

    def leak(self, phase, cx, cy):
        lay = Image.new("RGB", (W // 4, H // 4), (0, 0, 0)); d = ImageDraw.Draw(lay)
        for ox, oy, r, c in [(0, 0, 150, (255, 120, 40)), (80, -130, 110, (255, 190, 100)), (-60, 160, 130, (255, 85, 25))]:
            x = cx / 4 + ox * math.cos(phase) - 30; y = cy / 4 + oy + 26 * math.sin(phase * 1.3)
            d.ellipse((x - r / 1.6, y - r / 1.6, x + r / 1.6, y + r / 1.6), fill=c)
        return lay.filter(ImageFilter.GaussianBlur(55)).resize((W, H), Image.BILINEAR)

    def apply(self, img, t, zoom=1.0, dx=0.0, dy=0.0, blur_x=0, blur_z=0.0, leak=0.0, leak_xy=(800, 500), hand=1.0):
        hx = (2.4 * math.sin(t * 1.31) + 1.4 * math.sin(t * 2.73 + 1.1)) * hand
        hy = (2.0 * math.sin(t * 1.07 + 0.4) + 1.2 * math.sin(t * 2.29 + 2.0)) * hand
        z = 1.02 * zoom
        cx, cy = W / 2 - dx - hx, H / 2 - dy - hy
        mx, my = W / 2 - W / z / 2, H / 2 - H / z / 2          # el recorte nunca sale del cuadro
        cx = min(max(cx, W / 2 - mx), W / 2 + mx); cy = min(max(cy, H / 2 - my), H / 2 + my)
        rgb = img.convert("RGB")
        if blur_z > 0.004:
            acc = np.zeros((H, W, 3), np.float32)
            for i in range(5):
                zz = z * (1 + blur_z * i / 4)
                acc += np.asarray(rgb.resize((W, H), Image.BILINEAR, box=(cx - W / zz / 2, cy - H / zz / 2, cx + W / zz / 2, cy + H / zz / 2)), np.float32)
            arr = acc / 5
        else:
            arr = np.asarray(rgb.resize((W, H), Image.BILINEAR, box=(cx - W / z / 2, cy - H / z / 2, cx + W / z / 2, cy + H / z / 2)), np.float32)
        if blur_x >= 2: arr = _hblur(arr, int(blur_x))
        if leak > 0.01:
            L = np.asarray(self.leak(t * 2.0, *leak_xy), np.float32) * leak
            arr = 255 - (255 - arr) * (255 - L) / 255
        idx = np.clip(arr, 0, 255).astype(np.uint8)
        arr = np.stack([self.lut[:, i][idx[..., i]] for i in range(3)], -1)
        arr *= self.vig
        n = self.rng.normal(0, 8.5, (H // 2, W // 2)).astype(np.float32)
        n = np.repeat(np.repeat(n, 2, 0), 2, 1)[..., None]
        arr += n * (0.55 + 0.45 * (1 - arr / 255))
        return np.clip(arr, 0, 255).astype(np.uint8)

# ------------------------------------------------------------------ salida
def render(frame_fn, duration, out_path, cover_t=None, cover_path=None):
    """frame_fn(t) -> np.uint8 HxWx3 (ya con post). Devuelve violaciones de safe zone."""
    n = int(round(duration * FPS))
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-maxrate", "12M", "-bufsize", "24M",
           "-pix_fmt", "yuv420p", "-profile:v", "high", "-movflags", "+faststart", "-an", out_path]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    viol, vis = [], []
    for i in range(n):
        t = i / FPS
        TEXT_BOXES.clear(); FLAGS.clear()
        arr = frame_fn(t)
        vis.append((bool(FLAGS.get("cta")), bool(FLAGS.get("legal"))))
        for (x0, y0, x1, y1) in TEXT_BOXES:
            # posición real en pantalla tras el zoom base de cámara (1.02) + 8 px de vaivén
            zx0, zx1 = W / 2 + (x0 - W / 2) * 1.02, W / 2 + (x1 - W / 2) * 1.02
            if y0 < SAFE_TOP - 4 or y1 > SAFE_BOT + 4 or zx0 < SAFE_X - 8 or zx1 > W - SAFE_X + 8:
                viol.append((round(t, 2), (x0, y0, x1, y1)))
        if cover_path and cover_t is not None and i == int(round(cover_t * FPS)):
            Image.fromarray(arr).save(cover_path)
        pr.stdin.write(arr.tobytes())
    pr.stdin.close(); pr.wait()
    return viol, vis


# ------------------------------------------------------------------ elementos nuevos: confeti y vidrio
@lru_cache(None)
def _confetti_piece(c, w, h, ang):
    im = Image.new("RGBA", (w, h), c + (255,))
    sh = np.asarray(im, np.float32).copy(); sh[..., :3] *= np.linspace(1.15, 0.8, h)[:, None, None]
    im = Image.fromarray(np.clip(sh, 0, 255).astype(np.uint8), "RGBA")
    return im.rotate(ang, resample=Image.BICUBIC, expand=True)

class Confetti:
    """Confeti de papel naranja/dorado/blanco que cae girando (se ve el giro 3D por el ancho que cambia)."""
    def __init__(self, t0, n=70, seed=1, x=(0, W), y0=(-300, -40), spread=1.0):
        R = random.Random(seed); self.t0 = t0
        self.p = [dict(x=R.uniform(*x), y=R.uniform(*y0), vx=R.uniform(-90, 90) * spread, vy=R.uniform(260, 520), c=R.choice([ORANGE, GOLD, GOLD, WHITE, (255, 140, 60)]),
                       w=R.randint(14, 24), h=R.randint(7, 11), ang=R.uniform(0, 360), spin=R.uniform(-260, 260), flip=R.uniform(4, 11), ph=R.uniform(0, 6.28)) for _ in range(n)]

    def draw(self, cv, t, dx=0):
        a = t - self.t0
        if a < 0 or a > 4.5: return
        for q in self.p:
            x = q["x"] + q["vx"] * a + 30 * math.sin(a * 2 + q["ph"]) + dx; y = q["y"] + q["vy"] * a
            if y > H + 40: continue
            fw = max(2, int(q["w"] * abs(math.cos(a * q["flip"] + q["ph"]))))
            ang = int((q["ang"] + q["spin"] * a) // 15 * 15) % 360
            paste(cv, _confetti_piece(q["c"], fw, q["h"], ang), x, y, min(1.0, (4.5 - a) / 0.8))

def glass(cv, box, radius=28, tint=(255, 255, 255), op=0.10, border=0.28, blur=22, alpha=1.0):
    """Panel de vidrio esmerilado: desenfoca lo que hay detrás, aclara y suma un borde fino."""
    if alpha <= 0.01: return
    x0, y0, x1, y1 = [int(v) for v in box]; x0, y0 = max(0, x0), max(0, y0); x1, y1 = min(W, x1), min(H, y1)
    if x1 - x0 < 4 or y1 - y0 < 4: return
    reg = cv.crop((x0, y0, x1, y1)).filter(ImageFilter.GaussianBlur(blur))
    reg = Image.blend(reg, Image.new("RGBA", reg.size, tint + (255,)), op)
    m = Image.new("L", reg.size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, reg.width - 1, reg.height - 1), radius, fill=int(255 * alpha))
    cv.paste(reg, (x0, y0), m)
    lay = Image.new("RGBA", reg.size, (0, 0, 0, 0))
    ImageDraw.Draw(lay).rounded_rectangle((0, 0, reg.width - 1, reg.height - 1), radius, outline=(255, 255, 255, int(255 * border * alpha)), width=2)
    cv.alpha_composite(lay, (x0, y0))


# ------------------------------------------------------------------ estelas de luz (light trails)
class LightTrails:
    """Estelas de luz que barren detrás del sujeto: se dibujan (expo-out) y luego un brillo recorre la curva."""
    def __init__(self, curves, t0=0.0, colors=((255, 150, 50), GOLD, (255, 210, 140)), width=(5, 3, 2), seed=1):
        self.curves = []
        for k, (p0, p1, p2, p3) in enumerate(curves):
            u = np.linspace(0, 1, 160)[:, None]
            pts = ((1 - u) ** 3) * np.array(p0) + 3 * ((1 - u) ** 2) * u * np.array(p1) + 3 * (1 - u) * u ** 2 * np.array(p2) + u ** 3 * np.array(p3)
            for j in range(3):            # haz de 3 líneas paralelas por curva
                off = (j - 1) * 14
                self.curves.append((pts + np.array([0, off]), colors[(k + j) % len(colors)], width[j % len(width)], 0.12 * k + 0.05 * j))
        self.t0 = t0

    def draw(self, cv, t, dx=0, op=1.0):
        q = 4
        lay = Image.new("RGBA", (W // q, H // q), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        sharp = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ds = ImageDraw.Draw(sharp)
        for pts, c, w, delay in self.curves:
            p = EXPO(prog(t, self.t0 + delay, self.t0 + delay + 0.9))
            if p <= 0: continue
            n = max(2, int(len(pts) * p)); P = pts[:n] + np.array([dx, 0])
            d.line([tuple(v / q) for v in P], fill=c + (int(200 * op),), width=max(2, w * 3 // q + 2))
            ds.line([tuple(v) for v in P], fill=c + (int(230 * op),), width=w)
            hpos = ((t - self.t0 - delay) * 0.45) % 1.4                 # brillo que viaja por la curva
            if hpos < 1:
                i = int(hpos * (len(pts) - 1))
                if i < n:
                    seg = P[max(0, i - 10): i + 1]
                    if len(seg) > 1: ds.line([tuple(v) for v in seg], fill=(255, 250, 235, int(255 * op)), width=w + 2)
        glow = lay.filter(ImageFilter.GaussianBlur(5)).resize((W, H), Image.BILINEAR)
        glow.putalpha(glow.getchannel("A").point(lambda v: min(255, v * 2)))
        cv.alpha_composite(glow); cv.alpha_composite(sharp.filter(ImageFilter.GaussianBlur(0.8)))
