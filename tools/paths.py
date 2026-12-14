"""Locate preparation assets and their texts, and protect the reference benchmark installation."""
import csv
from functools import cache
from pathlib import Path


ASSETS = Path(__file__).resolve().parents[1] / "assets"
# The Spanish texts drawn on images, one row per image.
ARTWORK = ASSETS / "data/artwork.tsv"
# A folder with this name holds the untouched reference copy and is never read or written.
RESERVED_NAME = "ffxiv-evercold-bench"


def independent_path(path):
    """Resolve a user-supplied path and reject any path inside a reference copy."""
    resolved = Path(path).resolve()
    if any(part.casefold() == RESERVED_NAME for part in resolved.parts):
        raise ValueError(f"Choose a path outside any '{RESERVED_NAME}' folder; "
                         "that name is reserved for the untouched reference copy.")
    return resolved


@cache
def _artwork():
    with ARTWORK.open(encoding="utf-8", newline="") as stream:
        rows = csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE, quotechar=None)
        return {row["Asset"]: row["ES"].replace("\\n", "\n") for row in rows}


def artwork_text(asset):
    """Return the text drawn on an image. In the table, \\n separates the lines."""
    text = _artwork().get(asset, "")
    if not text.strip():
        raise ValueError(f"{ARTWORK.name} has no text for {asset}.")
    return text


def require_letters(text, available, image):
    """Fail with the missing characters when the reference artwork cannot draw a text."""
    missing = sorted({c for c in text if c != " " and c != "\n" and c not in available})
    if missing:
        raise ValueError(f"{image}: the reference artwork has no {' '.join(missing)} for {text!r}. "
                         f"Available: {''.join(sorted(c for c in available if c != ' '))}")
