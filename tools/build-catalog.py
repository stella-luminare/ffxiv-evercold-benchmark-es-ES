"""Build assets/data/catalog.json from the translation tables and an independent benchmark copy.

Usage: python tools/build-catalog.py --copy COPY [--output CATALOG]

The catalogue joins three tables in assets/data:
  manifest.tsv  name, size and SHA-256 of the 51 files in the supported distribution;
  launcher.tsv  the 342 keys of the launcher's language table, with the six original languages;
  native.tsv    the client cells replaced in Spanish, with the client's six original languages.
The copy supplies the official text pages, so every original in native.tsv is checked against the
benchmark before the catalogue is written.
"""

import argparse
import base64
import csv
import hashlib
import json
import re
import struct
import zlib
from pathlib import Path

from paths import ASSETS, independent_path


DATA = ASSETS / "data"
SHEETS = ("Lobby", "Addon", "Race", "Tribe")
LAUNCHER_LANGUAGES = ("JA", "EN", "DE", "FR", "ZH", "KO")
# Table column and EXD page suffix of each original language in the client.
CLIENT_LANGUAGES = {"JA": "ja", "EN": "en", "DE": "de", "FR": "fr", "ZH": "chs", "KO": "ko"}
LAUNCHER_KEYS = 342
LINE_BREAK = b"\x02\x10\x01\x03"
ESCAPES = {"\\": "\\\\", "\n": "\\n", "\r": "\\r", "\t": "\\t"}
ESCAPE_TABLE = str.maketrans(ESCAPES)
TOKEN = re.compile(r"<br>|⟨([0-9a-f]+)⟩|\\(.)")


def tsv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE, quotechar=None))


# --- SeString text notation ------------------------------------------------------------------
# Cells are stored as readable text. A line-break macro is written as <br>, any other macro as
# its bytes in hexadecimal between ⟨ ⟩, and backslash, tab and line feeds as \\, \t, \n and \r.

def read_integer(data, position):
    marker = data[position]
    position += 1
    if marker < 0xF0:
        return marker - 1, position
    flags, value = (marker + 1) & 0x0F, 0
    for shift in (3, 2, 1, 0):
        if flags & (1 << shift):
            value |= data[position] << (8 * shift)
            position += 1
    return value, position


def to_text(data):
    output, position = [], 0
    while position < len(data):
        if data[position] == 2:
            length, start = read_integer(data, position + 2)
            end = start + length
            if data[end] != 3:
                raise ValueError(f"Malformed SeString macro in {data!r}")
            macro = data[position:end + 1]
            output.append("<br>" if macro == LINE_BREAK else f"⟨{macro.hex()}⟩")
            position = end + 1
        else:
            stop = data.find(b"\x02", position)
            stop = len(data) if stop < 0 else stop
            text = data[position:stop].decode("utf-8")
            if "<br>" in text or "⟨" in text or "⟩" in text:
                raise ValueError(f"Text collides with the cell notation: {text!r}")
            output.append(text.translate(ESCAPE_TABLE))
            position = stop
    return "".join(output)


def from_text(text):
    output, position = bytearray(), 0
    for match in TOKEN.finditer(text):
        output += text[position:match.start()].encode("utf-8")
        if match.group(0) == "<br>":
            output += LINE_BREAK
        elif match.group(1):
            output += bytes.fromhex(match.group(1))
        else:
            escape = "\\" + match.group(2)
            original = next((char for char, code in ESCAPES.items() if code == escape), None)
            if original is None:
                raise ValueError(f"Unknown escape {escape} in {text!r}")
            output += original.encode()
        position = match.end()
    output += text[position:].encode("utf-8")
    return bytes(output)


# --- Benchmark packages ----------------------------------------------------------------------

def path_hash(name):
    return zlib.crc32(name.lower().encode("ascii")) ^ 0xFFFFFFFF


class Pack:
    def __init__(self, base):
        self.dat = Path(str(base) + ".dat0")
        index = Path(str(base) + ".index2").read_bytes()
        start, size = struct.unpack_from("<II", index, 0x408)
        self.entries = dict(struct.iter_unpack("<II", index[start:start + size]))

    def read(self, name):
        entry = self.entries.get(path_hash(name))
        if not entry or entry & 0xF:
            return None
        with self.dat.open("rb") as stream:
            offset = entry * 8
            stream.seek(offset)
            head, kind, size, _, _, blocks = struct.unpack("<6I", stream.read(24))
            if kind != 2:
                raise ValueError(f"{name}: unexpected SqPack type {kind}")
            table = list(struct.iter_unpack("<IHH", stream.read(8 * blocks)))
            data = bytearray()
            for block, _, _ in table:
                stream.seek(offset + head + block)
                header, _, packed, unpacked = struct.unpack("<4I", stream.read(16))
                stream.seek(offset + head + block + header)
                if packed == 32000:
                    data.extend(stream.read(unpacked))
                else:
                    data.extend(zlib.decompress(stream.read(packed), -15))
            if len(data) != size:
                raise ValueError(f"{name}: incorrect extracted size")
            return bytes(data)


