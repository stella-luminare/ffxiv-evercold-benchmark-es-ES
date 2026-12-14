# Mod development

[Versión en español](development.md)

This guide explains how the code is organised, how to build and check both editions of the mod, and what the patch does to the benchmark copy. To prepare or regenerate texts and images, see the [asset guide](assets.en.md).

The Windows and Linux editions share the same C# engine. The Windows edition uses Windows Forms, and the Linux edition uses GTK 3 through PyGObject. Both build from the prepared assets in the repository, so you do not need a copy of the benchmark to build them.

## Requirements

| To | You need |
| --- | --- |
| Build | The .NET SDK 10.0.300 or a later patch in the 10.0.3xx band, as pinned in [global.json](../global.json). The first build needs NuGet access. |
| Run the checks and tools | Python 3 with the dependencies in [tools/requirements.txt](../tools/requirements.txt): `python -m pip install -r tools/requirements.txt`. |
| Test the Linux wizard | GTK 3 and PyGObject for the system Python 3, Xvfb and `dbus-run-session`. |
| Analyse the Python scripts | Ruff and Pyright, at the versions in [tools/requirements-dev.txt](../tools/requirements-dev.txt), which also installs the dependencies above. |

On Linux, use `python3` in the commands if `python` is not Python 3.

## Repository layout

| Path | Contents |
| --- | --- |
| [src/Core](../src/Core/) | Shared engine: a `net10.0` library with the embedded resources, Mono.Cecil and the licence notices. Both executables reference it. |
| [src/Windows](../src/Windows/) | Windows Forms executable. A mutex limits the wizard to one window per session. |
| [src/Linux](../src/Linux/) | ELF executable that opens the GTK wizard in [ui.py](../src/Linux/ui.py) through `/usr/bin/python3`. The UI runs validation and patching in a separate process. |
| [src/Directory.Build.props](../src/Directory.Build.props) | Properties shared by the three projects, including the version shown by the wizards. |
| [assets](../assets/) | Build inputs and editable source material. |
| [tools](../tools/) | Tools to regenerate the assets and package the Linux edition. [tools/typings](../tools/typings/) holds Pyright type declarations for dependencies that do not ship them. |
| [tests](../tests/) | Checks for the resources, a patched copy, and each edition's protections and wizard. |
| [pyproject.toml](../pyproject.toml) | Ruff and Pyright settings. |

Main files of the shared engine:

| File | Responsibility |
| --- | --- |
| [CommandLine.cs](../src/Core/CommandLine.cs) | Shared command line: `--validate`, `--apply`, `--version`, `--banner`, `--help` and the JSON output read by the Linux wizard. `--banner` writes that wizard's PNG header to standard output. |
| [PatchInstaller.cs](../src/Core/PatchInstaller.cs) | Path and hash validation, private file selection, target locking, staging and recovery. |
| [Platform](../src/Core/Platform/) | `PlatformFiles` protects the original folder with the same rule on both systems. `WindowsFiles` and `LinuxFiles` provide file identity, hard links, locking and process detection. |
| [PatchCatalog.cs](../src/Core/PatchCatalog.cs) | Reads the manifest, launcher keys and native text replacements. |
| [LauncherPatch.cs](../src/Core/LauncherPatch.cs) and [Pex.cs](../src/Core/Pex.cs) | Verify all six PEX tables and add the language to the selector and INI, the agreement, images, client selection, and the system summary and readable text under Proton. |
| [SqPack.cs](../src/Core/SqPack.cs) and [PngAsset.cs](../src/Core/PngAsset.cs) | Read and write packages, check the original EXD cells and install textures in the Spanish packages. |

Code, identifiers and comments are in English. Text shown to users is in Spanish.

## Build

Run every command from the repository root. Build outputs go to `dist/` and the `bin/` and `obj/` folders, which are excluded from version control, as is artwork extracted from a benchmark copy into `reference-art/`.

