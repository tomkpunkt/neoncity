#!/usr/bin/env python3
"""Kenney Car Kit (CC0, www.kenney.nl) als kompakte Fahrzeugdaten in index.html übernehmen.

Liest die GLB-Dateien direkt, dreht sie in unser System (vorn = +x, seitlich = z), skaliert auf die
Länge des jeweiligen CARS-Typs und legt je Ecke eine Materialklasse aus der Kenney-Farbpalette fest:
  0 Kunststoff/Unterboden  1 Lack (wird je Auto eingefärbt)  2 Glas  3 Scheinwerfer  4 Rücklicht
  5 Blaulicht rot  6 Blaulicht blau  7 Chrom  8 Taxischild
Die Räder werden getrennt gespeichert (eigene Geometrie je Seite), damit sie sich drehen können.
Ergebnis ersetzt in index.html den Block zwischen /*KENNEY-BEGIN*/ und /*KENNEY-END*/.

Aufruf: python3 tools/kenney_import.py "<Car Kit>/Models/GLB format" [index.html]
"""
import base64, json, struct, sys, pathlib
import numpy as np
from PIL import Image

SRC = pathlib.Path(sys.argv[1])
HTML = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else pathlib.Path(__file__).resolve().parent.parent / 'index.html'
# unser Typ: (Kenney-Modell, Länge in Feldern)
MAP = {'hatch': ('sedan', .68), 'taxi': ('taxi', .72), 'van': ('delivery', .8), 'pickup': ('truck', .76),
       'suv': ('suv', .74), 'sport': ('sedan-sports', .74), 'police': ('police', .72)}
CM = np.array(Image.open(SRC / 'Textures' / 'colormap.png').convert('RGB'), np.float32)


