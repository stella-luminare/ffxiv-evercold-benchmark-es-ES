"""Recompose the clan headings from the small capitals in the benchmark's official UI art.

Usage: python tools/build-clan-headings.py BENCHMARK_COPY [--output DIRECTORY]
Add --comparison IMAGE.png to save matched English, French, German and Spanish samples.
"""
import argparse
import base64
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import runpy
import struct
import zlib

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from diacritics import ACUTE, DIAERESIS, base_letter, rescale, transfer_mark
from paths import ASSETS, independent_path, require_letters


# Texture IDs and Lobby row IDs are independent identifiers.
CLANS = {
    126011: 120, 126012: 122, 126021: 124, 126022: 126, 126031: 128, 126032: 130,
    126041: 132, 126042: 134, 126051: 136, 126052: 138, 126061: 142, 126062: 144,
    126071: 462, 126072: 464, 126081: 466, 126082: 468,
}
# Case is significant: the originals use large capitals and small capitals in a single line.
EXAMPLES = {
    "en": {
        126001: "Hyur", 126002: "Elezen", 126003: "Lalafell", 126005: "Roegadyn",
        126006: "Au Ra", 126007: "Hrothgar", 126008: "Viera",
        126011: "Midlander", 126012: "Highlander", 126021: "Wildwood",
        126022: "Duskwight", 126031: "Plainsfolk", 126032: "Dunesfolk",
        126041: "Seekers of the Sun", 126042: "Keepers of the Moon",
        126051: "Sea Wolves", 126052: "Hellsguard", 126061: "Raen", 126062: "Xaela",
        126071: "Helions", 126072: "The Lost", 126081: "Rava", 126082: "Veena",
        126201: "Halone", 126202: "Menphina", 126203: "Thaliak", 126204: "Nymeia",
        126205: "Llymlaen", 126206: "Oschon", 126207: "Byregot", 126208: "Rhalgr",
        126209: "Azeyma", 126211: "Nophica", 126212: "Althyk", 126301: "Gladiator",
        126302: "Pugilist", 126303: "Marauder", 126304: "Lancer", 126305: "Archer",
        126306: "Conjurer", 126307: "Thaumaturge", 126308: "Arcanist",
        126310: "Tank", 126311: "Healer", 126401: "Limsa Lominsa", 126402: "Gridania",
        126501: "World",
    },
    "fr": {
        126012: "Hyurgoth", 126031: "Peuple des Plaines", 126032: "Peuple des Dunes",
        126041: "Tribu du Soleil", 126042: "Tribu de la Lune", 126051: "Clan de la Mer",
        126052: "Clan du Feu", 126301: "Gladiateur", 126302: "Pugiliste",
        126307: "Occultiste",
    },
    "de": {
        126001: "Hyuran", 126021: "Erlschatten", 126031: "Halmlinge", 126032: "Sandlinge",
        126041: "Goldtatzen", 126042: "Mondstreuner", 126072: "Die Losgesagten",
        126304: "Pikenier", 126306: "Druide", 126308: "Hermetiker",
    },
}
# More official headings. They supply only the letters that the examples lack,
# including all-capital titles and the marks of French and German letters.
SUPPLEMENTS = {
    "en": {126004: "Miqo'te", 126403: "Ul'dah"},
    "fr": {126002: "Élézen", 126071: "Hélion", 126072: "Éloigné",
           126022: "Crépusculaire", 126306: "Élémentaliste"},
    "de": {126011: "Wiesländer", 126012: "Hochländer", 126204: "NYMEIA",
           126212: "ALTHYK", 126305: "WALDLÄUFER", 126306: "DRUIDE"},
    "ja": {126101: "EORZEAN CALENDAR", 126501: "WORLD"},
}
# Letters without any measured neighbour borrow the spacing of a similar letter.
# The tail of Q runs under the following letter, so Q is always spaced as O.
SPACING_LIKE = {"J": "I", "Q": "O", "X": "A", "j": "i", "q": "o", "x": "a"}
TAILED = {"Q": "O", "q": "o"}
# These labels are held out of both glyph extraction and spacing estimates.
CONTROLS = [("en", 126101, "Eorzean Calendar"), ("fr", 126011, "Hyurois"),
            ("fr", 126021, "Sylvestre"), ("de", 126052, "Lohengarde"),
            ("de", 126022, "Dunkelalben")]
