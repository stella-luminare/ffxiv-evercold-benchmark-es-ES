#!/usr/bin/env python3
"""Native Linux wizard for the Evercold benchmark patcher."""

import json
import os
import sys
from pathlib import Path

try:
    # PyGObject exists only on Linux; on other systems the editor cannot resolve it.
    import gi  # pyright: ignore[reportMissingImports]

    gi.require_version("Gdk", "3.0")
    gi.require_version("GdkPixbuf", "2.0")
    gi.require_version("Gtk", "3.0")
    from gi.repository import Gdk, GdkPixbuf, Gio, GLib, Gtk, Pango  # pyright: ignore[reportMissingImports]
except (ImportError, ValueError):
    sys.exit("El asistente necesita GTK 3 y PyGObject para Python 3. Consulta el README.")


LAUNCHER = "ffxiv-evercold-bench.exe"
WIDTH = 540
# Same title and credits as Branding.cs in the shared engine; keep both in step.
TITLE = "Modificador es-ES - FFXIV Evercold Benchmark"
AUTHOR = "Stella Luminare"
SUPPORT_TEXT = "Apoya mi trabajo en Buy Me a Coffee"
SUPPORT_URL = "https://buymeacoffee.com/stellaluminare"
# Artwork shipped next to this script in the Linux package.
HERE = Path(__file__).resolve().parent
WINDOW_ICON = HERE / "icon.png"
SUPPORT_ICON = HERE / "buymeacoffee.png"


def banner(backend):
    """Header artwork embedded in the backend; the wizard works without it."""
    try:
        process = Gio.Subprocess.new([backend, "--banner"], Gio.SubprocessFlags.STDOUT_PIPE)
        _, data, _ = process.communicate(None, None)
        if not process.get_successful() or data is None:
            return None
        loader = GdkPixbuf.PixbufLoader.new_with_type("png")
        loader.write_bytes(data)
        loader.close()
        image = loader.get_pixbuf()
        height = round(image.get_height() * WIDTH / image.get_width())
        return Gtk.Image.new_from_pixbuf(image.scale_simple(WIDTH, height, GdkPixbuf.InterpType.HYPER))
    except GLib.Error:
        return None


def picture(path, size):
    """Scaled artwork from the package, or None when the file is missing."""
    try:
        return GdkPixbuf.Pixbuf.new_from_file_at_scale(str(path), size, size, True)
    except GLib.Error:
        return None


def wrapped_label(text=""):
    label = Gtk.Label(label=text, xalign=0)
    label.set_line_wrap(True)
    label.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
    label.set_max_width_chars(64)
    return label