### Shared engine

Works on Windows and Linux:

```sh
dotnet build ./src/Core/EvercoldBenchmarkPatcher.Core.csproj -c Release
```

On Windows, `dotnet build ./Evercold.slnx -c Release` also builds both executables. To work in an IDE, open [Evercold.slnx](../Evercold.slnx).

### Windows edition

On Windows:

```powershell
dotnet publish ./src/Windows/EvercoldBenchmarkPatcher.Windows.csproj -c Release -r win-x64 --self-contained true -p:PublishSingleFile=true -p:DebugType=None -o ./dist
```

The result is `dist/modificador-evercold-benchmark-win-x64.exe`, which includes its runtime. Distribute it together with the `dist/licenses/` notices folder.

### Linux edition

On Linux or Windows:

```sh
python3 tools/build-linux.py
```

On Windows you can also use `py -3 tools/build-linux.py`. The script publishes a self-contained `linux-x64` executable and packages it with `ui.py`, the window icon, the Buy Me a Coffee mark, the licence notices and the Spanish and English documentation with its screenshots. The result is `dist/modificador-evercold-benchmark-linux-x64.tar.gz`. Keep the extracted files together.

## Check

| Script | What it checks | Where |
| --- | --- | --- |
| [verify-resources.py](../tests/verify-resources.py) | That the resources embedded in the engine match the ones in the repository. | Windows and Linux |
| [build-agreement.py](../tools/build-agreement.py) `--check` | That the RTF agreement matches its text, `agreement-es.txt`. | Windows and Linux |
| [check-revisions.py](../tools/check-revisions.py) | That text or artwork changes since the latest release tag raise their revision. | Windows and Linux |
| [verify-windows-safety.py](../tests/verify-windows-safety.py) | File protections of the Windows executable. | Windows |
| [verify-linux-safety.py](../tests/verify-linux-safety.py) | File protections of the Linux executable. | Linux |
| [verify-linux-ui.py](../tests/verify-linux-ui.py) | The GTK wizard. | Linux |
| [verify-packages.py](../tests/verify-packages.py) | The packages of an already patched copy. | Windows and Linux |

### Embedded resources

After building the shared engine:

```sh
python ./tests/verify-resources.py
python ./tools/build-agreement.py --check
python ./tools/check-revisions.py
```

`verify-resources.py` compares the names and SHA-256 hashes of the catalogue, agreement, wizard header and 70 PNG images against the copies embedded in the shared assembly.

### Windows edition protections

```powershell
python tests/verify-windows-safety.py ./dist/modificador-evercold-benchmark-win-x64.exe
```

The test runs the mod against synthetic files and checks the command line, protection of the original folder, relative and network paths, junctions and symbolic links, hard links, the manifest and the cross-process lock. With `--copy PATH` and a disposable copy that is not yet patched, it also checks that a process running inside the copy prevents patching.

### Linux edition protections and wizard

With the package extracted:

```sh
python3 tests/verify-linux-safety.py /path/to/modificador-evercold-benchmark
dbus-run-session -- xvfb-run -a /usr/bin/python3 tests/verify-linux-ui.py --expect-display x11
```

The first test checks file protections. The second opens the wizard on a virtual X server and checks its controls. To test it on Wayland, run the same script inside a Wayland session with `--expect-display wayland`. With `--backend PATH_TO_ELF --copy TEST_DIRECTORY`, the wizard applies the real patch to that copy.

### Patched copy

```sh
python ./tests/verify-packages.py <path-to-patched-copy>
```

The check reads the copy and compares the Spanish cells, the pages in the other languages and the index entries for scoreboard textures, clan headings and ratings. It compares their decoded pixels with the project PNGs.

### Manual launcher check

The [command-line guide](command-line.en.md) describes the options, states and exit codes, which are the same on Windows and Linux. In the launcher of a patched copy:

- **Language selection and persistence:** switch to Spanish, select another language, switch back to Spanish, then close and reopen the launcher.
- **Benchmark labels:** run a brief 1920 × 1080 windowed preview and close the client as soon as the label is visible.

### Static analysis

With `python -m pip install -r tools/requirements-dev.txt`:

```sh
ruff check .
pyright
```

### Continuous integration

On GitHub, [ci.yml](../.github/workflows/ci.yml) runs on every push to the main branch and on every pull request. It repeats the checks that do not need a benchmark copy:

| Job | System | What it does |
| --- | --- | --- |
| Static analysis and resources | Ubuntu | Ruff, Pyright, the RTF agreement, `check-revisions.py` and `verify-resources.py` against the built shared engine. |
| Windows edition | Windows | Builds the solution, publishes the executable and runs `verify-windows-safety.py`. |
| Linux edition | Ubuntu | Packages the Linux edition, runs `verify-linux-safety.py` on the extracted package and `verify-linux-ui.py` on a virtual X server. |

The Windows `.zip` and the Linux `.tar.gz` packages are kept as artifacts of the run. `verify-packages.py` and the `--copy` tests need a benchmark copy, so they are run by hand.

The workflow actions are pinned by SHA. [Dependabot](../.github/dependabot.yml) proposes monthly updates for the actions and for the versions pinned in `tools/requirements*.txt`.

### Publish a version

[release.yml](../.github/workflows/release.yml) prepares the version when a `v*` tag is pushed:

1. Change `<Version>` in [src/Directory.Build.props](../src/Directory.Build.props), commit and push the change.
2. Create an annotated tag with the release notes as its message and push it:

   ```sh
   git tag -a v1.0.1 -m "Release notes"
   git push origin v1.0.1
   ```

3. The workflow uses [check-release-tag.py](../tools/check-release-tag.py) to check that the tag matches the project version and is annotated. It then runs the full CI.
4. If everything passes, it creates a draft release with `modificador-evercold-benchmark-win-x64.zip`, `modificador-evercold-benchmark-linux-x64.tar.gz`, `SHA256SUMS` and build provenance for both packages. The notes come from the tag message.
5. Review the draft on the GitHub Releases page and publish it.

A suffix such as `-rc.1`, in the tag and in `<Version>`, marks the version as a pre-release. The Windows package contains a `modificador-evercold-benchmark-win-x64` folder with the executable and the `licenses` folder. Verify the provenance with `gh attestation verify FILE --repo OWNER/REPOSITORY`.

## How the patch works

### Language in the launcher and client

The launcher saves `LANGUAGE=7` in `ffxivbenchmarklauncher.ini` for **Español (ES)**. When Spanish is selected, it starts `game/ffxiv_dx11.es01.exe` with `SYS.Language=1`. This client reads translated pages, clan headings, scoreboard textures and the final-scene ratings from `game/sqes01`. The other languages use the official client and packages in the copy. Character appearance files retain the benchmark's format.

The client also reads `LANGUAGE` from that INI file and, with the value 7, does not show the final rating. The Spanish client therefore looks up `LANGUAGX` instead, a key that does not exist, and keeps the language from its arguments.

Without a saved language, the original launcher picks one from the system locale. It only recognises Japanese, English, German, French, Chinese and Korean, and in Europe it turns any other language into English. The modified launcher selects Spanish for any `es-*` locale, such as `es-ES` or `es-MX`, and keeps the original detection for the others.

A copy of a benchmark that has already been run keeps the language detected at that time. So on the first activation the mod sets the language saved in the copy's `ffxivbenchmarklauncher.ini`, if there is one, to `LANGUAGE=7` and `REGION=3`. Later updates leave that file alone.

### Protecting the original folder

Before staging files, the mod checks the manifest and the target path:

