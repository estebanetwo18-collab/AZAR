"""Guiones V04–V10."""
import math
from functools import lru_cache
from PIL import Image, ImageDraw
from anim import Beat, Video, Gradient, SUNSET, LAGOON, DUSK, label, glass, cta, tag_img, YELLOW, DARK, floor_shadow
import anim as A
import motion as M
import char
from motion import paste, pop_in, shadow, rrect, text_img, log
from reel import EXPO, IO, prog, clamp, font, ORANGE, WHITE
from videos import PHONE_POSE, POINT, WAVE, THUMB, SHRUG

TEAL = [(0, (20, 60, 90)), (0.5, (40, 130, 140)), (0.85, (250, 180, 120)), (1, (255, 210, 150))]
JUNGLE = [(0, (24, 70, 60)), (0.5, (60, 140, 100)), (0.85, (240, 200, 120)), (1, (255, 220, 160))]

def ctx_beats(c, i): return c["video"].beats[i]

# ------------------------------------------------------------------ V04 · 3 tips para arrancar
def v04():
    items = ["Datos a mano", "Correo que revisés", "Verificá al toque"]
    def card(cv, c):
        f = c["fmt"]; bs = c["video"].beats
        rev = [bs[1].t0 + 0.2, bs[2].t0 + 0.2, bs[3].t0 + 0.2]
        if f.tall: glass(cv, c, bs[1].t0, "3 tips para arrancar", items, f.X(0.5), f.Y(0.36), rev)
        else: glass(cv, c, bs[1].t0, "3 tips para arrancar", items, f.X(0.36), f.Y(0.5), rev, w=600, size=40)
    b = [
        Beat("Tres tips para registrarte sin hacer el *oso* como yo.", "close", dict(SHRUG, brow=0.8), sfx=[(0, "whoosh", 0.6)], gags=[("END", "sweat")]),
        Beat("Uno: tené tus *datos* a mano. Yo buscaba mi correo… del 2012.", "card", dict(POINT), draw=card, sfx=[(0.2, "pop", 0.6)], gags=[("END", "scratch")]),
        Beat("Dos: un *correo* que sí revisés. No el de las cadenas de la tía.", "card", dict(POINT), draw=card, sfx=[(0.2, "pop", 0.6)]),
        Beat("Tres: *verificá* apenas te llegue el mensaje. No lo dejés en visto.", "card", dict(THUMB), draw=card, sfx=[(0.2, "pop", 0.6)], gags=[("END", "rimshot")]),
                Beat("Listo, sin oso. *Registrate*.", "wide", dict(POINT), hold=0.5,
             draw=lambda cv, c: cta(cv, c, c["b"].t0 + 0.5), sfx=[(0.5, "pop", 0.7), (1.5, "click", 0.6)]),
    ]
    return Video("CR_V04_tips", b, Gradient(TEAL, seed=4), music="pop", seed=14)

# ------------------------------------------------------------------ V05 · ¿Es seguro registrarme?
@lru_cache(None)
def chat_bubble(user, s, w):
    return M.comment_bubble(user, s, w)