class Wizard(Gtk.ApplicationWindow):
    def __init__(self, app, backend, version):
        super().__init__(application=app, title=TITLE)
        self.backend = backend
        self.busy = False
        self.validated = False
        self.installed = False
        self.chooser = None
        self.set_resizable(False)
        icon = picture(WINDOW_ICON, 256)
        if icon is not None:
            self.set_icon(icon)
        self.connect("delete-event", lambda *_: self.busy)

        window = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.add(window)
        header = banner(backend)
        if header is not None:
            header.get_accessible().set_name("Imagen promocional de FINAL FANTASY XIV: Evercold")
            window.pack_start(header, False, False, 0)

        panel = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        panel.set_border_width(18)
        panel.set_size_request(WIDTH, -1)
        window.pack_start(panel, True, True, 0)

        self.heading = wrapped_label()
        panel.pack_start(self.heading, False, False, 0)
        self.heading.set_markup("<big><b>Elige una copia de la prueba</b></big>")
        self.guidance = wrapped_label(
            "Cierra la prueba y elige una copia independiente de la carpeta "
            "que contiene ffxiv-evercold-bench.exe y la carpeta game."
        )
        panel.pack_start(self.guidance, False, False, 0)

        self.folder = Gtk.Entry()
        self.folder.set_hexpand(True)
        self.folder.set_width_chars(12)
        self.folder.set_placeholder_text("Ruta de la copia")
        self.folder.get_accessible().set_name("Carpeta de la copia")
        self.folder.connect("changed", self.folder_changed)
        self.folder.connect("activate", self.advance)
        self.browse = Gtk.Button.new_with_mnemonic("_Examinar…")
        self.browse.connect("clicked", self.choose_folder)
        location = Gtk.Box(spacing=8)
        location.pack_start(self.folder, True, True, 0)
        location.pack_start(self.browse, False, False, 0)
        panel.pack_start(location, False, False, 0)

        self.status = wrapped_label()
        self.status.set_selectable(True)
        panel.pack_start(self.status, False, False, 0)

        self.steam = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.steam.pack_start(wrapped_label(
            "En Steam, añade el lanzador como un producto que no es de Steam. "
            "En sus propiedades, abre «Compatibilidad» y elige una versión de Proton. "
            "El lanzador se abrirá en español; si aparece en otro idioma, elige «Español (ES)»."
        ), False, False, 0)
        self.launcher_path = Gtk.Entry()
        self.launcher_path.set_editable(False)
        self.launcher_path.get_accessible().set_name("Ruta del lanzador para Steam")
        self.steam.pack_start(self.launcher_path, False, False, 0)
        self.copy = Gtk.Button.new_with_mnemonic("_Copiar ruta del lanzador")
        self.copy.set_halign(Gtk.Align.START)
        self.copy.connect("clicked", self.copy_launcher)
        self.steam.pack_start(self.copy, False, False, 0)
        panel.pack_start(self.steam, False, False, 0)

        credits = Gtk.Box(spacing=4)
        author = Gtk.Label(label=f"Créditos: {AUTHOR} ·")
        author.get_style_context().add_class("dim-label")
        credits.pack_start(author, False, False, 0)
        cup = picture(SUPPORT_ICON, 18)
        if cup is not None:
            # The cup opens the same page as the link next to it.
            cup_button = Gtk.EventBox()
            cup_button.add(Gtk.Image.new_from_pixbuf(cup))
            cup_button.set_tooltip_text(SUPPORT_URL)
            cup_button.connect("button-release-event",
                               lambda *_: Gtk.show_uri_on_window(self, SUPPORT_URL, Gtk.get_current_event_time()))
            credits.pack_start(cup_button, False, False, 0)
        support = Gtk.Label()
        support.set_markup(f'<a href="{SUPPORT_URL}">{GLib.markup_escape_text(SUPPORT_TEXT)}</a>')
        credits.pack_start(support, False, False, 0)

        actions = Gtk.Box(spacing=8)
        release = Gtk.Label(label=f"Versión {version}")
        release.get_style_context().add_class("dim-label")
        actions.pack_start(release, False, False, 0)
        self.spinner = Gtk.Spinner()
        actions.pack_start(self.spinner, False, False, 0)
        self.next = Gtk.Button.new_with_mnemonic("_Validar carpeta")
        self.next.get_style_context().add_class("suggested-action")
        self.next.connect("clicked", self.advance)
        self.close_button = Gtk.Button.new_with_mnemonic("Ce_rrar")
        self.close_button.connect("clicked", lambda *_: self.close())
        actions.pack_end(self.next, False, False, 0)
        actions.pack_end(self.close_button, False, False, 0)
        panel.pack_end(actions, False, False, 0)
        panel.pack_end(credits, False, False, 0)
        self.show_all()
        self.folder_changed(self.folder)
        self.folder.grab_focus()

    def folder_changed(self, _entry):
        self.validated = self.installed = False
        self.heading.set_markup("<big><b>Elige una copia de la prueba</b></big>")
        self.status.set_text("")
        self.refresh()

    def refresh(self):
        self.folder.set_sensitive(not self.busy)
        self.browse.set_sensitive(not self.busy)
        self.close_button.set_sensitive(not self.busy)
        self.next.set_label("_Aplicar modificación" if self.validated else "_Validar carpeta")
        self.next.set_visible(not self.installed)
        self.next.set_sensitive(not self.busy and bool(self.folder.get_text()))
        self.guidance.set_visible(not self.installed)
        self.steam.set_visible(self.installed)
        self.spinner.set_visible(self.busy)
        if self.busy:
            self.spinner.start()
        else:
            self.spinner.stop()

    def choose_folder(self, _button):
        if self.chooser is not None:
            self.chooser.show()
            return
        self.chooser = Gtk.FileChooserNative.new(
            "Elige la carpeta de la copia de la prueba", self,
            Gtk.FileChooserAction.SELECT_FOLDER, "_Elegir carpeta", "_Cancelar"
        )
        self.chooser.set_modal(True)
        self.chooser.set_local_only(True)
        self.chooser.set_create_folders(False)
        current = self.folder.get_text()
        if os.path.isabs(current) and os.path.isdir(current):
            self.chooser.set_current_folder(current)
        self.chooser.connect("response", self.folder_chosen)
        self.chooser.show()

    def folder_chosen(self, chooser, response):
        if response == Gtk.ResponseType.ACCEPT:
            path = chooser.get_filename()
            if path:
                self.folder.set_text(path)
        chooser.destroy()
        self.chooser = None

    def advance(self, _widget):
        if self.busy or self.installed:
            return
        target = os.path.expanduser(self.folder.get_text())
        if not os.path.isabs(target):
            self.status.set_text("Introduce la ruta completa de la copia.")
            return
        operation = "--apply" if self.validated else "--validate"
        self.busy = True
        self.status.set_text("Aplicando la modificación…" if self.validated else
                             "Comprobando los archivos de la copia con el manifiesto…")
        self.refresh()
        try:
            flags = Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_PIPE
            process = Gio.Subprocess.new([self.backend, operation, target], flags)
            process.communicate_utf8_async(None, None, self.completed, (operation, target))
        except GLib.Error as exc:
            self.failed(str(exc))

    def completed(self, process, result, context):
        operation, target = context
        try:
            _, output, error = process.communicate_utf8_finish(result)
        except GLib.Error as exc:
            self.failed(str(exc))
            return
        if not process.get_successful():
            self.failed((error or output or "El proceso se ha interrumpido.").strip())
            return
        try:
            report = json.loads(output)
            state = report["state"]
            message = report["message"]
            if state not in ("ready", "pending", "outdated", "installed", "applied"):
                raise ValueError()
            if not isinstance(message, str):
                raise ValueError()
            if operation == "--apply" and state not in ("installed", "applied"):
                raise ValueError()
        except (ValueError, KeyError, TypeError):
            self.failed("El motor del modificador ha devuelto una respuesta desconocida.")
            return
        self.busy = False
        self.installed = state in ("installed", "applied")
        self.validated = not self.installed
        heading = "Español disponible" if self.installed else "Copia validada"
        self.heading.set_markup(f"<big><b>{heading}</b></big>")
        self.status.set_text(message)
        if self.installed:
            self.launcher_path.set_text(os.path.join(target, LAUNCHER))
        self.refresh()
        (self.copy if self.installed else self.next).grab_focus()

    def failed(self, reason):
        self.busy = self.validated = self.installed = False
        self.heading.set_markup("<big><b>Revisa la copia de la prueba</b></big>")
        self.status.set_text(reason)
        self.refresh()

    def copy_launcher(self, _button):
        # Headless Wayland compositors may have a display but no input seat.
        display = self.get_display()
        if display.get_default_seat() is None:
            self.launcher_path.select_region(0, -1)
            self.status.set_text("Selecciona la ruta del lanzador y cópiala manualmente.")
            return
        clipboard = Gtk.Clipboard.get_for_display(display, Gdk.SELECTION_CLIPBOARD)
        clipboard.set_text(self.launcher_path.get_text(), -1)
        clipboard.store()
        self.status.set_text("Ruta del lanzador copiada.")


