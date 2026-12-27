"""Redraw heading sprites and the warning screen -> work/tex/*.wtb. Only the touched DXT5 blocks change."""
import os, struct
from multiprocessing import Pool
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
import game, layout, tex, wtb
from letters import ALPHABET, word
from uvd import sprites

# file: (texture index, words, base, streak, scanline, halo)
JOBS = {
    "paused": [(0, "PAUSED", "type_paused", "type_paused_glow", "type_paused_line", None)],
    "game_over": [(0, "MISSION|FAILED", "type_missionfailed", "type_missionfailed_glow", "type_missionfailed_line", None)],
    "option": [(0, "OPTIONS", "type_options", "type_options_glow", "type_options_line", "type_options_bg"),
               (0, "KEYBOARD|MOUSE", "type_keyboard", "type_keyboard_glow", "type_keyboard_line", "type_keyboard_bg"),
               (0, "GRAPHIC|SETTINGS", "type_graphic", "type_graphic_glow", "type_graphic_line", None)],
    "mission": [(0, "ACT", "msel_act_base", "msel_act_glow", "msel_act_line", "msel_act_shadow"),
                (0, "MISSION", "msel_mission_base", "msel_mission_glow", "msel_mission_line", "msel_mission_shadow")],
    "challenge": [(0, "CHALLENGE", "challenge_base", "challenge_glow", "challenge_line", "challenge_shadow")],
    "result2": [(0, "CHALLENGE RESULT", "result2_title_base", "result2_title_glow", "result2_title_line", None),
                (0, "CHALLENGE|ROUND", "cha_round_logo_base", "cha_round_logo_glow", "cha_round_logo_line", "cha_round_logo_shadow")],
    "status": [(0, "ARMORY", "wep_type_bace", "wep_type_glow", "wep_type_line", None)],
    "hud": [(6, "ACT|MISSION", "act_mis_logo", "act_mis_logo_blur", "act_mis_logo_line", "act_mis_logo_shadow")],
}
SMALL = {"hud": [(1, "EQUIPPED", "wep_name_equi", "wep_name_equi_sw"), (1, "UNEQUIPPED", "wep_name_unequi", "wep_name_unequi_sw"),
                 (1, "LT. COL.", "chara_work_burns", None)],
         "status": [(0, "ON", "wep_type_on", None)]}


def rows(a, t=90):
    """Bounding boxes of the text rows in an alpha sprite."""
    W, H = a.size
    m = a.point(lambda v: 255 if v > t else 0)
    prof = [m.crop((0, y, W, y + 1)).getbbox() for y in range(H)]
    out, y = [], 0
    while y < H:
        if prof[y]:
            y0 = y
            while y < H and prof[y]:
                y += 1
            b = m.crop((0, y0, W, y)).getbbox()
            if y - y0 > 6:
                out.append((b[0], y0, b[2], y))
        y += 1
    return out


def scale(im, k):
    return im.point(lambda v: min(255, round(v * k)))


def top(a):
    h = a.histogram()
    n, left = 0, sum(h) // 400 + 1
    for v in range(255, -1, -1):
        n += h[v]
        if n >= left:
            return max(1, v)
    return 1


def render(size, words, boxes, a_streak, a_line, a_halo):
    masks = [word(size, t, b) for t, b in zip(words, boxes)]
    M = masks[0]
    for x in masks[1:]:
        M = ImageChops.lighter(M, x)
    h = boxes[0][3] - boxes[0][1]
    core = M.filter(ImageFilter.GaussianBlur(h * 0.09))
    base = ImageChops.multiply(M, core.point(lambda v: min(255, round(82 + v * 0.53))))
    out = {"base": base}
    S = Image.new("L", size, 0)
    for x, b in zip(masks, boxes):
        strip = Image.new("L", size, 0)
        strip.paste(x.crop((0, b[1], size[0], b[3])).transpose(Image.FLIP_TOP_BOTTOM), (0, b[1]))
        S = ImageChops.lighter(S, strip.filter(ImageFilter.BoxBlur((0, h * 0.47))))
    out["streak"] = scale(S, top(a_streak) / top(S))
    w2, h2 = a_line.size
    B = M.resize((w2, h2), Image.BOX).filter(ImageFilter.GaussianBlur((h * 0.2 * w2 / size[0], h * 0.2)))
    colmax = [max(a_line.crop((0, y, w2, y + 1)).getextrema()) for y in range(h2)]
    pat = Image.new("L", (1, h2))
    for y in range(h2):
        near = max(colmax[max(0, y - 4):y + 5]) or 1
        pat.putpixel((0, y), round(255 * colmax[y] / near))
    L = ImageChops.multiply(B, pat.resize((w2, h2)))
    out["line"] = scale(L, top(a_line) / top(L))
    if a_halo is not None:
        if a_halo.width > size[0]:
            hb = [(36, 67, 808, 146), (36, 185, 445, 264)]
            H = Image.new("L", a_halo.size, 0)
            for t, b in zip(words, hb):
                H = ImageChops.lighter(H, word(a_halo.size, t, b))
            r = h * 0.12
        else:
            H = M.resize(a_halo.size, Image.BOX)
            r = h * a_halo.height / size[1] * 0.16
        H = H.filter(ImageFilter.MaxFilter(7 if r > 6 else 3)).filter(ImageFilter.GaussianBlur(max(1.0, r)))
        out["halo"] = scale(H, 1.45 * top(a_halo) / 255)
    return out


