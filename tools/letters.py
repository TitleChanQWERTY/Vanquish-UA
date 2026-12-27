from PIL import Image, ImageDraw

SS = 4
ALPHABET = set("АБВГҐДЕЄЖЗИІЇЙКЛМНОПРСТУФХЦЧШЩЬЮЯ ")
WIDE = {"М": 1.2, "Ж": 1.35, "Щ": 1.45, "Ц": 1.08, "Ї": 0.55, "Ш": 1.4, "Ю": 1.45, "Ф": 1.3, "Д": 1.12, "А": 1.12, "І": 0.0}


def width(ch, w, s):
    return s if ch == "І" else w * WIDE.get(ch, 1.0)


def letter(ch, w, h, s):
    """Mask of one chamfered capital; w is the normal letter width, s the stroke."""
    W = width(ch, w, s)
    im = Image.new("L", (round(W * SS) + 2, round(h * SS) + 2), 0)
    d = ImageDraw.Draw(im)
    c = s * 0.55

    def poly(p, v=255):
        d.polygon([(x * SS, y * SS) for x, y in p], fill=v)

    def rect(x0, y0, x1, y1, v=255):
        poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], v)

    def box(x0, y0, x1, y1, tl=0, tr=0, br=0, bl=0, v=255):
        poly([(x0 + tl, y0), (x1 - tr, y0), (x1, y0 + tr), (x1, y1 - br), (x1 - br, y1), (x0 + bl, y1), (x0, y1 - bl), (x0, y0 + tl)], v)

    def ring(x0, y0, x1, y1, tl=c, tr=c, br=c, bl=c):
        box(x0, y0, x1, y1, tl, tr, br, bl)
        rect(x0 + s, y0 + s, x1 - s, y1 - s, 0)

    def slant(xa, ya, xb, yb, t):
        poly([(xa - t / 2, ya), (xa + t / 2, ya), (xb + t / 2, yb), (xb - t / 2, yb)])

    m = h * 0.5
    if ch == "О":
        ring(0, 0, W, h)
    elif ch == "С":
        ring(0, 0, W, h)
        rect(s, h * 0.34, W, h * 0.66, 0)
    elif ch == "П":
        rect(0, 0, s, h); rect(W - s, 0, W, h); rect(0, 0, W, s)
    elif ch == "Р":
        ring(0, 0, W, h * 0.6, 0, c, c, 0); rect(0, 0, s, h)
    elif ch == "Я":
        ring(0, 0, W, h * 0.58, c, 0, 0, c); rect(W - s, 0, W, h)
        slant(W * 0.55, h * 0.52, s * 0.6, h, s * 1.15)
    elif ch == "Б":
        ring(0, h * 0.41, W, h, 0, c, c, 0); rect(0, 0, s, h); rect(0, 0, W * 0.92, s)
    elif ch == "В":
        ring(0, 0, W * 0.96, m + s / 2, 0, c, c * 0.7, 0); ring(0, m - s / 2, W, h, 0, c * 0.7, c, 0)
    elif ch == "Г":
        rect(0, 0, s, h); rect(0, 0, W, s)
    elif ch == "Е":
        rect(0, 0, s, h)
        for y in (0, m - s / 2, h - s):
            rect(0, y, W if y != m - s / 2 else W * 0.88, y + s)
    elif ch == "Н":
        rect(0, 0, s, h); rect(W - s, 0, W, h); rect(0, m - s / 2, W, m + s / 2)
    elif ch == "И":
        rect(0, 0, s, h); rect(W - s, 0, W, h)
        poly([(s * 0.4, h), (s * 0.4, h * 0.72), (W - s * 0.4, 0), (W - s * 0.4, h * 0.28)])
    elif ch == "І":
        rect(0, 0, s, h)
    elif ch == "К":
        rect(0, 0, s, h)
        slant(W - s * 0.6, 0, s * 1.0, m * 1.05, s * 1.15); slant(s * 1.0, m * 0.95, W - s * 0.55, h, s * 1.15)
    elif ch == "Л":
        box(W * 0.16, 0, W, s); rect(W - s, 0, W, h)
        poly([(W * 0.16, 0), (W * 0.16 + s, 0), (W * 0.10 + s, h - c), (s * 0.7, h), (0, h), (0, h - s), (W * 0.06, h - s * 1.2)])
    elif ch == "Д":
        b = h * 0.86
        poly([(W * 0.24, 0), (W * 0.86, 0), (W * 0.86, b), (W * 0.86 - s, b), (W * 0.86 - s, s), (W * 0.24 + s * 0.9, s), (W * 0.12 + s, b), (W * 0.1, b)])
        rect(0, b - s, W, b); rect(0, b - s, s * 0.85, h); rect(W - s * 0.85, b - s, W, h)
    elif ch == "М":
        rect(0, 0, s, h); rect(W - s, 0, W, h)
        poly([(0, 0), (s, 0), (W / 2 + s * 0.45, h * 0.72), (W / 2 - s * 0.45, h * 0.72)])
        poly([(W, 0), (W - s, 0), (W / 2 - s * 0.45, h * 0.72), (W / 2 + s * 0.45, h * 0.72)])
    elif ch == "А":
        a = s * 0.62
        poly([(0, h), (W / 2 - a, 0), (W / 2 + a, 0), (W, h), (W - s * 1.08, h), (W / 2, h * 0.2), (s * 1.08, h)])
        rect(W * 0.24, h * 0.64, W * 0.76, h * 0.64 + s)
    elif ch == "Т":
        rect(0, 0, W, s); rect(W / 2 - s / 2, 0, W / 2 + s / 2, h)
    elif ch == "У":
        slant(s * 0.55, 0, W * 0.52, h * 0.66, s * 1.1); slant(W - s * 0.55, 0, W * 0.3, h, s * 1.1)
    elif ch == "З":
        ring(0, 0, W * 0.97, m + s / 2, c, c, c * 0.7, 0); ring(0, m - s / 2, W, h, 0, c * 0.7, c, c)
        rect(0, h * 0.27, s, h * 0.73, 0); rect(0, m - s / 2, W * 0.25, m + s / 2, 0)
    elif ch == "Ш":
        rect(0, 0, s, h); rect(W - s, 0, W, h); rect(W / 2 - s / 2, 0, W / 2 + s / 2, h); rect(0, h - s, W, h)
    elif ch == "Ю":
        ring(W - w * 0.98, 0, W, h); rect(0, 0, s, h); rect(0, m - s / 2, W - w * 0.98 + s * 0.5, m + s / 2)
    elif ch == "Ф":
        ring(0, h * 0.13, W, h * 0.79); rect(W / 2 - s / 2, 0, W / 2 + s / 2, h)
    elif ch == "Ґ":
        t = h * 0.14
        rect(0, t, s, h); rect(0, t, W, t + s); rect(W - s * 0.85, 0, W, t + s)
    elif ch == "Ж":
        rect(W / 2 - s / 2, 0, W / 2 + s / 2, h)
        for k in (-1, 1):
            slant(W / 2 + k * (W / 2 - s * 0.6), 0, W / 2 + k * s * 0.5, m * 1.05, s * 1.1)
            slant(W / 2 + k * s * 0.5, m * 0.95, W / 2 + k * (W / 2 - s * 0.55), h, s * 1.1)
    elif ch == "Є":
        ring(0, 0, W, h)
        rect(s, h * 0.34, W, h * 0.66, 0); rect(0, m - s / 2, W * 0.78, m + s / 2)
    elif ch == "Ї":
        rect(W / 2 - s / 2, h * 0.27, W / 2 + s / 2, h); rect(0, 0, s * 0.95, s); rect(W - s * 0.95, 0, W, s)
    elif ch == "Й":
        t = h * 0.24
        rect(0, t, s, h); rect(W - s, t, W, h); rect(W * 0.28, 0, W * 0.72, s * 0.75)
        poly([(s * 0.4, h), (s * 0.4, h * 0.78), (W - s * 0.4, t), (W - s * 0.4, h * 0.46)])
    elif ch == "Х":
        slant(s * 0.55, 0, W - s * 0.55, h, s * 1.12); slant(W - s * 0.55, 0, s * 0.55, h, s * 1.12)
    elif ch == "Ц":
        b = h * 0.88
        rect(0, 0, s, b); rect(W * 0.86 - s, 0, W * 0.86, b); rect(0, b - s, W, b); rect(W - s * 0.85, b - s, W, h)
    elif ch == "Ч":
        box(0, 0, W, h * 0.56, 0, 0, 0, c); rect(s, 0, W - s, h * 0.56 - s, 0); rect(W - s, 0, W, h)
    elif ch == "Щ":
        b, V = h * 0.88, W * 0.9
        rect(0, 0, s, b); rect(V - s, 0, V, b); rect(V / 2 - s / 2, 0, V / 2 + s / 2, b); rect(0, b - s, W, b); rect(W - s * 0.85, b - s, W, h)
    elif ch == "Ь":
        ring(0, h * 0.41, W, h, 0, c, c, 0); rect(0, 0, s, h)
    return im


def word(size, text, box):
    """Mask (L, size) with the word justified to box=(x0, y0, x1, y1)."""
    x0, y0, x1, y1 = box
    h = y1 - y0
    w, s = h * 0.58, h * 0.178
    n = len(text)
    units = sum(0.6 if ch == " " else WIDE.get(ch, 1.0) for ch in text)
    bars = text.count("І")
    span = x1 - x0
    while True:
        s = min(h * 0.178, w * 0.34)
        ink = units * w + bars * s
        gap = (span - ink) / max(1, n - 1)
        if gap >= w * 0.2 or w < 6:
            break
        w -= 0.25
    big = Image.new("L", (size[0] * SS, size[1] * SS), 0)
    x = float(x0)
    for ch in text:
        if ch == " ":
            x += w * 0.6 + gap
            continue
        g = letter(ch, w, h, s)
        big.paste(255, (round(x * SS), round(y0 * SS)), g)
        x += width(ch, w, s) + gap
    return big.resize(size, Image.BOX)
