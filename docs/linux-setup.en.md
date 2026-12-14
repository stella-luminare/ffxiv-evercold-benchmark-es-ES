# Using the mod on Linux

[Guía en español](linux-setup.md) · [Back to the README](../README.en.md)

The mod adds **Español (ES)** to the language selector of the FINAL FANTASY XIV: Evercold benchmark. It works on a copy of the benchmark folder and leaves the original folder untouched.

Linux uses the Windows benchmark. The process has two parts: first the Linux mod prepares the copy, then Steam runs its launcher with Proton. If you use a Steam Deck, follow the same steps and also see the [Steam Deck](#steam-deck) section.

## Before you start

- You need x86-64 Linux with a graphical desktop and Steam. The mod package includes its .NET runtime; the wizard window uses GTK 3 and the system Python 3.
- Download the Evercold benchmark for Windows from the [official website](https://eu.finalfantasyxiv.com/benchmark/) and extract the downloaded archive. It is the same version as on Windows and is not installed: it runs from the extracted folder.
- Keep about 7 GB free on the drive where you will store the copy. That is what it takes on file systems with hard links, such as ext4 or Btrfs, where the patch reuses most files. Drives without hard links, such as those formatted as exFAT, need about 12 GB. On Btrfs, if you make the copy with `cp -r` in a terminal, it shares its data with the original and, once patched, takes only about 0.6 GB more.
- Close the launcher and the benchmark if they are open.
- Download `modificador-evercold-benchmark-linux-x64.tar.gz` from the repository's Releases page.

### Check the wizard's dependencies

Run this command in a terminal:

```sh
/usr/bin/python3 -c 'import gi; gi.require_version("Gtk", "3.0"); from gi.repository import Gtk; print(Gtk.get_major_version())'
```

If it prints `3`, you are ready. SteamOS and Bazzite include these dependencies out of the box. If it prints an error, install PyGObject and GTK 3 with your distribution's package manager and run the check again:

- **Ubuntu and Debian**

  ```sh
  sudo apt update
  sudo apt install python3-gi gir1.2-gtk-3.0
  ```

- **CachyOS and Arch Linux**

  ```sh
  sudo pacman -Syu --needed python-gobject gtk3
  ```

## 1. Copy the benchmark

1. Open your file manager and find the folder where you extracted the benchmark, usually **Downloads**. It is called `ffxiv-evercold-bench` and contains `ffxiv-evercold-bench.exe` and the `game` folder.
2. Copy the entire folder and paste it in the same location.
3. Name the copy `ffxiv-evercold-bench-es-ES`. The name `ffxiv-evercold-bench` is reserved for the original folder, which the mod never touches.

Opening the copy should show `ffxiv-evercold-bench.exe` and the `game` folder at the same level. You can also make the copy from a terminal:

```sh
cp -r ~/Downloads/ffxiv-evercold-bench ~/Downloads/ffxiv-evercold-bench-es-ES
```

On Btrfs, as used by CachyOS, `cp` finishes instantly: the copy shares its data with the original without linking its files, so the mod accepts it as an independent copy.

## 2. Run the mod

In the folder where you saved `modificador-evercold-benchmark-linux-x64.tar.gz`, extract the package and run the mod as your regular user, without `sudo`:

```sh
tar -xzf modificador-evercold-benchmark-linux-x64.tar.gz
cd modificador-evercold-benchmark-linux-x64
./modificador-evercold-benchmark
```

The wizard opens.

![The wizard when it opens on Linux, with an empty Ruta de la copia (Copy path) field and the Examinar… (Browse), Validar carpeta (Validate folder) and Cerrar (Close) buttons.](images/linux-wizard-start.png)

## 3. Apply the patch

1. Click **Examinar…** (Browse), select the `ffxiv-evercold-bench-es-ES` folder and click **Validar carpeta** (Validate folder). You can also type the path; the wizard accepts `~` for your home folder, for example `~/Downloads/ffxiv-evercold-bench-es-ES`. The wizard checks that the copy's 51 files match the supported benchmark version. This can take a moment.
2. When **Copia validada** (Copy validated) appears, click **Aplicar modificación** (Apply modification).

   ![The wizard shows Copia validada with the path ~/Descargas/ffxiv-evercold-bench-es-ES and the Aplicar modificación button.](images/linux-wizard-validated.png)

3. Wait for **Español disponible** (Spanish available). Click **Copiar ruta del lanzador** (Copy launcher path): you will need it in the next step.

   ![The wizard shows Español disponible, the Steam instructions, the launcher path and the Copiar ruta del lanzador (Copy launcher path) button.](images/linux-wizard-installed.png)

You can also apply the patch from a terminal without opening the window. See the [command-line guide](command-line.en.md#linux).

## 4. Add the launcher to Steam

1. In Steam, open **Games → Add a Non-Steam Game to My Library → Browse** and select the copy's `ffxiv-evercold-bench.exe`, whose path you copied in the previous step. [Steam Support](https://help.steampowered.com/en/faqs/view/4B8B-9697-2338-40EC).
2. In your library, open the new shortcut's **Properties → Compatibility**. Enable the option to force a compatibility tool and choose a Proton version; it has been tested with Proton 10.0 and 11.0. You can change it later without reapplying the patch. [Valve's Proton documentation](https://github.com/ValveSoftware/Proton).

If your Steam is installed through Flatpak and cannot see the copy, see [Steam cannot see the copy](#steam-cannot-see-the-copy) in the FAQ.

## 5. Run the benchmark in Spanish

Start the shortcut from your Steam library. The first time, the launcher shows the licence agreement, already in Spanish. If it appears in another language, which can happen when the system is not in Spanish, open the selector in the top-right corner and choose **Español (ES)**. The Spanish agreement is an unofficial translation; you can read the original by choosing **English (UK)**.

Accepting the agreement opens the main screen, also in Spanish. The launcher remembers the language when you close it, and you can switch to any other language from its language selector. From the main screen you can start the benchmark with **Iniciar** (Start), open character creation with **Seleccionar o crear un personaje** (Select or create a character), and choose the resolution, display mode and graphics quality under **Cambiar ajustes** (Change settings).

Under Proton, the launcher's system summary shows the host system instead of “Windows 10”, for example “SteamOS 3.9.7 (Proton 10.0-4)”. Plain Wine shows “(Wine)”.

## Update or resume

Run the mod again, select the same copy and click **Validar carpeta**:

- If a newer version of the mod changes the patch or an installation was interrupted, the wizard offers **Aplicar modificación**.
- If the copy is up to date, it shows **Español disponible**.

Do not delete the hidden `.evercold-es-ES` folder in the copy. It holds the installation state and a copy of the original launcher, which the mod needs to update or resume.

## Steam Deck

On the Steam Deck, you use the mod in **Desktop Mode** and then run the benchmark in Game Mode. SteamOS already includes the wizard's dependencies, and the screenshots in this guide were taken on a Steam Deck.

1. Switch to **Desktop Mode** and follow steps [1](#1-copy-the-benchmark) to [4](#4-add-the-launcher-to-steam). Under **Compatibility**, choose **Proton 10.0**.
2. Return to Game Mode and start the shortcut.
3. In the launcher, open **Cambiar ajustes → Pantalla** (Change settings → Display) and choose **Pantalla completa** (Full screen) at **1280 × 800**. Under **Ajustes gráficos** (Graphics settings), choose **Alto (portátil)** (High, laptop).
4. To keep the launcher windows from looking blurry, open the Quick Access menu (**···**) → **Performance** and set **Scaling Mode** to **Integer**. The windows are 928 × 508 pixels, and by default gamescope stretches them to fill the screen.

![The Spanish launcher on a Steam Deck. The summary shows SteamOS 3.9.7 with Proton 10.0-4, Steam Deck LCD, the RADV VANGOGH GPU and 1280x800 Standard (laptop) in full screen.](images/steamdeck-launcher.png)

The launcher identifies the device as “Steam Deck LCD (AMD Custom APU 0405)” or “Steam Deck OLED (AMD Custom APU 0932)”.

### Recommended settings

One full run per preset on the console's own screen, in full screen, docked to power, with the APU at about 62 °C:

| Launcher preset | Resolution | Upscaling | Score | Rating | Average FPS |
| --- | --- | --- | ---: | --- | ---: |
| Estándar (portátil) — Standard (laptop) | 1280 × 800 | AMD FSR | 7138 | Bueno — Fairly High | 41.4 |
| Estándar (sobremesa) — Standard (desktop) | 1280 × 800 | AMD FSR | 7121 | Bueno — Fairly High | 41.3 |
| **Alto (portátil) — High (laptop)** | **1280 × 800** | **AMD FSR** | **6963** | **Bueno — Fairly High** | **40.5** |
| Alto (sobremesa) — High (desktop) | 1280 × 800 | AMD FSR | 6200 | Bueno — Fairly High | 36.1 |
| Máximo — Maximum | 1280 × 800 | AMD FSR | 4978 | Normal — Standard | 28.7 |

The first three presets are within one frame per second of each other. At this resolution the CPU is the limit, so **Alto (portátil)** gives a better image at almost no cost. **Alto (sobremesa)** and **Máximo** clearly reduce performance.

The Deck screen is 16:10. The benchmark scenes are framed at 16:9 and show black bars above and below. This is intended. The launcher's **Pantalla** tab notes that the score covers the whole selected resolution.

With an external monitor or a capture card you can choose **1280 × 720**, which matches the 16:9 framing of the scenes and leaves no black bars. One full-screen run, recorded with an external capture card, which uses no resources on the console:

| Launcher preset | Resolution | Upscaling | Score | Rating |
| --- | --- | --- | ---: | --- |
| Alto (portátil) — High (laptop) | 1280 × 720 | AMD FSR | 7180 | Bueno — Fairly High |

It is 3% above the same settings at 1280 × 800, a difference of the order of the variation between runs: in both cases the scenes cover 1280 × 720 pixels.

### Running the benchmark in Desktop Mode

This is not necessary, but if you prefer to test without leaving Desktop Mode:

- To get the same integer scaling as in Game Mode, put this line in the shortcut's **Properties → General → Launch Options**. Game Mode does not need it.

  ```sh
  gamescope -w 1280 -h 800 -W 1280 -H 800 -f -S integer -- "%command%"
  ```

- KDE turns the screen off after a few minutes without input, even while the benchmark is running. Disable screen power saving in **System Settings → Power Management** or block sleep from the battery and brightness icon in the system tray.

## FAQ

### The wizard does not open and says it needs GTK 3 and PyGObject

Install the dependencies as described in [Check the wizard's dependencies](#check-the-wizards-dependencies).

### The folder chooser is clipped, off screen or does not open

Close it with **Esc** and type the copy's path into the wizard. On Hyprland with the desktop portal enabled, install a file chooser provider such as `xdg-desktop-portal-gtk`. [Hyprland documentation](https://wiki.hypr.land/faq/).

### The wizard does not accept the path I chose

- **“La carpeta o uno de sus archivos pasa por un enlace o punto de montaje.” (The folder or one of its files goes through a link or mount point):** the path goes through a symbolic link. This happens on Bazzite and other atomic systems, where `/home` links to `/var/home`. Type the copy's real path, which you get with `realpath -- ~/Downloads/ffxiv-evercold-bench-es-ES`.
- **“Pega la ruta local completa de la copia en el campo de carpeta.” (Paste the full local path of the copy into the folder field):** the file chooser returned a temporary desktop portal path under `/run/user/…/doc`. Type the copy's real path.

### The wizard says “La carpeta original está protegida” (The original folder is protected). What should I do?

You selected the benchmark's original folder or a folder inside it. The mod never changes it. Make a copy with another name, as described in [step 1](#1-copy-the-benchmark), and select that.

### Why does it ask me to close the benchmark and the character editor?

The message “Cierra la prueba y el editor antes de aplicar la modificación.” (Close the benchmark and the character editor before applying the modification.) means the launcher, the benchmark or the character editor is still open. Close them and click **Aplicar modificación** again.

### Why is the copy not validated?

- **“Falta un archivo o su tamaño es distinto…” or “Huella distinta o archivo ausente…” (a file is missing or differs):** the copy comes from another benchmark version or has modified files. Copy the original folder again or extract the downloaded archive again.
- **“La copia comparte… con el original.” (The copy shares a file with the original):** the copy was made with links instead of copying the files. Copy it again in your file manager or with `cp -r`.

### Steam cannot see the copy

Steam installed through Flatpak cannot see every folder. Close Steam, run the following command with the real path to your copy and reopen Steam. [Flatpak filesystem permissions](https://docs.flatpak.org/en/latest/sandbox-permissions.html#filesystem-access).

```sh
flatpak override --user --filesystem="/actual/path/to/ffxiv-evercold-bench-es-ES" com.valvesoftware.Steam
```

### On Hyprland, the launcher fills the whole screen

Some Hyprland configurations, such as CachyOS's default one, send every Steam game window to full screen. The launcher gets the same treatment and ends up at the top of the screen on a black background. You do not need to change the system configuration; put this line in the shortcut's **Properties → General → Launch Options**:

```sh
env -u SteamGameId -u SteamAppId %command%
```

Hyprland then treats the launcher as a normal, floating, centred window. The benchmark still fills the screen if you choose that in its settings. Do not use this option in Steam Deck Game Mode, which needs those variables to show the benchmark.

### With several monitors, the benchmark uses another resolution or appears on another monitor

Proton numbers the monitors in XWayland's order, which does not always match the desktop's, and the launcher picks the first one. If the benchmark reports another monitor's resolution, open **Cambiar ajustes → Pantalla** and choose yours in **Pantalla principal**. Each option shows the graphics card's name followed by the monitor, such as `(\\.\DISPLAY2)`. With **Ventana sin bordes** (borderless window), the resolution becomes that monitor's. The launcher remembers the choice.

On monitors that are not 16:9, such as ultrawide ones, the benchmark shows the image in 16:9 with black bars at the sides, on Windows too. The score is calculated for the whole selected resolution.

### Can I apply the patch without opening the window?

Yes, from the terminal. See the [command-line guide](command-line.en.md#linux).

### How do I go back to the original benchmark?

The original folder is untouched. If you no longer want the Spanish version, remove the shortcut from your Steam library and delete the `ffxiv-evercold-bench-es-ES` copy.

## What has been checked

The official launcher uses WPF and .NET Framework, and Valve documents compatibility issues with launchers using these frameworks. With Proton 10.0-4, the patched launcher opened the agreement, the main screen, the benchmark and character creation. [Steamworks documentation](https://partner.steamgames.com/doc/steamhardware/proton).

The Linux mod was last checked on 8 December 2026. On two real machines the mod was applied and the benchmark ran through Steam and Proton. On two other systems, installed in virtual machines, the wizard was checked.

| System | Desktop | Machine | Benchmark with Proton |
| --- | --- | --- | --- |
| CachyOS | Hyprland 0.57.2 (Wayland) | Real | Yes, with Proton 11.0-3 |
| SteamOS 3.9.7 (Steam Deck LCD) | KDE Plasma and Game Mode | Real | Yes, with Proton 10.0-4 |
| Bazzite KDE 45.20261207 | KDE Plasma 6.8.4 (Wayland) | Virtual | No |
| Ubuntu 26.04.1 LTS | GNOME 50 (Wayland), X11, Weston and Sway | Virtual | No |

### On every system

- The mod was built inside Linux with .NET SDK 10.0.300.
- It recovered an installation interrupted after the wizard saved its installation state.
- After patching, the launcher, client and modified packages matched the Windows reference by SHA-256.
- Checks on the patched copy covered the 703 catalogue cells and the pixels of the 16 benchmark labels and 12 clan headings.

### CachyOS with Hyprland

A machine with CachyOS updated in December 2026, an NVIDIA graphics card and two monitors.

- **Wizard:** GTK 3 and PyGObject came preinstalled. The wizard opened as a native, floating Wayland window, and validated and patched a copy made with `cp -r` on Btrfs.
- **Launcher:** Steam ran it with Proton 11.0-3. The agreement opened directly in Spanish and the main screen's summary showed “CachyOS (Proton 11.0-3-x86_64)”. The text font was tested in Spanish, English, Japanese, Chinese and Korean, and every character displayed correctly, without boxes or clipping.
- **Hyprland:** with the launch option from [the Hyprland question](#on-hyprland-the-launcher-fills-the-whole-screen), the launcher floated centred, and the benchmark ran full screen.
- **Several monitors:** the launcher first picked the monitor XWayland lists first, which was not the desktop's main one. After choosing the right one in **Pantalla principal**, the benchmark used its resolution.
- **Benchmark:** it completed at 3840 × 2160 on “Máximo” (maximum) with DLSS. The final scene's rating and the launcher's result appeared in Spanish, and the 8 rating images were checked as well.

### Steam Deck

A Steam Deck LCD with SteamOS 3.9.7.

- **Wizard:** it applied the patch in Desktop Mode, on KDE Plasma.
- **Benchmark:** with Proton 10.0-4 it completed on all five quality presets. Character creation was checked in Spanish at 1280 × 800, with nested gamescope and integer scaling.

### In virtual machines

These checks ran on a Windows 11 host with an earlier, resizable version of the wizard without the header image. The window sizes in this section therefore do not apply to the current wizard, which has a fixed width of 540 pixels.

- **Bazzite KDE 45.20261207 (Kinoite)**, in a KDE Plasma and KWin 6.8.4 Wayland session: with GTK 3.24.52 and PyGObject 3.58.1 preinstalled, the wizard opened without installing anything. The folder chooser returned the physical path under `/var/home`, and the wizard validated and patched the copy. A second launch returned to the same window.
- **Ubuntu 26.04.1 LTS**:
  - On GNOME Shell and Mutter 50.1, in a GDM Wayland session, the executable opened the wizard and folder chooser. The wizard validated and patched a clean copy on ext4. It passed the Windows output comparison, repeat application and recovery after process termination.
  - On X11 with Xvfb, Weston 14.0.2 and Sway 1.11, the wizard controls and single-instance checks passed. In Sway the controls fit a 360-pixel-wide tile.
