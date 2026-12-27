"""work/limits.json: per message paragraph, widest line in px over all shipped languages, and max line count."""
import json, os, re
from multiprocessing import Pool
import game, mvd
from dat import unpack
from mcd import Mcd

LANG = ("us", "fr", "gr", "it", "sp")


def width(m, common, codes, font):
    space = {f[0]: f[1] for f in m.fonts}
    hsp = {f[0]: f[3] for f in m.fonts}
    w = i = 0
    while codes[i] != 0x8000:
        c = codes[i]
        if c == 0x8001:
            w += space.get(codes[i + 1], 11)
            i += 2
            continue
        if c & 0x8000:
            w += 34
            i += 2
            continue
        g = common.glyphs[c & 0x3FFF] if c & 0x4000 else m.glyphs[c]
        w += g[5] + g[8]
        i += 1
    return w


def one(name):
    c = game.archive()
    by = {e[0]: e for e in c.files}
    common = Mcd(game.parts("coreui.dat")["MessCommon.mcd"])
    res = {}
    for l in LANG:
        n = name.replace("_us.", "_%s." % l)
        if n not in by:
            continue
        d = c.read(by[n])
        if n.endswith(".mvd"):
            parts = [("%s#%d" % (os.path.basename(name), i), d[mvd.slots(d)[i]:]) for i in mvd.message_slots(d)]
        else:
            parts = [(a, b) for a, b in unpack(d) if a.endswith(".mcd")]
        for a, b in parts:
            m = Mcd(b, common)
            for _, h, ps in m.messages:
                for i, (para, lines) in enumerate(ps):
                    if not lines:
                        continue
                    k = "%s:%08x:%d" % (a, h, i)
                    r = res.setdefault(k, {"font": para[4]})
                    r[l] = [max(width(m, common, t, para[4]) for t, _ in lines), len(lines)]
    return res


def sources():
    return [n for n in game.names() if re.search(r"^(ui|od|ti|tc|ld)/.*_us\.dat$|^event/.*_us\.mvd$", n) and not re.search("ui_(test|tgs|credit)_", n)]


def make():
    out = {}
    with Pool(max(2, min(6, os.cpu_count() // 2))) as p:
        for r in p.imap_unordered(one, sources(), chunksize=8):
            out.update(r)
    json.dump(out, open("work/limits.json", "w"))
