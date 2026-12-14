"""Compose the loop-mode notice at its native texture size of 632 × 48 pixels."""
from PIL import Image, ImageChops

from paths import artwork_text
from typography import Overflow, Style, compose_line


SIZE = (632, 48)
# Metrics of Microsoft JhengHei Regular: size, width scale, tracking, left edge and first baseline.
# The English notice uses one line of large text, German reduces the size and French wraps onto
# two lines. A single Spanish line starts between the English and German sizes.
ONE_LINE = (18, 1.060, -.30, 19, 29)
SMALLEST = 14.124  # the German size
TWO_LINES = (14.821, 1.06577, -.141, 18.636, 20.042)  # the French layout
LINE_STEP = 16


def draw(lines, metrics, canvas, language):
    """Return the notice, or None if a line would leave less margin on the right than on the left."""
    px, scale, tracking, start, baseline = metrics
    style = Style("msjh.ttc", px, scale, tracking)
    output = Image.new("L", canvas)
    for i, line in enumerate(lines):
        try:
            strokes = compose_line(line, style, canvas, baseline + i * LINE_STEP, left=start, language=language)
        except Overflow:
            return None
        box = strokes.getbbox()
        if box and box[2] > canvas[0] - start:
            return None
        output = ImageChops.lighter(output, strokes)
    return output


def loop_mask(text=None, language="es", canvas=None):
    """Fit the notice: shrink one line down to the German size, then wrap onto two lines."""
    canvas = SIZE if canvas is None else canvas
    text = artwork_text("looptext") if text is None else text
    if "\n" in text:
        candidates = [(text.splitlines(), TWO_LINES)]
    else:
        px, *rest = ONE_LINE
        candidates = []
        while px >= SMALLEST:
            candidates.append(([text], (px, *rest)))
            px -= .25
        # Prefer the most balanced break between words.
        words = text.split()
        breaks = sorted(range(1, len(words)),
                        key=lambda i: abs(len(" ".join(words[:i])) - len(" ".join(words[i:]))))
        candidates += [([" ".join(words[:i]), " ".join(words[i:])], TWO_LINES) for i in breaks]
    for lines, metrics in candidates:
        image = draw(lines, metrics, canvas, language)
        if image is not None:
            return image
    raise ValueError(f"looptext: {text!r} does not fit in two lines; shorten it in artwork.tsv.")
