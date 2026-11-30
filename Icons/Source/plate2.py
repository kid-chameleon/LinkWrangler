# Glyph-free plates built from four Blizzard buttons.
# Forever: per-pixel median, then smooth the inner face (where glyphs live) so residual glyph
# outlines vanish. Bevel/border pixels are kept verbatim.
# Retail: the 36x38 art is too small for any smoothing to go unnoticed in game, so each pixel is
# taken only from the buttons whose glyph does not cover it (see retail_plates).
import sys
from PIL import Image, ImageFilter, ImageDraw, ImageChops
S, style = sys.argv[1:3]
D = f"{S}/dl/{style}"
INNER = {"forever": ((12, 12, 52, 52), 7)}.get(style)  # box, corner radius (Forever smoothing only)
sets = {
 "up":       ["RedButton-Exit", "RedButton-Condense", "RedButton-Expand", "RedButton-MiniCondense"],
 "pressed":  ["RedButton-exit-pressed", "RedButton-Condense-Pressed", "RedButton-Expand-Pressed", "RedButton-MiniCondense-pressed"],
 "disabled": ["RedButton-Exit-Disabled", "RedButton-Condense-disabled", "RedButton-Expand-Disabled", "RedButton-MiniCondense-disabled"],
}
def median_composite(names):
    ims = [Image.open(f"{D}/{n}.png").convert("RGBA") for n in names]
    # the Expand arrow sits on the main diagonal like one arm of the X; its mirror image gives a
    # fifth sample on the other diagonal, so no pixel has more than two contaminated samples
    ims.append(ims[2].transpose(Image.FLIP_LEFT_RIGHT))
    w, h = ims[0].size; px = [im.load() for im in ims]
    out = Image.new("RGBA", (w, h)); o = out.load()
    for y in range(h):
        for x in range(w):
            o[x, y] = tuple(sorted(p[x, y][c] for p in px)[2] for c in range(4))  # true median of 5
    return out
