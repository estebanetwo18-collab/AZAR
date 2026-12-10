# Reels de diciembre · Keyla · Costa Rica

Diez conceptos de Reels 9:16 para Meta Ads con objetivo de registros, una versión por concepto (la del hook con modismo tico): 10 MP4.

## Carpetas
- `out/`: los 10 MP4 (1080x1920, 30 fps, H.264, con música y efectos originales en AAC, -14 LUFS).
- `covers/`: una portada PNG por video, tomada del fotograma más fuerte.
- `contact/`: una hoja de contacto por video (8 fotogramas, con guías de safe zone) y `hoja_contacto_todos.jpg` con los 10.
- `reports/`: `cumplimiento_todos.md` (revisión automática) y un JSON por video con el copy escrito, fondo y transición.
- `copys.md`: texto principal, título y descripción para cada anuncio.
- `creditos-stock.md`: origen de los fondos, los recortes y las tipografías.
- `config.json`: **BONO_MAX, CODIGO, CTA, LEGAL y FINAL_FUTBOL**. Cambiá aquí y volvé a renderizar.
- `assets/keyla/`: videos fuente de Keyla y recortes (P1 micrófono, P2 lentes, P3 vestido blanco).
- `src/`: motor (`reel.py`), fondos (`bgs.py`), props (`props.py`), conceptos (`concepts.py`), audio (`audio.py`) y render (`render.py`).

## Volver a renderizar
```bash
pip install pillow numpy scipy opencv-python-headless
python3 src/render.py          # todo
python3 src/render.py 01 06    # solo esos conceptos
```
Necesita `ffmpeg`. Para rehacer los recortes de Keyla también hace falta `rembg`, pero los recortes ya están en `assets/keyla/cutouts/`.

## Versión 4 (2026-12-09)
- **Una sola versión por concepto**, la del hook con modismo: 01A, 02B, 03B, 04B ("MAE, ¿YA VISTE LO / QUE TE GUARDÉ?"), 05B, 06A ("MAE, REGISTRATE / EN 3 PASOS"), 07B, 08A, 09B y 10A. La elección está en `ELEGIDA`, en `src/render.py`.
- **Textos que se salían, corregidos:** los titulares alineados a la derecha (05 y 08) se movieron hacia adentro, el titular del 02 se achicó para no tapar la cara, el precio de las etiquetas se ajusta solo al ancho de la tarjeta (".000" ya no se sale), el subtítulo de la razón 2 del 07 cabe en su tarjeta y "EN VIVO" del 09 ya no queda bajo el notch del teléfono.
- **Revisión de safe zone más estricta:** ahora tiene en cuenta el zoom de cámara y ya no deja pasar 30 px de tolerancia. Los titulares tienen un ancho máximo de 860 px.

## Versión 3 (2026-12-08)
- **Tipografía:** Montserrat Black Italic en mayúsculas, como el reel de referencia de Keyla. La primera línea va sobre una caja naranja ajustada y el resto en blanco con sombra oscura.
- **Sin palabras sensibles:** nada de "casino", apuestas, juego, giros, suerte, etc. en pantalla ni en los copys (se verifica en la revisión automática). El concepto 4 ya no usa tragamonedas.
- **Sin "18+" ni "Aplican T&C" en los videos** (pedido del cliente). El cierre queda así: REGISTRATE y CÓDIGO: PURAVIDAA205. "Jugá con responsabilidad" también se quitó a pedido del cliente; para volver a mostrarlo, escribilo en `LEGAL` en `config.json`.
- **Música y efectos de sonido** originales (ver `creditos-stock.md`).
- **Elementos nuevos, con una mezcla distinta por concepto:**

  | Concepto | Elementos |
  |---|---|
  | 01 | La gift card sale volando de la caja de regalo, con confeti |
  | 02 | Titular neón, estelas de luz y etiqueta de precio neón |
  | 03 | Conteo 3-2-1 en contorno, confeti y monto en panel de vidrio |
  | 04 | Tres regalos que se sacuden; el del medio se abre y sale la gift card |
  | 05 | Esferas y regalos flotando en profundidad, con el monto sobre vidrio |
  | 06 | App paso a paso |
  | 07 | Tarjetas de vidrio numeradas |
  | 08 | Titular en contorno, regalos flotando y etiqueta neón |
  | 09 | Estelas de luz de estadio, etiqueta neón y público |
  | 10 | Cortes al ritmo, titulares neón y confeti |

- **Safe zones para pauta:** el texto queda entre el 14 % superior y el 35 % inferior, y dentro de un margen lateral del 6 %. Se verifica fotograma por fotograma.

## Estándar visual aplicado
- Easing expo-out `cubic-bezier(0.22,1,0.36,1)` e in-out `cubic-bezier(0.65,0,0.35,1)`, con duraciones de 300 a 500 ms y sin rebotes ni fades lineales.
- Textos que entran por máscara (salen desde detrás de una línea) con un stagger de 70 ms por palabra. Franjas naranja que se revelan en diagonal.
- Transiciones distintas por concepto: light leak, barrido diagonal, zoom-through, whip pan con motion blur y match cut entre poses.
- Keyla integrada: color y temperatura igualados al fondo, rim light del color del fondo, sombra de contacto, bordes suavizados y motion blur en la entrada.
- Cámara en mano sutil, LUT cálido único para la serie, grano de alrededor del 4 % y viñeta suave.
- Safe zones: todo el texto y los botones entre el 14 % superior y el 35 % inferior, con márgenes laterales del 6 %, verificado fotograma por fotograma.
