import re
from PIL import Image, ImageDraw, ImageFont
import game, wtb
from mcd import Mcd

WF = "C:/Windows/Fonts/"
UK = "АБВГҐДЕЄЖЗИІЇЙКЛМНОПРСТУФХЦЧШЩЬЮЯабвгґдеєжзиіїйклмнопрстуфхцчшщьюя"
SAME = dict(zip("АВЕІКМНОРСТХЇаеіорсухї", "ABEIKMHOPCTXÏaeiopcyxï"))
#      file, variation, cap height, baseline, cell height, left pad, right pad, spacing
SPEC = {
    1: ("bahnschrift.ttf", "SemiBold Condensed", 20, 28, 36, 4, 3, (0.0, -4.0, -6.0)),
    2: ("bahnschrift.ttf", "SemiCondensed", 16, 24, 32, 4, 3, (0.0, -6.0, -4.0)),
    9: ("arial.ttf", None, 18, 26, 32, 4, 3, (0.0, -4.0, -6.0)),
    10: ("arial.ttf", None, 15, 22, 28, 4, 3, (0.0, -6.0, -6.0)),
    12: ("arialbd.ttf", None, 26, 40, 54, 5, 4, (0.0, 0.0, 0.0)),
}
SS = 8


def load_bank():
    bank = {}
    src = ["coreui.dat"] + sorted(n for n in game.names() if re.search(r"^(ui|od|ti|tc|ld)/.*_us\.dat$", n) and "ui_credit" not in n)
    for name in src:
        mcds = [(n, b) for n, b in sorted(game.parts(name).items()) if n.endswith(".mcd")]
        m = Mcd(mcds[0][1]) if mcds else None
        if not m or not m.symbols:
            continue
        d = game.parts(name[:-4] + ".dtt")[mcds[0][0][:-4] + ".wtb"]
        im = wtb.image(d, wtb.textures(d)[0]).convert("RGBA")
        W, H = im.size
        for f, ch, gi in m.symbols:
            if (f, chr(ch)) in bank:
                continue
            g = m.glyphs[gi]
            box = (round(g[1] * W), round(g[2] * H), round(g[3] * W), round(g[4] * H))
            bank[(f, chr(ch))] = (im.crop(box), g[7:])
    return bank


_ft = {}


def _font(f):
    if f not in _ft:
        file, var, cap = SPEC[f][:3]
        ft = ImageFont.truetype(WF + file, 1000)
        if var:
            ft.set_variation_by_name(var)
        b = ft.getbbox("H", anchor="ls")
        ft = ImageFont.truetype(WF + file, round(cap * SS * 1000 / -b[1]))
        if var:
            ft.set_variation_by_name(var)
        _ft[f] = ft
    return _ft[f]


_tone = {}


def tone(bank, f):
    if f not in _tone:
        h = SPEC[f][4]
        acc = [[0, 0] for _ in range(h)]
        for ch in "ABCDEFGHIKLMNOPRSTUVWabcdeghiklmnoprstuvwxyz":
            if (f, ch) not in bank:
                continue
            im = bank[(f, ch)][0]
            for y in range(min(h, im.height)):
                for x in range(im.width):
                    r, _, _, a = im.getpixel((x, y))
                    if a > 200:
                        acc[y][0] += r
                        acc[y][1] += 1
        tot = sum(a for a, _ in acc) // max(1, sum(n for _, n in acc))
        _tone[f] = [a // n if n > 20 else tot for a, n in acc]
    return _tone[f]


FALL = {12: (1.0, 0.85, 0.62, 0.32, 0.12)}


def glow(alpha, tones, fall=(1.0, 0.66, 0.31, 0.07)):
    """Colour layer of a game glyph: the letter plus a soft halo fading to black."""
    W, H = alpha.size
    a = alpha.load()
    r = len(fall)
    w = {}
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            d = (dx * dx + dy * dy) ** 0.5
            i = int(d)
            if i < r:
                nxt = fall[i + 1] if i + 1 < r else 0.0
                w[(dx, dy)] = fall[i] + (nxt - fall[i]) * (d - i)
    out = Image.new("RGBA", (W, H))
    for y in range(H):
        for x in range(W):
            v = 0.0
            for (dx, dy), k in w.items():
                if 0 <= x + dx < W and 0 <= y + dy < H:
                    v = max(v, a[x + dx, y + dy] * k)
            c = round(v * tones[y] / 255)
            out.putpixel((x, y), (c, c, c, a[x, y]))
    return out


def render(bank, f, ch):
    _, _, cap, base, h, _, _, sp = SPEC[f]
    ft = _font(f)
    adv = ft.getlength(ch) / SS
    b = ft.getbbox(ch, anchor="ls")
    x0 = 2.5
    if x0 + b[0] / SS < 2:
        x0 = 2 - b[0] / SS
    w = max(round(adv + (9 if f == 12 else 5)), -(-(round(x0 * SS) + b[2]) // SS) + 2)
    if f == 12:
        x0 += 2
    big = Image.new("L", (w * SS, h * SS), 0)
    ImageDraw.Draw(big).text((round(x0 * SS), base * SS), ch, 255, ft, anchor="ls")
    a = big.resize((w, h), Image.BOX)
    im = glow(a, tone(bank, f), FALL.get(f, (1.0, 0.66, 0.31, 0.07)))
    if f == 12:
        a = Image.composite(a.point(lambda v: v * 217 // 255), a, Image.frombytes("L", a.size, b"".join((b"\xff" if y % 3 == 1 else b"\0") * w for y in range(h))))
        im.putalpha(a)
    return im, sp


REUSE = {1: False, 2: False, 9: True, 10: True, 12: True, 0: True}


def glyph(bank, f, ch):
    if (f, ch) in bank:
        return bank[(f, ch)]
    lat = SAME.get(ch) if REUSE[f] else None
    r = bank.get((f, lat)) if lat else None
    if r is None:
        r = render(bank, f, ch)
    bank[(f, ch)] = r
    return r
