# Desarrollo del modificador

[English version](development.en.md)

Esta guía explica cómo está organizado el código, cómo se compilan y comprueban las dos ediciones del modificador y qué hace la modificación en la copia de la prueba. Para preparar o regenerar los textos y las imágenes, consulta la [guía de recursos](assets.md).

Las ediciones de Windows y Linux comparten el mismo motor en C#. La de Windows usa Windows Forms, y la de Linux, GTK 3 a través de PyGObject. Las dos se compilan con los recursos ya preparados en el repositorio, así que no hace falta una copia de la prueba para compilarlas.

## Requisitos

| Para | Necesitas |
| --- | --- |
| Compilar | El SDK de .NET 10.0.300 o un parche posterior de la serie 10.0.3xx, como fija [global.json](../global.json). La primera compilación necesita acceso a NuGet. |
| Ejecutar las comprobaciones y las herramientas | Python 3 con las dependencias de [tools/requirements.txt](../tools/requirements.txt): `python -m pip install -r tools/requirements.txt`. |
| Probar el asistente de Linux | GTK 3 y PyGObject para el Python 3 del sistema, Xvfb y `dbus-run-session`. |
| Analizar los scripts de Python | Ruff y Pyright, en las versiones de [tools/requirements-dev.txt](../tools/requirements-dev.txt), que instala también las dependencias anteriores. |

En Linux, usa `python3` en los comandos si `python` no corresponde a Python 3.

## Estructura del repositorio

| Ruta | Contenido |
| --- | --- |
| [src/Core](../src/Core/) | Motor común: biblioteca `net10.0` con los recursos incorporados, Mono.Cecil y los avisos de licencia. Los dos ejecutables la referencian. |
| [src/Windows](../src/Windows/) | Ejecutable de Windows Forms. Un mutex limita el asistente a una ventana por sesión. |
| [src/Linux](../src/Linux/) | Ejecutable ELF que abre el asistente GTK de [ui.py](../src/Linux/ui.py) con `/usr/bin/python3`. La interfaz ejecuta la validación y la aplicación en un proceso aparte. |
| [src/Directory.Build.props](../src/Directory.Build.props) | Propiedades comunes de los tres proyectos, incluida la versión que muestran los asistentes. |
| [assets](../assets/) | Recursos que se compilan y fuentes de trabajo. |
| [tools](../tools/) | Herramientas para regenerar los recursos y empaquetar la edición de Linux. [tools/typings](../tools/typings/) contiene declaraciones de tipos para Pyright de las dependencias que no las incluyen. |
| [tests](../tests/) | Comprobaciones de los recursos, de una copia modificada y de las protecciones y el asistente de cada edición. |
| [pyproject.toml](../pyproject.toml) | Configuración de Ruff y Pyright. |

Archivos principales del motor común:

| Archivo | Responsabilidad |
| --- | --- |
| [CommandLine.cs](../src/Core/CommandLine.cs) | Línea de comandos común: `--validate`, `--apply`, `--version`, `--banner`, `--help` y la salida JSON que lee el asistente de Linux. `--banner` escribe en la salida estándar la cabecera PNG de ese asistente. |
| [PatchInstaller.cs](../src/Core/PatchInstaller.cs) | Validación de rutas y huellas, selección de archivos privados, bloqueo del destino, preparación y reanudación. |
| [Platform](../src/Core/Platform/) | `PlatformFiles` protege la carpeta original con la misma regla en ambos sistemas. `WindowsFiles` y `LinuxFiles` aportan la identidad de archivos, los enlaces físicos, el bloqueo y la detección de procesos. |
| [PatchCatalog.cs](../src/Core/PatchCatalog.cs) | Lectura del manifiesto, las claves del lanzador y las sustituciones de texto nativo. |
| [LauncherPatch.cs](../src/Core/LauncherPatch.cs) y [Pex.cs](../src/Core/Pex.cs) | Comprobación de las seis tablas PEX, incorporación del idioma al selector y al INI, acuerdo, imágenes, arranque del cliente adecuado y ficha del sistema y texto legible bajo Proton. |
| [SqPack.cs](../src/Core/SqPack.cs) y [PngAsset.cs](../src/Core/PngAsset.cs) | Lectura y escritura de paquetes, comprobación de las filas EXD originales e incorporación de texturas en los paquetes españoles. |

El código, los identificadores y los comentarios están en inglés. Los textos que ve el usuario están en español.

## Compilar

Todos los comandos se ejecutan desde la raíz del repositorio. Los resultados de compilación quedan en `dist/` y en las carpetas `bin/` y `obj/`, fuera del control de versiones, igual que los gráficos extraídos de una copia de la prueba en `reference-art/`.

### Motor común

Funciona en Windows y en Linux:

```sh
dotnet build ./src/Core/EvercoldBenchmarkPatcher.Core.csproj -c Release
```

