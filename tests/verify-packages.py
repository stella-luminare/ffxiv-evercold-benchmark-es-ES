"""Verify the catalogue, texture aliases and rating textures in a patched copy of the benchmark."""

import argparse
import base64
import hashlib
import json
from pathlib import Path
import runpy
import struct
import sys
import zlib

from PIL import Image


TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.dont_write_bytecode = True
sys.path.insert(0, str(TOOLS))
from paths import ASSETS, independent_path  # noqa: E402

# Reuse the same SqPack and EXD readers as the catalogue generator.
reader = runpy.run_path(str(TOOLS / "build-catalog.py"))
Pack, cells, path_hash = reader["Pack"], reader["cells"], reader["path_hash"]
REVISION = 1
SPANISH_PACKAGE = f"sqes{REVISION:02d}"
ORIGINAL_LANGUAGES = ("ja", "de", "fr", "chs", "ko")


def check_sheet(sheet, entries, original, translated):
    en = cells(original, sheet, "en")
    es = cells(translated, sheet, "en")
    if en.keys() != es.keys():
        raise ValueError(f"{sheet}: the row identifiers have changed.")

    pending = {(e["row"], e["column"]): base64.b64decode(e["payload"], validate=True)
               for e in entries}
    if len(pending) != len(entries):
        raise ValueError(f"{sheet}: the catalogue repeats a cell.")
    for row, columns in en.items():
        if len(es[row]) != len(columns):
            raise ValueError(f"{sheet}, row {row}: the number of columns has changed.")
        for column, cell in enumerate(columns):
            expected = pending.pop((row, column), cell)
            if es[row][column] != expected:
                raise ValueError(f"{sheet}, row {row}, column {column}: unexpected content.")
    if pending:
        raise ValueError(f"{sheet}: the catalogue contains cells that do not exist: {list(pending)}.")
    if sheet == "Lobby":
        for row in range(680, 712):
            if en[row][0] == es[row][0]:
                raise ValueError(f"Lobby, row {row}: the outfit set name is not translated.")

    for language in ORIGINAL_LANGUAGES:
        path = f"exd/{sheet}_0_{language}.exd"
        page = original.read(path)
        if not page or page != translated.read(path):
            raise ValueError(f"{path}: the page is missing or differs from the original.")
    print(f"{sheet}: {len(entries)} Spanish cells and five original pages verified.")


def read_texture(pack, locator):
    with pack.dat.open("rb") as stream:
        start = 8 * locator
        stream.seek(start)
        header_size, kind, total, _, _, mip_count = struct.unpack("<6I", stream.read(24))
        if kind != 4 or mip_count != 1:
            raise ValueError("Expected a single-level texture.")
        table = stream.read(header_size - 24)
        prefix_size, _, pixel_size, first, block_count = struct.unpack_from("<5I", table)
        if prefix_size != 80 or prefix_size + pixel_size != total:
            raise ValueError("The texture length does not match its header.")
        tex = stream.read(prefix_size)
        fmt, width, height = struct.unpack_from("<IHH", tex, 4)
        if fmt != 0x1450 or pixel_size != width * height * 4 or tex[14] != 1:
            raise ValueError("Expected a 32-bit BGRA texture.")
        pixels = bytearray()
        for block_size in struct.unpack_from(f"<{block_count}H", table, 20 + 2 * first):
            position = stream.tell()
            block_header, _, packed, raw = struct.unpack("<4I", stream.read(16))
            stream.seek(position + block_header)
            data = stream.read(raw) if packed == 32000 else zlib.decompress(stream.read(packed), -15)
            if len(data) != raw:
                raise ValueError("Incorrect texture block size.")
            pixels.extend(data)
            stream.seek(position + block_size)
    if len(pixels) != pixel_size:
        raise ValueError("Incorrect size of the extracted image.")
    return (width, height), pixels


def check_textures(game, package, folder, count, path_for):
    base = f"ffxiv/{package}.win32"
    original = Pack(game / "sqpack" / base)
    translated = Pack(game / SPANISH_PACKAGE / base)
    labels = sorted((ASSETS / folder).glob("*.png"))
    if len(labels) != count:
        raise ValueError(f"Expected {count} images in assets/{folder}, found {len(labels)}.")
    stock_end = original.dat.stat().st_size
    patched_end = translated.dat.stat().st_size
    modified = set()
    for png in labels:
        hashes = {path_hash(path_for(language, png.stem)) for language in ("en", *ORIGINAL_LANGUAGES)}
        locators = {translated.entries[key] for key in hashes}
        if len(locators) != 1 or len(hashes) != 6:
            raise ValueError(f"{png.name}: the six aliases do not point to the same resource.")
        locator = locators.pop()
        if locator & 0xF or not stock_end <= 8 * locator < patched_end:
            raise ValueError(f"{png.name}: the alias does not point to a texture appended to the package.")
        size, pixels = read_texture(translated, locator)
        with Image.open(png) as image:
            if size != image.size or pixels != image.convert("RGBA").tobytes("raw", "BGRA"):
                raise ValueError(f"{png.name}: the installed texture pixels differ from the PNG.")
        modified.update(hashes)
    if original.entries.keys() != translated.entries.keys() or modified != {
        key for key in original.entries if original.entries[key] != translated.entries[key]
    }:
        raise ValueError(f"{package}: the index contains changes outside the expected textures.")
    print(f"{folder}: {count} PNG files verified pixel by pixel, six aliases per image.")


