<p align="center">
  <img src="assets/branding/banner.png" alt="Imagen principal de FINAL FANTASY XIV: Evercold con el logotipo de la prueba de rendimiento y la bandera de España.">
</p>

# Español (ES) para la prueba de rendimiento de FINAL FANTASY XIV: Evercold

[English README](README.en.md)

Disfruta de la prueba de rendimiento (benchmark) de FINAL FANTASY XIV: Evercold en español de España. Esta modificación de la comunidad añade **Español (ES)** al selector de idiomas, junto a los idiomas oficiales, y traduce todo lo que se ve en pantalla:

- **El lanzador**, con el acuerdo de licencia y los ajustes gráficos y de pantalla.
- **El editor de personajes y el selector de equipo**, con las razas, los clanes y los nombres de los conjuntos.
- **La prueba**, con los rótulos del marcador, la puntuación final y su valoración.

Si el sistema está en español, el lanzador arranca directamente en ese idioma. Los demás siguen disponibles en el selector.

![El lanzador en español tras la prueba: la puntuación 16584 con la valoración «EXCEPCIONAL», los botones «Guardar puntuación», «Cambiar ajustes» e «Iniciar» y el selector de idioma en «Español (ES)».](docs/images/launcher-score.png)

![El editor de personajes en español: el panel «Creación de personaje» muestra la clase Segador, el personaje predefinido bajohyurés y los botones «Crear personaje», «Confirmar» y «Volver».](docs/images/game-character-creation.jpg)

![La escena final de la prueba en español, con la valoración «Excepcional» y los rótulos «TIEMPOS DE CARGA POR ESCENA», «3840X2160 MÁXIMO» y «PUNTUACIÓN», con 16584 puntos.](docs/images/game-score.jpg)

Las modificaciones se aplican mediante una aplicación para Windows y Linux que trabaja sobre una copia de la prueba y deja intacta la carpeta original. Funciona también en la Steam Deck.

## Requisitos

- **Windows:** Windows de 64 bits. El modificador incluye su propio entorno de ejecución. El lanzador oficial necesita .NET Framework y la prueba mantiene sus requisitos gráficos.
- **Linux:** un sistema x86-64 con glibc, Steam y Proton. El asistente gráfico necesita el Python 3 del sistema con PyGObject y GTK 3; la línea de comandos no.

El modificador solo admite la versión de la prueba que recoge su manifiesto: antes de aplicar la modificación, comprueba el tamaño y el SHA-256 de sus 51 archivos.

## Instalar

En resumen: descarga el modificador de la página de versiones (*Releases*) del repositorio, haz una copia de la carpeta de la prueba con el nombre `ffxiv-evercold-bench-es-ES`, ejecuta el modificador, elige la copia, pulsa **Validar carpeta** y después **Aplicar modificación**. Las guías explican cada paso con capturas:

| Sistema | Guía |
| --- | --- |
| Windows | [Usar el modificador en Windows](docs/windows-setup.md) |
| Linux y Steam Deck | [Usar el modificador en Linux](docs/linux-setup.md), con Steam y Proton |
| Cualquiera, sin ventana | [Usar el modificador desde la línea de comandos](docs/command-line.md) |

## Actualizar

Vuelve a ejecutar el modificador, elige la misma copia y pulsa **Validar carpeta**. Si la nueva versión del modificador cambia la modificación o una instalación quedó a medias, el asistente ofrece **Aplicar modificación**. No borres la carpeta `.evercold-es-ES` de la copia: el modificador la necesita para actualizar o reanudar.

## Desarrollo y recursos

- [Guía de desarrollo](docs/development.md): organización del código, compilación, funcionamiento de la modificación y comprobaciones.
- [Guía de recursos](docs/assets.md): procedencia de los textos, gráficos y fuentes e instrucciones para regenerarlos.
- [Criterios de traducción](docs/translation.md): fuentes, terminología y decisiones de la traducción.

## Licencia

El código propio del modificador se distribuye bajo la [licencia MIT](LICENSE). Los textos y gráficos procedentes de la prueba, las tipografías y los componentes de terceros se rigen por sus condiciones respectivas. Consulta los [créditos y avisos de los recursos](docs/assets.md).

<br>

---

<p align="center">
  <br>
  <a href="https://www.youtube.com/@prima-vista"><img src="assets/branding/primavista.png" alt="Canal de YouTube de Prima Vista" height="40"></a>
  &nbsp;&nbsp;
  <a href="https://www.youtube.com/@stellaluminare"><img src="assets/branding/youtube.svg" alt="Canal de YouTube de Stella Luminare" height="40"></a>
  &nbsp;&nbsp;
  <a href="https://x.com/LuminareStella"><img src="assets/branding/x.svg" alt="Stella Luminare en X" height="40"></a>
  &nbsp;&nbsp;
  <a href="https://buymeacoffee.com/stellaluminare"><img src="assets/branding/buymeacoffee.png" alt="Apoya el trabajo de Stella Luminare en Buy Me a Coffee" height="40"></a>
</p>
