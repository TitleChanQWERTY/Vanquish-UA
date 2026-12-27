import struct

SLOTS = 0x170 // 4


def slots(d):
    return list(struct.unpack_from("<%dI" % SLOTS, d, 0))


def message_slots(d):
    """Header is [flag] + groups of six offsets: bgm, mes, mcd, wtb, bxm, extra."""
    h = slots(d)
    return [i for i in range(3, SLOTS, 6) if h[i]]


def rebuild(d, new):
    """new: {slot: mcd bytes}. Sections keep their order; later ones shift."""
    h = slots(d)
    secs = sorted((o, i) for i, o in enumerate(h) if i and o)
    out = bytearray(d[:4 * SLOTS])
    for k, (o, i) in enumerate(secs):
        end = secs[k + 1][0] if k + 1 < len(secs) else len(d)
        body = new[i] if i in new else d[o:end]
        if i not in new and k + 1 < len(secs) and secs[k + 1][1] % 6 == 4:
            body = body.rstrip(b"\0")
            body += b"\0" * (-len(body) % 4)
        out += b"\0" * (-len(out) % (0x1000 if i % 6 == 4 else 16))
        struct.pack_into("<I", out, 4 * i, len(out))
        out += body
    out += b"\0" * (-len(out) % 0x1000)
    return bytes(out)
