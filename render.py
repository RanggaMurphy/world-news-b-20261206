"""Render the Sunday 6 December 2026 world-news page as one 1024x1024 image.

Draws everything with Pillow: masthead, markets strip, region chips, UTC
timeline, numbers strip, three feature stories, a ten-item grid, a real
landmass map with red pins, numbered briefs and a red-framed DATE CHECK.

Run:  python3 render.py [--report] [--out entry.png]
The audit in --report mode checks every layout rule before the image is
written: story counts, tier sizes, pin placement, legend order, briefs
spacing and the footer box.
"""

import json, math, os, sys

from PIL import Image, ImageDraw
from PIL import ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "sources.json")

W = 1024
H = 1024

CREAM = (246, 239, 220)
PAPER = (250, 244, 228)
INK = (26, 24, 20)
BLACK = (12, 12, 12)
RED = (178, 34, 34)
DARK_RED = (139, 0, 0)
GREY = (110, 104, 90)
LIGHT_LINE = (205, 192, 165)
OCEAN = (214, 230, 236)
LAND = (216, 197, 143)
LAND_EDGE = (160, 140, 95)

SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SERIF_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
SANS_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

_font_cache = {}


def font(path, size):
    key = (path, size)
    if key not in _font_cache:
        _font_cache[key] = ImageFont.truetype(path, size)
    return _font_cache[key]


def wrap(draw, text, fnt, max_w):
    """Greedy word wrap; returns a list of lines that fit max_w."""
    words = text.split()
    lines = []
    cur = ""
    for word in words:
        trial = (cur + " " + word).strip()
        if draw.textlength(trial, font=fnt) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def text_h(draw, text, fnt):
    box = draw.textbbox((0, 0), text, font=fnt)
    return box[3] - box[1]


def draw_chip(draw, x, y, text, fnt, fg, bg, pad_x=7, pad_y=3):
    """Small rounded label; returns its width."""
    tw = draw.textlength(text, font=fnt)
    th = text_h(draw, text, fnt)
    w = int(tw + pad_x * 2)
    h = int(th + pad_y * 2)
    draw.rounded_rectangle([x, y, x + w, y + h], radius=4, fill=bg)
    draw.text((x + pad_x, y + pad_y - 1), text, font=fnt, fill=fg)
    return w, h


CERT_COLORS = {
    "CONFIRMED": ((255, 255, 255), (31, 122, 63)),
    "OFFICIAL": ((255, 255, 255), (27, 79, 114)),
    "REPORTED": ((26, 24, 20), (232, 184, 64)),
    "CLAIM": ((255, 255, 255), (148, 42, 42)),
}

# Short source shown in the picture beside each drawn story's certainty
# label, so the basis of CONFIRMED and OFFICIAL is visible on the page.
SRC_SHORT = {
    1: "Army", 2: "Xinhua · AP", 3: "CNN · AP", 4: "CENTCOM", 5: "AP · 234Radio",
    6: "Gaza office", 7: "LiveScore", 8: "AP", 9: "SPA",
    10: "Reuters", 11: "Nvidia", 12: "Wire Post", 13: "TBS",
}

COUNTRY_COLORS = {
    "United States": "#1B4F72", "China": "#922B21", "Pakistan": "#1E8449",
    "Iran": "#7D3C98", "Gambia": "#7E5109", "Palestine": "#117A65",
    "England": "#2E86C1", "Saudi Arabia": "#229954", "Nigeria": "#935116",
    "Ukraine": "#2471A3", "Spain": "#A93226", "Israel": "#6C3483",
    "United Kingdom": "#154360", "Greece": "#7D6608", "Lebanon": "#B7950B",
    "Cuba": "#C0392B", "Somalia": "#2C3E50", "Uzbekistan": "#1A5276",
    "Turkey": "#7B241C", "European Union": "#1F618D", "Germany": "#5D6D7E",
    "Australia": "#B9770E", "Italy": "#117864",
}

# Mini-flag stripe colours (top to bottom) per country, drawn as small boxes.
FLAG_STRIPES = {
    "United States": ["#B22234", "#FFFFFF", "#B22234"],
    "China": ["#DE2910", "#DE2910", "#DE2910"],
    "Pakistan": ["#01411C", "#FFFFFF", "#01411C"],
    "Iran": ["#239F40", "#FFFFFF", "#DA0001"],
    "Gambia": ["#CE1126", "#0C1C8C", "#3A7728"],
    "Palestine": ["#000000", "#FFFFFF", "#007A3D"],
    "England": ["#FFFFFF", "#CE1124", "#FFFFFF"],
    "Saudi Arabia": ["#006C35", "#006C35", "#006C35"],
    "Nigeria": ["#008751", "#FFFFFF", "#008751"],
    "Ukraine": ["#005BBB", "#FFD500", "#FFD500"],
    "Spain": ["#AA151B", "#F1BF00", "#AA151B"],
    "Israel": ["#FFFFFF", "#0038B8", "#FFFFFF"],
    "United Kingdom": ["#012169", "#FFFFFF", "#C8102E"],
    "Greece": ["#0D5EAF", "#FFFFFF", "#0D5EAF"],
    "Lebanon": ["#ED1C24", "#FFFFFF", "#ED1C24"],
    "Cuba": ["#002A8F", "#FFFFFF", "#CF142B"],
    "Somalia": ["#4189DD", "#4189DD", "#4189DD"],
    "Uzbekistan": ["#1EB53A", "#FFFFFF", "#CE1126"],
    "Turkey": ["#E30A17", "#E30A17", "#E30A17"],
    "European Union": ["#003399", "#003399", "#003399"],
    "Germany": ["#000000", "#DD0000", "#FFCE00"],
    "Australia": ["#00247D", "#00247D", "#00247D"],
    "Italy": ["#009246", "#FFFFFF", "#CE2B37"],
}

REGION_COLORS = {
    "North America": "#1B4F72", "Europe": "#6C3483", "Middle East": "#935116",
    "Asia-Pacific": "#922B21", "Africa": "#7E5109", "Latin America": "#117864",
    "Sport": "#2E86C1",
}

NUM_COLORS = ["#B03A2E", "#1B4F72", "#1E8449", "#7D3C98", "#935116", "#2471A3"]


def hex_rgb(h):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def draw_flag(draw, x, y, country, w=17, h=12):
    stripes = FLAG_STRIPES.get(country, ["#888888", "#CCCCCC"])
    n = len(stripes)
    for i, col in enumerate(stripes):
        y0 = y + int(i * h / n)
        y1 = y + int((i + 1) * h / n)
        draw.rectangle([x, y0, x + w, y1], fill=hex_rgb(col))
    draw.rectangle([x, y, x + w, y + h], outline=(90, 80, 60), width=1)


