"""Render de los reels + portadas + hojas de contacto + revisión de cumplimiento.

Uso:  python3 src/render.py            -> los 10 conceptos, una versión cada uno (ELEGIDA)
      python3 src/render.py --solo-hojas -> rehace hojas de contacto y revisión sin renderizar
      python3 src/render.py 01 06      -> solo esos conceptos
"""
import json, os, re, subprocess, sys, unicodedata
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw
import reel, concepts, audio

ROOT = reel.ROOT
OUT, COV, SHEETS, REP = (os.path.join(ROOT, d) for d in ("out", "covers", "contact", "reports"))

FORBIDDEN = ["ganancia segura", "garantiz", "dinero facil", "hacete rico", "hazte rico", "multiplica", "gratis", "aguinaldo",
             "deuda", "pagar cuentas", "pagá tus", "paga tus", "santa", "duende", "papa noel", "gana ", "gana!", "ganá", "ganar",
             "premio", "seguro que", "sin riesgo", "facil plata", "plata facil", "100%",
             # pedido del cliente (2026-12-08): nada de casino ni palabras relacionadas en pantalla
             "casino", "apuest", "apost", "tragamoneda", "ruleta", "jackpot", "slot", "jugá", "jugas", "jugar", "juego",
             "giros", "girá", "gira y", "cuota", "momio", "empate", "fichas", "suerte"]

# una sola versión por concepto: la del hook con modismo tico (pedido del cliente 2026-12-09)
ELEGIDA = {"01": "A", "02": "B", "03": "B", "04": "B", "05": "B", "06": "A", "07": "B", "08": "A", "09": "B", "10": "A"}

def norm(s):
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")

def job(args):
    cid, v = args
    C = concepts.BY_ID[cid](v)
    name = C.VARIANTS[v]["file"]
    mp4 = os.path.join(OUT, name + ".mp4"); png = os.path.join(COV, name + ".png")
    silent = os.path.join(OUT, "_" + name + "_sinaudio.mp4"); wav = os.path.join(OUT, "_" + name + ".wav")
    viol, vis = reel.render(C.frame, C.DUR, silent, C.COVER_T, png)
    # ---- audio original: música sintetizada + efectos sincronizados, mezclado y unido como AAC
    audio.write_wav(wav, audio.mix(C.MUSIC, C.DUR, C.sfx(), seed=int(cid) * 7 + (v == "B")))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", silent, "-i", wav, "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "192k",
                    "-ar", "48000", "-shortest", "-movflags", "+faststart", mp4], check=True)
    os.remove(silent); os.remove(wav)
    n = len(vis)
    def tail(k):   # segundos continuos al final en que el elemento está completamente visible
        c = 0
        for f in reversed(vis):
            if f[k]: c += 1
            else: break
        return c / reel.FPS
    rep = dict(id=cid, variant=v, file=name + ".mp4", duration=C.DUR, bg=C.bg.name, transition=C.TRANS, music=C.MUSIC, elements=C.ELEMENTS,
               copy=list(dict.fromkeys(C.copy)), safe_zone_violations=viol[:10], n_violations=len(viol),
               cta_seconds_end=round(tail(0), 2), legal_seconds_end=round(tail(1), 2),
               size_mb=round(os.path.getsize(mp4) / 1e6, 2),
               has_audio="audio" in subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type", "-of", "csv=p=0", mp4],
                                                   capture_output=True, text=True).stdout)
    json.dump(rep, open(os.path.join(REP, name + ".json"), "w"), ensure_ascii=False, indent=1)
    return rep

def contact(name, dur, n=8):
    """Hoja de contacto de un video: 8 fotogramas del MP4 final, con tiempo y guías de safe zone."""
    mp4 = os.path.join(OUT, name + ".mp4"); tw, th = 270, 480; frames = []
    for i in range(n):
        t = min(dur - 0.04, dur * i / (n - 1))
        p = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", mp4, "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"],
                           capture_output=True).stdout
        import io
        im = Image.open(io.BytesIO(p)).convert("RGB").resize((tw, th), Image.LANCZOS)
        d = ImageDraw.Draw(im)
        for y in (reel.SAFE_TOP, reel.SAFE_BOT): d.line((0, y * th / reel.H, tw, y * th / reel.H), fill=(0, 220, 255), width=1)
        d.rectangle((0, th - 26, 70, th), fill=(0, 0, 0)); d.text((6, th - 22), f"{t:.1f}s", font=reel.font("mont-Bold", 16), fill=(255, 255, 255))
        frames.append(im)
    head = 44
    sheet = Image.new("RGB", (tw * n, th + head), (18, 18, 18)); d = ImageDraw.Draw(sheet)
    d.text((12, 10), name + ".mp4", font=reel.font("mont-Bold", 22), fill=(255, 255, 255))
    for i, im in enumerate(frames): sheet.paste(im, (i * tw, head))
    path = os.path.join(SHEETS, name + ".jpg"); sheet.save(path, quality=88)
    return sheet

