import struct


def sprites(d):
    nt, ns, so, _ = struct.unpack_from("<4I", d, 0)
    out = []
    for i in range(ns):
        o = so + 0x60 * i
        name = d[o:o + 64].split(b"\0")[0].decode("latin1")
        h, tex, x, y, w, hh, iw, ih = struct.unpack_from("<2I6f", d, o + 64)
        out.append((name, h, tex, x, y, w, hh, round(1 / iw) if iw else 0, round(1 / ih) if ih else 0))
    return out