def main():
    if len(sys.argv) != 3 or not os.path.isabs(sys.argv[1]):
        sys.exit("Ejecuta el modificador para iniciar el asistente.")
    backend, version = sys.argv[1:]
    GLib.set_prgname("org.evercold.BenchmarkPatcher")
    Gdk.set_program_class("org.evercold.BenchmarkPatcher")
    GLib.set_application_name(TITLE)
    app = Gtk.Application(application_id="org.evercold.BenchmarkPatcher")
    # GApplication presents the existing window on the session bus. The
    # advisory lock also covers minimal sessions without a working bus.
    lock_fd = None

    def activate(application):
        nonlocal lock_fd
        window = application.get_active_window()
        if window:
            window.present()
            return
        try:
            runtime = Path(GLib.get_user_runtime_dir())
            runtime.mkdir(mode=0o700, parents=True, exist_ok=True)
            lock_fd = lock_instance(runtime / "evercold-benchmark-patcher-ui.lock")
        except BlockingIOError:
            print("Ya hay un asistente abierto.", file=sys.stderr)
            return
        except OSError as exc:
            print(f"No se ha podido reservar la instancia del asistente: {exc}", file=sys.stderr)
            return
        Wizard(application, backend, version).present()

    app.connect("activate", activate)
    try:
        return app.run([sys.argv[0]])
    finally:
        if lock_fd is not None:
            os.close(lock_fd)


def lock_instance(path):
    """Return a descriptor that holds an exclusive lock on path, or raise BlockingIOError."""
    if sys.platform == "win32":
        raise OSError("El asistente solo funciona en Linux.")
    import fcntl

    fd = os.open(path, os.O_CREAT | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        os.close(fd)
        raise
    return fd


if __name__ == "__main__":
    sys.exit(main())