HEIGHT, WIDTH = 136, 1600


def read_texture(pack, path_hash, language, icon):
    path = f"ui/icon/126000/{language}/{icon}_hr1.tex"
    with pack.dat.open("rb") as stream:
        stream.seek(8 * pack.entries[path_hash(path)])
        size, kind, _, _, _, levels = struct.unpack("<6I", stream.read(24))
        table = stream.read(size - 24)
        prefix, _, _, first, count = struct.unpack_from("<5I", table)
        meta = stream.read(prefix)
        if (kind, levels, prefix, struct.unpack_from("<IHH", meta, 4)) != (4, 1, 80, (0x3431, WIDTH, HEIGHT)):
            raise ValueError(f"{path}: unexpected texture format")
        blocks = []
        for amount, in struct.iter_unpack("<H", table[20 + 2 * first:20 + 2 * (first + count)]):
            start = stream.tell()
            header, _, packed, raw = struct.unpack("<4I", stream.read(16))
            stream.seek(start + header)
            blocks.append(stream.read(raw) if packed == 32000 else zlib.decompress(stream.read(packed), -15))
            stream.seek(start + amount)
    return Image.frombytes("RGBA", (WIDTH, HEIGHT), b"".join(blocks), "bcn", (3, "DXT5"))


def face(image):
    # The white face and the cyan glow differ most in the premultiplied red channel.
    rgba = np.asarray(image).astype(np.float32) / 255
    return np.ascontiguousarray(rgba[:, :, 0] * rgba[:, :, 3])


def letter_samples(image, text):
    ink = face(image)
    letters = text.replace(" ", "")
    for threshold in (.64, .75, .85, .91):
        _, labels, stats, _ = cv2.connectedComponentsWithStats((ink > threshold).astype(np.uint8))
        found = [(int(x), int(y), int(w), int(h), i) for i, (x, y, w, h, area)
                 in enumerate(stats[1:], 1) if area >= 30]
        # An accent or diaeresis lies entirely above the body of the letter it belongs to.
        marks = {}
        for part in found:
            x, y, w, h, _ = part
            owner = [p for p in found if p is not part and p[1] >= y + h - 1
                     and p[0] <= x + w / 2 <= p[0] + p[2]]
            if owner:
                marks.setdefault(owner[0][4], []).append(part[4])
        hidden = {i for group in marks.values() for i in group}
        parts = sorted(p for p in found if p[4] not in hidden and (stats[p[4], cv2.CC_STAT_AREA] >= 70
                                                                   or letters.count("'")))
        if len(parts) != len(letters):
            continue
        if any(ch.isalpha() and (top < 37) != ch.isupper() for ch, (_, top, _, _, _) in zip(letters, parts)):
            continue
        samples = []
        for x, y, width, height, index in parts:
            # Isolate antialiasing belonging to this letter, including overlapping serifs.
            crop = slice(x - 3, x + width + 3)
            region = cv2.dilate(np.isin(labels[:, crop], [index, *marks.get(index, [])]).astype(np.uint8),
                                np.ones((5, 5), np.uint8))
            glyph = ink[:, crop] * region
            samples.append((x, width, glyph))
        return list(zip(letters, samples))
    return []


def leading_capital(image):
    """Cut the large capital that starts a heading where it touches the next letter."""
    ink = face(image)
    _, labels, stats, _ = cv2.connectedComponentsWithStats((ink > .75).astype(np.uint8))
    index = min(range(1, len(stats)), key=lambda i: stats[i, cv2.CC_STAT_LEFT]
                if stats[i, cv2.CC_STAT_AREA] >= 70 else WIDTH)
    x = stats[index, cv2.CC_STAT_LEFT]
    # Small capitals start below row 37, so the top of the line belongs to the capital alone.
    own = labels[:37] == index
    right = int(np.flatnonzero(own.any(axis=0)).max()) + 1
    region = cv2.dilate((labels == index).astype(np.uint8), np.ones((5, 5), np.uint8))
    region[:, right + 1:] = 0
    return right - x, (ink * region)[:, x - 3:right + 3]


