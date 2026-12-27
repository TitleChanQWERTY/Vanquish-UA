import struct


def unpack(d):
    if d[:4] != b"DAT\0":
        return None
    n, offs, exts, names, sizes = struct.unpack_from("<5I", d, 4)
    ln = struct.unpack_from("<I", d, names)[0]
    out = []
    for i in range(n):
        o = struct.unpack_from("<I", d, offs + 4 * i)[0]
        s = struct.unpack_from("<I", d, sizes + 4 * i)[0]
        nm = d[names + 4 + ln * i:names + 4 + ln * (i + 1)].split(b"\0")[0].decode()
        out.append((nm, d[o:o + s]))
    return out
