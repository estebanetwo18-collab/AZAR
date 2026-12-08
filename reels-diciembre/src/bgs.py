"""Fondos hechos por código, uno distinto por reel. Todos con push-in lento, parallax de 2-3 capas y partículas.

Interfaz: bg = Clase(dur); cv = bg.back(t, cam) -> capas lejana+media (RGBA); bg.front(cv, t, cam) -> capa cercana.
cam = desplazamiento horizontal de la "cámara" (px) para el parallax.
"""
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance
from reel import *

WARM = [(255, 196, 120), GOLD, (255, 150, 70), (255, 228, 190)]

def _lowres_layer(draw_fn, scale=4, blur=2):
    """Dibuja a baja resolución y escala: desenfoque de profundidad barato."""
    lay = Image.new("RGBA", (W // scale, H // scale), (0, 0, 0, 0))
    draw_fn(lay, ImageDraw.Draw(lay), scale)
    if blur: lay = lay.filter(ImageFilter.GaussianBlur(blur))
    return lay.resize((W, H), Image.BILINEAR)

# 1 ------------------------------------------------------------ bokeh de luces navideñas
class BokehNavidad:
    name = "Bokeh de luces navideñas (cálido)"
    def __init__(self, dur):
        self.dur = dur
        base = grad_img(W, H, [(0, (22, 10, 6)), (0.45, (46, 20, 9)), (1, (10, 6, 5))])
        arr = np.asarray(base, np.float32)
        arr = add_light(arr, radial_l(W, H, 760, 640, 760, 900, 1.6), (200, 90, 30), 0.85)
        arr = add_light(arr, radial_l(W, H, 180, 1500, 600, 500, 2.0), (120, 50, 15), 0.6)
        far = Image.fromarray(arr.astype(np.uint8))
        def dots(lay, d, s):     # luces lejanas muy desenfocadas
            R = random.Random(4)
            for _ in range(90):
                x, y, r = R.uniform(0, W / s), R.uniform(0, H * 0.8 / s), R.uniform(2, 6)
                c = R.choice(WARM); d.ellipse((x - r, y - r, x + r, y + r), fill=c + (int(R.uniform(60, 150)),))
        far = Image.alpha_composite(far.convert("RGBA"), _lowres_layer(dots, 4, 3))
        self.far = Plate(far, 1.14)
        self.mid = Field(26, 7, (22, 58), WARM, vel=(4, -10), hard=0.42, op=(0.25, 0.6), sway=14)
        self.near = Field(6, 8, (90, 150), [(255, 170, 90), GOLD], vel=(10, -24), op=(0.10, 0.2), sway=30)

    def back(self, t, cam):
        cv = self.far.get(t, self.dur, cam * 0.3, 0, 0.06)
        self.mid.draw(cv, t, cam * 0.7); return cv

    def front(self, cv, t, cam): self.near.draw(cv, t, cam * 1.6)

# 2 ------------------------------------------------------------ selva nocturna con luciérnagas y guirnaldas
class SelvaNoche:
    name = "Selva nocturna con luciérnagas y guirnaldas (foto de selva del material de la agencia + capas por código)"
    def __init__(self, dur):
        self.dur = dur
        im = Image.open(A("bg_selva.png")).convert("RGB").filter(ImageFilter.GaussianBlur(4))
        im = ImageEnhance.Brightness(im).enhance(0.66); im = ImageEnhance.Color(im).enhance(0.85)
        arr = np.asarray(im, np.float32); arr[..., 2] *= 0.9
        arr = add_light(arr, radial_l(W, H, 820, 260, 700, 600, 1.8), (150, 80, 25), 0.7)
        self.far = Plate(Image.fromarray(arr.astype(np.uint8)), 1.12)
        self.g = [Garland(-60, 250, 1140, 330, 200, 14, 3, 13), Garland(-60, 560, 700, 470, 120, 8, 4, 10)]
        self.flies = Field(30, 9, (3, 6), [(240, 230, 120), (255, 210, 110), (210, 240, 120)], vel=(6, -8), sway=26, core=0.9, op=(0.4, 0.95), twinkle=2.2)
        self.flies_far = Field(40, 10, (2, 3), [(240, 220, 130)], area=(0, 300, W, 1500), vel=(3, -3), sway=12, core=0.8, op=(0.2, 0.5), twinkle=2.5)
        def leaves(lay, d, s):   # hojas en primer plano, oscuras y desenfocadas
            for cx, cy, rx, ry, a in [(-20, 1700, 260, 90, 25), (60, 1880, 300, 80, -10), (1100, 1760, 280, 85, -30), (1040, 140, 240, 70, 20)]:
                pts = [(cx / s + math.cos(math.radians(a)) * rx / s * math.cos(k) - math.sin(math.radians(a)) * ry / s * math.sin(k),
                        cy / s + math.sin(math.radians(a)) * rx / s * math.cos(k) + math.cos(math.radians(a)) * ry / s * math.sin(k))
                       for k in np.linspace(0, 2 * math.pi, 40)]
                d.polygon(pts, fill=(6, 14, 8, 235))
        self.leaves = _lowres_layer(leaves, 4, 6)

    def back(self, t, cam):
        cv = self.far.get(t, self.dur, cam * 0.3, 0, 0.05)
        self.flies_far.draw(cv, t, cam * 0.4)
        for i, g in enumerate(self.g): g.draw(cv, t, cam * (0.6 + 0.2 * i))
        return cv

    def front(self, cv, t, cam):
        self.flies.draw(cv, t, cam * 1.2)
        paste(cv, self.leaves, W / 2 + cam * 1.8, H / 2)

# 3 ------------------------------------------------------------ fuegos artificiales dorados
class Fuegos:
    name = "Cielo nocturno con fuegos artificiales dorados y bruma"
    def __init__(self, dur, extra_bursts=()):
        self.dur = dur
        sky = grad_img(W, H, [(0, (6, 5, 8)), (0.6, (16, 10, 8)), (0.82, (60, 28, 12)), (1, (12, 8, 6))])
        arr = np.asarray(sky, np.float32)
        arr = add_light(arr, radial_l(W, H, 540, 1600, 900, 350, 1.4), (160, 70, 20), 0.7)
        sky = Image.fromarray(arr.astype(np.uint8)).convert("RGBA")
        d = ImageDraw.Draw(sky); R = random.Random(5); x = -20
        while x < W + 20:                      # skyline lejano
            w = R.randint(40, 110); h = R.randint(90, 330)
            d.rectangle((x, 1720 - h, x + w, H), fill=(9, 7, 7))
            for _ in range(R.randint(2, 8)):
                wx, wy = R.randint(x + 6, x + w - 10), R.randint(1720 - h + 10, 1700)
                d.rectangle((wx, wy, wx + 5, wy + 7), fill=(255, 190, 110, R.randint(80, 200)))
            x += w + R.randint(0, 14)
        self.far = Plate(sky.filter(ImageFilter.GaussianBlur(1.5)), 1.1)
        R = random.Random(13)
        self.bursts = []                       # (t0, x, y, radio, n, capa)
        t0 = -1.2
        while t0 < dur:
            self.bursts.append((t0, R.uniform(80, 1000), R.uniform(250, 1000), R.uniform(160, 330), R.randint(34, 52), R.random() < 0.55))
            t0 += R.uniform(0.35, 0.8)
        for b in extra_bursts: self.bursts.append(b)
        self.haze = value_noise(W // 4, H // 4, 60, 3, 3)
        self.embers = Field(30, 14, (3, 7), [GOLD, (255, 210, 140)], vel=(5, -30), core=0.8, op=(0.2, 0.6))

    def _draw_bursts(self, t, far):
        s = 2 if far else 1
        lay = Image.new("RGBA", (W // s, H // s), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        for (t0, x, y, rad, n, is_far) in self.bursts:
            if is_far != far: continue
            age = t - t0
            if age < 0 or age > 2.0: continue
            R = random.Random(int(t0 * 1000)); k = 0.55 if far else 1.0
            for i in range(n):
                a = i / n * 2 * math.pi + R.uniform(-0.08, 0.08); v = rad * R.uniform(0.75, 1.05) * k
                for tr in (0.0, 0.06, 0.12):   # estela
                    tt = max(0.0, age - tr); e = 1 - (1 - min(1, tt / 1.1)) ** 3
                    px = x + math.cos(a) * v * e; py = y + math.sin(a) * v * e + 90 * tt * tt
                    al = max(0.0, 1 - age / 2.0) * (1 - tr * 5)
                    r = (5.5 if not far else 4.0) * (1 - tr * 2.5)
                    c = GOLD if i % 3 else (255, 236, 200)
                    d.ellipse(((px - r) / s, (py - r) / s, (px + r) / s, (py + r) / s), fill=c + (int(255 * al),))
            if age < 0.25:                     # destello inicial
                r = 40 * k * (1 - age / 0.25)
                d.ellipse(((x - r) / s, (y - r) / s, (x + r) / s, (y + r) / s), fill=(255, 230, 180, int(60 * (1 - age / 0.25))))
        glow = lay.filter(ImageFilter.GaussianBlur(6 if far else 10))
        glow.putalpha(glow.getchannel("A").point(lambda v: min(255, v * 3)))
        out = Image.alpha_composite(glow, lay.filter(ImageFilter.GaussianBlur(0.8 if far else 0.4)))
        return out.resize((W, H), Image.BILINEAR) if far else out

    def back(self, t, cam):
        cv = self.far.get(t, self.dur, cam * 0.25, 0, 0.05)
        cv.alpha_composite(self._draw_bursts(t, True))
        hz = np.roll(self.haze, int(t * 6), axis=1)
        m = Image.fromarray((np.clip(hz - 0.45, 0, 1) * 160).astype(np.uint8)).resize((W, H), Image.BILINEAR)
        h = Image.new("RGBA", (W, H), (120, 70, 40, 0)); h.putalpha(m); cv.alpha_composite(h)
        cv.alpha_composite(self._draw_bursts(t, False))
        return cv

    def front(self, cv, t, cam): self.embers.draw(cv, t, cam * 1.4)

# 4 ------------------------------------------------------------ estudio negro con neón morado/naranja y piso reflectante
class EstudioNeon:
    name = "Estudio negro con neón morado y naranja, piso reflectante"
    def __init__(self, dur):
        self.dur = dur
        wall = value_noise(W, H, 300, 21, 3)
        arr = np.stack([wall * 16 + 8] * 3, -1).astype(np.float32)
        arr[..., 2] += 2
        neon = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(neon)
        d.arc((150, 240, 930, 1020), 180, 360, fill=(170, 70, 255), width=14)          # arco morado
        d.line((150, 630, 150, 1330), fill=(170, 70, 255), width=14); d.line((930, 630, 930, 1330), fill=(170, 70, 255), width=14)
        d.line((1010, 330, 1010, 1330), fill=ORANGE, width=12); d.line((70, 1060, 70, 1330), fill=ORANGE, width=12)
        glow = neon.filter(ImageFilter.GaussianBlur(26)); glow2 = neon.filter(ImageFilter.GaussianBlur(70))
        core = neon.copy(); cd = core.getchannel("A")
        img = Image.fromarray(arr.astype(np.uint8)).convert("RGBA")
        for g, k in ((glow2, 0.9), (glow, 1.0)):
            g2 = g.copy(); g2.putalpha(g.getchannel("A").point(lambda v: int(min(255, v * 3.2 * k)))); img.alpha_composite(g2)
        tube = Image.new("RGBA", (W, H), (255, 235, 245, 0)); tube.putalpha(neon.getchannel("A").filter(ImageFilter.MinFilter(7)).point(lambda v: int(v * 0.55)))
        img.alpha_composite(neon); img.alpha_composite(tube.filter(ImageFilter.GaussianBlur(1)))
        # piso reflectante desde y=1330
        fy = 1330
        floor = img.crop((0, fy - (H - fy), W, fy)).transpose(Image.FLIP_TOP_BOTTOM).filter(ImageFilter.GaussianBlur(7))
        fa = np.asarray(floor, np.float32); fade = np.linspace(0.55, 0.05, fa.shape[0])[:, None, None]
        fa[..., :3] *= fade; fa[..., :3] += 6
        img.paste(Image.fromarray(fa.astype(np.uint8)).convert("RGBA"), (0, fy))
        ImageDraw.Draw(img).line((0, fy, W, fy), fill=(60, 40, 70, 255), width=2)
        self.far = Plate(img, 1.08)
        self.haze = value_noise(W // 4, H // 4, 50, 8, 3)
        self.dust = Field(30, 22, (2, 4), [(220, 180, 255), (255, 200, 160)], vel=(3, -6), op=(0.15, 0.45), core=0.5)

    def back(self, t, cam):
        cv = self.far.get(t, self.dur, cam * 0.35, 0, 0.045)
        fl = 0.93 + 0.07 * (math.sin(t * 23) > 0.96)          # parpadeo mínimo del neón
        if fl < 1: cv = Image.blend(cv, Image.new("RGBA", (W, H), (0, 0, 0, 255)), 0.05)
        hz = np.roll(self.haze, int(t * 5), axis=1)
        m = Image.fromarray((np.clip(hz - 0.5, 0, 1) * 120).astype(np.uint8)).resize((W, H), Image.BILINEAR)
        h = Image.new("RGBA", (W, H), (120, 70, 160, 0)); h.putalpha(m); cv.alpha_composite(h)
        return cv

    def front(self, cv, t, cam): self.dust.draw(cv, t, cam * 1.3)

# 5 ------------------------------------------------------------ luz volumétrica naranja con polvo flotando
class Volumetrica:
    name = "Luz volumétrica naranja con polvo flotando"
    def __init__(self, dur):
        self.dur = dur
        base = grad_img(W, H, [(0, (14, 8, 6)), (0.5, (24, 12, 7)), (1, (8, 5, 4))])
        arr = np.asarray(base, np.float32)
        arr = add_light(arr, radial_l(W, H, 900, 300, 600, 600, 1.5), (180, 80, 25), 0.8)
        self.far = Plate(Image.fromarray(arr.astype(np.uint8)), 1.1)
        self.dust_far = Field(110, 31, (1.2, 2.5), [(255, 220, 170)], vel=(-6, 5), sway=18, core=0.7, op=(0.15, 0.55), twinkle=2)
        self.dust_near = Field(14, 32, (8, 16), [(255, 200, 140)], vel=(-14, 10), sway=30, op=(0.08, 0.2))

    def beams(self, t):
        lay = Image.new("RGBA", (W // 4, H // 4), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        for i, (ang, w, a) in enumerate([(118, 70, 70), (128, 46, 55), (108, 36, 45)]):
            ang = math.radians(ang + 2.2 * math.sin(t * 0.45 + i)); ox, oy = 1150 / 4, -80 / 4; L = 2600 / 4
            p1 = (ox + math.cos(ang - math.radians(w / 10)) * L, oy + math.sin(ang - math.radians(w / 10)) * L)
            p2 = (ox + math.cos(ang + math.radians(w / 10)) * L, oy + math.sin(ang + math.radians(w / 10)) * L)
            d.polygon([(ox, oy), p1, p2], fill=(255, 140, 50, a))
        return lay.filter(ImageFilter.GaussianBlur(14)).resize((W, H), Image.BILINEAR)

    def back(self, t, cam):
        cv = self.far.get(t, self.dur, cam * 0.3, 0, 0.06)
        cv.alpha_composite(self.beams(t)); self.dust_far.draw(cv, t, cam * 0.6); return cv

    def front(self, cv, t, cam): self.dust_near.draw(cv, t, cam * 1.6)

# 6 ------------------------------------------------------------ grafito texturizado (tutorial)
class Grafito:
    name = "Grafito texturizado con luz lateral"
    def __init__(self, dur):
        self.dur = dur
        n1 = value_noise(W, H, 220, 41, 5); n2 = value_noise(W, H, 18, 42, 2)
        streak = np.asarray(Image.fromarray((value_noise(W, 60, 9, 43, 2) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32) / 255
        g = 28 + n1 * 22 + n2 * 7 + streak * 6
        arr = np.stack([g * 1.02, g, g * 0.97], -1)
        arr = add_light(arr, radial_l(W, H, 200, 300, 1100, 1300, 1.3), (90, 80, 70), 0.55)
        arr = add_light(arr, radial_l(W, H, 860, 1200, 500, 800, 1.6), (150, 60, 20), 0.5)
        self.far = Plate(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)), 1.08)
        self.dust = Field(40, 44, (1.5, 3), [(230, 220, 210)], vel=(4, -5), core=0.6, op=(0.1, 0.35))
        self.near = Field(5, 45, (70, 120), [(255, 150, 80)], vel=(8, -10), op=(0.05, 0.1), sway=30)

    def back(self, t, cam):
        cv = self.far.get(t, self.dur, cam * 0.3, 0, 0.04); self.dust.draw(cv, t, cam * 0.7); return cv

    def front(self, cv, t, cam): self.near.draw(cv, t, cam * 1.5)

# 7 ------------------------------------------------------------ lounge de mármol oscuro con dorado
class Marmol:
    name = "Lounge de mármol oscuro con detalles dorados"
    def __init__(self, dur):
        self.dur = dur
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        n = value_noise(W, H, 380, 51, 5)
        v = np.abs(np.sin((xx * 0.0032 + yy * 0.0019) * 5 + n * 9.0))
        veins = np.clip(1 - v / 0.05, 0, 1) ** 2 * 0.8 + np.clip(1 - v / 0.22, 0, 1) * 0.12
        base = 16 + n * 14
        veins = Image.fromarray((veins * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.6)); veins = np.asarray(veins, np.float32) / 255
        arr = np.stack([base + veins * 75, base * 0.95 + veins * 62, base * 0.9 + veins * 44], -1)
        img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
        d = ImageDraw.Draw(img)
        for x in (230, 850):                   # paneles con filete dorado
            d.rectangle((x - 150, 300, x + 150, 1380), outline=(120, 92, 40), width=3); d.rectangle((x - 138, 312, x + 138, 1368), outline=(60, 46, 24), width=2)
        d.rectangle((0, 1420, W, 1436), fill=(196, 150, 60)); d.rectangle((0, 1436, W, H), fill=(14, 11, 10))
        arr = np.asarray(img.convert("RGB"), np.float32)
        for cx in (230, 850):                  # apliques de luz cálida
            arr = add_light(arr, radial_l(W, H, cx, 520, 260, 420, 1.6), (230, 140, 60), 0.75)
        arr = add_light(arr, radial_l(W, H, 540, 1430, 700, 70, 1.2), (255, 190, 90), 0.5)
        self.far = Plate(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)), 1.1)
        self.mid = Field(12, 52, (26, 50), [(255, 190, 110), GOLD], area=(0, 1200, W, 1800), vel=(6, 0), hard=0.35, op=(0.15, 0.35), sway=20)
        self.near = Field(5, 53, (100, 150), [(255, 180, 100)], vel=(14, -6), op=(0.06, 0.12), sway=40)

    def back(self, t, cam):
        cv = self.far.get(t, self.dur, cam * 0.3, 0, 0.05); self.mid.draw(cv, t, cam * 0.8); return cv

    def front(self, cv, t, cam): self.near.draw(cv, t, cam * 1.6)

# 8 ------------------------------------------------------------ playa al atardecer con luces de fiesta
class PlayaAtardecer:
    name = "Playa al atardecer con palmeras y luces de fiesta"
    def __init__(self, dur):
        self.dur = dur; hz = 1180
        sky = np.asarray(grad_img(W, hz, [(0, (34, 16, 14)), (0.45, (110, 44, 22)), (0.85, (232, 120, 50)), (1, (255, 175, 90))]), np.float32)
        sky = add_light(sky, radial_l(W, hz, 760, hz, 520, 330, 1.5), (255, 200, 120), 0.8)
        sea = np.asarray(grad_img(W, 420, [(0, (120, 60, 30)), (1, (30, 18, 16))]), np.float32)
        sand = np.asarray(grad_img(W, H - hz - 420, [(0, (70, 40, 24)), (1, (24, 15, 11))]), np.float32)
        img = Image.fromarray(np.clip(np.concatenate([sky, sea, sand], 0), 0, 255).astype(np.uint8)).convert("RGBA")
        d = ImageDraw.Draw(img)
        d.ellipse((760 - 95, hz - 95, 760 + 95, hz + 95), fill=(255, 214, 150))
        d.rectangle((0, hz, W, hz + 420), fill=None)
        sea_img = Image.fromarray(np.clip(sea, 0, 255).astype(np.uint8)).convert("RGBA"); img.paste(sea_img, (0, hz))
        for (bx, flip) in ((70, 1), (1020, -1)):    # palmeras en silueta
            pts = [(bx + flip * (30 * (k / 20) ** 2) - flip * k * 2, H - 380 - k * 52) for k in range(21)]
            d.line(pts, fill=(14, 8, 7), width=26)
            tx, ty = pts[-1]
            for a in range(0, 360, 40):
                ang = math.radians(a + 15)
                ex, ey = tx + math.cos(ang) * 230, ty + math.sin(ang) * 120 + 60
                mx, my = (tx + ex) / 2, (ty + ey) / 2 - 40
                d.polygon([(tx, ty), (mx, my - 18), (ex, ey), (mx, my + 18)], fill=(14, 8, 7))
        img = img.filter(ImageFilter.GaussianBlur(2.5))
        self.far = Plate(img, 1.08); self.hz = hz
        self.lights = [Garland(-60, 300, 1140, 360, 230, 15, 81, 14, colors=(GOLD, ORANGE, (255, 225, 170), (255, 120, 60))),
                       Garland(-60, 120, 1140, 90, 150, 12, 82, 11, colors=(GOLD, ORANGE, (255, 225, 170)))]
        R = random.Random(83); self.glints = [(R.uniform(560, 960), R.uniform(hz + 10, hz + 360), R.uniform(0, 6.28)) for _ in range(70)]
        self.near = Field(6, 84, (90, 140), [ORANGE, GOLD], vel=(12, -4), op=(0.07, 0.15), sway=30)

    def back(self, t, cam):
        cv = self.far.get(t, self.dur, cam * 0.25, 0, 0.05)
        d = ImageDraw.Draw(cv)
        for x, y, ph in self.glints:            # destellos del sol sobre el mar
            k = math.sin(t * 2.4 + ph)
            if k > 0.2:
                w = 10 + 22 * (y - self.hz) / 360
                d.line((x - w + cam * 0.3, y, x + w + cam * 0.3, y), fill=(255, 220, 160, int(95 * (k - 0.2))), width=2)
        for i, g in enumerate(self.lights): g.draw(cv, t, cam * (0.7 + 0.3 * i))
        return cv

    def front(self, cv, t, cam): self.near.draw(cv, t, cam * 1.6)

# 9 ------------------------------------------------------------ estadio de noche con reflectores y bruma
class Estadio:
    name = "Estadio de noche con reflectores y bruma (sin escudos ni marcas)"
    def __init__(self, dur):
        self.dur = dur
        img = grad_img(W, H, [(0, (5, 6, 8)), (0.5, (12, 12, 12)), (1, (6, 8, 6))]).convert("RGBA")
        d = ImageDraw.Draw(img)
        d.ellipse((-500, 1050, 1580, 2300), fill=(16, 15, 15))                  # gradería
        for k in range(9):
            d.arc((-500 + k * 30, 1050 + k * 30, 1580 - k * 30, 2300 - k * 30), 180, 360, fill=(26, 24, 22), width=3)
        d.ellipse((-200, 1500, 1280, 2350), fill=(14, 34, 18))                   # cancha
        R = random.Random(91)
        for _ in range(500):                                                     # público (luces de celulares)
            a = R.uniform(math.pi * 1.02, math.pi * 1.98); rr = R.uniform(0.78, 0.98)
            x = 540 + math.cos(a) * 1040 * rr; y = 1675 + math.sin(a) * 620 * rr
            if y < 1500: d.point((x, y), fill=(255, 235, 200, R.randint(60, 200)))
        arr = np.asarray(img.convert("RGB"), np.float32)
        self.towers = [(150, 330), (930, 300)]
        for tx, ty in self.towers:
            arr = add_light(arr, radial_l(W, H, tx, ty, 260, 260, 1.8), (255, 240, 220), 0.9)
        img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA"); d = ImageDraw.Draw(img)
        for tx, ty in self.towers:
            d.line((tx, ty + 60, tx + (40 if tx < 540 else -40), 1150), fill=(20, 20, 20), width=10)
            for i in range(4):
                for j in range(3): d.rectangle((tx - 56 + i * 30, ty - 30 + j * 26, tx - 34 + i * 30, ty - 12 + j * 26), fill=(255, 250, 235))
        self.far = Plate(img.filter(ImageFilter.GaussianBlur(1.6)), 1.1)
        self.haze = value_noise(W // 4, H // 4, 40, 92, 3)
        R = random.Random(93); self.flash = [(R.uniform(60, 1020), R.uniform(1150, 1470), R.uniform(0, 30)) for _ in range(40)]
        self.near = Field(8, 94, (60, 110), [(255, 245, 225)], vel=(8, -3), op=(0.05, 0.12), sway=30)

    def beams(self, t):
        lay = Image.new("RGBA", (W // 4, H // 4), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        for i, (tx, ty) in enumerate(self.towers):
            for k in range(3):
                ang = math.radians((60 if tx < 540 else 120) + (k - 1) * 9 + 1.8 * math.sin(t * 0.5 + i + k))
                L = 1900 / 4; w = math.radians(4)
                ox, oy = tx / 4, ty / 4
                d.polygon([(ox, oy), (ox + math.cos(ang - w) * L, oy + math.sin(ang - w) * L), (ox + math.cos(ang + w) * L, oy + math.sin(ang + w) * L)], fill=(255, 245, 225, 34))
        return lay.filter(ImageFilter.GaussianBlur(10)).resize((W, H), Image.BILINEAR)

    def back(self, t, cam):
        cv = self.far.get(t, self.dur, cam * 0.3, 0, 0.05)
        cv.alpha_composite(self.beams(t))
        hz = np.roll(self.haze, int(t * 7), axis=1)
        m = Image.fromarray((np.clip(hz - 0.5, 0, 1) * 85).astype(np.uint8)).resize((W, H), Image.BILINEAR)
        h = Image.new("RGBA", (W, H), (190, 170, 150, 0)); h.putalpha(m); cv.alpha_composite(h)
        for x, y, ph in self.flash:             # flashes del público
            k = math.sin(t * 3.1 + ph)
            if k > 0.93: paste(cv, soft_dot(6, (255, 250, 240), 1.0), x + cam * 0.4, y, (k - 0.93) / 0.07)
        return cv

    def front(self, cv, t, cam): self.near.draw(cv, t, cam * 1.6)

# 10 ----------------------------------------------------------- terraza nocturna con ciudad desenfocada
class Terraza:
    name = "Terraza nocturna con ciudad desenfocada y baranda de vidrio"
    def __init__(self, dur):
        self.dur = dur
        sky = np.asarray(grad_img(W, H, [(0, (8, 7, 9)), (0.55, (22, 14, 12)), (0.75, (40, 22, 14)), (1, (10, 8, 8))]), np.float32)
        img = Image.fromarray(sky.astype(np.uint8)).convert("RGBA")
        def city(lay, d, s):
            R = random.Random(101)
            for _ in range(700):
                x = R.uniform(0, W / s); y = R.uniform(1180 / s, 1560 / s) + R.gauss(0, 12) / s
                r = R.uniform(1.0, 3.2); c = R.choice([(255, 210, 150), (255, 240, 220), ORANGE, (255, 180, 90), (230, 230, 240)])
                d.ellipse((x - r, y - r, x + r, y + r), fill=c + (R.randint(90, 230),))
        img.alpha_composite(_lowres_layer(city, 2, 2.2))
        self.far = Plate(img, 1.1)
        self.mid = Field(22, 102, (18, 40), [(255, 220, 170), ORANGE, (255, 240, 220)], area=(0, 1100, W, 1600), vel=(5, 0), hard=0.4, op=(0.2, 0.45))
        self.g = Garland(-60, 160, 1140, 120, 170, 13, 103, 12)
        rail = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(rail)
        d.rectangle((0, 1560, W, H), fill=(14, 12, 12, 140))
        d.line((0, 1560, W, 1560), fill=(150, 130, 110, 200), width=5)
        for x in range(60, W, 240): d.line((x, 1560, x, H), fill=(40, 36, 34, 200), width=8)
        self.rail = rail.filter(ImageFilter.GaussianBlur(1.2))
        self.near = Field(6, 104, (90, 140), [(255, 200, 140), ORANGE], vel=(16, -4), op=(0.07, 0.14), sway=30)

    def back(self, t, cam):
        cv = self.far.get(t, self.dur, cam * 0.25, 0, 0.05)
        self.mid.draw(cv, t, cam * 0.5); self.g.draw(cv, t, cam * 0.8)
        paste(cv, self.rail, W / 2 + cam * 0.9, H / 2); return cv

    def front(self, cv, t, cam): self.near.draw(cv, t, cam * 1.6)
