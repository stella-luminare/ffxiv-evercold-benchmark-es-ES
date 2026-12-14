"""Compose the in-game rating labels from the letters of the official rating textures.

Usage: python tools/build-ratings.py BENCHMARK_COPY [--output DIRECTORY] [--comparison IMAGE.png]

The benchmark shows the rating at the end of a run as a glowing caption read from
vfx/benchmark/texture/{language}{0-7}.atex (0 is the lowest rating). The captions use
a large capital followed by small capitals. This tool extracts the white face of each
letter from the English, French and German captions, sets the Spanish ratings of the
catalogue with fitted side bearings and recreates the red, yellow and green glow.
"""
import argparse
import json
from pathlib import Path
import runpy
import struct

import cv2
import numpy as np
from PIL import Image

from diacritics import ACUTE, add_diaeresis, add_tilde, base_letter, rescale, split_mark, transfer_mark
from paths import ASSETS, independent_path, require_letters


WIDTH, HEIGHT = 1024, 256
# Captions whose letters can be separated by their ink. Lower case marks small capitals.
SOURCES = {
    "en": {0: "Insufficient", 1: "Low", 5: "High"},
    "fr": {0: "Insuffisant", 3: "Moyen", 4: "Assez bon", 5: "Bon", 7: "Excellent"},
    "de": {0: "Unzureichend", 1: "Zu niedrig", 2: "Niedrig", 4: "Gut", 5: "Hoch",
           6: "Sehr hoch", 7: "Extrem hoch"},
}
# More captions that supply only the letters the sources lack. They stay out of the
# spacing fit, so letters that are already known keep their measured spacing.
SUPPLEMENTS = {"fr": {6: "Très bon"}}
# Large capitals that touch the following letter, isolated by their own ink.
CAPITALS = {"F": ("en", 4), "P": ("fr", 2), "V": ("en", 6)}
# The bearings of letters with no measured neighbour: (left side like, right side like).
SPACING_LIKE = {"p": ("r", "b"), "j": ("o", "i"), "k": ("l", "x"), "q": ("o", "o"), "v": ("w", "w")}
# Ratings 0-2 glow red, 3-4 yellow and 5-7 green.
GROUPS = ((0, 1, 2), (3, 4), (5, 6, 7))
FACE = .45


def read_caption(pack, language, number):
    path = f"vfx/benchmark/texture/{language}{number}.atex"
    data = pack.read(path)
    _, fmt, width, height = struct.unpack_from("<IIHH", data)
    if (fmt, width, height) != (0x3431, WIDTH, HEIGHT):
        raise ValueError(f"{path}: expected a {WIDTH}x{HEIGHT} DXT5 texture")
    first = struct.unpack_from("<I", data, 28)[0]
    surface = data[first:first + WIDTH * HEIGHT]
    image = Image.frombytes("RGBA", (WIDTH, HEIGHT), surface, "bcn", (3, "DXT5"))
    return np.asarray(image).astype(np.float32) / 255


def face(rgba):
    # The glow keeps an almost constant blue component; the face is white.
    return np.clip((rgba[:, :, 2] - .094) / .906, 0, 1) * rgba[:, :, 3]


def letters(rgba, text):
    ink = face(rgba)
    chars = text.replace(" ", "")
    # Letters are separated by columns without face; touching serifs may share a component.
    columns = np.pad((ink > FACE).any(axis=0).astype(np.int8), 1)
    changes = np.diff(columns)
    parts = list(zip(np.flatnonzero(changes == 1), np.flatnonzero(changes == -1), strict=True))
    if len(parts) != len(chars):
        raise ValueError(f"The letters of {text!r} have changed")
    samples = []
    for k, (ch, (start, end)) in enumerate(zip(chars, parts, strict=True)):
        left = max(start - 4, parts[k - 1][1] + 1 if k else 0)
        right = min(end + 4, parts[k + 1][0] - 1 if k + 1 < len(parts) else WIDTH)
        glyph = np.zeros((HEIGHT, end - start + 8), np.float32)
        glyph[:, left - start + 4:right - start + 4] = ink[:, left:right]
        samples.append((ch, start, end - start, glyph))
    return samples


