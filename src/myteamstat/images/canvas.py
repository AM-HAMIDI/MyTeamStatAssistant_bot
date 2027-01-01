"""Drawing helpers shared by every image. Needs Pillow."""
from functools import lru_cache
from io import BytesIO

from PIL import Image, ImageDraw, ImageFont

from myteamstat.paths import PACKAGE

FONTS = PACKAGE / "assets" / "fonts"
WIDTH = 1080
MARGIN = 48
SMOOTH = 2  # drawn larger, then reduced, which gives round shapes clean edges


@lru_cache
def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONTS / f"DejaVuSans{'-Bold' if bold else ''}.ttf", size * SMOOTH)


class Canvas:
    def __init__(self, height: int, background: str) -> None:
        self.image = Image.new("RGB", (WIDTH * SMOOTH, height * SMOOTH), background)
        self.draw = ImageDraw.Draw(self.image)

    def box(self, x, y, width, height, color, radius=16) -> None:
        self.draw.rounded_rectangle(
            [x * SMOOTH, y * SMOOTH, (x + width) * SMOOTH - 1, (y + height) * SMOOTH - 1],
            radius * SMOOTH, fill=color)

    def text(self, x, y, text, size, color, bold=False, anchor="lm", width=None) -> None:
        """`y` is the middle of the line. Text longer than `width` ends with an ellipsis."""
        face = font(size, bold)
        if width is not None and face.getlength(text) > width * SMOOTH:
            while text and face.getlength(text + "…") > width * SMOOTH:
                text = text[:-1]
            text = text.rstrip() + "…"
        self.draw.text((x * SMOOTH, y * SMOOTH), text, font=face, fill=color, anchor=anchor)

    def line(self, points, color, width=3) -> None:
        self.draw.line([(x * SMOOTH, y * SMOOTH) for x, y in points], fill=color,
                       width=width * SMOOTH, joint="curve")

    def bar(self, x, y, width, height, share, color, track) -> None:
        self.box(x, y, width, height, track, height / 2)
        if share > 0:
            self.box(x, y, max(height, width * min(1, share)), height, color, height / 2)

    def icon(self, name, x, y, color, inside, radius=15) -> None:
        """A status symbol with its center at x, y. Shapes differ, not only colors."""
        area = [(x - radius) * SMOOTH, (y - radius) * SMOOTH,
                (x + radius) * SMOOTH, (y + radius) * SMOOTH]
        part = radius / 15
        if name == "running":
            self.draw.ellipse(area, outline=color, width=3 * SMOOTH)
            self.draw.polygon([((x - 4 * part) * SMOOTH, (y - 7 * part) * SMOOTH),
                               ((x - 4 * part) * SMOOTH, (y + 7 * part) * SMOOTH),
                               ((x + 8 * part) * SMOOTH, y * SMOOTH)], fill=color)
        elif name == "remaining":
            self.draw.ellipse(area, outline=color, width=3 * SMOOTH)
            self.line([(x, y - 8 * part), (x, y), (x + 6 * part, y + 4 * part)], color)
        else:
            self.draw.ellipse(area, fill=color)
            if name == "done":
                self.line([(x - 7 * part, y), (x - 2 * part, y + 5 * part),
                           (x + 7 * part, y - 5 * part)], inside)
            else:
                self.line([(x - 5 * part, y - 5 * part), (x + 5 * part, y + 5 * part)], inside)
                self.line([(x + 5 * part, y - 5 * part), (x - 5 * part, y + 5 * part)], inside)

    def png(self) -> bytes:
        size = (self.image.width // SMOOTH, self.image.height // SMOOTH)
        output = BytesIO()
        self.image.resize(size, Image.Resampling.LANCZOS).save(output, "PNG")
        return output.getvalue()
