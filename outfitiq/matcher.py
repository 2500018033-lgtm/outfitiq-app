import itertools, numpy as np
from color import lab

def harmony(a, b):
    (L1, a1, b1), (L2, a2, b2) = lab(a), lab(b)
    c1, c2 = np.hypot(a1, b1), np.hypot(a2, b2)
    contrast = abs(L1 - L2)
    if min(c1, c2) < 18:
        return min(100, 78 + contrast * .35), "warna netral mudah dipadukan"
    d = abs(np.degrees(np.arctan2(b1, a1) - np.arctan2(b2, a2))) % 360
    d = min(d, 360 - d)
    if d < 20: return 85, "monokromatik (satu keluarga warna)"
    if d < 60: return 82, "analog (warna bertetangga)"
    if d > 150: return 80, "komplementer (kontras berlawanan)"
    if 105 < d < 135: return 70, "triadik"
    return 50, "warna kurang selaras"

def score(items, formality=None, style=None):
    pairs = [harmony(a["hex"], b["hex"]) for a, b in itertools.combinations(items, 2)] or [(70, "satu item")]
    color = float(np.mean([p[0] for p in pairs]))
    f = [i["formalitas"] for i in items]
    target = formality or float(np.mean(f))
    form = max(0, 100 - 30 * float(np.mean([abs(v - target) for v in f])))
    styles = [i["gaya"] for i in items]
    want = style or max(set(styles), key=styles.count)
    sty = 100 * styles.count(want) / len(styles)
    busy = sum(i["motif"] != "Polos" for i in items)
    pat = 100 if busy <= 1 else max(20, 100 - 40 * (busy - 1))
    total = round(.45 * color + .25 * form + .20 * sty + .10 * pat)
    why = f"{pairs[0][1].capitalize()}. Warna {color:.0f}, formalitas {form:.0f}, gaya {sty:.0f}, motif {pat}."
    return total, why

def recommend(wardrobe, formality=None, style=None, n=5):
    g = lambda *k: [i for i in wardrobe if i["kategori"] in k]
    bases = [[t, b] for t in g("Atasan") for b in g("Bawahan")] + [[d] for d in g("Dress")]
    res = []
    for base in bases:
        items = list(base)
        for extra in ("Outer", "Hijab", "Sepatu", "Tas", "Aksesori"):
            if g(extra):
                best = max(g(extra), key=lambda c: score(items + [c], formality, style)[0])
                if extra != "Outer" or score(items + [best], formality, style)[0] >= score(items, formality, style)[0]:
                    items.append(best)
        total, why = score(items, formality, style)
        res.append({"score": total, "why": why, "items": items})
    return sorted(res, key=lambda r: -r["score"])[:n]
