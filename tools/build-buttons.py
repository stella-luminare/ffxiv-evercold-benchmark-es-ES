"""Rebuild twelve localised controls from the official .g.resources artwork.

Usage: python tools/build-buttons.py ASSET_DIRECTORY [--output OUTPUT_DIRECTORY]
Asset preparation requires Pillow, NumPy, uharfbuzz, freetype-py and the reference fonts.
"""
import argparse

import numpy as np
from PIL import Image, ImageFilter

from paths import ASSETS, artwork_text, independent_path
from typography import Style, compose_line


LANGS = ("en", "fr", "de", "ja", "chs", "ko")
# The texts are in assets/data/artwork.tsv.
BUTTONS = ("btcharactercreation", "btconfig", "btlicense", "btrule", "btsave", "btstart", "btshop",
           "btpromo", "btfreetrial")
def load(assets, lang, name):
    with Image.open(assets / lang / (name + ".png")) as image:
        return np.array(image.convert("RGBA"))


def backgrounds(assets, stem):
    """Recover clean pixels for both button states from the six official languages."""
    original = load(assets, "en", stem)
    h, w = original.shape[0] // 2, original.shape[1]
    candidates = [load(assets, lang, stem) for lang in LANGS]
    if stem in {"btconfig", "btlicense", "btrule", "btsave"}:
        # All four buttons share an interior gradient. Each has its own border.
        candidates.extend(load(assets, lang, name) for lang in LANGS
                          for name in ("btconfig", "btlicense", "btrule", "btsave") if name != stem)
    candidates = [v for v in candidates if v.shape == original.shape]
    result = original.copy()
    for frame in range(2):
        state = np.array([a[frame*h:(frame+1)*h] for a in candidates])
        official = original[frame*h:(frame+1)*h]
        # The highlights and corners lie outside the lettering on all three button sizes.
        if h == 36:
            x0, x1, y0, y1 = 10, w-10, 4, 32
        else:
            x0, x1, y0, y1 = 4, w-4, 4, 49
        # The first and last interior rows contain no lettering, even on the free trial button.
        top, bottom = 3, h-3
        a = state[0,top,:,:3].astype(float)
        b = state[0,bottom,:,:3].astype(float)
        slope = (np.arange(h)[:,None,None]-top)/(bottom-top)
        expected = a + slope*(b-a)
        # The gradient behind the illustrations matches the plain blue button.
        if stem in {"btpromo", "btshop"}:
            plain = load(assets, "en", "btfreetrial")[frame*h:(frame+1)*h,:,:3]
            expected = plain[top].astype(float) + slope*(plain[bottom].astype(float)-plain[top])
        base = np.rint(expected).clip(0,255).astype(np.uint8)
        clean = result[frame*h:(frame+1)*h]
        for y in range(y0,y1):
            for x in range(x0,x1):
                samples = state[:,y,x,:3]
                dist = np.linalg.norm(samples-expected[y,x],axis=1)
                nearest = np.argmin(dist)
                best = samples[nearest] if dist[nearest] < 4 else base[y,x]
                if stem in {"btpromo", "btshop"} and x < 47:
                    # Two language variants often expose the same point on the emblem.
                    # Its blue ink falls within a narrow colour range around the panel background.
                    colors, counts = np.unique(samples, axis=0, return_counts=True)
                    allowed = np.flatnonzero(np.linalg.norm(colors-expected[y,x],axis=1) < 31)
                    if len(allowed):
                        matches = allowed[counts[allowed] == counts[allowed].max()]
                        best = colors[matches[np.argmin(np.linalg.norm(colors[matches]-expected[y,x],axis=1))]]
                    elif dist[nearest] < 34:
                        best = samples[nearest]
                elif stem == "btsave" and (x < 19 or x >= w-19):
                    best = official[y,x,:3]
                elif dist[nearest] < 4 and np.count_nonzero(np.all(samples == official[y,x,:3],axis=1)) >= 3:
                    if np.linalg.norm(official[y,x,:3]-expected[y,x]) < 4:
                        best = official[y,x,:3]
                clean[y,x,:3] = best
    return original, result


def ink(official, background):
    # Estimate white glyph coverage independently of the underlying gradient.
    rgb = official[:,:,:3].astype(float)/255
    bg = background[:,:,:3].astype(float)/255
    bc = bg-bg.mean(axis=2,keepdims=True)
    rc = rgb-rgb.mean(axis=2,keepdims=True)
    transmission = np.sum(bc*rc,axis=2)/np.maximum(.001,np.sum(bc*bc,axis=2))
    white = rgb.mean(axis=2)-bg.mean(axis=2)*transmission
    white[np.all(official==background,axis=2) | (official[:,:,3]==0)]=0
    return np.clip(white,0,1)


def shadow_profile(mask, radius, stroke, dx, dy):
    img=Image.fromarray(np.uint8(np.clip(mask*255,0,255)))
    if stroke:
        img=img.filter(ImageFilter.MaxFilter(2*stroke+1))
    img=img.filter(ImageFilter.GaussianBlur(radius))
    a=np.asarray(img).astype(float)/255
    return np.roll(a,(dy,dx),axis=(0,1))


