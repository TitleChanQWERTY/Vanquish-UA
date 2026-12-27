import struct


def decrypt_utf(data):
    if data[:4] == b"@UTF":
        return data
    out = bytearray(len(data))
    m = 0x655F
    for i, b in enumerate(data):
        out[i] = b ^ (m & 0xFF)
        m = (m * 0x4115) & 0xFFFFFFFF
    return bytes(out)


FMT = {0: ">B", 1: ">b", 2: ">H", 3: ">h", 4: ">I", 5: ">i", 6: ">Q", 7: ">q", 8: ">f", 9: ">d"}


def parse_utf(data):
    data = decrypt_utf(data)
    assert data[:4] == b"@UTF", data[:16]
    body = data[8:]
    rows_off, str_off, data_off, _name, ncol, row_len, nrow = struct.unpack_from(">IIIIHHI", body, 0)
    rows_off &= 0xFFFF

    def string(o):
        s = str_off + o
        return body[s:body.index(b"\0", s)].decode("utf-8", "replace")

    def value(t, p):
        if t == 0xA:
            return string(struct.unpack_from(">I", body, p)[0]), p + 4
        if t == 0xB:
            o, n = struct.unpack_from(">II", body, p)
            return body[data_off + o:data_off + o + n], p + 8
        f = FMT[t]
        return struct.unpack_from(f, body, p)[0], p + struct.calcsize(f)

    p = 24
    cols = []
    for _ in range(ncol):
        flag = body[p]
        name = string(struct.unpack_from(">I", body, p + 1)[0])
        p += 5
        const = None
        if flag & 0xF0 == 0x30:
            const, p = value(flag & 0xF, p)
        cols.append((flag & 0xF0, flag & 0xF, name, const))
    rows = []
    for r in range(nrow):
        q = rows_off + r * row_len
        row = {}
        for storage, t, name, const in cols:
            if storage == 0x50:
                row[name], q = value(t, q)
            else:
                row[name] = const
        rows.append(row)
    return rows


def chunk(f, off, magic):
    f.seek(off)
    head = f.read(16)
    assert head[:4] == magic, (magic, head)
    return parse_utf(f.read(struct.unpack("<Q", head[8:16])[0]))


def crilayla(src):
    usize, hoff = struct.unpack_from("<II", src, 8)
    out = bytearray(usize + 0x100)
    out[:0x100] = src[0x10 + hoff:0x10 + hoff + 0x100]
    pos = 0x10 + hoff - 1
    pool = 0
    left = 0

    def bits(n):
        nonlocal pos, pool, left
        while left < n:
            pool = (pool << 8) | src[pos]
            pos -= 1
            left += 8
        left -= n
        v = pool >> left
        pool &= (1 << left) - 1
        return v

    w = usize + 0xFF
    while w >= 0x100:
        if bits(1):
            back = w + bits(13) + 3
            n = 3
            for lv in (2, 3, 5):
                v = bits(lv)
                n += v
                if v != (1 << lv) - 1:
                    break
            else:
                while True:
                    v = bits(8)
                    n += v
                    if v != 255:
                        break
            for _ in range(n):
                out[w] = out[back]
                w -= 1
                back -= 1
        else:
            out[w] = bits(8)
            w -= 1
    return bytes(out)


class Overlay:
    """A file whose first bytes are replaced by toc."""

    def __init__(self, path, toc):
        self.f, self.toc, self.p = open(path, "rb"), toc, 0

    def seek(self, p):
        self.p = p

    def read(self, n):
        if self.p < len(self.toc):
            r = self.toc[self.p:self.p + n]
        else:
            self.f.seek(self.p)
            r = self.f.read(n)
        self.p += len(r)
        return r


class Cpk:
    def __init__(self, path, toc=b""):
        self.f = Overlay(path, toc)
        self.index()

    def index(self):
        self.header = chunk(self.f, 0, b"CPK ")[0]
        toc_off = self.header["TocOffset"]
        base = min(toc_off, self.header["ContentOffset"])
        self.files = []
        for i, r in enumerate(chunk(self.f, toc_off, b"TOC ")):
            name = (r["DirName"] + "/" if r["DirName"] else "") + r["FileName"]
            self.files.append((name, r["FileOffset"] + base, r["FileSize"], r["ExtractSize"], r.get("ID")))

    def read(self, entry):
        self.f.seek(entry[1])
        d = self.f.read(entry[2])
        return crilayla(d) if d[:8] == b"CRILAYLA" else d
