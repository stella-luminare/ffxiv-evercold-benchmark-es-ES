# Criterios de traducción

[English version](translation.en.md)

Esta guía explica cómo se ha traducido al español el lanzador, el editor de personajes y la prueba, y por qué se han tomado las decisiones que no son evidentes. Sirve para revisar la traducción y para que los cambios futuros mantengan la misma línea. El formato de las tablas y cómo se regeneran los recursos están en la [guía de recursos](assets.md).

## Principios

### El japonés es la fuente

Cada texto se traduce del japonés. El inglés, el alemán y el francés oficiales sirven de control: muestran qué entendió cada equipo y dónde el inglés se aleja del original. Traducir del inglés reproduciría sus licencias y sus errores.

Cuando el inglés, el alemán y el francés se apartan del japonés en la misma dirección, es señal de que el literal no funciona en Occidente, y conviene averiguar por qué antes de desoírlos.

Ejemplo: la valoración `設定変更を推奨` («se recomienda cambiar los ajustes») es *Slightly Low* en inglés. En español es «Mejorable», que conserva el sentido japonés en vez de calcar el inglés.

### Castellano de España

La traducción está escrita para un lector de España, con las palabras que usaría ese lector y no con calcos del inglés. Ante la duda entre dos formas, decide el *Diccionario de la lengua española* (DLE), no el parecido con el original. No se usan formas que el DLE marca como propias de América.

### Coherencia

Un mismo concepto se nombra siempre igual en el lanzador, el informe de resultados, el editor de personajes y la prueba. Por ejemplo, *preset* es siempre «perfil»: «Perfil gráfico», «Guardar como perfil», «Perfil 1».

### Longitud

Los botones, las etiquetas y los rótulos tienen un espacio fijo. En nombres, títulos y opciones, procura no superar en más de un 40 % la longitud del inglés. En las descripciones hay más libertad.

### Orden de autoridad

1. El japonés oficial.
2. Las decisiones ya tomadas en este proyecto.
3. El DLE y la *Ortografía* de la RAE.
4. Las versiones oficiales en inglés, alemán y francés.

## Ortografía y tipografía

- **Interrogación y exclamación:** siempre con el signo de apertura: «¿Crear un personaje nuevo?».
- **Comillas:** angulares (« ») en primer nivel.
- **Mayúsculas:** los rótulos y las opciones van en minúscula salvo la primera palabra y los nombres propios, aunque el inglés ponga mayúscula a cada palabra: «Calidad de las sombras», no «Calidad de las Sombras».
- **Abreviaturas:** con su punto y, si lo tienen, su volado: «n.º».
- **Unidades:** con su símbolo y separadas del número por un espacio: los tiempos de carga usan «s», no «sec».
- **Dato desconocido:** cuando el juego oculta un dato con signos de interrogación (`? ? ?`), el español usa «¿?».

## Interfaz

### Trato y forma verbal

- Se tutea al jugador: «Selecciona la raza y el sexo de tu personaje».
- Las instrucciones van en imperativo: «Personaliza la apariencia de tu personaje».
- Las casillas y opciones van en infinitivo: «Activar la profundidad de campo», «Calcular la puntuación también en bucle, sin límite de FPS».
- Los botones usan el verbo de la acción: «Guardar», «Restablecer», «Cerrar». *OK* es «Aceptar».

### Terminología

| Original inglés | Español | Motivo |
| --- | --- | --- |
| *Benchmark* | Prueba de rendimiento, o simplemente «prueba» | Término castellano corriente. «Benchmark» solo aparece entre paréntesis la primera vez, en la documentación. |
| *Preset* | Perfil | Un solo término para los perfiles gráficos y los guardados por el jugador. |
| *Desktop* / *Laptop* | Sobremesa / portátil | Los nombres habituales de los dos tipos de ordenador. |
| *NPC* | PNJ | Sigla castellana de «personaje no jugador». |
| *Frame rate* | FPS | Sigla habitual en España: «FPS medios», «Activar por debajo de 60 FPS». |
| *Graphics Upscaling* | Reescalado de imagen | Describe la función sin anglicismos. |
| *Cutscenes* | Secuencias | «Secuencias cinemáticas» en el grupo de ajustes. |
| *Display Settings* | Pantalla | Las pestañas usan un nombre corto. |

### Valores de los ajustes

El género de un valor sigue al sustantivo que gradúa:

- El perfil es «Alto», «Máximo» o «Estándar».
- La calidad de los modelos, la de las nubes o la de los reflejos es «Alta», «Máxima» o «Estándar».
- La distancia de dibujado de las sombras y la cantidad de sombras proyectadas son «Máxima», «Normal» o «Mínima».

*Off* se traduce según lo que desactiva, para que la opción se entienda sola: «Sin hierba», «Sin reflejos», «Desactivada».

En el informe de resultados, las casillas activadas y desactivadas aparecen como «Sí» y «No». El botón «Guardar puntuación» genera un informe de texto que incluye también los ajustes y los tiempos de carga.

### Valoraciones

La escala sigue un eje de calidad, como la francesa oficial, en lugar de traducir los adjetivos ingleses:

