# Videos animados de Keyla · Costa Rica · diciembre 2026

Diez tutoriales cortos (15–30 s) para Meta Ads con objetivo **Registros completados**. Cada uno sale en 9:16 (1080×1920) y en 1:1 (1080×1080).

- **Videos:** `CR_V01_reto_9x16.mp4`, `CR_V01_reto_1x1.mp4`, … hasta `CR_V10_perezoso_1x1.mp4`.
- **Copys:** `copys_cr_dic.md`, con 3 versiones por video y validados automáticamente.
- **Resumen y checklist:** `RESUMEN_Y_CHECKLIST.md`, con la tabla resumen y la lista “Antes de subir a Meta” de cada video.

## Cómo se hicieron

- **Keyla ilustrada** en estilo low-poly facetado, con su permiso (`src/char.py`). La boca se mueve con la voz, parpadea, tiene gestos y caras exageradas para los chistes.
- **Tono cómico para ads:** cada video tiene un remate en el gancho y gags durante los pasos (`src/anim.py`): ojos gigantes, gota de sudor, estrellitas, carteles tipo cómic, líneas de velocidad y efectos de sonido como boing, ba-dum-tss y scratch. Siempre cierra con “Registrate”, sin pedir comentarios ni etiquetas (Meta los penaliza como engagement bait).
- Hay un motor 3D experimental en `src/keyla3d.py` y `src/r3d.py`, que quedó sin usar porque se prefirió la versión ilustrada.
- **Voz en off sintética:** femenina, con Piper y el modelo `es_MX-claude-high` (licencia Apache-2.0). **No es la voz de Keyla.**
- **Música y efectos:** originales, sintetizados con `reels-diciembre/src/audio.py`. La música baja automáticamente cuando habla la voz y el audio se normaliza a -14 LUFS.
- **Subtítulos:** grandes, en voseo tico, en píldora oscura arriba, con las palabras clave en amarillo. El texto sale de la misma voz en off y queda sincronizado con la duración real de cada frase.
- **Celular:** las pantallas del registro son una **maqueta genérica** (sin marca). Hay que validarla contra el formulario real.

## Regenerar

El modelo de voz no está en el repo por su tamaño (61 MB). Para regenerar:

1. Descargá el modelo `es_MX-claude-high.onnx` y su `.onnx.json` desde `huggingface.co/rhasspy/piper-voices` (carpeta `es/es_MX/claude/high`) y guardalos en `assets/tts/`.
2. Ejecutá:

```bash
pip install piper-tts
cd src
python3 copys.py               # valida y escribe copys_cr_dic.md
python3 build.py V01 V02 V03   # renderiza (9x16 y 1x1); --fmt 9x16 para uno solo
python3 report.py              # tabla resumen + checklist
```

Los guiones (voz en off y planos) están en `src/videos.py` (V01–V03) y `src/videos2.py` (V04–V10).
