# Usar el modificador desde la línea de comandos

[English guide](command-line.en.md) · [Volver al README](../README.md)

El modificador de Windows y el de Linux se pueden usar sin abrir la ventana del asistente. Hacen las mismas comprobaciones y aplican la misma modificación. Es útil para automatizar la instalación o para modificar una copia en un equipo sin escritorio, por ejemplo a través de SSH.

Antes de empezar, prepara una copia independiente de la prueba como se explica en la [guía de Windows](windows-setup.md#1-haz-una-copia-de-la-prueba) o en la [de Linux](linux-setup.md#1-haz-una-copia-de-la-prueba).

## Opciones

| Opción | Qué hace |
| --- | --- |
| `--validate CARPETA` | Comprueba la copia sin modificarla e informa de su estado. |
| `--apply CARPETA` | Comprueba la copia y aplica, actualiza o reanuda la modificación. |
| `--version` | Muestra la versión del modificador. |
| `--help` | Muestra la ayuda. |

Sin opciones, el modificador abre el asistente gráfico.

## Resultado

`--validate` y `--apply` escriben en la salida estándar un objeto JSON con dos campos: `state`, el estado de la copia, y `message`, una explicación en español.

| `state` | Significado |
| --- | --- |
| `ready` | La copia es compatible y está lista para aplicar la modificación. |
| `outdated` | La copia se modificó con una versión anterior del modificador; `--apply` la actualiza. |
| `pending` | Hay una instalación interrumpida; `--apply` la completa. |
| `installed` | La copia ya está al día. |
| `applied` | `--apply` ha terminado de instalar la modificación. |

El código de salida indica cómo ha terminado la operación:

| Código | Significado |
| --- | --- |
| 0 | Correcto. |
| 1 | La operación ha fallado. El motivo se escribe en la salida de error. |
| 2 | Las opciones no son válidas. Se muestra la ayuda. |

## Windows

Abre PowerShell en la carpeta donde descomprimiste `modificador-evercold-benchmark-win-x64.zip`, la que contiene `modificador-evercold-benchmark-win-x64.exe`, y sustituye la ruta del ejemplo por la de tu copia.

```powershell
$copia = "$env:USERPROFILE\Downloads\ffxiv-evercold-bench-es-ES"
.\modificador-evercold-benchmark-win-x64.exe --validate $copia | ConvertFrom-Json
.\modificador-evercold-benchmark-win-x64.exe --apply $copia | ConvertFrom-Json
```

`ConvertFrom-Json` muestra el estado y el mensaje con los acentos correctos:

```text
state   : installed
message : La copia ya está al día. Español (ES) está disponible.
```

Canaliza siempre la salida, como en el ejemplo. El modificador es una aplicación con ventana y, si su salida no se canaliza, PowerShell no espera a que termine. Después de cada comando, `$LASTEXITCODE` contiene el código de salida.

Este ejemplo valida la copia y solo aplica la modificación cuando hace falta:

```powershell
$copia = "$env:USERPROFILE\Downloads\ffxiv-evercold-bench-es-ES"
$estado = .\modificador-evercold-benchmark-win-x64.exe --validate $copia | ConvertFrom-Json
if ($LASTEXITCODE -ne 0) { throw 'La copia no es válida.' }
if ($estado.state -ne 'installed') {
    .\modificador-evercold-benchmark-win-x64.exe --apply $copia | ConvertFrom-Json
}
```

## Linux

Extrae el paquete, entra en su carpeta y sustituye la ruta del ejemplo por la de tu copia. `realpath` convierte la ruta en la ruta real completa que exige el modificador.

```sh
tar -xzf modificador-evercold-benchmark-linux-x64.tar.gz
cd modificador-evercold-benchmark-linux-x64
copia=$(realpath -- "$HOME/Descargas/ffxiv-evercold-bench-es-ES")
./modificador-evercold-benchmark --validate "$copia"
./modificador-evercold-benchmark --apply "$copia"
```

La línea de comandos no necesita sesión gráfica, GTK ni Python. El JSON escribe los caracteres acentuados como secuencias de escape, por ejemplo `est\u00E1`. Si tienes Python, puedes leer solo el mensaje así:

```sh
./modificador-evercold-benchmark --validate "$copia" | python3 -c 'import json, sys; print(json.load(sys.stdin)["message"])'
```

Este ejemplo valida la copia y solo aplica la modificación cuando hace falta:

```sh
if ! estado=$(./modificador-evercold-benchmark --validate "$copia" | python3 -c 'import json, sys; print(json.load(sys.stdin)["state"])'); then
    echo 'La copia no es válida.' >&2
elif [ "$estado" != installed ]; then
    ./modificador-evercold-benchmark --apply "$copia"
fi
```

Después de aplicar la modificación, añade el lanzador a Steam como se explica en la [guía de Linux](linux-setup.md#4-añade-el-lanzador-a-steam).