| Puntuación | Original inglés | Español |
| ---: | --- | --- |
| 15 000 o más | *Extremely High* | Excepcional |
| 11 000 – 14 999 | *Very High* | Excelente |
| 8000 – 10 999 | *High* | Muy bueno |
| 6000 – 7999 | *Fairly High* | Bueno |
| 4000 – 5999 | *Standard* | Normal |
| 2000 – 3999 | *Slightly Low* | Mejorable |
| 1000 – 1999 | *Low* | Bajo |
| Menos de 1000 | *Insufficient* | Insuficiente |

- «Normal» evita confundir la valoración con los perfiles gráficos «Estándar».
- «Mejorable» recoge el sentido del original japonés, que recomienda cambiar los ajustes.

La misma escala aparece en el informe de texto, en el panel de resultados del lanzador y en la escena final. [Escala oficial de Evercold](https://eu.finalfantasyxiv.com/benchmark/).

## Editor de personajes

### Razas y clanes

Las fichas de las ocho razas y los dieciséis clanes se revisaron desde el japonés el 10 de diciembre de 2026.

| Original inglés | Español |
| --- | --- |
| *Midlander* / *Highlander* | Bajohyurés, bajohyuresa / altohyurés, altohyuresa |
| *Wildwood* / *Duskwight* | Silvano, silvana / crepuscular |
| *Plainsfolk* / *Dunesfolk* | Llanero, llanera / dunero, dunera |
| *Seeker of the Sun* / *Keeper of the Moon* | Clan solar / clan lunar |
| *Sea Wolf* / *Hellsguard* | Lobo de mar, loba de mar / guardabrasas |
| *Helions* / *The Lost* | Helión, heliona / errante |

- Los títulos colectivos van en plural: «Bajohyureses», «Lobos de mar», «Heliones».
- El selector distingue el masculino y el femenino cuando el español lo hace: «Bajohyurés / Bajohyuresa», «Lobo de mar / Loba de mar».
- Algunas formas son comunes a los dos géneros: «Crepuscular», «Clan solar», «Guardabrasas», «Errante».
- La prosa usa minúscula: «el personaje predefinido bajohyurés».
- *Gender* es «sexo»: «Raza y sexo».

### Escalas del aspecto

Como en el francés, los extremos de una escala concuerdan con la parte del cuerpo y no con la medida: «Longitud de las orejas: Cortas… Largas», «Tamaño de las pupilas: Pequeñas… Grandes», «Tamaño de los iris: Pequeños… Grandes», «Estatura: Baja… Alta». Los ojos y las orejas van en plural porque se ajustan a la vez.

### Clases y equipo

- Las clases usan el nombre castellano de su función: *Conjurer* es «Elementalista», *Marauder* es «Merodeador» y *Reaper* es «Segador».
- *Job* (ジョブ), la evolución de una clase, es «trabajo»: «Equipo exclusivo del trabajo (nivel 110)». «Oficio» queda para el sentido corriente de profesión («el oficio de mercenario»).
- Los grupos de clases son nombres propios y llevan mayúscula: «Discípulos de la Guerra», «Discípulos de la Magia».
- La palabra genérica de cada conjunto sigue al francés: *Équipement* es «Equipo», *Tenue* es «Atuendo» y *Costume* es «Traje». Por eso «Equipo de Zeid» (*Équipement de War Cloud*), pero «Atuendo de Strife» (*Tenue de Strife*) y «Traje de cerdito» (*Costume de porcelet*).
- En los conjuntos de equipo de otros juegos de la saga, los nombres de personajes, lugares y grupos se mantienen como en esos juegos: «Atuendo de Strife», «Atuendo de los Tantalus», «Atuendo de príncipe de Lucis». No se inventan formas nuevas.
- Las marcas van en aposición, sin preposición: «Equipo Garlond».
- Los personajes, criaturas, incursiones y ciudades llevan «de»: «Equipo de Genji», «Equipo de Omega», «Equipo de Zeid».
- Un sobrenombre que sustituye al nombre propio lleva mayúscula: «Equipo del Dios Dragón» (Bahamut). En la prosa va en minúscula.
- Los títulos siguen la forma que conocen los aficionados a ese juego: «alta invocadora» (FFX).

## Acuerdo de licencia

El acuerdo en español es una traducción no oficial del acuerdo británico. Conserva su estructura, su numeración y su formato, y avisa de que no es oficial. El original sigue disponible eligiendo **English (UK)** en el lanzador.

## Documentación del proyecto

La documentación usa los mismos criterios y, además, estos términos:

- «Ejecutar» el modificador, el lanzador o la prueba, no «abrirlos». Para las ventanas del sistema, como el Explorador de archivos o PowerShell, se usa «abrir».
- «Modificador» para la aplicación y «modificación» para el cambio que aplica.
- «Prueba de rendimiento» o «prueba» para el benchmark.
- «Editor de personajes» y «selector de equipo».
- «Configuración regional» para el *locale* del sistema.
- «Estado de la instalación» para el registro que guarda el modificador en la copia.