def v05():
    def support(cv, c):
        f = c["fmt"]; t0 = c["b"].t0
        p, sc = pop_in(c["t"], t0 + 0.3, 0.4)
        x, y, w = (f.X(0.5), f.Y(0.4), 760) if f.tall else (f.X(0.62), f.Y(0.42), 560)
        paste(cv, chat_bubble("Soporte", "¡Hola! ¿En qué te podemos ayudar?", w), x, y, p, sc, text=True)
    def recap(cv, c):
        f = c["fmt"]; t0 = c["b"].t0; items = ["Datos básicos", "Verificación", "Soporte"]
        if f.tall: glass(cv, c, t0, "Así funciona", items, f.X(0.5), f.Y(0.36), [t0 + 0.2 + 0.4 * i for i in range(3)])
        else: glass(cv, c, t0, "Así funciona", items, f.X(0.36), f.Y(0.5), [t0 + 0.2 + 0.4 * i for i in range(3)], w=560, size=40)
    b = [
        Beat("¿Es *seguro* registrarme? Yo soy más desconfiada que mi mamá.", "close", dict(SHRUG, brow=-0.4, look=1), sfx=[(0, "whoosh", 0.6)], gags=[(0.1, "boing")]),
        Beat("Te piden *datos básicos*, como en cualquier registro. Nada raro.", "phone", dict(screen="datos", step=1, speed=0.8),
             sfx=[(0.3, "type", 16, 2.0)]),
        Beat("La *verificación* confirma que sos vos… y no tu primo.", "phone", dict(screen="verif", step=2), sfx=[(0.7, "type", 6, 1.3), (2.3, "click", 0.6)], gags=[("END", "rimshot")]),
        Beat("Y si te enredás, le escribís a *soporte*.", "side", dict(PHONE_POSE), draw=support, sfx=[(0.3, "pop", 0.7)]),
        Beat("Datos, verificación y soporte. Desconfianza: cero.", "card", dict(THUMB), draw=recap, sfx=[(0.2 + 0.4 * i, "pop", 0.5) for i in range(3)]),
        Beat("*Registrate* tranqui.", "wide", dict(POINT), hold=0.8,
             draw=lambda cv, c: cta(cv, c, c["b"].t0 + 0.3), sfx=[(0.3, "pop", 0.7), (1.3, "click", 0.6)]),
    ]
    return Video("CR_V05_seguro", b, Gradient(DUSK, seed=5), music="pop", seed=15)

# ------------------------------------------------------------------ V06 · Recorrido rápido: deportes en vivo
def v06():
    def tags(cv, c):
        f = c["fmt"]; t0 = c["b"].t0
        if f.tall:
            label(cv, c, t0 + 0.3, "en vivo", f.X(0.2), f.Y(0.32), f.X(0.5), f.Y(0.42))
            label(cv, c, t0 + 1.2, "tu equipo", f.X(0.22), f.Y(0.5), f.X(0.5), f.Y(0.56))
        else:
            label(cv, c, t0 + 0.3, "en vivo", f.X(0.2), f.Y(0.3), f.X(0.52), f.Y(0.36))
            label(cv, c, t0 + 1.2, "tu equipo", f.X(0.2), f.Y(0.5), f.X(0.52), f.Y(0.56))
    b = [
        Beat("¿Sos de los que se pierde el *gol* por ir al baño?", "close", dict(**POINT), sfx=[(0, "whoosh", 0.6)], gags=[(0.1, "shock"), ("END", "sweat")]),
        Beat("Aquí ves los *marcadores* en vivo, minuto a minuto.", "phone", dict(screen="vivo"), sfx=[(0.2, "pop", 0.5)]),
        Beat("Buscás *tu equipo* y lo seguís desde donde estés. Sí, hasta desde el baño.", "phone", dict(screen="vivo"), draw=tags, sfx=[(0.3, "pop", 0.6), (1.2, "pop", 0.6)], gags=[("END", "rimshot")]),
        Beat("Para entrar, primero creás tu cuenta. Son pocos pasos.", "phone", dict(screen="inicio", tap=1.6), sfx=[(1.6, "click", 0.7)]),
        Beat("*Registrate* y no te perdés ni uno.", "wide", dict(PHONE_POSE), hold=0.6,
             draw=lambda cv, c: cta(cv, c, c["b"].t0 + 0.4), sfx=[(0.4, "pop", 0.7), (1.4, "click", 0.6)]),
    ]
    return Video("CR_V06_envivo", b, Gradient(LAGOON, seed=6), music="dembow", seed=16)

