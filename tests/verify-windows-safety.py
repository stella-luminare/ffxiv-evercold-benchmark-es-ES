"""Check Windows target protection, locking and the command line using tiny synthetic files.

Usage: python tests/verify-windows-safety.py PATH\\TO\\modificador-evercold-benchmark-win-x64.exe [--copy COPY]
With --copy, a disposable copy that is not yet patched also checks the running-process guard.
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

LAUNCHER = "ffxiv-evercold-bench.exe"
CONTROL = ".evercold-es-ES"


def run(patcher, *arguments):
    return subprocess.run([str(patcher), *map(str, arguments)], capture_output=True, text=True,
                          encoding="utf-8", timeout=120)


def reject(patcher, action, target, reason):
    result = run(patcher, action, target)
    if result.returncode != 1 or reason.casefold() not in result.stderr.casefold():
        raise AssertionError(f"{action} {target!s}: {result.returncode} {result.stderr!r}")


def check_both(patcher, target, reason):
    for action in ("--validate", "--apply"):
        reject(patcher, action, target, reason)


def check_command_line(patcher):
    version = run(patcher, "--version")
    if version.returncode != 0 or not version.stdout.strip():
        raise AssertionError(f"--version: {version.returncode} {version.stdout!r}")
    usage = run(patcher, "--help")
    if usage.returncode != 0 or "--apply" not in usage.stdout:
        raise AssertionError(f"--help: {usage.returncode} {usage.stdout!r}")
    banner = subprocess.run([str(patcher), "--banner"], capture_output=True, timeout=30)
    if banner.returncode != 0 or not banner.stdout.startswith(b"\x89PNG\r\n\x1a\n"):
        raise AssertionError(f"--banner: {banner.returncode}, {len(banner.stdout)} bytes")
    for arguments in (["--unknown"], ["--validate"], ["--validate", "a", "b"]):
        result = run(patcher, *arguments)
        if result.returncode != 2:
            raise AssertionError(f"{arguments}: expected exit code 2, got {result.returncode}")


def check_paths(patcher, work):
    source = work / "ffxiv-evercold-bench"
    source.mkdir()
    original = source / LAUNCHER
    stock = b"synthetic reference"
    original.write_bytes(stock)
    (source / "game").mkdir()
    check_both(patcher, source, "original")
    check_both(patcher, source / "game", "original")
    check_both(patcher, source / "game" / "..", "original")
    # Windows compares folder names without regard to case.
    check_both(patcher, work / "FFXIV-Evercold-Bench", "original")
    check_both(patcher, "", "ruta completa")
    check_both(patcher, r"..\ffxiv-evercold-bench", "ruta completa")
    check_both(patcher, r"\\localhost\c$", "ruta completa")

    target = work / "copia con espacios"
    target.mkdir()
    # Junctions need no privileges and are the usual way to alias folders on Windows.
    alias = work / "alias"
    subprocess.run(["cmd", "/c", "mklink", "/J", str(alias), str(target)], check=True, capture_output=True)
    check_both(patcher, alias, "enlace")

    linked = target / LAUNCHER
    try:
        os.symlink(work / "absent", linked)
    except OSError:
        print("Skipped the file symbolic link check: creating symbolic links needs Developer Mode.")
    else:
        check_both(patcher, target, "enlace")
        linked.unlink()
    os.link(original, linked)
    check_both(patcher, target, "enlaces duros")
    linked.unlink()

    # Independent files with the wrong bytes must fail before applying any changes.
    linked.write_bytes(b"synthetic invalid copy")
    check_both(patcher, target, "manifiesto")
    control = target / CONTROL
    if control.exists() or (source / CONTROL).exists() or original.read_bytes() != stock:
        raise AssertionError("Validation wrote to the reference or invalid copy")
    control.mkdir()
    # An open handle is enough: the patcher opens its lock file with FileShare.None.
    with (control / "lock").open("w"):
        reject(patcher, "--apply", target, "bloquear")
    reject(patcher, "--apply", target, "manifiesto")


def check_running(patcher, copy):
    result = run(patcher, "--validate", copy)
    if result.returncode != 0:
        raise AssertionError(f"--validate {copy}: {result.returncode} {result.stderr!r}")
    state = json.loads(result.stdout)["state"]
    if state not in ("ready", "outdated", "pending"):
        print(f"Skipped the running-process check: the copy is already {state}.")
        return
    # Any process named like the launcher and started from inside the copy must block the patch.
    folder = Path(copy) / "evercold-test-process"
    folder.mkdir()
    try:
        dummy = folder / LAUNCHER
        shutil.copyfile(Path(os.environ["SystemRoot"]) / "System32" / "ping.exe", dummy)
        process = subprocess.Popen([str(dummy), "-n", "60", "127.0.0.1"], stdout=subprocess.DEVNULL)
        try:
            reject(patcher, "--apply", copy, "Cierra la prueba")
        finally:
            process.kill()
            process.wait()
    finally:
        shutil.rmtree(folder)
    if json.loads(run(patcher, "--validate", copy).stdout)["state"] != state:
        raise AssertionError("The rejected apply changed the copy")


def main():
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("patcher", type=Path, help="published Windows executable")
    parser.add_argument("--copy", type=Path, help="disposable benchmark copy that is not yet patched")
    parser.add_argument("--scratch", type=Path, help="parent for the temporary test directory")
    args = parser.parse_args()
    if sys.platform != "win32":
        parser.error("this test runs on Windows")
    patcher = args.patcher.resolve(strict=True)
    check_command_line(patcher)
    with tempfile.TemporaryDirectory(prefix="evercold-core-", dir=args.scratch) as work:
        check_paths(patcher, Path(work).resolve())
    if args.copy:
        check_running(patcher, args.copy.resolve(strict=True))
    print("Windows command line, reference, path, junction, hard-link, manifest and lock checks passed.")


if __name__ == "__main__":
    main()
