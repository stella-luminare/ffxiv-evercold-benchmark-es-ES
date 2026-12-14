# Using the mod from the command line

[Guía en español](command-line.md) · [Back to the README](../README.en.md)

You can run the Windows and Linux mods without opening the wizard window. They perform the same checks and apply the same patch. This is useful to automate the installation or to patch a copy on a machine without a desktop, for example over SSH.

First prepare an independent copy of the benchmark as described in the [Windows guide](windows-setup.en.md#1-copy-the-benchmark) or the [Linux guide](linux-setup.en.md#1-copy-the-benchmark).

## Options

| Option | What it does |
| --- | --- |
| `--validate FOLDER` | Checks the copy without changing it and reports its state. |
| `--apply FOLDER` | Checks the copy and applies, updates or resumes the patch. |
| `--version` | Shows the mod version. |
| `--help` | Shows the usage text. |

Without options, the mod opens the graphical wizard.

## Output

`--validate` and `--apply` write a JSON object with two fields to standard output: `state`, the state of the copy, and `message`, an explanation in Spanish.

| `state` | Meaning |
| --- | --- |
| `ready` | The copy is supported and ready to be patched. |
| `outdated` | The copy was modified with an earlier version of the mod; `--apply` updates it. |
| `pending` | An installation was interrupted; `--apply` completes it. |
| `installed` | The copy is already up to date. |
| `applied` | `--apply` has finished installing the patch. |

The exit code shows how the operation ended:

| Code | Meaning |
| --- | --- |
| 0 | Success. |
| 1 | The operation failed. The reason is written to standard error. |
| 2 | The options are not valid. The usage text is shown. |

## Windows

Open PowerShell in the folder where you extracted `modificador-evercold-benchmark-win-x64.zip`, the one that contains `modificador-evercold-benchmark-win-x64.exe`, and replace the example path with the path to your copy.

```powershell
$copy = "$env:USERPROFILE\Downloads\ffxiv-evercold-bench-es-ES"
.\modificador-evercold-benchmark-win-x64.exe --validate $copy | ConvertFrom-Json
.\modificador-evercold-benchmark-win-x64.exe --apply $copy | ConvertFrom-Json
```

`ConvertFrom-Json` shows the state and the message with the accents intact:

```text
state   : installed
message : La copia ya está al día. Español (ES) está disponible.
```

Always pipe the output, as in the example. The mod is a windowed application, and PowerShell does not wait for it to finish unless its output is piped. After each command, `$LASTEXITCODE` holds the exit code.

This example validates the copy and applies the patch only when needed:

```powershell
$copy = "$env:USERPROFILE\Downloads\ffxiv-evercold-bench-es-ES"
$result = .\modificador-evercold-benchmark-win-x64.exe --validate $copy | ConvertFrom-Json
if ($LASTEXITCODE -ne 0) { throw 'The copy is not valid.' }
if ($result.state -ne 'installed') {
    .\modificador-evercold-benchmark-win-x64.exe --apply $copy | ConvertFrom-Json
}
```

## Linux

Extract the package, enter its directory and replace the example path with the path to your copy. `realpath` turns it into the full physical path the mod requires.

```sh
tar -xzf modificador-evercold-benchmark-linux-x64.tar.gz
cd modificador-evercold-benchmark-linux-x64
copy=$(realpath -- "$HOME/Downloads/ffxiv-evercold-bench-es-ES")
./modificador-evercold-benchmark --validate "$copy"
./modificador-evercold-benchmark --apply "$copy"
```

The command line does not need a graphical session, GTK or Python. The JSON writes accented characters as escape sequences, for example `est\u00E1`. If Python is available, you can read only the message like this:

```sh
./modificador-evercold-benchmark --validate "$copy" | python3 -c 'import json, sys; print(json.load(sys.stdin)["message"])'
```

This example validates the copy and applies the patch only when needed:

```sh
if ! state=$(./modificador-evercold-benchmark --validate "$copy" | python3 -c 'import json, sys; print(json.load(sys.stdin)["state"])'); then
    echo 'The copy is not valid.' >&2
elif [ "$state" != installed ]; then
    ./modificador-evercold-benchmark --apply "$copy"
fi
```

After patching, add the launcher to Steam as described in the [Linux guide](linux-setup.en.md#4-add-the-launcher-to-steam).