# ---------------------------------------------------------------------------
# Landmass dataset: coarse continent outlines as (lon, lat) polygons.
# Equirectangular; drawn filled so the map reads as a real world map.
# ---------------------------------------------------------------------------
LANDMASS = [
    # North America
    [(-168, 66), (-165, 60), (-158, 58), (-152, 60), (-145, 60), (-140, 59.5),
     (-135, 58), (-130, 54), (-125, 49), (-124, 42), (-120, 34), (-114, 29),
     (-110, 24), (-105, 20), (-97, 16), (-94, 17), (-90, 14), (-86, 12),
     (-83, 9), (-80, 8), (-79, 9), (-81, 13), (-84, 16), (-87, 21),
     (-90, 21), (-91, 19), (-94, 19), (-97, 26), (-97, 30), (-93, 30),
     (-89, 30), (-84, 30), (-81, 26), (-80, 32), (-76, 35), (-74, 39),
     (-70, 42), (-67, 45), (-65, 44), (-60, 47), (-55, 47), (-60, 50),
     (-64, 50), (-65, 55), (-68, 58), (-72, 62), (-78, 62), (-85, 66),
     (-90, 66), (-95, 69), (-110, 68), (-125, 70), (-140, 70), (-155, 71),
     (-165, 68), (-168, 66)],
    # Greenland
    [(-45, 60), (-40, 64), (-32, 68), (-22, 70), (-20, 74), (-25, 78),
     (-35, 80), (-55, 80), (-58, 76), (-55, 70), (-52, 64), (-45, 60)],
    # South America
    [(-80, 8), (-77, 4), (-80, -3), (-81, -6), (-77, -12), (-72, -18),
     (-70, -23), (-70, -30), (-73, -37), (-73, -44), (-70, -52), (-68, -55),
     (-65, -55), (-68, -50), (-65, -45), (-62, -40), (-58, -35), (-52, -32),
     (-48, -28), (-41, -23), (-39, -17), (-35, -9), (-35, -6), (-40, -3),
     (-44, -2), (-50, 0), (-53, 4), (-58, 6), (-62, 9), (-68, 11),
     (-72, 12), (-77, 8), (-80, 8)],
    # Africa
    [(-17, 15), (-16, 20), (-15, 27), (-13, 33), (-10, 35), (-5, 35),
     (0, 36), (10, 37), (11, 34), (15, 32), (20, 32), (25, 32), (30, 31),
     (32, 31), (34, 28), (37, 22), (39, 18), (41, 12), (43, 11), (46, 11),
     (51, 12), (51, 10), (48, 5), (44, 0), (41, -4), (40, -10), (39, -15),
     (36, -20), (33, -26), (28, -33), (20, -35), (17, -32), (15, -27),
     (13, -18), (12, -12), (13, -6), (9, -1), (9, 4), (4, 6), (-8, 5),
     (-13, 8), (-17, 15)],
    # Eurasia
    [(-10, 36), (-9, 43), (-2, 44), (-1, 46), (-4, 48), (-1, 50), (2, 51),
     (5, 53), (8, 57), (10, 59), (5, 60), (5, 62), (12, 64), (18, 69),
     (25, 71), (30, 70), (35, 68), (40, 67), (45, 68), (55, 69), (65, 69),
     (75, 72), (85, 74), (95, 76), (105, 77), (115, 76), (125, 74),
     (135, 72), (145, 72), (155, 70), (160, 66), (162, 60), (158, 55),
     (162, 58), (170, 60), (178, 65), (178, 62), (170, 62), (162, 60),
     (158, 52), (156, 51), (150, 59), (142, 55), (142, 50), (140, 45),
     (138, 40), (135, 35), (130, 33), (127, 35), (122, 38), (120, 34),
     (122, 30), (120, 28), (118, 25), (112, 22), (108, 18), (106, 10),
     (104, 9), (101, 7), (99, 10), (98, 13), (95, 16), (93, 20), (91, 22),
     (89, 22), (86, 20), (83, 17), (80, 13), (77, 8), (76, 10), (73, 15),
     (70, 20), (67, 24), (62, 25), (58, 25), (55, 26), (52, 26), (50, 29),
     (48, 30), (44, 29), (40, 28), (38, 24), (35, 28), (34, 31), (36, 36),
     (30, 36), (27, 37), (26, 40), (23, 40), (22, 37), (19, 42), (16, 42),
     (14, 45), (12, 44), (8, 44), (7, 44), (3, 43), (0, 40), (-2, 37),
     (-6, 36), (-9, 37), (-10, 36)],
    # United Kingdom
    [(-5, 50), (-3, 53), (-5, 56), (-3, 58), (-1, 57), (0, 53), (-1, 51),
     (-3, 50), (-5, 50)],
    # Ireland
    [(-10, 52), (-8, 51), (-6, 52), (-6, 55), (-8, 55), (-10, 54), (-10, 52)],
    # Iceland
    [(-22, 64), (-18, 63), (-14, 64), (-15, 66), (-20, 66), (-24, 65),
     (-22, 64)],
    # Japan
    [(130, 31), (132, 33), (135, 34), (137, 35), (139, 37), (140, 39),
     (141, 41), (142, 44), (144, 44), (142, 42), (140, 40), (139, 38),
     (137, 37), (135, 35), (132, 33), (130, 31)],
    # Taiwan
    [(120, 22), (121, 25), (121, 23), (120, 22)],
    # Sri Lanka
    [(80, 9), (81, 8), (80, 6), (79, 7), (80, 9)],
    # Sumatra
    [(95, 5), (98, 3), (101, 0), (104, -3), (106, -6), (104, -6),
     (101, -2), (98, 2), (95, 5)],
    # Borneo
    [(109, 1), (111, 3), (114, 4), (117, 6), (119, 1), (117, -3),
     (113, -3), (110, -1), (109, 1)],
    # Java
    [(105, -6), (108, -7), (111, -7), (114, -8), (114, -9), (111, -8),
     (108, -8), (105, -7)],
    # New Guinea
    [(131, -1), (136, -2), (141, -3), (146, -6), (150, -9), (147, -9),
     (143, -8), (138, -7), (134, -4), (131, -1)],
    # Philippines
    [(120, 18), (122, 16), (122, 13), (121, 11), (123, 10), (125, 10),
     (126, 7), (124, 9), (122, 12), (120, 15), (120, 18)],
    # Madagascar
    [(44, -16), (47, -15), (50, -16), (49, -20), (46, -25), (44, -25),
     (43, -21), (44, -16)],
    # Australia
    [(113, -22), (114, -30), (115, -35), (118, -35), (124, -33), (129, -32),
     (132, -32), (135, -35), (137, -35), (140, -38), (145, -38), (150, -37),
     (153, -32), (153, -27), (150, -22), (146, -19), (142, -11), (141, -13),
     (136, -12), (135, -15), (132, -12), (130, -13), (126, -14), (122, -17),
     (118, -20), (113, -22)],
    # New Zealand
    [(167, -45), (170, -42), (173, -40), (175, -38), (177, -38),
     (175, -41), (172, -43), (169, -46), (167, -45)],
    # Cuba
    [(-85, 23), (-80, 23), (-75, 20), (-74, 20), (-77, 21), (-82, 22),
     (-85, 23)],
    # Hispaniola
    [(-74, 19), (-72, 19), (-69, 18), (-72, 18), (-74, 19)],
]

# Small display nudges (pixels) so neighbouring pins do not collide.
PIN_NUDGE = {3: (-4, -13), 4: (5, 12), 6: (10, -8), 7: (-9, -7), 9: (-8, 8),
             13: (9, 9)}


def callout(draw, x, y, text, fnt, fg=(255, 255, 255), bg=(26, 24, 20)):
    """Bold data callout chip; returns its width."""
    w, h = draw_chip(draw, x, y, text, fnt, fg, bg, pad_x=8, pad_y=4)
    return w


