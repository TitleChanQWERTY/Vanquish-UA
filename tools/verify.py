"""Reads the finished archive back the way the game does and compares every line."""
import bxm, game, mvd, wtb
from cpk import Cpk
from dat import unpack
from mcd import Mcd
from text import norm


def texts(name, d, common):
    if name.endswith(".mvd"):
        blocks = [("%s#%d" % (name, i), d[mvd.slots(d)[i]:]) for i in mvd.message_slots(d)]
    else:
        blocks = [(name + "/" + n, b) for n, b in unpack(d) if n.endswith(".mcd") and n != "MessCommon.mcd"]
    return {(n, h, i): "\n".join(p) for n, b in blocks for _, h, ps in Mcd(b, common).texts() for i, p in enumerate(ps)}


def run(path, tr, trs):
    old = game.archive()
    new = Cpk(path)
    bad = []
    changed = [(a, b) for a, b in zip(old.files, new.files) if a != b]
    was = Mcd(game.parts("coreui.dat")["MessCommon.mcd"])
    now = Mcd(dict(unpack(new.read(next(b for _, b in changed if b[0] == "coreui.dat"))))["MessCommon.mcd"])
    chars = dict(was.char)
    for f, c, g in now.symbols:
        if g >= len(was.glyphs):
            chars[g] = (f, bytes([c]).decode("cp1251") if c < 256 else chr(c))
    now.char = chars
    for a, b in changed:
        d = new.read(b)
        if a[0] != b[0] or len(d) != b[3]:
            bad.append(a[0])
        elif a[0].endswith(".wtb"):
            pass
        elif a[0].endswith(".dtt"):
            for n, x in unpack(d):
                if n.endswith(".wtb") and any(x[t[0]:t[0] + 4] != b"DDS " or t[0] + t[1] > len(x) for t in wtb.textures(x)):
                    bad.append(a[0] + "/" + n)
        else:
            was_parts, now_parts = (dict(unpack(x)) if a[0].endswith(".dat") else {} for x in (game.read(a[0]), d))
            for n in was_parts:
                if n.endswith(".bxm") and now_parts[n] != was_parts[n]:
                    for (_, en), (_, ua) in zip(bxm.values(was_parts[n]), bxm.values(now_parts[n])):
                        if ua != trs.get(en, en):
                            bad.append("%s/%s: %r instead of %r" % (a[0], n, ua, trs.get(en, en)))
            got = texts(b[0], d, now)
            for k, en in texts(a[0], game.read(a[0]), was).items():
                want = tr.get(norm(en), en)
                plain = lambda s: norm(s).lower().replace("’", "'").replace("“", '"').replace("”", '"').replace("«", '"').replace("»", '"').replace("…", "...")
                if plain(got.get(k, "")) != plain(want):
                    bad.append("%s: %r instead of %r" % (k[0], got.get(k), want))
    new.f.f.close()
    return bad
