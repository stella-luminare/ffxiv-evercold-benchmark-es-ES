# Mod assets

[Versión en español](assets.md)

This guide describes the texts and images embedded in the mod, where each one comes from and how to regenerate them. To build and check the executable, see the [development guide](development.en.md); for the guidelines used to translate the texts, see the [translation guide](translation.en.md).

The executable embeds:

- The text catalogue.
- The RTF licence agreement.
- The wizard header.
- 34 launcher images and 16 scoreboard images.
- 12 clan headings for the character editor.
- The 8 ratings of the final scene.

Git tracks the prepared assets and their editable sources, so contributors can review or rebuild each asset. The build uses the prepared files and does not need the benchmark. To regenerate them, you need an independent copy of the Windows benchmark that matches the manifest.

## Inventory

| Directory | Contents |
| --- | --- |
| [assets/data](../assets/data/) | `catalog.json`, the three tables it is generated from and `artwork.tsv`, with the texts drawn on images. See [Strings](#strings). |
| [assets/launcher](../assets/launcher/) | 34 Spanish PNGs: nine buttons with both states in each image, three labels on the main screen and 22 labels on the results panel. |
| [assets/game/scoreboard](../assets/game/scoreboard/) | 16 Spanish PNGs: ten graphics presets, the score, loading times, two special messages, the loop-mode message and the scoreboard comma. |
| [assets/game/clan-headings](../assets/game/clan-headings/) | Twelve 1600 × 136 PNGs with the clan profile headings. Raen, Xaela, Rava and Veena retain their original artwork. |
| [assets/game/ratings](../assets/game/ratings/) | Eight 1024 × 256 PNGs with the final-scene rating, from `0.png` (“Insuficiente”) to `7.png` (“Excepcional”). |
| [assets/branding](../assets/branding/) | The wizards' header and icon and the logos in the README footer. See [Branding](#branding). |
| [assets/agreement](../assets/agreement/) | `agreement-es.txt`, the editable translation of the UK agreement dated 1 December 2026, and `agreement-es.rtf`, which preserves the document's structure and includes the notice “Traducción no oficial” (unofficial translation). |
| [assets/fonts](../assets/fonts/) | Three fonts with OFL notices and two reconstructed subsets. The generators typeset the labels with them, and the mod embeds the resulting PNGs. |
| [licenses](../licenses/) | Mono.Cecil and .NET notices. Publishing copies them to `dist/licenses/` together with the project licence as `Modificador-MIT.txt`. |

## Strings

### Tables

The tables in `assets/data` are the editable source of the texts. The first three generate `catalog.json`, from which the mod reads the sizes and SHA-256 hashes of 51 files, 342 launcher language table keys and 703 client text replacements. `artwork.tsv` feeds the image generators.

| Table | Contents |
| --- | --- |
| [manifest.tsv](../assets/data/manifest.tsv) | Name, size and SHA-256 hash of the 51 files in the supported distribution. |
| [launcher.tsv](../assets/data/launcher.tsv) | The 342 keys of the launcher's language table, with the Japanese, English, German, French, Simplified Chinese and Korean originals and the Spanish text. |
| [native.tsv](../assets/data/native.tsv) | The 703 client cells the patch replaces, 647 in `Lobby`, 32 in `Addon` and 24 in `Tribe`, with the originals in the same six languages and the Spanish text. |
| [artwork.tsv](../assets/data/artwork.tsv) | The 28 texts drawn on images: launcher buttons and labels, scoreboard labels, special messages and the loop-mode notice. Each row gives the image and its text. |

Format:

- The tables are tab-separated, with one line per record and no quoting.
- In `artwork.tsv`, `\n` separates the lines of a text.
- In `native.tsv`, the game's line break is written `<br>` and any other SeString macro as its bytes in hexadecimal between `⟨ ⟩`. Literal backslashes, tabs and line breaks are written `\\`, `\t`, `\n` and `\r`.
- Cells not listed in `native.tsv` keep the official text. In `Tribe`, column 0 is the masculine form and column 1 the feminine form.

## Images

### Launcher and scoreboard

The Spanish buttons retain the backgrounds, icons, silhouettes and states from the atlas distributed with the benchmark. To rebuild a label, the generator shapes the line with HarfBuzz, applies kerning and rasterises it with FreeType. It then recreates the lettering and shadow for each state. Font families were identified by comparing the appearance and dimensions of English, French and German labels.

| Font used in preparation | Use | Source or notice |
| --- | --- | --- |
| Noto Sans TC Bold | Six main launcher buttons | Adobe Systems Incorporated and The Noto Project Authors. [SIL Open Font License 1.1](../assets/fonts/NotoSansTC-OFL.txt) |
| Noto Sans SC Medium | Store and website buttons, language and loop labels | Adobe, as credited in the bundled notice. [SIL Open Font License 1.1](../assets/fonts/NotoSansSC-OFL.txt) |
| Source Sans Pro Regular | Both lines of “Prueba gratuita” | Adobe Systems Incorporated. [SIL Open Font License 1.1](../assets/fonts/SourceSansPro-OFL.txt) |
| Calibri Bold (`calibrib.ttf`) | “Compartir resultados” | Read from the Windows installation. |
| Microsoft JhengHei Regular (`msjh.ttc`) | Client loop-mode message | Read from the Windows installation. |
| `ScoreboardGeometric-Regular.ttf` and `event-notices.ttf` | Presets, score, loading times and special messages | Subsets reconstructed from lettering in the benchmark copy. The generators recover the outlines, advances and kerning, and compose the Spanish letters that do not appear from pieces of the same design: Ñ, Ü, Q and W on the scoreboard; J, M, Q, W, X, the accented vowels and Ñ in the messages. |

The English and French scoreboard textures provide the reference for fill, glow and transparency. The comma comes from the French texture.

The launcher results panel shares thirteen labels with the in-game scoreboard, so check both locations when changing one. The “RENDIMIENTO:” heading and the panel ratings share their design and size: each takes the letters it lacks from the other, and the accents, Ñ, Ü and Q are composed from pieces of the same design.

### Clan headings

Clan headings are drawn in textures in the Square Enix UI package. The [generator](../tools/build-clan-headings.py) reads the `Lobby` titles from the catalogue, recovers uppercase and small-cap outlines from the official textures, and measures their spacing and glow.

Letters missing from the titles are completed as follows:

- **Other official headings:** the q of “Miqo'te”, the U of “Ul'dah”, the capitals of the German and Japanese titles, and the X of “Xaela”, cut where it touches the next letter.
- **Accents and diaeresis:** copied from the French and German titles.
- **Tilde of Ñ:** drawn, because no title has one.
- **Missing large or small capital:** obtained by scaling the other.

### Final-scene ratings

The rating in the final scene is a visual effect that reads the `vfx/benchmark/texture/{language}{0-7}.atex` textures from the effects package. They use a large capital followed by small capitals, with a red (0–2), yellow (3–4) or green (5–7) glow. The [generator](../tools/build-ratings.py) takes the texts from the catalogue, separates the letters of the English, French and German textures, fits their spacing and rebuilds the glow of each colour.

Letters missing from those textures are obtained as follows:

- **Other ratings:** “Très bon” supplies the T and the è, and “Fairly high”, “Passable” and “Very high” the capitals F, P and V.
- **Small capitals P and J:** the P is the reduced capital of “Passable”, and the J comes from the thick stem of the U.
- **Other capitals:** enlarged small capitals.
- **v, k and q:** the v is the V without its swash, reduced; the k joins the stem of the l to the arms of the x, and the q adds a tail to the o.
- **Acute accents:** the grave accent of “Très”, mirrored.
- **Tilde and diaeresis:** drawn with the stroke weight.

### Branding

| File | Use |
| --- | --- |
| `banner.png` | The wizards' 928 × 280 header. It combines the launcher's main image, the benchmark logo and the Spanish flag in the top-left corner. |
| `icon.ico` and `icon.png` | Window and Windows executable icon: a red star with a blue arrow. |
| `primavista.png`, `youtube.svg`, `x.svg` and `buymeacoffee.png` | Logos in the README footer, linking to the Prima Vista, YouTube and X channels and to Stella Luminare's support page on Buy Me a Coffee. The Prima Vista logo is reduced to 136 × 160 pixels, and the Buy Me a Coffee PNG is the official logo rendered 80 pixels high. |

The [generator](../tools/build-branding.py) creates the header and the icon. The footer logos are not generated.

## Regenerate the assets

### What to run for each change

| If you change… | Run |
| --- | --- |
| `launcher.tsv` or `native.tsv` | [Catalogue](#catalogue). If the change affects a clan title or a rating, then regenerate its images. |
| A clan title | The catalogue, then `build-clan-headings.py`. |
| A rating | The catalogue, then `build-results.py` and `build-ratings.py`. |
| A launcher button or label in `artwork.tsv` | `build-buttons.py`, then `build-results.py`. |
| A scoreboard label or message in `artwork.tsv` | `build-labels.py`, then `build-results.py`. |
| `agreement-es.txt` | [Agreement](#agreement). |

Include the regenerated assets in the same change, then build and check the executable as described in the [development guide](development.en.md).

### Set up the environment

The tools run on Windows and Linux. Run the commands from the repository root. This revision was prepared with 64-bit CPython 3.14.6 and the versions pinned in [tools/requirements.txt](../tools/requirements.txt).

Create the virtual environment and set the path to **your independent copy**. You can use an already patched copy that retains `.evercold-es-ES` and the official packages in `game/sqpack`.

In PowerShell:

```powershell
python -m venv .venv
./.venv/Scripts/Activate.ps1
$copy = "$env:USERPROFILE/Downloads/ffxiv-evercold-bench-es-ES"   # replace with the path to your copy
```

In a Linux terminal:

```sh
python3 -m venv .venv
. .venv/bin/activate
copy="$HOME/Downloads/ffxiv-evercold-bench-es-ES"   # replace with the path to your copy
```

With the environment active, install the dependencies. The following commands work on both systems.

```sh
python -m pip install -r ./tools/requirements.txt
```

Some labels are composed with Calibri Bold and Microsoft JhengHei, which are looked up in `C:\Windows\Fonts`. On Linux, or if they are elsewhere, set the `EVERCOLD_FONTS` environment variable to the directory that contains them. The fonts must come from a licensed Windows installation.

### Catalogue

Edit the tables and run the generator, which only uses the Python standard library:

```sh
python ./tools/build-catalog.py --copy "$copy"
```

The generator reads the copy's official pages in all six languages and checks every original in `native.tsv`. It rejects duplicate cells, cells missing from the copy and translations identical to the English. It then writes `assets/data/catalog.json`. With the current tables, the result matches the bundled catalogue byte for byte.

### Images

First extract the originals from the copy into an empty directory. They serve as local references and are excluded from version control.

```sh
python ./tools/extract-artwork.py "$copy" ./reference-art
```

Then run the generators you need. This is the full order:

```sh
python ./tools/build-buttons.py ./reference-art --output ./assets/launcher
python ./tools/uppercase_labels.py "$copy" --output ./assets/fonts/ScoreboardGeometric-Regular.ttf
python ./tools/build-event-font.py "$copy" --output ./assets/fonts/event-notices.ttf
python ./tools/build-labels.py "$copy" --output ./assets/game/scoreboard
python ./tools/build-results.py ./reference-art ./assets/launcher "$copy"
python ./tools/build-clan-headings.py "$copy" --output ./assets/game/clan-headings
python ./tools/build-ratings.py "$copy" --output ./assets/game/ratings
python ./tools/build-branding.py "$copy"
```

| Generator | Creates |
| --- | --- |
| `build-buttons.py` | The launcher buttons and labels. |
| `uppercase_labels.py` and `build-event-font.py` | The two reconstructed fonts for the scoreboard and the messages. |
| `build-labels.py` | The scoreboard labels and messages. |
| `build-results.py` | The launcher results panel labels: “RENDIMIENTO:”, the score, the presets and the ratings. |
| `build-clan-headings.py` | The clan headings. |
| `build-ratings.py` | The final-scene ratings. |
| `build-branding.py` | The wizards' header and icon. |

How texts are fitted:

- A preset or score label that does not fit is condensed.
- The loop-mode notice shrinks down to the German size and, if it still does not fit, wraps onto two lines.
- Buttons keep the number of lines of the original.
- Every reconstructed lettering has the complete Spanish alphabet.
- If a text does not fit or uses a character the lettering lacks, such as a digit or quotation marks, the generator stops and reports the text, the missing character and the available ones.

To adjust shared spacing behaviour, see [typography.py](../tools/typography.py). Parameters specific to the game are in [uppercase_labels.py](../tools/uppercase_labels.py), [event_labels.py](../tools/event_labels.py) and [loop_label.py](../tools/loop_label.py).

### Agreement

Edit [agreement-es.txt](../assets/agreement/agreement-es.txt), keeping one line per paragraph in the same order. Then run the [script](../tools/build-agreement.py), which works with Python 3 on any system:

```sh
python tools/build-agreement.py
```

`agreement-es.rtf` acts as the template: it keeps the formatting and numbering of the UK agreement, with a single text run per paragraph. The script replaces the text of each run with the matching line and writes non-ASCII characters as RTF escapes. If the number of lines does not match the number of paragraphs, it stops without changing anything. `python tools/build-agreement.py --check` only checks that the RTF is up to date.

The RTF was originally generated from the launcher's UK agreement with the WPF RTF engine, which the launcher also uses to display it. If a future benchmark release changes the agreement's structure, that process has to be repeated.

## Origin and licences

- The original graphics and agreement come from the Square Enix benchmark. The adapted images retain elements of the originals, and both scoreboard font subsets derive from its textures.
- The [project's MIT licence](../LICENSE) covers the original code. Assets in `assets/` are outside the scope of that grant.
- The three OFL fonts retain their own notices.
- Mono.Cecil and .NET ship with their respective notices: [Mono.Cecil](../licenses/Mono.Cecil-LICENSE.txt) · [.NET](../licenses/dotnet-LICENSE.txt) · [.NET third-party notices](../licenses/dotnet-ThirdPartyNotices.txt).
