import struct


def repack(d, repl):
    """Replace inner files by name, keeping the original header and alignment."""
    _, n, oo, _, no, so = struct.unpack_from("<6I", d, 0)
    offs = list(struct.unpack_from("<%dI" % n, d, oo))
    sizes = list(struct.unpack_from("<%dI" % n, d, so))
    ln = struct.unpack_from("<I", d, no)[0]
    names = [d[no + 4 + ln * i:no + 4 + ln * (i + 1)].split(b"\0")[0].decode() for i in range(n)]
    align = next(a for a in (0x1000, 0x80, 0x40, 0x20, 0x10) if all(o % a == 0 for o in offs))
    align = min(align, 0x1000)
    out = bytearray(d[:min(offs)])
    missing = set(repl) - set(names)
    assert not missing, missing
    for i in range(n):
        b = repl.get(names[i], d[offs[i]:offs[i] + sizes[i]])
        out += b"\0" * (-len(out) % align)
        struct.pack_into("<I", out, oo + 4 * i, len(out))
        struct.pack_into("<I", out, so + 4 * i, len(b))
        out += b
    out += b"\0" * (-len(out) % 0x1000)
    return bytes(out)
