import struct


def u(fmt, d, o):
    return struct.unpack_from("<" + fmt, d, o)


class Mcd:
    def __init__(self, d, common=None):
        h = u("10I", d, 0)
        self.header = h
        mo, mc, so, sc, go, gc, fo, fc, eo, ec = h
        self.symbols = [u("HHI", d, so + 8 * i) for i in range(sc)]
        self.char = {g: (f, chr(c)) for f, c, g in self.symbols}
        self.glyphs = [u("I9f", d, go + 40 * i) for i in range(gc)]
        self.fonts = [u("I4f", d, fo + 20 * i) for i in range(fc)]
        self.events = {}
        for i in range(ec):
            hsh, idx = u("II", d, eo + 8 * i)
            self.events[idx] = hsh
        self.common = common
        self.messages = []
        for i in range(mc):
            po, pc, seq, hsh = u("4I", d, mo + 16 * i)
            paras = []
            for p in range(pc):
                para = u("5I", d, po + 20 * p)
                lo, lc, below, font, f4 = para
                lines = []
                for l in range(lc):
                    line = u("6I", d, lo + 24 * l)
                    codes = []
                    q = line[0]
                    while True:
                        c = u("H", d, q)[0]
                        q += 2
                        codes.append(c)
                        if c == 0x8000:
                            break
                        if c & 0x8000:
                            codes.append(u("H", d, q)[0])
                            q += 2
                    lines.append((codes, line))
                paras.append((para, lines))
            self.messages.append((seq, hsh, paras))

    def decode(self, codes):
        out = []
        i = 0
        while i < len(codes):
            c = codes[i]
            i += 1
            if c == 0x8000:
                continue
            if c == 0x8001:
                out.append(" ")
                i += 1
            elif c & 0x8000:
                a = codes[i] if i < len(codes) else 0
                i += 1
                out.append("<%04X:%04X>" % (c, a))
            elif c & 0x4000:
                k = c & 0x3FFF
                out.append(self.common.char[k][1] if self.common and k in self.common.char else "{%d}" % k)
            else:
                out.append(self.char[c][1] if c in self.char else "[%d]" % c)
        return "".join(out)

    def texts(self):
        for seq, hsh, paras in self.messages:
            yield seq, hsh, [[self.decode(t) for t, _ in lines] for _, lines in paras]


def vis_count(codes):
    n = i = 0
    while codes[i] != 0x8000:
        i += 2 if codes[i] & 0x8000 else 1
        n += 1
    return n


def build(messages, symbols, glyphs, fonts):
    """messages: [(seq, hash, [(variant, font, [(codes, justify)])])]"""
    P = struct.pack
    text = bytearray()
    ptr = []
    for _, _, paras in messages:
        for _, _, lines in paras:
            for codes, _ in lines:
                ptr.append(0x28 + len(text))
                text += P("<%dH" % len(codes), *codes)
    text += b"\0" * (-len(text) % 4)
    mo = 0x28 + len(text)
    body = bytearray()
    head = bytearray()
    pos = mo + 16 * len(messages)
    k = 0
    for seq, hsh, paras in messages:
        head += P("<4I", pos, len(paras), seq, hsh)
        lpos = pos + 20 * len(paras)
        pb, lb = bytearray(), bytearray()
        for variant, font, lines in paras:
            start = 0
            lo = lpos + len(lb)
            for codes, just in lines:
                n = vis_count(codes)
                lb += P("<6I", ptr[k], start, n, n + 1, 0xFFFFFFFF, just)
                start += n
                k += 1
            pb += P("<5I", lo, len(lines), variant, start, font)
        body += pb + lb
        pos += len(pb) + len(lb)
    out = bytes(text + head + body)
    so = 0x28 + len(out)
    sb = b"".join(P("<HHI", *s) for s in symbols)
    gb = b"".join(P("<I9f", *g) for g in glyphs)
    fb = b"".join(P("<I4f", *f) for f in fonts)
    ev = b"".join(P("<II", h, i) for h, i in sorted((m[1], i) for i, m in enumerate(messages)))
    go = so + len(sb)
    fo = go + len(gb)
    eo = fo + len(fb)
    hdr = P("<10I", mo, len(messages), so if symbols else 0, len(symbols), go if symbols else 0, len(glyphs),
            fo, len(fonts), eo, len(messages))
    return hdr + out + sb + gb + fb + ev


def to_messages(m):
    return [(s, h, [(p[2], p[4], [(c, l[5]) for c, l in ls]) for p, ls in ps]) for s, h, ps in m.messages]
