# Reels de diciembre · Keyla · Costa Rica

Diez conceptos de Reels 9:16 para Meta Ads con objetivo de registros, cada uno con dos hooks (A/B): 20 MP4.

## Carpetas
- `out/`: los 20 MP4 (1080x1920, 30 fps, H.264, sin audio).
- `covers/`: una portada PNG por video, tomada del fotograma más fuerte.
- `contact/`: una hoja de contacto por video (8 fotogramas, con guías de safe zone) y `hoja_contacto_todos.jpg` con los 20.
- `reports/`: `cumplimiento_todos.md` (revisión automática) y un JSON por video con el copy escrito, fondo y transición.
- `copys.md`: texto principal, título y descripción para cada anuncio.
- `creditos-stock.md`: origen de los fondos, los recortes y las tipografías.
- `config.json`: **BONO_MAX, CODIGO, CTA, LEGAL y FINAL_FUTBOL**. Cambiá aquí y volvé a renderizar.
- `assets/keyla/`: videos fuente de Keyla y recortes (P1 micrófono, P2 lentes, P3 vestido blanco).
- `src/`: motor (`reel.py`), fondos (`bgs.py`), props (`props.py`), conceptos (`concepts.py`) y render (`render.py`).

## Volver a renderizar
```bash
pip install pillow numpy opencv-python-headless
python3 src/render.py          # todo
python3 src/render.py 01 06    # solo esos conceptos
```
Necesita `ffmpeg`. Para rehacer los recortes de Keyla también hace falta `rembg`, pero los recortes ya están en `assets/keyla/cutouts/`.

## Estándar visual aplicado
- Easing expo-out `cubic-bezier(0.22,1,0.36,1)` e in-out `cubic-bezier(0.65,0,0.35,1)`, con duraciones de 300 a 500 ms y sin rebotes ni fades lineales.
- Textos que entran por máscara (salen desde detrás de una línea) con un stagger de 70 ms por palabra. Franjas naranja que se revelan en diagonal.
- Transiciones distintas por concepto: light leak, barrido diagonal, zoom-through, whip pan con motion blur y match cut entre poses.
- Keyla integrada: color y temperatura igualados al fondo, rim light del color del fondo, sombra de contacto, bordes suavizados y motion blur en la entrada.
- Cámara en mano sutil, LUT cálido único para la serie, grano de alrededor del 4 % y viñeta suave.
- Safe zones: todo el texto y los botones entre el 14 % superior y el 35 % inferior, verificado fotograma por fotograma.
