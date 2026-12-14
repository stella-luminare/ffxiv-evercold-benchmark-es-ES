# Recursos del modificador

[English version](assets.en.md)

Esta guía describe los textos y las imágenes que incorpora el modificador, de dónde sale cada uno y cómo se regeneran. Para compilar y comprobar el ejecutable, consulta la [guía de desarrollo](development.md), y para los criterios con los que se han traducido los textos, la [guía de traducción](translation.md).

El ejecutable incorpora:

- El catálogo de textos.
- El acuerdo de licencia en RTF.
- La cabecera de los asistentes.
- 34 imágenes del lanzador y 16 del marcador.
- 12 encabezados de clan del editor de personajes.
- Las 8 valoraciones de la escena final.

Git guarda los recursos ya preparados y sus fuentes editables, para que se pueda revisar o reconstruir cada recurso. La compilación usa los archivos preparados y no necesita la prueba. Para regenerarlos hace falta una copia independiente de la prueba para Windows que coincida con el manifiesto.

## Inventario

| Carpeta | Contenido |
| --- | --- |
| [assets/data](../assets/data/) | `catalog.json`, las tres tablas de las que se genera y `artwork.tsv`, con los textos dibujados en imágenes. Consulta [Textos](#textos). |
| [assets/launcher](../assets/launcher/) | 34 PNG en español: nueve botones con ambos estados en cada imagen, tres etiquetas de la pantalla principal y 22 rótulos del panel de resultados. |
| [assets/game/scoreboard](../assets/game/scoreboard/) | 16 PNG en español: diez perfiles gráficos, la puntuación, los tiempos de carga, dos avisos especiales, el aviso del modo en bucle y la coma del marcador. |
| [assets/game/clan-headings](../assets/game/clan-headings/) | 12 PNG de 1600 × 136 píxeles con los encabezados de las fichas de clan. Raen, Xaela, Rava y Veena se muestran con sus gráficos originales. |
| [assets/game/ratings](../assets/game/ratings/) | 8 PNG de 1024 × 256 píxeles con la valoración de la escena final, de `0.png` («Insuficiente») a `7.png` («Excepcional»). |
| [assets/branding](../assets/branding/) | La cabecera y el icono de los asistentes y los logotipos del pie de los README. Consulta [Identidad visual](#identidad-visual). |
| [assets/agreement](../assets/agreement/) | `agreement-es.txt`, la traducción editable del acuerdo británico del 1 de diciembre de 2026, y `agreement-es.rtf`, que conserva la estructura del documento y muestra la mención «Traducción no oficial». |
| [assets/fonts](../assets/fonts/) | Tres fuentes con avisos OFL y dos subconjuntos reconstruidos. Los generadores componen los rótulos con ellas y el modificador incorpora los PNG resultantes. |
| [licenses](../licenses/) | Avisos de Mono.Cecil y de .NET. La publicación los copia a `dist/licenses/` junto con la licencia del proyecto, `Modificador-MIT.txt`. |

## Textos

### Tablas

Las tablas de `assets/data` son la fuente editable de los textos. Las tres primeras generan `catalog.json`, del que el modificador lee los tamaños y SHA-256 de 51 archivos, 342 claves de la tabla de idioma del lanzador y 703 sustituciones de celdas del cliente. `artwork.tsv` alimenta los generadores de imágenes.

| Tabla | Contenido |
| --- | --- |
| [manifest.tsv](../assets/data/manifest.tsv) | Nombre, tamaño y SHA-256 de los 51 archivos de la distribución compatible. |
| [launcher.tsv](../assets/data/launcher.tsv) | Las 342 claves de la tabla de idioma del lanzador, con los originales en japonés, inglés, alemán, francés, chino simplificado y coreano y el texto español. |
| [native.tsv](../assets/data/native.tsv) | Las 703 celdas del cliente que se sustituyen, 647 de `Lobby`, 32 de `Addon` y 24 de `Tribe`, con los originales en los mismos seis idiomas y el español. |
| [artwork.tsv](../assets/data/artwork.tsv) | Los 28 textos dibujados en imágenes: botones y etiquetas del lanzador, rótulos del marcador, avisos especiales y aviso del modo en bucle. Cada fila indica la imagen y su texto. |

Formato:

- Las tablas usan tabuladores como separador, una línea por registro y ninguna comilla.
- En `artwork.tsv`, `\n` separa las líneas de un texto.
- En `native.tsv`, el salto de línea del juego se escribe `<br>`, y las demás macros del formato SeString, con sus bytes en hexadecimal entre `⟨ ⟩`. La barra invertida, el tabulador y los saltos de línea literales se escriben `\\`, `\t`, `\n` y `\r`.
- Las celdas que no figuran en `native.tsv` conservan el texto oficial. En `Tribe`, la columna 0 es el masculino y la 1, el femenino.

## Imágenes

### Lanzador y marcador

Los botones españoles conservan los fondos, iconos, siluetas y estados del atlas distribuido con la prueba. Para reconstruir una inscripción, el generador compone la línea con HarfBuzz, aplica el ajuste entre pares de letras y la rasteriza con FreeType. Después reproduce la tinta y la sombra sobre cada estado. Las familias se identificaron por comparación visual y por las medidas de las inscripciones inglesas, francesas y alemanas.

| Fuente de preparación | Uso | Procedencia o aviso |
| --- | --- | --- |
| Noto Sans TC Bold | Seis botones principales del lanzador | Adobe Systems Incorporated y The Noto Project Authors. [SIL Open Font License 1.1](../assets/fonts/NotoSansTC-OFL.txt) |
| Noto Sans SC Medium | Tienda, web y etiquetas de idioma y bucle del lanzador | Adobe, según el aviso incluido. [SIL Open Font License 1.1](../assets/fonts/NotoSansSC-OFL.txt) |
| Source Sans Pro Regular | Las dos líneas de «Prueba gratuita» | Adobe Systems Incorporated. [SIL Open Font License 1.1](../assets/fonts/SourceSansPro-OFL.txt) |
| Calibri Bold (`calibrib.ttf`) | «Compartir resultados» | Se lee de la instalación de Windows. |
| Microsoft JhengHei Regular (`msjh.ttc`) | Aviso del modo en bucle del cliente | Se lee de la instalación de Windows. |
| `ScoreboardGeometric-Regular.ttf` y `event-notices.ttf` | Perfiles, puntuación, tiempos de carga y avisos especiales | Subconjuntos reconstruidos a partir de las inscripciones de la copia. Los generadores obtienen los contornos, avances y ajustes entre pares, y componen con piezas del mismo diseño las letras españolas que no aparecen: Ñ, Ü, Q y W en el marcador; J, M, Q, W, X, las vocales con tilde y Ñ en los avisos. |

Las texturas inglesas y francesas del marcador sirven de referencia para el relleno, el halo y su transparencia. La coma se toma del recurso francés.

El panel de resultados del lanzador comparte trece inscripciones con el marcador del juego, así que, al cambiar una, hay que comprobar los dos sitios. El titular «RENDIMIENTO:» y las valoraciones del panel comparten diseño y tamaño: cada uno toma del otro las letras que le faltan, y las tildes, la Ñ, la Ü y la Q se componen con piezas del mismo diseño.

### Encabezados de clan

Los encabezados de clan se dibujan en texturas del paquete de interfaz de Square Enix. El [generador](../tools/build-clan-headings.py) lee los títulos de la columna correspondiente de `Lobby` en el catálogo, recupera los contornos de las mayúsculas y versalitas de las texturas oficiales y mide el espaciado y el halo.

Las letras que no aparecen en los títulos se completan así:

- **Otros encabezados oficiales:** la q de «Miqo'te», la U de «Ul'dah», las mayúsculas de los títulos alemanes y japoneses y la X de «Xaela», separada de la letra con la que se toca.
- **Tildes y diéresis:** se copian de los títulos franceses y alemanes.
- **Virgulilla:** se dibuja, porque ningún título la tiene.
- **Mayúscula o versalita ausente:** se obtiene escalando la otra.

### Valoraciones de la escena final

La valoración de la escena final es un efecto visual que lee las texturas `vfx/benchmark/texture/{idioma}{0-7}.atex` del paquete de efectos. Usan una mayúscula seguida de versalitas con un halo rojo (0–2), amarillo (3–4) o verde (5–7). El [generador](../tools/build-ratings.py) toma los textos del catálogo, separa las letras de las texturas en inglés, francés y alemán, ajusta su espaciado y reconstruye el halo de cada color.

Las letras que no aparecen en esas texturas se obtienen así:

- **Otras valoraciones:** «Très bon» aporta la T y la è, y «Fairly high», «Passable» y «Very high», las mayúsculas F, P y V.
- **Versalitas P y J:** la P es la mayúscula de «Passable» reducida, y la J se obtiene del asta gruesa de la U.
- **Demás mayúsculas:** versalitas ampliadas.
- **v, k y q:** la v es la V sin su adorno, reducida; la k une el asta de la l con los brazos de la x, y la q añade una cola a la o.
- **Tildes:** el acento grave de «Très», reflejado.
- **Virgulilla y diéresis:** se dibujan con el grosor del trazo.

### Identidad visual

| Archivo | Uso |
| --- | --- |
| `banner.png` | Cabecera de los asistentes, de 928 × 280 píxeles. Combina la imagen principal del lanzador, el logotipo de la prueba y la bandera de España en la esquina superior izquierda. |
| `icon.ico` e `icon.png` | Icono de la ventana y del ejecutable de Windows: una estrella roja con una flecha azul. |
| `primavista.png`, `youtube.svg`, `x.svg` y `buymeacoffee.png` | Logotipos del pie de los README, que enlazan con los canales de Prima Vista, YouTube y X y con la página de apoyo de Stella Luminare en Buy Me a Coffee. El de Prima Vista está reducido a 136 × 160 píxeles, y el de Buy Me a Coffee es el logotipo oficial convertido a 80 píxeles de alto. |

El [generador](../tools/build-branding.py) crea la cabecera y el icono. Los logotipos del pie no se generan.

## Regenerar los recursos

### Qué ejecutar según el cambio

| Si cambias… | Ejecuta |
| --- | --- |
| `launcher.tsv` o `native.tsv` | [Catálogo](#catálogo). Si el cambio afecta a un título de clan o a una valoración, regenera después sus imágenes. |
| Un título de clan | Catálogo y después `build-clan-headings.py`. |
| Una valoración | Catálogo y después `build-results.py` y `build-ratings.py`. |
| Un botón o una etiqueta del lanzador en `artwork.tsv` | `build-buttons.py` y después `build-results.py`. |
| Un rótulo del marcador o un aviso en `artwork.tsv` | `build-labels.py` y después `build-results.py`. |
| `agreement-es.txt` | [Acuerdo](#acuerdo). |

Incluye en el mismo cambio los recursos regenerados y, después, compila y comprueba el ejecutable como se explica en la [guía de desarrollo](development.md).

### Preparar el entorno

Las herramientas funcionan en Windows y en Linux. Ejecuta los comandos desde la raíz del repositorio. Para esta revisión se usó CPython 3.14.6 x64 con las versiones fijadas en [tools/requirements.txt](../tools/requirements.txt).

Crea el entorno virtual y define la ruta de **tu copia independiente**. Puede ser una copia ya modificada si conserva `.evercold-es-ES` y los paquetes oficiales en `game/sqpack`.

En PowerShell:

```powershell
python -m venv .venv
./.venv/Scripts/Activate.ps1
$copia = "$env:USERPROFILE/Downloads/ffxiv-evercold-bench-es-ES"   # sustituye por la ruta de tu copia
```

En una terminal de Linux:

```sh
python3 -m venv .venv
. .venv/bin/activate
copia="$HOME/Descargas/ffxiv-evercold-bench-es-ES"   # sustituye por la ruta de tu copia
```

Con el entorno activado, instala las dependencias. Los comandos siguientes sirven en ambos sistemas.

```sh
python -m pip install -r ./tools/requirements.txt
```

Algunos rótulos se componen con Calibri Bold y Microsoft JhengHei, que se buscan en `C:\Windows\Fonts`. En Linux, o si están en otro lugar, define la variable de entorno `EVERCOLD_FONTS` con el directorio que las contiene. Las fuentes deben proceder de una instalación de Windows con licencia.

### Catálogo

Edita las tablas y ejecuta el generador, que solo usa la biblioteca estándar de Python:

```sh
python ./tools/build-catalog.py --copy "$copia"
```

El generador lee las páginas oficiales de la copia en los seis idiomas y comprueba cada original de `native.tsv`. Rechaza celdas duplicadas, celdas que no existan en la copia y traducciones idénticas al inglés. Después escribe `assets/data/catalog.json`. Con las tablas actuales, el resultado coincide byte a byte con el catálogo incluido.

### Imágenes

Primero extrae los originales de la copia en un directorio vacío. Sirven de referencia local y quedan fuera del control de versiones.

```sh
python ./tools/extract-artwork.py "$copia" ./reference-art
```

Después ejecuta los generadores que necesites. Este es el orden completo:

```sh
python ./tools/build-buttons.py ./reference-art --output ./assets/launcher
python ./tools/uppercase_labels.py "$copia" --output ./assets/fonts/ScoreboardGeometric-Regular.ttf
python ./tools/build-event-font.py "$copia" --output ./assets/fonts/event-notices.ttf
python ./tools/build-labels.py "$copia" --output ./assets/game/scoreboard
python ./tools/build-results.py ./reference-art ./assets/launcher "$copia"
python ./tools/build-clan-headings.py "$copia" --output ./assets/game/clan-headings
python ./tools/build-ratings.py "$copia" --output ./assets/game/ratings
python ./tools/build-branding.py "$copia"
```

| Generador | Crea |
| --- | --- |
| `build-buttons.py` | Los botones y etiquetas del lanzador. |
| `uppercase_labels.py` y `build-event-font.py` | Las dos fuentes reconstruidas del marcador y de los avisos. |
| `build-labels.py` | Los rótulos del marcador y los avisos. |
| `build-results.py` | Los rótulos del panel de resultados del lanzador: «RENDIMIENTO:», la puntuación, los perfiles y las valoraciones. |
| `build-clan-headings.py` | Los encabezados de clan. |
| `build-ratings.py` | Las valoraciones de la escena final. |
| `build-branding.py` | La cabecera y el icono de los asistentes. |

Cómo se ajustan los textos:

- Si un perfil o la puntuación no caben, se estrechan.
- El aviso del modo en bucle reduce el tamaño hasta el del alemán y, si aún no cabe, se divide en dos líneas.
- Los botones mantienen el número de líneas del original.
- Todas las inscripciones reconstruidas tienen el alfabeto español completo.
- Si un texto no cabe o lleva un signo que la inscripción no tiene, como una cifra o unas comillas, el generador se detiene e indica el texto, el signo que falta y los disponibles.

Para ajustar el espaciado común, consulta [typography.py](../tools/typography.py). Los parámetros específicos del juego están en [uppercase_labels.py](../tools/uppercase_labels.py), [event_labels.py](../tools/event_labels.py) y [loop_label.py](../tools/loop_label.py).

### Acuerdo

Edita [agreement-es.txt](../assets/agreement/agreement-es.txt) con una línea por párrafo y en el mismo orden. Después ejecuta el [script](../tools/build-agreement.py), que funciona con Python 3 en cualquier sistema:

```sh
python tools/build-agreement.py
```

`agreement-es.rtf` sirve de plantilla: conserva el formato y la numeración del acuerdo británico, con un único bloque de texto por párrafo. El script sustituye el texto de cada bloque por la línea correspondiente y escribe los caracteres no ASCII con los escapes de RTF. Si el número de líneas no coincide con el de párrafos, se detiene sin modificar nada. `python tools/build-agreement.py --check` solo comprueba que el RTF está al día.

El RTF se generó en su momento desde el acuerdo británico del lanzador con el motor RTF de WPF, el mismo que usa el lanzador para mostrarlo. Si una versión futura de la prueba cambia la estructura del acuerdo, habrá que repetir ese proceso.

## Procedencia y licencias

- Los gráficos y el acuerdo de origen pertenecen a la prueba de rendimiento de Square Enix. Las imágenes adaptadas conservan elementos del original, y los dos subconjuntos del marcador proceden de sus texturas.
- La [licencia MIT del proyecto](../LICENSE) se aplica al código propio. Los recursos de `assets/` quedan fuera de esa concesión.
- Las tres fuentes bajo OFL conservan sus propios avisos.
- Mono.Cecil y .NET se distribuyen con sus respectivos textos: [Mono.Cecil](../licenses/Mono.Cecil-LICENSE.txt) · [.NET](../licenses/dotnet-LICENSE.txt) · [Componentes de terceros de .NET](../licenses/dotnet-ThirdPartyNotices.txt).
