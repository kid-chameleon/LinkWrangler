# Compose LinkWrangler button icons: Blizzard red plate + gold glyph, in Blizzard's own glyph style
# (gold fill with diagonal gradient, bright top-left edge, dark drop shadow; darker when pressed, grey
# when disabled). Forever softens the shadow (render_glyph); Retail's 36x38 art is drawn pixel-exact
# with no blur at all (render_glyph_crisp).
import sys, os, math
from PIL import Image, ImageDraw, ImageFilter, ImageChops
S, style, outdir = sys.argv[1:4]
D = f"{S}/dl/{style}"
SS = 4  # supersample
def exit_glyph_box():
    """Bounding box of the gold X on Blizzard's Exit button, grown by 1px: the glyph box all our glyphs fill."""
    im = Image.open(f"{D}/RedButton-Exit.png").convert("RGBA"); px = im.load(); w, h = im.size
    xs = [x for y in range(h) for x in range(w) if px[x, y][3] > 200 and px[x, y][1] - px[x, y][2] > 50 and px[x, y][1] > 100]
    ys = [y for y in range(h) for x in range(w) if px[x, y][3] > 200 and px[x, y][1] - px[x, y][2] > 50 and px[x, y][1] > 100]
    box = [min(xs) - 1, min(ys) - 1, max(xs) + 2, max(ys) + 2]
    if (box[2] - box[0]) % 2: box[2] -= 1
    if (box[3] - box[1]) % 2: box[3] -= 1
    return tuple(box)
INNER = exit_glyph_box()
print(style, "glyph box", INNER)
SHIFT = {"forever": (1, 1), "retail": (2, 2)}[style]   # pressed-state glyph offset (px), as Blizzard's pressed X

