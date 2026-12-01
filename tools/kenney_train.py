#!/usr/bin/env python3
"""Magnetbahn-Zug aus dem Kenney Train Kit (CC0, www.kenney.nl) in index.html übernehmen.

Verwendet den Hochgeschwindigkeitszug: „train-electric-bullet-a“ als Triebkopf (an beiden Enden, einmal
gedreht), „train-electric-bullet-c“ als Mittelwagen. Die Drehgestelle (wheels-*) fallen weg, weil die
Magnetbahn schwebt. Format und Materialklassen wie bei den Autos (tools/kenney_import.py):
  0 Palettenfarbe  1 Lack (nur Helligkeit)  2 Glas (Frontscheibe)  3 Scheinwerfer (hinten: 4 Rücklicht)  8 erleuchtete Fenster
Ergebnis ersetzt in index.html den Block zwischen /*KTRAIN-BEGIN*/ und /*KTRAIN-END*/.

Aufruf: python3 tools/kenney_train.py "<Train Kit>/Models/GLB format" [index.html]
"""
import ast, json, sys, pathlib
import numpy as np
from PIL import Image

# glb(), to_ours() und pack() aus dem Auto-Import übernehmen, ohne dessen Hauptteil auszuführen
_src = (pathlib.Path(__file__).resolve().parent / 'kenney_import.py').read_text(encoding='utf-8')
_mod = ast.parse(_src)
_mod.body = [n for n in _mod.body if isinstance(n, (ast.Import, ast.ImportFrom)) or (isinstance(n, ast.FunctionDef) and n.name in ('glb', 'to_ours', 'pack'))]
exec(compile(_mod, 'kenney_import.py', 'exec'))

SRC = pathlib.Path(sys.argv[1])
HTML = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else pathlib.Path(__file__).resolve().parent.parent / 'index.html'
CM = np.array(Image.open(SRC / 'Textures' / 'colormap.png').convert('RGB'), np.float32)
LEN = .7                                   # Länge des Mittelwagens in Feldern (TCAR im Spiel)
CELLS = {(3, 6): 1, (3, 7): 1,             # Wagenkasten weiß: Lack
         (1, 6): 8, (1, 7): 8,             # Fensterscheiben: von innen erleuchtet
         (13, 4): 3, (13, 5): 3}           # Scheinwerfer; alles andere behält die Palettenfarbe


def part(model, s):
    P, N, C, K, I, base = [], [], [], [], [], 0
    for p in glb(SRC / f'{model}.glb'):
        if p['name'].startswith('wheel'):
            continue
        wp = (np.c_[p['pos'], np.ones(len(p['pos']))] @ p['M'].T)[:, :3]
        q = to_ours(wp * s)
        n = to_ours(p['nrm'] @ p['M'][:3, :3].T)
        u = p['uv']
        col = CM[np.clip((u[:, 1] * CM.shape[0]).astype(int), 0, CM.shape[0] - 1), np.clip((u[:, 0] * CM.shape[1]).astype(int), 0, CM.shape[1] - 1)]
        cl = np.zeros(len(q), int)
        for t in range(0, len(p['idx']), 3):
            a = p['idx'][t:t + 3]
            cl[a] = CELLS.get((int(u[a[0], 0] * 16), int(u[a[0], 1] * 8)), 0)
            if cl[a[0]] == 8 and wp[a, 2].mean() > .3:   # Frontscheibe des Triebkopfs: Glas mit Spiegelung statt Innenlicht
                cl[a] = 2
        paint = cl == 1
        if paint.any():
            lum = col @ np.array([.299, .587, .114])
            col[paint] = np.clip(lum[paint] / (np.median(lum[paint]) or 1) * 200, 0, 255)[:, None]
        P.append(q); N.append(n); C.append(col); K.append(cl); I.append(p['idx'] + base); base += len(q)
    P = np.concatenate(P)
    P[:, 1] -= P[:, 1].min()               # Unterkante auf 0: der Zug schwebt knapp über dem Fahrweg
    b64, tris = pack(P, np.concatenate(N), np.concatenate(C), np.concatenate(K), np.concatenate(I))
    print(f'{model:26s} {tris:5d} Dreiecke  {len(b64) / 1024:5.1f} KB  Länge {np.ptp(P[:, 0]):.3f}  Höhe {np.ptp(P[:, 1]):.3f}', file=sys.stderr)
    return b64


mid = glb(SRC / 'train-electric-bullet-c.glb')
lo = min(float(p['pos'][:, 2].min()) for p in mid if not p['name'].startswith('wheel'))
hi = max(float(p['pos'][:, 2].max()) for p in mid if not p['name'].startswith('wheel'))
s = LEN / (hi - lo)                        # beide Wagen im selben Maßstab
data = {'head': part('train-electric-bullet-a', s), 'mid': part('train-electric-bullet-c', s)}
js = ('/*KTRAIN-BEGIN*/\n// Magnetbahn: Kenney Train Kit (CC0, www.kenney.nl), umgewandelt mit tools/kenney_train.py\n'
      'const KTRAIN=' + json.dumps(data, separators=(',', ':')) + ';\n/*KTRAIN-END*/')
src = HTML.read_text(encoding='utf-8')
a, b = src.find('/*KTRAIN-BEGIN*/'), src.find('/*KTRAIN-END*/')
if a < 0 or b < 0:
    sys.exit('Marker /*KTRAIN-BEGIN*/ … /*KTRAIN-END*/ fehlen in index.html')
HTML.write_text(src[:a] + js + src[b + len('/*KTRAIN-END*/'):], encoding='utf-8')
print('geschrieben:', HTML, f'({len(js) / 1024:.0f} KB Daten)', file=sys.stderr)