def fit_spacing(lines, characters):
    # Learn two side bearings from actual neighbouring ink edges. Regularise the
    # pair residual so that a single noisy observation does not dominate kerning.
    chars = sorted(characters)
    indices = {c: i for i, c in enumerate(chars)}
    count = len(chars)
    matrix, distances, pairs = [], [], defaultdict(list)
    starts = defaultdict(list)
    observations = []
    for text, samples in lines:
        cursor = 0
        for i, (ch, (x, width, _)) in enumerate(samples):
            if i == 0:
                starts[ch].append(x)
            if i + 1 == len(samples):
                break
            next_ch, (next_x, _, _) = samples[i + 1]
            spaces = text[cursor + 1] == " "
            feature = np.zeros(2 * count + 1)
            feature[indices[ch]] = 1
            feature[count + indices[next_ch]] = 1
            feature[-1] = int(spaces)
            gap = next_x - x - width
            observations.append((ch, next_ch, spaces, feature, gap))
            matrix.append(feature)
            distances.append(gap)
            cursor += 2 if spaces else 1
    matrix.extend(np.eye(2 * count + 1) * .8)
    distances.extend([1.6] * (2 * count) + [32 * .8])
    bearings = np.linalg.lstsq(matrix, distances, rcond=None)[0]
    for ch, next_ch, spaces, feature, gap in observations:
        if not spaces:
            pairs[ch, next_ch].append(gap - feature @ bearings)
    def gap(left, right, space):
        left, right = left.replace("ñ", "n"), right.replace("ñ", "n")
        basic = bearings[indices[left]] + bearings[count + indices[right]]
        if space:
            return basic + bearings[-1]
        errors = pairs[left, right]
        return basic + (np.median(errors) * len(errors) / (len(errors) + .25) if errors else 0)
    return starts, gap


def halo_features(ink):
    features = [ink]
    for dilation, sigma in ((0, 1.0), (0, 3.0), (0, 6.0), (0, 12.0),
                            (2, 1.5), (2, 4.0), (4, 5.0), (4, 11.0), (8, 8.0)):
        field = ink
        if dilation:
            diameter = 2 * dilation + 1
            kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (diameter, diameter))
            field = cv2.dilate(field, kernel)
        features.append(cv2.GaussianBlur(field, (0, 0), sigma) * (1 - ink))
    return np.stack(features, axis=-1)


def fit_halo(images):
    # Fit the original cyan outer glow and alpha in premultiplied space.
    samples, colors = [], []
    for image in images:
        x = image.getbbox()[2]
        rgba = np.asarray(image)[:, :x].astype(np.float32) / 255
        rgba[:, :, :3] *= rgba[:, :, 3:]
        samples.append(halo_features(rgba[:, :, 0])[::3, ::3].reshape(-1, 10))
        colors.append(rgba[::3, ::3].reshape(-1, 4))
    return np.linalg.lstsq(np.vstack(samples), np.vstack(colors), rcond=None)[0]


def tilde(glyph, size=1.0):
    # No reference heading has a tilde. Keep the native N outline and draw just
    # the two bowed strokes of the mark above its height; size enlarges it for Ñ.
    result = glyph.copy()
    y, x = np.where(glyph > .5)
    cx = (x.min() + x.max()) / 2
    cy = y.min() - 9 * size
    scale = 8
    mark = np.zeros((HEIGHT * scale, glyph.shape[1] * scale), np.uint8)
    t = np.linspace(0, 1, 81)
    edge = 2.5 * size * np.sin(2 * np.pi * t)
    weight = (1.8 * np.sin(np.pi * t) + .45) * size
    xs = cx - 13 * size + 26 * size * t
    top = np.column_stack((xs + 1, cy - edge - weight))
    bottom = np.column_stack((xs - 1, cy - edge + weight))
    cv2.fillPoly(mark, [np.round(np.vstack((top, bottom[::-1])) * scale).astype(np.int32)], 255)
    mark = cv2.resize(mark, glyph.shape[::-1], interpolation=cv2.INTER_AREA)
    return np.maximum(result, mark.astype(np.float32) / 255)


