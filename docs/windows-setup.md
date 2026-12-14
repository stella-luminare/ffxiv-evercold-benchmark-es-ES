# Usar el modificador en Windows

[English guide](windows-setup.en.md) · [Volver al README](../README.md)

El modificador añade **Español (ES)** al selector de idiomas de la prueba de rendimiento (benchmark) de FINAL FANTASY XIV: Evercold. Trabaja sobre una copia de la carpeta de la prueba y deja intacta la carpeta original. No hace falta instalar nada más: incluye su propio entorno de ejecución.

## Antes de empezar

- Descarga la prueba de rendimiento de Evercold para Windows desde la [web oficial](https://eu.finalfantasyxiv.com/benchmark/), descomprime el archivo descargado y comprueba que arranca. La prueba no se instala: funciona desde la carpeta descomprimida.
- Cierra el lanzador y la prueba si están abiertos.
- Reserva unos 7 GB libres en el disco donde vayas a guardar la copia. Es lo que ocupa en un disco NTFS, donde la modificación reutiliza la mayoría de los archivos mediante enlaces físicos. En unidades que no los admiten, como las formateadas en exFAT, hacen falta unos 12 GB.

## 1. Haz una copia de la prueba

1. Abre el Explorador de archivos y busca la carpeta donde descomprimiste la prueba, normalmente **Descargas**. Se llama `ffxiv-evercold-bench` y contiene `ffxiv-evercold-bench.exe` y la carpeta `game`.
2. Copia la carpeta completa y pégala en esa misma ubicación. El Explorador llamará a la copia `ffxiv-evercold-bench - copia`.
3. Cambia el nombre de la copia a `ffxiv-evercold-bench-es-ES`. El nombre `ffxiv-evercold-bench` queda reservado para la carpeta original, que el modificador nunca toca.

Al abrir la copia deben verse `ffxiv-evercold-bench.exe` y la carpeta `game` en el mismo nivel. En lugar de copiar la carpeta, también puedes descomprimir otra vez el archivo descargado en otro lugar y llamar `ffxiv-evercold-bench-es-ES` a la carpeta resultante.

## 2. Aplica la modificación

1. Descarga `modificador-evercold-benchmark-win-x64.zip` de la página de versiones (*Releases*) del repositorio, descomprímelo y ejecuta `modificador-evercold-benchmark-win-x64.exe` desde la carpeta que se crea.

   ![El asistente al abrirse, con el campo de la carpeta vacío y los botones «Examinar…», «Validar carpeta» y «Cerrar».](images/windows-wizard-start.png)

2. Pulsa **Examinar…**, elige la carpeta `ffxiv-evercold-bench-es-ES` y pulsa **Validar carpeta**. También puedes escribir la ruta; por ejemplo, `%USERPROFILE%\Downloads\ffxiv-evercold-bench-es-ES` corresponde a la copia dentro de tu carpeta Descargas. El asistente comprueba que los 51 archivos de la copia coinciden con la versión compatible de la prueba. Puede tardar un poco.
3. Cuando aparezca **Copia validada**, pulsa **Aplicar modificación**.

   ![El asistente muestra «Copia validada» con la ruta %USERPROFILE%\Downloads\ffxiv-evercold-bench-es-ES y el botón «Aplicar modificación».](images/windows-wizard-validated.png)

4. Espera a que aparezca **Español disponible**. Pulsa **Ejecutar prueba** para iniciar el lanzador de la copia.

   ![El asistente muestra «Español disponible» y el botón «Ejecutar prueba».](images/windows-wizard-installed.png)

## 3. Elige el español en el lanzador

La primera vez, el lanzador muestra el acuerdo de licencia, ya en español. Si aparece en otro idioma, algo que puede ocurrir cuando el sistema no está en español, despliega el selector de la esquina superior derecha y elige **Español (ES)**. El acuerdo en español es una traducción no oficial; el original se puede leer eligiendo **English (UK)**.

![El acuerdo de licencia en español, con «Español (ES)» elegido en el selector de idioma.](images/windows-agreement-es.png)

Al aceptar el acuerdo se abre la pantalla principal, también en español. El lanzador recuerda el idioma al cerrarlo, y desde su selector de idioma puedes cambiar a cualquiera de los demás.

Para usar la prueba en español más adelante, ejecuta `ffxiv-evercold-bench.exe` desde la carpeta `ffxiv-evercold-bench-es-ES`. Si quieres, crea un acceso directo en el escritorio.

## Actualizar o reanudar

Ejecuta de nuevo el modificador, elige la misma copia y pulsa **Validar carpeta**:

- Si la nueva versión del modificador cambia la modificación o una instalación quedó a medias, el asistente ofrece **Aplicar modificación**.
- Si la copia ya está al día, muestra **Español disponible** y el botón **Ejecutar prueba**.

No borres la carpeta oculta `.evercold-es-ES` de la copia. Guarda el estado de la instalación y una copia del lanzador original que el modificador necesita para actualizar o reanudar.

## Preguntas frecuentes

### El asistente dice «La carpeta original está protegida». ¿Qué hago?

Has elegido la carpeta original de la prueba o una carpeta dentro de ella. El modificador nunca la cambia. Haz una copia con otro nombre, como se explica en el [paso 1](#1-haz-una-copia-de-la-prueba), y elígela.

### ¿Por qué me pide cerrar la prueba y el editor?

El mensaje «Cierra la prueba y el editor antes de aplicar la modificación.» indica que el lanzador, la prueba o el editor de personajes siguen abiertos. Ciérralos y vuelve a pulsar **Aplicar modificación**.

### ¿Por qué no se valida la copia?

- **«Falta un archivo o su tamaño es distinto…» o «Huella distinta o archivo ausente…»:** la copia es de otra versión de la prueba o tiene archivos modificados. Vuelve a copiar la carpeta original o descomprime de nuevo el archivo descargado.
- **«La copia comparte… con el original.»:** la copia se hizo con enlaces en lugar de copiar los archivos. Cópiala de nuevo desde el Explorador de archivos.

### ¿Puedo aplicar la modificación sin abrir la ventana?

Sí, desde PowerShell. Consulta la [guía de línea de comandos](command-line.md).

### ¿Cómo vuelvo a la prueba original?

La carpeta original sigue intacta: ejecuta `ffxiv-evercold-bench.exe` desde `ffxiv-evercold-bench`. Si ya no quieres la versión en español, borra la copia `ffxiv-evercold-bench-es-ES`.
