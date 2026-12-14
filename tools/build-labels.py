"""Compose scoreboard labels and recover their glow from the reference textures.

Usage: python tools/build-labels.py BENCHMARK_COPY [--output OUTPUT_DIRECTORY]
Preparation requires Pillow with BC7 support, NumPy, OpenCV, HarfBuzz and FreeType.
The patcher embeds the finished PNGs.
"""
import argparse
from io import BytesIO
from pathlib import Path
import runpy
import struct
import zlib

import cv2
import numpy as np
from PIL import Image, ImageFilter

from paths import ASSETS, artwork_text, independent_path

ROOT = Path(__file__).resolve().parent
# The scoreboard textures patched by the mod; their texts are in assets/data/artwork.tsv.
LABELS = ("score", "loadingtime", "feverlow", "feverhigh", "spec_1", "spec_2", "spec_3", "spec_4",
          "spec_5", "spec_6", "spec_7", "spec_8", "spec_9", "spec_11")


class ReferenceTextures:
    """Read the first BC7 surface from a TEX entry in a read-only package."""

    def __init__(self, copy):
        helpers = runpy.run_path(str(ROOT / "build-catalog.py"))
        self.pack = helpers["Pack"](independent_path(copy) / "game/sqpack/ffxiv/000000.win32")
        self.path_hash = helpers["path_hash"]

    def __call__(self, language, asset):
        path = f"common/bench/ingame/{language}/-lb{asset}.tex"
        offset = 8 * self.pack.entries[self.path_hash(path)]
        with self.pack.dat.open("rb") as stream:
            stream.seek(offset)
            header_size, kind, _, _, _, count = struct.unpack("<6I", stream.read(24))
            if kind != 4 or count != 1:
                raise ValueError(path)
            table = stream.read(header_size - 24)
            tex_size, _, _, first, count = struct.unpack_from("<5I", table)
            metadata = stream.read(tex_size)
            fmt, width, height = struct.unpack_from("<IHH", metadata, 4)
            if fmt != 0x6432:
                raise ValueError(f"{path}: expected BC7")
            chunks = []
            for block_size in struct.unpack_from(f"<{count}H", table, 20 + 2 * first):
                position = stream.tell()
                head, _, compressed, raw = struct.unpack("<4I", stream.read(16))
                stream.seek(position + head)
                chunk = stream.read(raw if compressed == 32000 else compressed)
                chunks.append(chunk if compressed == 32000 else zlib.decompress(chunk, -15))
                stream.seek(position + block_size)
        blocks = b"".join(chunks)
        dds = bytearray(128)
        dds[:4] = b"DDS "
        struct.pack_into("<6I", dds, 4, 124, 0x81007, height, width, len(blocks), 0)
        struct.pack_into("<II4s", dds, 76, 32, 4, b"DX10")
        struct.pack_into("<I", dds, 108, 0x1000)
        return Image.open(BytesIO(dds + struct.pack("<5I", 98, 3, 0, 1, 0) + blocks)).convert("RGBA")


def ink_mask(image, style):
    # The outline glow contains little blue. Use premultiplied blue to separate
    # the white fill (ivory for special messages) from the surrounding glow.
    pixels = np.asarray(image).astype(float)
    white = 207 if style == "fever" else 255
    amber = 10 if style == "fever" else 17
    ink = (pixels[:, :, 2] - amber) / (white - amber) * pixels[:, :, 3]
    ink[ink < 10] = 0
    return Image.fromarray(np.uint8(np.clip(ink.round(), 0, 255)))


def _features(mask):
    images = [mask]
    for size in (1, 3, 5):
        edge = mask if size == 1 else mask.filter(ImageFilter.MaxFilter(size))
        for radius in (0, 0.65, 1.2, 2.1, 3.2, 4.7):
            if size == 1 and radius == 0:
                continue
            images.append(edge if not radius else edge.filter(ImageFilter.GaussianBlur(radius)))
    return np.stack([np.asarray(channel, dtype=float) / 255 for channel in images], axis=-1)


class Halo:
    """Estimate glow colour and opacity from glyph coverage in neighbouring pixels."""

    def __init__(self, references, style):
        strokes, colors = [], []
        for original in references:
            samples = _features(ink_mask(original, style))
            rgba = np.asarray(original, dtype=float) / 255
            rgba[:, :, :3] *= rgba[:, :, 3, None]
            strokes.append(samples.reshape(-1, samples.shape[-1]))
            colors.append(rgba.reshape(-1, 4))
        samples = np.vstack(strokes).astype(np.float32)
        palette = np.vstack(colors)
        active = samples.any(axis=1)
        self.samples = np.vstack([samples[active], np.zeros((1, samples.shape[1]), np.float32)])
        self.palette = np.vstack([palette[active], np.zeros((1, 4))])
        cv2.setRNGSeed(20261207)
        self.index = cv2.flann.Index(self.samples, {"algorithm": 1, "trees": 4})
        # For the two references with the fewest glyph shapes, blend the sampled edge
        # colours with a least-squares fit to smooth the resulting contours.
        self.linear = (np.linalg.lstsq(samples, palette, rcond=.0001)[0]
                       if style in {"score", "loop"} else None)

    def apply(self, ink):
        features = _features(ink)
        vectors = features.reshape(-1, features.shape[-1]).astype(np.float32)
        idx, dist = self.index.knnSearch(vectors, 8, params={"checks": 64})
        idx, dist = np.asarray(idx, np.intp), np.asarray(dist)
        weights = 1 / (.0005 + dist)
        rgba = (self.palette[idx] * weights[:, :, None]).sum(axis=1) / weights.sum(axis=1, keepdims=True)
        if self.linear is not None:
            rgba = .7 * rgba + .3 * np.clip(vectors @ self.linear, 0, 1)
        rgba[~vectors.any(axis=1)] = 0
        alpha = rgba[:, 3:4]
        rgba[:, :3] /= np.maximum(alpha, 1/255)
        rgba[alpha[:, 0] < 1 / 255] = 0
        pixels = np.rint(255 * rgba.reshape(ink.height, ink.width, 4)).clip(0, 255)
        return Image.fromarray(pixels.astype(np.uint8))


def family(key):
    if key.startswith("fever"):
        return "fever"
    if key == "looptext":
        return "loop"
    if key == "score":
        return "score"
    return "spec"


def halo_models(read):
    examples = {"spec": ["spec_1", "spec_2", "spec_6", "loadingtime"], "score": ["score"],
                "fever": ["feverlow", "feverhigh"], "loop": ["looptext"]}
    return {style: Halo([read(language, key) for language in ("en", "fr") for key in keys], style)
            for style, keys in examples.items()}


def label_mask(key, text=None, language="es", canvas=None):
    if key == "looptext":
        from loop_label import loop_mask
        return loop_mask(text, language, canvas)
    if text is None:
        text = artwork_text(key)
    if family(key) == "fever":
        from event_labels import fever_mask
        return fever_mask(key, text, language, canvas)
    from uppercase_labels import uppercase_mask
    return uppercase_mask(key, text, language, canvas)


def generate(read, output):
    output.mkdir(parents=True, exist_ok=True)
    models = halo_models(read)
    for key in [*LABELS, "looptext"]:
        ink = label_mask(key)
        models[family(key)].apply(ink).save(output / f"{key}.png", optimize=True)
    read("fr", "comma").save(output / "comma.png", optimize=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("copy", type=Path)
    parser.add_argument("--output", type=independent_path, default=ASSETS / "game/scoreboard")
    args = parser.parse_args()
    generate(ReferenceTextures(args.copy), args.output)
