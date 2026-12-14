# Using the mod on Windows

[Guía en español](windows-setup.md) · [Back to the README](../README.en.md)

The mod adds **Español (ES)** to the language selector of the FINAL FANTASY XIV: Evercold benchmark. It works on a copy of the benchmark folder and leaves the original folder untouched. Nothing else needs to be installed: it includes its own runtime.

## Before you start

- Download the Evercold benchmark for Windows from the [official website](https://eu.finalfantasyxiv.com/benchmark/), extract the downloaded archive and check that it starts. The benchmark is not installed: it runs from the extracted folder.
- Close the launcher and the benchmark if they are open.
- Keep about 7 GB free on the drive where you will store the copy. That is what it takes on an NTFS drive, where the patch reuses most files through hard links. Drives without hard links, such as those formatted as exFAT, need about 12 GB.

## 1. Copy the benchmark

1. Open File Explorer and find the folder where you extracted the benchmark, usually **Downloads**. It is called `ffxiv-evercold-bench` and contains `ffxiv-evercold-bench.exe` and the `game` folder.
2. Copy the whole folder and paste it in the same location. File Explorer names the copy `ffxiv-evercold-bench - Copy`.
3. Rename the copy to `ffxiv-evercold-bench-es-ES`. The name `ffxiv-evercold-bench` is reserved for the original folder, which the mod never touches.

The copy should show `ffxiv-evercold-bench.exe` and the `game` folder at the same level. Instead of copying the folder, you can also extract the downloaded archive again somewhere else and name the resulting folder `ffxiv-evercold-bench-es-ES`.

## 2. Apply the patch

The wizard is in Spanish. The English meaning of each button is given in brackets.

1. Download `modificador-evercold-benchmark-win-x64.zip` from the repository's Releases page, extract it and run `modificador-evercold-benchmark-win-x64.exe` from the extracted folder.

   ![The wizard when it opens, with an empty folder field and the Examinar… (Browse), Validar carpeta (Validate folder) and Cerrar (Close) buttons.](images/windows-wizard-start.png)

2. Click **Examinar…** (Browse), select the `ffxiv-evercold-bench-es-ES` folder and click **Validar carpeta** (Validate folder). You can also type the path; for example, `%USERPROFILE%\Downloads\ffxiv-evercold-bench-es-ES` is the copy in your Downloads folder. The wizard checks that the 51 files in the copy match the supported benchmark version. This can take a moment.
3. When **Copia validada** (Copy validated) appears, click **Aplicar modificación** (Apply modification).

   ![The wizard shows Copia validada with the path %USERPROFILE%\Downloads\ffxiv-evercold-bench-es-ES and the Aplicar modificación button.](images/windows-wizard-validated.png)

4. Wait for **Español disponible** (Spanish available). Click **Ejecutar prueba** (Run benchmark) to start the copy’s launcher.

   ![The wizard shows Español disponible and the Ejecutar prueba button.](images/windows-wizard-installed.png)

## 3. Select Spanish in the launcher

The first time, the launcher shows the licence agreement, already in Spanish. If it appears in another language, which can happen when the system is not in Spanish, open the selector in the top-right corner and choose **Español (ES)**. The Spanish agreement is an unofficial translation; select **English (UK)** to read the original.

![The licence agreement in Spanish, with Español (ES) selected in the language selector.](images/windows-agreement-es.png)

Accepting the agreement opens the main screen, also in Spanish. The launcher remembers the language when you close it, and you can switch to any other language from its language selector.

To use the benchmark in Spanish later, run `ffxiv-evercold-bench.exe` from the `ffxiv-evercold-bench-es-ES` folder. You can create a desktop shortcut if you like.

## Update or resume

Run the mod again, select the same copy and click **Validar carpeta**:

- If a newer version of the mod changes the patch or an installation was interrupted, the wizard offers **Aplicar modificación**.
- If the copy is up to date, it shows **Español disponible** and the **Ejecutar prueba** button.

Do not delete the hidden `.evercold-es-ES` folder in the copy. It holds the installation state and a copy of the original launcher, which the mod needs to update or resume.

## FAQ

### The wizard says “La carpeta original está protegida” (The original folder is protected). What should I do?

You selected the benchmark's original folder or a folder inside it. The mod never changes it. Make a copy with another name, as described in [step 1](#1-copy-the-benchmark), and select that.

### Why does it ask me to close the benchmark and the character editor?

The message “Cierra la prueba y el editor antes de aplicar la modificación.” (Close the benchmark and the character editor before applying the modification.) means the launcher, the benchmark or the character editor is still open. Close them and click **Aplicar modificación** again.

### Why is the copy not validated?

- **“Falta un archivo o su tamaño es distinto…” or “Huella distinta o archivo ausente…” (a file is missing or differs):** the copy comes from another benchmark version or has modified files. Copy the original folder again or extract the downloaded archive again.
- **“La copia comparte… con el original.” (The copy shares a file with the original):** the copy was made with links instead of copying the files. Copy it again in File Explorer.

### Can I apply the patch without opening the window?

Yes, from PowerShell. See the [command-line guide](command-line.en.md).

### How do I go back to the original benchmark?

The original folder is untouched: run `ffxiv-evercold-bench.exe` from `ffxiv-evercold-bench`. If you no longer want the Spanish version, delete the `ffxiv-evercold-bench-es-ES` copy.