def calibrate(official, bg):
    """Infer shadow colour, spread and offset from the matching original button state."""
    i=ink(official,bg)
    limit=np.max(i)
    f=np.clip(i/limit,0,1)
    orig=official[:,:,:3].astype(float)/255
    base=bg[:,:,:3].astype(float)/255
    # Sample the solid ink colour at the highest-coverage pixel centres for each family and state.
    centers=i>limit*.996
    face=np.median(orig[centers],axis=0)
    plain=base*(1-f[:,:,None])+face*f[:,:,None]
    loss_mask=(np.abs(orig-base).max(2)>3/255)
    best=(np.inf,None)
    for blur in (.55,.9,1.3,1.7):
        for stroke in (0,1):
            for dx,dy in ((0,0),(0,1),(1,1)):
                sh=shadow_profile(f,blur,stroke,dx,dy)*(1-f)
                s=sh[loss_mask]
                base_pixels=base[loss_mask]
                diff=(orig-plain)[loss_mask]
                for opacity in (.45,.65,.82,1.0):
                    weight=s[:,None]*opacity
                    color=np.clip(np.sum(weight*(diff+base_pixels*weight),axis=0)/
                                  max(.0001,np.sum(weight**2)),0,1)
                    loss=np.sum((diff-weight*(color-base_pixels))**2)
                    if loss<best[0]:
                        best=(loss,(blur,stroke,dx,dy,opacity,color,face))
    if best[1] is None:
        raise ValueError("Could not calibrate the button shadow")
    return best[1]


def draw(official, bg, mask):
    blur,stroke,dx,dy,opacity,color,face=calibrate(official,bg)
    f=np.array(mask,dtype=float)/255
    s=shadow_profile(f,blur,stroke,dx,dy)*opacity
    base=bg[:,:,:3].astype(float)/255
    rgb=base*(1-s[:,:,None])+color*s[:,:,None]
    rgb=rgb*(1-f[:,:,None])+face*f[:,:,None]
    image=bg.copy()
    image[:,:,:3]=np.uint8(np.rint(rgb*255).clip(0,255))
    # Keep the original RGBA bytes outside the old and new lettering.
    # A four-pixel margin covers the soft shadow, including the blue shadow on banners.
    text=(ink(official,bg)>.075) | (f>.01)
    area=np.asarray(Image.fromarray(text.astype(np.uint8)*255).filter(ImageFilter.MaxFilter(9)))>0
    image[~area]=official[~area]
    if not np.array_equal(image[:,:,3],official[:,:,3]):
        raise ValueError("The control silhouette has changed")
    return image


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("assets", type=independent_path)
    parser.add_argument("--output", type=independent_path, default=ASSETS / "launcher")
    args = parser.parse_args()
    args.output.mkdir(exist_ok=True,parents=True)
    generate(args.assets,args.output)


def button_mask(name, text, canvas, language="es"):
    width, _ = canvas
    lines = text.splitlines()
    center = width / 2
    if name == "btfreetrial":
        styles = [
            (Style("SourceSansPro-Regular.otf", 29.31, .946, -.14), 27.5, center - .75),
            (Style("SourceSansPro-Regular.otf", 19, .882), 44.5, center),
        ]
    elif name == "btpromo":
        promo = Style("NotoSansSCMedium.ttf", 17, .906, -.025)
        styles = [(promo, 23.5, center - .5), (promo, 41.5, center - .5)]
    elif name == "btshop":
        styles = [(Style("NotoSansSCMedium.ttf", 17, .906, -.025), 32.25, center - .5)]
    else:
        styles = [(Style("NotoSansTC-Bold.otf", 16), 24, center - .5 if width == 200 else center)]
    if len(lines) != len(styles):
        raise ValueError(f"{name} needs {len(styles)} line(s) in artwork.tsv, separated by \\n")
    ink = Image.new("L", canvas)
    for line, (style, baseline, axis) in zip(lines, styles):
        layer = compose_line(line, style, canvas, baseline, center=axis, language=language)
        # Each line occupies its own vertical band.
        ink.paste(255, mask=layer)
    return ink


# The double chevron on the Share label is part of the artwork. The language and
# loop labels contain only text on a transparent background.
LABELS = {
    # Style, origin, baseline and coverage curve measured from the reference PNGs.
    "lblanguage": (Style("NotoSansSCMedium.ttf", 12.35, .956, .1125, samples=1), 1, 12.15, 1.15, .959),
    "lbloop": (Style("NotoSansSCMedium.ttf", 12, 1.019, -.3625), 1.25, 11.75, .85, 1.027),
    "lbshare": (Style("calibrib.ttf", 13.2075, 1.0947), 20.77, 16, 1.25, .901),
}


def generate(assets, output):
    for name in BUTTONS:
        original, background = backgrounds(assets, name)
        height, width = original.shape[0] // 2, original.shape[1]
        ink = button_mask(name, artwork_text(name), (width, height))
        states = []
        for i in range(2):
            rows = slice(i * height, (i + 1) * height)
            states.append(draw(original[rows], background[rows], ink))
        Image.fromarray(np.vstack(states)).save(output / (name + ".png"))

    for name, (style, start, baseline, gamma, gain) in LABELS.items():
        text = artwork_text(name)
        original = load(assets, "en", name)
        count = 2 if name == "lbshare" else 1
        text_start = 20 if name == "lbshare" else 0
        height, width = original.shape[0] // count, original.shape[1]
        mask = compose_line(text, style, (width, height), baseline, left=start)
        coverage = np.minimum(1, gain * (np.asarray(mask) / 255) ** gamma)
        ink = np.rint(255 * coverage).astype(np.uint8)
        output_image = np.zeros_like(original)
        for i in range(count):
            rows = slice(i * height, (i + 1) * height)
            state = output_image[rows]
            state[:, :text_start] = original[rows, :text_start]
            reference = original[rows, text_start:]
            alpha = reference[:, :, 3]
            peak = int(alpha.max())
            color = np.median(reference[:, :, :3][alpha == peak], axis=0)
            opacity = ((ink[:, text_start:].astype(np.uint16) * peak + 127) // 255).astype(np.uint8)
            area = state[:, text_start:]
            area[:, :, :3][opacity != 0] = color
            area[:, :, 3] = opacity
        Image.fromarray(output_image).save(output / (name + ".png"))


if __name__ == "__main__":
    main()
