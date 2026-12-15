"""Draw the physical NES buttons on a copy of a preview or replay frame."""

from functools import lru_cache

from PIL import Image, ImageDraw

BUTTON_BITS = {"A": 1, "B": 2, "select": 4, "start": 8,
               "up": 16, "down": 32, "left": 64, "right": 128, "NOOP": 0}


@lru_cache(maxsize=256)
def panel(buttons):
    overlay = Image.new("RGBA", (106, 33))
    draw = ImageDraw.Draw(overlay)
    draw.rounded_rectangle((0, 0, 105, 32), radius=5, fill=(12, 17, 29, 224))
    for button, text, x, y, width in (
        ("up", "U", 16, 2, 11), ("left", "L", 4, 12, 11),
        ("right", "R", 28, 12, 11), ("down", "D", 16, 20, 11),
        ("select", "SEL", 43, 11, 19), ("start", "ST", 64, 11, 14),
        ("B", "B", 80, 11, 10), ("A", "A", 92, 11, 10),
    ):
        pressed = buttons & BUTTON_BITS[button]
        draw.rounded_rectangle((x, y, x + width, y + 10), radius=2,
                               fill="#ffdc78" if pressed else "#343d51")
        draw.text((x + width / 2, y + 6), text, anchor="mm", font_size=7,
                  fill="#19150d" if pressed else "#e5edff")
    return overlay


def controller_frame(rgb, buttons):
    frame = Image.fromarray(rgb)
    overlay = panel(buttons)
    frame.paste(overlay, (frame.width - overlay.width - 4, frame.height - overlay.height - 4), overlay)
    return frame
