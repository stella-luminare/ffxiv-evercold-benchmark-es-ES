"""Build the wizard artwork: the window icon and the header banner.

Usage: python tools/build-branding.py COPY
COPY may be a clean or patched benchmark copy; the banner combines its launcher's main image and logo.
buymeacoffee.png is not generated here: it is the official Buy Me a Coffee logo rendered 80 pixels high.
"""
import argparse
import io
import math

from PIL import Image, ImageDraw, ImageFilter

from launcher_resources import launcher_artwork, stock_launcher
from paths import ASSETS, independent_path

OUTPUT = ASSETS / "branding"
MAIN_IMAGE = "resources/asset/common/mainimage.png"
# The English, French and German launchers share this logo.
LOGO = "resources/asset/en/logo.png"
LOGO_POSITION = (-10, 95)
CANVAS = 1024
ICON_SIZES = (16, 20, 24, 32, 40, 48, 64, 96, 128, 256)

# Sampled from the launcher's own FINAL FANTASY XIV icon (resources/asset/common/appicon.png).
METEOR_RED_DARK = (150, 46, 46)
BADGE_BLUE = (66, 133, 187)
BADGE_BLUE_LIGHT = (103, 189, 255)
# Civil flag of Spain: red, yellow, red in 1:2:1 bands, 3:2 overall.
FLAG_RED = (170, 21, 27)
FLAG_YELLOW = (241, 191, 0)


def mask(size, draw):
    image = Image.new("L", (size, size), 0)
    draw(ImageDraw.Draw(image))
    return image


def grow(source, pixels):
    """Dilate a mask by roughly `pixels` in every direction."""
    return source.filter(ImageFilter.MaxFilter(pixels * 2 + 1))


def shrink(source, pixels):
    return source.filter(ImageFilter.MinFilter(pixels * 2 + 1))


def gradient(size, top, bottom):
    column = Image.new("RGB", (1, size))
    for y in range(size):
        t = y / (size - 1)
        column.putpixel((0, y), tuple(round(a + (b - a) * t) for a, b in zip(top, bottom)))
    return column.resize((size, size))


def layer(canvas, colour, shape):
    fill = colour if isinstance(colour, Image.Image) else Image.new("RGB", canvas.size, colour)
    canvas.paste(fill, (0, 0), shape)


def star_points(cx, cy, outer, inner):
    points = []
    for i in range(10):
        radius = outer if i % 2 == 0 else inner
        angle = math.radians(-90 + i * 36)
        points.append((cx + radius * math.cos(angle), cy + radius * math.sin(angle)))
    return points


def icon_master():
    """A red five-pointed star with a small blue upward arrow in the bottom-right corner."""
    canvas = Image.new("RGBA", (CANVAS, CANVAS), (0, 0, 0, 0))
    star = mask(CANVAS, lambda d: d.polygon(star_points(490, 530, 490, 198), fill=255))
    layer(canvas, METEOR_RED_DARK, star)
    layer(canvas, gradient(CANVAS, (236, 112, 112), (200, 70, 70)), shrink(star, 26))

    def arrow(d):
        d.polygon([(842, 640), (1000, 800), (684, 800)], fill=255)
        d.rectangle((790, 790, 894, 1004), fill=255)

    shape = mask(CANVAS, arrow)
    halo = grow(shape, 20)
    canvas.paste((255, 255, 255, 255), (0, 0), halo)
    layer(canvas, BADGE_BLUE, shape)
    layer(canvas, gradient(CANVAS, BADGE_BLUE_LIGHT, BADGE_BLUE), shrink(shape, 14))
    return canvas



def flag(width, height, scale=4):
    w, h = width * scale, height * scale
    image = Image.new("RGB", (w, h), FLAG_RED)
    ImageDraw.Draw(image).rectangle((0, h // 4, w, h - h // 4 - 1), fill=FLAG_YELLOW)
    return image.resize((width, height), Image.Resampling.LANCZOS)


def banner(copy):
    artwork = {name: data for name, data in launcher_artwork(stock_launcher(copy)) if name in (MAIN_IMAGE, LOGO)}
    for name in (MAIN_IMAGE, LOGO):
        if name not in artwork:
            raise ValueError(f"The launcher has no {name}.")
    image = Image.open(io.BytesIO(artwork[MAIN_IMAGE])).convert("RGBA")
    # The benchmark logo fills the pale sky on the left; it carries its own dark outline.
    image.alpha_composite(Image.open(io.BytesIO(artwork[LOGO])).convert("RGBA"), LOGO_POSITION)
    width, height, margin = 66, 44, 18
    # A soft shadow and a thin edge keep the flag readable on the pale sky.
    shadow = Image.new("RGBA", image.size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rectangle((margin + 1, margin + 2, margin + width + 1, margin + height + 2),
                                     fill=(0, 20, 50, 90))
    image.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(3)))
    ImageDraw.Draw(image).rectangle((margin - 1, margin - 1, margin + width, margin + height),
                                    outline=(0, 0, 0, 60))
    image.paste(flag(width, height), (margin, margin))
    return image.convert("RGB")


def main():
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("copy", type=independent_path)
    args = parser.parse_args()
    OUTPUT.mkdir(parents=True, exist_ok=True)

    icon = icon_master()
    frames = [icon.resize((size, size), Image.Resampling.LANCZOS) for size in ICON_SIZES]
    frames[-1].save(OUTPUT / "icon.ico", sizes=[(s, s) for s in ICON_SIZES], append_images=frames[:-1])
    frames[-1].save(OUTPUT / "icon.png", optimize=True)
    banner(args.copy).save(OUTPUT / "banner.png", optimize=True)
    print(f"Wrote icon.ico, icon.png and banner.png to {OUTPUT}.")


if __name__ == "__main__":
    main()
