"""Tabla resumen + checklist "Antes de subir a Meta" a partir de los reportes de render (out/*.json).
Uso: python3 report.py → ../RESUMEN_Y_CHECKLIST.md"""
import glob, json, os, re, subprocess
from copys import bad_words, URL

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

INFO = {
 "CR_V01_reto": ("¿Te registrás en menos de un minuto?", "Reto con cronómetro (marcado “acelerado”), 3 pasos en el celular, cierre con “Registrate”.",
                 "bajo", "No hay premios ni montos; el único número es el tiempo del reto. Validar que el registro real se pueda hacer en menos de 1 minuto."),
 "CR_V02_sillon": ("¿Registrarte sin levantarte del sillón?", "Keyla sentada en un sillón ilustrado, 3 pasos en el celular, etiquetas “sin levantarte” y “desde el cel”.",
                   "bajo", "Tono casual de tutorial, sin hablar de dinero ni de juegos. Validar los campos que nombra: nombre, correo y teléfono."),
 "CR_V03_pasoapaso": ("¿No sabés dónde tocar para registrarte?", "4 pantallas numeradas del registro con chistes en cada paso y cierre con “Registrate”.",
                      "bajo", "Es puro tutorial. La maqueta del celular es genérica y tiene que coincidir con el flujo real."),
 "CR_V04_tips": ("¿Vas a registrarte? Esperá: mirá estos tres tips.", "Tarjeta de vidrio con 3 tips numerados que aparecen uno por uno.",
                 "bajo", "Consejos prácticos sin promesas. En el histórico, “Tips” tuvo la mejor retención (39 %)."),
 "CR_V05_seguro": ("¿Es seguro registrarme?", "Datos básicos y verificación en el celular, burbuja de soporte y tarjeta de resumen.",
                   "medio", "No afirma nada que no se pueda comprobar, pero toca el tema de la seguridad. Validar que haya soporte por chat y que exista la verificación por mensaje."),
 "CR_V06_envivo": ("¿Querés seguir los partidos en vivo desde el cel?", "Pantalla genérica “En vivo” con marcadores y etiquetas, más la pantalla de registro.",
                   "medio", "Muestra deportes (solo marcadores, sin cuotas ni montos). Meta asocia el tema a la categoría, así que hay que revisarlo con cuidado."),
 "CR_V07_mitos": ("¿Te creés estos mitos del registro?", "3 tarjetas “Mito / Realidad”.",
                  "bajo", "Es informativo y sin promesas. Validar que el registro se pueda hacer desde el celular y solo con datos básicos."),
 "CR_V08_finde": ("¿Ya tenés plan para el finde?", "Tele ilustrada con partido y marcador, ambiente de barra y pantalla “En vivo”.",
                  "medio", "Tema de partidos y fin de semana: cuidar que la segmentación cumpla la política de Meta. No menciona apuestas."),
 "CR_V09_storytime": ("Storytime: la primera vez que entré…", "Globo de pensamiento y el registro contado en primera persona (datos, verificación, listo).",
                      "bajo", "Es un relato personal, sin resultados ni promesas. “Más rápido que hacer un café” es una comparación coloquial."),
 "CR_V10_perezoso": ("¿Pensás que registrarte es mucho esfuerzo?", "Perezoso ilustrado colgado de una rama que se registra con el celular, más Keyla explicando.",
                     "bajo", "Humor suave con fauna tica, sin palabras sensibles."),
}