- On both systems it reserves the directory name `ffxiv-evercold-bench` for the original benchmark folder and rejects that directory and its descendants.
- It looks for a directory with that name next to the target and next to each parent directory. If one exists, it compares file and directory identities on the volume to reject aliases and copies that share files with it through hard links.
- It rejects reparse points and symbolic links in the path.
- On Linux it also checks mounts: it rejects nested mounts in the target and looks for the original folder at other mount points of the same file system. For a document portal alias, enter the actual local path.

Both editions acquire an exclusive lock on the target copy while applying the patch.

### Staging, activation and recovery

The `.evercold-es-ES` directory in the copy holds a backup of the original launcher, staged files and the installation state, `installation.json`.

1. The mod prepares the client, packages and launcher. It copies packages that need changes and, for the others, tries to create hard links within the copy. If the volume does not allow it, it copies them too.
2. It checks the hashes and saves the installation state.
3. It activates the patch by replacing the launcher with `File.Replace`.

After an interruption, the next run reads the installation state and checks which files are present before continuing. `installed` means the installation is complete. If the process stops before saving the state, the next attempt prepares the patch again, and previous temporary files can still occupy space in the copy.

The launcher and the native packages have separate revision numbers, so a launcher-only update can reuse the prepared packages. An installed copy is only prepared again when its revision grows: `Revision` for the client and the packages, and `LauncherRevision` for the launcher, in [PatchInstaller.cs](../src/Core/PatchInstaller.cs). [check-revisions.py](../tools/check-revisions.py) compares the texts and artwork of each part with the latest release tag and fails if they changed without raising the matching revision. It does not see code changes, so a code change that alters the patched result needs the revision raised by hand.

### Linux wizard and Proton

`Gtk.Application` reuses the open window through the session bus, and a per-user lock also covers sessions without a bus. The window has a fixed width of 540 pixels and cannot be resized. Its header shows the launcher image, which it obtains from the executable with `--banner`, and it uses the `Gtk.FileChooserNative` folder chooser, which GTK can delegate to the desktop portal. The path field also lets users select their copy in a minimal Wayland session. [GTK documentation](https://docs.gtk.org/gtk3/class.FileChooserNative.html).

Select the Proton version in the Steam shortcut's properties; Steam manages the compatibility tools and the runtime environment. The mod only changes the selected copy and shows the path to its Windows launcher when finished. You can switch Proton versions in Steam without reapplying the patch. [Valve's Proton documentation](https://github.com/ValveSoftware/Proton) and [Steam Support](https://help.steampowered.com/en/faqs/view/4B8B-9697-2338-40EC).

### Launcher text under Wine and Proton

The launcher never sets a font, so it uses the system message font. Under Wine that is Wine's Tahoma, which is hard to read at the launcher's size. WPF also joins “fi” into a ligature, and each ligature leaves a missing-glyph box at the end of the line, for example “Ajustes gráficos 1□” or the German “Grafik 1□”.

When the patched launcher detects Wine, because the `WINEDATADIR` variable exists, it applies three changes to every window, in every language:

- **Font:** one the Proton prefix provides, chosen by language. Arial (Liberation Sans) for the European languages, MS UI Gothic for Japanese, Microsoft YaHei for Chinese and Malgun Gothic for Korean. Each list adds the other Asian fonts as fallbacks, so the selector shows every language name.
- **Ligatures:** turned off.
- **Text formatting:** `Display`, which renders small text sharper.

The changes apply when each window opens and again when the language changes. On Windows the launcher keeps its original font.

## Translation and visual changes

### Text

- When reviewing a string, retain the row identifier, source text and control's purpose.
- Follow the [translation guide](translation.en.md).

### Text rendered into images

- Compare the result with the same control in the reference languages. Check both button states, the baseline, ink width and letter spacing.
- When you change a string or its generator, include the regenerated assets used by the build in the same change.

### Documentation

The [Spanish README](../README.md) and [English README](../README.en.md) should describe the same behaviour and limitations. The same applies to each guide in `docs` and its English version.
