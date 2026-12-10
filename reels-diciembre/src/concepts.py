"""Los 10 conceptos de diciembre, 2 variantes de hook (A/B) cada uno.

v3 (2026-12-08): titulares en Montserrat Black Italic (como el reel de referencia de Keyla), sin "18+" ni
"Aplican T&C" en pantalla (pedido del cliente), música y efectos originales sintetizados (src/audio.py) y una
mezcla distinta de elementos por concepto: gift card, etiqueta neón, estelas de luz, confeti, vidrio, objetos flotando.

Estructura común: 0-1.5 s hook (Keyla desde el primer frame) · 1.5-5 s oferta · CTA desde ~4.5 s
· último tramo: CTA + código (>= 3 s). Sin pie legal en pantalla (pedido del cliente); se configura en config.json → LEGAL.
"""
import math
from PIL import Image, ImageDraw, ImageFilter
from reel import *
import bgs, props

M = money

class Base:
    ID = SLUG = ""; DUR = 9.0; COVER_T = 4.0; VARIANTS = {}; BG = None; TRANS = ""
    MUSIC = "pop"; ELEMENTS = ""
    def sfx(self): return []                     # eventos de sonido sincronizados con la animación
    def __init__(self, v):
        self.v = v; self.hook = self.VARIANTS[v]["hook"]; self.copy = []
        self.post = Post(seed=int(self.ID) * 10 + (v == "B"))
        self.bg = self.BG(self.DUR)
        self.setup()

    # -- helpers de copy (todo lo que se escribe queda registrado para la revisión de cumplimiento)
    def L(self, s, kind="h", size=110, count=None, maxw=860):
        self.copy.append(count[2](CFG["BONO_MAX"]) if count else s)
        return Line(s, kind, size, count, maxw)
    def amt(self, t0, size=150, dur=1.0, fmt=M, kind="amt"):
        return self.L(fmt(0), kind, size, count=(t0, dur, fmt))
    def note(self, *s): self.copy.extend(s)

    def cam(self, t): return 16 * math.sin(t * 0.42) + 6 * math.sin(t * 1.1 + 1)
    def fx(self, t): return {}
    def frame(self, t):
        c = self.cam(t)
        cv = self.bg.back(t, c)
        self.scene(cv, t, c)
        self.bg.front(cv, t, c)
        self.ui(cv, t)
        return self.post.apply(cv, t, **self.fx(t))
    def setup(self): pass
    def scene(self, cv, t, c): pass
    def ui(self, cv, t): pass

def face_place(k, face_rel, fx, fy, s):
    """Posición (x centro, y inferior) para que la cara quede en (fx, fy) con escala s."""
    w0, h0 = k.img.size
    return fx - (face_rel[0] - w0 / 2) * s, fy + (h0 - face_rel[1]) * s

# caras relativas a la caja del recorte (escala 1)
FACE = {"P1": (560, 250), "P2": (440, 88), "P3": (315, 84)}
FILES = {"P1": "P1_microfono.png", "P2": "P2_casino_lentes.png", "P3": "P3_selva_senalando.png"}

def scrim(cv, side="l", op=0.55, width=760):
    """Oscurecido suave detrás de la columna de texto (legibilidad)."""
    g = np.linspace(1, 0, width) ** 1.4 if side == "l" else np.linspace(0, 1, width) ** 1.4
    m = Image.fromarray((np.tile(g[None, :], (H, 1)) * 255 * op).astype(np.uint8))
    lay = Image.new("RGBA", (width, H), (8, 6, 5, 0)); lay.putalpha(m)
    cv.alpha_composite(lay, (0 if side == "l" else W - width, 0))

# ======================================================================= 01 REGALO
class C01(Base):
    ID, SLUG, DUR, COVER_T = "01", "regalo", 9.0, 3.6
    BG = bgs.BokehNavidad; TRANS = "light leak al abrir la caja + la gift card sale volando de la caja"
    MUSIC = "pop"; ELEMENTS = "caja de regalo, gift card con conteo, confeti"
    VARIANTS = {"A": dict(file="01A_regalo_hook-abriste", hook=("¿YA ABRISTE", "TU REGALO, MAE?")),
                "B": dict(file="01B_regalo_hook-sorpresa", hook=("MAE, ESTA CAJA", "ES PARA VOS"))}
    def setup(self):
        self.k = Keyla(FILES["P1"], 1.1, tint=(255, 190, 140), rim=(255, 160, 80), rim_side="r", rim_amt=0.5)
        self.h = Block([self.L(self.hook[0], "h", 104), self.L(self.hook[1], "band", 92)], LX, 300, t_in=-0.3, t_out=1.45, gap=6)
        self.o = Block([self.L("TU PACK DE", "h", 104), self.L("BIENVENIDA", "band", 96)], LX, 300, t_in=1.75, gap=6)
        self.note("HASTA", M(CFG["BONO_MAX"]), "PACK DE BIENVENIDA", "EN TUS PRIMEROS DEPÓSITOS", f"CÓDIGO  {CFG['CODIGO']}")
        self.y_end = 975
        self.note(CFG["CTA"], f"CÓDIGO: {CFG['CODIGO']}", CFG["LEGAL"])
        self.sp = Field(10, 5, (8, 16), [GOLD, (255, 236, 200)], area=(600, 640, 1000, 960), vel=(0, -30), core=1.0, op=(0.5, 1.0), twinkle=3)
        self.conf = Confetti(1.36, 70, 11, x=(420, 1080), y0=(500, 800), spread=1.6)

    def sfx(self):
        return [(0.0, "whoosh", 0.6), (0.85, "riser", 0.6), (1.32, "pop", 1.0), (1.34, "sparkle", 0.8), (1.5, "whoosh", 0.7),
                (1.75, "swish", 0.6), (2.0, "roll", 1.0), (4.8, "whoosh", 0.6), (4.95, "pop", 0.6, 0.0)]

    def fx(self, t):
        return dict(leak=0.75 * math.sin(math.pi * prog(t, 1.3, 2.3)), leak_xy=(800, 760))

    def scene(self, cv, t, c):
        down = 175 * IO(prog(t, 4.45, 4.95))
        self.k.draw(cv, t, self.k.img.width / 2 * 1.0 - 30, H + 12 + down, t_in=-0.35, frm="left")
        bx, by = 800, 860
        if t < 2.5:
            a = EXPO(prog(t, -0.25, 0.25)); out = IO(prog(t, 1.95, 2.4))
            rot = math.sin(t * 5.2) * 2.2 + math.sin(t * 31) * 2.5 * prog(t, 0.8, 1.3) * (t < 1.32)
            s = (0.92 + 0.08 * a) * (1 - 0.35 * out)
            paste(cv, props.gift_body(), bx + c * 0.9, by + 40, a * (1 - out), s, rot=rot)
            lp = EXPO(prog(t, 1.32, 1.9))
            paste(cv, props.gift_lid(), bx + c * 0.9 + lp * 140, by - 120 - lp * 460, a * (1 - prog(t, 1.6, 2.1)), s, rot=rot - lp * 32)
        if 1.3 < t < 3.0: self.sp.draw(cv, t - 1.3, c, 0, math.sin(math.pi * prog(t, 1.3, 3.0)))
        self.conf.draw(cv, t, c * 0.6)

    def ui(self, cv, t):
        self.h.draw(cv, t); self.o.draw(cv, t)
        v = props.voucher(t, 1.45, 2.0, 1.0)
        if v is not None:                     # sale de la caja (abajo a la derecha) y se acomoda en el centro
            p = EXPO(prog(t, 1.45, 2.05))
            x = 800 + (540 - 800) * p; y = 860 + (760 - 860) * p
            paste(cv, v, x, y, min(1, p * 2), 0.35 + 0.65 * p, rot=(1 - p) * 14 + math.sin(t * 1.3) * 1.2, text=p > 0.98)
        end_card(cv, t, 4.8, LX, self.y_end)