def smooth_inner(im):
    """Inside the inner face, run a vertical then a horizontal 1-D median (restricted to the face),
    which erases any glyph feature thinner than the window, then a light blur. Bevel stays verbatim."""
    w, h = im.size
    box, rad = INNER
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle(box, radius=rad, fill=255)
    mk = mask.load()
    win = max(5, int((box[2] - box[0]) * 0.45) | 1)
    src = im.copy(); px = src.load()
    def run(vertical):
        out = src.copy(); o = out.load()
        for y in range(h):
            for x in range(w):
                if not mk[x, y]: continue
                vals = []
                for d in range(-win // 2 + 1, win // 2 + 1):
                    xx, yy = (x, y + d) if vertical else (x + d, y)
                    if 0 <= xx < w and 0 <= yy < h and mk[xx, yy]: vals.append(px[xx, yy])
                o[x, y] = tuple(sorted(v[c] for v in vals)[len(vals) // 2] for c in range(4))
        return out
    src = run(True); px = src.load()
    src = run(False); px = src.load()
    # the centre is covered by every source glyph, so fill it row-wise from the (now clean) sides
    o = px
    cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2 + 1
    RX, RY = (box[2] - box[0]) * 0.34, (box[3] - box[1]) * 0.40
    for y in range(h):
        dy = (y - cy) / RY
        if abs(dy) >= 1: continue
        half = RX * (1 - dy * dy) ** 0.5
        xl, xr = int(cx - half) - 1, int(cx + half) + 1
        if xl < 0 or xr >= w or not (mk[xl, y] and mk[xr, y]): continue
        a, b2 = o[xl, y], o[xr, y]
        for x in range(xl + 1, xr):
            t = (x - xl) / (xr - xl)
            o[x, y] = tuple(int(a[c] * (1 - t) + b2[c] * t) for c in range(4))
    # last pass: any face pixel still yellowish (G well above B, unlike the red face) is glyph residue;
    # replace it by the nearest clean pixels above and below
    for x in range(w):
        for y in range(h):
            if mk[x, y] and o[x, y][3] > 0 and (o[x, y][1] - o[x, y][2]) > 20 and o[x, y][1] > 30:
                up = dn = None
                for d in range(1, h):
                    if up is None and y - d >= 0 and mk[x, y - d] and (o[x, y - d][1] - o[x, y - d][2]) <= 20: up = o[x, y - d]
                    if dn is None and y + d < h and mk[x, y + d] and (o[x, y + d][1] - o[x, y + d][2]) <= 20: dn = o[x, y + d]
                    if up and dn: break
                ref = [v for v in (up, dn) if v]
                if ref: o[x, y] = tuple(sum(v[c] for v in ref) // len(ref) for c in range(4))
    mask_soft = mask.filter(ImageFilter.GaussianBlur(1.0))
    inner = src.filter(ImageFilter.GaussianBlur(0.9))
    return Image.composite(inner, im, mask_soft)

def shift(m, dx, dy):
    """Move an image by whole pixels, without wrapping round."""
    out = Image.new(m.mode, m.size, 0); out.paste(m, (dx, dy)); return out
RETAIL_FACE = (5, 5, 31, 31)  # the red face plus the black rim right and below, where pressed glyphs (2px lower) cast shadow
def in_face(x, y):
    return RETAIL_FACE[0] <= x <= RETAIL_FACE[2] and RETAIL_FACE[1] <= y <= RETAIL_FACE[3]
def glyph_cover(im):
    """Where a Blizzard glyph is: its gold (also the pressed button's dark gold), plus its 2px drop
    shadow down-right, grown 1px all round for the anti-aliased edge. Limited to the face, so the
    rim and bevel always come straight from Blizzard's buttons."""
    w, h = im.size; px = im.load()
    m = Image.new("L", (w, h), 0); mp = m.load()
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a and g - b > 30 and g > 30: mp[x, y] = 255
    grown = m
    for d in range(1, 3): grown = ImageChops.lighter(grown, shift(m, d, d))
    return clip_face(grown.filter(ImageFilter.MaxFilter(3)))
def clip_face(m):
    face = Image.new("L", m.size, 0); ImageDraw.Draw(face).rectangle(RETAIL_FACE, fill=255)
    return ImageChops.multiply(m, face)
def clean_composite(names, covers):
    """Each pixel is the median of the buttons whose glyph doesn't cover it. MiniCondense's glyph sits
    low, so it supplies the centre the other three cover. The band low on the face that every glyph
    covers is interpolated (see fill_holes). Everything else, bevel included, is Blizzard's own pixel."""
    ims = [Image.open(f"{D}/{n}.png").convert("RGBA") for n in names]
    w, h = ims[0].size; px = [im.load() for im in ims]; cv = [c.load() for c in covers]
    out = Image.new("RGBA", (w, h)); o = out.load(); holes = set()
    for y in range(h):
        for x in range(w):
            vals = [p[x, y] for p, c in zip(px, cv) if not c[x, y]]
            if not vals: holes.add((x, y)); continue
            mid = []
            for c in range(4):
                s = sorted(v[c] for v in vals); n = len(s)
                mid.append(s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2] + 1) // 2)
            o[x, y] = tuple(mid)
    print(f"  {len(holes)} pixel(s) covered by every glyph, interpolated")
    fill_holes(o, holes)
    return out
def fill_holes(o, holes):
    """The face is a smooth gradient, so a hole pixel is the blend of a linear interpolation along its
    row and one along its column, each between the nearest clean face pixels, the shorter span
    weighted more."""
    def span(x, y, dx, dy):
        a = b = None
        for s, step in ((-1, "a"), (1, "b")):
            px_, py_ = x, y
            while True:
                px_ += dx * s; py_ += dy * s
                if not in_face(px_, py_): break
                if (px_, py_) not in holes:
                    if step == "a": a = (px_, py_)
                    else: b = (px_, py_)
                    break
        if not (a and b): return None
        t = (abs(x - a[0]) + abs(y - a[1])) / (abs(b[0] - a[0]) + abs(b[1] - a[1]))
        return tuple(o[a][c] * (1 - t) + o[b][c] * t for c in range(4)), abs(b[0] - a[0]) + abs(b[1] - a[1])
    clean = [(x, y) for y in range(RETAIL_FACE[1], RETAIL_FACE[3] + 1) for x in range(RETAIL_FACE[0], RETAIL_FACE[2] + 1) if (x, y) not in holes]
    filled = {}
    for x, y in holes:
        found = [r for r in (span(x, y, 1, 0), span(x, y, 0, 1)) if r]
        if not found:  # hole runs to the face edge in both directions: nearest clean pixel
            nx, ny = min(clean, key=lambda p: (p[0] - x) ** 2 + (p[1] - y) ** 2)
            found = [(o[nx, ny], 1)]
        wsum = sum(1 / n for _, n in found)
        filled[(x, y)] = tuple(round(sum(v[c] / n for v, n in found) / wsum) for c in range(4))
    for k, v in filled.items(): o[k] = v
    # neighbouring columns interpolate between different end pixels, which leaves faint streaks:
    # soften them with a few 3x3 means over the interpolated pixels only
    for _ in range(3):
        smooth = {}
        for x, y in holes:
            nb = [o[x + dx, y + dy] for dx in (-1, 0, 1) for dy in (-1, 0, 1) if in_face(x + dx, y + dy)]
            smooth[(x, y)] = tuple(round(sum(v[c] for v in nb) / len(nb)) for c in range(4))
        for k, v in smooth.items(): o[k] = v
def retail_plates():
    up = [glyph_cover(Image.open(f"{D}/{n}.png").convert("RGBA")) for n in sets["up"]]
    # pressed glyphs sit 2px down-right of the up ones; take both the detected gold and the moved up cover
    pressed = [ImageChops.lighter(glyph_cover(Image.open(f"{D}/{n}.png").convert("RGBA")), shift(u, 2, 2))
               for n, u in zip(sets["pressed"], up)]
    # disabled glyphs are grey, so colour can't find them: they sit where the up ones do
    disabled = [clip_face(u.filter(ImageFilter.MaxFilter(3))) for u in up]
    return {k: clean_composite(sets[k], cov) for k, cov in (("up", up), ("pressed", pressed), ("disabled", disabled))}

plates = retail_plates() if style == "retail" else {k: smooth_inner(median_composite(names)) for k, names in sets.items()}
for k, p in plates.items(): p.save(f"{D}/plate_{k}.png")
w, h = p.size
prev = Image.new("RGBA", ((w*3+8)*5, h*3+8), (40,40,40,255))
for i, im in enumerate([Image.open(f"{D}/RedButton-Exit.png").convert("RGBA"), Image.open(f"{D}/plate_up.png"), Image.open(f"{D}/plate_pressed.png"), Image.open(f"{D}/plate_disabled.png"), Image.open(f"{D}/RedButton-Exit-Disabled.png").convert("RGBA")]):
    prev.alpha_composite(im.resize((w*3, h*3), Image.NEAREST), (i*(w*3+8)+4, 4))
prev.save(f"{D}/plate_preview.png"); print(style, "plates", (w, h))
