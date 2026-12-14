<p align="center">
  <img src="assets/branding/banner.png" alt="FINAL FANTASY XIV: Evercold key art with the benchmark logo and the flag of Spain.">
</p>

# Spanish (ES) for the FINAL FANTASY XIV: Evercold benchmark

[README en español](README.md)

Enjoy the FINAL FANTASY XIV: Evercold benchmark in Spanish from Spain. This community mod adds **Español (ES)** to the language selector, next to the official languages, and translates everything you see on screen:

- **The launcher**, including the licence agreement and the graphics and display settings.
- **The character editor and the equipment selector**, including races, clans and outfit names.
- **The benchmark itself**, including the scoreboard labels, the final score and its rating.

On a Spanish system, the launcher starts in Spanish straight away. The other languages remain available in the selector.

![The launcher in Spanish after the benchmark: the score 16584 with the EXCEPCIONAL (Exceptional) rating, the Guardar puntuación (Save score), Cambiar ajustes (Change settings) and Iniciar (Start) buttons, and the language selector set to Español (ES).](docs/images/launcher-score.png)

![Character creation in Spanish: the Creación de personaje (Character creation) panel shows the Segador (Reaper) class, the pre-made Midlander character and the Crear personaje (Create character), Confirmar (Confirm) and Volver (Back) buttons.](docs/images/game-character-creation.jpg)

![The final scene of the benchmark in Spanish, with the Excepcional (Exceptional) rating and the TIEMPOS DE CARGA POR ESCENA (loading times per scene), 3840X2160 MÁXIMO (maximum) and PUNTUACIÓN (score) labels, with a score of 16584.](docs/images/game-score.jpg)

The changes are applied by a Windows and Linux application that works on a copy of the benchmark and leaves the original folder untouched. It also works on the Steam Deck.

## Requirements

- **Windows:** 64-bit Windows. The mod includes its own runtime. The official launcher requires .NET Framework, and the benchmark keeps its graphics requirements.
- **Linux:** an x86-64 system with glibc, Steam and Proton. The graphical wizard needs the system Python 3 with PyGObject and GTK 3; the command line does not.

The mod only supports the benchmark version listed in its manifest: before patching, it checks the size and SHA-256 hash of its 51 files.

## Install

In short: download the mod from the repository's Releases page, copy the benchmark folder as `ffxiv-evercold-bench-es-ES`, run the mod, select the copy, click **Validar carpeta** (Validate folder) and then **Aplicar modificación** (Apply modification). The guides explain every step with screenshots:

| System | Guide |
| --- | --- |
| Windows | [Using the mod on Windows](docs/windows-setup.en.md) |
| Linux and Steam Deck | [Using the mod on Linux](docs/linux-setup.en.md), with Steam and Proton |
| Any, without a window | [Using the mod from the command line](docs/command-line.en.md) |

## Update

Run the mod again, select the same copy and click **Validar carpeta**. If a newer version of the mod changes the patch or an installation was interrupted, the wizard offers **Aplicar modificación**. Do not delete the `.evercold-es-ES` folder in the copy: the mod needs it to update or resume.

## Development and assets

- [Development guide](docs/development.en.md): code layout, building, how the patch works and how to verify it.
- [Asset guide](docs/assets.en.md): where the text, graphics and fonts come from and how to regenerate them.
- [Translation guide](docs/translation.en.md): sources, terminology and translation decisions.

## Licence

The mod’s own code is distributed under the [MIT licence](LICENSE). Text and graphics derived from the benchmark, fonts and third-party components are subject to their respective terms. See the [asset credits and notices](docs/assets.en.md).

<br>

---

<p align="center">
  <br>
  <a href="https://www.youtube.com/@prima-vista"><img src="assets/branding/primavista.png" alt="Prima Vista's YouTube channel" height="40"></a>
  &nbsp;&nbsp;
  <a href="https://www.youtube.com/@stellaluminare"><img src="assets/branding/youtube.svg" alt="Stella Luminare's YouTube channel" height="40"></a>
  &nbsp;&nbsp;
  <a href="https://x.com/LuminareStella"><img src="assets/branding/x.svg" alt="Stella Luminare on X" height="40"></a>
  &nbsp;&nbsp;
  <a href="https://buymeacoffee.com/stellaluminare"><img src="assets/branding/buymeacoffee.png" alt="Support Stella Luminare's work on Buy Me a Coffee" height="40"></a>
</p>