# ======================================================================= 02 EXTRA (selva)
class C02(Base):
    ID, SLUG, DUR, COVER_T = "02", "extra", 9.0, 3.4
    BG = bgs.SelvaNoche; TRANS = "barrido diagonal naranja + estelas de luz"
    MUSIC = "dembow"; ELEMENTS = "titular neón, estelas de luz, etiqueta de precio neón"
    VARIANTS = {"A": dict(file="02A_extra_hook-diciembre", hook=("DICIEMBRE VIENE", "CON EXTRA")),
                "B": dict(file="02B_extra_hook-unextra", hook=("¡UN EXTRA PARA", "DICIEMBRE, MAE!"))}
    def setup(self):
        self.k = Keyla(FILES["P3"], 1.0, tint=(240, 215, 165), tint_amt=0.12, rim=(255, 200, 120), rim_side="l", bright=0.92)
        self.h = Block([self.L(self.hook[0], "h", 96), self.L(self.hook[1], "band", 92)], LX, 300, t_in=-0.3, t_out=1.4, gap=6)
        self.o = Block([self.L("¡UN EXTRA", "neon", 112), self.L("PACK DE BIENVENIDA", "band", 56, maxw=560)], LX, 300, t_in=1.68, gap=10)
        self.note("HASTA", M(CFG["BONO_MAX"]), "EN TUS PRIMEROS DEPÓSITOS")
        self.trails = LightTrails([((-120, 1500), (300, 700), (700, 560), (1200, 860)), ((1200, 420), (820, 980), (380, 1160), (-120, 900))], 1.45, seed=2)
        self.y_end = 960
        self.note(CFG["CTA"], f"CÓDIGO: {CFG['CODIGO']}", CFG["LEGAL"])

    def sfx(self):
        return [(0.0, "whoosh", 0.6), (1.42, "whip", 0.9), (1.5, "riser", 0.5), (1.7, "swish", 0.7), (2.15, "clunk", 0.6),
                (2.25, "roll", 0.9), (4.8, "whoosh", 0.6), (4.95, "pop", 0.6)]

    def scene(self, cv, t, c):
        self.trails.draw(cv, t, c * 0.5, 0.85)
        self.k.draw(cv, t, 830 + c * 1.0, H + 6, t_in=-0.35, frm="right", feet_y=H - 14)

    def ui(self, cv, t):
        self.h.draw(cv, t); self.o.draw(cv, t)
        pt = props.price_tag(t, 2.1, 2.25, 0.9)
        if pt is not None:
            p = EXPO(prog(t, 2.1, 2.6))
            paste(cv, pt, LX - 26 + (1 - p) * -160 + pt.width / 2, 790, p, text=p > 0.98)
        end_card(cv, t, 4.8, LX, self.y_end)
        diag_sweep(cv, t, 1.42, 0.5)

