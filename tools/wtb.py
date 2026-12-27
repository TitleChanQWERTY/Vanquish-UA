import io, struct
from PIL import Image


def textures(d):
    magic, ver, n, oo, so, fo, io_, _ = struct.unpack_from("<4s7I", d, 0)
    out = []
    for i in range(n):
        o, s = struct.unpack_from("<I", d, oo + 4 * i)[0], struct.unpack_from("<I", d, so + 4 * i)[0]
        fl = struct.unpack_from("<I", d, fo + 4 * i)[0]
        tid = struct.unpack_from("<I", d, io_ + 4 * i)[0] if io_ else None
        out.append((o, s, fl, tid))
    return out


def image(d, t):
    return Image.open(io.BytesIO(d[t[0]:t[0] + t[1]]))