def small(size, text, box, bold):
    path, cap = "C:/Windows/Fonts/" + ("arialbd.ttf" if bold else "bahnschrift.ttf"), box[3] - box[1]
    ft = ImageFont.truetype(path, 400)
    if not bold:
        ft.set_variation_by_name("Bold SemiCondensed")
    b = ft.getbbox("Н", anchor="ls")
    big = Image.new("L", (size[0] * 8, size[1] * 8), 0)
    ft = ImageFont.truetype(path, round(400 * cap * 8 / -b[1]))
    if not bold:
        ft.set_variation_by_name("Bold SemiCondensed")
    x = (box[0] + box[2]) * 4 - ft.getlength(text) / 2 if bold else box[2] * 8 - ft.getlength(text)
    ImageDraw.Draw(big).text((x, box[3] * 8), text, 255, ft, anchor="ls")
    return big.resize(size, Image.BOX)


def run(args):
    name, words_of = args
    d = bytearray(game.parts("ui/ui_%s_us.dtt" % name)["%s.wtb" % name])
    sp = {s[0]: s for s in sprites(game.parts("ui/ui_%s_us.dat" % name)["%s.uvd" % name])}
    ts = wtb.textures(d)
    cache = {}

    def alpha(i):
        if i not in cache:
            cache[i] = wtb.image(bytes(d), ts[i]).convert("RGBA")
        return cache[i]

    def rect(n):
        return tuple(round(v) for v in sp[n][3:7])

    def cut(i, n):
        x, y, w, h = rect(n)
        return alpha(i).crop((x, y, x + w, y + h)).getchannel("A")

    def put(i, n, a):
        x, y, w, h = rect(n)
        bx0, by0, bx1, by1 = x // 4, y // 4, (x + w + 3) // 4, (y + h + 3) // 4
        cell = alpha(i).crop((bx0 * 4, by0 * 4, bx1 * 4, by1 * 4))
        im = Image.new("RGBA", (w, h), (255, 255, 255, 0))
        im.putalpha(a)
        cell.paste(im, (x - bx0 * 4, y - by0 * 4))
        enc, W = tex.dxt5(cell), alpha(i).width
        for r in range(by1 - by0):
            p = ts[i][0] + 128 + ((by0 + r) * (W // 4) + bx0) * 16
            d[p:p + (bx1 - bx0) * 16] = enc[r * (bx1 - bx0) * 16:(r + 1) * (bx1 - bx0) * 16]

    for i, words, base, streak, line, halo in JOBS.get(name, []):
        A = cut(i, base)
        boxes, words = rows(A), words_of[words]
        assert len(boxes) == len(words), (name, base, boxes)
        r = render(A.size, words, boxes, cut(i, streak), cut(i, line), cut(i, halo) if halo else None)
        put(i, base, r["base"]); put(i, streak, r["streak"]); put(i, line, r["line"])
        if halo:
            put(i, halo, r["halo"])
    for i, text, base, glow in SMALL.get(name, []):
        A = cut(i, base)
        a = small(A.size, words_of[text][0], (2, 6, 62, 28) if name == "status" else rows(A)[0], name == "status")
        put(i, base, a)
        if glow:
            g = a.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(2.2))
            put(i, glow, scale(g, top(cut(i, glow)) / top(g)))
    with open("work/tex/%s.wtb" % name, "wb") as f:
        f.write(d)


def warning(head, body):
    d = bytearray(game.read("warning_us.wtb"))
    t = wtb.textures(d)[0]
    h, w = struct.unpack_from("<2I", d, t[0] + 12)
    o = t[0] + 128
    im = Image.frombytes("L", (w, h), bytes(d[o:o + w * h]))
    out = Image.new("L", im.size, 0)
    out.paste(im.crop((124, 20, 160, 58)), (124, 20))
    big = Image.new("L", (w * 4, h * 4), 0)
    dr = ImageDraw.Draw(big)
    dr.text((163 * 4, 50 * 4), head, 255, ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 28 * 4), anchor="ls")
    ft = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 23 * 4)
    lines = layout.wrap(body, 791 * 4, ft.getlength, True)
    for i, line in enumerate(lines):
        dr.text((128 * 4, (84 + 29 * i) * 4), line, 255, ft, anchor="ls")
    out.paste(255, (0, 0), big.resize(im.size, Image.BOX))
    d[o:o + w * h] = out.tobytes()
    with open("work/tex/warning_us.wtb", "wb") as f:
        f.write(d)
    return len(lines)


def make(tr, errors):
    from text import norm
    words_of = {}
    for group in (JOBS, SMALL):
        for jobs in group.values():
            for j in jobs:
                if norm(j[1]) not in tr:
                    errors.append("text/11_textures.txt: no translation for %s" % j[1])
                    continue
                ua, at = tr[norm(j[1])]
                words_of[j[1]] = ua.split("|")
                if len(words_of[j[1]]) != j[1].count("|") + 1:
                    errors.append("%s: needs %d row(s)" % (at, j[1].count("|") + 1))
                if group is JOBS and set(ua) - ALPHABET - {"|"}:
                    errors.append("%s: headings support only Ukrainian capitals, not %s" % (at, " ".join(sorted(set(ua) - ALPHABET - {"|"}))))
    long = [v for k, v in tr.items() if k.startswith("This game features")]
    if not long or "WARNING:" not in tr:
        errors.append("text/11_textures.txt: the warning screen text is missing")
    if errors:
        return
    os.makedirs("work/tex", exist_ok=True)
    if warning(tr["WARNING:"][0], long[0][0]) > 6:
        errors.append("%s: the warning is longer than six lines" % long[0][1])
    with Pool(min(6, len(JOBS))) as p:
        p.map(run, [(n, words_of) for n in JOBS])
