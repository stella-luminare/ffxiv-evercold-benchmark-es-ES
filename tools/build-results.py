"""Compose result labels using the strokes and glow of the launcher PNGs.

Usage: python tools/build-results.py ASSET_DIRECTORY OUTPUT_DIRECTORY BENCHMARK_COPY
The asset directory must contain the en, de and fr reference subdirectories.
"""
import argparse
import json
from pathlib import Path
import runpy

import cv2
import numpy as np
from PIL import Image

from diacritics import ACUTE, add_diaeresis, add_tilde, transfer_mark
from paths import ASSETS, artwork_text, independent_path, require_letters


def rating_labels():
    with (ASSETS / "data/catalog.json").open(encoding="utf-8") as file:
        catalog = json.load(file)
    score_ids = range(367, 375)
    labels = {row["id"]: row["text"] for row in catalog["launcher"] if row["id"] in score_ids}
    if not all(labels.get(i, "").strip() for i in score_ids):
        raise ValueError("The catalogue must contain the eight score ratings (367–374).")
    return [labels[i].upper() for i in score_ids]


def original(assets, language, name):
    with Image.open(assets / language / (name + ".png")) as image:
        return np.array(image.convert("RGBA"))


def stroke(rgba):
    # The reference glow has an almost constant blue component. Subtract it to recover
    # white glyph coverage at subpixel precision, including along anti-aliased edges.
    rgba = rgba.astype(np.float32)
    m = np.clip((rgba[:, :, 2] - 24) / 231, 0, 1)
    return np.rint(m * rgba[:, :, 3]).astype(np.uint8)


def crop(m, x1, x2):
    return m[:, x1:x2].copy()


def segments(m):
    white = np.any(m > 136, axis=0).astype(np.int8)
    changes = np.diff(np.pad(white, (1, 1)))
    return list(zip(np.flatnonzero(changes == 1), np.flatnonzero(changes == -1)))


def rating_glyphs(assets):
    # Reference words with individually identifiable characters.
    # Choose samples with enough space between letters to preserve anti-aliasing.
    examples = (
        ("en", 3, "HIGH"), ("en", 8, "INSUFFICIENT"), ("de", 6, "NIEDRIG"),
        ("fr", 2, "TRÈSBON"), ("fr", 4, "ASSEZBON"), ("de", 4, "GUT"),
        ("en", 7, "LOW"), ("fr", 7, "M*"), ("de", 3, "HOCH"),
    )
    alphabet = {}
    for language, number, text in examples:
        m = stroke(original(assets, language, f"lbscoretext_{number}"))
        zones = segments(m)
        if text == "M*":
            zones = zones[:1]
            text = "M"
        if len(zones) != len(text):
            raise ValueError(f"The strokes of {language} lbscoretext_{number} have changed")
        for letter, (start, end) in zip(text, zones):
            # Keep one extra column on each side for pixels below 50% coverage.
            if letter not in alphabet:
                alphabet[letter] = crop(m, start - 1, end + 1)

    def source(language, n, x1, x2):
        return crop(stroke(original(assets, language, f"lbscoretext_{n}")), x1, x2)

    alphabet["V"] = source("en", 2, 88, 105)
    alphabet["X"] = source("fr", 1, 87, 103)
    alphabet["P"] = source("fr", 6, 88, 106)
    alphabet["P"][15:, 8:] = 0  # remove the beginning of A where kerning overlaps P
    alphabet["Y"] = source("en", 4, 140, 156)
    alphabet["Y"][14:, :5] = 0  # remove the terminal of the preceding L
    # J occurs only in the French phrase “CONFIGURATION ACTUELLE DU JEU”.
    # Preserve its terminal when scaling it to the rating label height.
    j = stroke(original(assets, "fr", "lbspec_11"))[4:14, 252:264]
    alphabet["J"] = np.zeros((22, 18), np.uint8)
    j = cv2.resize(j, (18, 14), interpolation=cv2.INTER_CUBIC)
    alphabet["J"][4:18] = np.rint(np.minimum(j.astype(float) * 1.5, 255)).astype(np.uint8)
    # An anti-aliased corner of a neighbouring glyph can reach the margin column.
    # Keep only pixels connected to the body of this glyph.
    for letter, mask in alphabet.items():
        if letter == "È":
            continue
        _, groups, stats, _ = cv2.connectedComponentsWithStats((mask > 10).astype(np.uint8))
        main = 1 + np.argmax(stats[1:, cv2.CC_STAT_AREA])
        mask[(groups != main) & (groups != 0)] = 0
    accent = np.fliplr(alphabet["È"][1:5])
    a = alphabet["A"].copy()
    width = min(a.shape[1], accent.shape[1])
    a[1:5, :width] = accent[:, :width]
    alphabet["Á"] = a
    # The reference ratings contain no hyphen. Mirror the tip of the E crossbar
    # to retain its stroke weight, vertical position and antialiased ends.
    tip = alphabet["E"][10:13, 12:17]
    hyphen = np.zeros((22, 12), dtype=np.uint8)
    hyphen[10:13, 1:-1] = np.hstack((np.fliplr(tip), tip))
    alphabet["-"] = hyphen
    return alphabet


