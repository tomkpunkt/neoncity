#!/usr/bin/env python3
"""Silhouettenvergleich: unsere Box-Autos (CARS in index.html) gegen Referenz-Masken.

Referenzen sind Schwarz-Weiß-Masken je Fahrzeug in drei Ansichten (_side, _front, _top),
gerendert mit 400 px je Fahrzeuglänge, Boden an der Unterkante, Mitte in Bildmitte:
  side  480x240  x nach rechts (= vorn), y nach oben
  front 240x240  Blick von vorn, z nach links
  top   480x240  x nach rechts, z nach unten
Unser Modell wird genauso normiert (eigene Länge = 1) und gerastert.

Aufruf:
  python3 tools/carsil.py REFDIR [typ=referenz ...] [--out DIR] [--html index.html]
Ausgabe: IoU je Ansicht und gewichtet, dazu DIR/<typ>.png mit
  weiß = beide, rot = fehlt bei uns, blau = zu viel bei uns.
"""
import json, os, re, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw

PX = 400
VIEWS = {'side': (480, 240), 'front': (240, 240), 'top': (480, 240)}
WEIGHT = {'side': .5, 'front': .25, 'top': .25}
DEFAULT = {'hatch': 'Object557_30', 'taxi': 'Object554_29', 'van': 'car_a01_002_1',
           'pickup': 'car_a02_002_2', 'suv': 'Object545_21'}


def load_cars(html):
    """CARS-Literal aus der Spieldatei per Node auswerten (Farbkonstanten als Platzhalter)."""
    src = open(html, encoding='utf-8').read()
    m = re.search(r'^const CARS=\{.*?\}\};', src, re.S | re.M)
    if not m:
        sys.exit('CARS nicht gefunden')
    js = ('const HEAD=[1,1,1],TAIL=[1,0,0],TAILB=[1,0,0],GLAS=[0,0,0],TYRE=[0,0,0];'
          + m.group(0) + (re.search(r'^const CARSHAPE=.*?;$', src, re.M) or [''])[0]
          + ';if(typeof CARSHAPE!=="undefined")for(const k in CARSHAPE)if(CARS[k])CARS[k].shape=CARSHAPE[k];'
          + 'process.stdout.write(JSON.stringify(CARS))')
    return json.loads(subprocess.run(['node', '-e', js], capture_output=True, text=True, check=True).stdout)


def parts(K):
    """Alle Teile als achsparallele Quader (cx,cy,cz,sx,sy,sz) plus Räder als (x,z,r,breite)."""
    boxes = [tuple(p[:6]) for p in K['body']] + [tuple(p[:6]) for p in K.get('glow', [])]
    ws = [(K['wx'], K['wz']), (K['wx'], -K['wz']), (-K['wx'], K['wz']), (-K['wx'], -K['wz'])] if K['wz'] else [(K['wx'], 0), (-K['wx'], 0)]
    wheels = [(x, z, K['wr'], K.get('ww', .04)) for x, z in ws]
    return boxes, wheels


def chaikin(p, it=2):
    for _ in range(it):
        q = []
        for i in range(len(p)):
            a, b = p[i], p[(i + 1) % len(p)]
            q += [(a[0] * .75 + b[0] * .25, a[1] * .75 + b[1] * .25), (a[0] * .25 + b[0] * .75, a[1] * .25 + b[1] * .75)]
        p = q
    return p


def lerp(a, t):
    t = min(1, max(0, t)) * (len(a) - 1); i = min(len(a) - 2, int(t)); return a[i] + (a[i + 1] - a[i]) * (t - i)