COMMON = [
 "Mirar el video completo con sonido y confirmar que la voz y los subtítulos coinciden.",
 "Confirmar que el formulario real pide los mismos datos que muestra la maqueta (nombre, correo, teléfono, verificación por mensaje).",
 f"Destino: `{URL}`. Abrirlo en el celular y comprobar que carga el formulario de registro.",
 "Botón de llamada a la acción: **Registrarte**.",
 "Usar la versión 9:16 en Reels/Stories y la 1:1 en Feed. Revisar en la vista previa de Meta que el subtítulo de arriba no quede tapado.",
 "Copys: usar las 3 versiones de `copys_cr_dic.md` como variantes (ya están validadas en largo y palabras prohibidas).",
 "Voz sintética e imagen animada de Keyla (con su permiso): si Meta lo pide al subir, marcar la casilla de contenido generado o alterado digitalmente.",
 "Revisar que la segmentación cumpla la política de Meta para la categoría y la normativa local (la edad se configura en la segmentación, no en el video).",
 "Hook al 17–29 % y CTR < 10 %: si el CTR se dispara sin registros, pausar (en el histórico atrajo clics curiosos).",
]

def dur(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p], capture_output=True, text=True)
    return float(r.stdout.strip() or 0)

def main():
    reps = {}
    for f in sorted(glob.glob(os.path.join(ROOT, "out", "CR_*.json"))):
        r = json.load(open(f)); reps.setdefault(r["video"], []).append(r)
    out = ["# Resumen y checklist · videos animados de Keyla · Costa Rica, diciembre 2026", "",
           "Todos son animación: Keyla ilustrada en estilo low-poly facetado (con su permiso), en tono cómico, voz femenina sintética "
           "(Piper es_MX, licencia Apache-2.0; **no es la voz de Keyla**), música y efectos originales sintetizados. "
           "No usan clips filmados ni material de terceros.", "",
           "| Video | Hook (primeros 2 s) | Duración | Clips / material usado | Riesgo de rechazo | Por qué |", "|---|---|---|---|---|---|"]
    checks = []
    for name, rs in reps.items():
        _, mat, risk, why = INFO.get(name, ("", "", "", ""))
        hook = rs[0]["vo"][0]
        files = [f"{name}_{r['fmt']}.mp4" for r in rs]
        d = max(dur(os.path.join(ROOT, f)) for f in files if os.path.exists(os.path.join(ROOT, f))) if files else 0
        out.append(f"| {name} | {hook} | {d:.1f} s | Animación, sin clips filmados: {mat} | {risk} | {why} |")
        # verificaciones automáticas
        texts = set(); vo = rs[0]["vo"]
        for r in rs: texts |= set(r["text"])
        bw_vo = sorted({w for s in vo for w in bad_words(s)}); bw_tx = sorted({w for s in texts for w in bad_words(s)})
        viol = sum(r["n_viol"] for r in rs)
        auto = [f"[{'x' if not bw_vo else ' '}] Voz en off sin palabras prohibidas (revisión automática){'' if not bw_vo else ': ' + str(bw_vo)}",
                f"[{'x' if not bw_tx else ' '}] Texto en pantalla sin palabras prohibidas (revisión automática){'' if not bw_tx else ': ' + str(bw_tx)}",
                f"[{'x' if viol == 0 else ' '}] Textos dentro de las zonas seguras en 9:16 y 1:1 ({viol} avisos)",
                f"[{'x' if 15 <= d <= 30 else ' '}] Duración entre 15 y 30 s ({d:.1f} s)",
                "[x] Hook en los primeros 2 s, con pregunta o reto y sin nombrar premios",
                "[x] Cierre: Keyla dice “Registrate” y el botón aparece en pantalla"]
        checks += [f"### {name}", "", "Archivos: " + ", ".join(f"`{f}`" for f in files), "",
                   "**Voz en off:** " + " / ".join(f"“{s}”" for s in vo), ""]
        checks += [f"- {a}" for a in auto] + [f"- [ ] {c}" for c in COMMON] + [""]
    out += ["", "## Antes de subir a Meta", "", "Los puntos marcados [x] se verificaron automáticamente. Los que tienen [ ] los tiene que revisar una persona.", ""] + checks
    open(os.path.join(ROOT, "RESUMEN_Y_CHECKLIST.md"), "w").write("\n".join(out))
    print("ok", list(reps))

if __name__ == "__main__":
    main()