def scene_frame(draw, x, y, w, h, sky, ground=None):
    draw.rectangle([x, y, x + w, y + h], fill=sky)
    if ground is not None:
        draw.rectangle([x, y + int(h * 0.68), x + w, y + h], fill=ground)
    draw.rectangle([x, y, x + w, y + h], outline=(120, 110, 85), width=1)


def scene_firing_range(draw, x, y, w, h):
    """Story 1: dawn firing range, flag, target posts, data callout."""
    scene_frame(draw, x, y, w, h, (232, 196, 138), (122, 104, 66))
    draw.ellipse([x + w - 52, y + 8, x + w - 16, y + 44],
                 fill=(244, 214, 130), outline=(220, 180, 90))
    # flag pole and flag at half-mast
    px = x + 26
    draw.line([px, y + 12, px, y + int(h * 0.68)], fill=(40, 36, 28), width=3)
    draw.polygon([(px, y + 30), (px + 46, y + 38), (px, y + 46)],
                 fill=(178, 34, 34))
    draw.rectangle([px, y + 30, px + 46, y + 38], outline=(120, 20, 20))
    # three target posts
    for i, tx in enumerate((0.45, 0.62, 0.79)):
        cx = x + int(w * tx)
        draw.rectangle([cx - 2, y + int(h * 0.42), cx + 2, y + int(h * 0.68)],
                       fill=(60, 52, 40))
        draw.ellipse([cx - 12, y + int(h * 0.30), cx + 12, y + int(h * 0.30) + 24],
                     outline=(26, 24, 20), width=3, fill=(250, 244, 228))
        draw.ellipse([cx - 5, y + int(h * 0.30) + 7, cx + 5,
                      y + int(h * 0.30) + 17], fill=(178, 34, 34))
    callout(draw, x + 8, y + h - 26, "13 KILLED  •  FIRST SINCE 1961",
            font(SANS_B, 13))


def scene_tunnel(draw, x, y, w, h):
    """Story 2: expressway tunnel mouth, smoke, orange glow."""
    scene_frame(draw, x, y, w, h, (64, 66, 72), (52, 52, 56))
    # hills
    draw.polygon([(x, y + int(h * 0.55)), (x + int(w * 0.3), y + int(h * 0.25)),
                  (x + int(w * 0.55), y + int(h * 0.55))], fill=(74, 90, 66))
    draw.polygon([(x + int(w * 0.5), y + int(h * 0.55)),
                  (x + int(w * 0.8), y + int(h * 0.30)),
                  (x + w, y + int(h * 0.55))], fill=(66, 80, 60))
    # tunnel mouth
    mx0, mx1 = x + int(w * 0.30), x + int(w * 0.72)
    my0, my1 = y + int(h * 0.34), y + int(h * 0.95)
    draw.rectangle([mx0, my0, mx1, my1], fill=(30, 30, 34))
    draw.pieslice([mx0, my0 - 26, mx1, my1 - 10], 180, 360, fill=(30, 30, 34))
    draw.arc([mx0 - 6, my0 - 32, mx1 + 6, my1 - 4], 180, 360,
             fill=(200, 190, 160), width=5)
    # fire glow inside
    draw.ellipse([mx0 + 14, my1 - 34, mx1 - 14, my1 - 4],
                 fill=(232, 120, 30))
    draw.ellipse([mx0 + 26, my1 - 24, mx1 - 26, my1 - 6],
                 fill=(244, 200, 60))
    # smoke curls
    for i, (sx, sy, sr) in enumerate(((0.18, 0.22, 16), (0.30, 0.12, 20),
                                      (0.82, 0.18, 15), (0.72, 0.08, 18))):
        draw.ellipse([x + int(w * sx) - sr, y + int(h * sy) - sr,
                      x + int(w * sx) + sr, y + int(h * sy) + sr],
                     fill=(150, 148, 140))
    # road dashes
    for i in range(4):
        rx = x + int(w * (0.05 + i * 0.06))
        draw.rectangle([rx, y + h - 8, rx + 14, y + h - 5], fill=(240, 230, 200))
    callout(draw, x + 8, y + 8, "26 KILLED", font(SANS_B, 14))


def scene_mine(draw, x, y, w, h):
    """Story 3: desert mine camp at dusk."""
    scene_frame(draw, x, y, w, h, (238, 190, 130), (196, 150, 96))
    draw.ellipse([x + w - 56, y + 10, x + w - 18, y + 48],
                 fill=(250, 220, 150), outline=(220, 180, 100))
    # dunes
    draw.arc([x - 40, y + int(h * 0.55), x + int(w * 0.6), y + h + 30], 180,
             360, fill=(170, 130, 80), width=2)
    draw.polygon([(x, y + h), (x + int(w * 0.4), y + int(h * 0.62)),
                  (x + int(w * 0.75), y + h)], fill=(180, 138, 84))
    # mine headframe
    hx = x + int(w * 0.62)
    draw.polygon([(hx, y + int(h * 0.18)), (hx + 34, y + int(h * 0.18)),
                  (hx + 22, y + int(h * 0.68)), (hx + 12, y + int(h * 0.68))],
                 fill=(70, 60, 50))
    draw.line([hx + 17, y + int(h * 0.18), hx + 17, y + int(h * 0.62)],
              fill=(40, 34, 26), width=2)
    # camp buildings
    draw.rectangle([x + 12, y + int(h * 0.55), x + 78, y + int(h * 0.72)],
                   fill=(120, 100, 70))
    draw.rectangle([x + 84, y + int(h * 0.60), x + 128, y + int(h * 0.72)],
                   fill=(100, 84, 58))
    # truck
    draw.rectangle([x + int(w * 0.36), y + int(h * 0.74), x + int(w * 0.52),
                    y + int(h * 0.86)], fill=(150, 60, 40))
    draw.ellipse([x + int(w * 0.38), y + int(h * 0.85), x + int(w * 0.41),
                  y + int(h * 0.90)], fill=(30, 30, 30))
    draw.ellipse([x + int(w * 0.48), y + int(h * 0.85), x + int(w * 0.51),
                  y + int(h * 0.90)], fill=(30, 30, 30))
    callout(draw, x + 8, y + 8, "9 KILLED  •  23 HOSTAGES", font(SANS_B, 13))