def measure(name, is_gold, is_rim, fallback):
    """Body (median), highlight (bright top edge) and outline (dark rim) colours of a Blizzard glyph."""
    im = Image.open(f"{D}/{name}.png").convert("RGBA"); px = im.load()
    w, h = im.size; inner = (int(w*0.2), int(h*0.2), int(w*0.8), int(h*0.8))
    allp = [px[x, y][:3] for y in range(inner[1], inner[3]) for x in range(inner[0], inner[2]) if px[x, y][3] > 200]
    pts = sorted([p for p in allp if is_gold(p)], key=sum)
    rim = sorted([p for p in allp if is_rim(p)], key=sum)
    if len(pts) < 20 or len(rim) < 5:
        print("  (using fallback palette for", name, ")"); return fallback
    return pts[len(pts)//2], pts[int(len(pts)*0.97)], rim[int(len(rim)*0.15)]
gold = lambda p: (p[1] - p[2]) > 55 and p[1] > 120
goldrim = lambda p: (p[1] - p[2]) > 30 and 60 < p[0] < 175 and p[1] < 120
goldp = lambda p: (p[1] - p[2]) > 40 and p[1] > 60
goldprim = lambda p: (p[1] - p[2]) > 25 and 50 < p[0] < 100 and p[1] < 75
grey = lambda p: p[0] > 85 and max(p) - min(p) < 20
greyrim = lambda p: 40 < p[0] < 85 and max(p) - min(p) < 20
PAL = {"up": measure("RedButton-Exit", gold, goldrim, ((236, 194, 8), (255, 255, 80), (110, 70, 2))),
       "pressed": measure("RedButton-exit-pressed", goldp, goldprim, ((118, 97, 2), (132, 126, 40), (88, 65, 0))),
       "disabled": ((116, 116, 116), (130, 130, 130), (60, 60, 60))}  # Blizzard's disabled glyph is a flat grey; measuring it picks up plate pixels
for k, v in PAL.items(): print(style, k, "body", v[0], "highlight", v[1], "outline", v[2])

def glyph_mask(name, size, ss=SS, snap=False, bold=False):
    """Return an L mask (size x size, supersampled by ss) for the glyph, drawn in a 0..1 unit square.
    snap puts every vertex on a whole output pixel, so straight edges come out hard. bold uses heavier
    strokes where the normal ones are too thin to survive Retail's art being shrunk to ~62% in game
    (Blizzard's own Retail strokes are ~5px)."""
    N = size * ss; m = Image.new("L", (N, N), 0); d = ImageDraw.Draw(m)
    def P(x, y): return (round(x * size) * ss, round(y * size) * ss) if snap else (x * N, y * N)
    def poly(pts): d.polygon([P(*p) for p in pts], fill=255)
    def rrect(x0, y0, x1, y1, r): d.rounded_rectangle([P(x0, y0), P(x1, y1)], radius=r * N, fill=255)
    def arrow_h(y, x0, x1, t, head, right):   # horizontal arrow, shaft thickness t, head length/half-height head
        if right:
            poly([(x0, y - t/2), (x1 - head, y - t/2), (x1 - head, y - head), (x1, y), (x1 - head, y + head), (x1 - head, y + t/2), (x0, y + t/2)])
        else:
            poly([(x1, y - t/2), (x0 + head, y - t/2), (x0 + head, y - head), (x0, y), (x0 + head, y + head), (x0 + head, y + t/2), (x1, y + t/2)])
    def arrow_pair(y, x0, x1, t, hw, hl):
        A = Image.new("L", (N, N), 0); da = ImageDraw.Draw(A)
        da.polygon([P(x0, y - t/2), P(x1 - hl, y - t/2), P(x1 - hl, y - hw), P(x1, y), P(x1 - hl, y + hw), P(x1 - hl, y + t/2), P(x0, y + t/2)], fill=255)
        return ImageChops.lighter(A, A.rotate(180))
    def bubble(x0, y0, x1, y1, tail=True):
        rrect(x0, y0, x1, y1, 0.16)
        if tail: poly([(x0 + 0.14, y1 - 0.10), (x0 + 0.38, y1 - 0.10), (x0 + 0.14, y1 + 0.22)])
    if name == "Compare":            # two opposed arrows in Blizzard's wide-head proportions, with a clear gap between them
        if bold:   # 5px shafts, 9px heads, on whole pixels of the 20px box
            m = arrow_pair(0.225, 0.0, 1.0, 0.25, 0.225, 0.35)
        else:
            m = arrow_pair(0.21, 0.02, 0.98, 0.20, 0.21, 0.30)
    elif name == "CompareThin":      # same with a thinner shaft (too light at 24px)
        m = arrow_pair(0.26, 0.02, 0.98, 0.15, 0.235, 0.30)
    elif name == "ComparePanels":    # two windows side by side: what the button opens
        rrect(0.02, 0.10, 0.46, 0.90, 0.06); rrect(0.54, 0.10, 0.98, 0.90, 0.06)
        d.rectangle([P(0.02, 0.26), P(0.46, 0.33)], fill=0); d.rectangle([P(0.54, 0.26), P(0.98, 0.33)], fill=0)
    elif name == "CompareHeads":     # two arrowheads pointing at each other
        poly([(0.04, 0.14), (0.46, 0.50), (0.04, 0.86)]); poly([(0.96, 0.14), (0.54, 0.50), (0.96, 0.86)])
    elif name == "CompareSingle":    # the old single arrowhead
        poly([(0.16, 0.08), (0.90, 0.50), (0.16, 0.92)])
    elif name in ("Relink", "Bubble"):
        if name == "Relink":         # square brackets, the way a link shows in chat
            t, h0, h1, wdt = 0.21, 0.02, 0.98, 0.36
            poly([(0.04, h0), (0.04 + wdt, h0), (0.04 + wdt, h0 + t), (0.04 + t, h0 + t), (0.04 + t, h1 - t), (0.04 + wdt, h1 - t), (0.04 + wdt, h1), (0.04, h1)])
            poly([(0.96, h0), (0.96 - wdt, h0), (0.96 - wdt, h0 + t), (0.96 - t, h0 + t), (0.96 - t, h1 - t), (0.96 - wdt, h1 - t), (0.96 - wdt, h1), (0.96, h1)])
        else:
            bubble(0.06, 0.12, 0.94, 0.70)
    elif name == "Whisper":          # speech bubble
        bubble(0.06, 0.12, 0.94, 0.70)
    elif name == "WhisperDots":      # speech bubble with three dots
        bubble(0.04, 0.10, 0.96, 0.72)
        for cx in (0.30, 0.50, 0.70): d.ellipse([P(cx - 0.065, 0.345), P(cx + 0.065, 0.475)], fill=0)
    elif name == "WhisperTwo":       # two overlapping bubbles: a conversation
        bubble(0.02, 0.06, 0.66, 0.52, tail=False); poly([(0.12, 0.46), (0.30, 0.46), (0.12, 0.66)])
        B = Image.new("L", (N, N), 0); db = ImageDraw.Draw(B)
        db.rounded_rectangle([P(0.36, 0.42), P(0.98, 0.88)], radius=0.14 * N, fill=255)
        db.polygon([P(0.88, 0.82), P(0.70, 0.82), P(0.88, 1.0)], fill=255)
        gap = B.filter(ImageFilter.MaxFilter(int(0.07 * N) | 1))
        m = ImageChops.subtract(m, gap); m = ImageChops.lighter(m, B)
    elif name == "Person":           # player silhouette
        d.ellipse([P(0.31, 0.06), P(0.69, 0.44)], fill=255)
        d.rounded_rectangle([P(0.10, 0.52), P(0.90, 1.30)], radius=0.26 * N, fill=255)
        d.rectangle([P(0.0, 0.92), P(1.0, 1.4)], fill=0)
    elif name == "Helmet":           # horned helmet after Blizzard's transmog icon (alternate: too busy at 24px)
        def horn(sign):
            # quadratic curve from the dome's shoulder out and up to a tip, tapering thickness
            p0, p1, p2 = (0.5 + sign*0.22, 0.40), (0.5 + sign*0.48, 0.30), (0.5 + sign*0.46, 0.02)
            pts_a, pts_b = [], []
            for i in range(13):
                u = i / 12
                x = (1-u)**2*p0[0] + 2*(1-u)*u*p1[0] + u**2*p2[0]
                y = (1-u)**2*p0[1] + 2*(1-u)*u*p1[1] + u**2*p2[1]
                dx = 2*(1-u)*(p1[0]-p0[0]) + 2*u*(p2[0]-p1[0]); dy = 2*(1-u)*(p1[1]-p0[1]) + 2*u*(p2[1]-p1[1])
                L = math.hypot(dx, dy) or 1; nx, ny = -dy/L, dx/L
                th = 0.17 * (1 - u) + 0.03 * u
                pts_a.append((x + nx*th/2, y + ny*th/2)); pts_b.append((x - nx*th/2, y - ny*th/2))
            poly(pts_a + pts_b[::-1])
        horn(-1); horn(1)
        d.ellipse([P(0.20, 0.14), P(0.80, 0.74)], fill=255)                      # dome
        d.rounded_rectangle([P(0.20, 0.44), P(0.80, 0.98)], radius=0.14 * N, fill=255)  # face plate
        d.rectangle([P(0.20, 0.44), P(0.80, 0.70)], fill=255)
        d.rounded_rectangle([P(0.28, 0.56), P(0.72, 0.68)], radius=0.03 * N, fill=0)   # eye slit
        d.rectangle([P(0.44, 0.56), P(0.56, 0.90)], fill=255)                     # nose guard (fills the slit's middle)
        d.rectangle([P(0.44, 0.68), P(0.56, 0.90)], fill=0)                       # ...and a notch below it
    elif name == "DressingRoom":     # magnifying glass: preview the item
        if bold:   # 4px ring, 5px handle
            d.ellipse([P(0.0, 0.0), P(0.75, 0.75)], fill=255)
            d.ellipse([P(0.20, 0.20), P(0.55, 0.55)], fill=0)
            d.line([P(0.62, 0.62), P(0.91, 0.91)], fill=255, width=int(0.25 * N))
            d.ellipse([P(0.80, 0.80), P(1.0, 1.0)], fill=255)
        else:
            d.ellipse([P(0.04, 0.04), P(0.68, 0.68)], fill=255)
            d.ellipse([P(0.17, 0.17), P(0.55, 0.55)], fill=0)
            d.line([P(0.60, 0.60), P(0.90, 0.90)], fill=255, width=int(0.17 * N))
            d.ellipse([P(0.82, 0.82), P(0.98, 0.98)], fill=255)
    elif name == "HelmetPixel":      # Blizzard's lootroll-icon-transmog silhouette, upscaled (too blobby at 24px)
        src = Image.open(f"{S}/dl/tm/lootroll-icon-transmog.png").convert("RGBA"); sp = src.load()
        sw, shh = src.size
        outer = Image.new("L", (sw, shh), 0); op = outer.load()
        for yy in range(shh):
            for xx in range(sw):
                if sp[xx, yy][3] > 128: op[xx, yy] = 255
        # interior dark pixels (eye slits, band) become holes
        holes = Image.new("L", (sw, shh), 0); hp = holes.load()
        for yy in range(shh):
            for xx in range(sw):
                if sp[xx, yy][3] > 128 and sum(sp[xx, yy][:3]) <= 200 and 7 <= yy <= 12 and 4 <= xx <= 15: hp[xx, yy] = 255
        sil = ImageChops.subtract(outer, holes)
        # crop to content, keep aspect, scale into the unit square with a touch of smoothing
        bb = sil.getbbox(); sil = sil.crop(bb)
        scale = N / max(sil.size)
        big = sil.resize((int(sil.width * scale), int(sil.height * scale)), Image.BICUBIC).filter(ImageFilter.GaussianBlur(0.02 * N)).point(lambda v: 255 if v > 120 else 0)
        m = Image.new("L", (N, N), 0); m.paste(big, ((N - big.width) // 2, (N - big.height) // 2))
    elif name == "Shirt":            # t-shirt (previous dressup glyph)
        poly([(0.06, 0.28), (0.30, 0.10), (0.40, 0.10), (0.50, 0.20), (0.60, 0.10), (0.70, 0.10), (0.94, 0.28),
              (0.84, 0.46), (0.76, 0.42), (0.76, 0.92), (0.24, 0.92), (0.24, 0.42), (0.16, 0.46)])
    elif name == "Capture":          # arrow down into a tray
        poly([(0.42, 0.02), (0.58, 0.02), (0.58, 0.40), (0.82, 0.40), (0.50, 0.72), (0.18, 0.40), (0.42, 0.40)])
        poly([(0.10, 0.62), (0.24, 0.62), (0.24, 0.80), (0.76, 0.80), (0.76, 0.62), (0.90, 0.62), (0.90, 0.94), (0.10, 0.94)])
    return m

# Shading, read off Blizzard's Forever arrows at 2x: diagonal gradient (pale yellow top-left to
# orange bottom-right), a bright top-left edge, and a hard near-black drop shadow down-right.
# There is no outline on the lit side.
SHADE = {
    "up":       {"tl": (253, 216, 12), "br": (198, 140, 0), "edge": (255, 255, 120)},
    "pressed":  {"tl": (126, 107, 6),  "br": (98, 70, 0),   "edge": (134, 130, 52)},
    "disabled": {"tl": (138, 138, 138), "br": (96, 96, 96), "edge": (158, 158, 158)},
}
SHADOW = (6, 0, 0)

def render_glyph(name, box, state):
    x0, y0, x1, y1 = box; size = min(x1 - x0, y1 - y0)
    m = glyph_mask(name, size)
    N = m.size[0]
    sh = SHADE[state]
    px_per_unit = SS * size / 40.0          # Blizzard's 2x glyph lives in a ~40px box; scale offsets with it
    # diagonal gradient body
    grad = Image.new("RGBA", (N, N)); gp = grad.load()
    for y in range(N):
        for x in range(N):
            t = (x + y) / (2.0 * (N - 1))
            gp[x, y] = tuple(int(sh["tl"][i] * (1 - t) + sh["br"][i] * t) for i in range(3)) + (255,)
    layer = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    # soft wide shadow, then the hard offset shadow that forms the dark lower-right edge
    soft = Image.new("RGBA", (N, N), SHADOW + (0,)); soft.putalpha(m.filter(ImageFilter.GaussianBlur(1.6 * px_per_unit)).point(lambda v: int(v * 0.55)))
    layer.alpha_composite(ImageChops.offset(soft, int(2.0 * px_per_unit), int(2.2 * px_per_unit)))
    hard = Image.new("RGBA", (N, N), SHADOW + (0,)); hard.putalpha(m.filter(ImageFilter.GaussianBlur(0.35 * px_per_unit)).point(lambda v: int(v * 0.95)))
    layer.alpha_composite(ImageChops.offset(hard, int(1.4 * px_per_unit), int(1.6 * px_per_unit)))
    # body
    fill = grad.copy(); fill.putalpha(m); layer.alpha_composite(fill)
    # bright top-left edge: glyph minus itself shifted down-right
    rim = ImageChops.subtract(m, ImageChops.offset(m, int(1.3 * px_per_unit), int(1.3 * px_per_unit)))
    rim = rim.filter(ImageFilter.GaussianBlur(0.3 * px_per_unit))
    hl = Image.new("RGBA", (N, N), sh["edge"] + (0,)); hl.putalpha(rim.point(lambda v: int(v * 0.9))); layer.alpha_composite(hl)
    layer = layer.resize((size, size), Image.LANCZOS)
    return layer, (x0 + (x1 - x0 - size) // 2, y0 + (y1 - y0 - size) // 2)

# Retail, read off Blizzard's RedButton-Exit: nothing is blurred. Gold body with a diagonal gradient,
# a 1px pale edge top-left, a 1px dark-orange edge bottom-right, and a hard 1px near-black shadow
# down-right that darkens the face for 1px more. The art is only 36x38, so any softening shows in game:
# shapes are snapped to whole texture pixels and every effect is a whole-pixel offset.
CRISP = {
    "up":       {"tl": (255, 217, 17), "br": (198, 142, 1), "edge": (255, 250, 45), "rim": (128, 92, 2), "shadow": (40, 4, 4)},
    "pressed":  {"tl": (127, 108, 8),  "br": (99, 71, 0),   "edge": (127, 124, 24), "rim": (54, 38, 0), "shadow": (5, 1, 1)},
    "disabled": {"tl": (72, 72, 72),   "br": (50, 50, 50),  "edge": (84, 84, 84),   "rim": (36, 36, 36), "shadow": (13, 13, 13)},
}
CRISP_SS = 16  # Pillow fills a polygon's far edge too, which spills 1/16 px at this supersample; cut below

def shift(m, dx, dy):
    """Move an image by whole pixels, without wrapping round."""
    out = Image.new(m.mode, m.size, 0); out.paste(m, (dx, dy)); return out

def render_glyph_crisp(name, box, state, canvas, offset):
    x0, y0, x1, y1 = box; size = min(x1 - x0, y1 - y0)
    m = glyph_mask(name, size, ss=CRISP_SS, snap=True, bold=True).resize((size, size), Image.BOX)  # coverage per pixel
    m = m.point(lambda v: 0 if v < 24 else 255 if v > 231 else v)
    gx, gy = x0 + (x1 - x0 - size) // 2 + offset[0], y0 + (y1 - y0 - size) // 2 + offset[1]
    M = Image.new("L", canvas, 0); M.paste(m, (gx, gy))
    c = CRISP[state]
    def solid(col, alpha, pct):
        im = Image.new("RGBA", canvas, col + (0,)); im.putalpha(alpha.point(lambda v: v * pct // 100)); return im
    layer = Image.new("RGBA", canvas, (0, 0, 0, 0))
    s1 = ImageChops.subtract(shift(M, 1, 1), M)                               # hard shadow
    s2 = ImageChops.subtract(ImageChops.subtract(shift(M, 2, 2), M), s1)      # face darkened beyond it
    layer.alpha_composite(solid((0, 0, 0), s2, 35))
    layer.alpha_composite(solid(c["shadow"], s1, 95))
    grad = Image.new("RGBA", canvas); gp = grad.load()
    for y in range(canvas[1]):
        for x in range(canvas[0]):
            t = min(1.0, max(0.0, ((x - gx) + (y - gy)) / (2.0 * (size - 1))))
            gp[x, y] = tuple(round(c["tl"][i] * (1 - t) + c["br"][i] * t) for i in range(3)) + (255,)
    grad.putalpha(M); layer.alpha_composite(grad)
    layer.alpha_composite(solid(c["rim"], ImageChops.subtract(M, shift(M, -1, -1)), 85))   # bottom-right edge
    layer.alpha_composite(solid(c["edge"], ImageChops.subtract(M, shift(M, 1, 1)), 90))    # top-left edge
    return layer

def compose(name, state):
    plate = Image.open(f"{D}/plate_{ {'up':'up','pressed':'pressed','disabled':'disabled'}[state] }.png").convert("RGBA")
    if style == "retail":
        out = plate.copy()
        out.alpha_composite(render_glyph_crisp(name, INNER, state, plate.size, SHIFT if state == "pressed" else (0, 0)))
        return out
    g, pos = render_glyph(name, INNER, state)
    if state == "pressed": pos = (pos[0] + SHIFT[0], pos[1] + SHIFT[1])
    out = plate.copy(); out.alpha_composite(g, pos); return out

os.makedirs(outdir, exist_ok=True)
jobs = [("Compare", "up", "CompareUp"), ("Compare", "pressed", "CompareDown"), ("Compare", "disabled", "CompareDisabled"),
        ("Whisper", "up", "WhisperUp"), ("Whisper", "pressed", "WhisperDown"),
        ("Relink", "up", "RelinkUp"), ("Relink", "pressed", "RelinkDown"),
        ("DressingRoom", "up", "DressingRoomUp"), ("DressingRoom", "pressed", "DressingRoomDown"),
        ("Capture", "up", "CaptureUp"), ("Capture", "pressed", "CaptureDown")]
tiles = []
for glyph, state, fname in jobs:
    im = compose(glyph, state); im.save(f"{outdir}/{fname}.tga"); tiles.append(im)
ref = [Image.open(f"{D}/RedButton-Exit.png").convert("RGBA"), Image.open(f"{D}/RedButton-Condense.png").convert("RGBA")]
w, h = tiles[0].size
for zoom, tag in ((3, "3x"), (1, "1x")):
    cell = w * zoom + 6
    sheet = Image.new("RGBA", (cell * (len(tiles) + len(ref)), h * zoom + 8), (40, 40, 40, 255))
    for i, im in enumerate(ref + tiles):
        sheet.alpha_composite(im.resize((w * zoom, h * zoom), Image.NEAREST if zoom > 1 else Image.LANCZOS), (i * cell + 3, 4))
    sheet.save(f"{outdir}/_preview_{tag}.png")
# in-game size preview: 24px like the Lua draws them
cell = 24 + 4
sheet = Image.new("RGBA", (cell * (len(tiles) + len(ref)), 32), (30, 30, 30, 255))
for i, im in enumerate(ref + tiles):
    sheet.alpha_composite(im.resize((24, 24), Image.LANCZOS), (i * cell + 2, 4))
sheet = sheet.resize((sheet.width * 2, sheet.height * 2), Image.NEAREST); sheet.save(f"{outdir}/_preview_24px.png")
print("wrote", len(jobs), "icons to", outdir)