def render(K):
    boxes, wheels = parts(K)
    S = K.get('shape')
    if S:   # Karosse als Profil: Hüllquader für die Normierung ergänzen
        pts = chaikin(list(zip(S['p'][::2], S['p'][1::2])))
        xs_, ys_ = [p[0] for p in pts], [p[1] for p in pts]
        boxes = boxes + [((min(xs_) + max(xs_)) / 2, (min(ys_) + max(ys_)) / 2, 0, max(xs_) - min(xs_), max(ys_) - min(ys_), 2 * S['hw'])]
    xs = [b[0] - b[3] / 2 for b in boxes] + [w[0] - w[2] for w in wheels]
    xe = [b[0] + b[3] / 2 for b in boxes] + [w[0] + w[2] for w in wheels]
    zs = [b[2] - b[5] / 2 for b in boxes] + [w[1] - w[3] / 2 for w in wheels]
    ze = [b[2] + b[5] / 2 for b in boxes] + [w[1] + w[3] / 2 for w in wheels]
    ys = [b[1] - b[4] / 2 for b in boxes] + [0.0]
    x0, x1, z0, z1, y0 = min(xs), max(xe), min(zs), max(ze), min(ys)
    L, cx, cz = x1 - x0, (x0 + x1) / 2, (z0 + z1) / 2
    k = PX / L
    if S: boxes = boxes[:-1]   # Hüllquader nur für die Normierung
    out = {}
    for v, (w, h) in VIEWS.items():
        im = Image.new('L', (w, h), 0)
        d = ImageDraw.Draw(im)

        def P(a, b):  # Modellkoordinaten -> Pixel je Ansicht
            if v == 'side':
                return w / 2 + (a - cx) * k, h - (b - y0) * k
            if v == 'front':
                return w / 2 - (a - cz) * k, h - (b - y0) * k
            return w / 2 + (a - cx) * k, h / 2 + (b - cz) * k

        for bx, by, bz, sx, sy, sz in boxes:
            if v == 'side':
                a, b = P(bx - sx / 2, by + sy / 2), P(bx + sx / 2, by - sy / 2)
            elif v == 'front':
                a, b = P(bz + sz / 2, by + sy / 2), P(bz - sz / 2, by - sy / 2)
            else:
                a, b = P(bx - sx / 2, bz - sz / 2), P(bx + sx / 2, bz + sz / 2)
            d.rectangle([min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])], fill=255)
        for x, z, r, ww in wheels:
            if v == 'side':
                c = P(x, r); d.ellipse([c[0] - r * k, c[1] - r * k, c[0] + r * k, c[1] + r * k], fill=255)
            elif v == 'front':
                a, b = P(z + ww / 2, 2 * r), P(z - ww / 2, 0); d.rectangle([a[0], a[1], b[0], b[1]], fill=255)
            else:
                a, b = P(x - r, z - ww / 2), P(x + r, z + ww / 2); d.rectangle([a[0], a[1], b[0], b[1]], fill=255)
        if S and v == 'side':
            d.polygon([P(x, y) for x, y in pts], fill=255)
        out[v] = np.array(im) > 127
    if S:   # Front und Draufsicht aus dem Seitenraster mit Verjüngung ableiten
        sd = out['side']; hh = VIEWS['side'][1]
        for v in ('front', 'top'):
            w, h = VIEWS[v]; im = Image.fromarray((out[v] * 255).astype(np.uint8)); d = ImageDraw.Draw(im)
            if v == 'front':
                for r in range(hh):
                    c = np.where(sd[r])[0]
                    if not len(c): continue
                    y = (hh - r) / k + y0
                    if y < S['y0'] * .98: continue
                    mx = max(lerp(S['wx'], ((cc - 240) / k + cx - S['x0']) / (S['x1'] - S['x0'])) for cc in c[::3])
                    half = S['hw'] * lerp(S['wy'], (y - S['y0']) / (S['y1'] - S['y0'])) * mx * k
                    d.line([(w / 2 - half, r), (w / 2 + half, r)], fill=255)
            else:
                for col in range(sd.shape[1]):
                    rr = np.where(sd[:, col])[0]
                    if not len(rr): continue
                    x = (col - 240) / k + cx
                    my = max(lerp(S['wy'], ((hh - r) / k + y0 - S['y0']) / (S['y1'] - S['y0'])) for r in rr[::3] if (hh - r) / k + y0 >= S['y0'] * .98) if any((hh - r) / k + y0 >= S['y0'] * .98 for r in rr) else 0
                    half = S['hw'] * lerp(S['wx'], (x - S['x0']) / (S['x1'] - S['x0'])) * my * k
                    d.line([(col, h / 2 - half), (col, h / 2 + half)], fill=255)
            out[v] = np.array(im) > 127
    return out, L