def heading_glyphs(assets):
    alphabet = {}
    for language, kind, text in (
        ("en", "lbperformance", "PERFORMANCE:"), ("de", "lbperformance", "BEWERTUNG:"),
        ("en", "lbscore", "SCORE:"), ("de", "lbscore", "PUNKTZAHL:"),
    ):
        m = stroke(original(assets, language, kind))
        zones = segments(m)
        if len(zones) != len(text):
            raise ValueError(f"The strokes of {language} {kind} have changed")
        for letter, (start, end) in zip(text, zones):
            alphabet.setdefault(letter, crop(m, start - 1, end + 1))
    alphabet["I"] = crop(stroke(original(assets, "fr", "lbperformance")), 124, 128)
    # The headings contain no D. Combine the arc of O with the stem of E.
    d = alphabet["O"].copy()
    d[:, :8] = alphabet["E"][:, :8]
    d[9:15, 5:8] = 0
    d[9:15, 2:5] = alphabet["E"][13:14, 2:5]
    alphabet["D"] = d
    return alphabet


def complete(alphabet, other):
    """Add the letters of the other launcher lettering and compose the remaining Spanish ones.

    The headings and the ratings share the design, size and baseline.
    """
    alphabet = {**other, **alphabet}
    # Acute accents: the grave accent of “TRÈS”, mirrored.
    for letter, base in ACUTE.items():
        if letter.isupper() and letter not in alphabet:
            alphabet[letter] = transfer_mark(alphabet[base], alphabet["È"], 128, mirror=True)
    # The stroke weight: the coverage of one row of I, in pixels.
    stem = float(alphabet["I"][11].sum()) / 255
    alphabet.setdefault("Ñ", add_tilde(alphabet["N"], 128, 1, stem, depth=1.6))
    u = alphabet["U"]
    _, xs = np.nonzero(u > 128)
    alphabet.setdefault("Ü", add_diaeresis(u, 128, 1, stem + .4, (xs.max() - xs.min()) * .5))
    # Q: O with a short diagonal tail across its lower right corner.
    o = alphabet["O"]
    ys, xs = np.nonzero(o > 128)
    q = np.pad(o, ((0, 0), (0, 2))).astype(np.float32)
    samples = 8
    canvas = np.zeros((q.shape[0] * samples, q.shape[1] * samples), np.uint8)
    start = (xs.max() - .3 * (xs.max() - xs.min()), ys.max() - 2.5)
    end = (xs.max() + 2.2, ys.max() + 1.6)
    cv2.line(canvas, tuple(int(round(v * samples)) for v in start), tuple(int(round(v * samples)) for v in end),
             255, int(round(stem * samples)))
    tail = cv2.resize(canvas, q.shape[::-1], interpolation=cv2.INTER_AREA).astype(np.float32)
    alphabet.setdefault("Q", np.rint(np.maximum(q, tail)).astype(np.uint8))
    return alphabet


def write(text, alphabet, size, right_aligned, image):
    require_letters(text, alphabet, image)
    pieces = [np.zeros((22, 7), np.uint8) if c == " " else alphabet[c] for c in text]
    # Both subpixel margins belong to the glyph. Overlap adjacent letters by one
    # column to preserve the spacing in right-aligned rating labels.
    spacing = -1 if right_aligned else 0
    width = sum(p.shape[1] for p in pieces) + (len(pieces) - 1) * spacing
    strip = np.zeros((22, width), np.uint8)
    x = 0
    for p in pieces:
        end = x + p.shape[1]
        strip[:, x:end] = np.maximum(strip[:, x:end], p)
        x = end + spacing
    w, h = size
    if width > w - 8:
        raise ValueError(f"The label {text!r} does not fit its original size")
    mask = np.zeros((h, w), np.uint8)
    x = w - 4 - width if right_aligned else 4
    mask[:, x:x + width] = strip
    return mask