# ------------------------------------------------------------------ V07 · Mitos vs. realidad
@lru_cache(None)
def myth_card(mito, real, w, size):
    h = int(size * 6.2)
    im = rrect(w, h, int(size * 0.8), (255, 255, 255, 245)); d = ImageDraw.Draw(im)
    pad = int(size * 0.7)
    def chip(x, y, s, col):
        t = text_img(s, "monti-Black", int(size * 0.62), WHITE)
        c = rrect(t.width + size, t.height + int(size * 0.5), int(size * 0.35), col + (255,)); c.alpha_composite(t, (size // 2, int(size * 0.25)))
        im.alpha_composite(c, (x, y)); return c.height
    hh = chip(pad, pad, "MITO", (220, 60, 60))
    y1 = pad + hh + int(size * 0.25)
    d.text((pad, y1), mito, font=font("monti-Black", size), fill=(120, 116, 110)); log(mito)
    tw = font("monti-Black", size).getlength(mito)
    d.line((pad, y1 + size * 0.62, pad + tw, y1 + size * 0.62), fill=(220, 60, 60), width=max(4, size // 9))
    y2 = y1 + int(size * 1.6)
    hh = chip(pad, y2, "REALIDAD", (46, 170, 90))
    d.text((pad, y2 + hh + int(size * 0.25)), real, font=font("monti-Black", size), fill=DARK); log(real)
    return shadow(im, 20, (0, 12), 0.25)

def v07():
    def mk(mito, real):
        def f_(cv, c):
            f = c["fmt"]; t0 = c["b"].t0
            w, size = (int(f.sw * 0.96), 62) if f.tall else (620, 44)
            x, y = (f.X(0.5), f.Y(0.4)) if f.tall else (f.X(0.37), f.Y(0.5))
            p, sc = pop_in(c["t"], t0, 0.4)
            paste(cv, myth_card(mito, real, w, size), x, y, p, sc, text=True)
        return f_
    b = [
        Beat("Mitos del registro que me creí… *qué vergüenza*.", "close", dict(SHRUG, brow=0.8), sfx=[(0, "whoosh", 0.6)], gags=[("END", "sweat")]),
        Beat("Mito: es un enredo. Realidad: son *pocos pasos*.", "card", dict(POINT), draw=mk("Es un enredo", "Son pocos pasos"), sfx=[(0.1, "pop", 0.6)]),
        Beat("Mito: piden mil papeles. Realidad: solo *datos básicos*.", "card", dict(POINT), draw=mk("Piden mil papeles", "Solo datos básicos"), sfx=[(0.1, "pop", 0.6)]),
        Beat("Mito: necesitás compu. Realidad: desde el *cel*, mae, ¡estamos en 2026!", "card", dict(PHONE_POSE), draw=mk("Necesitás compu", "Lo hacés desde el cel"), sfx=[(0.1, "pop", 0.6)]),
        Beat("Mitos desarmados.", "close", dict(THUMB), sfx=[], gags=[(0.05, "burst", "¡Desmentido!"), (0.5, "stars")]),
        Beat("Ahora sí: *registrate*.", "wide", dict(POINT), hold=0.8,
             draw=lambda cv, c: cta(cv, c, c["b"].t0 + 0.3), sfx=[(0.3, "pop", 0.7), (1.3, "click", 0.6)]),
    ]
    return Video("CR_V07_mitos", b, Gradient(SUNSET, seed=7), music="pop", seed=17)

# ------------------------------------------------------------------ V08 · Planazo del finde
@lru_cache(None)
def tv_img(w, live_min):
    h = int(w * 0.62); im = Image.new("RGBA", (w, h + 60), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, h), 28, fill=(16, 16, 20))
    d.rounded_rectangle((16, 16, w - 17, h - 16), 18, fill=(40, 140, 70))
    for i in range(6): d.rectangle((16 + i * (w - 32) / 6, 16, 16 + (i + 0.5) * (w - 32) / 6, h - 16), fill=(46, 154, 78))
    d.line((w / 2, 16, w / 2, h - 16), fill=(230, 240, 230), width=5)
    d.ellipse((w / 2 - h * 0.18, h / 2 - h * 0.18, w / 2 + h * 0.18, h / 2 + h * 0.18), outline=(230, 240, 230), width=5)
    sb = rrect(w * 0.62, 70, 20, (16, 16, 20, 235)); ds = ImageDraw.Draw(sb)
    ds.text((sb.width / 2, 35), "CRC  1 - 0  PAN", font=font("monti-Black", 38), fill=WHITE, anchor="mm"); log("CRC  1 - 0  PAN")
    im.alpha_composite(sb, (int(w * 0.19), 34))
    lv = rrect(150, 46, 14, (230, 50, 50, 255)); ImageDraw.Draw(lv).text((75, 23), "EN VIVO", font=font("monti-Black", 26), fill=WHITE, anchor="mm"); log("EN VIVO")
    im.alpha_composite(lv, (w - 186, h - 76))
    d.rectangle((w / 2 - 14, h, w / 2 + 14, h + 40), fill=(16, 16, 20)); d.rounded_rectangle((w / 2 - 110, h + 36, w / 2 + 110, h + 56), 8, fill=(16, 16, 20))
    return shadow(im, 24, (0, 16), 0.35)

def v08():
    def tv(cv, c):
        f = c["fmt"]; p, sc = pop_in(c["t"], c["b"].t0, 0.45)
        if f.tall: paste(cv, tv_img(760, 0), f.X(0.5), f.Y(0.4), p, sc, text=True)
        else: paste(cv, tv_img(560, 0), f.X(0.68), f.Y(0.4), p, sc, text=True)
    b = [
        Beat("¿Tu plan del finde es dormir *todo el sábado*? Otra vez…", "close", dict(brow=1, **POINT), sfx=[(0, "whoosh", 0.6)], gags=[(0.1, "boing"), ("END", "sweat")]),
        Beat("El mío: partidos *en vivo* con la barra… y la abuela gritando más que todos.", "side" , dict(WAVE), draw=tv, sfx=[(0.1, "pop", 0.6), (0.4, "crowd", 2.4)]),
        Beat("Y desde el cel veo los *marcadores* al toque.", "phone", dict(screen="vivo"), sfx=[(0.2, "pop", 0.5)]),
        Beat("El truco: registrate antes del partido. No en el medio tiempo, como yo.", "close", dict(POINT), sfx=[(0.2, "tick", 0.5)], gags=[("END", "rimshot")]),
        Beat("*Registrate* y armá tu planazo.", "wide", dict(THUMB), hold=0.8,
             draw=lambda cv, c: cta(cv, c, c["b"].t0 + 0.4), sfx=[(0.4, "pop", 0.7), (1.4, "click", 0.6)]),
    ]
    return Video("CR_V08_finde", b, Gradient(DUSK, seed=8), music="dembow", seed=18)

# ------------------------------------------------------------------ V09 · Storytime
@lru_cache(None)
def thought(w):
    h = int(w * 0.6); im = Image.new("RGBA", (w, h + 90), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse((0, 0, w - 1, h), fill=(255, 255, 255, 245))
    d.ellipse((w * 0.2, h + 10, w * 0.2 + 50, h + 50), fill=(255, 255, 255, 245)); d.ellipse((w * 0.12, h + 56, w * 0.12 + 28, h + 84), fill=(255, 255, 255, 245))
    for i, y in enumerate((0.28, 0.46, 0.64)):
        d.rounded_rectangle((w * 0.2, h * y, w * (0.8 - 0.1 * (i == 2)), h * y + h * 0.1), 10, fill=(220, 216, 210))
    d.text((w * 0.84, h * 0.3), "?", font=font("monti-Black", int(h * 0.36)), fill=ORANGE, anchor="mm"); log("?")
    return shadow(im, 16, (0, 10), 0.25)

def v09():
    def story(cv, c):
        f = c["fmt"]; p, sc = pop_in(c["t"], c["video"].beats[0].t0 + 0.1)
        paste(cv, tag_img("storytime", 48 if f.tall else 38), f.X(0.5), f.Y(0.2) if f.tall else f.Y(0.16), p, sc, -4, text=True)
    def think(cv, c):
        f = c["fmt"]; p, sc = pop_in(c["t"], c["b"].t0 + 0.2, 0.45)
        paste(cv, thought(560 if f.tall else 400), f.X(0.68), f.Y(0.36) if f.tall else f.Y(0.38), p, sc, text=True)
    b = [
        Beat("*Storytime*: la primera vez que entré, casi lloro… de lo fácil.", "close", dict(brow=0.5), draw=story, sfx=[(0, "whoosh", 0.6)]),
        Beat("Yo esperaba formularios eternos, tipo fila en la muni.", "side", dict(arm_l=(40, 160), hand_l="open", brow=1), draw=think, sfx=[(0.2, "pop", 0.6)]),
        Beat("Y diay: puse mis *datos básicos*…", "phone", dict(screen="datos", speed=0.6), sfx=[(0.2, "type", 14, 1.4)]),
        Beat("verifiqué la cuenta con el mensaje…", "phone", dict(screen="verif"), sfx=[(0.7, "type", 6, 1.3)]),
        Beat("¡y listo! Más rápido que hacer un café.", "phone", dict(screen="listo"), sfx=[(0.15, "ding", 0.7)], gags=[("END", "rimshot")]),
        Beat("Ahora te toca: *registrate*.", "wide", dict(POINT), hold=0.8,
             draw=lambda cv, c: cta(cv, c, c["b"].t0 + 0.6), sfx=[(0.6, "pop", 0.7), (1.6, "click", 0.6)]),
    ]
    return Video("CR_V09_storytime", b, Gradient(SUNSET, seed=9), music="tropical", seed=19)

# ------------------------------------------------------------------ V10 · Cameo del perezoso
FUR = (150, 120, 92); FUR_D = (112, 86, 64); FACE = (236, 214, 180); MASK = (70, 50, 36)

def draw_sloth(cv, x, y, s, t, thumb=False, phone=False, mouth=0.0):
    """Perezoso low-poly ilustrado colgado de una rama (x, y = punto de la rama). Balanceo lento."""
    SS = 2; S = s * SS; w, h = int(520 * S), int(640 * S)
    lay = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    sw = 6 * math.sin(t * 0.9)
    def P(px, py): return (w / 2 + (px + sw * py / 300) * S, 40 * S + py * S)
    def PP(pts): return [P(*p) for p in pts]
    for sx in (-1, 1):
        char.facet(d, PP([(sx * 40, 0), (sx * 90, 0), (sx * 110, 200), (sx * 60, 210)]), FUR_D, amt=0.15)
        for k in range(3): d.line((P(sx * (50 + k * 16), -6), P(sx * (54 + k * 16), 22)), fill=(60, 50, 40), width=max(1, int(6 * S)))
    char.facet(d, PP(char.ellipse_pts(0, 330, 150, 190, 12)), FUR, amt=0.2)
    char.facet(d, PP(char.ellipse_pts(0, 360, 90, 120, 10)), (176, 146, 112), amt=0.12)
    char.facet(d, PP(char.ellipse_pts(0, 170, 118, 102, 12)), FUR, amt=0.2)
    char.facet(d, PP(char.ellipse_pts(0, 182, 92, 74, 12)), FACE, amt=0.1)
    for sx in (-1, 1):
        char.facet(d, PP([(sx * 18, 168), (sx * 74, 150), (sx * 84, 178), (sx * 34, 196)]), MASK, amt=0.08)
        ex, ey = P(sx * 50, 172); r = 11 * S
        if (t % 4.0) < 0.15: d.line((ex - r, ey, ex + r, ey), fill=(20, 16, 14), width=max(1, int(4 * S)))
        else:
            d.ellipse((ex - r, ey - r, ex + r, ey + r), fill=(20, 16, 14)); d.ellipse((ex - r * 0.2, ey - r * 0.6, ex + r * 0.3, ey - r * 0.1), fill=WHITE)
    nx, ny = P(0, 196); d.ellipse((nx - 14 * S, ny - 9 * S, nx + 14 * S, ny + 9 * S), fill=(40, 30, 24))
    if mouth > 0.1:
        mx, my = P(0, 220); d.ellipse((mx - 16 * S, my - 6 * S, mx + 16 * S, my + 12 * S * mouth + 4 * S), fill=(110, 40, 40))
    else:
        d.arc((*P(-24, 200), *P(24, 228)), 20, 160, fill=(40, 30, 24), width=max(1, int(4 * S)))
    if phone:
        px, py = P(70, 340); d.rounded_rectangle((px - 34 * S, py - 66 * S, px + 34 * S, py + 66 * S), 10 * S, fill=(18, 18, 22))
        d.rounded_rectangle((px - 28 * S, py - 60 * S, px + 28 * S, py + 60 * S), 8 * S, fill=(255, 150, 90))
        char.facet(d, PP(char.ellipse_pts(70, 380, 40, 34, 8)), FUR_D, amt=0.1)
    if thumb:
        char.facet(d, PP(char.ellipse_pts(110, 300, 40, 36, 8)), FUR_D, amt=0.1)
        d.line((P(110, 280), P(110, 230)), fill=FUR_D, width=max(1, int(22 * S)))
    out = lay.resize((w // SS, h // SS), Image.LANCZOS)
    cv.alpha_composite(out, (int(x - out.width / 2), int(y - 40 * s)))

def branch(cv, fmt, y):
    d = ImageDraw.Draw(cv)
    d.polygon([(0, y - 18), (fmt.W, y - 30), (fmt.W, y + 10), (0, y + 22)], fill=(92, 64, 40))
    d.polygon([(0, y - 18), (fmt.W, y - 30), (fmt.W, y - 14), (0, y - 2)], fill=(122, 88, 56))
    for xx in (140, 520, 900):
        d.polygon([(xx, y - 10), (xx + 60, y - 70), (xx + 120, y - 46), (xx + 70, y)], fill=(70, 150, 90))

def v10():
    def sloth_wide(thumb=False, phone=False, talk=False):
        def f_(cv, c):
            f = c["fmt"]
            by = f.Y(0.3) if f.tall else f.Y(0.1)
            branch(cv, f, by)
            s = 0.95 if f.tall else 0.7
            draw_sloth(cv, f.X(0.74), by, s, c["t"], thumb, phone, c["mouth"] if talk else 0)
        return f_
    def sloth_phone(cv, c):
        f = c["fmt"]
        by = f.Y(0.02) if f.tall else f.Y(-0.04)
        branch(cv, f, by); draw_sloth(cv, f.X(0.12) if f.tall else f.X(0.1), by, 0.5 if f.tall else 0.38, c["t"], phone=True)
    b = [
        Beat("¿Te da pereza registrarte? Te presento a mi asesor.", "side", dict(POINT), draw=sloth_wide(), sfx=[(0, "whoosh", 0.6)], gags=[("END", "boing")]),
        Beat("Paso uno: tocás *Registrate*… despacito.", "phone", dict(screen="inicio", step=1, tap=2.4),
             draw=sloth_phone, sfx=[(2.4, "click", 0.7)]),
        Beat("Paso dos: tus *datos*. Él se tomó su tiempo.", "phone", dict(screen="datos", step=2, speed=0.9), draw=sloth_phone,
             sfx=[(0.3, "type", 14, 2.4)]),
        Beat("Paso tres: *verificás* tu cuenta.", "phone", dict(screen="verif", step=3), draw=sloth_phone, sfx=[(0.7, "type", 6, 1.3)]),
        Beat("¡Lo logró! Y ni se despeinó.", "side", dict(THUMB), draw=sloth_wide(thumb=True), sfx=[(0.1, "ding", 0.7)], gags=[(0.05, "burst", "¡Lo logró!"), (0.6, "stars")]),
        Beat("Si él pudo, vos también. *Registrate*.", "side", dict(POINT), hold=0.8, draw=lambda cv, c: (sloth_wide(thumb=True)(cv, c), cta(cv, c, c["b"].t0 + 0.4)),
             sfx=[(0.4, "pop", 0.7), (1.4, "click", 0.6)]),
    ]
    return Video("CR_V10_perezoso", b, Gradient(JUNGLE, seed=10), music="tropical", seed=20)

VIDEOS2 = {"V04": v04, "V05": v05, "V06": v06, "V07": v07, "V08": v08, "V09": v09, "V10": v10}
