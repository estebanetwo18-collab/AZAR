"""Perezoso 3D low-poly (cameo del V10), colgado de una rama."""
import math
import numpy as np
import r3d

FUR = (150, 120, 92); FUR_D = (112, 86, 64); FACE = (236, 214, 180); MASK = (70, 50, 36); WHITE = (255, 255, 255)

def draw_sloth(cv, x, y, s, t, thumb=False, phone=False, mouth=0.0):
    """x, y = punto de la rama en pantalla; s = px por unidad."""
    S = r3d.Scene(); sw = math.radians(6 * math.sin(t * 0.9))
    for sx in (-1, 1):
        S.limb((sx * 56, -10, 0), (sx * 84, -200, 10), 30, FUR_D)
    S.sphere((0, -330, 0), (130, 170, 100), FUR)
    S.sphere((0, -350, 60), (80, 110, 50), (176, 146, 112))
    S.sphere((0, -180, 20), (110, 96, 92), FUR, sub=2)
    S.sphere((0, -190, 76), (84, 64, 40), FACE, sub=2, layer=1)
    S.sphere((0, -196, 120), (16, 11, 10), (40, 30, 24), layer=2)
    if phone:
        S.limb((90, -300, 40), (70, -360, 110), 26, FUR_D, layer=2)
        S.box((70, -330, 140), (34, 60, 5), (20, 20, 24), R=r3d.rot_x(-0.2), layer=3)
        S.box((70, -330, 146), (28, 54, 1.5), (255, 150, 90), R=r3d.rot_x(-0.2), layer=3)
    if thumb:
        S.limb((110, -330, 40), (130, -250, 80), 26, FUR_D, layer=2)
        S.limb((130, -250, 80), (130, -210, 84), 11, FUR_D, layer=2)
    R = r3d.rot_x(math.radians(8)) @ r3d.rot_y(math.radians(-12)) @ r3d.rot_z(sw)
    S.transform(R, np.zeros(3))
    # rama (sin balanceo), encima de las manos
    B = r3d.Scene()
    B.limb((-900, 0, -10), (900, 0, -10), 26, (110, 76, 46))
    for lx in (-420, 260, 560): B.sphere((lx, 30, 0), (60, 18, 34), (76, 156, 92), R=r3d.rot_z(0.5))
    for sx in (-1, 1):
        for k in range(3): B.limb((sx * (44 + k * 14), 12, 22), (sx * (46 + k * 14), -22, 24), 6, (60, 50, 40))
    cam = r3d.Cam(x, y, s)
    def dec(d, to_px, ss):
        def pt(p):
            xy, k = cam.proj(R @ np.array(p, float)); return to_px(xy), k * s * ss
        for sx in (-1, 1):
            (ex, ey), u = pt((sx * 40, -184, 108))
            d.polygon([(ex - sx * 22 * u, ey - 16 * u), (ex + sx * 30 * u, ey - 4 * u), (ex + sx * 34 * u, ey + 26 * u), (ex - sx * 18 * u, ey + 16 * u)], fill=MASK)
            r = 13 * u
            if (t % 4.0) < 0.15: d.line((ex - r, ey, ex + r, ey), fill=(20, 16, 14), width=max(1, int(4 * u)))
            else:
                d.ellipse((ex - r, ey - r, ex + r, ey + r), fill=(20, 16, 14)); d.ellipse((ex - r * 0.2, ey - r * 0.7, ex + r * 0.4, ey - r * 0.1), fill=WHITE)
        (mx, my), u = pt((0, -226, 104))
        if mouth > 0.1: d.ellipse((mx - 14 * u, my - 4 * u, mx + 14 * u, my + (6 + 10 * mouth) * u), fill=(110, 40, 40))
        else: d.arc((mx - 22 * u, my - 14 * u, mx + 22 * u, my + 8 * u), 20, 160, fill=(40, 30, 24), width=max(1, int(4 * u)))
    r3d.render(cv, S, cam, decal_fn=dec, decal_layer=2)
    r3d.render(cv, B, cam)