def capital(rgba, index):
    # A letter that touches its neighbours' columns, isolated by its own ink.
    ink = face(rgba)
    _, labels, stats, _ = cv2.connectedComponentsWithStats((ink > FACE).astype(np.uint8))
    order = sorted(range(1, len(stats)), key=lambda i: stats[i, cv2.CC_STAT_LEFT])
    x, _, w, _, _ = stats[order[index]]
    region = cv2.dilate((labels == order[index]).astype(np.uint8), np.ones((7, 7), np.uint8))
    return (ink * region)[:, x - 4:x + w + 4]


def fit_spacing(words):
    # Two side bearings per letter and one word space, regularised towards a typical gap.
    chars = sorted({ch for text, samples in words for ch, *_ in samples})
    index = {c: i for i, c in enumerate(chars)}
    n = len(chars)
    rows, gaps = [], []
    for text, samples in words:
        positions = [i for i, c in enumerate(text) if c != " "]
        for k in range(len(samples) - 1):
            (a, x, w, _), (b, nx, _, _) = samples[k], samples[k + 1]
            row = np.zeros(2 * n + 1)
            row[index[a]] = row[n + index[b]] = 1
            row[-1] = positions[k + 1] - positions[k] > 1
            rows.append(row)
            gaps.append(nx - x - w)
    rows.extend(np.eye(2 * n + 1) * .5)
    gaps.extend([5] * (2 * n) + [40 * .5])
    bearings = np.linalg.lstsq(np.array(rows), np.array(gaps), rcond=None)[0]
    # Derived letters borrow the bearing of the side they share with a reference letter.
    # A composed letter is spaced as its base, and a large capital without measurements
    # as its small capital.
    def side(c, right):
        c = base_letter(c)
        if c in index:
            return c
        c = c.lower() if c.lower() in index or c.lower() in SPACING_LIKE else c
        return SPACING_LIKE[c][right] if c in SPACING_LIKE else c
    return lambda a, b, space: (bearings[index[side(a, 1)]] + bearings[n + index[side(b, 0)]]
                                + space * bearings[-1])


def small_capital(capital, height, widen=1.04):
    # Scale a large capital to the small-capital height on the shared baseline. Widen it
    # slightly more than its height so that its stems keep the weight of the small capitals.
    ys, xs = np.nonzero(capital > FACE)
    top, base = ys.min(), ys.max() + 1
    scale = height / (base - top)
    w = int(round(capital.shape[1] * scale * widen))
    h = int(round(base * scale))
    small = cv2.resize(capital[:base], (w, h), interpolation=cv2.INTER_AREA)
    glyph = np.zeros((HEIGHT, w), np.float32)
    glyph[base - h:base] = small
    return glyph


def derived_letters(glyphs, capital_p):
    # The reference captions contain no small P or J.
    # P: the large capital of the French “Passable”, with its open bowl, at small-capital size.
    ys, _ = np.nonzero(glyphs["r"] > FACE)
    glyphs["p"] = small_capital(capital_p, ys.max() + 1 - ys.min())
    # J: the thick stem and bowl of a mirrored U, without the thin stem.
    u = np.fliplr(glyphs["u"])
    ys, xs = np.nonzero(u > FACE)
    top, base = ys.min(), ys.max()
    upper = np.nonzero((u[top + 10:top + 40] > FACE).any(axis=0))[0]
    split = upper[np.nonzero(np.diff(upper) > 1)[0][0]] + 1
    thick = upper[upper > split].min()
    j = u.copy()
    j[:base - int(.3 * (base - top)), :thick - 4] = 0
    glyphs["j"] = j


def _margins(glyph):
    # Glyphs keep four columns on each side for antialiasing that reaches the neighbours.
    return np.pad(glyph, ((0, 0), (4, 4)))


def _height(glyph):
    ys, _ = np.nonzero(glyph > FACE)
    return ys.max() + 1 - ys.min()


