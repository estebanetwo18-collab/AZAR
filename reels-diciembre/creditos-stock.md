# Créditos de fondos y material

**No se usó material de stock** (ni Pexels, ni Pixabay, ni ningún banco de imágenes). Los 10 fondos están hechos por código en `src/bgs.py`, con capas de profundidad (lejana, media y cercana), push-in lento, parallax y partículas. El único fondo con base fotográfica es el de la selva (concepto 2), que sale del material entregado por la agencia.

| Reel | Fondo | Origen | Licencia |
|---|---|---|---|
| 01 Regalo | Bokeh de luces navideñas cálidas | Código (`BokehNavidad`) | Propio |
| 02 Extra | Selva nocturna con luciérnagas y guirnaldas | Foto de selva del video de la agencia `Keyla_Anim_Selva_PuraVida_9x16.mp4` (Keyla y texto retirados con inpainting) + guirnaldas, luciérnagas y hojas por código (`SelvaNoche`) | Material entregado por el cliente |
| 03 Cerrá el año | Cielo nocturno con fuegos artificiales dorados, skyline y bruma | Código (`Fuegos`) | Propio |
| 04 Girá | Estudio negro con neón morado y naranja, piso reflectante | Código (`EstudioNeon`) | Propio |
| 05 Para vos | Luz volumétrica naranja con polvo flotando | Código (`Volumetrica`) | Propio |
| 06 Tutorial | Grafito texturizado con luz lateral | Código (`Grafito`) | Propio |
| 07 3 razones | Lounge de mármol oscuro con detalles dorados | Código (`Marmol`) | Propio |
| 08 Pura vida | Playa al atardecer con palmeras y luces de fiesta | Código (`PlayaAtardecer`) | Propio |
| 09 La final | Estadio de noche con reflectores y bruma (sin escudos ni marcas) | Código (`Estadio`) | Propio |
| 10 De una | Terraza nocturna con ciudad desenfocada | Código (`Terraza`) | Propio |

## Keyla
- Los recortes salen de fotogramas de los videos entregados por el cliente: `Keyla_Anim_AlgoParaVos_9x16.mp4` (P1, micrófono), `Keyla_Anim_Casino_AJugarMae_9x16.mp4` (P2, lentes) y `Keyla_Anim_Selva_PuraVida_9x16.mp4` (P3, vestido blanco).
- La separación del fondo se hizo con remoción automática (rembg). No se generó ni se alteró su cara ni su cuerpo con IA.
- Se descartó `23_11keylaruleta_cr.mp4` como material de Keyla: el micrófono tiene el logo de la marca, trae texto encima y la resolución es baja. Desde v3 se usa solo como **referencia de tipografía** (Montserrat Black Italic); ningún fotograma de ese video aparece en los reels.
- Se descartó `keyydiegovid_cr`: aparece otra persona y el logo.

## Tipografías (SIL Open Font License, uso comercial permitido)
- **Montserrat Black / ExtraBold Italic** para titulares, montos, botones y legal, igual que el reel de referencia de Keyla (pedido del cliente, 2026-12-08). Montserrat regular para las pantallas de la app simulada. Anton y Bebas Neue quedan en `assets/fonts/` sin uso. Todas descargadas del repositorio oficial de Google Fonts (`github.com/google/fonts`).

## Audio
- **Música y efectos 100 % originales**, sintetizados por código en `src/audio.py` (bombo, caja, palmas, cascabeles, marimba, campanitas, bajo y colchón armónico; whoosh, swish, whip, riser, pop, ticks del conteo, ding, destellos, fuegos y público). No se usó ningún sample, loop ni canción con derechos.
- Tres pistas: `dembow` (96 bpm, conceptos 2, 4, 9 y 10), `tropical` (110 bpm, conceptos 5, 6 y 8) y `pop` navideño (118 bpm, conceptos 1, 3 y 7). Cada variante usa una semilla distinta para la melodía.
- Los efectos están sincronizados con la animación (apertura de la caja, giro y frenado de la tragamonedas, conteo del monto, cortes, CTA). Mezcla con ducking suave y normalizada a -14 LUFS, AAC 192 kbps a 48 kHz.
- Si preferís música de la biblioteca de Meta, podés reemplazar la pista en Ads Manager; los efectos se perderían.
