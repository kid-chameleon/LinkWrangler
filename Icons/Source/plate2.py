# Glyph-free plates: per-pixel median of four Blizzard buttons, then smooth the inner face
# (where glyphs live) so residual glyph outlines vanish. Bevel/border pixels are kept verbatim.
import sys
from PIL import Image, ImageFilter, ImageDraw
S, style = sys.argv[1:3]
D = f"{S}/dl/{style}"
INNER = {"forever": ((12, 12, 52, 52), 7), "retail": ((4, 3, 32, 32), 11)}[style]  # box, corner radius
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
for k, names in sets.items():
    p = smooth_inner(median_composite(names)); p.save(f"{D}/plate_{k}.png")
w, h = p.size
prev = Image.new("RGBA", ((w*3+8)*5, h*3+8), (40,40,40,255))
for i, im in enumerate([Image.open(f"{D}/RedButton-Exit.png").convert("RGBA"), Image.open(f"{D}/plate_up.png"), Image.open(f"{D}/plate_pressed.png"), Image.open(f"{D}/plate_disabled.png"), Image.open(f"{D}/RedButton-Exit-Disabled.png").convert("RGBA")]):
    prev.alpha_composite(im.resize((w*3, h*3), Image.NEAREST), (i*(w*3+8)+4, 4))
prev.save(f"{D}/plate_preview.png"); print(style, "plates", (w, h))
