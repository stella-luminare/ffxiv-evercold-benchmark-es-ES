#!/usr/bin/env python3
"""Check Linux target protection and locking using tiny synthetic files."""

import argparse
import os
import subprocess
import sys
import tempfile
from pathlib import Path


def reject(patcher, action, target, reason):
    result = subprocess.run([patcher, action, str(target)], capture_output=True, text=True, timeout=30)
    if result.returncode != 1 or reason.casefold() not in result.stderr.casefold():
        raise AssertionError(f"{action} {target!s}: {result.returncode} {result.stderr!r}")


def check_both(patcher, target, reason):
    for action in ("--validate", "--apply"):
        reject(patcher, action, target, reason)


def run(patcher, work):
    if sys.platform == "win32":
        sys.exit("This test runs on Linux.")
    import fcntl

    launcher = "ffxiv-evercold-bench.exe"
    source = work / "ffxiv-evercold-bench"
    source.mkdir()
    original = source / launcher
    stock = b"synthetic reference"
    original.write_bytes(stock)
    (source / "game").mkdir()
    check_both(patcher, source, "original")
    check_both(patcher, source / "game", "original")
    check_both(patcher, source / "game" / "..", "original")
    check_both(patcher, "", "ruta completa")
    check_both(patcher, "../ffxiv-evercold-bench", "ruta completa")

    target = work / "copia con espacios"
    target.mkdir()
    alias = work / "alias"
    alias.symlink_to(target, target_is_directory=True)
    check_both(patcher, alias, "enlace")
    linked = target / launcher
    linked.symlink_to(work / "absent")
    check_both(patcher, target, "enlace")
    linked.unlink()
    os.link(original, linked)
    check_both(patcher, target, "enlaces duros")
    linked.unlink()

    # Independent files with the wrong bytes must fail before applying any changes.
    linked.write_bytes(b"synthetic invalid copy")
    check_both(patcher, target, "manifiesto")
    control = target / ".evercold-es-ES"
    if control.exists() or (source / ".evercold-es-ES").exists() or original.read_bytes() != stock:
        raise AssertionError("Validation wrote to the reference or invalid copy")
    control.mkdir()
    lock = control / "lock"
    with lock.open("w") as stream:
        fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        reject(patcher, "--apply", target, "bloqu")
    reject(patcher, "--apply", target, "manifiesto")
    print("Linux reference, path, symlink, hard-link, manifest and cross-process lock checks passed.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("patcher", type=Path, help="published Linux executable")
    parser.add_argument("--scratch", type=Path, help="parent for the temporary test directory")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="evercold-core-", dir=args.scratch) as work:
        run(args.patcher.resolve(strict=True), Path(work).resolve())


if __name__ == "__main__":
    main()