# ======================================================================= 03 CERRÁ EL AÑO
class C03(Base):
    ID, SLUG, DUR, COVER_T = "03", "cierre", 9.0, 3.5
    TRANS = "conteo 3-2-1 en contorno + zoom-through con fuegos y confeti"
    MUSIC = "pop"; ELEMENTS = "números en contorno, confeti, panel de vidrio con el monto"
    VARIANTS = {"A": dict(file="03A_cierre_hook-cerra", hook=("CERRÁ EL AÑO", "CON TODO")),
                "B": dict(file="03B_cierre_hook-321", hook=("3, 2, 1…", "¡DICIEMBRE, MAE!"))}
    BG = staticmethod(lambda d: bgs.Fuegos(d, extra_bursts=[(1.45, 330, 560, 380, 60, False), (1.6, 760, 380, 300, 50, False), (1.75, 520, 820, 260, 44, False)]))
    def setup(self):
        self.k = Keyla(FILES["P3"], 1.12, tint=(255, 205, 160), rim=(255, 210, 130), rim_side="both", rim_amt=0.5, bright=0.95)
        self.h = Block([self.L(self.hook[0], "h", 104), self.L(self.hook[1], "band", 92)], LX, 300, t_in=-0.3, t_out=1.4, gap=6)
        self.n = [Line(s, "outline", 330) for s in "321"]
        self.o = Block([self.L("ARRANCÁ CON TU", "h", 90), self.L("PACK DE BIENVENIDA", "band", 64)], LX, 300, t_in=1.7, gap=6)
        self.amt_b = Block([self.L("HASTA", "gold", 40), self.amt(2.15, 136), self.L("EN TUS PRIMEROS DEPÓSITOS", "subb", 30)], LX + 44, 640, t_in=1.95, gap=4)
        self.y_end = 960
        self.conf = Confetti(1.42, 90, 3, x=(-40, 1120), y0=(-400, -40))
        self.note(CFG["CTA"], f"CÓDIGO: {CFG['CODIGO']}", CFG["LEGAL"])

    def sfx(self):
        return [(0.12, "tick", 0.9), (0.54, "tick", 0.9), (0.96, "tick", 1.0), (1.38, "boom", 1.0), (1.4, "sparkle", 0.8),
                (1.7, "swish", 0.6), (2.15, "roll", 1.0), (4.8, "whoosh", 0.6), (4.95, "pop", 0.6)]

    def fx(self, t):
        z, bz = zoom_through(t, 1.38, 0.45, 0.2)
        return dict(zoom=z, blur_z=bz, leak=0.5 * math.sin(math.pi * prog(t, 1.4, 2.2)), leak_xy=(540, 600))

    def scene(self, cv, t, c):
        self.k.draw(cv, t, 820 + c, H + 260, t_in=-0.35, frm="right")
        self.conf.draw(cv, t, c * 0.7)

    def ui(self, cv, t):
        self.h.draw(cv, t)
        for i, ln in enumerate(self.n):
            t0 = 0.12 + i * 0.42
            img = ln.render(t, t0, t0 + 0.3)
            if img is not None:
                paste(cv, img, LX - 30, 600 - 30, anchor="tl")
                if t0 + 0.2 < t < t0 + 0.3: TEXT_BOXES.append((LX, 600, LX + ln.size_wh()[0], 600 + ln.size_wh()[1]))
        a = EXPO(prog(t, 1.9, 2.35))
        if a > 0:
            glass(cv, (LX, 620, LX + 700 * (0.4 + 0.6 * a), 925), 30, tint=(255, 220, 180), op=0.12, alpha=a)
        self.o.draw(cv, t); self.amt_b.draw(cv, t)
        end_card(cv, t, 4.8, LX, self.y_end)

# ======================================================================= 04 TRAGAMONEDAS
class C04(Base):
    ID, SLUG, DUR, COVER_T = "04", "gira", 9.0, 3.8
    BG = bgs.EstudioNeon; TRANS = "la gift card sale del regalo del medio + whip pan con motion blur"
    MUSIC = "dembow"; ELEMENTS = "tres regalos que se sacuden, el del medio se abre, gift card, confeti"
    VARIANTS = {"A": dict(file="04A_gira_hook-descubri", hook=("ADIVINÁ QUÉ", "TE TRAJE")),
                "B": dict(file="04B_gira_hook-guarde", hook=("MAE, ¿YA VISTE LO", "QUE TE GUARDÉ?"))}
    def setup(self):
        self.k = Keyla(FILES["P2"], 0.95, tint=(235, 205, 235), tint_amt=0.1, rim=(190, 110, 255), rim_side="l", rim_amt=0.6, bright=0.93)
        self.h = Block([self.L(self.hook[0], "h", 92), self.L(self.hook[1], "band", 90)], LX, 300, t_in=-0.3, t_out=2.05, gap=6)
        self.o = Block([self.L("TU PACK DE", "h", 104), self.L("BIENVENIDA", "band", 96)], LX, 300, t_in=3.28, gap=6)
        self.note("HASTA", M(CFG["BONO_MAX"]), "PACK DE BIENVENIDA", "EN TUS PRIMEROS DEPÓSITOS", f"CÓDIGO  {CFG['CODIGO']}")
        self.y_end = 975
        self.gifts = [(130, 0.56, 0.0), (320, 0.68, 0.33), (505, 0.56, 0.66)]   # x, escala, fase
        self.conf = Confetti(2.1, 60, 7, x=(0, 700), y0=(500, 760), spread=1.8)
        self.note(CFG["CTA"], f"CÓDIGO: {CFG['CODIGO']}", CFG["LEGAL"])

    def sfx(self):
        return [(0.0, "whoosh", 0.5), (0.45, "swish", 0.4), (0.95, "swish", 0.4), (1.45, "swish", 0.5), (1.75, "riser", 0.6), (2.05, "pop", 1.0),
                (2.1, "ding", 0.9), (2.12, "sparkle", 0.9), (2.25, "whoosh", 0.7), (3.0, "whip", 1.0), (3.5, "roll", 0.9),
                (4.9, "whoosh", 0.6), (5.05, "pop", 0.6)]

    def fx(self, t):
        dx, bx = whip(t, 3.0, 0.45, 560)
        return dict(dx=dx, blur_x=bx, leak=0.45 * math.sin(math.pi * prog(t, 2.05, 2.8)), leak_xy=(330, 850))

    def scene(self, cv, t, c):
        self.k.draw(cv, t, W + 20 - self.k.img.width / 2 + c, H + 40, t_in=-0.35, frm="right")
        if t < 3.23:
            a = EXPO(prog(t, -0.2, 0.4)); out = IO(prog(t, 2.25, 2.7))
            for i, (gx, gs, ph) in enumerate(self.gifts):
                ai = EXPO(prog(t, -0.2 + 0.08 * i, 0.4 + 0.08 * i)) * (1 - out)
                shake = math.sin(t * 26) * 4 * max(0.0, math.sin(math.pi * ((t * 2 + ph) % 1))) * (t < 2.0)
                gy = 960 + (1 - ai) * 240
                paste(cv, props.gift_body(), gx + c * 0.9, gy, ai, gs, rot=shake)
                lp = EXPO(prog(t, 2.05, 2.6)) if i == 1 else 0.0          # se abre el del medio
                paste(cv, props.gift_lid(), gx + c * 0.9 + lp * 120, gy - 150 * gs - lp * 380, ai * (1 - lp), gs, rot=shake - lp * 30)
        self.conf.draw(cv, t, c * 0.6)

    def ui(self, cv, t):
        self.h.draw(cv, t)
        if t >= 3.2: self.o.draw(cv, t)
        if t < 3.23:                                   # la tarjeta sale de la máquina
            v = props.voucher(t, 2.2, 3.4, 0.9)
            if v is not None:
                p = EXPO(prog(t, 2.2, 2.8))
                paste(cv, v, 320 + 118 * p, 900 - 200 * p, 1, 0.5 + 0.42 * p, rot=(1 - p) * -10, text=p > 0.98)
        else:
            v = props.voucher(t, 2.2, 3.4, 0.9)
            paste(cv, v, LX + 362, 760, 1, 0.92, rot=math.sin(t * 1.3) * 1.2, text=True)
        end_card(cv, t, 4.9, LX, self.y_end)