def compare(K, ref, refdir):
    mine, L = render(K)
    res, tiles = {}, []
    for v in VIEWS:
        r = np.array(Image.open(f'{refdir}/{ref}_{v}.png').convert('L')) > 127
        m = mine[v]
        res[v] = (r & m).sum() / max(1, (r | m).sum())
        rgb = np.zeros(r.shape + (3,), np.uint8)
        rgb[r & m] = (235, 235, 235); rgb[r & ~m] = (230, 40, 60); rgb[~r & m] = (40, 120, 255)
        tiles.append(Image.fromarray(rgb))
    res['gesamt'] = sum(res[v] * WEIGHT[v] for v in VIEWS)
    return res, tiles, L


def runs(row):
    """Zusammenhängende True-Abschnitte einer Zeile als (start, ende) inklusive."""
    out, s = [], None
    for i, v in enumerate(row):
        if v and s is None: s = i
        if not v and s is not None: out.append((s, i - 1)); s = None
    if s is not None: out.append((s, len(row) - 1))
    return out


def fit(refdir, ref, L, K, minh=.014):
    """Referenz in K horizontale Schichten zerlegen und als Box-Liste in Modelleinheiten vorschlagen.
    Ursprung = Mitte des Radstands, Boden = 0. Gibt (body, rad) zurück."""
    side = np.array(Image.open(f'{refdir}/{ref}_side.png').convert('L')) > 127
    front = np.array(Image.open(f'{refdir}/{ref}_front.png').convert('L')) > 127
    h, w = side.shape
    u = L / PX                                    # Pixel -> Modelleinheiten
    cols = np.where(side.any(0))[0]
    x0, x1 = cols.min(), cols.max()
    cov = side[:, x0:x1 + 1].mean(1)              # Füllgrad je Zeile
    rows = np.where(side.any(1))[0]
    top = rows.min()
    sill = max(r for r in range(h) if cov[r] > .75)   # unterste Zeile mit durchgehender Karosse
    # Räder: Abschnitte knapp über dem Boden, Durchmesser = größte Breite unterhalb der Schwelle
    wheels = []
    for s, e in runs(side[h - 3]):
        c = (s + e) / 2; d = 0
        for r in range(h - 1, sill, -1):
            for a, b in runs(side[r]):
                if a <= c <= b and (b - a) < (x1 - x0) * .4: d = max(d, b - a + 1)
        wheels.append((c, d))
    wheels = [x for x in wheels if x[1] > 8]
    wc = (wheels[0][0] + wheels[-1][0]) / 2 if len(wheels) >= 2 else (x0 + x1) / 2
    wr = np.mean([d for _, d in wheels]) / 2 * u if wheels else .05
    wx = (wheels[-1][0] - wheels[0][0]) / 2 * u if len(wheels) >= 2 else .2
    # Spur und Reifenbreite aus der Frontansicht
    fr = runs(front[h - 3]); fw = front.shape[1]
    if len(fr) >= 2:
        wz = ((fr[-1][0] + fr[-1][1]) / 2 - (fr[0][0] + fr[0][1]) / 2) / 2 * u
        ww = np.mean([b - a + 1 for a, b in (fr[0], fr[-1])]) * u
    else:
        wz, ww = .14, .05
    # Schichten oberhalb der Schwelle: DP minimiert die Streuung der Zeilenränder je Schicht
    ys = list(range(top, sill + 1))
    ext = []
    for r in ys:
        c = np.where(side[r])[0]; ext.append((c.min(), c.max()))
    ext = np.array(ext, float); n = len(ys)
    pre = np.vstack([np.zeros(2), np.cumsum(ext, 0)]); pre2 = np.vstack([np.zeros(2), np.cumsum(ext ** 2, 0)])

    mr = max(2, int(minh / u))                    # Mindestdicke einer Schicht in Pixeln

    def cost(i, j):  # Zeilen i..j-1
        m = j - i
        if m < mr: return 1e15
        s = pre[j] - pre[i]; s2 = pre2[j] - pre2[i]
        return float((s2 - s * s / m).sum())
    INF = 1e18; dp = [[INF] * (n + 1) for _ in range(K + 1)]; cut = [[0] * (n + 1) for _ in range(K + 1)]; dp[0][0] = 0
    for k in range(1, K + 1):
        for j in range(1, n + 1):
            for i in range(k - 1, j):
                v = dp[k - 1][i] + cost(i, j)
                if v < dp[k][j]: dp[k][j] = v; cut[k][j] = i
    bands, j = [], n
    for k in range(K, 0, -1):
        i = cut[k][j]; bands.append((i, j)); j = i
    bands.reverse()
    body = []
    for i, j in bands:
        rs = ys[i:j]
        a = np.median(ext[i:j, 0]); b = np.median(ext[i:j, 1])
        yt, yb = (h - rs[0]) * u, (h - rs[-1] - 1) * u
        hz = []
        for r in rs:
            c = np.where(front[r])[0]
            if len(c): hz.append((c.max() - c.min() + 1) / 2)
        sz = 2 * np.median(hz) * u if hz else .28
        body.append([round(((a + b) / 2 - wc) * u, 3), round((yt + yb) / 2, 3), 0, round((b - a + 1) * u, 3), round(yt - yb, 3), round(sz, 3)])
    # unterste Schicht bis zur Unterkante der Karosse verlängern (Schweller)
    under = (h - sill - 1) * u
    lo = body[-1]; ytop = lo[1] + lo[4] / 2; lo[4] = round(ytop - under, 3); lo[1] = round((ytop + under) / 2, 3)
    return body, dict(wr=round(wr, 3), wx=round(wx, 3), wz=round(wz, 3), ww=round(ww, 3), L=L)


