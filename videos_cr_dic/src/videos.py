"""Guiones de los 10 videos (voz en off + planos). *palabra* = palabra clave en amarillo en el subtítulo."""
from anim import Beat, Video, Gradient, SUNSET, LAGOON, DUSK, label, glass, stopwatch, cta, tag_img, num_badge, layout
import anim as A
import motion as M
from motion import paste, pop_in
from reel import EXPO, IO, prog

PHONE_POSE = dict(arm_r=(14, 165), hand_r="phone", arm_l=(12, 8))
POINT = dict(arm_r=(100, 25), hand_r="point")
WAVE = dict(arm_l=(150, 40), hand_l="open")
THUMB = dict(arm_l=(30, 150), hand_l="thumb")
SHRUG = dict(arm_l=(55, 90), arm_r=(55, 90), brow=0.8)

# ------------------------------------------------------------------ V01 · Reto: registrate en menos de 1 minuto
def v01():
    W_START = [None]
    def sw(cv, ctx, big=False):
        f = ctx["fmt"]; v = ctx["video"]
        t_start = v.beats[1].t1 - 0.25; t_stop = v.beats[5].t0 + 0.1
        if big: x, y, s = (f.X(0.78), f.Y(0.42), 300) if f.tall else (f.X(0.8), f.Y(0.42), 230)
        else: x, y, s = (f.X(0.16), f.Y(0.38), 190) if f.tall else (f.X(0.12), f.Y(0.3), 140)
        stopwatch(cv, ctx, x, y, s, t_start, t_stop, 42)
    b = [
        Beat("¿Te *registrás* en menos de *un minuto*?", "close", dict(brow=1, **POINT), gap=0.15,
             draw=lambda cv, c: sw(cv, c, True), sfx=[(0.0, "whoosh", 0.6)]),
        Beat("Reto aceptado. Pongo el cronómetro y… *¡ya!*", "wide", dict(PHONE_POSE), gap=0.1,
             draw=lambda cv, c: sw(cv, c, True), sfx=[(1.9, "riser", 0.6)]),
        Beat("Paso uno: tocás *Registrate*.", "phone", dict(screen="inicio", step=1, tap=0.9), draw=sw, sfx=[(0.9, "click", 0.7)]),
        Beat("Paso dos: llenás tus *datos básicos*.", "phone", dict(screen="datos", step=2, speed=0.55), draw=sw,
             sfx=[(0.15, "type", 14, 1.2), (1.65, "click", 0.7)]),
        Beat("Paso tres: *verificás* tu cuenta con el mensaje que te llega.", "phone", dict(screen="verif", step=3), draw=sw,
             sfx=[(0.7, "type", 6, 1.3), (2.3, "click", 0.7)]),
        Beat("¡Listo! *Cuarenta y dos segundos*.", "close", dict(brow=1, **THUMB), gap=0.2,
             draw=lambda cv, c: sw(cv, c, True), sfx=[(0.1, "ding", 0.8), (0.2, "sparkle", 0.6)]),
        Beat("¿Vos sos más rápido? *Registrate* y contanos tu tiempo.", "wide", dict(POINT), hold=0.4,
             draw=lambda cv, c: cta(cv, c, c["b"].t0 + 1.0), sfx=[(1.0, "pop", 0.7), (2.0, "click", 0.6)]),
    ]
    return Video("CR_V01_reto", b, Gradient(SUNSET, seed=1), music="pop", seed=11)

# ------------------------------------------------------------------ V02 · Registro desde el sillón 2.0
def couch(im, fmt):
    """Sillón low-poly al fondo (parte del decorado)."""
    from PIL import ImageDraw
    d = ImageDraw.Draw(im)
    if fmt.tall: x0, x1, y0, y1 = 40, 1040, 1120, 1560
    else: x0, x1, y0, y1 = 40, 1040, 640, 980
    c = (64, 150, 140); cd = (44, 112, 106); cl = (96, 186, 172)
    d.rounded_rectangle((x0, y0, x1, y0 + (y1 - y0) * 0.55), 50, fill=cd)                 # respaldo
    d.rounded_rectangle((x0 + 40, y0 + (y1 - y0) * 0.45, x1 - 40, y1 - 40), 36, fill=c)     # asiento
    d.polygon([(x0 + 40, y0 + (y1 - y0) * 0.45), (x1 - 40, y0 + (y1 - y0) * 0.45), (x1 - 80, y0 + (y1 - y0) * 0.6), (x0 + 80, y0 + (y1 - y0) * 0.6)], fill=cl)
    for xa in (x0, x1 - 110):
        d.rounded_rectangle((xa, y0 + (y1 - y0) * 0.3, xa + 110, y1 - 20), 40, fill=cd)       # brazos
    d.rectangle((x0 + 90, y1 - 40, x0 + 120, y1 + 20), fill=(60, 40, 30)); d.rectangle((x1 - 120, y1 - 40, x1 - 90, y1 + 20), fill=(60, 40, 30))
    # cojín naranja
    d.polygon([(x0 + 150, y0 + 60), (x0 + 330, y0 + 40), (x0 + 350, y0 + 210), (x0 + 170, y0 + 230)], fill=(255, 140, 80))

