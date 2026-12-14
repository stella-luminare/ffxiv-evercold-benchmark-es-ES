# Translation guidelines

[Versión en español](translation.md)

This guide explains how the launcher, the character editor and the benchmark were translated into Spanish, and why the less obvious decisions were made. Use it to review the translation and to keep future changes consistent. The table format and how to regenerate the assets are in the [asset guide](assets.en.md).

## Principles

### Japanese is the source

Every string is translated from the Japanese. The official English, German and French versions are a control: they show what each team understood and where the English drifts from the original. Translating from the English would reproduce its liberties and its mistakes.

When the English, German and French all depart from the Japanese in the same direction, it usually means the literal reading does not work for a Western audience, so find out why before overruling them.

Example: the rating `設定変更を推奨` (“changing the settings is recommended”) is *Slightly Low* in English. In Spanish it is “Mejorable” (could be better), which keeps the Japanese meaning instead of copying the English.

### Spanish from Spain

The translation is written for readers in Spain, with the words they would use rather than calques from English. When two forms compete, the *Diccionario de la lengua española* (DLE) decides, not the resemblance to the original. Forms the DLE marks as Latin American are not used.

### Consistency

The same concept always has the same name in the launcher, the results report, the character editor and the benchmark. For example, *preset* is always “perfil”: “Perfil gráfico”, “Guardar como perfil”, “Perfil 1”.

### Length

Buttons, labels and drawn text have a fixed space. In names, titles and options, try not to exceed the English length by more than 40%. Descriptions allow more freedom.

### Order of authority

1. The official Japanese.
2. Decisions already made in this project.
3. The DLE and the RAE's *Ortografía*.
4. The official English, German and French versions.

## Spelling and typography

- **Question and exclamation marks:** always with the opening mark: “¿Crear un personaje nuevo?”.
- **Quotation marks:** angle quotes (« ») at the first level.
- **Capitalisation:** labels and options are lower case except for the first word and proper nouns, even when the English capitalises every word: “Calidad de las sombras”, not “Calidad de las Sombras”.
- **Abbreviations:** with their full stop and, where they have one, their superscript letter: “n.º”.
- **Units:** with their symbol, separated from the number by a space: loading times use “s”, not “sec”.
- **Unknown data:** when the game hides a value behind question marks (`? ? ?`), the Spanish uses “¿?”.

## Interface

### Form of address and verb forms

- The player is addressed with the informal “tú”: “Selecciona la raza y el sexo de tu personaje”.
- Instructions use the imperative: “Personaliza la apariencia de tu personaje”.
- Checkboxes and options use the infinitive: “Activar la profundidad de campo”, “Calcular la puntuación también en bucle, sin límite de FPS”.
- Buttons use the verb of the action: “Guardar”, “Restablecer”, “Cerrar”. *OK* is “Aceptar”.

### Terminology

| English original | Spanish | Reason |
| --- | --- | --- |
| *Benchmark* | Prueba de rendimiento, or simply “prueba” | The usual Spanish term. “Benchmark” only appears in brackets the first time, in the documentation. |
| *Preset* | Perfil | One term for the graphics presets and the ones the player saves. |
| *Desktop* / *Laptop* | Sobremesa / portátil | The usual names for the two kinds of computer. |
| *NPC* | PNJ | Spanish acronym for “personaje no jugador”. |
| *Frame rate* | FPS | The usual acronym in Spain: “FPS medios”, “Activar por debajo de 60 FPS”. |
| *Graphics Upscaling* | Reescalado de imagen | Describes the feature without anglicisms. |
| *Cutscenes* | Secuencias | “Secuencias cinemáticas” in the settings group. |
| *Display Settings* | Pantalla | Tabs use a short name. |

### Setting values

A value agrees in gender with the noun it grades:

- The preset is “Alto”, “Máximo” or “Estándar”.
- Model, cloud or reflection quality is “Alta”, “Máxima” or “Estándar”.
- Shadow draw distance and cast shadow count are “Máxima”, “Normal” or “Mínima”.

*Off* is translated according to what it turns off, so the option makes sense on its own: “Sin hierba” (no grass), “Sin reflejos” (no reflections), “Desactivada” (disabled).

In the results report, enabled and disabled checkboxes appear as “Sí” and “No”. The “Guardar puntuación” (Save score) button writes a text report that also includes the settings and loading times.

### Ratings

Like the official French scale, the Spanish one follows a quality axis instead of translating the English adjectives:

