"""Copys para Meta (3 versiones x 10 videos) + validador de largo y palabras prohibidas.
Uso: python3 copys.py  → escribe ../copys_cr_dic.md (falla si algo no cumple)."""
import os, re, sys

URL = "https://track.azarlatino.com/processing/click?btag=25833_35765"
LIM = {"Texto principal": 125, "Título": 40, "Descripción": 30}

# Lista del brief + vocabulario sensible relacionado (se revisa sin tildes, en minúsculas)
FORBIDDEN = [r"\bbono", r"\bc[oó]digo", r"\bpack", r"dep[oó]sit", r"\bmonto", r"₡", r"\$", r"colones", r"\bgan(ar|á|a|e|aste|é|ancia)",
             r"\bplata\b", r"ruleta", r"\bslot", r"casino", r"\+ ?18", r"18 ?\+", r"\bazar", r"apuest", r"\bapost", r"\bjug(ar|á|ue|ad)",
             r"suerte", r"\bgiros?\b", r"premio", r"dinero", r"gratis", r"\bretir", r"\bcuota", r"jackpot", r"\bluca", r"\btejas?\b"]

def bad_words(s):
    low = s.lower()
    return [f for f in FORBIDDEN if re.search(f, low)]

C = {
 "V01": ("Reto: registrate en menos de 1 minuto", [
   ("V1 directa", "¿Te registrás en menos de un minuto? Keyla lo hizo con cronómetro. Probalo vos y contanos cuánto duraste.", "Reto: registrate en 1 minuto", "Rápido y desde el cel"),
   ("V2 modismos ticos", "Mae, Keyla se registró en menos de un minuto. ¿Vos sos más rápido? Dele, que es facilito.", "¿Más rápido que Keyla?", "Dele, es facilito"),
   ("V3 informativa", "Registrarte toma menos de un minuto: datos básicos, verificás tu cuenta y listo. Keyla te muestra cómo.", "Registrate en menos de 1 minuto", "Paso a paso con Keyla")]),
 "V02": ("Registro desde el sillón 2.0", [
   ("V1 directa", "Sin moverte del sillón: Keyla te muestra cómo registrarte desde el cel, paso a paso.", "Registrate desde el sillón", "Desde tu cel, en minutos"),
   ("V2 modismos ticos", "Diay, ¿y si te registrás sin levantarte del sillón? Keyla te enseña, pura vida.", "Desde el sillón, pura vida", "Tuanis y rápido"),
   ("V3 informativa", "Tutorial: cómo crear tu cuenta desde el celular. Solo necesitás tus datos básicos y unos minutos.", "Cómo crear tu cuenta desde el cel", "Tutorial paso a paso")]),
 "V03": ("Paso a paso, pantalla por pantalla", [
   ("V1 directa", "Paso a paso, pantalla por pantalla: así se crea tu cuenta. Keyla te acompaña en cada paso.", "Tu registro, pantalla por pantalla", "Mirá cómo se hace"),
   ("V2 modismos ticos", "Mae, ni se complique: Keyla le enseña el registro pantalla por pantalla. Dele play.", "Keyla le enseña el registro", "Sin enredos"),
   ("V3 informativa", "En este video: dónde tocar para registrarte, qué datos te piden y cómo verificar tu cuenta.", "Guía rápida de registro", "Qué datos te piden")]),
 "V04": ("3 tips para arrancar", [
   ("V1 directa", "3 tips de Keyla para arrancar: tené tus datos a mano, verificá tu cuenta y explorá las secciones.", "3 tips para arrancar", "Tips rápidos de Keyla"),
   ("V2 modismos ticos", "Mae, antes de registrarte mirá estos 3 tips de Keyla. Facilito y sin enredos.", "3 tips, pura vida", "Sin enredos"),
   ("V3 informativa", "Antes de crear tu cuenta: tené tus datos a mano, usá un correo que revisés y verificá tu cuenta.", "Qué tener listo antes de registrarte", "Guía de inicio")]),
 "V05": ("¿Es seguro registrarme?", [
   ("V1 directa", "¿Es seguro registrarme? Keyla te cuenta qué datos te piden, cómo se verifica tu cuenta y dónde pedir ayuda.", "¿Es seguro registrarme?", "Keyla te lo explica"),
   ("V2 modismos ticos", "¿Le da desconfianza registrarse? Diay, normal. Keyla le explica todo clarito.", "Dudas del registro, resueltas", "Clarito y sin enredos"),
   ("V3 informativa", "Qué datos se piden en el registro, para qué sirve la verificación y cómo contactar a soporte.", "Datos, verificación y soporte", "Lo que tenés que saber")]),
 "V06": ("Recorrido rápido: deportes en vivo desde el cel", [
   ("V1 directa", "Keyla te da un recorrido rápido: así se ven los deportes en vivo desde el cel.", "Deportes en vivo desde el cel", "Recorrido rápido"),
   ("V2 modismos ticos", "Mae, seguí los partidos en vivo desde el cel. Keyla te da el tour completo.", "El tour de Keyla", "Partidos en vivo"),
   ("V3 informativa", "Recorrido por la sección en vivo: marcadores, partidos del día y cómo encontrar tu equipo.", "Así funciona la sección en vivo", "Recorrido en segundos")]),
 "V07": ("Mitos vs. realidad del registro", [
   ("V1 directa", "Mitos vs. realidad del registro: Keyla desarma lo que todo mundo cree.", "Mitos vs. realidad del registro", "Keyla te aclara"),
   ("V2 modismos ticos", "¿Que registrarse es un enredo? Falso, mae. Keyla le desarma los mitos.", "¿Es un enredo? Falso", "Mitos desarmados"),
   ("V3 informativa", "Tres mitos comunes sobre el registro y la realidad de cada uno, explicados por Keyla.", "3 mitos sobre registrarte", "Mitos y realidades")]),
 "V08": ("Planazo del finde: seguir los partidos en vivo", [
   ("V1 directa", "¿Plan del finde? Seguir los partidos en vivo desde el cel. Keyla te muestra cómo arrancar.", "Planazo del finde", "Partidos en vivo"),
   ("V2 modismos ticos", "Diay, ¿qué hay pa'l finde? Partidos en vivo con la barra y el cel a mano. Tuanis.", "Finde de partidos, pura vida", "Con la barra"),
   ("V3 informativa", "Para el finde: creá tu cuenta antes y seguí los partidos en vivo desde el celular.", "Listo para los partidos del finde", "Registrate antes del finde")]),
 "V09": ("Storytime: la primera vez que entré", [
   ("V1 directa", "Storytime: Keyla cuenta cómo fue la primera vez que entró y por qué fue más fácil de lo que pensaba.", "Storytime de Keyla", "Más fácil de lo que creía"),
   ("V2 modismos ticos", "Mae, Keyla pensaba que registrarse era un enredo. Spoiler: no. Escuchá el cuento.", "Keyla pensó que era un enredo", "Spoiler: no"),
   ("V3 informativa", "Keyla cuenta su experiencia: cómo creó su cuenta, qué datos le pidieron y cuánto tardó.", "La experiencia de Keyla", "Paso a paso real")]),
 "V10": ("Cameo del perezoso", [
   ("V1 directa", "Hasta el perezoso se registró. Keyla le explica paso a paso y con toda la calma.", "Hasta un perezoso se registra", "Paso a paso con Keyla"),
   ("V2 modismos ticos", "Si el perezoso pudo, vos también, mae. Keyla te enseña el registro con calma.", "Si el perezoso pudo…", "Vos también podés"),
   ("V3 informativa", "Keyla y un perezoso te muestran el registro: tocás Registrate, ponés tus datos y verificás.", "El registro, explicado con calma", "Sin prisa y sin enredos")]),
}

