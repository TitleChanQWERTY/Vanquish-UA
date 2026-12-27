"""text/*.txt -> dist/data/data000.cpk"""
import os, pickle, re, shutil, struct, sys, time
from multiprocessing import Pool
from PIL import Image
import bxm, game, glyphs, layout, limits, mvd, pixel0, strf, tex, text, textures, verify, wtb
from dat import unpack
from datpack import repack
from mcd import Mcd, build, to_messages

OUT = "dist/data/data000.cpk"
EXTRA = "’“”…№»"
PLAIN = str.maketrans({"’": "'", "“": '"', "”": '"', "«": '"', "»": '"', "…": "...", "№": "N"})
TAG = re.compile(r"<([0-9A-F]{4}):([0-9A-F]{4})>")


def cp1251(ch):
    return ch.encode("cp1251")[0]


def free_slots(m, im):
    """Per 4px row, an int whose set bits are free 4px columns."""
    W, H = im.size
    occ = [(1 << (W // 4)) - 1] * (H // 4)
    for g in m.glyphs:
        x0, x1 = int(g[1] * W) // 4, -(-round(g[3] * W) // 4)
        mask = ~(((1 << (x1 - x0)) - 1) << x0)
        for y in range(int(g[2] * H) // 4, min(H // 4, -(-round(g[4] * H) // 4))):
            occ[y] &= mask
    return occ


def place(occ, cw, ch):
    for y in range(len(occ) - ch + 1):
        free = occ[y]
        for r in occ[y + 1:y + ch]:
            free &= r
        fit = free
        for i in range(1, cw):
            fit &= free >> i
        if fit:
            x = (fit & -fit).bit_length() - 1
            for j in range(ch):
                occ[y + j] &= ~(((1 << cw) - 1) << x)
            return x * 4, y * 4
    raise ValueError("common atlas full")


def build_common(bank, mcd_raw, wtb_raw):
    m = Mcd(mcd_raw)
    o, size = wtb.textures(wtb_raw)[0][:2]
    im = wtb.image(wtb_raw, (o, size)).convert("RGBA")
    W, H = im.size
    occ = free_slots(m, im)
    todo = []
    for f in (1, 2):
        todo += [(f, ch, glyphs.glyph(bank, f, ch)) for ch in glyphs.UK + EXTRA]
    todo += [(0, ch, pixel0.glyph0(bank, ch)) for ch in glyphs.UK if ch.isupper()]
    todo.sort(key=lambda t: (-t[2][0].height, -t[2][0].width))
    tid = m.glyphs[0][0]
    new = {}
    gl = list(m.glyphs)
    data = bytearray(wtb_raw)
    for f, ch, (g, sp) in todo:
        cw, h4 = (g.width + 3) // 4, (g.height + 3) // 4
        x, y = place(occ, cw, h4)
        cell = Image.new("RGBA", (cw * 4, h4 * 4), (0, 0, 0, 0))
        cell.paste(g, (0, 0))
        enc = tex.dxt5(cell)
        for r in range(h4):
            p = o + 128 + ((y // 4 + r) * (W // 4) + x // 4) * 16
            data[p:p + cw * 16] = enc[r * cw * 16:(r + 1) * cw * 16]
        new[(f, ch)] = len(gl)
        gl.append((tid, x / W, y / H, (x + g.width) / W, (y + g.height) / H, float(g.width), float(g.height)) + tuple(sp))
    for ch in glyphs.UK:
        if ch.islower():
            new[(0, ch)] = new[(0, ch.upper())]
    table = {(f, c): g for f, c, g in m.symbols}
    common = {(f, chr(c)): g for f, c, g in m.symbols}
    common.update(new)
    for (f, ch), g in new.items():
        if ch in glyphs.UK:
            table[(f, cp1251(ch))] = g
        else:
            table[(f, ord(ch))] = g
    symbols = [(f, c, g) for (f, c), g in sorted(table.items())]
    return build(to_messages(m), symbols, gl, m.fonts), bytes(data), common, new


def fit(m, text, f, key, common, bank, en_lines):
    space = next(x[1] for x in m.fonts if x[0] == f)

    def measure(t):
        w = 34 * len(TAG.findall(t))
        for ch in TAG.sub("", t):
            if ch == " ":
                w += space
            elif (f, ch) in common:
                g = COMMON_GLYPHS[common[(f, ch)]]
                w += g[5] + g[8]
            else:
                im, sp = glyphs.glyph(bank, f, ch)
                w += im.width + sp[1]
        return w

    W, n = LIMITS.get(key, f)
    if "\n" not in text and measure(text) > W and n > 1:
        text = "\n".join(layout.wrap(text, W, measure, n <= 4))
    ls = text.split("\n")
    wide = max(map(measure, ls))
    room = max(W, LIMITS.wide[(layout.group(key), f)])
    if wide > room * 1.25 or len(ls) > max(n, en_lines):
        FIT.append((text, round(100 * wide / room), len(ls), max(n, en_lines)))
    return text


COMMON_GLYPHS = []
FIT = []
USED = set()
LIMITS = None


def convert(raw, wtb_raw, common, bank, tr, name, log):
    """Return (new mcd, new wtb) with translated messages."""
    m = Mcd(raw, convert.common_mcd)
    local, items = {}, {}
    msgs = []

    def code(f, ch):
        if (f, ch) in common:
            return 0x4000 | common[(f, ch)]
        k = (f, ch)
        if k not in local:
            local[k] = len(local)
        return local[k]

    for seq, hsh, paras in m.messages:
        np = []
        for para, lines in paras:
            f = para[4]
            en = "\n".join(m.decode(c) for c, _ in lines)
            uk = tr.get(text.norm(en))
            just = [l[5] for _, l in lines]
            if uk is None:
                if re.search("[A-Za-z]", TAG.sub("", en)):
                    log.append((name, en))
                uk = en
            else:
                USED.add(text.norm(en))
                if f == 0:
                    uk = uk.translate(PLAIN)
                uk = fit(m, uk, f, "%s:%08x:%d" % (name, hsh, len(np)), common, bank, len(lines))
            nl = []
            for i, t in enumerate(uk.split("\n")):
                codes = []
                p = 0
                while p < len(t):
                    g = TAG.match(t, p)
                    if g:
                        codes += [int(g[1], 16), int(g[2], 16)]
                        p = g.end()
                        continue
                    codes += [0x8001, f] if t[p] == " " else [code(f, t[p])]
                    p += 1
                nl.append((codes + [0x8000], just[min(i, len(just) - 1)]))
            np.append((para[2], f, nl))
        msgs.append((seq, hsh, np))
    if wtb_raw is None:
        assert not local, (name, local)
        return build(msgs, [], [], m.fonts), None
    if not local:
        return build(msgs, [], [], m.fonts), wtb_raw
    g = {k: glyphs.glyph(bank, *k) for k in local}
    im, pos = tex.atlas({k: v[0] for k, v in g.items()})
    W, H = im.size
    tid = wtb.textures(wtb_raw)[0][3]
    assert not m.glyphs or tid == m.glyphs[0][0], name
    gl = []
    for k in local:
        x, y = pos[k]
        a, sp = g[k]
        gl.append((tid, x / W, y / H, (x + a.width) / W, (y + a.height) / H, float(a.width), float(a.height)) + tuple(sp))
    sy = sorted((f, ord(c), i) for (f, c), i in local.items())
    return build(msgs, sy, gl, m.fonts), tex.wtb_with(wtb_raw, im)


def one_byte(s):
    return s.translate(PLAIN).encode("cp1251")


def conv_bxm(d, tr):
    found = {v: one_byte(tr[k]) for _, v in bxm.values(d) if v and (k := text.norm(v.decode("latin1"))) in tr}
    USED.update("str:" + text.norm(v.decode("latin1")) for v in found)
    return bxm.replace(d, found)


def conv_str(d, tr):
    s, h = strf.parse(d)
    out = []
    for b in s:
        k = text.norm(b.rstrip(b"\0").decode("latin1"))
        if k in tr:
            USED.add("str:" + k)
            b = one_byte(tr[k]) + b"\0"
        out.append(b)
    return strf.build(out, h)


STATE = {}


def cached_bank():
    p = "work/bank.pkl"
    if not os.path.exists(p):
        bank = glyphs.load_bank()
        with open(p, "wb") as f:
            pickle.dump(bank, f)
        return bank
    with open(p, "rb") as f:
        return pickle.load(f)


def init(common, cg, tr, trs):
    global LIMITS
    LIMITS = layout.Limits()
    COMMON_GLYPHS[:] = cg
    STATE.update(bank=cached_bank(), common=common, tr=tr, trs=trs)
    convert.common_mcd = Mcd(game.parts("coreui.dat")["MessCommon.mcd"])


def job(name):
    FIT.clear()
    USED.clear()
    log = []
    return convert_file(name, log), log, list(FIT), set(USED)


def convert_file(name, log):
    bank, common, tr = STATE["bank"], STATE["common"], STATE["tr"]
    d = game.read(name)
    base = os.path.basename(name)
    if name.endswith(".mvd"):
        ms = mvd.message_slots(d)
        if not ms:
            return {}
        new = {i: convert(d[mvd.slots(d)[i]:], None, common, bank, tr, "%s#%d" % (base, i), log)[0] for i in ms}
        return {name: mvd.rebuild(d, new)}
    dtt = name[:-4] + ".dtt"
    t = game.read(dtt)
    tt = dict(unpack(t))
    ra, rt = {}, {}
    for n, b in unpack(d):
        if n.endswith(".mcd"):
            w = n[:-4] + ".wtb"
            ra[n], rt[w] = convert(b, tt[w], common, bank, tr, n, log)
        elif n.endswith(".str"):
            ra[n] = conv_str(b, STATE["trs"])
        elif n.endswith(".bxm") and name.startswith("od/"):
            ra[n] = conv_bxm(b, STATE["trs"])
    for n in tt:
        if os.path.exists("work/tex/" + n):
            with open("work/tex/" + n, "rb") as f:
                rt[n] = f.read()
    return {n: new for n, orig, new in ((name, d, repack(d, ra)), (dtt, t, repack(t, rt))) if new != orig}


def toc_cells(toc):
    """Offsets inside the TOC chunk of FileSize/ExtractSize/FileOffset for every row."""
    body = 16 + 8
    ro, _, _, _, nc, rl, nr = struct.unpack_from(">IIIIHHI", toc, body)
    ro &= 0xFFFF
    size = {0: 1, 1: 1, 2: 2, 3: 2, 4: 4, 5: 4, 6: 8, 7: 8, 8: 4, 0xA: 4, 0xB: 8}
    so = struct.unpack_from(">I", toc, body + 4)[0]
    p, q, where = body + 24, 0, {}
    for _ in range(nc):
        fl = toc[p]
        no = body + so + struct.unpack_from(">I", toc, p + 1)[0]
        nm = toc[no:toc.index(b"\0", no)].decode()
        p += 5
        if fl & 0xF0 == 0x30:
            p += size[fl & 15]
        if fl & 0xF0 == 0x50:
            where[nm] = (q, size[fl & 15])
            q += size[fl & 15]
    return where, body + ro, rl, nr


def write_archive(out):
    c = game.archive()
    index = {e[0]: i for i, e in enumerate(c.files)}
    head = bytearray(c.f.toc)
    where, r0, rl, _ = toc_cells(bytes(head[2048:]))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    shutil.copyfile(game.CPK, OUT)
    with open(OUT, "r+b") as f:
        f.truncate(game.SIZE)
        f.seek(0, 2)
        f.write(b"\0" * (-game.SIZE % 2048))
        for n in sorted(out):
            b, pos = out[n], f.tell()
            row = 2048 + r0 + rl * index[n]
            for col, val in (("FileSize", len(b)), ("ExtractSize", len(b)), ("FileOffset", pos - 2048)):
                q, s = where[col]
                struct.pack_into(">I" if s == 4 else ">Q", head, row + q, val)
            f.write(b + b"\0" * (-len(b) % 2048))
        f.seek(0)
        f.write(head)


def stop(errors):
    print("\n%d error(s), nothing was built:" % len(errors))
    print("\n".join("  " + e for e in errors))
    sys.exit(1)


def main():
    t0 = time.time()
    errors = []
    src, dyn = text.load("text/0*.txt", errors), text.load("text/10_*.txt", errors)
    heads = text.load("text/11_*.txt", errors)
    if errors:
        stop(errors)
    if not os.path.exists("work/limits.json"):
        print("First run: reading the game files, this takes a little longer...", flush=True)
        os.makedirs("work", exist_ok=True)
        limits.make()
    textures.make(heads, errors)
    if errors:
        stop(errors)
    tr, trs = ({k: text.game_form(v) for k, (v, _) in d.items()} for d in (src, dyn))
    bank = cached_bank()
    cd, ct = game.read("coreui.dat"), game.read("coreui.dtt")
    nm, nw, common, _ = build_common(bank, game.parts("coreui.dat")["MessCommon.mcd"], game.parts("coreui.dtt")["MessCommon.wtb"])
    with open("work/tex/warning_us.wtb", "rb") as f:
        out = {"warning_us.wtb": f.read()}
    out.update({"coreui.dat": repack(cd, {"MessCommon.mcd": nm}), "coreui.dtt": repack(ct, {"MessCommon.wtb": nw})})
    names = limits.sources()
    names.sort(key=lambda n: -len(game.read(n[:-4] + ".dtt")) if n.endswith(".dat") else 0)
    missing, wide, used = set(), [], set()
    with Pool(max(2, min(6, os.cpu_count() // 2)), init, (common, Mcd(nm).glyphs, tr, trs)) as p:
        for o, l, w, u in p.imap_unordered(job, names, chunksize=2):
            out.update(o)
            missing.update(l)
            wide += w
            used |= u
    write_archive(out)
    bad = verify.run(OUT, tr, {k.encode("latin1"): one_byte(v) for k, v in trs.items()})
    for n, en in sorted(missing):
        print("  not translated (%s): %s" % (n, text.norm(en)))
    for d, tag in ((src, ""), (dyn, "str:")):
        for k, (_, at) in d.items():
            if tag + k not in used:
                print("  %s: the game has no such EN line, UA is not used: %s" % (at, k[:60]))
    for t, pc, n, most in sorted(set(wide)):
        why = "%d%% of the available width" % pc if pc > 125 else "%d lines, the game expects %d" % (n, most)
        print("  may not fit (%s): %s" % (why, text.norm(t)[:80]))
    if bad:
        stop(["the archive does not read back correctly: " + b for b in bad[:10]])
    print("Built %d files in %.1f s." % (len(out), time.time() - t0))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