def main():
    a = sys.argv[1:]
    if a and a[0] == '--fit':                      # --fit REFDIR REF L K
        body, wh = fit(a[1], a[2], float(a[3]), int(a[4]))
        print(json.dumps({k: float(v) for k, v in wh.items()})); print(json.dumps([[float(x) for x in b] for b in body])); return
    if not a:
        sys.exit(__doc__)
    refdir, out, html, pairs = a[0], 'carsil_out', os.path.join(os.path.dirname(__file__), '..', 'index.html'), {}
    i = 1
    while i < len(a):
        if a[i] == '--out': out = a[i + 1]; i += 2; continue
        if a[i] == '--html': html = a[i + 1]; i += 2; continue
        t, r = a[i].split('='); pairs[t] = r; i += 1
    pairs = pairs or DEFAULT
    cars = load_cars(html)
    meta = json.load(open(f'{refdir}/meta.json'))
    os.makedirs(out, exist_ok=True)
    for t, ref in pairs.items():
        if t not in cars:
            print(f'{t:7s} fehlt in CARS'); continue
        res, tiles, L = compare(cars[t], ref, refdir)
        m = meta[ref]
        sheet = Image.new('RGB', (480 + 240 + 480 + 20, 260), (20, 14, 28))
        x = 0
        for im in tiles:
            sheet.paste(im, (x, 20)); x += im.width + 10
        ImageDraw.Draw(sheet).text((4, 4), f"{t} vs {ref}   IoU Seite {res['side']:.2f}  Front {res['front']:.2f}  oben {res['top']:.2f}  gesamt {res['gesamt']:.3f}   rot=fehlt blau=zuviel", fill=(255, 210, 90))
        sheet.save(f'{out}/{t}.png')
        print(f"{t:7s} {ref:16s} Seite {res['side']:.3f} Front {res['front']:.3f} oben {res['top']:.3f} | gesamt {res['gesamt']:.3f}"
              f"   Maße L/H ref {m['L']/m['H']:.2f}  W/L ref {m['W']/m['L']:.2f}")


if __name__ == '__main__':
    main()
