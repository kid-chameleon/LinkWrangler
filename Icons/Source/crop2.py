import re, sys
sys.path.insert(0, sys.argv[1]); from blp import load_blp
S, blpfile, atlasfile, outdir = sys.argv[1:5]
from PIL import Image
im = load_blp(blpfile); W, H = im.size; print("sheet", im.size)
names = []
for line in open(atlasfile):
    m = re.match(r'\s*\["([^"]+)"\] = \{(\d+), (\d+), ([\d.]+), ([\d.]+), ([\d.]+), ([\d.]+)', line)
    if m:
        name = m.group(1); l, r, t, b = map(float, m.groups()[3:])
        tile = im.crop((round(l*W), round(t*H), round(r*W), round(b*H))); tile.save(f"{outdir}/{name}.png"); names.append(name); print(name, tile.size)
cell = 64*2+8
sheet = Image.new("RGBA", (cell*len(names), 64*2+8), (40,40,40,255))
for i, n in enumerate(names):
    t = Image.open(f"{outdir}/{n}.png"); sheet.alpha_composite(t.resize((t.width*2, t.height*2), Image.NEAREST), (i*cell+4, 4))
sheet.save(f"{outdir}/contact.png")