En Windows, `dotnet build ./Evercold.slnx -c Release` compila además los dos ejecutables. Para trabajar desde un IDE, abre [Evercold.slnx](../Evercold.slnx).

### Edición de Windows

En Windows:

```powershell
dotnet publish ./src/Windows/EvercoldBenchmarkPatcher.Windows.csproj -c Release -r win-x64 --self-contained true -p:PublishSingleFile=true -p:DebugType=None -o ./dist
```

El resultado es `dist/modificador-evercold-benchmark-win-x64.exe`, que incluye su entorno de ejecución. Distribúyelo junto con la carpeta de avisos `dist/licenses/`.

### Edición de Linux

En Linux o en Windows:

```sh
python3 tools/build-linux.py
```

En Windows también sirve `py -3 tools/build-linux.py`. El script publica el ejecutable `linux-x64` con su entorno de ejecución y lo empaqueta con `ui.py`, el icono de la ventana, el de Buy Me a Coffee, los avisos de licencia y la documentación en español e inglés con sus capturas. El resultado es `dist/modificador-evercold-benchmark-linux-x64.tar.gz`. Los archivos del paquete deben quedar juntos al extraerlo.

## Comprobar

| Script | Qué comprueba | Dónde |
| --- | --- | --- |
| [verify-resources.py](../tests/verify-resources.py) | Que los recursos incorporados en el motor coinciden con los del repositorio. | Windows y Linux |
| [build-agreement.py](../tools/build-agreement.py) `--check` | Que el acuerdo en RTF coincide con su texto, `agreement-es.txt`. | Windows y Linux |
| [check-revisions.py](../tools/check-revisions.py) | Que los cambios de textos o gráficos desde el último tag de versión suben su revisión. | Windows y Linux |
| [verify-windows-safety.py](../tests/verify-windows-safety.py) | Las protecciones de archivos del ejecutable de Windows. | Windows |
| [verify-linux-safety.py](../tests/verify-linux-safety.py) | Las protecciones de archivos del ejecutable de Linux. | Linux |
| [verify-linux-ui.py](../tests/verify-linux-ui.py) | El asistente GTK. | Linux |
| [verify-packages.py](../tests/verify-packages.py) | Los paquetes de una copia ya modificada. | Windows y Linux |

### Recursos incorporados

Después de compilar el motor común:

```sh
python ./tests/verify-resources.py
python ./tools/build-agreement.py --check
python ./tools/check-revisions.py
```

`verify-resources.py` compara por nombre y SHA-256 el catálogo, el acuerdo, la cabecera de los asistentes y las 70 imágenes PNG con los recursos del ensamblado común.

### Protecciones de la edición de Windows

```powershell
python tests/verify-windows-safety.py ./dist/modificador-evercold-benchmark-win-x64.exe
```

La prueba ejecuta el modificador con archivos sintéticos y comprueba la línea de comandos, la protección de la carpeta original, las rutas relativas y de red, las uniones y los enlaces simbólicos, los enlaces físicos, el manifiesto y el bloqueo entre procesos. Con `--copy RUTA` y una copia desechable aún sin modificar, comprueba también que un proceso en marcha dentro de la copia impide aplicar la modificación.

### Protecciones y asistente de la edición de Linux

Con el paquete extraído:

```sh
python3 tests/verify-linux-safety.py /ruta/al/modificador-evercold-benchmark
dbus-run-session -- xvfb-run -a /usr/bin/python3 tests/verify-linux-ui.py --expect-display x11
```

La primera prueba comprueba las protecciones de archivos. La segunda abre el asistente en un servidor X virtual y comprueba sus controles. Para probarlo en Wayland, ejecuta el mismo script dentro de una sesión Wayland con `--expect-display wayland`. Con `--backend RUTA_AL_ELF --copy RUTA_DE_PRUEBA`, el asistente aplica realmente la modificación a esa copia.

### Copia modificada

```sh
python ./tests/verify-packages.py <ruta-de-la-copia-modificada>
```

El comprobador lee la copia y coteja las celdas españolas, las páginas en los demás idiomas y las entradas de los índices del marcador, los encabezados de clan y las valoraciones. Compara los píxeles descomprimidos con los PNG del proyecto.

### Comprobación manual del lanzador

La [guía de línea de comandos](command-line.md) describe las opciones, los estados y los códigos de salida, comunes a Windows y Linux. En el lanzador de una copia modificada:

- **Selección y persistencia del idioma:** elige español, cambia a otro idioma, vuelve a elegir español, cierra el lanzador y vuelve a ejecutarlo.
- **Rótulos de la prueba:** ejecuta una vista previa breve en ventana a 1920 × 1080 y cierra el cliente en cuanto se vea el rótulo.

### Análisis estático

Con `python -m pip install -r tools/requirements-dev.txt`:

```sh
ruff check .
pyright
```

### Integración continua

En GitHub, [ci.yml](../.github/workflows/ci.yml) se ejecuta con cada envío a la rama principal y con cada solicitud de incorporación de cambios. Repite las comprobaciones que no necesitan una copia de la prueba:

| Trabajo | Sistema | Qué hace |
| --- | --- | --- |
| Análisis y recursos | Ubuntu | Ruff, Pyright, el acuerdo en RTF, `check-revisions.py` y `verify-resources.py` con el motor común compilado. |
| Edición de Windows | Windows | Compila la solución, publica el ejecutable y ejecuta `verify-windows-safety.py`. |
| Edición de Linux | Ubuntu | Empaqueta la edición de Linux, ejecuta `verify-linux-safety.py` con el paquete extraído y `verify-linux-ui.py` en un servidor X virtual. |

El paquete `.zip` de Windows y el `.tar.gz` de Linux quedan como artefactos de la ejecución. `verify-packages.py` y las pruebas con `--copy` necesitan una copia de la prueba, así que se ejecutan a mano.

Las acciones de los flujos están fijadas por SHA. [Dependabot](../.github/dependabot.yml) propone cada mes las actualizaciones de las acciones y de las versiones fijadas en `tools/requirements*.txt`.

### Publicar una versión

[release.yml](../.github/workflows/release.yml) prepara la versión al subir un tag `v*`:

1. Cambia `<Version>` en [src/Directory.Build.props](../src/Directory.Build.props), haz commit y sube el cambio.
2. Crea un tag anotado con las notas de la versión en el mensaje y súbelo:

   ```sh
   git tag -a v1.0.1 -m "Notas de la versión"
   git push origin v1.0.1
   ```

3. El flujo comprueba con [check-release-tag.py](../tools/check-release-tag.py) que el tag coincide con la versión del proyecto y que es anotado. Después ejecuta el CI completo.
4. Si todo pasa, crea un borrador de versión con `modificador-evercold-benchmark-win-x64.zip`, `modificador-evercold-benchmark-linux-x64.tar.gz`, `SHA256SUMS` y una atestación de procedencia de los dos paquetes. Las notas salen del mensaje del tag.
5. Revisa el borrador en la página de versiones de GitHub y publícalo.

Un sufijo como `-rc.1`, en el tag y en `<Version>`, marca la versión como preliminar. El paquete de Windows contiene una carpeta `modificador-evercold-benchmark-win-x64` con el ejecutable y la carpeta `licenses`. La atestación se comprueba con `gh attestation verify ARCHIVO --repo PROPIETARIO/REPOSITORIO`.

## Cómo funciona la modificación

### Idioma en el lanzador y el cliente

El lanzador guarda `LANGUAGE=7` en `ffxivbenchmarklauncher.ini` para **Español (ES)**. Cuando se elige ese idioma, ejecuta `game/ffxiv_dx11.es01.exe` con `SYS.Language=1`. Este cliente lee las páginas traducidas, los encabezados de clan, las texturas del marcador y las valoraciones de la escena final de `game/sqes01`. Los demás idiomas usan el cliente y los paquetes oficiales de la copia. Los archivos de apariencia mantienen el formato de la prueba.

El cliente también lee `LANGUAGE` de ese INI y, con el valor 7, no muestra la valoración final. Por eso el cliente español busca en su lugar `LANGUAGX`, una clave que no existe, y conserva el idioma de sus argumentos.

Sin idioma guardado, el lanzador original lo elige según la configuración regional del sistema. Solo reconoce japonés, inglés, alemán, francés, chino y coreano, y en Europa convierte cualquier otro idioma en inglés. El lanzador modificado elige el español con cualquier configuración regional `es-*`, como `es-ES` o `es-MX`, y mantiene la detección original con las demás.

Una copia de una prueba ya ejecutada conserva el idioma que se detectó entonces. Por eso, al activar la modificación por primera vez, el modificador cambia el idioma guardado en el `ffxivbenchmarklauncher.ini` de la copia, si existe, a `LANGUAGE=7` y `REGION=3`. Las actualizaciones posteriores no tocan ese archivo.

### Protección de la carpeta original

Antes de preparar archivos, el modificador comprueba el manifiesto y la ruta de destino:

- En ambos sistemas reserva el nombre de carpeta `ffxiv-evercold-bench` para la carpeta original de la prueba y rechaza esa carpeta y sus descendientes.
- Busca una carpeta con ese nombre junto al destino y junto a cada carpeta superior. Si la encuentra, compara la identidad de archivos y carpetas en el volumen para rechazar alias y copias que compartan archivos con ella mediante enlaces físicos.
- Rechaza puntos de reanálisis y enlaces simbólicos en la ruta.
- En Linux comprueba además los montajes: rechaza montajes anidados en el destino y busca la carpeta original en otros puntos de montaje del mismo sistema de archivos. Un alias del portal de documentos requiere escribir la ruta local real.