def features(m):
    # The glow depends on the nearest stroke and on the strokes on either
    # side of a counter.
    m = m.astype(np.float32) / 255
    result = [m * 5]
    for radius in (1, 2, 3):
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * radius + 1,) * 2)
        result.append(cv2.dilate(m, kernel))
    for sigma in (0.65, 1.15, 1.8, 2.5):
        result.append(cv2.GaussianBlur(m, (0, 0), sigma, borderType=cv2.BORDER_CONSTANT) * sigma * 2)
    return np.stack(result, axis=-1).reshape(-1, len(result))


def illuminate(m, references):
    # Sample the RGBA values of similar neighbourhoods in labels with the same glow.
    # Interpolate between the three nearest samples to avoid banding.
    examples = np.vstack([features(stroke(ref)) for ref in references])
    palette = np.vstack([ref.reshape(-1, 4) for ref in references]).astype(np.float32)
    palette[:, :3] *= palette[:, 3:4] / 255
    neighbours = cv2.ml.KNearest.create()
    neighbours.train(examples, cv2.ml.ROW_SAMPLE, np.arange(len(examples), dtype=np.float32))
    _, _, indices, distances = neighbours.findNearest(features(m), 3)
    weights = 1 / (distances + 1e-6)
    colors = (palette[indices.astype(int)] * weights[:, :, None]).sum(axis=1) / weights.sum(axis=1)[:, None]
    colors[:, :3] = colors[:, :3] * 255 / np.maximum(colors[:, 3:4], 1)
    return Image.fromarray(colors.round().clip(0, 255).astype(np.uint8).reshape((*m.shape, 4)))


def shared_labels(assets, output, copy):
    labels = runpy.run_path(str(Path(__file__).with_name("build-labels.py")))
    read = labels["ReferenceTextures"](copy)
    for resource in labels["LABELS"]:
        if resource == "loadingtime":
            continue
        style = labels["family"](resource)
        m = labels["label_mask"](resource)
        if m.height != read("en", resource).height:
            raise ValueError(f"The label {resource} has a different height from the original")
        # Western launcher PNGs use 75% of the dimensions of the original BC7 textures.
        # For both 32 px families the launcher crops the bottom two rows.
        width = round(m.width * .75)
        if style == "spec":
            # In the 450-DIP DockPanel, two five-digit values and the multiplication sign occupy
            # 176 px. The Image control leaves a further 10 px between resolution and preset.
            width = min(width, 450 - 11 * 16 - 10)
        m = m.resize((width, round(m.height * .75)), Image.Resampling.LANCZOS)
        stem = "lb" + resource
        refs = [original(assets, language, stem) for language in ("en", "de", "fr")]
        m = np.array(m.crop((0, 0, m.width, refs[0].shape[0])))
        illuminate(m, refs).save(output / (stem + ".png"))


def prepare(assets, output, copy):
    cv2.setNumThreads(2)
    output.mkdir(exist_ok=True, parents=True)
    ratings, headings = rating_glyphs(assets), heading_glyphs(assets)
    letters = complete(ratings, headings)
    for i, text in enumerate(rating_labels(), start=1):
        n = f"lbscoretext_{i}"
        refs = [original(assets, lg, n) for lg in ("en", "fr", "de")]
        m = write(text, letters, (230, 22), True, n)
        illuminate(m, refs).save(output / (n + ".png"))
    refs = [original(assets, lg, "lbperformance") for lg in ("en", "fr", "de")]
    m = write(artwork_text("lbperformance"), complete(headings, ratings), (222, 22), False, "lbperformance")
    illuminate(m, refs).save(output / "lbperformance.png")
    shared_labels(assets, output, copy)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("assets", type=independent_path)
    cli.add_argument("output", type=independent_path)
    cli.add_argument("copy", type=independent_path, help="Independent benchmark copy with the official SqPack files")
    args = cli.parse_args()
    prepare(args.assets, args.output, args.copy)
