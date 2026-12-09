"""Keyla animada: personaje ilustrado low-poly hecho por código (con permiso de Keyla para usar su imagen).

Rasgos tomados de su material: pelo largo ondulado castaño claro con reflejos caramelo, piel bronceada,
cejas marcadas, delineado, aretes dorados, top negro y pantalón oscuro. Proporciones tipo "chibi" (cabeza
grande) como el estilo 3D low-poly de la referencia. Boca sincronizada con la voz, parpadeo y gestos.

Unidades: el personaje mide ~1000 u de los pies a la coronilla; origen en los pies, y hacia arriba negativa.
"""
import math
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SKIN = (226, 160, 118); SKIN_D = (196, 128, 92)
HAIR = (122, 78, 46); HAIR_L = (188, 132, 80); HAIR_D = (78, 48, 30)
TOP = (24, 22, 24); PANTS = (34, 34, 40); SHOE = (236, 226, 214)
LIP = (196, 92, 86); MOUTH = (96, 30, 34); TEETH = (250, 246, 240)
EYE = (52, 32, 22); BROW = (70, 44, 28); GOLDC = (238, 192, 80); BLUSH = (238, 130, 110)
LIGHT = (-0.55, -0.83)            # luz desde arriba a la izquierda

def _shade(c, k):
    return tuple(int(max(0, min(255, v * k))) for v in c)

def facet(d, pts, base, center=None, amt=0.22):
    """Polígono low-poly: abanico de triángulos desde un punto desplazado hacia la luz; cada triángulo
    se aclara u oscurece según su orientación respecto de la luz (aspecto facetado)."""
    pts = [tuple(p) for p in pts]
    if center is None:
        cx = sum(p[0] for p in pts) / len(pts); cy = sum(p[1] for p in pts) / len(pts)
    else: cx, cy = center
    d.polygon(pts, fill=base)
    n = len(pts)
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        mx, my = (a[0] + b[0]) / 2 - cx, (a[1] + b[1]) / 2 - cy
        L = math.hypot(mx, my) + 1e-6
        k = 1 + amt * (-(mx * LIGHT[0] + my * LIGHT[1]) / L) * -1
        k = 1 + amt * ((mx * LIGHT[0] + my * LIGHT[1]) / L) * -1
        k += 0.04 * ((i * 7919) % 5 - 2) / 2                      # variación leve entre facetas
        d.polygon([(cx, cy), a, b], fill=_shade(base, k))

def ellipse_pts(cx, cy, rx, ry, n=14, rot=0.0, squash_bottom=1.0):
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n + rot
        y = math.sin(a) * ry
        if y > 0: y *= squash_bottom
        pts.append((cx + math.cos(a) * rx, cy + y))
    return pts

class Pose:
    """Estado del personaje en un fotograma."""
    def __init__(self, **k):
        self.mouth = 0.0          # 0 cerrada .. 1 bien abierta
        self.smile = 1.0          # sonrisa en reposo
        self.blink = 0.0          # 0 abiertos .. 1 cerrados
        self.brow = 0.0           # -1 enojada .. 1 sorprendida
        self.tilt = 0.0           # inclinación de cabeza (grados)
        self.look = 0.0           # mirada -1 izq .. 1 der
        self.arm_l = (12, 8)      # (hombro, codo) en grados; 0 = hacia abajo, + = hacia afuera/arriba
        self.arm_r = (12, 8)
        self.hand_l = "open"; self.hand_r = "open"     # open | point | phone | thumb
        self.sit = False
        self.lean = 0.0           # inclinación del torso (grados)
        self.bounce = 0.0         # rebote vertical (u)
        self.eyes = 1.0           # tamaño de ojos (sorpresa cómica)
        self.squash = 1.0         # estirar (>1) / aplastar (<1) todo el cuerpo
        self.__dict__.update(k)

def _limb(d, x0, y0, ang_sh, ang_el, l1, l2, w1, w2, color, sleeve=None):
    """Brazo de dos segmentos. Ángulos en grados medidos desde la vertical hacia abajo (sentido horario)."""
    a1 = math.radians(ang_sh); x1, y1 = x0 + math.sin(a1) * l1, y0 + math.cos(a1) * l1
    a2 = math.radians(ang_sh + ang_el); x2, y2 = x1 + math.sin(a2) * l2, y1 + math.cos(a2) * l2
    def seg(xa, ya, xb, yb, wa, wb, c):
        ang = math.atan2(yb - ya, xb - xa) + math.pi / 2
        ox, oy = math.cos(ang), math.sin(ang)
        pts = [(xa + ox * wa, ya + oy * wa), (xb + ox * wb, yb + oy * wb), (xb - ox * wb, yb - oy * wb), (xa - ox * wa, ya - oy * wa)]
        facet(d, pts, c, amt=0.16)
        d.ellipse((xb - wb, yb - wb, xb + wb, yb + wb), fill=_shade(c, 0.97))
    seg(x0, y0, x1, y1, w1, (w1 + w2) / 2, color)
    seg(x1, y1, x2, y2, (w1 + w2) / 2, w2, color)
    return (x2, y2, ang_sh + ang_el)