Durante la aplicación, ambas ediciones adquieren un bloqueo exclusivo sobre la copia de destino.

### Preparación, activación y reanudación

La carpeta `.evercold-es-ES` de la copia contiene el respaldo del lanzador original, los archivos de preparación y el estado de la instalación, `installation.json`.

1. El modificador prepara el cliente, los paquetes y el lanzador. Copia los paquetes que necesitan cambios y, para los demás, intenta crear enlaces físicos dentro de la copia. Si el volumen no lo permite, también los copia.
2. Verifica las huellas y guarda el estado de la instalación.
3. Activa la modificación sustituyendo el lanzador con `File.Replace`.

Si se interrumpe una instalación, la siguiente ejecución lee el estado de la instalación y comprueba el contenido presente antes de continuar. `installed` indica que la instalación ya está completa. Si el proceso se interrumpe antes de guardar el estado, el siguiente intento vuelve a preparar la modificación, y los archivos temporales anteriores pueden seguir ocupando espacio en la copia.

Las revisiones del lanzador y de los paquetes nativos se controlan por separado, de modo que un cambio solo en el lanzador puede reutilizar los paquetes ya preparados. Una copia instalada solo se vuelve a preparar si sube su revisión: `Revision` para el cliente y los paquetes, y `LauncherRevision` para el lanzador, en [PatchInstaller.cs](../src/Core/PatchInstaller.cs). [check-revisions.py](../tools/check-revisions.py) compara los textos y gráficos de cada parte con el último tag de versión y falla si cambiaron sin subir la revisión correspondiente. No ve los cambios de código, así que, si un cambio en el código altera el resultado de la modificación, hay que subir la revisión a mano.

### Asistente de Linux y Proton

`Gtk.Application` reutiliza la ventana abierta a través del bus de sesión, y un bloqueo de usuario cubre también las sesiones sin bus. La ventana tiene un ancho fijo de 540 píxeles y no se puede redimensionar. Muestra como cabecera la imagen del lanzador, que obtiene del ejecutable con `--banner`, y usa el selector `Gtk.FileChooserNative`, que GTK puede delegar al portal del escritorio. El campo de ruta permite elegir la copia también en una sesión mínima de Wayland. [Documentación de GTK](https://docs.gtk.org/gtk3/class.FileChooserNative.html).

La versión de Proton se elige en las propiedades del acceso directo de Steam, que gestiona las herramientas de compatibilidad y el entorno de ejecución. El modificador solo cambia la copia seleccionada y, al terminar, muestra la ruta del lanzador de Windows. Se puede cambiar de Proton desde Steam sin volver a aplicar la modificación. [Proton de Valve](https://github.com/ValveSoftware/Proton) y [ayuda de Steam](https://help.steampowered.com/es/faqs/view/4B8B-9697-2338-40EC).

### Texto del lanzador bajo Wine y Proton

El lanzador no fija ninguna fuente, así que usa la fuente de mensajes del sistema. Bajo Wine es la Tahoma de Wine, que se lee mal al tamaño del lanzador. Además, WPF une «fi» en una ligadura y cada ligadura deja un cuadro de carácter ausente al final de la línea, por ejemplo en «Ajustes gráficos 1□» o en el alemán «Grafik 1□».

Cuando detecta Wine, porque existe la variable `WINEDATADIR`, el lanzador modificado aplica a cada ventana tres cambios, en todos los idiomas:

- **Fuente:** una de las que trae el prefijo de Proton, según el idioma. Arial (Liberation Sans) para los idiomas europeos, MS UI Gothic para el japonés, Microsoft YaHei para el chino y Malgun Gothic para el coreano. Cada lista añade las otras fuentes asiáticas de respaldo, para que el selector muestre los nombres de todos los idiomas.
- **Ligaduras:** desactivadas.
- **Formato de texto:** `Display`, que dibuja más nítido el texto pequeño.

Los cambios se aplican al abrirse cada ventana y otra vez al cambiar de idioma. En Windows el lanzador conserva la fuente original.

## Cambios de traducción y de estilo

### Textos

- En cada revisión, conserva el identificador de fila, el original y la función del control.
- Sigue los criterios de la [guía de traducción](translation.md).

### Textos dibujados

- Compara el resultado con el mismo control en los idiomas de referencia. Revisa ambos estados del botón, la línea base, el ancho de la tinta y los pares de letras.
- Si editas el texto o su generador, incluye en el mismo cambio los recursos regenerados que consume el proyecto.

### Documentación

El [README](../README.md) y su [versión inglesa](../README.en.md) deben describir el mismo comportamiento y los mismos límites. Lo mismo vale para cada guía de `docs` y su versión inglesa.
