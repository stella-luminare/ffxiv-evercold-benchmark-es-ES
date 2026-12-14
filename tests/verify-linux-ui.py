#!/usr/bin/env python3
"""Exercise the GTK wizard on a running X11 or Wayland display."""

import argparse
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def wait_for(predicate, seconds, description):
    deadline = time.monotonic() + seconds
    while not predicate():
        if time.monotonic() >= deadline:
            raise TimeoutError(description)
        context = ui.GLib.MainContext.default()
        while context.pending():
            context.iteration(False)
        time.sleep(0.03)


def exercise_action(window, timeout):
    check(window.next.get_sensitive(), "The next action is disabled")
    window.next.clicked()
    check(window.busy, "The action never started")
    check(not window.folder.get_sensitive(), "Folder changed during the operation")
    check(not window.close_button.get_sensitive(), "Close available during the operation")
    wait_for(lambda: not window.busy, timeout, "The backend did not finish")
    check(window.folder.get_sensitive(), "Folder still disabled")


def check_steam_controls(window, target):
    check(window.installed and window.steam.get_visible(), "No Steam instructions")
    check(not window.next.get_visible(), "An extra patch action is visible")
    check(window.launcher_path.get_text() == str(target / ui.LAUNCHER), "Incorrect Steam path")
    window.copy.clicked()
    expected = "copiada" if window.get_display().get_default_seat() else "manualmente"
    check(expected in window.status.get_text(), "Missing copy feedback")


def check_tile(window, max_width):
    if max_width is None:
        return
    wait_for(lambda: window.get_mapped() and 100 < window.get_allocated_width() <= max_width,
             5, "The compositor did not assign the requested narrow tile")
    width = window.get_allocated_width()
    widgets = [window.folder, window.browse, window.close_button]
    widgets += [window.copy, window.launcher_path] if window.installed else [window.next]
    for widget in widgets:
        position = widget.translate_coordinates(window, 0, 0)
        check(position is not None, "Widget has no allocated position")
        x = position[0]
        check(0 <= x and x + widget.get_allocated_width() <= width,
              f"{widget.get_name()} extends beyond the {width}px tile")


def test_mock(app, max_width):
    with tempfile.TemporaryDirectory(prefix="evercold-gtk-test-") as directory:
        root = Path(directory)
        backend = root / "backend"
        target = root / "Copia de Ágata '1' $"
        target.mkdir()
        state = root / "state"
        backend.write_text(
            "#!/usr/bin/env python3\n"
            "import json, sys\n"
            "from pathlib import Path\n"
            "if sys.argv[1:] == ['--banner']:\n"
            "    sys.exit(1)  # no artwork; the wizard tolerates a missing banner\n"
            "root = Path(__file__).parent\n"
            "state = (root / 'state').read_text()\n"
            "with (root / 'calls').open('a', encoding='utf-8') as calls:\n"
            "    print(json.dumps(sys.argv[1:]), file=calls)\n"
            "if state == 'error':\n"
            "    sys.exit('No se ha podido validar la copia.')\n"
            "if state == 'invalid':\n"
            "    print('broken response')\n"
            "else:\n"
            "    print(json.dumps({'state': state, 'message': 'Resultado: ' + state}))\n",
            encoding="utf-8",
        )
        backend.chmod(0o700)
        window = ui.Wizard(app, str(backend), "dev")
        try:
            check_tile(window, max_width)
            check(not window.next.get_sensitive(), "Empty folder enabled")
            window.folder.set_text("relative")
            window.next.clicked()
            check("ruta completa" in window.status.get_text(), "Relative folder accepted")
            window.browse.clicked()
            check(window.chooser.get_visible(), "The native folder chooser did not open")
            window.chooser.emit("response", ui.Gtk.ResponseType.CANCEL)
            check(window.chooser is None, "The folder chooser failed to close")
            for name in ("error", "invalid", "ready", "outdated", "pending", "installed"):
                window.folder.set_text("")
                window.folder.set_text(str(target))
                state.write_text(name)
                exercise_action(window, 10)
                if name in ("ready", "outdated", "pending"):
                    check(window.validated and not window.installed, name)
                    check("Aplicar" in window.next.get_label(), name)
                elif name == "installed":
                    check_steam_controls(window, target)
                else:
                    check(not window.validated and not window.installed, name)
                    check(bool(window.status.get_text()), "No error explanation")
            window.folder.set_text("")
            window.folder.set_text(str(target))
            state.write_text("ready")
            exercise_action(window, 10)
            state.write_text("applied")
            exercise_action(window, 10)
            check_steam_controls(window, target)
            check_tile(window, max_width)
            calls = [json.loads(row) for row in (root / "calls").read_text().splitlines()]
            check(calls == [["--validate", str(target)]] * 7 + [["--apply", str(target)]],
                  "The backend received unexpected arguments")
        finally:
            window.destroy()


