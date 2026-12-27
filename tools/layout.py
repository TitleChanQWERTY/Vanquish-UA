import json, re
from collections import defaultdict

TAG = re.compile(r"<[0-9A-F]{4}:[0-9A-F]{4}>")
LANG = ("us", "fr", "gr", "it", "sp")


def group(k):
    return re.match(r"ev|mess(?:od|ti|tc|ld)|mess[a-z_0-9]+", k)[0]


class Limits:
    def __init__(self):
        self.d = json.load(open("work/limits.json"))
        self.multi = defaultdict(int)
        self.lines = defaultdict(int)
        self.us = defaultdict(int)
        self.wide = defaultdict(int)
        for k, r in self.d.items():
            g = (group(k), r["font"])
            if "us" in r:
                self.us[g] = max(self.us[g], r["us"][0])
            for l in LANG:
                if l in r:
                    self.wide[g] = max(self.wide[g], r[l][0])
                    self.lines[g] = max(self.lines[g], r[l][1])
                    if r[l][1] > 1:
                        self.multi[g] = max(self.multi[g], r[l][0])

    def get(self, key, font):
        r = self.d[key]
        g = (group(key), font)
        own = max(r[l][0] for l in LANG if l in r)
        n = max(r[l][1] for l in LANG if l in r)
        if g[0] in ("ev", "messod", "messti"):
            return self.us[g], self.lines[g]
        return (max(own, self.multi[g]) if n > 1 else own), n


def split(text):
    return [w for w in text.split(" ") if w]


def greedy(words, W, measure):
    out, cur = [], ""
    for w in words:
        t = cur + " " + w if cur else w
        if cur and measure(t) > W:
            out.append(cur)
            cur = w
        else:
            cur = t
    out.append(cur)
    if len(out) > 1 and out[-1] == "":
        out.pop()
    return out


def wrap(text, W, measure, balance):
    # keep a lone dash or a number glued to its neighbour
    words = split(text)
    glued = []
    for w in words:
        if glued and (w == "-" or re.fullmatch(r"\d+(-\w+)*[.,!?]*", w)):
            glued[-1] += " " + w
        else:
            glued.append(w)
    best = greedy(glued, W, measure)
    if balance and len(best) > 1:
        lo, hi = W // 3, int(W)
        while lo < hi:
            mid = (lo + hi) // 2
            t = greedy(glued, mid, measure)
            if len(t) <= len(best) and max(map(measure, t)) <= mid:
                hi = mid
            else:
                lo = mid + 1
        best = greedy(glued, lo, measure)
    return best
