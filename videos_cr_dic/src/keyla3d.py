"""Keyla en 3D low-poly (mismo API que char.draw_keyla). Con permiso de Keyla para usar su imagen.
Pelo largo castaño con mechas caramelo, piel bronceada, top negro, pantalón oscuro, tenis claros y aretes dorados.
Unidades: ~1000 u de los pies a la coronilla; y hacia arriba, z hacia la cámara."""
import math
import numpy as np
import r3d
from r3d import Scene, Cam, rot_y, rot_z, rot_x, icosphere

SKIN = (236, 172, 130); HAIR = (128, 82, 48); HAIR_L = (190, 136, 82); HAIR_D = (92, 58, 34)
TOP = (34, 32, 36); PANTS = (44, 46, 56); SHOE = (240, 234, 226); SOLE = (200, 196, 190); GOLD = (240, 196, 84)
EYE = (52, 32, 22); BROW = (74, 46, 28); LIP = (198, 96, 90); MOUTH = (110, 36, 40); TEETH = (252, 248, 242); BLUSH = (240, 130, 110)

HEAD_C = np.array([0, 800.0, 0]); HEAD_R = (106, 122, 102)

def _chin(v):
    y = v[:, 1] / HEAD_R[1]
    m = y < 0.05
    v[m, 0] *= 1 + 0.42 * y[m]
    v[m, 2] *= 1 + 0.15 * y[m]
    return v

def _arm(S, side, sh, a_deg, e_deg, color):
    a = math.radians(a_deg); e = math.radians(e_deg)
    u = np.array([math.sin(a) * side, -math.cos(a), 0.22]); u /= np.linalg.norm(u)
    b = a - e
    f = np.array([math.sin(b) * side, -math.cos(b), 0.22 + 0.6 * math.sin(e / 2)]); f /= np.linalg.norm(f)
    el = sh + u * 150; hd = el + f * 136
    S.limb(sh, el, 20, color, layer=2)
    S.limb(el, hd, 17, color, layer=2)
    return hd, f

def build(P):
    S = Scene()
    plat = getattr(P, "platform", None)
    if plat:                                                     # pedestal low-poly bajo los pies
        S.sphere((0, -24, 20), (270, 24, 240), plat, sub=2, layer=-1)
    couch = getattr(P, "couch", None)
    if couch:                                                    # sillón low-poly (V02)
        cd = tuple(int(c * 0.78) for c in couch); cl = tuple(min(255, int(c * 1.15)) for c in couch)
        S.box((0, 150, 40), (430, 110, 170), couch, layer=-2)
        S.box((0, 270, 70), (400, 26, 150), cl, layer=-2)
        S.box((0, 400, -120), (450, 170, 50), cd, layer=-3)
        for sx in (-1, 1): S.box((sx * 450, 260, 30), (50, 140, 190), cd, layer=-2)
        S.box((-250, 380, -50), (100, 90, 30), (255, 140, 80), R=rot_z(0.25), layer=-2)
        for sx in (-1, 1): S.box((sx * 380, 20, 150), (16, 22, 16), (70, 46, 30), layer=-2)
    dy = -150 if P.sit else 0
    up = np.array([0, dy, 0])
    # ---------------- piernas
    if not P.sit:
        for sx in (-1, 1):
            S.limb((sx * 38, 450, 0), (sx * 36, 250, 4), 33, PANTS)
            S.limb((sx * 36, 250, 4), (sx * 34, 50, 6), 26, PANTS)
            S.sphere((sx * 36, 24, 24), (32, 22, 56), SHOE)
            S.sphere((sx * 36, 9, 24), (34, 10, 58), SOLE)
    else:
        for sx in (-1, 1):
            S.limb((sx * 40, 300, 0), (sx * 42, 300, 230), 36, PANTS)
            S.limb((sx * 42, 300, 230), (sx * 40, 60, 236), 31, PANTS)
            S.sphere((sx * 40, 24, 268), (32, 22, 56), SHOE)
    # ---------------- torso
    S.sphere(np.array((0, 470, 0)) + up, (76, 48, 50), PANTS)
    S.sphere(np.array((0, 528, 2)) + up, (62, 72, 44), SKIN)
    S.sphere(np.array((0, 612, 4)) + up, (98, 66, 58), TOP, sub=1)
    S.limb(np.array((0, 640, -6)) + up, np.array((0, 712, -4)) + up, 23, SKIN)
    for sx in (-1, 1):
        S.limb(np.array((sx * 46, 672, 22)) + up, np.array((sx * 56, 630, 40)) + up, 4, TOP, layer=1)
    # ---------------- pelo largo de atrás
    S.sphere(np.array((0, 600, -70)) + up, (122, 236, 46), HAIR_D, keep=lambda v, f: v[f].mean(1)[:, 2] < 0.0, flip=True)
    # ---------------- cabeza (grupo con inclinación)
    i0 = len(S.parts)
    hc = HEAD_C + up
    S.sphere(hc + (0, 14, -26), (HEAD_R[0] * 1.13, HEAD_R[1] * 1.12, HEAD_R[2] * 1.05), HAIR_D, sub=2,
             keep=lambda v, f: v[f].mean(1)[:, 2] < 0.0, flip=True)
    S.add(icosphere(2), SKIN, HEAD_R, None, hc, deform=_chin)
    S.sphere(hc + (0, -24, 110), (13, 18, 14), SKIN)                       # nariz
    for sx in (-1, 1):
        S.sphere(hc + (sx * 102, -10, -6), (14, 22, 11), SKIN)              # orejas
        S.sphere(hc + (sx * 108, -46, 0), (8, 8, 8), GOLD, layer=1)         # aretes
    # flequillo de lado (casquete con raya al costado)
    def keep_bangs(v, f):
        c = v[f].mean(1)
        return (c[:, 1] > 0.46 - 0.3 * c[:, 0]) | ((np.abs(c[:, 0]) > 0.76) & (c[:, 1] > -0.3)) | (c[:, 2] < 0.2)
    S.add(icosphere(2), HAIR, (HEAD_R[0] * 1.09, HEAD_R[1] * 1.08, HEAD_R[2] * 1.1), None, hc + (0, 8, 0), layer=1, keep=keep_bangs)
    for sx in (-1, 1):
        S.limb(hc + (sx * 102, 10, 26), hc + (sx * 116, -230, 40), 28, HAIR if sx < 0 else HAIR_L, layer=1)
        S.limb(hc + (sx * 116, -230, 40), hc + (sx * 102, -320, 28), 21, HAIR if sx < 0 else HAIR_L, layer=1)
    Rh = rot_z(math.radians(-P.tilt)) @ rot_y(math.radians(P.look * 12))
    piv = np.array((0, 690, 0)) + up
    S.transform(Rh, piv - Rh @ piv, i0)
    # ---------------- brazos y manos
    hands = []
    for side, (a, e), kind in ((-1, P.arm_l, P.hand_l), (1, P.arm_r, P.hand_r)):
        sh = np.array((side * 106, 610, 2)) + up
        S.sphere(sh, (24, 24, 24), SKIN, layer=2)
        hd, f = _arm(S, side, sh, a, e, SKIN)
        S.sphere(hd, (18, 21, 16), SKIN, layer=2)
        if kind == "point": S.limb(hd, hd + f * 42, 9, SKIN, layer=2)
        elif kind == "thumb": S.limb(hd, hd + np.array((0, 42, 6)), 10, SKIN, layer=2)
        elif kind == "phone":
            pc = hd + np.array((0, 46, 26))
            R = rot_x(math.radians(-12))
            S.box(pc, (40, 76, 6), (20, 20, 24), R=R, layer=3)
            S.box(pc + R @ np.array((0, 0, 7)), (34, 68, 1.5), (255, 150, 90), R=R, layer=3)
            S.sphere(hd + np.array((0, 6, 30)), (20, 22, 18), SKIN, layer=3)
    return S, Rh, piv