def _hand(d, x, y, ang, kind, side, s=1.0):
    r = 24 * s
    facet(d, ellipse_pts(x, y, r, r * 1.08, 9), SKIN, amt=0.14)
    a = math.radians(ang)
    if kind == "point":                                   # índice extendido
        fx, fy = x + math.sin(a) * 52 * s, y + math.cos(a) * 52 * s
        d.line((x, y, fx, fy), fill=SKIN, width=int(16 * s)); d.ellipse((fx - 8 * s, fy - 8 * s, fx + 8 * s, fy + 8 * s), fill=SKIN)
    elif kind == "thumb":
        d.line((x, y, x, y - 46 * s), fill=SKIN, width=int(16 * s)); d.ellipse((x - 8 * s, y - 54 * s, x + 8 * s, y - 38 * s), fill=SKIN)

def draw_keyla(img, ox, oy, scale, P, phone_screen=None):
    """Dibuja a Keyla sobre img (RGBA) con los pies en (ox, oy) y la escala dada (px por unidad).
    Supersampling x2 para bordes suaves."""
    SS = 2; s = scale * SS
    bw, bh = int(900 * s), int(1150 * s)
    lay = Image.new("RGBA", (bw, bh), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    drop = 150 if P.sit else 0
    X0, Y0 = bw / 2, bh - 40 * s - P.bounce * s + drop * s
    def T(x, y): return (X0 + x * s, Y0 + y * s)
    def TP(pts): return [T(x, y) for x, y in pts]
    lean = math.radians(P.lean)
    def L(x, y):                                          # inclinación del torso alrededor de la cadera
        yy = y + 430; return (x * math.cos(lean) - yy * math.sin(lean), -430 + x * math.sin(lean) + yy * math.cos(lean))

    # ---------- pelo de atrás (largo, ondulado)
    hx, hy = L(0, -790)
    back = [(hx - 175, hy - 70), (hx - 160, hy - 150), (hx - 100, hy - 205), (hx, hy - 220), (hx + 100, hy - 205), (hx + 160, hy - 150),
            (hx + 178, hy - 60), (hx + 192, hy + 60), (hx + 182, hy + 170), (hx + 200, hy + 260), (hx + 170, hy + 330),
            (hx + 110, hy + 300), (hx - 110, hy + 300), (hx - 170, hy + 330), (hx - 200, hy + 255), (hx - 182, hy + 165), (hx - 192, hy + 55)]
    facet(d, TP(back), HAIR_D, T(hx - 40, hy), amt=0.25)

    # ---------- piernas
    if not P.sit:
        for sx in (-1, 1):
            facet(d, TP([(sx * 18, -440), (sx * 92, -440), (sx * 78, -40), (sx * 30, -40)]), PANTS, amt=0.12)
            facet(d, TP([(sx * 24, -50), (sx * 86, -50), (sx * 96, -8), (sx * 16, -8)]), SHOE, amt=0.1)
    else:                                                 # sentada: muslo en escorzo, canilla y zapato (todo baja 150 u)
        for sx in (-1, 1):
            facet(d, TP([(sx * 8, -440), (sx * 104, -440), (sx * 108, -372), (sx * 12, -372)]), _shade(PANTS, 1.15), amt=0.12)
            facet(d, TP([(sx * 20, -380), (sx * 98, -380), (sx * 86, -176), (sx * 34, -176)]), PANTS, amt=0.12)
            facet(d, TP([(sx * 26, -184), (sx * 92, -184), (sx * 100, -150), (sx * 18, -150)]), SHOE, amt=0.1)
    # ---------- torso: abdomen + top negro
    facet(d, TP([L(-84, -500), L(84, -500), L(92, -428), L(-92, -428)]), SKIN, amt=0.12)
    facet(d, TP([L(-96, -440), L(96, -440), L(100, -400), L(-100, -400)]), PANTS, amt=0.1)       # pretina
    facet(d, TP([L(-128, -600), L(-60, -622), L(60, -622), L(128, -600), L(100, -495), L(-100, -495)]), TOP, amt=0.2)
    # cuello y escote
    facet(d, TP([L(-34, -668), L(34, -668), L(40, -612), L(-40, -612)]), SKIN_D, amt=0.1)
    d.polygon(TP([L(-56, -622), L(56, -622), L(0, -590)]), fill=SKIN)
    for sx in (-1, 1): d.line(TP([L(sx * 58, -622), L(sx * 70, -660)]), fill=TOP, width=max(1, int(7 * s)))   # tiritas

    # ---------- brazos (detrás de las manos que sostienen el cel)
    shL = L(-122, -592); shR = L(122, -592)
    # ángulo de hombro + = hacia afuera; codo + = antebrazo hacia el centro/arriba
    endL = _limb(d, *T(*shL), -P.arm_l[0] - P.lean, P.arm_l[1], 150 * s, 140 * s, 22 * s, 18 * s, SKIN)
    endR = _limb(d, *T(*shR), P.arm_r[0] - P.lean, -P.arm_r[1], 150 * s, 140 * s, 22 * s, 18 * s, SKIN)
    for sh in (shL, shR):
        x, y = T(*sh); d.ellipse((x - 26 * s, y - 24 * s, x + 26 * s, y + 24 * s), fill=SKIN)

    # ---------- cabeza
    tilt = math.radians(P.tilt)
    def H(x, y):
        x2 = x * math.cos(tilt) - y * math.sin(tilt); y2 = x * math.sin(tilt) + y * math.cos(tilt)
        return T(hx + x2, hy + y2)
    def HP(pts): return [H(x, y) for x, y in pts]
    face = [(-128, -40), (-122, -110), (-80, -158), (0, -172), (80, -158), (122, -110), (128, -40), (112, 40), (70, 98), (0, 128), (-70, 98), (-112, 40)]
    facet(d, HP(face), SKIN, H(-30, -40), amt=0.16)
    for sx in (-1, 1):                                    # orejas + aretes
        ex = sx * 132
        facet(d, HP([(ex, -40), (ex + sx * 20, -50), (ex + sx * 24, 10), (ex, 18)]), SKIN_D, amt=0.1)
        x, y = H(ex + sx * 10, 30); r = 11 * s
        d.ellipse((x - r, y - r, x + r, y + r), outline=GOLDC, width=max(1, int(5 * s)))
    # rubor
    for sx in (-1, 1):
        x, y = H(sx * 70, 30); r = 24 * s
        blush = Image.new("RGBA", lay.size, (0, 0, 0, 0)); ImageDraw.Draw(blush).ellipse((x - r * 1.3, y - r * 0.8, x + r * 1.3, y + r * 0.8), fill=BLUSH + (70,))
        lay.alpha_composite(blush)
    d = ImageDraw.Draw(lay)
    # ojos
    open_ = 1 - P.blink
    for sx in (-1, 1):
        ex, ey = sx * 52 + P.look * 6, -20
        if open_ > 0.12:
            E = P.eyes; d.ellipse(TP_rect(H, ex, ey, 30 * E, 24 * E * open_), fill=(252, 250, 246))
            ir = 19 * (1 + (E - 1) * 0.3); d.ellipse(TP_rect(H, ex + P.look * 5, ey + 2, ir, ir * min(1, open_ * 1.2)), fill=EYE)
            d.ellipse(TP_rect(H, ex + P.look * 5 - 7, ey - 6, 6, 6 * open_), fill=(255, 255, 255))
        # delineado superior con "colita" hacia afuera
        io, oo = ex - sx * 32, ex + sx * 32
        d.line([H(io, ey - 2), H(ex - sx * 8, ey - 24 * open_ - 2), H(ex + sx * 18, ey - 22 * open_ - 2), H(oo, ey - 6), H(oo + sx * 14, ey - 16)],
               fill=(30, 20, 16), width=max(1, int(7 * s)), joint="curve")
        # cejas (arco, más alto hacia afuera)
        by = -70 - P.brow * 14
        d.line([H(ex - sx * 34, by + 8), H(ex + sx * 4, by - 6), H(ex + sx * 36, by + 2)], fill=BROW, width=max(1, int(11 * s)), joint="curve")
    # nariz
    d.line([H(4, 10), H(-6, 44), H(8, 50)], fill=SKIN_D, width=max(1, int(5 * s)), joint="curve")
    # boca
    m = max(0.0, min(1.0, P.mouth)); mx, my = 0, 86
    if m < 0.08:
        w = 34 + 8 * P.smile
        d.line([H(mx - w, my - 6 * P.smile), H(mx, my + 6 * P.smile), H(mx + w, my - 6 * P.smile)], fill=LIP, width=max(1, int(9 * s)), joint="curve")
    else:
        w = 30 + 10 * P.smile - 6 * m; h = 8 + 34 * m
        pts = [(mx - w, my - 4), (mx - w * 0.5, my - 8), (mx + w * 0.5, my - 8), (mx + w, my - 4), (mx + w * 0.6, my + h * 0.7), (mx, my + h), (mx - w * 0.6, my + h * 0.7)]
        d.polygon(HP(pts), fill=MOUTH, outline=LIP)
        d.polygon(HP([(mx - w * 0.8, my - 5), (mx + w * 0.8, my - 5), (mx + w * 0.6, my + min(h * 0.32, 10)), (mx - w * 0.6, my + min(h * 0.32, 10))]), fill=TEETH)
        d.line(HP([(mx - w, my - 4), (mx - w * 0.5, my - 9), (mx + w * 0.5, my - 9), (mx + w, my - 4)]), fill=LIP, width=max(1, int(6 * s)))
    # ---------- pelo de adelante: flequillo de lado + mechones sobre los hombros
    bangs = [(-150, -20), (-148, -110), (-110, -175), (-30, -205), (60, -200), (130, -160), (156, -80), (150, 10),
             (126, -70), (90, -120), (30, -140), (-40, -112), (-96, -70), (-128, 0)]
    facet(d, HP(bangs), HAIR, H(-60, -150), amt=0.28)
    for sx in (-1, 1):
        strand = [(sx * 128, -60), (sx * 168, -20), (sx * 176, 80), (sx * 160, 170), (sx * 176, 250), (sx * 150, 320), (sx * 122, 280),
                  (sx * 132, 190), (sx * 118, 100), (sx * 126, 20)]
        facet(d, HP(strand), HAIR if sx < 0 else HAIR_L, amt=0.26)
    # mecha caramelo (una faceta más clara sobre el flequillo)
    facet(d, HP([(-20, -200), (60, -196), (120, -150), (96, -128), (40, -150), (-30, -170)]), HAIR_L, amt=0.2)
    # ---------- manos (al frente)
    for (x, y, ang), kind, side in ((endL, P.hand_l, -1), (endR, P.hand_r, 1)):
        if kind == "phone":
            pw, ph = 70 * s, 132 * s
            d.rounded_rectangle((x - pw / 2, y - ph * 0.75, x + pw / 2, y + ph * 0.25), 12 * s, fill=(18, 18, 22))
            d.rounded_rectangle((x - pw / 2 + 6 * s, y - ph * 0.75 + 6 * s, x + pw / 2 - 6 * s, y + ph * 0.25 - 6 * s), 9 * s, fill=(255, 150, 90))
            _hand(d, x, y + 6 * s, ang, "open", side, s)
        else:
            _hand(d, x, y, ang, kind, side, s)

    sy = P.squash; sxx = 1 / math.sqrt(sy)
    out = lay.resize((max(1, int(bw / SS * sxx)), max(1, int(bh / SS * sy))), Image.LANCZOS)
    img.alpha_composite(out, (int(ox - out.width / 2), int(oy - out.height + 40 * scale * sy)))

def TP_rect(H, x, y, rx, ry):
    a = H(x - rx, y - ry); b = H(x + rx, y + ry)
    return (min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1]))

# ------------------------------------------------------------------ animación automática
def auto_pose(t, mouth=0.0, base=None, seed=0):
    """Parpadeo cada ~3 s, respiración, leve balanceo de cabeza mientras habla."""
    P = Pose(**(base or {}))
    ph = (t + seed * 0.7) % 3.3
    P.blink = max(0.0, 1 - abs(ph - 0.12) / 0.07) if ph < 0.2 else 0.0
    P.mouth = mouth
    P.bounce = 4 * math.sin(t * 2.2)
    P.tilt = (base or {}).get("tilt", 0) + 2.5 * math.sin(t * 1.3 + seed) + 3 * mouth * math.sin(t * 7)
    P.brow = (base or {}).get("brow", 0) + 0.3 * mouth
    P.yaw = (base or {}).get("yaw", 10) + 5 * math.sin(t * 0.7 + seed)      # leve giro 3/4 para que se lea el volumen
    return P