| Score | English original | Spanish |
| ---: | --- | --- |
| 15,000 or more | *Extremely High* | Excepcional |
| 11,000 – 14,999 | *Very High* | Excelente |
| 8,000 – 10,999 | *High* | Muy bueno |
| 6,000 – 7,999 | *Fairly High* | Bueno |
| 4,000 – 5,999 | *Standard* | Normal |
| 2,000 – 3,999 | *Slightly Low* | Mejorable |
| 1,000 – 1,999 | *Low* | Bajo |
| Under 1,000 | *Insufficient* | Insuficiente |

- “Normal” avoids confusion with the “Estándar” graphics presets.
- “Mejorable” (could be better) reflects the Japanese original, which recommends changing the settings.

The same scale appears in the text report, the launcher results panel and the final scene. [Official Evercold ratings](https://eu.finalfantasyxiv.com/benchmark/).

## Character editor

### Races and clans

The profiles of the eight races and sixteen clans were revised from the Japanese on 10 December 2026.

| English original | Spanish |
| --- | --- |
| *Midlander* / *Highlander* | Bajohyurés, bajohyuresa / altohyurés, altohyuresa |
| *Wildwood* / *Duskwight* | Silvano, silvana / crepuscular |
| *Plainsfolk* / *Dunesfolk* | Llanero, llanera / dunero, dunera |
| *Seeker of the Sun* / *Keeper of the Moon* | Clan solar / clan lunar |
| *Sea Wolf* / *Hellsguard* | Lobo de mar, loba de mar / guardabrasas |
| *Helions* / *The Lost* | Helión, heliona / errante |

- Collective headings are plural: “Bajohyureses”, “Lobos de mar”, “Heliones”.
- The selector distinguishes masculine and feminine when Spanish does: “Bajohyurés / Bajohyuresa”, “Lobo de mar / Loba de mar”.
- Some forms are shared by both genders: “Crepuscular”, “Clan solar”, “Guardabrasas”, “Errante”.
- Running text uses lower case: “el personaje predefinido bajohyurés” (the pre-made Midlander character).
- *Gender* is “sexo”: “Raza y sexo”.

### Appearance scales

As in French, the ends of a scale agree with the body part, not with the measure: “Longitud de las orejas: Cortas… Largas”, “Tamaño de las pupilas: Pequeñas… Grandes”, “Tamaño de los iris: Pequeños… Grandes”, “Estatura: Baja… Alta”. Eyes and ears are plural because both are adjusted at once.

### Classes and gear

- Classes use the Spanish name of their role: *Conjurer* is “Elementalista”, *Marauder* is “Merodeador” and *Reaper* is “Segador”.
- *Job* (ジョブ), the advanced form of a class, is “trabajo”: “Equipo exclusivo del trabajo (nivel 110)”. “Oficio” is kept for the everyday sense of a trade (“el oficio de mercenario”).
- Class groups are proper nouns and are capitalised: “Discípulos de la Guerra”, “Discípulos de la Magia”.
- The generic word for each set follows French: *Équipement* is “Equipo”, *Tenue* is “Atuendo” and *Costume* is “Traje”. Hence “Equipo de Zeid” (*Équipement de War Cloud*), but “Atuendo de Strife” (*Tenue de Strife*) and “Traje de cerdito” (*Costume de porcelet*).
- In gear sets from other games in the series, the names of characters, places and groups stay as they are in those games: “Atuendo de Strife”, “Atuendo de los Tantalus”, “Atuendo de príncipe de Lucis”. No new forms are invented.
- Brands go in apposition, without a preposition: “Equipo Garlond”.
- Characters, creatures, raids and cities take “de”: “Equipo de Genji”, “Equipo de Omega”, “Equipo de Zeid”.
- An epithet that replaces a proper name is capitalised: “Equipo del Dios Dragón” (Bahamut). In running text it stays lower case.
- Titles follow the form fans of that game know: “alta invocadora” (FFX).

## Licence agreement

The Spanish agreement is an unofficial translation of the UK agreement. It keeps its structure, numbering and formatting, and states that it is not official. The original remains available by selecting **English (UK)** in the launcher.

## Project documentation

The Spanish documentation follows the same guidelines and also uses these terms:

- “Ejecutar” (run) the mod, the launcher or the benchmark, not “abrir” (open). System windows, such as File Explorer or PowerShell, are opened with “abrir”.
- “Modificador” for the application and “modificación” for the change it applies. The English documentation uses “mod” and “patch”.
- “Prueba de rendimiento” or “prueba” for the benchmark.
- “Editor de personajes” (character editor) and “selector de equipo” (equipment selector).
- “Configuración regional” for the system locale.
- “Estado de la instalación” (installation state) for the record the mod keeps in the copy.