# ======================================================================= 05 TENGO ALGO PARA VOS
class C05(Base):
    ID, SLUG, DUR, COVER_T = "05", "paravos", 8.0, 3.2
    BG = bgs.Volumetrica; TRANS = "light leak cálido + push-in continuo"
    MUSIC = "tropical"; ELEMENTS = "esferas y regalos flotando con profundidad, monto en panel de vidrio"
    VARIANTS = {"A": dict(file="05A_paravos_hook-tengoalgo", hook=("TENGO ALGO", "PARA VOS", "ESTA NAVIDAD")),
                "B": dict(file="05B_paravos_hook-tetraje", hook=("MAE, ESTA NAVIDAD", "TE TRAJE ALGO", ""))}
    def setup(self):
        self.k = Keyla(FILES["P1"], 1.12, tint=(255, 185, 130), rim=(255, 150, 70), rim_side="r", rim_amt=0.6)
        lines = [self.L(self.hook[0], "h", 104 if self.v == "A" else 84), self.L(self.hook[1], "band", 96 if self.v == "A" else 84)]
        if self.hook[2]: lines.append(self.L(self.hook[2], "gold", 40))
        self.h = Block(lines, RX - 36, 300, "r", t_in=-0.3, gap=6)
        y2 = self.h.y + self.h.height() + 50
        self.o = Block([self.L("PACK DE BIENVENIDA · HASTA", "gold", 30), self.amt(1.85, 128), self.L("EN TUS PRIMEROS DEPÓSITOS", "subb", 28)], RX - 72, y2 + 28, "r", t_in=1.55, gap=6)
        self.gbox = (RX - 676, y2, RX - 36, y2 + 272)
        self.y_end = y2 + 330
        self.fl = props.Floaters([(150, 520, "orn", 58, 0.25, ORANGE), (420, 360, "orn", 30, 0.45, GOLD), (960, 1180, "orn", 80, 0.9, (220, 60, 30)),
                                  (90, 980, "gift", 54, 0.85, ORANGE), (700, 1120, "orn", 40, 0.35, GOLD), (560, 230, "orn", 70, 0.95, GOLD)])
        self.note(CFG["CTA"], f"CÓDIGO: {CFG['CODIGO']}", CFG["LEGAL"])

    def sfx(self):
        return [(0.0, "sparkle", 0.6), (0.3, "swish", 0.5), (1.35, "riser", 0.5), (1.55, "whoosh", 0.6), (1.85, "roll", 1.0),
                (4.3, "whoosh", 0.6), (4.45, "pop", 0.6)]

    def fx(self, t): return dict(zoom=1 + 0.03 * IO(prog(t, 0, self.DUR)), leak=0.55 * math.sin(math.pi * prog(t, 1.35, 2.25)), leak_xy=(900, 400))

    def scene(self, cv, t, c):
        self.fl.draw(cv, t, c, "back")
        down = 190 * IO(prog(t, 3.9, 4.4))
        self.k.draw(cv, t, self.k.img.width / 2 - 40, H + 12 + down, t_in=-0.35, frm="left")
        self.fl.draw(cv, t, c, "front")

    def ui(self, cv, t):
        self.h.draw(cv, t)
        a = EXPO(prog(t, 1.45, 1.95))
        if a > 0:
            x0, y0, x1, y1 = self.gbox; glass(cv, (x1 - (x1 - x0) * a, y0, x1, y1), 30, tint=(255, 210, 170), op=0.12, alpha=a)
        self.o.draw(cv, t)
        end_card(cv, t, 4.3, RX - 36, self.y_end, "r")

