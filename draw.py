#!/usr/bin/env python3
"""Render the Your Melody section for Melody in Frame.

Draws a 1024x1024 PNG of the SYMPHONY Prelude "Your Melody" section:
the entrant's eight-note melody on a treble staff, with the Melody No.
(Prelude Pass number) shown large and legible.

Deterministic: no randomness, no clock, fixed fonts, fixed data from
melody.json. Two runs produce byte-identical entry.png (verified by sha256).

Supersamples at 4x and downsamples with LANCZOS so staff lines, note
heads and text stay crisp at 1024x1024. Uses Pillow and the DejaVu /
Noto Music fonts installed on this machine (build time only).
"""
import hashlib
import json
import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
S = 4                      # supersample factor
W = 1024                   # output size (square)
LIMIT = 1048576            # 1 MiB gate cap

SERIF_B = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
SANS_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
MUSIC = "/usr/share/fonts/truetype/noto/NotoMusic-Regular.ttf"

INK = (11, 14, 28)         # deep navy background top
INK2 = (18, 22, 43)        # deep navy background bottom
GOLD = (201, 162, 39)      # brass gold accent
GOLD_LT = (216, 180, 90)   # light gold for the big number
PAPER = (247, 242, 227)    # warm sheet-music paper
PAPER_INK = (26, 26, 34)   # ink on paper
PAPER_MUT = (138, 127, 99) # muted text on paper
WHITE = (245, 242, 233)
MUTED = (168, 174, 199)    # muted text on navy
CARD = (23, 27, 49)        # dark card fill

# Treble staff: bottom line E4 = 612, one diatonic step = 9 px.
PITCH_Y = {
    "E4": 612, "F4": 603, "G4": 594, "A4": 585, "B4": 576,
    "C5": 567, "D5": 558, "E5": 549, "F5": 540, "G5": 531,
}
STAFF_TOP = 540            # F5 line
STAFF_BOT = 612            # E4 line
STAFF_X0, STAFF_X1 = 110, 914
CLEF_DY = 0                # tweak if the G-clef sits off the G line


def s(v):
    return int(round(v * S))


_font_cache = {}


def font(path, size):
    key = (path, size)
    if key not in _font_cache:
        _font_cache[key] = ImageFont.truetype(path, s(size))
    return _font_cache[key]


def text_w(draw, text, fnt):
    return draw.textlength(text, font=fnt) / S


def draw_tracked(draw, x, y, text, fnt, fill, tracking=0, anchor="la"):
    """Draw text with letter tracking (1024-space coords)."""
    widths = [draw.textlength(ch, font=fnt) / S for ch in text]
    total = sum(widths) + tracking * (len(text) - 1)
    if anchor[0] == "l":
        x0 = x
    elif anchor[0] == "m":
        x0 = x - total / 2
    else:
        x0 = x - total
    cx = x0
    for ch, w in zip(text, widths):
        draw.text((s(cx), s(y)), ch, font=fnt, fill=fill, anchor="la")
        cx += w + tracking
    return total


def draw_centered(draw, x, y, text, fnt, fill, tracking=0):
    return draw_tracked(draw, x, y, text, fnt, fill, tracking, anchor="ma")


