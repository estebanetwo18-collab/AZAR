"""Mini motor 3D low-poly (sin dependencias externas): mallas facetadas, perspectiva, luz principal + relleno
+ luz de contorno, orden por profundidad (painter) y supersampling. Con esto se modela a Keyla en 3D al estilo
de los explicativos low-poly en tendencia (y al perezoso del V10)."""
import math
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw

# ------------------------------------------------------------------ primitivas
@lru_cache(None)
def icosphere(sub=1):
    t = (1 + 5 ** 0.5) / 2
    v = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
    f = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8),
         (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    v = [np.array(p, float) / np.linalg.norm(p) for p in v]
    for _ in range(sub):
        cache = {}; nf = []
        def mid(a, b):
            k = (min(a, b), max(a, b))
            if k not in cache:
                m = (v[a] + v[b]) / 2; v.append(m / np.linalg.norm(m)); cache[k] = len(v) - 1
            return cache[k]
        for a, b, c in f:
            ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
            nf += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
        f = nf
    return np.array(v), np.array(f)

@lru_cache(None)
def box_mesh():
    v = np.array([(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float)
    q = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    f = []
    for a, b, c, d in q: f += [(a, b, c), (a, c, d)]
    return v, np.array(f)

def rot_x(a): c, s = math.cos(a), math.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def rot_y(a): c, s = math.cos(a), math.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rot_z(a): c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])

def align_y(d):
    """Matriz que lleva el eje +y a la dirección d."""
    d = d / (np.linalg.norm(d) + 1e-9); y = np.array([0, 1.0, 0])
    v = np.cross(y, d); c = float(np.dot(y, d))
    if np.linalg.norm(v) < 1e-6: return np.eye(3) if c > 0 else rot_z(math.pi)
    vx = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + vx + vx @ vx * (1 / (1 + c))

class Scene:
    def __init__(self):
        self.parts = []          # (verts Nx3 mundo, faces, color, layer, extra)

    def add(self, mesh, color, scale=(1, 1, 1), R=None, T=(0, 0, 0), layer=0, keep=None, deform=None, shade=1.0, flip=False):
        v, f = mesh
        v = v * np.array(scale, float)
        if deform: v = deform(v.copy())
        if R is not None: v = v @ R.T
        v = v + np.array(T, float)
        if keep is not None: f = f[keep(mesh[0], f)]
        if flip: f = f[:, ::-1]
        self.parts.append((v, f, np.array(color, float), layer, shade))

    def sphere(self, c, r, color, sub=1, R=None, **k):
        rr = r if isinstance(r, (tuple, list)) else (r, r, r)
        self.add(icosphere(sub), color, rr, R, c, **k)

    def limb(self, a, b, r, color, sub=1, **k):
        a, b = np.array(a, float), np.array(b, float); L = np.linalg.norm(b - a)
        self.add(icosphere(sub), color, (r, L / 2 + r * 0.45, r), align_y(b - a), (a + b) / 2, **k)

    def box(self, c, size, color, R=None, **k):
        self.add(box_mesh(), color, size, R, c, **k)

    def transform(self, M, T, layer_from=0):
        out = []
        for (v, f, col, ly, sh) in self.parts[layer_from:]:
            out.append((v @ M.T + T, f, col, ly, sh))
        self.parts[layer_from:] = out

# ------------------------------------------------------------------ render
KEY = np.array([-0.45, 0.65, 0.62]); KEY /= np.linalg.norm(KEY)
FILL = np.array([0.7, 0.1, 0.5]); FILL /= np.linalg.norm(FILL)

class Cam:
    def __init__(self, ox, oy, scale, dist=2600.0):
        self.ox, self.oy, self.s, self.D = ox, oy, scale, dist
    def proj(self, v):
        k = self.D / (self.D - v[..., 2])
        return np.stack([self.ox + v[..., 0] * k * self.s, self.oy - v[..., 1] * k * self.s], -1), k

def render(img, scene, cam, rim=(255, 200, 170), ss=2, decal_fn=None, decal_layer=1):
    """Dibuja la escena sobre img (RGBA). Las capas < decal_layer se dibujan, luego decal_fn(draw, to_px, k),
    luego el resto. Dentro de cada capa, painter por profundidad."""
    polys = {}
    allp = []
    for (v, f, col, ly, sh) in scene.parts:
        p, k = cam.proj(v)
        tri = v[f]                                              # F x 3 x 3
        n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]); n /= (np.linalg.norm(n, axis=1, keepdims=True) + 1e-9)
        pt = p[f]
        area = (pt[:, 1, 0] - pt[:, 0, 0]) * (pt[:, 2, 1] - pt[:, 0, 1]) - (pt[:, 2, 0] - pt[:, 0, 0]) * (pt[:, 1, 1] - pt[:, 0, 1])
        vis = area < 0                                          # cara hacia la cámara (y de pantalla invertida)
        if not vis.any(): continue
        nd = n[vis]
        diff = np.clip(nd @ KEY, 0, 1); fil = np.clip(nd @ FILL, 0, 1)
        rimv = np.clip(1 - np.abs(nd[:, 2]), 0, 1) ** 2.2 * np.clip(nd[:, 1] * 0.5 + 0.6, 0, 1)
        lum = 0.64 + 0.48 * diff + 0.14 * fil
        lum = 1 + (lum - 1) * sh
        c = col[None, :] * lum[:, None] + np.array(rim)[None, :] * rimv[:, None] * 0.38 * sh
        c = np.clip(c, 0, 255).astype(int)
        z = tri[vis][:, :, 2].mean(1)
        for P, C, Z in zip(pt[vis], c, z):
            polys.setdefault(ly, []).append((Z, P, tuple(C)))
            allp.append(P)
    if not allp: return
    allp = np.concatenate(allp)
    x0, y0 = np.floor(allp.min(0)) - 4; x1, y1 = np.ceil(allp.max(0)) + 4
    W, H = img.size
    x0, y0 = max(0, int(x0)), max(0, int(y0)); x1, y1 = min(W, int(x1)), min(H, int(y1))
    if x1 <= x0 or y1 <= y0: return
    lay = Image.new("RGBA", ((x1 - x0) * ss, (y1 - y0) * ss), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    def to_px(xy): return ((xy[0] - x0) * ss, (xy[1] - y0) * ss)
    for ly in sorted(polys):
        if ly >= decal_layer and decal_fn is not None and not getattr(render, "_dec", False):
            decal_fn(d, to_px, ss); render._dec = True
        for Z, P, C in sorted(polys[ly], key=lambda q: q[0]):
            d.polygon([to_px(q) for q in P], fill=C, outline=C)
    if decal_fn is not None and not getattr(render, "_dec", False): decal_fn(d, to_px, ss)
    render._dec = False
    lay = lay.resize((x1 - x0, y1 - y0), Image.LANCZOS)
    img.alpha_composite(lay, (x0, y0))