# ======================================================================= 06 TUTORIAL 3 PASOS
class C06(Base):
    ID, SLUG, DUR, COVER_T = "06", "pasos", 15.0, 12.0
    BG = bgs.Grafito; TRANS = "pantallas que deslizan (expo) + barrido diagonal al cierre"
    VARIANTS = {"A": dict(file="06A_pasos_hook-3pasos", hook=("MAE, REGISTRATE", "EN 3 PASOS")),
                "B": dict(file="06B_pasos_hook-rapido", hook=("ASÍ DE RÁPIDO", "SACÁS TU PACK"))}
    MUSIC = "tropical"; ELEMENTS = "celular con la app paso a paso, números en círculo"
    STEPS = [(1.6, "REGISTRATE"), (4.6, "PONÉ EL CÓDIGO"), (7.6, "ACTIVÁ TU PACK")]
    END = 10.6
    def setup(self):
        self.k = Keyla(FILES["P3"], 1.0, tint=(245, 215, 190), rim=(255, 160, 90), rim_side="r", rim_amt=0.55, bright=0.95)
        self.h = Block([self.L(self.hook[0], "h", 98), self.L(self.hook[1], "band", 88)], LX, 300, t_in=-0.3, t_out=1.4, gap=6)
        self.steps = []
        for i, (t0, lab) in enumerate(self.STEPS):
            t1 = self.STEPS[i + 1][0] if i < 2 else self.END
            self.steps.append((t0, t1, Block([self.L(lab, "band", 80)], LX + 112, 314, t_in=t0 + 0.08, t_out=t1 - 0.42), i + 1))
        self.rem = Block([self.L("PACK DE BIENVENIDA", "gold", 32), self.L(f"HASTA {M(CFG['BONO_MAX'])} EN TUS PRIMEROS DEPÓSITOS", "subb", 24)],
                         LX, 432, t_in=1.75, t_out=self.END - 0.45, gap=10)
        self.o = Block([self.L("TU PACK DE", "h", 92), self.L("BIENVENIDA", "band", 84), self.L("HASTA", "gold", 36),
                        self.amt(self.END + 0.4, 110, 0.7), self.L("EN TUS PRIMEROS DEPÓSITOS", "subb", 28)], LX, 300, t_in=self.END, gap=6)
        self.y_end = self.o.y + self.o.height() + 40
        self.note("Todo el entretenimiento", "en un solo lugar", "Crear cuenta", "Nombre", "Correo", "Celular", "CREAR CUENTA",
                  "Código promocional", "Código aplicado", "CONTINUAR", "PACK DE BIENVENIDA", "ACTIVAR PACK", "en tus primeros depósitos", "¡LISTO!",
                  CFG["CTA"], f"CÓDIGO: {CFG['CODIGO']}", CFG["LEGAL"])

    def sfx(self):
        ev = [(0.0, "whoosh", 0.5), (0.55, "swish", 0.6)]
        for t0, _ in self.STEPS: ev += [(t0 - 0.05, "swish", 0.6), (t0 + 0.05, "pop", 0.5)]
        ev += [(2.0 + i * 0.45, "type", 9, 0.42) for i in range(3)] + [(3.95, "click", 0.9), (5.05, "type", 12, 1.3),
               (6.7, "ding", 0.8), (7.05, "click", 0.9), (8.0, "roll", 1.0), (9.55, "click", 0.9), (9.65, "sparkle", 0.8),
               (self.END - 0.1, "whoosh", 0.7), (self.END + 0.65, "pop", 0.6)]
        return ev

    # ----- pantallas
    def s_home(self, scr, t):
        d = ImageDraw.Draw(scr); sw = scr.width
        d.rectangle((0, 0, sw, scr.height), fill=(26, 16, 11))
        for i in range(7): d.ellipse((sw / 2 - 150 + i * 8, 110 + i * 6, sw / 2 + 150 - i * 8, 320 - i * 6), fill=(58 + i * 20, 26 + i * 7, 12))
        d.text((34, 372), "Todo el entretenimiento", font=font("mont-Bold", 19), fill=WHITE)
        d.text((34, 408), "en un solo lugar", font=font("mont-SemiBold", 21), fill=(215, 215, 215))
        props.button(d, sw, 490, "REGISTRATE")
    def s_reg(self, scr, t):
        d = ImageDraw.Draw(scr); sw = scr.width
        d.text((28, 70), "Crear cuenta", font=font("mont-ExtraBold", 30), fill=WHITE)
        for i, lab in enumerate(["Nombre", "Correo", "Celular"]):
            y = 146 + i * 104
            d.text((28, y), lab, font=font("mont-SemiBold", 19), fill=(185, 185, 185))
            d.rounded_rectangle((24, y + 28, sw - 24, y + 82), 14, fill=(42, 42, 46))
            n = int(EXPO(prog(t, 2.0 + i * 0.45, 2.45 + i * 0.45)) * 9)
            d.text((42, y + 42), "•" * n, font=font("mont-Bold", 22), fill=WHITE)
        props.button(d, sw, 490, "CREAR CUENTA", t > 4.0); props.tap(d, sw / 2, 521, prog(t, 3.95, 4.45))
    def s_code(self, scr, t):
        d = ImageDraw.Draw(scr); sw = scr.width
        d.text((28, 70), "Código promocional", font=font("mont-ExtraBold", 25), fill=WHITE)
        d.rounded_rectangle((24, 136, sw - 24, 204), 16, fill=(30, 26, 18), outline=GOLD, width=4)
        code = CFG["CODIGO"]; n = int(prog(t, 5.05, 6.35) * len(code)); f = font("mont-ExtraBold", 25)
        d.text((42, 156), code[:n], font=f, fill=WHITE)
        if n < len(code) and int(t * 4) % 2 == 0:
            x = 42 + f.getlength(code[:n]) + 3; d.line((x, 154, x, 188), fill=GOLD, width=3)
        if t > 6.7:
            a = int(255 * EXPO(prog(t, 6.7, 7.0)))
            d.ellipse((28, 234, 70, 276), fill=GOLD + (a,))
            d.line((38, 255, 47, 265), fill=BLACK, width=5); d.line((47, 265, 61, 245), fill=BLACK, width=5)
            d.text((84, 242), "Código aplicado", font=font("mont-Bold", 23), fill=(255, 255, 255, a))
        props.button(d, sw, 490, "CONTINUAR", t > 7.1); props.tap(d, sw / 2, 521, prog(t, 7.05, 7.5))
    def s_bonus(self, scr, t):
        d = ImageDraw.Draw(scr); sw = scr.width
        g, lid = props.gift_body(150, 112), props.gift_lid(150, 112)
        scr.alpha_composite(g, (int(sw / 2 - g.width / 2), 104)); scr.alpha_composite(lid, (int(sw / 2 - lid.width / 2), 104 - lid.height + 70))
        props.centered(d, sw, 284, "PACK DE BIENVENIDA", font("mont-ExtraBold", 23), GOLD)
        props.centered(d, sw, 326, "HASTA", font("mont-Bold", 19), WHITE)
        props.centered(d, sw, 356, M(count_value(t, 8.0, 1.0)), font("mont-Black", 48), WHITE)
        props.centered(d, sw, 420, "en tus primeros depósitos", font("mont-SemiBold", 18), (210, 210, 210))
        done = t > 9.65
        props.button(d, sw, 490, "¡LISTO!" if done else "ACTIVAR PACK", False, (52, 150, 80) if done else ORANGE)
        props.tap(d, sw / 2, 521, prog(t, 9.55, 10.0))

    def phone_at(self, t):
        S = [(0.0, self.s_home), (1.6, self.s_reg), (4.6, self.s_code), (7.6, self.s_bonus)]
        def content(scr):
            sw = scr.width; idx = max(i for i, (t0, _) in enumerate(S) if t >= t0); t0 = S[idx][0]
            p = EXPO(prog(t, t0, t0 + 0.45))
            if idx > 0 and p < 1:
                a = Image.new("RGBA", scr.size, (20, 20, 22, 255)); S[idx - 1][1](a, t); scr.alpha_composite(a, (int(-sw * 0.35 * p), 0))
                b = Image.new("RGBA", scr.size, (20, 20, 22, 255)); S[idx][1](b, t); scr.alpha_composite(b, (int(sw * (1 - p)), 0))
            else: S[idx][1](scr, t)
        return props.phone(content)

    @lru_cache(None)
    def badge(self, n):
        c = Image.new("RGBA", (96, 96), (0, 0, 0, 0)); d = ImageDraw.Draw(c); d.ellipse((0, 0, 95, 95), fill=GOLD)
        f = font("monti-Black", 56); l, tt, r, b = f.getbbox(str(n)); d.text((48 - (r - l) / 2 - l, 48 - (b - tt) / 2 - tt), str(n), font=f, fill=BLACK)
        return soft_shadow(c, 6, 3, 0.3)[0]

    def scene(self, cv, t, c):
        self.k.draw(cv, t, 830 + c, H + 8, t_in=-0.35, frm="right", feet_y=H - 16)
        if t < self.END + 0.2:
            pin = EXPO(prog(t, 0.55, 1.1)); pout = IO(prog(t, self.END - 0.45, self.END))
            fy = math.sin(t * 2 * math.pi / 3.2) * 5
            paste(cv, self.phone_at(t), LX + 220 + c * 1.1, 850 + (1 - pin) * 900 + pout * 950 + fy, pin, text=pin > 0.98 and pout < 0.02)

    def ui(self, cv, t):
        self.h.draw(cv, t)
        for t0, t1, blk, n in self.steps:
            if t0 - 0.05 <= t < t1 + 0.1:
                p = EXPO(prog(t, t0, t0 + 0.4)); q = IO(prog(t, t1 - 0.42, t1 - 0.05))
                paste(cv, self.badge(n), LX + 48, 360, p * (1 - q), 0.85 + 0.15 * p - 0.1 * q)
                blk.draw(cv, t)
        self.rem.draw(cv, t)
        self.o.draw(cv, t)
        end_card(cv, t, self.END + 0.65, LX, self.y_end, minw=420, code_size=30, legal_x=540, legal_align="c")