def draw_keyla(img, ox, oy, scale, P, phone_screen=None):
    S, Rh, piv = build(P)
    yaw = math.radians(getattr(P, "yaw", 14))
    Ry = rot_x(math.radians(getattr(P, "pitch", 9))) @ rot_y(yaw)
    S.transform(Ry, np.array((0, P.bounce, 0)))
    cam = Cam(ox, oy, scale)

    def head_pt(p):
        p = np.array(p, float) + np.array((0, -150 if P.sit else 0, 0))
        p = Rh @ (p - piv) + piv
        return Ry @ p + np.array((0, P.bounce, 0))

    def decals(d, to_px, ss):
        hc = HEAD_C
        sq = math.cos(yaw + math.radians(P.look * 12))
        def pt(p):
            xy, k = cam.proj(head_pt(p)); return to_px(xy), k * scale * ss
        open_ = 1 - P.blink
        # rubor
        for sx in (-1, 1):
            (x, y), u = pt(hc + (sx * 58, -34, 86))
            d.ellipse((x - 22 * u * sq, y - 12 * u, x + 22 * u * sq, y + 12 * u), fill=BLUSH)
        for sx in (-1, 1):
            (x, y), u = pt(hc + (sx * 40, 6, 96))
            rx, ry = 22 * u * sq, 19 * u
            if open_ > 0.15:
                d.ellipse((x - rx, y - ry * open_, x + rx, y + ry * open_), fill=(252, 250, 246))
                ir = 14 * u; ix = x + P.look * 5 * u
                d.ellipse((ix - ir * sq, y - ir * min(1, open_ * 1.2) + 2 * u, ix + ir * sq, y + ir * min(1, open_ * 1.2) + 2 * u), fill=EYE)
                d.ellipse((ix - 5 * u * sq - 4 * u, y - 7 * u, ix + 1 * u, y - 2 * u), fill=(255, 255, 255))
            lw = max(1, int(5 * u))
            io, oo = x - sx * rx, x + sx * rx
            d.line([(io, y - ry * 0.45 * open_), (x, y - (ry + 2 * u) * open_), (oo, y - ry * 0.55 * open_), (oo + sx * 10 * u * sq, y - ry * 0.95)],
                   fill=(30, 20, 16), width=lw, joint="curve")
            by = y - 44 * u - P.brow * 8 * u
            d.line([(x - sx * 20 * u * sq, by + 3 * u), (x + sx * 4 * u * sq, by - 5 * u), (x + sx * 26 * u * sq, by + 4 * u)], fill=BROW, width=max(1, int(6 * u)), joint="curve")
        (x, y), u = pt(hc + (0, -70, 100))
        m = max(0.0, min(1.0, P.mouth))
        if m < 0.08:
            w = (26 + 6 * P.smile) * u * sq
            d.line([(x - w, y - 4 * u), (x, y + 5 * u * P.smile), (x + w, y - 4 * u)], fill=LIP, width=max(1, int(6 * u)), joint="curve")
        else:
            w = (24 + 6 * P.smile - 4 * m) * u * sq; h = (6 + 26 * m) * u
            d.chord((x - w, y - 8 * u - h * 0.2, x + w, y + h), 0, 180, fill=MOUTH, outline=LIP, width=max(1, int(3 * u)))
            d.rectangle((x - w * 0.7, y - 6 * u + h * 0.25, x + w * 0.7, y - 6 * u + h * 0.25 + min(h * 0.3, 8 * u)), fill=TEETH)
    r3d.render(img, S, cam, decal_fn=decals, decal_layer=1)
