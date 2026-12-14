"""Compose the two special messages with glyph outlines and metrics from the benchmark."""
from typography import Style, compose_line


FONT = "event-notices.ttf"


def fever_mask(key, text, language="es", canvas=None):
    canvas = (280, 32) if canvas is None else canvas
    origin = 4.5
    if language == "fr":
        # The French messages use a smaller font in the same texture area.
        high = key == "feverhigh"
        height = .872 if high else .876
        width = .7805 if high else .7854
        tracking = -1.1 if high else -.2
        origin = 4.35
        style = Style(FONT, 32 * height, width / height, tracking, hinting=False)
    else:
        adjustment = -1 if language == "en" and key == "feverhigh" else 0
        if adjustment:
            origin = 3.75
        style = Style(FONT, 32, scale_x=1.002 if adjustment else 1, tracking=adjustment, hinting=False)
    return compose_line(text, style, canvas, 23, left=origin, language=language)