def cells(pack, sheet, language):
    header = pack.read(f"exd/{sheet}.exh")
    page = pack.read(f"exd/{sheet}_0_{language}.exd")
    if not header or not page or header[0:4] != b"EXHF" or page[0:4] != b"EXDF":
        raise ValueError(f"Sheet {sheet}/{language} not found")
    fixed, columns = struct.unpack_from(">HH", header, 6)
    offsets = [offset for kind, offset in struct.iter_unpack(">HH", header[32:32 + columns * 4])
               if kind == 0]
    index_size, = struct.unpack_from(">I", page, 8)
    rows = {}
    for row_id, row_offset in struct.iter_unpack(">II", page[32:32 + index_size]):
        length, count = struct.unpack_from(">IH", page, row_offset)
        if count != 1:
            raise ValueError(f"{sheet} {row_id}: subrow variant is not supported")
        body = page[row_offset + 6:row_offset + length + 6]
        strings = []
        for offset in offsets:
            relative, = struct.unpack_from(">I", body, offset)
            start = fixed + relative
            end = body.find(b"\0", start)
            if end < start:
                raise ValueError(f"{sheet} {row_id}: unterminated string")
            strings.append(body[start:end])
        rows[row_id] = strings
    return rows


# --- Catalogue sections ----------------------------------------------------------------------

def native_catalog(pack, table):
    rows = {}
    for row in tsv(table):
        key = (row["Sheet"], int(row["Row"]), int(row["Column"]))
        if key in rows:
            raise ValueError(f"Duplicate cell {key} in {table.name}")
        rows[key] = row
    changes = {}
    for sheet in SHEETS:
        official = {name: cells(pack, sheet, code) for name, code in CLIENT_LANGUAGES.items()}
        output = []
        for row_id, english in official["EN"].items():
            for column, en in enumerate(english):
                row = rows.pop((sheet, row_id, column), None)
                if row is None:
                    continue
                for name in CLIENT_LANGUAGES:
                    if row[name] != to_text(official[name][row_id][column]):
                        raise ValueError(f"{sheet} {row_id}/{column}/{name}: the original differs from the copy")
                es = from_text(row["ES"])
                if to_text(es) != row["ES"]:
                    raise ValueError(f"{sheet} {row_id}/{column}: the Spanish cell is not canonical")
                if es == en:
                    raise ValueError(f"{sheet} {row_id}/{column}: the Spanish cell repeats the English")
                output.append(dict(row=row_id, column=column, original=hashlib.sha256(en).hexdigest(),
                                   payload=base64.b64encode(es).decode()))
        changes[sheet] = output
        print(f"{sheet}: {len(output)} cells")
    if rows:
        raise ValueError(f"Cells not found in the copy: {sorted(rows)[:5]}")
    return changes


def launcher_catalog(table):
    def digest(value):
        return hashlib.sha256(value.replace("\\r\\n", "\n").replace("\\n", "\n")
                              .replace("\\t", "\t").encode()).hexdigest()

    result = []
    for row in tsv(table):
        originals = [row[language] for language in LAUNCHER_LANGUAGES]
        if not row["ES"] and any(originals):
            raise ValueError(f"Key {row['ID']} needs a translation")
        result.append(dict(id=int(row["ID"]), text=row["ES"], originals=[digest(text) for text in originals]))
    if len(result) != LAUNCHER_KEYS or len({row["id"] for row in result}) != LAUNCHER_KEYS:
        raise ValueError(f"Expected {LAUNCHER_KEYS} distinct launcher keys")
    print(f"Launcher: {len(result)} keys")
    return result


def main():
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--copy", required=True, type=independent_path,
                        help="independent copy of the benchmark with the official packages")
    parser.add_argument("--output", type=independent_path, default=DATA / "catalog.json")
    args = parser.parse_args()
    pack = Pack(args.copy / "game/sqpack/ffxiv/0a0000.win32")
    catalog = dict(
        manifest=[dict(path=row["Path"], size=row["Size"], sha256=row["SHA256"])
                  for row in tsv(DATA / "manifest.tsv")],
        launcher=launcher_catalog(DATA / "launcher.tsv"),
        native=native_catalog(pack, DATA / "native.tsv"),
    )
    args.output.write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {args.output}.")


if __name__ == "__main__":
    main()