def rating_paths(number):
    # Chinese and Korean effects use their own texture names.
    return [f"vfx/benchmark/texture/{lang}{number}.atex" for lang in ("en", "ja", "de", "fr")] + [
        f"vfx/benchmark/texture/{lang}{number}r.atex" for lang in ("chs", "ko")]


def check_ratings(game):
    # The final rating is an effect texture stored as a standard file with every mip level.
    base = "ffxiv/080000.win32"
    original = Pack(game / "sqpack" / base)
    translated = Pack(game / SPANISH_PACKAGE / base)
    labels = sorted((ASSETS / "game/ratings").glob("*.png"))
    if [png.stem for png in labels] != [str(n) for n in range(8)]:
        raise ValueError("Expected the eight images 0.png to 7.png in assets/game/ratings.")
    stock_end = original.dat.stat().st_size
    modified = set()
    for png in labels:
        paths = rating_paths(int(png.stem))
        hashes = {path_hash(path) for path in paths}
        locators = {translated.entries[key] for key in hashes}
        if len(locators) != 1 or len(hashes) != 6:
            raise ValueError(f"ratings/{png.name}: the six aliases do not point to the same resource.")
        locator = locators.pop()
        if locator & 0xF or 8 * locator < stock_end:
            raise ValueError(f"ratings/{png.name}: the alias does not point to a texture appended to the package.")
        stock, tex = original.read(paths[0]), translated.read(paths[0])
        fmt, width, height = struct.unpack_from("<IHH", tex, 4)
        levels = tex[14]
        if fmt != 0x1450 or levels != stock[14] or (width, height) != struct.unpack_from("<HH", stock, 8):
            raise ValueError(f"ratings/{png.name}: unexpected texture header.")
        offsets = struct.unpack_from(f"<{levels}I", tex, 28)
        sizes = [max(1, width >> i) * max(1, height >> i) * 4 for i in range(levels)]
        consecutive = all(offsets[i + 1] - offsets[i] == sizes[i] for i in range(levels - 1))
        if offsets[0] != 80 or not consecutive or offsets[-1] + sizes[-1] != len(tex):
            raise ValueError(f"ratings/{png.name}: the mip levels do not match the header.")
        with Image.open(png) as image:
            if image.size != (width, height) or tex[80:80 + sizes[0]] != image.convert("RGBA").tobytes("raw", "BGRA"):
                raise ValueError(f"ratings/{png.name}: the installed texture pixels differ from the PNG.")
        modified.update(hashes)
    if original.entries.keys() != translated.entries.keys() or modified != {
        key for key in original.entries if original.entries[key] != translated.entries[key]
    }:
        raise ValueError("080000: the index contains changes outside the expected textures.")
    print("game/ratings: 8 PNG files verified pixel by pixel with their mip levels, six aliases per image.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("copy", type=Path, help="Root folder of an already patched copy.")
    args = parser.parse_args()
    try:
        copy = independent_path(args.copy)
        # The installation state and its keys are written by the patcher.
        state = json.loads((copy / ".evercold-es-ES/installation.json").read_text(encoding="utf-8"))
        if state["Version"] != REVISION:
            raise ValueError(f"Expected revision {REVISION}. The copy has revision {state['Version']}.")
        with (copy / "ffxiv-evercold-bench.exe").open("rb") as launcher:
            if hashlib.file_digest(launcher, "sha256").hexdigest() != state["Launcher"]:
                raise ValueError("The active launcher does not match the installation state.")
        game = copy / "game"
        base = "ffxiv/0a0000.win32"
        original = Pack(game / "sqpack" / base)
        translated = Pack(game / SPANISH_PACKAGE / base)
        catalog = json.loads((ASSETS / "data/catalog.json").read_text(encoding="utf-8"))["native"]
        if set(catalog) != {"Lobby", "Addon", "Race", "Tribe"} or sum(map(len, catalog.values())) != 703:
            raise ValueError("Expected the 703 cells of Lobby, Addon, Race and Tribe.")
        for sheet, entries in catalog.items():
            check_sheet(sheet, entries, original, translated)
        check_textures(game, "000000", "game/scoreboard", 16,
                       lambda lang, name: f"common/bench/ingame/{lang}/-lb{name}.tex")
        check_textures(game, "060000", "game/clan-headings", 12,
                       lambda lang, name: f"ui/icon/126000/{lang}/{name}_hr1.tex")
        check_ratings(game)
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f"Verification failed: {error}\n")


if __name__ == "__main__":
    main()
