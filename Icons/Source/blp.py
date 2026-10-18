import struct
from PIL import Image
def load_blp(path):
    d = open(path, "rb").read()
    magic, typ, comp, adepth, aenc, mips, w, h = struct.unpack_from("<4sIBBBBII", d, 0)
    offs = struct.unpack_from("<16I", d, 20); sizes = struct.unpack_from("<16I", d, 84)
    assert magic == b"BLP2" and comp == 3, (magic, comp, adepth, aenc)
    raw = d[offs[0]:offs[0]+sizes[0]]
    return Image.frombytes("RGBA", (w, h), raw, "raw", "BGRA")
