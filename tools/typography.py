"""Shape full lines with OpenType metrics and rasterise them to a grayscale mask."""
from dataclasses import dataclass
from functools import lru_cache
import os
from pathlib import Path

import freetype
from freetype.ft_enums import FT_LOAD_FLAGS as LOAD_FLAGS
import numpy as np
from PIL import Image
import uharfbuzz as hb

from paths import ASSETS


class Overflow(ValueError):
    """The inscription does not fit its canvas."""


@dataclass(frozen=True)
class Style:
    font: str
    px: float
    scale_x: float = 1.0
    tracking: float = 0.0
    index: int = 0
    samples: int = 4
    hinting: bool = True


@lru_cache(maxsize=None)
def load_font(name, index):
    paths = [ASSETS / "fonts" / name,
             Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts" / name]
    if "EVERCOLD_FONTS" in os.environ:
        paths.insert(0, Path(os.environ["EVERCOLD_FONTS"]) / name)
    for path in paths:
        if path.is_file():
            return hb.Face(path.read_bytes(), index), freetype.Face(str(path), index=index)
    raise FileNotFoundError(f"Missing {name}. Set EVERCOLD_FONTS to the directory that contains it.")


def compose_line(text, style, canvas, baseline, *, left=None, center=None, language="es"):
    """Return the alpha channel. Coordinates, baseline and tracking are in output pixels."""
    width, height = canvas
    scale = style.samples
    unit = 64 * scale  # FreeType uses 26.6 fixed-point coordinates for the baseline.
    hb_face, ft_face = load_font(style.font, style.index)
    size = round(style.px * unit)
    font = hb.Font(hb_face)
    hb.ot_font_set_funcs(font)
    font.scale = (size, size)
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    buf.language = language
    hb.shape(font, buf, {"kern": True})
    glyphs = buf.glyph_infos
    positions = buf.glyph_positions
    if not glyphs or any(g.codepoint == 0 for g in glyphs):
        missing = sorted({c for c in text if c != " " and ft_face.get_char_index(ord(c)) == 0})
        raise ValueError(f"{style.font} has no {' '.join(missing)} for the inscription {text!r}")

    advances = [p.x_advance * style.scale_x for p in positions]
    for i in range(len(glyphs) - 1):
        if glyphs[i].cluster != glyphs[i + 1].cluster:
            advances[i] += style.tracking * unit
    if left is None:
        axis = width / 2 if center is None else center
        x = axis * unit - sum(advances) / 2
    else:
        x = left * unit
    y = baseline * unit
    ft_face.set_char_size(size)
    matrix = freetype.Matrix(round(style.scale_x * 65536), 0, 0, 65536)
    flags = LOAD_FLAGS["FT_LOAD_NO_BITMAP"] | LOAD_FLAGS["FT_LOAD_RENDER"]
    if not style.hinting:
        flags |= LOAD_FLAGS["FT_LOAD_NO_HINTING"]
    ink = np.zeros((height * scale, width * scale), dtype=np.uint8)
    for info, pos, advance in zip(glyphs, positions, advances):
        ix, subx = divmod(round(x + pos.x_offset * style.scale_x), 64)
        iy, suby = divmod(round(y - pos.y_offset), 64)
        ft_face.set_transform(matrix, freetype.Vector(subx, -suby))
        ft_face.load_glyph(info.codepoint, flags)
        glyph = ft_face.glyph
        bitmap_info = glyph.bitmap
        if bitmap_info.width and bitmap_info.rows:
            x0 = ix + glyph.bitmap_left
            y0 = iy - glyph.bitmap_top
            x1, y1 = x0 + bitmap_info.width, y0 + bitmap_info.rows
            if x0 < 0 or y0 < 0 or x1 > ink.shape[1] or y1 > ink.shape[0]:
                raise Overflow(f"{text!r} does not fit its {width} x {height} px image; shorten it in artwork.tsv.")
            bitmap = (np.asarray(bitmap_info.buffer, dtype=np.uint8)
                      .reshape(bitmap_info.rows, bitmap_info.pitch)[:, :bitmap_info.width])
            region = ink[y0:y1, x0:x1]
            region[:] = region + ((255 - region).astype(np.uint16) * bitmap + 127) // 255
        x += advance
        y -= pos.y_advance
    image = Image.fromarray(ink)
    return image if scale == 1 else image.resize(canvas, Image.Resampling.LANCZOS)
