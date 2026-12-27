import io, struct
from PIL import Image


def dxt5(im):
    b = io.BytesIO()
    im.save(b, "DDS", pixel_format="DXT5")
    return b.getvalue()[128:]


def wtb_with(d, im):
    """Single-texture wtb: same header, new DXT5 image."""
    o = struct.unpack_from("<I", d, struct.unpack_from("<I", d, 12)[0])[0]
    out = bytearray(d[:o + 128])
    w, h = im.size
    data = dxt5(im)
    assert len(data) == w * h
    struct.pack_into("<I", out, struct.unpack_from("<I", d, 16)[0], len(data) + 128)
    struct.pack_into("<III", out, o + 12, h, w, w * h)
    return bytes(out) + data


def pack(items, w, h):
    """Shelf packing on a 4px grid; items: {key: image}. Returns positions or None."""
    pos = {}
    x = y = row = 0
    for k, im in sorted(items.items(), key=lambda t: (-t[1].height, -t[1].width, t[0])):
        cw, ch = (im.width + 3) & ~3, (im.height + 3) & ~3
        if x + cw > w:
            x = 0
            y += row
            row = 0
        if y + ch > h:
            return None
        pos[k] = (x, y)
        x += cw
        row = max(row, ch)
    return pos


def atlas(items):
    for w, h in ((64, 64), (128, 64), (128, 128), (256, 128), (256, 256), (512, 256), (512, 512), (1024, 512), (1024, 1024)):
        p = pack(items, w, h)
        if p is not None:
            im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            for k, (x, y) in p.items():
                im.paste(items[k], (x, y))
            return im, p
    raise ValueError("atlas overflow")