def scene_jet_sea(draw, x, y, w, h):
    """Story 4: jet over the strait, unmanned rescue boat below."""
    scene_frame(draw, x, y, w, h, (168, 198, 220), (52, 110, 150))
    # sun and clouds
    draw.ellipse([x + 14, y + 8, x + 44, y + 38], fill=(250, 230, 140))
    for cx in (0.55, 0.75):
        draw.ellipse([x + int(w * cx), y + 12, x + int(w * cx) + 44, y + 30],
                     fill=(240, 244, 248))
    # jet silhouette
    jx, jy = x + int(w * 0.42), y + int(h * 0.30)
    draw.polygon([(jx, jy), (jx + 58, jy + 6), (jx + 70, jy + 10),
                  (jx + 58, jy + 14), (jx, jy + 12)], fill=(40, 44, 50))
    draw.polygon([(jx + 24, jy - 12), (jx + 34, jy - 12), (jx + 40, jy + 6),
                  (jx + 26, jy + 6)], fill=(40, 44, 50))
    draw.polygon([(jx + 24, jy + 12), (jx + 34, jy + 12), (jx + 40, jy + 6),
                  (jx + 26, jy + 6)], fill=(40, 44, 50))
    # smoke trail
    draw.line([jx - 40, jy + 6, jx, jy + 6], fill=(120, 120, 118), width=4)
    draw.line([jx - 70, jy + 14, jx - 40, jy + 6], fill=(140, 140, 138),
              width=3)
    # waves
    for i in range(5):
        wx = x + int(w * (0.08 + i * 0.18))
        draw.arc([wx, y + int(h * 0.72), wx + 34, y + int(h * 0.86)], 200,
                 340, fill=(230, 240, 246), width=2)
    # unmanned boat
    bx = x + int(w * 0.62)
    draw.polygon([(bx, y + int(h * 0.78)), (bx + 52, y + int(h * 0.78)),
                  (bx + 44, y + int(h * 0.90)), (bx + 8, y + int(h * 0.90))],
                 fill=(200, 70, 50))
    draw.rectangle([bx + 16, y + int(h * 0.70), bx + 34, y + int(h * 0.78)],
                   fill=(240, 240, 240))
    draw.line([bx + 25, y + int(h * 0.70), bx + 25, y + int(h * 0.60)],
              fill=(60, 60, 60), width=2)
    callout(draw, x + 8, y + h - 26, "PILOT SAFE  •  RESCUED AT SEA",
            font(SANS_B, 13))


def scene_ballot(draw, x, y, w, h):
    """Story 5: marble ballot drum with a bell."""
    scene_frame(draw, x, y, w, h, (222, 214, 186), (150, 132, 96))
    # crowd silhouettes
    for i, cx in enumerate((0.12, 0.28, 0.86)):
        px = x + int(w * cx)
        draw.ellipse([px - 9, y + int(h * 0.52), px + 9, y + int(h * 0.52) + 18],
                     fill=(70, 60, 50))
        draw.rectangle([px - 12, y + int(h * 0.52) + 18, px + 12,
                        y + int(h * 0.68)], fill=(70, 60, 50))
    # drum
    dx0, dx1 = x + int(w * 0.38), x + int(w * 0.66)
    dy0, dy1 = y + int(h * 0.34), y + int(h * 0.92)
    draw.rectangle([dx0, dy0, dx1, dy1], fill=(90, 100, 130))
    draw.ellipse([dx0, dy0 - 12, dx1, dy0 + 12], fill=(120, 130, 160),
                 outline=(60, 70, 100), width=2)
    draw.ellipse([dx0 + 12, dy0 - 5, dx1 - 12, dy0 + 5], fill=(40, 42, 48))
    # marbles dropping in
    for i, (mx, my) in enumerate(((0.46, 0.22), (0.52, 0.14), (0.58, 0.24))):
        draw.ellipse([x + int(w * mx) - 6, y + int(h * my) - 6,
                      x + int(w * mx) + 6, y + int(h * my) + 6],
                     fill=((178, 34, 34), (27, 79, 114), (30, 132, 73))[i])
    # bell on the drum
    draw.polygon([(dx0 + 8, dy0 + 26), (dx0 + 26, dy0 + 26), (dx0 + 17, dy0 + 8)],
                 fill=(232, 184, 64))
    callout(draw, x + 8, y + 8, "1.14M VOTERS  •  7 CANDIDATES",
            font(SANS_B, 13))