def test_real(app, backend, target, timeout):
    window = ui.Wizard(app, str(backend), "dev")
    try:
        window.folder.set_text(str(target))
        exercise_action(window, timeout)
        check(window.validated or window.installed, window.status.get_text())
        if window.validated:
            exercise_action(window, timeout)
            check(window.installed, window.status.get_text())
            print("Patched the supplied copy through the GTK wizard.")
        else:
            print("The supplied copy was already patched.")
        check_steam_controls(window, target)
        check((target / ui.LAUNCHER).is_file(), "Missing Windows launcher")
    finally:
        window.destroy()


def test_single_instance(script, backend):
    # This subprocess runs under a fresh session bus, separate from the desktop.
    environment = dict(os.environ)
    environment["EVERCOLD_UI_INSTANCE_TEST"] = "1"
    result = subprocess.run(
        ["dbus-run-session", "--", sys.executable, __file__,
         "--ui", str(script), "--instance-backend", str(backend)],
        env=environment, timeout=30, check=False,
    )
    check(result.returncode == 0, "Single-instance check failed")


def held_elsewhere(lock):
    # True when another process holds the advisory lock on the file.
    if sys.platform == "win32":
        sys.exit("This test runs on Linux.")
    import fcntl

    with lock.open("r+") as handle:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return True
    return False


def verify_instances(script, backend):
    with tempfile.TemporaryDirectory(prefix="evercold-gtk-instance-") as runtime:
        # Keep the existing Wayland socket reachable when changing runtime dirs.
        environment = dict(os.environ)
        display = environment.get("WAYLAND_DISPLAY", "")
        if display and not os.path.isabs(display):
            environment["WAYLAND_DISPLAY"] = os.path.join(environment["XDG_RUNTIME_DIR"], display)
        environment["XDG_RUNTIME_DIR"] = runtime
        command = [sys.executable, str(script), str(backend), "dev"]
        first = subprocess.Popen(command, env=environment)
        try:
            lock = Path(runtime) / "evercold-benchmark-patcher-ui.lock"

            def owns_lock():
                check(first.poll() is None, "The first wizard exited")
                return lock.exists() and held_elsewhere(lock)

            wait_for(owns_lock, 10, "The first wizard did not acquire its instance lock")
            second = subprocess.run(command, env=environment, timeout=10, check=False)
            check(second.returncode == 0 and first.poll() is None, "Second wizard stayed open")
        finally:
            first.terminate()
            first.wait(timeout=5)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ui", type=Path,
                        default=Path(__file__).resolve().parents[1] / "src/Linux/ui.py")
    parser.add_argument("--expect-display", choices=["x11", "wayland"])
    parser.add_argument("--max-width", type=int, help="check the controls fit a tile this narrow")
    parser.add_argument("--backend", type=Path, help="real Linux patcher executable")
    parser.add_argument("--copy", type=Path, help="independent, disposable benchmark copy")
    parser.add_argument("--timeout", type=int, default=1200, help="seconds per real operation")
    parser.add_argument("--instance-backend", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if bool(args.backend) != bool(args.copy):
        parser.error("--backend and --copy must be supplied together")
    global ui
    spec = importlib.util.spec_from_file_location("evercold_ui", args.ui)
    if spec is None or spec.loader is None:
        parser.error(f"cannot load {args.ui}")
    ui = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ui)
    if args.instance_backend:
        if os.environ.get("EVERCOLD_UI_INSTANCE_TEST") != "1":
            parser.error("this test needs an isolated D-Bus session")
        verify_instances(args.ui, args.instance_backend)
        return
    display = ui.Gdk.Display.get_default()
    check(display is not None, "GTK could not connect to a display")
    display_type = display.__gtype__.name
    if args.expect_display:
        check(args.expect_display in display_type.lower(), display_type)
    app = ui.Gtk.Application(application_id=None)
    app.register(None)
    test_mock(app, args.max_width)
    test_single_instance(args.ui.resolve(), sys.executable)
    if args.backend:
        test_real(app, args.backend.resolve(strict=True),
                  args.copy.absolute(), args.timeout)
    print(f"GTK wizard checks passed on {display_type}.")


if __name__ == "__main__":
    main()
