"""Props dibujados por código: caja de regalo, tragamonedas con símbolos navideños, celular genérico (sin logo)."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from reel import *

def _shade(im, top=1.15, bottom=0.78, left=1.08, right=0.9):
    a = np.asarray(im, np.float32); h, w = a.shape[:2]
    g = np.linspace(top, bottom, h)[:, None] * np.linspace(left, right, w)[None, :]
    a[..., :3] = np.clip(a[..., :3] * g[..., None], 0, 255)
    return Image.fromarray(a.astype(np.uint8), "RGBA")

@lru_cache(None)
def gift_body(w=300, h=230):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, h - 1), 10, fill=ORANGE)
    d.rectangle((w / 2 - 22, 0, w / 2 + 22, h), fill=GOLD)
    d.rectangle((w / 2 - 22, 0, w / 2 - 12, h), fill=(255, 226, 120))
    im = _shade(im)
    sh, p = soft_shadow(im, 12, 10, 0.45)
    return sh

@lru_cache(None)
def gift_lid(w=300, h=230):
    lw, lh = int(w * 1.08), int(h * 0.25)
    im = Image.new("RGBA", (lw, lh + 110), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 110, lw - 1, 110 + lh), 10, fill=(255, 112, 52))
    d.rectangle((lw / 2 - 24, 110, lw / 2 + 24, 110 + lh), fill=GOLD)
    c = lw / 2
    for sgn in (-1, 1):                       # lazos del moño
        loop = Image.new("RGBA", (150, 60), (0, 0, 0, 0)); ld = ImageDraw.Draw(loop)
        ld.ellipse((2, 2, 147, 57), fill=GOLD); ld.ellipse((48, 20, 122, 40), fill=(196, 140, 30))
        loop = loop.rotate(-sgn * 30 + (180 if sgn < 0 else 0), expand=True, resample=Image.BICUBIC)
        im.alpha_composite(loop, (int(c - (loop.width if sgn < 0 else 0) + sgn * 4), int(112 - loop.height + 18)))
    d.rounded_rectangle((c - 22, 88, c + 22, 124), 10, fill=(226, 170, 45))
    im = _shade(im, 1.12, 0.85)
    sh, p = soft_shadow(im, 10, 8, 0.4)
    return sh

# ------------------------------------------------------------------ símbolos de la tragamonedas (vector, sin emojis)
@lru_cache(None)
def symbol(kind, s=120):
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = s / 2
    if kind == "star":
        pts = []
        for i in range(10):
            r = s * 0.46 if i % 2 == 0 else s * 0.19; a = -math.pi / 2 + i * math.pi / 5
            pts.append((c + math.cos(a) * r, c + 4 + math.sin(a) * r))
        d.polygon(pts, fill=GOLD, outline=(190, 135, 25)); im = _shade(im, 1.2, 0.85)
    elif kind == "bell":
        d.pieslice((s * 0.2, s * 0.12, s * 0.8, s * 0.9), 180, 360, fill=GOLD)
        d.polygon([(s * 0.2, s * 0.51), (s * 0.8, s * 0.51), (s * 0.9, s * 0.78), (s * 0.1, s * 0.78)], fill=GOLD)
        d.ellipse((s * 0.42, s * 0.74, s * 0.58, s * 0.9), fill=(200, 140, 30))
        d.ellipse((s * 0.45, s * 0.04, s * 0.55, s * 0.15), fill=(200, 140, 30))
        im = _shade(im, 1.2, 0.8)
    else:  # regalo
        d.rounded_rectangle((s * 0.16, s * 0.36, s * 0.84, s * 0.9), 6, fill=ORANGE)
        d.rectangle((s * 0.12, s * 0.28, s * 0.88, s * 0.42), fill=(255, 120, 60))
        d.rectangle((s * 0.45, s * 0.28, s * 0.55, s * 0.9), fill=GOLD)
        d.ellipse((s * 0.22, s * 0.1, s * 0.5, s * 0.32), fill=GOLD); d.ellipse((s * 0.5, s * 0.1, s * 0.78, s * 0.32), fill=GOLD)
        im = _shade(im, 1.15, 0.85)
    return im

class SlotMachine:
    """Tragamonedas con 3 rodillos: estrella, campana, regalo. Se detiene en 3 regalos. Sin montos."""
    SYMS = ["star", "bell", "gift"]
    def __init__(self, stops=(1.5, 1.8, 2.1), v=2400, cell=150):
        self.stops, self.v, self.cell = stops, v, cell
        W_, H_ = 520, 640
        cab = Image.new("RGBA", (W_, H_), (0, 0, 0, 0)); d = ImageDraw.Draw(cab)
        d.rounded_rectangle((0, 0, W_ - 1, H_ - 1), 40, fill=(20, 15, 18), outline=GOLD, width=6)
        d.rounded_rectangle((26, 26, W_ - 27, 120), 20, fill=ORANGE)
        for i in range(9):                                   # bombillos del marco superior
            x = 60 + i * 50; d.ellipse((x - 9, 64, x + 9, 82), fill=(255, 236, 190))
        d.rounded_rectangle((30, 160, W_ - 31, 520), 18, fill=(8, 8, 8))
        d.rounded_rectangle((60, 560, W_ - 61, 600), 14, fill=(40, 30, 30))
        self.cab = _shade(cab, 1.08, 0.86)
        self.win = (42, 172, W_ - 43, 508)
        self.size = (W_, H_)

    def offset(self, i, t):
        ts = self.stops[i]; t0 = ts - 0.5; o0 = self.v * max(0.0, t0)
        if t < t0: return self.v * max(0.0, t)
        period = 3 * self.cell
        target = math.ceil((o0 + self.v * 0.22) / period) * period + 2 * self.cell   # índice 2 = regalo
        return o0 + (target - o0) * EXPO(prog(t, t0, ts))

    def render(self, t):
        im = self.cab.copy()
        x0, y0, x1, y1 = self.win; rw = (x1 - x0 - 20) // 3; rh = y1 - y0
        for i in range(3):
            reel = Image.new("RGBA", (rw, rh), (244, 236, 222, 255))
            off = self.offset(i, t); speed = abs(self.offset(i, t + 1 / 30) - off) * 30
            base = int(off // self.cell)
            for k in range(-2, 4):
                idx = (base + k) % 3
                y = rh / 2 - self.cell / 2 + (k * self.cell - (off % self.cell))
                sy = symbol(self.SYMS[idx], 118)
                reel.alpha_composite(sy, (int(rw / 2 - 59), int(y + self.cell / 2 - 59)))
            if speed > 200:                                  # motion blur vertical
                reel = reel.resize((rw, max(4, rh // 6)), Image.BILINEAR).resize((rw, rh), Image.BILINEAR)
            sh = np.asarray(reel, np.float32)                # sombreado cilíndrico
            g = 1 - 0.45 * (np.abs(np.linspace(-1, 1, rh)) ** 2)
            sh[..., :3] *= g[:, None, None]; reel = Image.fromarray(sh.astype(np.uint8), "RGBA")
            im.alpha_composite(reel, (x0 + 10 + i * rw, y0))
        d = ImageDraw.Draw(im)
        for i in range(1, 3): d.line((x0 + 10 + i * rw, y0, x0 + 10 + i * rw, y1), fill=(30, 26, 26), width=4)
        win = t > self.stops[-1] + 0.05
        lc = GOLD if win else (150, 110, 40)
        d.line((x0, (y0 + y1) / 2, x1, (y0 + y1) / 2), fill=lc + (220 if win else 120,), width=4 if win else 2)
        return im

# ------------------------------------------------------------------ celular genérico
def phone(content, w=340, h=640):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, h - 1), 54, fill=(16, 16, 16), outline=(64, 62, 60), width=4)
    sw, sh = w - 26, h - 26
    scr = Image.new("RGBA", (sw, sh), (20, 20, 22, 255)); content(scr)
    m = Image.new("L", (sw, sh), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, sw - 1, sh - 1), 42, fill=255)
    im.paste(scr, (13, 13), m)
    d.rounded_rectangle((w / 2 - 56, 24, w / 2 + 56, 52), 14, fill=(5, 5, 5))
    gl = Image.new("L", (w, h), 0); ImageDraw.Draw(gl).polygon([(0, 0), (w * 0.55, 0), (0, h * 0.4)], fill=22)   # reflejo del vidrio
    glass = Image.new("RGBA", (w, h), (255, 255, 255, 0)); glass.putalpha(ImageChops.multiply(gl.filter(ImageFilter.GaussianBlur(20)), im.getchannel("A")))
    im.alpha_composite(glass)
    sh_, p = soft_shadow(im, 22, 16, 0.5)
    return sh_

def centered(d, sw, y, s, f, fill):
    l, t, r, b = f.getbbox(s); d.text(((sw - (r - l)) / 2 - l, y - t), s, font=f, fill=fill)

def button(d, sw, y, label, pressed=False, color=ORANGE):
    c = tuple(int(v * 0.82) for v in color) if pressed else color
    d.rounded_rectangle((24, y, sw - 24, y + 62), 31, fill=c)
    f = font("mont-ExtraBold", 22); l, t, r, b = f.getbbox(label)
    d.text(((sw - (r - l)) / 2 - l, y + 31 - (b - t) / 2 - t), label, font=f, fill=WHITE)

def tap(d, x, y, p):
    if 0 < p < 1:
        e = EXPO(p); r = 18 + 46 * e
        d.ellipse((x - r, y - r, x + r, y + r), outline=(255, 255, 255, int(200 * (1 - p))), width=4)
        d.ellipse((x - 14, y - 14, x + 14, y + 14), fill=(255, 255, 255, int(170 * (1 - p))))

# ------------------------------------------------------------------ tarjeta de bono (gift card con foil dorado)
VW, VH = 680, 380

@lru_cache(None)
def voucher_base(label="PACK DE BIENVENIDA"):
    im = Image.new("RGBA", (VW, VH), (0, 0, 0, 0))
    yy, xx = np.mgrid[0:VH, 0:VW].astype(np.float32)
    g = (xx / VW * 0.6 + yy / VH * 0.4)
    base = np.stack([255 - g * 40, 96 - g * 40, 40 - g * 22], -1)
    stripes = (np.sin((xx + yy) * 0.09) > 0.92) * 10                 # textura diagonal sutil
    base = np.clip(base + stripes[..., None], 0, 255)
    card = Image.fromarray(base.astype(np.uint8)).convert("RGBA")
    m = Image.new("L", (VW, VH), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, VW - 1, VH - 1), 30, fill=255)
    im.paste(card, (0, 0), m); d = ImageDraw.Draw(im)
    d.rounded_rectangle((3, 3, VW - 4, VH - 4), 28, outline=GOLD, width=6)                        # foil
    d.rounded_rectangle((16, 16, VW - 17, VH - 17), 20, outline=(255, 214, 120), width=2)
    d.rectangle((VW - 84, 6, VW - 50, VH - 6), fill=GOLD)                                     # cinta vertical
    d.rectangle((VW - 84, 6, VW - 75, VH - 6), fill=(255, 226, 130))
    sy = VH - 92                                                                                # talón perforado
    for x in range(30, VW - 100, 22): d.ellipse((x, sy - 3, x + 6, sy + 3), fill=(120, 30, 8))
    d.text((44, 40), label, font=font("monti-ExtraBold", 24), fill=(255, 236, 200))
    d.text((44, sy + 26), f"CÓDIGO  {CFG['CODIGO']}", font=font("monti-ExtraBold", 28), fill=WHITE)
    # moño en la esquina
    bw = Image.new("RGBA", (200, 140), (0, 0, 0, 0)); bd = ImageDraw.Draw(bw)
    for sgn in (-1, 1):
        loop = Image.new("RGBA", (110, 50), (0, 0, 0, 0)); ld = ImageDraw.Draw(loop)
        ld.ellipse((2, 2, 107, 47), fill=GOLD); ld.ellipse((38, 16, 88, 32), fill=(200, 145, 30))
        loop = loop.rotate(-sgn * 32 + (180 if sgn < 0 else 0), expand=True, resample=Image.BICUBIC)
        bw.alpha_composite(loop, (int(100 - (loop.width if sgn < 0 else 0) + sgn * 4), int(70 - loop.height + 18)))
    bd.rounded_rectangle((84, 52, 116, 84), 8, fill=(230, 172, 46))
    im.alpha_composite(_shade(bw, 1.15, 0.85), (VW - 67 - 100, -26))
    return im

def voucher(t, t0, count_t0=None, count_dur=1.0, label="PACK DE BIENVENIDA"):
    """Tarjeta con el monto. Entra con un giro en Y (escala horizontal, expo-out) y la cruza un brillo."""
    p = EXPO(prog(t, t0, t0 + 0.55))
    if p <= 0: return None
    im = voucher_base(label).copy(); d = ImageDraw.Draw(im)
    v = count_value(t, count_t0 if count_t0 is not None else t0 + 0.25, count_dur)
    d.text((44, 92), "HASTA", font=font("monti-ExtraBold", 30), fill=GOLD)
    f = font("monti-Black", 108); s = money(v)
    d.text((40, 120), s, font=f, fill=WHITE, stroke_width=0)
    d.text((46, 236), "EN TUS PRIMEROS DEPÓSITOS", font=font("monti-ExtraBold", 24), fill=(255, 236, 200))
    ph = prog(t, t0 + 0.7, t0 + 1.4)                              # brillo
    if 0 < ph < 1:
        g = Image.new("L", (VW, VH), 0); gd = ImageDraw.Draw(g); x = -200 + (VW + 400) * IO(ph)
        gd.polygon([(x, 0), (x + 90, 0), (x - 40, VH), (x - 130, VH)], fill=120)
        g = ImageChops.multiply(g.filter(ImageFilter.GaussianBlur(14)), im.getchannel("A"))
        wl = Image.new("RGBA", (VW, VH), (255, 255, 255, 0)); wl.putalpha(g); im.alpha_composite(wl)
    sx = max(0.02, p)
    im = im.resize((max(2, int(VW * sx)), int(VH * (0.92 + 0.08 * p))), Image.BILINEAR)
    sh, _ = soft_shadow(im, 22, 16, 0.45)
    return sh


# ------------------------------------------------------------------ etiqueta de precio en paralelogramo con borde neón
def price_tag(t, t0, count_t0=None, count_dur=1.0, w=620, h=290, label="HASTA"):
    p = EXPO(prog(t, t0, t0 + 0.5))
    if p <= 0: return None
    sk = 60; pad = 40
    im = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    poly = [(pad + sk, pad), (pad + w, pad), (pad + w - sk, pad + h), (pad, pad + h)]
    body = Image.new("RGBA", im.size, (0, 0, 0, 0)); bd = ImageDraw.Draw(body)
    bd.polygon(poly, fill=(48, 10, 6, 215))
    im.alpha_composite(body)
    line = Image.new("RGBA", im.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(line)
    ld.line(poly + [poly[0]], fill=GOLD + (255,), width=5, joint="curve")
    glow = Image.new("RGBA", im.size, GOLD + (0,)); glow.putalpha(line.getchannel("A").filter(ImageFilter.GaussianBlur(10)).point(lambda v: min(255, v * 2.5)))
    m = diag_mask(im.width, im.height, p, 0.5)              # el borde se "enciende" en diagonal
    for L in (glow, line):
        L.putalpha(ImageChops.multiply(L.getchannel("A"), m)); im.alpha_composite(L)
    d = ImageDraw.Draw(im)
    a = int(255 * prog(t, t0 + 0.15, t0 + 0.45))
    d.text((pad + sk + 40, pad + 30), label, font=font("monti-ExtraBold", 30), fill=(255, 255, 255, a))
    v = count_value(t, count_t0 if count_t0 is not None else t0 + 0.2, count_dur)
    s = money(v); main, dec = (s.split(".", 1) + [""])[:2]
    x = pad + sk + 26; y = pad + 66
    s1, s2 = 128, 64
    avail = pad + w - sk * 0.75 - 34 - x                     # borde derecho del rombo a la altura del precio
    f1, f2 = font("monti-Black", s1), font("monti-Black", s2)
    tot = f1.getlength(main) + 4 + (f2.getlength("." + dec) if dec else 0)
    if tot > avail:
        k = avail / tot; s1, s2 = int(s1 * k), int(s2 * k)
        f1, f2 = font("monti-Black", s1), font("monti-Black", s2); y += int((128 - s1) * 0.55)
    d.text((x, y), main, font=f1, fill=(255, 255, 255, a))
    x2 = x + f1.getlength(main) + 4
    if dec: d.text((x2, y + 10), "." + dec, font=f2, fill=GOLD + (a,))
    d.text((x - 8, pad + h - 62), "EN TUS PRIMEROS DEPÓSITOS", font=font("monti-ExtraBold", 26), fill=(255, 236, 200, a))
    return im

# ------------------------------------------------------------------ objetos flotando con profundidad
@lru_cache(None)
def ornament(r, color):
    s = r * 2 + 40
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    yy, xx = np.mgrid[0:s, 0:s].astype(np.float32); c = s / 2
    d = np.sqrt((xx - c) ** 2 + (yy - c - 10) ** 2) / r
    inside = (d <= 1).astype(np.float32)
    spec = np.clip(1 - np.sqrt((xx - c + r * 0.35) ** 2 + (yy - c - 10 + r * 0.38) ** 2) / (r * 0.35), 0, 1) ** 2
    shade = 0.55 + 0.6 * np.clip(1 - np.sqrt((xx - c + r * 0.3) ** 2 + (yy - c - 10 + r * 0.3) ** 2) / (r * 1.6), 0, 1)
    rgb = np.array(color, np.float32)[None, None, :] * shade[..., None] + spec[..., None] * 255 * 0.9
    arr = np.concatenate([np.clip(rgb, 0, 255), (inside * 255)[..., None]], -1).astype(np.uint8)
    im = Image.fromarray(arr, "RGBA").filter(ImageFilter.GaussianBlur(0.6))
    dd = ImageDraw.Draw(im); dd.rounded_rectangle((c - r * 0.22, c - 10 - r - 14, c + r * 0.22, c - 10 - r + 6), 4, fill=(200, 150, 50))
    return im

class Floaters:
    """Esferas y regalos flotando en distintas profundidades (los cercanos desenfocados)."""
    def __init__(self, items, seed=1):
        # items: (x, y, tipo, tamaño, profundidad 0..1, color)
        self.items = items; self.cache = {}

    def _sprite(self, kind, size, depth, color):
        key = (kind, size, depth, color)
        if key not in self.cache:
            im = ornament(size, color) if kind == "orn" else gift_body(int(size * 2), int(size * 1.6))
            if kind == "gift":
                lid = gift_lid(int(size * 2), int(size * 1.6)); comb = Image.new("RGBA", (max(im.width, lid.width), im.height + lid.height - 40), (0, 0, 0, 0))
                comb.alpha_composite(lid, ((comb.width - lid.width) // 2, 0)); comb.alpha_composite(im, ((comb.width - im.width) // 2, lid.height - 40)); im = comb
            blur = abs(depth - 0.5) * 16
            if blur > 0.5: im = im.filter(ImageFilter.GaussianBlur(blur))
            self.cache[key] = im
        return self.cache[key]

    def draw(self, cv, t, dx=0, layer="back"):
        for i, (x, y, kind, size, depth, color) in enumerate(self.items):
            if (layer == "back") != (depth < 0.5): continue
            sp = self._sprite(kind, size, depth, color)
            fy = math.sin(t * (0.8 + 0.2 * i) + i) * 14 * (0.5 + depth)
            rot = math.sin(t * 0.6 + i * 1.7) * 8
            a = EXPO(prog(t, -0.2 + 0.05 * i, 0.5 + 0.05 * i))
            paste(cv, sp, x + dx * (0.4 + depth * 1.4), y + fy, a, 1.0, rot=rot)