# ======================================================================= 07 TRES RAZONES
class C07(Base):
    ID, SLUG, DUR, COVER_T = "07", "razones", 10.0, 6.6
    BG = bgs.Marmol; TRANS = "match cut entre poses de Keyla con zoom-through"
    MUSIC = "pop"; ELEMENTS = "tarjetas de vidrio numeradas, una por razón"
    VARIANTS = {"A": dict(file="07A_razones_hook-3razones", hook=("3 RAZONES PARA", "EMPEZAR HOY")),
                "B": dict(file="07B_razones_hook-tedoy", hook=("MAE, TE DOY", "3 RAZONES"))}
    ITEMS = [(1.5, "TODO EL ENTRETENIMIENTO", "EN UN SOLO LUGAR"), (2.95, "PACK DE BIENVENIDA", "HASTA {} EN TUS PRIMEROS DEPÓSITOS"),
             (4.35, "TODO DESDE EL CEL", "DESDE DONDE ESTÉS")]
    def setup(self):
        kw = dict(tint=(255, 205, 160), rim=(255, 175, 95), rim_side="l", rim_amt=0.5)
        self.ks = {"P1": Keyla(FILES["P1"], 0.86, **kw), "P2": Keyla(FILES["P2"], 0.9, **kw), "P3": Keyla(FILES["P3"], 0.95, **kw)}
        self.h = Block([self.L(self.hook[0], "h", 92), self.L(self.hook[1], "band", 88)], LX, 300, t_in=-0.3, gap=6)
        y = self.h.y + self.h.height() + 40; self.items = []
        for i, (t0, a, b) in enumerate(self.ITEMS):
            blk = Block([self.L(a, "list", 40, maxw=600), self.L(b.format(M(CFG["BONO_MAX"])), "sub", 28, maxw=640)], LX + 110, y + 22, t_in=t0 + 0.12, gap=8)
            hh = blk.height() + 44
            self.items.append((t0, blk, y, hh, i + 1)); y += hh + 16
        self.y_end = y + 18
        self.note(CFG["CTA"], f"CÓDIGO: {CFG['CODIGO']}", CFG["LEGAL"])

    def sfx(self):
        return [(0.0, "whoosh", 0.5), (1.5, "swish", 0.7), (1.55, "pop", 0.6), (2.75, "whoosh", 0.6), (2.95, "pop", 0.6),
                (4.15, "whoosh", 0.6), (4.35, "pop", 0.6), (5.9, "whoosh", 0.6), (6.05, "ding", 0.6)]

    @lru_cache(None)
    def badge(self, n):
        c = Image.new("RGBA", (70, 70), (0, 0, 0, 0)); d = ImageDraw.Draw(c); d.ellipse((0, 0, 69, 69), fill=ORANGE)
        f = font("monti-Black", 42); l, tt, r, b = f.getbbox(str(n)); d.text((35 - (r - l) / 2 - l, 35 - (b - tt) / 2 - tt), str(n), font=f, fill=WHITE)
        return soft_shadow(c, 6, 3, 0.3)[0]

    def fx(self, t):
        for tc in (2.95, 4.35):
            z, bz = zoom_through(t, tc - 0.2, 0.4, 0.1)
            if z != 1.0: return dict(zoom=z, blur_z=bz)
        return {}

    def scene(self, cv, t, c):
        pose = "P1" if t < 2.95 else "P2" if t < 4.35 else "P3"
        k = self.ks[pose]
        if pose == "P1": k.draw(cv, t, W - k.img.width / 2 + 60 + c, H + 10, t_in=-0.35, frm="right")
        elif pose == "P2": k.draw(cv, t, W + 30 - k.img.width / 2 + c, H + 60, frm="none")
        else: k.draw(cv, t, 905 + c, H + 8, frm="none", feet_y=H - 16)
        scrim(cv, "l", 0.35, 720)

    def ui(self, cv, t):
        self.h.draw(cv, t)
        for t0, blk, y, hh, n in self.items:
            p = EXPO(prog(t, t0, t0 + 0.45))
            if p > 0:
                glass(cv, (LX, y, LX + 790 * (0.3 + 0.7 * p), y + hh), 26, tint=(255, 235, 215), op=0.14, alpha=p)
                paste(cv, self.badge(n), LX + 58, y + hh / 2, p, 0.85 + 0.15 * p)
            blk.draw(cv, t)
        end_card(cv, t, 5.9, LX, self.y_end)

