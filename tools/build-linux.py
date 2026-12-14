"""Publish and package the native x86-64 Linux patcher on Linux or Windows."""

import os
import subprocess
import tarfile
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PACKAGE = "modificador-evercold-benchmark-linux-x64"


def main():
    dist = ROOT / "dist"
    dist.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".linux-build-", dir=dist) as work:
        publish = Path(work) / "publish"
        subprocess.run(
            [
                "dotnet", "publish", str(ROOT / "src/Linux/EvercoldBenchmarkPatcher.Linux.csproj"),
                "-c", "Release", "-r", "linux-x64", "--self-contained", "true",
                "-p:PublishSingleFile=true", "-p:IncludeNativeLibrariesForSelfExtract=true",
                "-p:DebugType=None", "-o", str(publish),
            ],
            check=True,
        )
        with (publish / "modificador-evercold-benchmark").open("rb") as binary:
            header = binary.read(20)
        if header[:6] != b"\x7fELF\x02\x01" or header[18:20] != b"\x3e\x00":
            raise ValueError("Expected a 64-bit x86 Linux ELF executable.")

        archive = Path(work) / f"{PACKAGE}.tar.gz"
        files = [publish / name for name in ("modificador-evercold-benchmark", "ui.py", "icon.png", "buymeacoffee.png")]
        files.extend(sorted((publish / "licenses").glob("*.txt")))
        if not (publish / "licenses/Modificador-MIT.txt").is_file():
            raise FileNotFoundError("Missing licence notices in the publish directory.")
        with tarfile.open(archive, "w:gz", compresslevel=6) as output:
            entries = [(p, p.relative_to(publish)) for p in files]
            entries.extend((ROOT / name, Path(name)) for name in ("README.md", "README.en.md", "LICENSE"))
            entries.extend((p, p.relative_to(ROOT)) for p in sorted((ROOT / "docs").glob("*.md")))
            images = (ROOT / "docs/images").iterdir()
            entries.extend((p, p.relative_to(ROOT)) for p in sorted(images) if p.suffix in (".png", ".jpg"))
            for source, relative in entries:
                member = output.gettarinfo(str(source), arcname=f"{PACKAGE}/{relative.as_posix()}")
                member.mode = 0o755 if relative.as_posix() == "modificador-evercold-benchmark" else 0o644
                member.uid = member.gid = 0
                member.uname = member.gname = "root"
                with source.open("rb") as stream:
                    output.addfile(member, stream)
        result = dist / archive.name
        os.replace(archive, result)
        print(result)


if __name__ == "__main__":
    main()