def glb(path):
    b = path.read_bytes()
    jl = struct.unpack('<I', b[12:16])[0]
    j = json.loads(b[20:20 + jl])
    off = 20 + jl
    bl = struct.unpack('<I', b[off:off + 4])[0]
    binc = b[off + 8:off + 8 + bl]
    DT = {5126: np.float32, 5123: np.uint16, 5125: np.uint32, 5121: np.uint8}
    NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}

    def acc(i):
        a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]
        o = v.get('byteOffset', 0) + a.get('byteOffset', 0); n = NC[a['type']]; t = DT[a['componentType']]
        st = v.get('byteStride', 0) or n * np.dtype(t).itemsize
        raw = np.frombuffer(binc, np.uint8, count=st * (a['count'] - 1) + n * np.dtype(t).itemsize, offset=o)
        return np.lib.stride_tricks.as_strided(raw.view(np.uint8), (a['count'], n * np.dtype(t).itemsize), (st, 1)).copy().view(t).reshape(a['count'], n)

    def trs(nd):
        m = np.eye(4)
        if 'matrix' in nd: return np.array(nd['matrix']).reshape(4, 4).T
        t = nd.get('translation', [0, 0, 0]); r = nd.get('rotation', [0, 0, 0, 1]); s = nd.get('scale', [1, 1, 1])
        x, y, z, w = r
        R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                      [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                      [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
        m[:3, :3] = R * np.array(s); m[:3, 3] = t
        return m
    out = []

    def walk(i, M):
        nd = j['nodes'][i]; W = M @ trs(nd)
        if 'mesh' in nd:
            for pr in j['meshes'][nd['mesh']]['primitives']:
                A = pr['attributes']
                out.append(dict(name=nd.get('name', ''), M=W, pos=acc(A['POSITION']), nrm=acc(A['NORMAL']),
                                uv=acc(A['TEXCOORD_0']), idx=acc(pr['indices']).ravel().astype(np.int64)))
        for c in nd.get('children', []): walk(c, W)
    for r in j['scenes'][j.get('scene', 0)]['nodes']: walk(r, np.eye(4))
    return out


def cls_of(cell, y, model):
    cx, cy = cell
    if cy in (2, 3) and model != 'police': return 1
    if cx == 1 and cy >= 6: return 2
    if cx == 3 and cy >= 6: return 3
    if cx == 5 and cy >= 6: return 5 if model == 'police' and y > .9 else 4
    if cx == 7 and cy >= 6: return 6
    if model == 'taxi' and cx == 13 and y > 1.3: return 8
    if model == 'delivery' and cx == 13 and cy in (4, 5): return 1      # Koffer bekommt die Lackfarbe
    if cx == 13 and cy in (4, 5) and model != 'police': return 7
    return 0


def to_ours(p):   # Kenney: vorn +z, seitlich x  ->  unser System: vorn +x, seitlich z (Drehung um y, keine Spiegelung)
    return np.stack([p[:, 2], p[:, 1], -p[:, 0]], 1)


def pack(pos, nrm, col, cls, idx):
    """Ecken zusammenfassen und als Base64 kodieren: Kopf, int16-Positionen, int8-Normalen, RGB, Klasse, Indizes."""
    key = np.concatenate([np.round(pos, 5), np.round(nrm, 3), col, cls[:, None]], 1)
    uk, inv = np.unique(key, axis=0, return_inverse=True)
    inv = inv.ravel()
    first = np.zeros(len(uk), int); first[inv[::-1]] = np.arange(len(inv))[::-1]
    P, Nn, C, K = pos[first], nrm[first], col[first], cls[first]
    q = float(np.abs(P).max()) or 1.0
    ix = inv[idx]
    blob = (struct.pack('<fII', q, len(P), len(ix)) + (np.round(P / q * 32767).astype('<i2')).tobytes()
            + (np.round(Nn * 127).astype('i1')).tobytes() + C.astype('u1').tobytes() + K.astype('u1').tobytes()
            + (b'\0' * ((4 - (len(P) * 11) % 4) % 4)) + ix.astype('<u2').tobytes())
    return base64.b64encode(blob).decode(), len(ix) // 3


data, wheels = {}, {}
for ours, (model, L) in MAP.items():
    parts = glb(SRC / f'{model}.glb')
    allp = np.concatenate([(np.c_[p['pos'], np.ones(len(p['pos']))] @ p['M'].T)[:, :3] for p in parts])
    lo, hi = allp.min(0), allp.max(0)
    s = L / (hi[2] - lo[2])                     # auf Länge des Spieltyps skalieren
    cz = (lo[2] + hi[2]) / 2; cx = (lo[0] + hi[0]) / 2
    P, N, C, K, I, base = [], [], [], [], [], 0
    wl = []
    for p in parts:
        wp = (np.c_[p['pos'], np.ones(len(p['pos']))] @ p['M'].T)[:, :3]
        if p['name'].startswith('wheel'):
            c = (wp.min(0) + wp.max(0)) / 2
            side = 'l' if c[0] > cx else 'r'
            g = (p['pos'] - (p['pos'].min(0) + p['pos'].max(0)) / 2)          # Kenney-Ausrichtung und -Maße behalten: Achse = x
            u = p['uv']; cell = np.stack([np.clip((u[:, 0] * 16).astype(int), 0, 15), np.clip((u[:, 1] * 8).astype(int), 0, 7)], 1)
            col = CM[np.clip((u[:, 1] * CM.shape[0]).astype(int), 0, CM.shape[0] - 1), np.clip((u[:, 0] * CM.shape[1]).astype(int), 0, CM.shape[1] - 1)]
            if side == 'l':                              # linke Räder = rechte Radform, um 180° gedreht
                co = to_ours(((c - np.array([cx, 0, cz])) * s)[None])[0]
                wl.append([round(float(co[0]), 4), round(float(co[1]), 4), round(float(co[2]), 4), 'L', round(float(s), 4)]); continue
            pk = pack(np.round(g, 3), np.round(p['nrm'], 2), col, np.zeros(len(g), int), p['idx'])
            key = next((k for k, v in wheels.items() if v == pk), None)       # gleiche Radform nur einmal speichern
            if key is None: key = f'w{len(wheels)}'; wheels[key] = pk
            co = to_ours(((c - np.array([cx, 0, cz])) * s)[None])[0]
            wl.append([round(float(co[0]), 4), round(float(co[1]), 4), round(float(co[2]), 4), key, round(float(s), 4)])
            continue
        q = to_ours((wp - np.array([cx, 0, cz])) * s)
        n = to_ours(p['nrm'] @ p['M'][:3, :3].T)
        u = p['uv']
        px = np.clip((u[:, 0] * CM.shape[1]).astype(int), 0, CM.shape[1] - 1); py = np.clip((u[:, 1] * CM.shape[0]).astype(int), 0, CM.shape[0] - 1)
        col = CM[py, px]
        cl = np.zeros(len(q), int)
        for t in range(0, len(p['idx']), 3):       # Klasse je Dreieck (eine Palettenzelle pro Fläche)
            a = p['idx'][t:t + 3]
            cell = (int(u[a[0], 0] * 16), int(u[a[0], 1] * 8))
            cl[a] = cls_of(cell, float(wp[a, 1].mean()), model)
        paint = cl == 1
        if paint.any():                            # Lack: nur die Helligkeit der Palette behalten, Farbe kommt je Auto
            lum = col @ np.array([.299, .587, .114])
            ref = np.median(lum[paint]) or 1
            col[paint] = np.clip(lum[paint] / ref * 200, 0, 255)[:, None]
        P.append(q); N.append(n); C.append(col); K.append(cl); I.append(p['idx'] + base); base += len(q)
    rk = next(w[3] for w in wl if w[3] != 'L')
    for w in wl:
        if w[3] == 'L': w[3] = rk; w.append(1)
    b64, tris = pack(np.concatenate(P), np.concatenate(N), np.concatenate(C), np.concatenate(K), np.concatenate(I))
    data[ours] = {'m': model, 'b': b64, 'w': wl, 'h': round(float((hi[1] - lo[1]) * s), 3)}
    print(f'{ours:7s} {model:13s} {tris:5d} Dreiecke  {len(b64) / 1024:5.1f} KB', file=sys.stderr)

js = ('/*KENNEY-BEGIN*/\n// Fahrzeugmodelle: Kenney Car Kit (CC0, www.kenney.nl), umgewandelt mit tools/kenney_import.py\n'
      'const KCAR=' + json.dumps(data, separators=(',', ':')) + ',KWHEEL=' + json.dumps(wheels, separators=(',', ':')) + ';\n/*KENNEY-END*/')
src = HTML.read_text(encoding='utf-8')
a, b = src.find('/*KENNEY-BEGIN*/'), src.find('/*KENNEY-END*/')
if a < 0 or b < 0:
    sys.exit('Marker /*KENNEY-BEGIN*/ … /*KENNEY-END*/ fehlen in index.html')
HTML.write_text(src[:a] + js + src[b + len('/*KENNEY-END*/'):], encoding='utf-8')
print('geschrieben:', HTML, f'({len(js) / 1024:.0f} KB Daten)', file=sys.stderr)

