# Icon generator

`Icons/Forever` and `Icons/Retail` are LinkWrangler's own buttons (compare, whisper, relink,
dressup, capture) drawn on Blizzard's red button plate, so they sit next to the `RedButton-*`
atlases that the close and minimize buttons use on those clients. The top-level `Icons/*.tga`
are the old gold-ring icons, still used on clients without the atlases (Classic Era, Anniversary).

The plate is taken from Blizzard's own buttons, with the glyph removed, so the art is only as
good as the source textures. Regenerate after Blizzard changes the red button art.

Requirements: Python 3 with Pillow, `curl`.

```sh
WORK=/tmp/lwicons; mkdir -p $WORK/dl/forever $WORK/dl/retail $WORK/out
# 1. Fetch the 2x atlas sheets (file data IDs from BlizzardInterfaceResources AtlasInfo.lua:
#    "interface/buttons/redbuttons2xc60" on the forever branch, "interface/buttons/redbutton2x" on live)
curl -L -o $WORK/dl/redbuttons2xc60.blp "https://wago.tools/api/casc/8107305?version=<forever build>"
curl -L -o $WORK/dl/redbutton2x_retail.blp "https://wago.tools/api/casc/4698972?version=<retail build>"
# 2. Crop each RedButton-* atlas out of the sheet (atlas coordinates in atlas_*_2x.txt)
python3 crop2.py $WORK $WORK/dl/redbuttons2xc60.blp atlas_forever_2x.txt $WORK/dl/forever
python3 crop2.py $WORK $WORK/dl/redbutton2x_retail.blp atlas_retail_2x.txt $WORK/dl/retail
# 3. Build glyph-free plates (up / pressed / disabled)
python3 plate2.py $WORK forever && python3 plate2.py $WORK retail
# 4. Draw the glyphs and write the TGAs (+ _preview_*.png contact sheets)
python3 icons.py $WORK forever $WORK/out/forever && python3 icons.py $WORK retail $WORK/out/retail
cp $WORK/out/forever/*.tga ../Forever/ && cp $WORK/out/retail/*.tga ../Retail/
```

`blp.py` decodes the uncompressed BLP2 sheets these atlases ship in (Pillow only reads the
palettised and DXT variants). Glyph shapes live in `icons.py` (`glyph_mask`), drawn in a unit
square and scaled to the plate's inner face; colours are sampled from the Exit button's glyph.