def main():
    errs = []
    out = ["# Copys Meta · Costa Rica · diciembre 2026", "",
           f"Objetivo: **Registros completados** · Botón: **Registrarte** · URL de destino: `{URL}`", "",
           "Límites: texto principal ≤ 125 caracteres · título ≤ 40 · descripción ≤ 30. "
           "Cada pieza se revisa automáticamente contra la lista de palabras prohibidas del brief (y vocabulario relacionado).", ""]
    for k, (name, vs) in C.items():
        out += [f"## {k} · {name}", ""]
        for (ver, p, t, d) in vs:
            out += [f"### {ver}", ""]
            for lab, s in (("Texto principal", p), ("Título", t), ("Descripción", d)):
                n = len(s); ok = n <= LIM[lab]; bw = bad_words(s)
                if not ok: errs.append(f"{k} {ver} {lab}: {n} > {LIM[lab]}")
                if bw: errs.append(f"{k} {ver} {lab}: prohibidas {bw}")
                out.append(f"- **{lab}** ({n}/{LIM[lab]}): {s}")
            out.append("")
    if errs:
        print("\n".join(errs)); sys.exit(1)
    open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "copys_cr_dic.md"), "w").write("\n".join(out))
    print("copys OK:", sum(len(v[1]) for v in C.values()), "versiones")

if __name__ == "__main__":
    main()