def v02():
    SIT = dict(sit=True)
    def tags(cv, c):
        f = c["fmt"]; t0 = c["b"].t0
        if f.tall:
            label(cv, c, t0 + 0.3, "sin levantarte", f.X(0.24), f.Y(0.3), f.X(0.36), f.Y(0.62))
            label(cv, c, t0 + 1.1, "desde el cel", f.X(0.76), f.Y(0.42), f.X(0.6), f.Y(0.66))
        else:
            label(cv, c, t0 + 0.3, "sin levantarte", f.X(0.2), f.Y(0.24), f.X(0.36), f.Y(0.6))
            label(cv, c, t0 + 1.1, "desde el cel", f.X(0.8), f.Y(0.4), f.X(0.6), f.Y(0.62))
    b = [
        Beat("¿Registrarte sin levantarte del *sillón*? Diay, ¡claro!", "wide", dict(SIT, **SHRUG), sfx=[(0.0, "whoosh", 0.6)]),
        Beat("Agarrás el cel y tocás *Registrate*.", "phone", dict(screen="inicio", step=1, tap=1.3), sfx=[(1.3, "click", 0.7)]),
        Beat("Ponés tus *datos básicos*: nombre, correo y teléfono.", "phone", dict(screen="datos", step=2, speed=0.8),
             sfx=[(0.3, "type", 16, 2.0), (2.4, "click", 0.7)]),
        Beat("Aceptás los términos y *verificás* tu cuenta.", "phone", dict(screen="terminos", step=3), sfx=[(0.8, "click", 0.6), (2.0, "click", 0.7)]),
        Beat("Y listo: cuenta creada, sin moverte de aquí.", "wide", dict(SIT, **PHONE_POSE), draw=tags, sfx=[(0.3, "pop", 0.6), (1.1, "pop", 0.6)]),
        Beat("Pura vida. *Registrate* desde el sillón.", "wide", dict(SIT, **THUMB), hold=0.5,
             draw=lambda cv, c: cta(cv, c, c["b"].t0 + 0.6), sfx=[(0.6, "pop", 0.7), (1.6, "click", 0.6)]),
    ]
    return Video("CR_V02_sillon", b, Gradient(DUSK, seed=2), music="tropical", seed=12)

# ------------------------------------------------------------------ V03 · Paso a paso, pantalla por pantalla
def v03():
    def recap(cv, c):
        f = c["fmt"]; t0 = c["b"].t0
        items = ["Tocá Registrate", "Tus datos", "Aceptá términos", "Verificá"]
        if f.tall: glass(cv, c, t0, "Pantalla por pantalla", items, f.X(0.5), f.Y(0.4), [t0 + 0.2 + 0.35 * i for i in range(4)])
        else: glass(cv, c, t0, "Pantalla por pantalla", items, f.X(0.33), f.Y(0.52), [t0 + 0.2 + 0.35 * i for i in range(4)])
    b = [
        Beat("¿No sabés dónde tocar para *registrarte*? Te lo enseño pantalla por pantalla.", "close", dict(brow=0.6, **POINT),
             sfx=[(0.0, "whoosh", 0.6)]),
        Beat("Pantalla uno: tocás el botón *Registrate*.", "phone", dict(screen="inicio", step=1, tap=1.6), sfx=[(1.6, "click", 0.7)]),
        Beat("Pantalla dos: escribís tu *nombre*, tu *correo* y tu *teléfono*.", "phone", dict(screen="datos", step=2, speed=0.9),
             sfx=[(0.3, "type", 16, 2.2), (2.7, "click", 0.7)]),
        Beat("Pantalla tres: aceptás los *términos* y tocás crear cuenta.", "phone", dict(screen="terminos", step=3),
             sfx=[(0.8, "click", 0.6), (2.0, "click", 0.7)]),
        Beat("Pantalla cuatro: ponés los *dígitos* que te llegan por mensaje.", "phone", dict(screen="verif", step=4),
             sfx=[(0.7, "type", 6, 1.3), (2.3, "click", 0.7)]),
        Beat("¡Y ya está! Cuenta creada.", "phone", dict(screen="listo"), sfx=[(0.15, "ding", 0.7), (0.2, "sparkle", 0.5)]),
        Beat("Cuatro pantallas y listo.", "card", dict(**THUMB), draw=recap, sfx=[(0.2 + 0.35 * i, "pop", 0.5) for i in range(4)]),
        Beat("Diay, *registrate* ahora.", "wide", dict(POINT), hold=0.5,
             draw=lambda cv, c: cta(cv, c, c["b"].t0 + 0.4), sfx=[(0.4, "pop", 0.7), (1.4, "click", 0.6)]),
    ]
    return Video("CR_V03_pasoapaso", b, Gradient(LAGOON, seed=3), music="pop", seed=13)

VIDEOS = {"V01": v01, "V02": v02, "V03": v03}