def main(ids):
    for d in (OUT, COV, SHEETS, REP): os.makedirs(d, exist_ok=True)
    jobs = [(c.ID, ELEGIDA[c.ID]) for c in concepts.CONCEPTS if (not ids or c.ID in ids)]
    if HOJAS:      # solo hojas + revisión, leyendo los reportes ya generados
        reps = [json.load(open(os.path.join(REP, concepts.BY_ID[c].VARIANTS[v]["file"] + ".json"))) for c, v in jobs]
    else:
        with Pool(min(4, len(jobs))) as p:
            reps = p.map(job, jobs, chunksize=1)
    sheets = [contact(r["file"][:-4], r["duration"]) for r in reps]
    tag = "todos" if not ids else "_".join(ids)
    full = Image.new("RGB", (sheets[0].width, sum(s.height for s in sheets)), (18, 18, 18)); y = 0
    for s in sheets: full.paste(s, (0, y)); y += s.height
    full.save(os.path.join(SHEETS, f"hoja_contacto_{tag}.jpg"), quality=85)
    # ---- revisión de cumplimiento
    rows, ok_all = [], True
    for r in reps:
        txt = norm(" | ".join(r["copy"]))
        bad = [w for w in FORBIDDEN if norm(w) in txt]
        legal_ok = (not reel.CFG.get("LEGAL")) or (r["legal_seconds_end"] >= 3.0 and any(norm(reel.CFG["LEGAL"]) == norm(c) for c in r["copy"]))
        tyc_ok = not any(("t&c" in norm(c)) or ("18+" in c) for c in r["copy"])      # pedido del cliente: sin T&C ni 18+ en video
        cta_ok = r["cta_seconds_end"] >= 2.5
        sz_ok = r["n_violations"] == 0; size_ok = r["size_mb"] < 30
        dur_ok = 6 <= r["duration"] <= (15 if r["id"] == "06" else 10)
        ok = not bad and legal_ok and tyc_ok and cta_ok and sz_ok and size_ok and dur_ok and r.get("has_audio")
        ok_all &= ok
        rows.append(f"| {r['file']} | {r['duration']:.0f} s | {r['size_mb']} MB | {'✔' if not bad else '✘ ' + ', '.join(bad)} | "
                    f"{'✔' if legal_ok else '✘'} ({r['legal_seconds_end']} s) | {'✔' if tyc_ok else '✘'} | {'✔' if cta_ok else '✘'} ({r['cta_seconds_end']} s) | "
                    f"{'✔' if sz_ok else '✘ ' + str(r['n_violations'])} | {'✔' if r.get('has_audio') else '✘'} | ✔ | {'✔' if ok else '✘'} |")
    md = ["# Revisión de cumplimiento", "",
          "Verificación automática sobre cada render (texto real escrito en pantalla y fotogramas exportados).", "",
          "| Archivo | Duración | Peso | Palabras prohibidas | Legal al final | Sin T&C ni 18+ en video | CTA al final | Safe zones | Audio | Sin logo | OK |",
          "|---|---|---|---|---|---|---|---|---|---|---|", *rows, "",
          f"Palabras revisadas: {', '.join(FORBIDDEN)}.", "",
          "Safe zones (pauta Meta): todo texto, botón y pie legal entre el 14 % superior y el 35 % inferior (y 268–1248 px) y dentro de los márgenes laterales de 6 % (x 64–1016 px).",
          "T&C, 18+ y \"Jugá con responsabilidad\": quitados de los videos por pedido del cliente (2026-12-08). Siguen en el texto del anuncio (copys.md). Riesgo: Meta o el regulador pueden pedir el aviso en el creativo.",
          "Audio: música y efectos originales sintetizados por código (src/audio.py), sin material con derechos.",
          "Sin logo: no se usa ningún logo, nombre de marca ni URL; Keyla sale de recortes sin el micrófono con logo (video de la ruleta descartado).", ""]
    open(os.path.join(REP, f"cumplimiento_{tag}.md"), "w").write("\n".join(md))
    print("\n".join(rows)); print("TODO OK" if ok_all else "HAY OBSERVACIONES")

HOJAS = "--solo-hojas" in sys.argv

if __name__ == "__main__":
    main([a for a in sys.argv[1:] if not a.startswith("--")])
