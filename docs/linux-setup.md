# Usar el modificador en Linux

[English guide](linux-setup.en.md) · [Volver al README](../README.md)

El modificador añade **Español (ES)** al selector de idiomas de la prueba de rendimiento (benchmark) de FINAL FANTASY XIV: Evercold. Trabaja sobre una copia de la carpeta de la prueba y deja intacta la carpeta original.

En Linux se usa la versión para Windows de la prueba. El proceso tiene dos partes: primero el modificador para Linux prepara la copia y después Steam ejecuta su lanzador con Proton. Si usas una Steam Deck, sigue estos mismos pasos y consulta también el apartado [Steam Deck](#steam-deck).

## Antes de empezar

- Necesitas un Linux x86-64 con escritorio gráfico y Steam. El paquete del modificador incluye su entorno .NET; la ventana del asistente usa GTK 3 y el Python 3 del sistema.
- Descarga la prueba de rendimiento de Evercold para Windows desde la [web oficial](https://eu.finalfantasyxiv.com/benchmark/) y descomprime el archivo descargado. Es la misma versión que en Windows y no se instala: funciona desde la carpeta descomprimida.
- Reserva unos 7 GB libres en el disco donde vayas a guardar la copia. Es lo que ocupa en sistemas de archivos con enlaces físicos, como ext4 o Btrfs, donde la modificación reutiliza la mayoría de los archivos. En unidades que no los admiten, como las formateadas en exFAT, hacen falta unos 12 GB. En Btrfs, si haces la copia con `cp -r` en la terminal, la copia comparte los datos con el original y, con la modificación aplicada, solo ocupa unos 0,6 GB más.
- Cierra el lanzador y la prueba si están abiertos.
- Descarga `modificador-evercold-benchmark-linux-x64.tar.gz` de la página de versiones (*Releases*) del repositorio.

### Comprueba las dependencias del asistente

Ejecuta este comando en una terminal:

```sh
/usr/bin/python3 -c 'import gi; gi.require_version("Gtk", "3.0"); from gi.repository import Gtk; print(Gtk.get_major_version())'
```

Si aparece `3`, ya está todo listo. SteamOS y Bazzite incluyen estas dependencias de serie. Si aparece un error, instala PyGObject y GTK 3 con el gestor de paquetes de tu distribución y repite la comprobación:

- **Ubuntu y Debian**

  ```sh
  sudo apt update
  sudo apt install python3-gi gir1.2-gtk-3.0
  ```

- **CachyOS y Arch Linux**

  ```sh
  sudo pacman -Syu --needed python-gobject gtk3
  ```

## 1. Haz una copia de la prueba

1. Abre el gestor de archivos y busca la carpeta donde descomprimiste la prueba, normalmente **Descargas**. Se llama `ffxiv-evercold-bench` y contiene `ffxiv-evercold-bench.exe` y la carpeta `game`.
2. Copia la carpeta completa y pégala en esa misma ubicación.
3. Llama a la copia `ffxiv-evercold-bench-es-ES`. El nombre `ffxiv-evercold-bench` queda reservado para la carpeta original, que el modificador nunca toca.

Al abrir la copia deben verse `ffxiv-evercold-bench.exe` y la carpeta `game` en el mismo nivel. También puedes hacer la copia desde la terminal:

```sh
cp -r ~/Descargas/ffxiv-evercold-bench ~/Descargas/ffxiv-evercold-bench-es-ES
```

En Btrfs, como el de CachyOS, `cp` termina al instante: la copia comparte los datos con el original sin enlazar sus archivos, así que el modificador la acepta como copia independiente.

## 2. Ejecuta el modificador

En la carpeta donde guardaste `modificador-evercold-benchmark-linux-x64.tar.gz`, extrae el paquete y ejecuta el modificador como tu usuario habitual, sin `sudo`:

```sh
tar -xzf modificador-evercold-benchmark-linux-x64.tar.gz
cd modificador-evercold-benchmark-linux-x64
./modificador-evercold-benchmark
```

Se abre el asistente.

![El asistente al abrirse en Linux, con el campo «Ruta de la copia» vacío y los botones «Examinar…», «Validar carpeta» y «Cerrar».](images/linux-wizard-start.png)

## 3. Aplica la modificación

1. Pulsa **Examinar…**, elige la carpeta `ffxiv-evercold-bench-es-ES` y pulsa **Validar carpeta**. También puedes escribir la ruta; el asistente acepta `~` para tu carpeta personal, por ejemplo `~/Descargas/ffxiv-evercold-bench-es-ES`. El asistente comprueba que los 51 archivos de la copia coinciden con la versión compatible de la prueba. Puede tardar un poco.
2. Cuando aparezca **Copia validada**, pulsa **Aplicar modificación**.

   ![El asistente muestra «Copia validada» con la ruta ~/Descargas/ffxiv-evercold-bench-es-ES y el botón «Aplicar modificación».](images/linux-wizard-validated.png)

3. Espera a que aparezca **Español disponible**. Pulsa **Copiar ruta del lanzador**: la necesitarás en el paso siguiente.

   ![El asistente muestra «Español disponible», las instrucciones para Steam, la ruta del lanzador y el botón «Copiar ruta del lanzador».](images/linux-wizard-installed.png)

La modificación también se puede aplicar desde la terminal, sin abrir la ventana. Consulta la [guía de línea de comandos](command-line.md#linux).

## 4. Añade el lanzador a Steam

1. En Steam, abre **Productos → Añadir un producto que no es de Steam a mi biblioteca → Buscar** y selecciona el `ffxiv-evercold-bench.exe` de la copia, cuya ruta copiaste en el paso anterior. [Ayuda de Steam](https://help.steampowered.com/es/faqs/view/4B8B-9697-2338-40EC).
2. En la biblioteca, abre **Propiedades → Compatibilidad** del nuevo acceso directo. Activa la opción de forzar una herramienta de compatibilidad y elige una versión de Proton; se ha comprobado con Proton 10.0 y 11.0. Puedes cambiarla más adelante sin volver a aplicar la modificación. [Proton de Valve](https://github.com/ValveSoftware/Proton).

Si tu Steam está instalado mediante Flatpak y no encuentra la copia, consulta [Steam no encuentra la copia](#steam-no-encuentra-la-copia) en las preguntas frecuentes.

## 5. Ejecuta la prueba en español

Inicia el acceso directo desde la biblioteca de Steam. La primera vez, el lanzador muestra el acuerdo de licencia, ya en español. Si aparece en otro idioma, algo que puede ocurrir cuando el sistema no está en español, despliega el selector de la esquina superior derecha y elige **Español (ES)**. El acuerdo en español es una traducción no oficial; el original se puede leer eligiendo **English (UK)**.

Al aceptar el acuerdo se abre la pantalla principal, también en español. El lanzador recuerda el idioma al cerrarlo, y desde su selector de idioma puedes cambiar a cualquiera de los demás. Desde la pantalla principal puedes iniciar la prueba con **Iniciar**, abrir el editor de personajes con **Seleccionar o crear un personaje** y elegir la resolución, el modo de pantalla y la calidad gráfica en **Cambiar ajustes**.

Bajo Proton, la ficha del lanzador muestra el sistema anfitrión en lugar de «Windows 10», por ejemplo «SteamOS 3.9.7 (Proton 10.0-4)». Con Wine sin Proton aparece «(Wine)».

## Actualizar o reanudar

Ejecuta de nuevo el modificador, elige la misma copia y pulsa **Validar carpeta**:

- Si la nueva versión del modificador cambia la modificación o una instalación quedó a medias, el asistente ofrece **Aplicar modificación**.
- Si la copia ya está al día, muestra **Español disponible**.

No borres la carpeta oculta `.evercold-es-ES` de la copia. Guarda el estado de la instalación y una copia del lanzador original que el modificador necesita para actualizar o reanudar.

## Steam Deck

En la Steam Deck, el modificador se usa en el **modo escritorio** y la prueba se ejecuta después en el modo juego. SteamOS ya incluye las dependencias del asistente, y las capturas de esta guía se hicieron en una Steam Deck.

1. Cambia al **modo escritorio** y sigue los pasos del [1](#1-haz-una-copia-de-la-prueba) al [4](#4-añade-el-lanzador-a-steam). En **Compatibilidad**, elige **Proton 10.0**.
2. Vuelve al modo juego e inicia el acceso directo.
3. En el lanzador, abre **Cambiar ajustes → Pantalla** y elige **Pantalla completa** a **1280 × 800**. En **Ajustes gráficos**, elige **Alto (portátil)**.
4. Para que las ventanas del lanzador no se vean borrosas, abre el menú de acceso rápido (**···**) → **Rendimiento** y cambia el **modo de escalado** a **Entero**. Las ventanas miden 928 × 508 píxeles y, por defecto, gamescope las amplía hasta llenar la pantalla.

![El lanzador en español en una Steam Deck. La ficha muestra SteamOS 3.9.7 con Proton 10.0-4, Steam Deck LCD, la GPU RADV VANGOGH y 1280x800 Estándar (portátil) en pantalla completa.](images/steamdeck-launcher.png)

El lanzador identifica la consola como «Steam Deck LCD (AMD Custom APU 0405)» o «Steam Deck OLED (AMD Custom APU 0932)».

### Configuración recomendada

Una pasada completa por perfil en la pantalla de la consola, a pantalla completa, con la consola enchufada y la APU en torno a 62 °C:

| Perfil del lanzador | Resolución | Reescalado | Puntuación | Valoración | FPS medios |
| --- | --- | --- | ---: | --- | ---: |
| Estándar (portátil) | 1280 × 800 | AMD FSR | 7138 | Bueno | 41,4 |
| Estándar (sobremesa) | 1280 × 800 | AMD FSR | 7121 | Bueno | 41,3 |
| **Alto (portátil)** | **1280 × 800** | **AMD FSR** | **6963** | **Bueno** | **40,5** |
| Alto (sobremesa) | 1280 × 800 | AMD FSR | 6200 | Bueno | 36,1 |
| Máximo | 1280 × 800 | AMD FSR | 4978 | Normal | 28,7 |

Los tres primeros perfiles quedan a menos de un FPS entre sí. A esta resolución el límite es el procesador, así que **Alto (portátil)** ofrece mejor imagen casi sin coste. **Alto (sobremesa)** y **Máximo** sí bajan el rendimiento de forma clara.

La pantalla de la Deck es 16:10. Las escenas de la prueba están encuadradas en 16:9 y muestran bandas negras arriba y abajo. Es el comportamiento previsto. El propio lanzador avisa en **Pantalla** de que la puntuación se calcula para toda la resolución elegida.

Con un monitor externo o una capturadora se puede elegir **1280 × 720**, que coincide con el encuadre 16:9 de las escenas y no deja bandas negras. Una pasada a pantalla completa, grabada con una capturadora externa, que no consume recursos de la consola:

| Perfil del lanzador | Resolución | Reescalado | Puntuación | Valoración |
| --- | --- | --- | ---: | --- |
| Alto (portátil) | 1280 × 720 | AMD FSR | 7180 | Bueno |

Queda un 3 % por encima de la misma configuración a 1280 × 800, una diferencia del orden de la variación entre pasadas: en los dos casos las escenas ocupan 1280 × 720 píxeles.

### Ejecutar la prueba en el modo escritorio

No es necesario, pero si prefieres hacer la prueba sin salir del modo escritorio:

- Para obtener el mismo escalado entero que en el modo juego, pon esta línea en **Propiedades → General → Opciones de lanzamiento** del acceso directo. En el modo juego no hace falta.

  ```sh
  gamescope -w 1280 -h 800 -W 1280 -H 800 -f -S integer -- "%command%"
  ```

- KDE apaga la pantalla tras unos minutos sin tocar los controles, aunque la prueba siga en marcha. Desactiva el apagado de la pantalla en **Configuración del sistema → Gestión de energía** o bloquea la suspensión desde el icono de batería y brillo de la bandeja.

## Preguntas frecuentes

### El asistente no se abre y dice que necesita GTK 3 y PyGObject

Instala las dependencias como se explica en [Comprueba las dependencias del asistente](#comprueba-las-dependencias-del-asistente).

### El selector de carpetas aparece cortado, fuera de la pantalla o no se abre

Ciérralo con **Esc** y escribe la ruta de la copia en el asistente. En Hyprland con el portal de escritorio activado, instala un proveedor de selección de archivos como `xdg-desktop-portal-gtk`. [Documentación de Hyprland](https://wiki.hypr.land/faq/).

### El asistente no acepta la ruta que he elegido

- **«La carpeta o uno de sus archivos pasa por un enlace o punto de montaje.»:** la ruta pasa por un enlace simbólico. Ocurre en Bazzite y otros sistemas atómicos, donde `/home` enlaza a `/var/home`. Escribe la ruta real de la copia, que obtienes con `realpath -- ~/Descargas/ffxiv-evercold-bench-es-ES`.
- **«Pega la ruta local completa de la copia en el campo de carpeta.»:** el selector de archivos ha devuelto una ruta temporal del portal de escritorio, bajo `/run/user/…/doc`. Escribe la ruta real de la copia.

### El asistente dice «La carpeta original está protegida». ¿Qué hago?

Has elegido la carpeta original de la prueba o una carpeta dentro de ella. El modificador nunca la cambia. Haz una copia con otro nombre, como se explica en el [paso 1](#1-haz-una-copia-de-la-prueba), y elígela.

### ¿Por qué me pide cerrar la prueba y el editor?

El mensaje «Cierra la prueba y el editor antes de aplicar la modificación.» indica que el lanzador, la prueba o el editor de personajes siguen abiertos. Ciérralos y vuelve a pulsar **Aplicar modificación**.

### ¿Por qué no se valida la copia?

- **«Falta un archivo o su tamaño es distinto…» o «Huella distinta o archivo ausente…»:** la copia es de otra versión de la prueba o tiene archivos modificados. Vuelve a copiar la carpeta original o descomprime de nuevo el archivo descargado.
- **«La copia comparte… con el original.»:** la copia se hizo con enlaces en lugar de copiar los archivos. Cópiala de nuevo desde el gestor de archivos o con `cp -r`.

### Steam no encuentra la copia

Si Steam está instalado mediante Flatpak, no puede ver todas las carpetas. Cierra Steam, ejecuta el comando siguiente con la ruta real de tu copia y vuelve a abrirlo. [Permisos del sistema de archivos en Flatpak](https://docs.flatpak.org/en/latest/sandbox-permissions.html#filesystem-access).

```sh
flatpak override --user --filesystem="/ruta/real/a/ffxiv-evercold-bench-es-ES" com.valvesoftware.Steam
```

### En Hyprland, el lanzador ocupa toda la pantalla

Algunas configuraciones de Hyprland, como la que trae CachyOS, llevan a pantalla completa todas las ventanas de juegos de Steam. Al lanzador también le pasa: queda arriba del todo sobre un fondo negro. No hace falta cambiar la configuración del sistema; basta con poner esta línea en **Propiedades → General → Opciones de lanzamiento** del acceso directo:

```sh
env -u SteamGameId -u SteamAppId %command%
```

Así Hyprland trata el lanzador como una ventana normal, flotante y centrada. La prueba sigue ocupando toda la pantalla si así lo eliges en sus ajustes. No uses esta opción en el modo juego de la Steam Deck, que necesita esas variables para mostrar la prueba.

### Con varios monitores, la prueba usa otra resolución o sale en otro monitor

Proton numera los monitores según el orden de XWayland, que no siempre coincide con el del escritorio, y el lanzador elige el primero. Si la prueba indica la resolución de otro monitor, abre **Cambiar ajustes → Pantalla** y elige el tuyo en **Pantalla principal**. Cada opción lleva el nombre de la tarjeta gráfica seguido del monitor, como `(\\.\DISPLAY2)`. Con **Ventana sin bordes**, la resolución pasa a ser la de ese monitor. El lanzador recuerda la elección.

En monitores que no son 16:9, como los ultrapanorámicos, la prueba muestra la imagen en 16:9 con bandas negras a los lados, también en Windows. La puntuación se calcula para toda la resolución seleccionada.

### ¿Puedo aplicar la modificación sin abrir la ventana?

Sí, desde la terminal. Consulta la [guía de línea de comandos](command-line.md#linux).

### ¿Cómo vuelvo a la prueba original?

La carpeta original sigue intacta. Si ya no quieres la versión en español, quita el acceso directo de la biblioteca de Steam y borra la copia `ffxiv-evercold-bench-es-ES`.

## Qué se ha comprobado

El lanzador oficial usa WPF y .NET Framework, y Valve documenta dificultades de compatibilidad con esta clase de lanzadores. Con Proton 10.0-4, el lanzador modificado abrió el acuerdo, la pantalla principal, la prueba y el editor de personajes. [Documentación de Steamworks](https://partner.steamgames.com/doc/steamhardware/proton).

La última comprobación del modificador para Linux se hizo el 8 de diciembre de 2026. En dos equipos reales se aplicó la modificación y se ejecutó la prueba con Steam y Proton. En otros dos sistemas, instalados en máquinas virtuales, se comprobó el asistente.

| Sistema | Escritorio | Equipo | Prueba con Proton |
| --- | --- | --- | --- |
| CachyOS | Hyprland 0.57.2 (Wayland) | Real | Sí, con Proton 11.0-3 |
| SteamOS 3.9.7 (Steam Deck LCD) | KDE Plasma y modo juego | Real | Sí, con Proton 10.0-4 |
| Bazzite KDE 45.20261207 | KDE Plasma 6.8.4 (Wayland) | Virtual | No |
| Ubuntu 26.04.1 LTS | GNOME 50 (Wayland), X11, Weston y Sway | Virtual | No |

### En todos los sistemas

- El modificador se compiló dentro de Linux con el SDK .NET 10.0.300.
- Se reanudó una instalación interrumpida después de que el asistente guardara el estado de la instalación.
- Tras aplicar la modificación, el lanzador, el cliente y los paquetes modificados coincidieron por SHA-256 con la referencia de Windows.
- En la copia modificada se verificaron las 703 celdas del catálogo y los píxeles de los 16 rótulos de la prueba y los 12 encabezados de clan.

### CachyOS con Hyprland

Un equipo con CachyOS actualizado en diciembre de 2026, una tarjeta gráfica NVIDIA y dos monitores.

- **Asistente:** GTK 3 y PyGObject ya venían instalados. El asistente se abrió como ventana Wayland nativa y flotante, y validó y modificó una copia hecha con `cp -r` en Btrfs.
- **Lanzador:** Steam lo ejecutó con Proton 11.0-3. El acuerdo se abrió directamente en español y la ficha de la pantalla principal mostró «CachyOS (Proton 11.0-3-x86_64)». Se probó la fuente del texto en español, inglés, japonés, chino y coreano, y todos los caracteres se mostraron bien, sin cuadros ni cortes.
- **Hyprland:** con la opción de lanzamiento de [la pregunta sobre Hyprland](#en-hyprland-el-lanzador-ocupa-toda-la-pantalla), el lanzador quedó flotante y centrado, y la prueba se ejecutó a pantalla completa.
- **Varios monitores:** el lanzador eligió al principio el monitor que XWayland coloca en primer lugar, que no era el principal del escritorio. Tras elegir el correcto en **Pantalla principal**, la prueba usó su resolución.
- **Prueba:** se completó a 3840 × 2160 en «Máximo» con DLSS. La valoración de la escena final y el resultado del lanzador aparecieron en español, y se verificaron también las 8 imágenes de las valoraciones.

### Steam Deck

Steam Deck LCD con SteamOS 3.9.7.

- **Asistente:** aplicó la modificación en el modo escritorio, con KDE Plasma.
- **Prueba:** con Proton 10.0-4 se completó con los cinco perfiles de calidad. El editor de personajes se revisó en español a 1280 × 800, con gamescope anidado y escalado entero.

### En máquinas virtuales

Estas comprobaciones se hicieron sobre un anfitrión con Windows 11 y con una versión anterior del asistente, de tamaño ajustable y sin cabecera. Por eso las medidas de ventana de este apartado no corresponden al asistente actual, que tiene un ancho fijo de 540 píxeles.

- **Bazzite KDE 45.20261207 (Kinoite)**, en una sesión Wayland de KDE Plasma y KWin 6.8.4: con GTK 3.24.52 y PyGObject 3.58.1 de serie, el asistente se abrió sin instalar nada. El selector devolvió la ruta física bajo `/var/home` y el asistente validó y modificó la copia. Una segunda apertura recuperó la misma ventana.
- **Ubuntu 26.04.1 LTS**:
  - En GNOME Shell y Mutter 50.1, con una sesión Wayland iniciada con GDM, el ejecutable abrió el asistente y el selector. El asistente validó y modificó una copia limpia en ext4. Pasaron el cotejo con Windows, la reaplicación y la recuperación tras detener el proceso.
  - En X11 con Xvfb, Weston 14.0.2 y Sway 1.11 se probaron los controles y la instancia única. En Sway, los controles cabían en un mosaico de 360 píxeles de ancho.