def note_head(paper_layer, cx, cy, filled):
    """One note head on its own layer, rotated -18 degrees."""
    w, h = s(24), s(17)
    layer = Image.new("RGBA", (w * 2, h * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    box = [w - w // 2, h - h // 2, w + w // 2, h + h // 2]
    if filled:
        d.ellipse(box, fill=PAPER_INK + (255,))
    else:
        d.ellipse(box, fill=PAPER + (255,), outline=PAPER_INK + (255,),
                  width=s(3))
    layer = layer.rotate(-18, resample=Image.BICUBIC, center=(w, h))
    paper_layer.alpha_composite(layer, (s(cx) - w, s(cy) - h))


def main():
    with open(os.path.join(HERE, "melody.json")) as fh:
        data = json.load(fh)
    notes = data["notes"]
    melody_no = data["melody_no"]

    img = Image.new("RGBA", (s(W), s(W)), INK + (255,))
    draw = ImageDraw.Draw(img, "RGBA")

    # --- background: vertical gradient + soft gold glow behind the card ---
    top = INK
    bot = INK2
    for yy in range(0, W, 2):
        t = yy / (W - 1)
        col = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
        draw.rectangle([0, s(yy), s(W), s(yy + 2)], fill=col + (255,))
    glow = Image.new("RGBA", (s(W), s(W)), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([s(60), s(330), s(964), s(880)],
               fill=GOLD + (26,))
    glow = glow.filter(ImageFilter.GaussianBlur(s(90)))
    img.alpha_composite(glow)
    draw = ImageDraw.Draw(img, "RGBA")

    # --- outer frame ---
    draw.rounded_rectangle([s(20), s(20), s(W - 20), s(W - 20)],
                           radius=s(28), outline=GOLD + (255,), width=s(2))

    # --- header ---
    draw_tracked(draw, 64, 62, "SYMPHONY", font(SERIF_B, 46), WHITE,
                 tracking=7)
    sym_w = text_w(draw, "SYMPHONY", font(SERIF_B, 46)) + 7 * 7
    draw.text((s(64 + sym_w + 10), s(72)), "$OPUS",
              font=font(SANS_B, 24), fill=GOLD_LT + (255,), anchor="la")
    draw_tracked(draw, 960, 76, "PRELUDE · SEASON 1", font(SANS_B, 20),
                 GOLD_LT + (255,), tracking=3, anchor="ra")
    draw.line([s(64), s(136), s(960), s(136)], fill=GOLD + (140,), width=s(2))

    # --- section title ---
    draw.text((s(64), s(164)), "Your Melody", font=font(SERIF_B, 64),
              fill=WHITE + (255,), anchor="la")
    draw.text((s(64), s(246)),
              "Your personal eight-note melody · Rhapsody No. 1",
              font=font(SANS, 22), fill=MUTED + (255,), anchor="la")

    # --- Melody No. band ---
    draw.rounded_rectangle([s(64), s(292), s(960), s(372)], radius=s(16),
                           fill=CARD + (255,), outline=GOLD + (255,),
                           width=s(2))
    label = "MELODY No."
    draw_tracked(draw, 92, 332, label, font(SANS_B, 24), GOLD_LT + (255,),
                 tracking=3, anchor="lm")
    label_w = text_w(draw, label, font(SANS_B, 24)) + 3 * (len(label) - 1)
    draw.text((s(92 + label_w + 26), s(332)), melody_no,
              font=font(SERIF_B, 64), fill=GOLD_LT + (255,), anchor="lm")
    draw_tracked(draw, 932, 332, "PRELUDE PASS · SOULBOUND",
                 font(SANS_B, 20), MUTED + (255,), tracking=2, anchor="rm")

    # --- staff card (sheet music paper) ---
    draw.rounded_rectangle([s(70), s(402), s(966), s(812)], radius=s(18),
                           fill=(0, 0, 0, 90))
    draw.rounded_rectangle([s(64), s(396), s(960), s(806)], radius=s(18),
                           fill=PAPER + (255,))
    draw_centered(draw, 512, 420, "TREBLE · 4/4 · C MAJOR",
                  font(SANS_B, 18), PAPER_MUT + (255,), tracking=3)

    # staff lines
    for i in range(5):
        y = STAFF_TOP + i * 18
        draw.line([s(STAFF_X0), s(y), s(STAFF_X1), s(y)],
                  fill=PAPER_INK + (255,), width=s(2))

    # G-clef (Noto Music), centred on the G line (2nd line, y=594)
    clef = font(MUSIC, 72)
    draw.text((s(118), s(594 + CLEF_DY)), "\U0001d11e", font=clef,
              fill=PAPER_INK + (255,), anchor="lm")

    # time signature 4/4
    draw.text((s(196), s(558)), "4", font=font(SERIF_B, 36),
              fill=PAPER_INK + (255,), anchor="mm")
    draw.text((s(196), s(594)), "4", font=font(SERIF_B, 36),
              fill=PAPER_INK + (255,), anchor="mm")

    # notes
    x0, dx = 232, 92
    for i, note in enumerate(notes):
        x = x0 + i * dx
        y = PITCH_Y[note["name"]]
        filled = note["duration"] == "quarter"
        note_head(img, x, y, filled)
        # stem: below middle line (B4) -> up; on/above -> down
        if y > 576:
            draw.rectangle([s(x + 9), s(y - 54), s(x + 12), s(y)],
                           fill=PAPER_INK + (255,))
        else:
            draw.rectangle([s(x - 12), s(y), s(x - 9), s(y + 54)],
                           fill=PAPER_INK + (255,))
        # note name under the note
        draw.text((s(x), s(652)), note["name"], font=font(SANS_B, 26),
                  fill=PAPER_INK + (255,), anchor="ma")

    # bar line after note 4, final double bar at the right
    bar_x = x0 + 3 * dx + dx // 2
    draw.line([s(bar_x), s(STAFF_TOP), s(bar_x), s(STAFF_BOT)],
              fill=PAPER_INK + (255,), width=s(2))
    draw.line([s(896), s(STAFF_TOP), s(896), s(STAFF_BOT)],
              fill=PAPER_INK + (255,), width=s(2))
    draw.line([s(904), s(STAFF_TOP), s(904), s(STAFF_BOT)],
              fill=PAPER_INK + (255,), width=s(6))

    # note sequence, spelled out again for at-a-glance reading
    draw_centered(draw, 512, 720, data["sequence"], font(SANS, 22),
                  (58, 53, 42, 255), tracking=1)
    draw_centered(draw, 512, 762,
                  "Quarter notes · the last note held for two beats",
                  font(SANS, 18), PAPER_MUT + (255,), tracking=1)

    # --- annotation + footer on the navy field ---
    anno = "Eight notes · one seat in the orchestra"
    anno_w = text_w(draw, anno, font(SERIF_B, 24)) + 1 * (len(anno) - 1)
    draw_centered(draw, 512, 838, anno,
                  font(SERIF_B, 24), GOLD_LT + (255,), tracking=1)
    draw.text((s(512 - anno_w / 2 - 36), s(838)), "♪", font=font(SANS, 22),
              fill=GOLD + (255,), anchor="ma")
    draw.text((s(512 + anno_w / 2 + 36), s(838)), "♪", font=font(SANS, 22),
              fill=GOLD + (255,), anchor="ma")
    draw_centered(draw, 512, 890,
                  "SYMPHONY ($OPUS) · RHAPSODY No. 1 · SEASON 1 · PRELUDE",
                  font(SANS, 16), (126, 134, 163, 255), tracking=2)

    out = img.resize((W, W), Image.LANCZOS).convert("RGB")
    path = os.path.join(HERE, "entry.png")
    out.save(path, format="PNG", optimize=True)
    blob = open(path, "rb").read()
    assert blob[:8] == b"\x89PNG\r\n\x1a\n", "not a PNG"
    assert len(blob) <= LIMIT, "over 1 MiB: %d" % len(blob)
    print("entry.png: %d bytes sha256=%s" % (
        len(blob), hashlib.sha256(blob).hexdigest()))


if __name__ == "__main__":
    main()