# ======================================================================= 08 PURA VIDA (playa)
class C08(Base):
    ID, SLUG, DUR, COVER_T = "08", "puravida", 8.0, 3.3
    BG = bgs.PlayaAtardecer; TRANS = "barrido diagonal naranja + push-in"
    MUSIC = "tropical"; ELEMENTS = "titular en contorno, regalos flotando, etiqueta de precio neón"
    VARIANTS = {"A": dict(file="08A_puravida_hook-teguarde", hook=("PURA VIDA, MAE,", "TE GUARDÉ", "UN REGALO")),
                "B": dict(file="08B_puravida_hook-tuanis", hook=("¡QUÉ TUANIS!", "", "TE GUARDÉ ALGO"))}
    def setup(self):
        self.k = Keyla(FILES["P3"], 1.0, tint=(255, 185, 135), tint_amt=0.13, rim=(255, 175, 95), rim_side="r", rim_amt=0.65)
        ls = [self.L(self.hook[0], "h", 84 if self.v == "A" else 104)]
        if self.hook[1]: ls.append(self.L(self.hook[1], "outline", 96))
        ls.append(self.L(self.hook[2], "band", 84))
        self.h = Block(ls, RX - 36, 300, "r", t_in=-0.3, t_out=1.4, gap=6)
        self.o = Block([self.L("TU PACK DE", "outline", 96), self.L("BIENVENIDA", "band", 88)], RX - 36, 300, "r", t_in=1.67, gap=6)
        self.note("HASTA", M(CFG["BONO_MAX"]), "EN TUS PRIMEROS DEPÓSITOS")
        self.y_end = 920
        self.fl = props.Floaters([(560, 1700, "gift", 60, 0.3, ORANGE), (700, 1560, "gift", 44, 0.45, ORANGE), (980, 1500, "orn", 36, 0.4, GOLD),
                                  (470, 1340, "orn", 28, 0.5, ORANGE), (900, 260, "gift", 74, 0.92, ORANGE)])
        self.note(CFG["CTA"], f"CÓDIGO: {CFG['CODIGO']}", CFG["LEGAL"])

    def sfx(self):
        return [(0.0, "sparkle", 0.5), (0.25, "swish", 0.5), (1.42, "whip", 0.8), (1.67, "swish", 0.6), (2.0, "clunk", 0.5),
                (2.1, "roll", 0.9), (4.3, "whoosh", 0.6), (4.45, "pop", 0.6)]

    def fx(self, t): return dict(zoom=1 + 0.025 * IO(prog(t, 0, self.DUR)))

    def scene(self, cv, t, c):
        self.fl.draw(cv, t, c, "back")
        self.k.draw(cv, t, 228 + c, H + 6, t_in=-0.35, frm="left", feet_y=H - 14)
        self.fl.draw(cv, t, c, "front")

    def ui(self, cv, t):
        self.h.draw(cv, t); self.o.draw(cv, t)
        pt = props.price_tag(t, 1.95, 2.1, 0.9, w=600, h=280)
        if pt is not None:
            p = EXPO(prog(t, 1.95, 2.45))
            paste(cv, pt, RX + 4 - pt.width / 2 + (1 - p) * 160, 705, p, text=p > 0.98)
        end_card(cv, t, 4.3, RX - 36, self.y_end, "r")
        diag_sweep(cv, t, 1.42, 0.5)

# ======================================================================= 09 LA FINAL / LA EMOCIÓN (estadio)
class C09(Base):
    ID, SLUG, DUR, COVER_T = "09", "final", 9.0, 4.0
    BG = bgs.Estadio; TRANS = "whip pan con motion blur (x2) + estelas de luz"
    MUSIC = "dembow"; ELEMENTS = "celular con partido en vivo, estelas de luz, etiqueta de precio neón, público"
    FINAL = CFG.get("FINAL_FUTBOL", True)
    VARIANTS = {"A": dict(file="09A_final_hook-final" if FINAL else "09A_emocion_hook-emocion",
                          hook=("LA FINAL SE", "VIVE DISTINTO") if FINAL else ("LA EMOCIÓN SE", "VIVE DISTINTO")),
                "B": dict(file="09B_final_hook-listo" if FINAL else "09B_emocion_hook-listo",
                          hook=("¿LISTO PARA", "LA FINAL, MAE?") if FINAL else ("¿LISTO PARA", "VIVIRLA, MAE?"))}
    def setup(self):
        self.k = Keyla(FILES["P2"], 0.95, tint=(240, 232, 220), tint_amt=0.08, rim=(255, 245, 225), rim_side="l", rim_amt=0.6, bright=0.9)
        self.h = Block([self.L(self.hook[0], "h", 104), self.L(self.hook[1], "band", 92)], LX, 300, t_in=-0.3, t_out=1.4, gap=6)
        self.m = Block([self.L("TODO EL ENTRETENIMIENTO", "h", 80), self.L("EN UN SOLO LUGAR", "band", 76)], LX, 300, t_in=1.68, t_out=3.05, gap=6)
        self.o = Block([self.L("PACK DE", "neon", 116), self.L("BIENVENIDA", "band", 92)], LX, 300, t_in=3.47, gap=10)
        self.note("HASTA", M(CFG["BONO_MAX"]), "EN TUS PRIMEROS DEPÓSITOS")
        self.y_end = 965
        self.trails = LightTrails([((-100, 1300), (260, 760), (700, 640), (1200, 780)), ((1180, 1250), (760, 700), (360, 600), (-100, 700))], 3.3,
                                  colors=((255, 245, 225), GOLD, (255, 150, 50)), seed=4)
        self.note("EN VIVO", "LOCAL   VS   VISITA", "0 - 0", "1ER TIEMPO", CFG["CTA"], f"CÓDIGO: {CFG['CODIGO']}", CFG["LEGAL"])

    def sfx(self):
        return [(0.0, "crowd", 9.0), (0.0, "whoosh", 0.5), (1.42, "whip", 1.0), (1.7, "swish", 0.6), (3.22, "whip", 1.0),
                (3.3, "riser", 0.5), (3.5, "swish", 0.6), (3.85, "roll", 0.9), (4.95, "whoosh", 0.6), (5.1, "pop", 0.6)]

    def screen(self, scr, t):
        d = ImageDraw.Draw(scr); sw = scr.width
        d.rectangle((0, 0, sw, 300), fill=(14, 40, 20))
        d.rectangle((20, 112, sw - 20, 290), outline=(80, 140, 90), width=2); d.line((sw / 2, 112, sw / 2, 290), fill=(80, 140, 90), width=2)
        d.ellipse((sw / 2 - 40, 140, sw / 2 + 40, 220), outline=(80, 140, 90), width=2)
        if int(t * 2) % 2 == 0: d.ellipse((24, 84, 38, 98), fill=ORANGE)       # debajo del notch
        d.text((46, 80), "EN VIVO", font=font("mont-ExtraBold", 18), fill=WHITE)
        props.centered(d, sw, 330, "LOCAL   VS   VISITA", font("mont-ExtraBold", 22), WHITE)
        props.centered(d, sw, 372, "0 - 0", font("mont-Black", 52), WHITE)           # marcador (sin cuotas ni botones de apuesta)
        props.centered(d, sw, 440, "1ER TIEMPO", font("mont-Bold", 17), (190, 190, 190))
        props.button(d, sw, 500, CFG["CTA"])

    def fx(self, t):
        for t0 in (1.42, 3.22):
            dx, bx = whip(t, t0, 0.45, 520)
            if dx: return dict(dx=dx, blur_x=bx)
        return {}

    def scene(self, cv, t, c):
        self.trails.draw(cv, t, c * 0.5, 0.8)
        self.k.draw(cv, t, W + 20 - self.k.img.width / 2 + c, H + 250, t_in=-0.35, frm="right")
        if t < 3.3:
            pin = EXPO(prog(t, 0.2, 0.75)); pout = IO(prog(t, 2.85, 3.25))
            ph = props.phone(lambda s: self.screen(s, t), 300, 580)
            paste(cv, ph, 296 - (1 - pin) * 600 - pout * 650 + c * 1.2, 872 + math.sin(t * 2) * 6, pin, rot=4, text=pin > 0.98 and pout < 0.02)

    def ui(self, cv, t):
        self.h.draw(cv, t); self.m.draw(cv, t); self.o.draw(cv, t)
        pt = props.price_tag(t, 3.75, 3.85, 0.9)
        if pt is not None:
            p = EXPO(prog(t, 3.75, 4.25))
            paste(cv, pt, LX - 20 + pt.width / 2 - (1 - p) * 160, 790, p, text=p > 0.98)
        end_card(cv, t, 4.95, LX, self.y_end)

