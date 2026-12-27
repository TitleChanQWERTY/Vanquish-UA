import struct


def parse(d):
    so, ho, n = struct.unpack_from("<3I", d, 0)
    items = [struct.unpack_from("<II", d, so + 8 * i) for i in range(n)]
    hashes = [struct.unpack_from("<II", d, ho + 8 * i) for i in range(n)]
    return [d[o:o + l] for o, l in items], hashes


def build(strings, hashes):
    n = len(strings)
    so, ho = 12, 12 + 8 * n
    pos = ho + 8 * n
    a = b = b""
    for s in strings:
        a += struct.pack("<II", pos, len(s))
        b += s
        pos += len(s)
    return struct.pack("<3I", so, ho, n) + a + b"".join(struct.pack("<II", *h) for h in hashes) + b
