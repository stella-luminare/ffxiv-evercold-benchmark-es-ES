"""Write the Spanish agreement text into its RTF.

Usage: python tools/build-agreement.py [--check]

agreement-es.rtf keeps the structure and formatting of the UK agreement shipped with the launcher:
a WPF export in which every paragraph holds a single text run, such as {\\ltrch ...} or
{\\b0\\ltrch ...}. This script replaces the text of each run, in order, with the matching
non-empty line of agreement-es.txt, so the formatting, list numbering and translator's note stay
untouched. With --check it only reports whether the RTF is up to date.
"""
import argparse
import sys

from paths import ASSETS

TEXT = ASSETS / "agreement/agreement-es.txt"
RTF = ASSETS / "agreement/agreement-es.rtf"
RUN = "\\ltrch "


def runs(rtf):
    """Yield (start, end) offsets of the text in each run; character formatting may precede \\ltrch."""
    position = 0
    while (start := rtf.find(RUN, position)) >= 0:
        start += len(RUN)
        end = start
        while rtf[end] != "}":
            if rtf[end] == "{":
                raise ValueError(f"Unexpected group inside the text run at offset {start}.")
            end += 2 if rtf[end] == "\\" else 1
        yield start, end
        position = end


def encode(text):
    """Escape text the way the WPF RTF writer does: Windows-1252 bytes as \\'xx, others as \\uN?."""
    output = []
    for char in text:
        if char in "\\{}":
            output.append("\\" + char)
        elif ord(char) < 128:
            output.append(char)
        else:
            try:
                output.append(f"\\'{char.encode('cp1252')[0]:02x}")
            except UnicodeEncodeError:
                code = ord(char)
                if code > 0xFFFF:
                    raise ValueError(f"Character U+{code:X} is outside the Basic Multilingual Plane.") from None
                output.append(f"\\u{code - 0x10000 if code > 0x7FFF else code}?")
    return "".join(output)


def build():
    template = RTF.read_text(encoding="ascii")
    paragraphs = [line for line in TEXT.read_text(encoding="utf-8-sig").splitlines() if line.strip()]
    spans = list(runs(template))
    if len(spans) != len(paragraphs):
        raise ValueError(f"agreement-es.txt has {len(paragraphs)} paragraphs but the RTF has {len(spans)}. "
                         "Keep one line per paragraph of the original agreement, in the same order.")
    if not paragraphs[2].startswith("Traducción no oficial"):
        raise ValueError("The third paragraph must be the unofficial translation notice.")
    output, position = [], 0
    for (start, end), paragraph in zip(spans, paragraphs):
        output += [template[position:start], encode(paragraph)]
        position = end
    output.append(template[position:])
    return template, "".join(output)


def main():
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("--check", action="store_true", help="fail if the RTF does not match the text")
    args = parser.parse_args()
    current, result = build()
    if args.check:
        if current != result:
            sys.exit("agreement-es.rtf is out of date. Run python tools/build-agreement.py.")
        print("agreement-es.rtf matches agreement-es.txt.")
    elif current == result:
        print("agreement-es.rtf is already up to date.")
    else:
        RTF.write_bytes(result.encode("ascii"))
        print(f"Updated {RTF}.")


if __name__ == "__main__":
    main()