# ======================================================================= 10 ¡DE UNA, MAE!
class C10(Base):
    ID, SLUG, DUR, COVER_T = "10", "deuna", 8.4, 5.4
    BG = bgs.Terraza; TRANS = "match cuts cada 0,6 s con zoom-through de 300 ms"
    MUSIC = "dembow"; ELEMENTS = "cortes al ritmo, titulares neón, confeti al cierre"
    VARIANTS = {"A": dict(file="10A_deuna_hook-deuna", hook=("¡DE UNA,", "MAE!")),
                "B": dict(file="10B_deuna_hook-queesperas", hook=("¿QUÉ", "ESPERÁS, MAE?"))}
    SHOTS = [(0.0, "P1", 1.12, 640, 1380), (0.6, "P2", 1.2, 800, 720), (1.2, "P3", 1.55, 820, 760), (1.8, "P1", 1.35, 700, 1330),
             (2.4, "P2", 1.0, 820, 520), (3.0, "P3", 1.2, 840, 600), (3.6, "P1", 1.12, 660, 1400), (4.2, "P3", 1.0, 890, 470)]
    def setup(self):
        kw = dict(tint=(250, 200, 160), rim=(255, 180, 110), rim_side="l", rim_amt=0.5)
        self.ks = {p: Keyla(FILES[p], 1.0, **kw) for p in FILES}
        self.beats = [
            Block([self.L(self.hook[0], "h", 140 if self.v == "A" else 130), self.L(self.hook[1], "band", 120 if self.v == "A" else 86)], LX, 300, t_in=-0.3, t_out=1.05, gap=6),
            Block([self.L("TU PACK DE", "neon", 112), self.L("BIENVENIDA", "band", 96)], LX, 300, t_in=1.22, t_out=2.25, gap=10),
            Block([self.L("HASTA", "gold", 46), self.amt(2.5, 150, 0.75), self.L("EN TUS PRIMEROS DEPÓSITOS", "subb", 32)], LX, 320, t_in=2.42, t_out=3.45, gap=4),
            Block([self.L("REGISTRATE", "neonor", 130), self.L("DE UNA", "band", 104)], LX, 300, t_in=3.62, t_out=4.05, gap=10),
        ]
        self.o = Block([self.L("TU PACK DE", "h", 92), self.L("BIENVENIDA", "band", 84), self.L("HASTA", "gold", 36),
                        self.L(M(CFG["BONO_MAX"]), "amt", 110), self.L("EN TUS PRIMEROS DEPÓSITOS", "subb", 28)], LX, 300, t_in=4.22, gap=12)
        self.y_end = self.o.y + self.o.height() + 44
        self.conf = Confetti(4.2, 80, 9, x=(-40, 1120), y0=(-400, -40))
        self.note(CFG["CTA"], f"CÓDIGO: {CFG['CODIGO']}", CFG["LEGAL"])

    def sfx(self):
        ev = [(0.0, "whoosh", 0.5)] + [(s[0] - 0.12, "swish", 0.55) for s in self.SHOTS[1:]]
        return ev + [(2.5, "roll", 0.75), (4.2, "boom", 0.6), (4.22, "sparkle", 0.7), (4.4, "whoosh", 0.5), (4.55, "pop", 0.6)]

    def fx(self, t):
        for s in self.SHOTS[1:]:
            z, bz = zoom_through(t, s[0] - 0.15, 0.3, 0.09)
            if z != 1.0: return dict(zoom=z, blur_z=bz)
        return {}

    def scene(self, cv, t, c):
        sh = [s for s in self.SHOTS if t >= s[0]][-1]
        k = self.ks[sh[1]]; x, yb = face_place(k, FACE[sh[1]], sh[3], sh[4], sh[2])
        k.draw(cv, t, x + c, yb, t_in=-0.35 if sh[0] == 0 else -1, frm="right" if sh[0] == 0 else "none", scale=sh[2],
               feet_y=(yb - 14) if (sh[1] == "P3" and yb < H + 40) else None)
        scrim(cv, "l", 0.45, 700)
        self.conf.draw(cv, t, c * 0.6)

    def ui(self, cv, t):
        for b in self.beats: b.draw(cv, t)
        self.o.draw(cv, t)
        end_card(cv, t, 4.4, LX, self.y_end)

CONCEPTS = [C01, C02, C03, C04, C05, C06, C07, C08, C09, C10]
BY_ID = {c.ID: c for c in CONCEPTS}
