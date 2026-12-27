"""Reads text/*.txt: EN is the game's line, UA is what replaces it."""
import glob, re

TAG = re.compile(r"<8004:00([0-9A-F]{2})>")
UK = set("АБВГҐДЕЄЖЗИІЇЙКЛМНОПРСТУФХЦЧШЩЬЮЯабвгґдеєжзиіїйклмнопрстуфхцчшщьюя")
EXTRA = "’“”…№»«©ÇÑ"
CYR = "А-Яа-яІіЇїЄєҐґ"


def norm(s):
    return " ".join(TAG.sub(r"{\1}", s).replace("|", " ").split())


def game_form(ua):
    ua = re.sub(r"(?<=[%sA-Za-z])['`](?=[%ss])" % (CYR, CYR), "’", ua)
    return re.sub(r"\{([0-9A-F]{2})\}", r"<8004:00\1>", ua).replace("|", "\n")


def load(pattern, errors):
    """{normalised EN: (UA, 'file:line')}"""
    out = {}
    for p in sorted(glob.glob(pattern)):
        en = None
        for n, line in enumerate(open(p, encoding="utf-8-sig").read().splitlines(), 1):
            at = "%s:%d" % (p.replace("\\", "/"), n)
            if line.startswith("EN:"):
                if en is not None:
                    errors.append("%s: the EN line above has no UA line" % at)
                en = line[3:].strip()
            elif line.startswith("UA:"):
                if en is None:
                    errors.append("%s: UA without an EN line" % at)
                    continue
                ua, key = line[3:].strip(), norm(en)
                check(en, ua, at, errors)
                if key in out and out[key][0] != ua:
                    errors.append("%s: the same EN line is already translated differently in %s" % (at, out[key][1]))
                out[key] = (ua, at)
                en = None
            elif line.strip() and not line.startswith("#"):
                errors.append("%s: expected EN:, UA: or #, got: %s" % (at, line[:40]))
    return out


def check(en, ua, at, errors):
    a, b = (sorted(re.findall(r"\{[0-9A-F]{2}\}", s)) for s in (en, ua))
    if a != b:
        errors.append("%s: button icons differ, EN has %s, UA has %s" % (at, " ".join(a) or "none", " ".join(b) or "none"))
    if not ua:
        errors.append("%s: UA is empty" % at)
    bad = sorted({c for c in ua if ord(c) > 126 and c not in UK and c not in EXTRA})
    if bad:
        errors.append("%s: the game fonts have no %s" % (at, " ".join(bad)))
