#!/usr/bin/env python3
"""Karosserie-Profil aus einer Referenz-Silhouette ableiten (für CARSHAPE in index.html).

Ergebnis je Fahrzeug, alles in Modelleinheiten (Ursprung = Mitte des Radstands, Boden = 0):
  p   Seitenprofil der Karosse als geschlossenes Polygon [x,y,...], mit Radläufen
  g   Glasfläche (Kabine oberhalb der Gürtellinie, Dach ausgespart) als Polygon
  hw  halbe Breite, wy/wx  relative Breite über Höhe bzw. Länge (Verjüngung)
  y0 y1 x0 x1  Bereich, für den wy bzw. wx gelten
  wr wx_ wz ww Räder
Aufruf: python3 tools/carshape.py REFDIR REF LÄNGE [glasanteil]
"""
import json, sys
import numpy as np
from PIL import Image
sys.path.insert(0, __file__.rsplit('/', 1)[0])
import carsil as C


def dp(pts, eps):
    """Douglas-Peucker für eine offene Linie."""
    if len(pts) < 3: return pts
    a, b = np.array(pts[0]), np.array(pts[-1]); ab = b - a; n = np.hypot(*ab) or 1
    d = [abs(ab[0] * (p[1] - a[1]) - ab[1] * (p[0] - a[0])) / n for p in pts[1:-1]]
    i = int(np.argmax(d)) + 1
    if d[i - 1] > eps: return dp(pts[:i + 1], eps)[:-1] + dp(pts[i:], eps)
    return [pts[0], pts[-1]]


def medfilt(v, k=5):
    v = np.asarray(v, float); o = v.copy(); h = k // 2
    for i in range(len(v)): o[i] = np.median(v[max(0, i - h):i + h + 1])
    return o


def shape(refdir, ref, L, glass_lo=0.0, eps_px=1.6):
    side = np.array(Image.open(f'{refdir}/{ref}_side.png').convert('L')) > 127
    front = np.array(Image.open(f'{refdir}/{ref}_front.png').convert('L')) > 127
    top = np.array(Image.open(f'{refdir}/{ref}_top.png').convert('L')) > 127
    h, w = side.shape; u = L / C.PX
    _, wh = C.fit(refdir, ref, L, 3)
    cols = np.where(side.any(0))[0]; x0, x1 = cols.min(), cols.max()
    cov = side[:, x0:x1 + 1].mean(1); sill = max(r for r in range(h) if cov[r] > .75)
    # Radmitten in Pixeln (aus der Bodenzeile)
    wc = [(s + e) / 2 for s, e in C.runs(side[h - 3]) if e - s > 8]
    cxw = (wc[0] + wc[-1]) / 2
    rpx = wh['wr'] / u; cy = h - rpx
    xs = list(range(x0, x1 + 1, 2)) + ([x1] if (x1 - x0) % 2 else [])
    topc = medfilt([np.where(side[:, x])[0].min() for x in xs], 5)
    bot = []
    R = rpx * 1.13
    for x in xs:
        arch = [cy - np.sqrt(R * R - (x - c) ** 2) for c in wc if abs(x - c) < R]
        if arch: bot.append(min(arch)); continue          # Radlauf
        col = np.where(side[:, x])[0]
        bot.append(min(col.max(), h - 1 - .35 * rpx))    # Schürze/Schweller, mit etwas Bodenfreiheit
    bot = list(medfilt(bot, 5))
    # Pixel -> Modell (x relativ zur Radstandsmitte, y nach oben)
    P = lambda x, y: (round(float((x - cxw) * u), 4), round(float((h - y) * u), 4))
    upper = dp([P(x, y) for x, y in zip(xs, topc)], eps_px * u)
    lower = dp([P(x, y) for x, y in zip(xs, bot)], eps_px * u)
    poly = upper + lower[::-1][1:-1]
    # Gürtellinie: oberste Zeile, die noch fast die ganze Länge belegt
    ext = [(np.where(side[r])[0].max() - np.where(side[r])[0].min()) if side[r].any() else 0 for r in range(h)]
    belt = min(r for r in range(h) if ext[r] > .8 * (x1 - x0))
    yb = (h - belt) * u; ytop = (h - topc.min()) * u
    yb = yb + (ytop - yb) * glass_lo
    roofT = max(.012, (ytop - yb) * .14)
    gx = [(x, (h - t) * u) for x, t in zip(xs, topc) if (h - t) * u > yb + .012]
    gup = [P(x, h - min(y, ytop - roofT) / u) for x, y in gx]
    gup = dp(gup, eps_px * u)
    gpoly = gup + [(gup[-1][0], round(yb, 4)), (gup[0][0], round(yb, 4))]
    # Verjüngung: halbe Breite über Höhe (Frontansicht) und über Länge (Draufsicht)
    fy, rows = [], np.linspace(h - (sill + 1), h - topc.min(), 9)
    for yy in rows:
        r = int(min(h - 1, max(0, h - yy)))
        c = np.where(front[r])[0]; fy.append((c.max() - c.min() + 1) / 2 if len(c) else 0)
    fy = medfilt(fy, 3)
    tx = np.linspace(x0, x1, 13); fx = []
    for x in tx:
        c = np.where(top[:, int(min(w - 1, x))])[0]; fx.append((c.max() - c.min() + 1) / 2 if len(c) else 0)
    fx = medfilt(fx, 3)
    hw = max(fy.max(), fx.max()) * u
    r3 = lambda v: [round(float(a), 3) for a in v]
    flat = lambda pts: [c for p in pts for c in (round(p[0], 3), round(p[1], 3))]
    return dict(p=flat(poly), g=flat(gpoly), hw=round(float(hw), 3), wy=r3(fy / fy.max()), wx=r3(fx / fx.max()),
                y0=round(float(rows[0] * u), 3), y1=round(float(rows[-1] * u), 3),
                x0=round(float((x0 - cxw) * u), 3), x1=round(float((x1 - cxw) * u), 3),
                yb=round(float(yb), 3), ytop=round(float(ytop), 3), wheel=wh)


if __name__ == '__main__':
    a = sys.argv[1:]
    s = shape(a[0], a[1], float(a[2]), float(a[3]) if len(a) > 3 else 0.0)
    print(json.dumps(s))