class Lettering:
    def __init__(self, read):
        choices = defaultdict(list)
        measured = []
        for lang, words in EXAMPLES.items():
            for icon, text in words.items():
                samples = letter_samples(read(lang, icon), text)
                if samples:
                    measured.append((text, samples))
                    for letter, sample in samples:
                        choices[letter].append(sample)
        self.glyphs = {}
        for letter, samples in choices.items():
            widths = [item[1] for item in samples]
            _, width, glyph = min(samples, key=lambda item: abs(item[1] - np.median(widths)))
            self.glyphs[letter] = width, glyph
        self.starts, gap = fit_spacing(measured, choices)
        # Letters found only in the supplements take their spacing from a second fit.
        extra = defaultdict(list)
        for lang, words in SUPPLEMENTS.items():
            for icon, text in words.items():
                samples = letter_samples(read(lang, icon), text)
                if not samples:
                    raise ValueError(f"The letters of {lang}/{icon} {text!r} have changed")
                measured.append((text, samples))
                for letter, sample in samples:
                    if letter not in self.glyphs:
                        extra[letter].append(sample)
        for letter, samples in extra.items():
            widths = [item[1] for item in samples]
            _, width, glyph = min(samples, key=lambda item: abs(item[1] - np.median(widths)))
            self.glyphs[letter] = width, glyph
        starts, wider_gap = fit_spacing(measured, choices.keys() | extra.keys())
        for letter, values in starts.items():
            self.starts.setdefault(letter, values)
        # The only X of the headings touches the following small capital.
        self.glyphs.setdefault("X", leading_capital(read("en", 126062)))
        if "q" in self.glyphs:
            self.glyphs["q"] = self.glyphs["o"][0], self.glyphs["q"][1]
        fitted = (choices.keys() | extra.keys()) - TAILED.keys()
        def spacing(left, right, space):
            left, right = (c if c in fitted else SPACING_LIKE[c] for c in map(base_letter, (left, right)))
            if left in choices and right in choices:
                return gap(left, right, space)
            return wider_gap(left, right, space)
        self.gap = spacing
        self.complete()
        self.halo = fit_halo([read(lang, icon) for lang, icon in
                              (("en", 126011), ("en", 126041), ("de", 126041), ("fr", 126051))])

    def complete(self):
        """Compose the Spanish letters that no official heading shows."""
        glyphs = self.glyphs
        n_width, n_glyph = glyphs["n"]
        glyphs["ñ"] = n_width, tilde(n_glyph)
        # Large and small capitals share the design: scale one into the other.
        def height(letter):
            ys, _ = np.nonzero(glyphs[letter][1] > .5)
            return ys.max() + 1 - ys.min()
        ratio = height("H") / height("h")
        for small, large in (("j", "J"), ("q", "Q"), ("x", "X")):
            source, target = (small, large) if small in glyphs else (large, small)
            if target not in glyphs:
                width, glyph = glyphs[source]
                factor = ratio if target.isupper() else 1 / ratio
                scaled = rescale(glyph, .5, height(source) * factor)
                glyphs[target] = width * scaled.shape[1] / glyph.shape[1], scaled
        width, glyph = glyphs["N"]
        glyphs["Ñ"] = width, tilde(glyph, ratio)
        donors = {**{c: "É" if c.isupper() else "é" for c in ACUTE},
                  **{c: "Ä" if c.isupper() else "ä" for c in DIAERESIS}}
        for letter, donor in donors.items():
            if letter not in glyphs:
                width, glyph = glyphs[base_letter(letter)]
                glyphs[letter] = width, transfer_mark(glyph, glyphs[donor][1], .5)

    def render(self, text):
        require_letters(text, self.glyphs, "clan heading")
        ink = np.zeros((HEIGHT, WIDTH), np.float32)
        pen = float(np.median(self.starts[text[0]])) if self.starts[text[0]] else 23
        for i, ch in enumerate(text):
            if ch == " ":
                continue
            width, glyph = self.glyphs[ch]
            start = round(pen) - 3
            if start < 0 or start + glyph.shape[1] > WIDTH:
                raise ValueError(f"The heading does not fit the texture: {text}")
            region = ink[:, start:start + glyph.shape[1]]
            np.maximum(region, glyph, out=region)
            if i < len(text) - 1:
                space = text[i + 1] == " "
                pen += width + self.gap(ch, text[i + 1 + space], space)
        rgba = np.clip(halo_features(ink) @ self.halo, 0, 1)
        alpha = rgba[:, :, 3:]
        rgba[:, :, :3] = np.divide(rgba[:, :, :3], alpha, out=np.zeros_like(rgba[:, :, :3]), where=alpha > .001)
        return Image.fromarray((rgba * 255).round().astype(np.uint8))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("copy", type=independent_path)
    parser.add_argument("--output", type=independent_path, default=ASSETS / "game/clan-headings")
    parser.add_argument("--comparison", type=independent_path)
    args = parser.parse_args()
    helpers = runpy.run_path(str(Path(__file__).with_name("build-catalog.py")))
    packages = args.copy / "game/sqpack/ffxiv"
    ui = helpers["Pack"](packages / "060000.win32")
    data = helpers["Pack"](packages / "0a0000.win32")
    def read(lang, icon):
        return read_texture(ui, helpers["path_hash"], lang, icon)
    catalog = json.loads((ASSETS / "data/catalog.json").read_text(encoding="utf-8"))
    lobby = helpers["cells"](data, "Lobby", "en")
    translated = {cell["row"]: cell for cell in catalog["native"]["Lobby"] if cell["column"] == 0}
    art = Lettering(read)
    args.output.mkdir(parents=True, exist_ok=True)
    rendered = {}
    for icon, row in CLANS.items():
        cell = translated.get(row)
        if cell is None:
            continue
        if hashlib.sha256(lobby[row][0]).hexdigest() != cell["original"]:
            raise ValueError(f"The original of Lobby row {row} does not match.")
        title = base64.b64decode(cell["payload"], validate=True).decode("utf-8")
        rendered[icon] = art.render(title)
        rendered[icon].save(args.output / f"{icon}.png")
        print(f"{icon}: {title}")
    for lang, icon, word in CONTROLS:
        reference, rebuilt = read(lang, icon), art.render(word)
        a, b = face(reference), face(rebuilt)
        old, new = (np.flatnonzero(pixels.max(axis=0) > .5) for pixels in (a, b))
        print(f"{lang}/{word}: width {new[-1]-new[0]+1} px (original {old[-1]-old[0]+1} px)")
    if args.comparison:
        canvas = Image.new("RGB", (4 * 365, 36 + len(rendered) * 70), (23, 40, 62))
        draw = ImageDraw.Draw(canvas)
        font = ImageFont.truetype(str(ASSETS / "fonts/SourceSansPro-Regular.otf"), 18)
        for col, label in enumerate(("English", "Français", "Deutsch", "Español (ES)")):
            draw.text((col * 365 + 6, 5), label, font=font, fill="white")
        for idx, (icon, image) in enumerate(rendered.items()):
            for col, sample in enumerate([read(lang, icon) for lang in ("en", "fr", "de")] + [image]):
                # Use the same scale and left edge for every title.
                small = sample.resize((560, 48), Image.Resampling.LANCZOS).crop((0, 0, 365, 48))
                canvas.paste(small, (col * 365, 35 + idx * 70), small)
        args.comparison.parent.mkdir(parents=True, exist_ok=True)
        canvas.save(args.comparison)


if __name__ == "__main__":
    main()