def scene_tents(draw, x, y, w, h):
    """Story 6: tent rows standing in flood water, rain falling."""
    scene_frame(draw, x, y, w, h, (150, 160, 172), (96, 130, 150))
    # rain
    for i in range(14):
        rx = x + int(w * (0.04 + i * 0.07))
        ry = y + int(h * (0.06 + (i % 4) * 0.12))
        draw.line([rx, ry, rx - 5, ry + 14], fill=(210, 220, 228), width=2)
    # tents in two rows
    for row, ty in enumerate((0.42, 0.60)):
        for i in range(4):
            tx = x + int(w * (0.08 + i * 0.24))
            tw = int(w * 0.20)
            draw.polygon([(tx, y + int(h * (ty + 0.22))),
                          (tx + tw // 2, y + int(h * ty)),
                          (tx + tw, y + int(h * (ty + 0.22)))],
                         fill=((226, 214, 180), (200, 190, 160))[row % 2],
                         outline=(90, 80, 60))
    # water reflections
    for i in range(6):
        wx = x + int(w * (0.06 + i * 0.16))
        draw.line([wx, y + int(h * 0.88), wx + 26, y + int(h * 0.88)],
                  fill=(230, 240, 246), width=2)
    callout(draw, x + 8, y + 8, "22,000 TENTS FLOODED", font(SANS_B, 14))


def scene_stadium(draw, x, y, w, h, home, away, hgoals, agoals, accent):
    """Stories 7 and 13: floodlit stadium with a scoreboard."""
    scene_frame(draw, x, y, w, h, (44, 58, 92), (46, 110, 62))
    # floodlights
    for fx in (0.10, 0.90):
        lx = x + int(w * fx)
        draw.line([lx, y + 6, lx, y + int(h * 0.34)], fill=(200, 200, 190),
                  width=3)
        draw.ellipse([lx - 12, y + 2, lx + 12, y + 16], fill=(255, 244, 190))
        for k in range(3):
            draw.line([lx, y + 14, lx - 26 + k * 26, y + int(h * 0.40)],
                      fill=(255, 244, 190), width=1)
    # stands
    draw.rectangle([x, y + int(h * 0.42), x + w, y + int(h * 0.62)],
                   fill=(120, 30, 34))
    for i in range(16):
        sx = x + 8 + i * int((w - 16) / 16)
        draw.rectangle([sx, y + int(h * 0.46), sx + 6, y + int(h * 0.56)],
                       fill=(240, 230, 200))
    # pitch lines
    draw.ellipse([x + int(w * 0.35), y + int(h * 0.72), x + int(w * 0.65),
                  y + int(h * 0.92)], outline=(240, 240, 220), width=2)
    draw.line([x + int(w * 0.5), y + int(h * 0.62), x + int(w * 0.5),
               y + h], fill=(240, 240, 220), width=2)
    # scoreboard
    sw = 132
    sx0 = x + (w - sw) // 2
    sy0 = y + int(h * 0.16)
    draw.rectangle([sx0, sy0, sx0 + sw, sy0 + 30], fill=(12, 12, 12),
                   outline=(240, 240, 220), width=2)
    draw.text((sx0 + 8, sy0 + 5),
              "%s %d-%d %s" % (home, hgoals, agoals, away),
              font=font(SANS_B, 15), fill=(255, 210, 60))
    callout(draw, x + 8, y + h - 26, "%s %d-%d %s" % (home, hgoals, agoals, away),
            font(SANS_B, 13), bg=accent)


def scene_chart(draw, x, y, w, h):
    """Story 8: a falling market line over gridlines."""
    scene_frame(draw, x, y, w, h, (250, 244, 228), None)
    # gridlines
    for i in range(1, 5):
        gy = y + int(h * i / 5)
        draw.line([x + 8, gy, x + w - 8, gy], fill=(220, 210, 190), width=1)
    # falling line
    pts = [(0.06, 0.25), (0.20, 0.30), (0.34, 0.28), (0.48, 0.48),
           (0.62, 0.44), (0.76, 0.66), (0.90, 0.78)]
    xy = [(x + int(w * px), y + int(h * py)) for px, py in pts]
    for a, b in zip(xy, xy[1:]):
        draw.line([a, b], fill=(178, 34, 34), width=4)
    for px, py in xy:
        draw.ellipse([px - 4, py - 4, px + 4, py + 4], fill=(178, 34, 34))
    # arrow head
    draw.polygon([(xy[-1][0] - 2, xy[-1][1] - 2), (xy[-1][0] + 12, xy[-1][1] + 2),
                  (xy[-1][0] - 2, xy[-1][1] + 8)], fill=(178, 34, 34))
    callout(draw, x + 8, y + 8, "S&P -1.47%  •  NASDAQ -2.37%",
            font(SANS_B, 13))


def scene_port(draw, x, y, w, h):
    """Story 9: port pier, ship and a missile trail offshore."""
    scene_frame(draw, x, y, w, h, (200, 214, 226), (58, 110, 140))
    # missile trail
    draw.line([x + int(w * 0.78), y + 10, x + int(w * 0.55), y + int(h * 0.45)],
              fill=(200, 120, 60), width=3)
    draw.ellipse([x + int(w * 0.76) - 4, y + 6, x + int(w * 0.76) + 4, y + 14],
                 fill=(120, 60, 40))
    # ship
    sx = x + int(w * 0.42)
    draw.rectangle([sx, y + int(h * 0.55), sx + 110, y + int(h * 0.72)],
                   fill=(60, 70, 84))
    draw.rectangle([sx + 18, y + int(h * 0.42), sx + 52, y + int(h * 0.55)],
                   fill=(120, 120, 116))
    draw.rectangle([sx + 60, y + int(h * 0.47), sx + 92, y + int(h * 0.55)],
                   fill=(150, 60, 40))
    # pier
    draw.rectangle([x, y + int(h * 0.66), x + int(w * 0.40), y + int(h * 0.74)],
                   fill=(120, 100, 70))
    for i in range(4):
        px = x + 12 + i * 28
        draw.rectangle([px, y + int(h * 0.74), px + 6, y + int(h * 0.86)],
                       fill=(90, 76, 52))
    # waves
    for i in range(4):
        wx = x + int(w * (0.10 + i * 0.22))
        draw.arc([wx, y + int(h * 0.80), wx + 30, y + int(h * 0.92)], 200,
                 340, fill=(230, 240, 246), width=2)
    callout(draw, x + 8, y + 8, "FARASAN PORT HIT", font(SANS_B, 14))


def scene_village(draw, x, y, w, h):
    """Story 10: village huts at dusk."""
    scene_frame(draw, x, y, w, h, (238, 196, 140), (150, 120, 74))
    draw.ellipse([x + w - 52, y + 8, x + w - 16, y + 44],
                 fill=(250, 220, 150), outline=(220, 180, 100))
    # trees
    for tx in (0.10, 0.85):
        px = x + int(w * tx)
        draw.line([px, y + int(h * 0.55), px, y + int(h * 0.70)],
                  fill=(90, 70, 40), width=4)
        draw.ellipse([px - 16, y + int(h * 0.38), px + 16,
                      y + int(h * 0.58)], fill=(60, 110, 60))
    # huts
    for i, hx in enumerate((0.24, 0.48, 0.68)):
        px = x + int(w * hx)
        draw.rectangle([px, y + int(h * 0.62), px + 44, y + int(h * 0.86)],
                       fill=(190, 150, 100))
        draw.polygon([(px - 4, y + int(h * 0.62)), (px + 22, y + int(h * 0.44)),
                      (px + 48, y + int(h * 0.62))], fill=(140, 100, 50))
    callout(draw, x + 8, y + 8, "30 KILLED", font(SANS_B, 14))


def scene_chip(draw, x, y, w, h):
    """Story 11: circuit board, chip and a filing document."""
    scene_frame(draw, x, y, w, h, (30, 44, 66), None)
    # circuit traces
    for i in range(6):
        ty = y + int(h * (0.12 + i * 0.13))
        draw.line([x + 10, ty, x + int(w * 0.30), ty], fill=(60, 130, 110),
                  width=2)
        draw.line([x + int(w * 0.30), ty, x + int(w * 0.30), ty + 12],
                  fill=(60, 130, 110), width=2)
    # chip
    cx0, cy0 = x + int(w * 0.38), y + int(h * 0.22)
    cx1, cy1 = x + int(w * 0.72), y + int(h * 0.78)
    for k in range(5):
        draw.line([cx0 + 8 + k * 16, cy0 - 8, cx0 + 8 + k * 16, cy0],
                  fill=(180, 180, 170), width=3)
        draw.line([cx0 + 8 + k * 16, cy1, cx0 + 8 + k * 16, cy1 + 8],
                  fill=(180, 180, 170), width=3)
    draw.rectangle([cx0, cy0, cx1, cy1], fill=(20, 60, 90),
                   outline=(120, 160, 200), width=2)
    draw.text((cx0 + 12, cy0 + 18), "AI", font=font(SANS_B, 26),
              fill=(140, 200, 230))
    # filing document
    dx0, dy0 = x + int(w * 0.76), y + int(h * 0.14)
    draw.rectangle([dx0, dy0, dx0 + 46, dy0 + 62], fill=(250, 244, 228),
                   outline=(120, 110, 85))
    for i in range(4):
        draw.line([dx0 + 7, dy0 + 10 + i * 11, dx0 + 39, dy0 + 10 + i * 11],
                  fill=(120, 110, 90), width=2)
    callout(draw, x + 8, y + 8, "SHARES -7.81%  •  10-Q DELAYED",
            font(SANS_B, 13))


def scene_kyiv(draw, x, y, w, h):
    """Story 12: night skyline under drone trails."""
    scene_frame(draw, x, y, w, h, (28, 34, 58), (52, 48, 60))
    # stars
    for sx, sy in ((0.12, 0.10), (0.30, 0.06), (0.55, 0.12), (0.78, 0.07),
                   (0.90, 0.16), (0.42, 0.18)):
        draw.ellipse([x + int(w * sx), y + int(h * sy),
                      x + int(w * sx) + 3, y + int(h * sy) + 3],
                     fill=(240, 240, 220))
    # drone trails
    draw.line([x + int(w * 0.15), y + int(h * 0.30), x + int(w * 0.45),
               y + int(h * 0.18)], fill=(232, 120, 60), width=2)
    draw.line([x + int(w * 0.60), y + int(h * 0.22), x + int(w * 0.85),
               y + int(h * 0.34)], fill=(232, 120, 60), width=2)
    draw.ellipse([x + int(w * 0.44), y + int(h * 0.16), x + int(w * 0.44) + 8,
                  y + int(h * 0.16) + 8], fill=(244, 180, 80))
    # skyline
    heights = (0.42, 0.55, 0.38, 0.62, 0.48, 0.58, 0.40)
    bw = w / 7
    for i, hh in enumerate(heights):
        bx0 = x + int(i * bw)
        by0 = y + int(h * (0.95 - hh))
        draw.rectangle([bx0, by0, bx0 + int(bw) - 2, y + int(h * 0.95)],
                       fill=(16, 20, 32))
        for wy in range(3):
            draw.rectangle([bx0 + 6, by0 + 8 + wy * 16, bx0 + 12,
                            by0 + 14 + wy * 16], fill=(244, 200, 80))
    callout(draw, x + 8, y + 8, "DAY 5 OF STRIKES", font(SANS_B, 14))


SCENES = {
    1: scene_firing_range, 2: scene_tunnel, 3: scene_mine,
    4: scene_jet_sea, 5: scene_ballot, 6: scene_tents,
    7: lambda d, x, y, w, h: scene_stadium(d, x, y, w, h, "CHE", "LIV", 3, 0,
                                          (27, 79, 114)),
    8: scene_chart, 9: scene_port, 10: scene_village, 11: scene_chip,
    12: scene_kyiv,
    13: lambda d, x, y, w, h: scene_stadium(d, x, y, w, h, "BAR", "CEL", 4, 1,
                                           (146, 32, 32)),
}


# ---------------------------------------------------------------------------
# Map: equirectangular projection over the map box.
# ---------------------------------------------------------------------------
MAP_BOX = (16, 596, 496, 752)          # x0, y0, x1, y1
LON_MIN, LON_MAX = -170.0, 190.0
LAT_MAX, LAT_MIN = 80.0, -55.0


def lonlat_to_xy(lon, lat):
    x0, y0, x1, y1 = MAP_BOX
    px = x0 + (lon - LON_MIN) / (LON_MAX - LON_MIN) * (x1 - x0)
    py = y0 + (LAT_MAX - lat) / (LAT_MAX - LAT_MIN) * (y1 - y0)
    return int(px), int(py)


def draw_map(draw, stories):
    x0, y0, x1, y1 = MAP_BOX
    draw.rectangle([x0, y0, x1, y1], fill=OCEAN, outline=(120, 110, 85),
                   width=1)
    # graticule
    for lon in range(-150, 181, 30):
        gx, _ = lonlat_to_xy(lon, 0)
        draw.line([gx, y0, gx, y1], fill=(196, 212, 220), width=1)
    for lat in (-30, 0, 30, 60):
        _, gy = lonlat_to_xy(0, lat)
        draw.line([x0, gy, x1, gy], fill=(196, 212, 220), width=1)
    for poly in LANDMASS:
        pts = [lonlat_to_xy(lon, lat) for lon, lat in poly]
        draw.polygon(pts, fill=LAND, outline=LAND_EDGE)
    # equator label
    _, eqy = lonlat_to_xy(0, 0)
    draw.text((x0 + 6, eqy + 2), "EQUATOR", font=font(SANS, 9),
              fill=(110, 130, 140))
    # red pins, numbers readable
    for st in stories:
        if st["level"] > 2:
            continue
        px, py = lonlat_to_xy(st["coords"]["longitude"], st["coords"]["latitude"])
        dx, dy = PIN_NUDGE.get(st["id"], (0, 0))
        px += dx
        py += dy
        draw.ellipse([px - 10, py - 10, px + 10, py + 10], fill=RED,
                     outline=(255, 255, 255), width=2)
        label = str(st["id"])
        tw = draw.textlength(label, font=font(SANS_B, 12))
        draw.text((px - tw / 2, py - 8), label, font=font(SANS_B, 12),
                  fill=(255, 255, 255))


def draw_legend(draw, stories):
    """Pin legend near the centre of the map section, two columns."""
    lx, ly = 512, 580
    f_title = font(SANS_B, 13)
    draw.text((lx, ly), "PIN GUIDE — 1 TO 13", font=f_title, fill=INK)
    draw.text((lx, ly + 18), "Pins are numbered 1-13, in story order.",
              font=font(SANS, 11), fill=GREY)
    hx = lx + 218
    for cert in ("CONFIRMED", "OFFICIAL", "REPORTED"):
        fg, bg = CERT_COLORS[cert]
        w, _ = draw_chip(draw, hx, ly + 17, cert, font(SANS_B, 9), fg, bg,
                         pad_x=5, pad_y=2)
        hx += w + 5
    f_num = font(SANS_B, 12)
    f_ctry = font(SANS_B, 12)
    f_place = font(SANS, 11)
    col_w = 248
    row_h = 21
    pinned = [s for s in stories if s["level"] <= 2]
    for i, st in enumerate(pinned):
        col = i // 7
        row = i % 7
        bx = lx + col * col_w
        by = ly + 38 + row * row_h
        num = str(st["id"])
        draw.text((bx, by), num, font=f_num, fill=RED)
        nx = bx + draw.textlength(num + " ", font=f_num)
        head = st["country_name"].upper() + " — "
        draw.text((nx, by), head, font=f_ctry,
                  fill=hex_rgb(COUNTRY_COLORS[st["country_name"]]))
        cw = draw.textlength(head, font=f_ctry)
        draw.text((nx + cw, by), st["location"], font=f_place, fill=INK)


def draw_masthead(draw):
    draw.rectangle([0, 0, W, 64], fill=BLACK)
    draw.text((16, 8), "THE WORLD IN ONE DAY", font=font(SERIF, 30),
              fill=(255, 255, 255))
    date = "SUNDAY 6 DECEMBER 2026"
    tw = draw.textlength(date, font=font(SERIF, 20))
    draw.text((W - 16 - tw, 18), date, font=font(SERIF, 20),
              fill=(255, 210, 60))
    draw.rectangle([0, 64, W, 66], fill=RED)


def draw_markets(draw, data):
    y = 68
    draw.text((16, y), "MARKETS", font=font(SANS_B, 12), fill=RED)
    draw.text((16, y + 16), "Fri 4 Dec close", font=font(SANS, 10), fill=GREY)
    draw.text((16, y + 28), "crypto ~01:00 UTC 6 Dec", font=font(SANS, 10),
              fill=GREY)
    items = data["market_strip"]["tickers"]
    cell = (W - 32 - 244) / len(items)
    x = 260
    for it in items:
        chg = it["move"]
        arrow = "▲" if chg >= 0 else "▼"
        col = (31, 122, 63) if chg >= 0 else (178, 34, 34)
        draw.text((x, y), it["name"], font=font(SANS_B, 10), fill=GREY)
        draw.text((x, y + 12), it["close"], font=font(SANS_B, 12), fill=INK)
        draw.text((x, y + 26), "%s%.2f%%" % (arrow, abs(chg)),
                  font=font(SANS_B, 11), fill=col)
        x += cell
    draw.line([16, 112, W - 16, 112], fill=LIGHT_LINE, width=1)


def draw_regions(draw, data):
    y = 118
    draw.text((16, y), "REGIONS", font=font(SANS_B, 11), fill=GREY)
    x = 92
    for reg in data["region_counts"]:
        col = hex_rgb(REGION_COLORS[reg["area"]])
        label = "%s %d" % (reg["area"].upper(), reg["stories"])
        w, _ = draw_chip(draw, x, y - 1, label, font(SANS_B, 10),
                         (255, 255, 255), col, pad_x=6, pad_y=3)
        x += w + 6
    total = "%d stories  •  %d regions" % (len(data["entries"]),
                                           len(data["region_counts"]))
    draw.text((x + 6, y + 1), total, font=font(SANS, 11), fill=GREY)


def draw_utc(draw, data):
    y = 138
    draw.text((16, y), "THE DAY IN UTC", font=font(SANS_B, 11), fill=GREY)
    x = 132
    for st in data["utc_line"]:
        label = "%s  %s" % (st["at"], st["event"])
        tw = draw.textlength(label, font=font(SANS, 11))
        draw.text((x, y), label, font=font(SANS, 11), fill=INK)
        x += tw + 22
        if st is not data["utc_line"][-1]:
            draw.text((x - 12, y), "•", font=font(SANS_B, 11), fill=RED)
    draw.line([16, 154, W - 16, 154], fill=LIGHT_LINE, width=1)


def draw_numbers(draw, data):
    y = 158
    draw.text((16, y), "THE DAY IN NUMBERS", font=font(SERIF, 16), fill=INK)
    draw.text((W - 16 - 210, y + 3), "the figures that shaped the day",
              font=font(SANS, 11), fill=GREY)
    cell = (W - 32) / len(data["figures_strip"])
    x = 16
    for i, item in enumerate(data["figures_strip"]):
        col = NUM_COLORS[i % len(NUM_COLORS)]
        vf = font(SANS_B, 26)
        tw = draw.textlength(item["figure"], font=vf)
        draw.text((x + (cell - tw) / 2, y + 22), item["figure"], font=vf,
                  fill=col)
        lf = font(SANS, 11)
        label = item["caption"]
        while draw.textlength(label, font=lf) > cell - 6 and len(label) > 8:
            label = label[:-1].rstrip()
        if label != item["caption"]:
            label = label.rstrip() + "…"
        tw2 = draw.textlength(label, font=lf)
        draw.text((x + (cell - tw2) / 2, y + 52), label, font=lf, fill=INK)
        x += cell
    draw.line([16, 216, W - 16, 216], fill=LIGHT_LINE, width=1)


def draw_feature(draw, st, x, y, w, h):
    draw.rectangle([x, y, x + w, y + h], fill=PAPER, outline=LIGHT_LINE,
                   width=1)
    SCENES[st["id"]](draw, x + 6, y + 6, w - 12, 76)
    num = str(st["id"])
    draw.text((x + 10, y + 90), num, font=font(SERIF, 24), fill=RED)
    hf = font(SANS_B, 16)
    hx = x + 10 + draw.textlength(num + " ", font=font(SERIF, 24))
    lines = wrap(draw, st["title"], hf, w - (hx - x) - 10)
    for i, line in enumerate(lines[:2]):
        draw.text((hx, y + 90 + i * 18), line, font=hf, fill=INK)
    sf = font(SANS, 12)
    sy = y + 126
    for i, line in enumerate(wrap(draw, st["brief"], sf, w - 20)[:2]):
        draw.text((x + 10, sy + i * 13), line, font=sf, fill=(50, 46, 38))
    fg, bg = CERT_COLORS[st["how_sure"]]
    label = "%s · %s" % (st["how_sure"], SRC_SHORT[st["id"]])
    draw_chip(draw, x + 10, y + h - 16, label, font(SANS_B, 10),
              fg, bg, pad_x=6, pad_y=3)
    rf = font(SANS, 10)
    reg = st["area"].upper()
    tw = draw.textlength(reg, font=rf)
    draw.text((x + w - 10 - tw, y + h - 13), reg, font=rf, fill=GREY)


def draw_mini_scene(draw, st, x, y, w, h):
    """Small data band for grid items: pictogram plus the key figure."""
    palettes = {
        4: ((52, 110, 150), "PILOT SAFE"), 5: ((150, 132, 96), "1.14M"),
        6: ((96, 130, 150), "22,000"), 7: ((44, 58, 92), "3-0"),
        8: ((250, 244, 228), "-1.47%"), 9: ((58, 110, 140), "FARASAN"),
        10: ((150, 120, 74), "30"), 11: ((30, 44, 66), "-7.81%"),
        12: ((28, 34, 58), "DAY 5"), 13: ((120, 30, 34), "4-1"),
    }
    bg, data = palettes[st["id"]]
    draw.rectangle([x, y, x + w, y + h], fill=bg)
    draw.rectangle([x, y, x + w, y + h], outline=(120, 110, 85), width=1)
    n = st["id"]
    mid = y + h // 2
    if n == 4:  # jet
        draw.polygon([(x + 10, mid - 3), (x + 34, mid), (x + 10, mid + 3)],
                     fill=(255, 255, 255))
        draw.polygon([(x + 18, mid - 8), (x + 24, mid - 8), (x + 26, mid),
                      (x + 20, mid)], fill=(255, 255, 255))
    elif n == 5:  # drum
        draw.rectangle([x + 10, mid - 8, x + 34, mid + 8], fill=(90, 100, 130),
                       outline=(255, 255, 255))
        draw.ellipse([x + 18, mid - 13, x + 26, mid - 5], fill=(178, 34, 34))
    elif n == 6:  # tents
        for i, tx in enumerate((12, 26)):
            draw.polygon([(x + tx, mid + 7), (x + tx + 7, mid - 7),
                          (x + tx + 14, mid + 7)], fill=(226, 214, 180),
                         outline=(255, 255, 255))
    elif n in (7, 13):  # scoreboard
        draw.rectangle([x + 8, mid - 9, x + 36, mid + 9], fill=(12, 12, 12),
                       outline=(255, 210, 60))
        draw.text((x + 12, mid - 7), data, font=font(SANS_B, 11),
                  fill=(255, 210, 60))
        data = ""
    elif n == 8:  # falling line
        pts = [(x + 8, mid - 7), (x + 16, mid - 4), (x + 24, mid - 5),
               (x + 32, mid + 3), (x + 40, mid + 7)]
        for a, b in zip(pts, pts[1:]):
            draw.line([a, b], fill=(178, 34, 34), width=3)
    elif n == 9:  # ship
        draw.rectangle([x + 10, mid - 2, x + 36, mid + 7], fill=(60, 70, 84))
        draw.rectangle([x + 16, mid - 8, x + 28, mid - 2], fill=(255, 255, 255))
    elif n == 10:  # hut
        draw.rectangle([x + 12, mid - 2, x + 34, mid + 8], fill=(190, 150, 100))
        draw.polygon([(x + 10, mid - 2), (x + 23, mid - 10), (x + 36, mid - 2)],
                     fill=(140, 100, 50))
    elif n == 11:  # chip
        draw.rectangle([x + 12, mid - 8, x + 34, mid + 8], fill=(20, 60, 90),
                       outline=(140, 200, 230))
        draw.text((x + 17, mid - 7), "AI", font=font(SANS_B, 11),
                  fill=(140, 200, 230))
    elif n == 12:  # skyline
        for i, hh in enumerate((8, 13, 6, 11)):
            draw.rectangle([x + 10 + i * 7, mid + 8 - hh, x + 15 + i * 7,
                            mid + 8], fill=(16, 20, 32),
                           outline=(244, 200, 80))
    if data:
        fg = (255, 255, 255) if n != 8 else (178, 34, 34)
        draw.text((x + 46, mid - 8), data, font=font(SANS_B, 13), fill=fg)


def draw_grid_item(draw, st, x, y, w, h):
    draw.rectangle([x, y, x + w, y + h], fill=PAPER, outline=LIGHT_LINE,
                   width=1)
    draw_mini_scene(draw, st, x + 4, y + 4, w - 8, 26)
    num = str(st["id"])
    hf = font(SANS_B, 12)
    hx = x + 6 + draw.textlength(num + " ", font=font(SANS_B, 13))
    draw.text((x + 6, y + 34), num, font=font(SANS_B, 13), fill=RED)
    lines = wrap(draw, st["title"], hf, w - (hx - x) - 6)
    for i, line in enumerate(lines[:2]):
        draw.text((hx, y + 34 + i * 13), line, font=hf, fill=INK)
    sf = font(SANS, 10)
    sy = y + 34 + max(2, len(lines[:2])) * 13 + 1
    for line in wrap(draw, st["brief"], sf, w - 76)[:1]:
        draw.text((x + 6, sy), line, font=sf, fill=(50, 46, 38))
    fg, bg = CERT_COLORS[st["how_sure"]]
    draw_chip(draw, x + w - 72, y + h - 16, st["how_sure"], font(SANS_B, 8),
              fg, bg, pad_x=5, pad_y=2)
    draw.text((x + 6, y + h - 12), SRC_SHORT[st["id"]],
              font=font(SANS, 8), fill=GREY)


def draw_briefs(draw, data):
    y0 = 770
    draw.text((16, y0), "ALSO ON SUNDAY", font=font(SERIF, 15), fill=INK)
    draw.text((W - 16 - 330, y0 + 2),
              "Every brief dated Sunday 6 December 2026",
              font=font(SANS, 11), fill=GREY)
    briefs = [s for s in data["entries"] if s["level"] == 3]
    cols = 2
    per_col = (len(briefs) + cols - 1) // cols
    col_w = (W - 32) // cols
    row_h = 16
    f_num = font(SANS_B, 13)
    f_head = font(SANS, 13)
    for i, st in enumerate(briefs):
        col = i // per_col
        row = i % per_col
        bx = 16 + col * col_w
        by = y0 + 22 + row * row_h
        num = str(st["id"])
        draw.text((bx, by), num, font=f_num, fill=RED)
        nx = bx + draw.textlength(num + " ", font=f_num)
        draw_flag(draw, int(nx), by + 2, st["country_name"])
        cx = int(nx) + 22
        head = st["title"]
        # country-coloured lead word, then the rest in black
        lead = st["country_name"].upper() + " — "
        lw = draw.textlength(lead, font=f_head)
        draw.text((cx, by), lead, font=f_head,
                  fill=hex_rgb(COUNTRY_COLORS[st["country_name"]]))
        max_w = bx + col_w - 8 - (cx - bx) - lw
        short = head
        while draw.textlength(short, font=f_head) > max_w and len(short) > 8:
            short = short[:-1].rstrip()
        if short != head:
            short = short.rstrip() + "…"
        draw.text((cx + lw, by), short, font=f_head, fill=INK)


def draw_footer(draw, data):
    y0, y1 = 954, 1020
    draw.rectangle([16, y0, W - 16, y1], outline=RED, width=3)
    draw.text((28, y0 + 6), "DATE CHECK", font=font(SERIF, 16), fill=RED)
    note = data["datecheck"]["basis"]
    nf = font(SANS, 11)
    lines = wrap(draw, note, nf, 620)
    for i, line in enumerate(lines[:2]):
        draw.text((28, y0 + 28 + i * 13), line, font=nf, fill=INK)
    exc = data["datecheck"]["left_out"]
    ex = W - 16 - 330
    draw.text((ex, y0 + 6), "LEFT OUT — WRONG DAY:", font=font(SANS_B, 10),
              fill=RED)
    for i, item in enumerate(exc):
        line = "%s (%s)" % (item["item"], item["day"])
        draw.text((ex, y0 + 20 + i * 13), line, font=font(SANS, 10),
                  fill=(60, 56, 46))


def audit(data):
    """Check every locked layout rule; returns a list of problems."""
    problems = []
    stories = data["entries"]
    if len(stories) < 29:
        problems.append("only %d stories, floor is 29" % len(stories))
    if len(stories) > 38:
        problems.append("%d stories, ceiling is 38" % len(stories))
    nums = [s["id"] for s in stories]
    if nums != list(range(1, len(stories) + 1)):
        problems.append("story numbers are not 1..N in order")
    tiers = [s["level"] for s in stories]
    if tiers.count(1) != 3:
        problems.append("tier 1 must hold exactly 3 stories")
    if tiers.count(2) != 10:
        problems.append("tier 2 must hold exactly 10 stories")
    pinned = [s for s in stories if s["level"] <= 2]
    if len(pinned) != 13:
        problems.append("need 13 pinned stories, have %d" % len(pinned))
    for st in stories:
        if st["how_sure"] not in CERT_COLORS:
            problems.append("story %d has no certainty label" % st["id"])
        if st["country_name"] not in COUNTRY_COLORS:
            problems.append("story %d country has no colour" % st["id"])
        if st["level"] <= 2 and ("latitude" not in st["coords"] or
                                "longitude" not in st["coords"]):
            problems.append("story %d has no pin" % st["id"])
    if sum(r["stories"] for r in data["region_counts"]) != len(stories):
        problems.append("region counts do not add up to story count")
    if len(data["figures_strip"]) < 5 or len(data["figures_strip"]) > 7:
        problems.append("numbers strip must hold 5-7 figures")
    if len(data["utc_line"]) < 5 or len(data["utc_line"]) > 8:
        problems.append("UTC strip must hold 5-8 stamps")
    if len(data["market_strip"]["tickers"]) != 8:
        problems.append("markets strip must hold 8 tickers")
    if len(data["datecheck"]["left_out"]) < 1:
        problems.append("DATE CHECK must name at least one excluded story")
    pinned = [s["id"] for s in stories if s["level"] <= 2]
    if set(SRC_SHORT) != set(pinned):
        problems.append("every pinned story needs a printed source")
    return problems


def render(data, out_path):
    img = Image.new("RGB", (W, H), CREAM)
    draw = ImageDraw.Draw(img)
    draw_masthead(draw)
    draw_markets(draw, data)
    draw_regions(draw, data)
    draw_utc(draw, data)
    draw_numbers(draw, data)
    stories = data["entries"]
    feats = [s for s in stories if s["level"] == 1]
    grid = [s for s in stories if s["level"] == 2]
    # features: three cards in one row
    fw = (W - 32 - 16) // 3
    for i, st in enumerate(feats):
        draw_feature(draw, st, 16 + i * (fw + 8), 222, fw, 172)
    # grid: five columns by two rows
    gw = (W - 32 - 32) // 5
    for i, st in enumerate(grid):
        col = i % 5
        row = i // 5
        draw_grid_item(draw, st, 16 + col * (gw + 8), 402 + row * 88, gw, 84)
    # map section
    draw.text((16, 580), "WHERE IT HAPPENED", font=font(SANS_B, 13), fill=INK)
    draw_map(draw, stories)
    draw_legend(draw, stories)
    draw_briefs(draw, data)
    draw_footer(draw, data)
    img.save(out_path, "PNG")
    return img


def build(argv):
    """Audit the data, render the page, and report any layout problems."""
    report = "--report" in argv
    out = "entry.png"
    if "--out" in argv:
        out = argv[argv.index("--out") + 1]
    with open(SRC, encoding="utf-8") as fh:
        data = json.load(fh)
    problems = audit(data)
    if report:
        print("audit: %d stories, %d regions, %d pinned"
              % (len(data["entries"]), len(data["region_counts"]),
                 sum(1 for s in data["entries"] if s["level"] <= 2)))
        if problems:
            print("PROBLEMS:")
            for p in problems:
                print(" - " + p)
            sys.exit(1)
        print("audit: OK, no problems")
    render(data, out)
    print("wrote %s" % out)


# This module is a build script, not a library: running it builds the page.
build(sys.argv)