def spanish_letters(glyphs):
    """Complete the Spanish alphabet from the pieces of the official captions."""
    small_height = _height(glyphs["h"])
    ratio = _height(glyphs["H"]) / small_height
    i = glyphs["i"]
    stem = int(np.count_nonzero(i[np.nonzero(i > FACE)[0].max() - small_height // 2] > FACE))
    # V: the large capital without the swash that rises above the capitals.
    cap_top = np.nonzero(glyphs["H"] > FACE)[0].min()
    v = glyphs["V"].copy()
    v[:cap_top] = 0
    glyphs.setdefault("v", small_capital(v, small_height))
    # K: the stem of L with the arm and leg of X, from the crossing of its diagonals.
    x, ell = glyphs["x"], glyphs["l"]
    ys, _ = np.nonzero(x > FACE)
    row = np.flatnonzero(x[(ys.min() + ys.max()) // 2] > FACE)
    arms = x[:, (row.min() + row.max()) // 2 - stem // 2:]
    stem_end = np.flatnonzero((ell > FACE).any(axis=0)).min() + stem
    k = np.zeros((x.shape[0], stem_end + arms.shape[1]), np.float32)
    k[:, :stem_end + 4] = ell[:, :stem_end + 4]
    np.maximum(k[:, stem_end - stem // 2:stem_end - stem // 2 + arms.shape[1]], arms,
               out=k[:, stem_end - stem // 2:stem_end - stem // 2 + arms.shape[1]])
    glyphs.setdefault("k", k[:, :np.flatnonzero((k > 0).any(axis=0)).max() + 5])
    # Q: O with a tail that sweeps from its foot to the right, under the next letter.
    o = glyphs["o"]
    oys, oxs = np.nonzero(o > FACE)
    q = np.pad(o, ((0, 0), (0, stem)))
    t = np.linspace(0, 1, 60)
    samples = 8
    canvas = np.zeros((q.shape[0] * samples, q.shape[1] * samples), np.uint8)
    path_x = (oxs.min() + oxs.max()) / 2 + t * ((oxs.max() - oxs.min()) / 2 + stem * 1.2)
    path_y = oys.max() - stem * .2 + stem * .9 * np.sin(np.pi * t * .8)
    weight = stem * .45 * (1 - t) + 1.5
    outline = np.vstack((np.column_stack((path_x, path_y - weight / 2)),
                         np.column_stack((path_x, path_y + weight / 2))[::-1]))
    cv2.fillPoly(canvas, [np.round(outline * samples).astype(np.int32)], 255)
    tail = cv2.resize(canvas, q.shape[::-1], interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    glyphs.setdefault("q", np.maximum(q, tail))
    # Large capitals that no caption shows: the small capital at large-capital size.
    for small in "cdjkoqrwxy":
        if small.upper() not in glyphs:
            body = glyphs[small][:, 4:-4]
            glyphs[small.upper()] = _margins(rescale(body, FACE, _height(body) * ratio, widen=1 / 1.04))
    # Acute accents: the grave accent of “Très”, mirrored. Capitals take it enlarged.
    for letter, base in ACUTE.items():
        if letter not in glyphs:
            glyphs[letter] = transfer_mark(glyphs[base], glyphs["è"], FACE, mirror=True,
                                           scale=ratio if letter.isupper() else 1)
    # The tilde and the diaeresis keep the distance of the accent above the letter.
    _, mark, (_, top, _, _) = split_mark(glyphs["è"], FACE)
    gap = top - np.nonzero(mark > FACE)[0].max() - 1
    for letter, base, size in (("ñ", "n", 1), ("Ñ", "N", ratio)):
        glyphs.setdefault(letter, add_tilde(glyphs[base], FACE, gap * size, stem * .7 * size))
    for letter, base, size in (("ü", "u", 1), ("Ü", "U", ratio)):
        _, xs = np.nonzero(glyphs[base] > FACE)
        glyphs.setdefault(letter, add_diaeresis(glyphs[base], FACE, gap * size, stem * 1.3 * size,
                                                (xs.max() - xs.min()) * .45))


def halo_features(ink):
    features = [ink]
    for dilation, sigma in ((0, 1.5), (0, 4.0), (0, 9.0), (0, 18.0), (3, 3.0), (6, 8.0), (10, 14.0)):
        field = ink
        if dilation:
            d = 2 * dilation + 1
            field = cv2.dilate(field, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (d, d)))
        features.append(cv2.GaussianBlur(field, (0, 0), sigma) * (1 - ink))
    return np.stack(features, axis=-1)


def fit_halo(images):
    samples, colors = [], []
    for rgba in images:
        pre = rgba.copy()
        pre[:, :, :3] *= pre[:, :, 3:]
        samples.append(halo_features(face(rgba))[::2, ::2].reshape(-1, 8))
        colors.append(pre[::2, ::2].reshape(-1, 4))
    return np.linalg.lstsq(np.vstack(samples), np.vstack(colors), rcond=None)[0]


def render(ink, halo):
    pre = np.clip(halo_features(ink) @ halo, 0, 1)
    alpha = np.maximum(pre[:, :, 3:], 1e-6)
    rgb = np.clip(pre[:, :, :3] / alpha, 0, 1)
    out = np.dstack((rgb, pre[:, :, 3]))
    out[pre[:, :, 3] < 1 / 255] = 0
    return Image.fromarray(np.rint(out * 255).astype(np.uint8))


def compose(text, glyphs, gap, centre):
    chars = [c for c in text if c != " "]
    spaces = [text[i + 1] == " " for i, c in enumerate(text[:-1]) if c != " "]
    x, placed = 0.0, []
    for k, ch in enumerate(chars):
        g = glyphs[ch]
        placed.append((x, g))
        if k + 1 < len(chars):
            x += (g.shape[1] - 8) + gap(ch, chars[k + 1], spaces[k])
    width = x + placed[-1][1].shape[1] - 8
    if width > WIDTH - 48:
        raise ValueError(f"{text!r} does not fit the caption")
    ink = np.zeros((HEIGHT, WIDTH), np.float32)
    start = centre - width / 2
    for x, g in placed:
        left = int(round(start + x)) - 4
        ink[:, left:left + g.shape[1]] = np.maximum(ink[:, left:left + g.shape[1]], g)
    return ink


def caption_text(label):
    # A large capital followed by small capitals, as in the official captions.
    return label[:1].upper() + label[1:].lower()


def main():
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("copy", type=independent_path)
    parser.add_argument("--output", type=independent_path, default=ASSETS / "game/ratings")
    parser.add_argument("--comparison", type=independent_path)
    args = parser.parse_args()

    helpers = runpy.run_path(str(Path(__file__).with_name("build-catalog.py")))
    pack = helpers["Pack"](args.copy / "game/sqpack/ffxiv/080000.win32")
    captions = {(lang, n): read_caption(pack, lang, n)
                for lang in ("en", "fr", "de") for n in range(8)}

    words, glyphs = [], {}
    for lang, texts in SOURCES.items():
        for n, text in texts.items():
            samples = letters(captions[lang, n], text)
            words.append((text, samples))
            for ch, _, _, g in samples:
                glyphs.setdefault(ch, g)
    derived_letters(glyphs, capital(captions["fr", 2], 0))
    for lang, texts in SUPPLEMENTS.items():
        for n, text in texts.items():
            for ch, _, _, g in letters(captions[lang, n], text):
                glyphs.setdefault(ch, g)
    for ch, (lang, n) in CAPITALS.items():
        glyphs.setdefault(ch, capital(captions[lang, n], 0))
    spanish_letters(glyphs)
    gap = fit_spacing(words)
    centres = []
    for rgba in captions.values():
        cols = np.nonzero((face(rgba) > FACE).any(axis=0))[0]
        centres.append((cols.min() + cols.max() + 1) / 2)
    centre = float(np.median(centres))
    halos = [fit_halo([captions[lang, n] for lang in ("en", "fr", "de") for n in group]) for group in GROUPS]

    with (ASSETS / "data/catalog.json").open(encoding="utf-8") as file:
        launcher = {row["id"]: row["text"] for row in json.load(file)["launcher"]}
    # Launcher rows 367-374 run from the highest rating to the lowest.
    labels = [caption_text(launcher[374 - n]) for n in range(8)]
    args.output.mkdir(parents=True, exist_ok=True)
    results = []
    for n, label in enumerate(labels):
        halo = halos[next(i for i, g in enumerate(GROUPS) if n in g)]
        require_letters(label, glyphs, f"ratings/{n}.png")
        image = render(compose(label, glyphs, gap, centre), halo)
        image.save(args.output / f"{n}.png", optimize=True)
        results.append(image)

    if args.comparison:
        sheet = Image.new("RGB", (2 * WIDTH, 8 * HEIGHT))
        for n, image in enumerate(results):
            for column, rgba in enumerate((captions["en", n], None)):
                tile = Image.fromarray(np.rint(rgba * 255).astype(np.uint8)) if rgba is not None else image
                background = Image.new("RGBA", tile.size, (0, 0, 0, 255))
                background.alpha_composite(tile)
                sheet.paste(background.convert("RGB"), (column * WIDTH, n * HEIGHT))
        sheet.save(args.comparison)


if __name__ == "__main__":
    main()
