import struct


def layout(d):
    assert d[:4] == b"BXM\0"
    nodes, count, size = struct.unpack_from(">HHI", d, 8)
    table = 16 + 8 * nodes
    return table, count, table + 4 * count, size


def values(d):
    """[(name, value)] in table order; value is None when absent."""
    table, count, base, _ = layout(d)
    text = lambda o: None if o == 0xFFFF else d[base + o:d.index(b"\0", base + o)]
    return [tuple(text(o) for o in struct.unpack_from(">HH", d, table + 4 * i)) for i in range(count)]


def replace(d, tr):
    """Swap values found in tr ({bytes: bytes}); strings may change length."""
    table, count, base, size = layout(d)
    refs = [struct.unpack_from(">HH", d, table + 4 * i) for i in range(count)]
    is_value = {v for _, v in refs}
    pool, moved, o = bytearray(), {0xFFFF: 0xFFFF}, 0
    while o < size:
        end = d.index(b"\0", base + o) - base
        s = d[base + o:base + end]
        moved[o] = len(pool)
        pool += (tr.get(s, s) if o in is_value else s) + b"\0"
        o = end + 1
    out = bytearray(d[:base])
    struct.pack_into(">I", out, 12, len(pool))
    for i, (n, v) in enumerate(refs):
        struct.pack_into(">HH", out, table + 4 * i, moved[n], moved[v])
    return bytes(out + pool) + d[base + size:]
