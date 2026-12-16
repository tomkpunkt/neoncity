#!/usr/bin/env python3
"""Messwerte und feste Ansichten für Gebäude und Umgebung.

Lädt die Startstadt wie der Smoke-Test, misst Bauzeit, Instanzen, Draw-Calls, Dreiecke und Bildzeit
und speichert neun feste Ansichten (Übersicht, schräg, Straße, Dächer, Fassade nah, Tag, Spitze, Container, Pagode).
Dazu kommen zwei Bildwerte je Ansicht: Detaildichte (mittlere Kantenstärke) und Farbvielfalt
(belegte Farbtöne mit nennenswertem Anteil). Ergebnis: <ziel>/metriken.json und <ziel>/<ansicht>.png.

Aufruf: python3 tests/metriken.py <ziel>   (Umgebung wie beim Smoke-Test: NEON_LIBCACHE, NEON_CHROME)
"""
import json, pathlib, sys
import numpy as np
from PIL import Image, ImageFilter
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import pruefung as P
from playwright.sync_api import sync_playwright

ZIEL = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else '/tmp/neon-metriken')
ZIEL.mkdir(parents=True, exist_ok=True)
# Ziel x,y,z, Abstand, Polarwinkel, Azimut
ANSICHTEN = {'1_uebersicht': (0, 2.6, 0, 23.5, 1.07, .78), '2_schraeg': (0, 2, 0, 15, 1.0, 2.2),
             '3_strasse': None, '4_daecher': (-1, 5, -1, 8, .85, -1.2), '5_fassade': None, '6_tag': (0, 2, 0, 15, 1.0, 2.2), '7_spitze': None, '8_container': None, '9_pagode': None}


def bildwerte(pfad):
    im = Image.open(pfad).convert('RGB')
    g = np.asarray(im.convert('L').filter(ImageFilter.FIND_EDGES), np.float32)
    hsv = np.asarray(im.convert('HSV'), np.float32)
    sat = hsv[..., 1] > 60
    hist = np.bincount((hsv[..., 0][sat] / 256 * 24).astype(int), minlength=24) / max(1, sat.sum())
    return {'detail': round(float(g.mean()), 2), 'farbtoene': int((hist > .02).sum())}


P.libs_holen()
with sync_playwright() as p:
    b, pg, meld = P.seite(p, 1400, 860)
    pg.evaluate('NEON.autoRes=false')   # Bildzeit-Regelung aus: gemessen wird Q1 mit Nenn-Pixeldichte
    pg.wait_for_timeout(6000)
    pg.evaluate('NEON.killIntro()'); pg.evaluate('NEON.setQuality(1,true)'); pg.evaluate('NEON.setTilt(true)')
    pg.evaluate("document.body.classList.add('photo')")
    pg.wait_for_timeout(1500)
    m = pg.evaluate('''(()=>{for(let k=0;k<3;k++)NEON.rebuild();const tt=[];for(let k=0;k<15;k++){const t0=performance.now();NEON.rebuild();tt.push(performance.now()-t0)}tt.sort((a,b)=>a-b);const ms=tt[7];   // Median aus 15 Neubauten nach 3 Aufwärmläufen
      let inst=0,buckets=0;for(const k in NEON.B){const n=NEON.B[k].n;inst+=n;if(n)buckets++}
      const G=NEON.G;let bauten=0,etagen=0,stile=[0,0,0,0],hoehen=new Set();for(const c of G){if(!c.m)continue;bauten++;etagen+=c.m.toString(2).split('1').length-1;stile[c.s]++;hoehen.add(NEON.topOf(c.m))}
      return{bauzeit_ms:+ms.toFixed(1),instanzen:inst,eimer_belegt:buckets,gebaeudefelder:bauten,etagen,stile,hoehenstufen:hoehen.size}})()''')
    st = pg.evaluate('''(()=>{let best=null,bd=1e9;for(let j=0;j<20;j++)for(let i=0;i<20;i++){const a=NEON.roadAxis(i,j);if(a!==1&&a!==2)continue;const c=NEON.G[j*20+i];if(c.m)continue;const d=Math.hypot(i-9.5,j-9.5);if(d<bd){bd=d;best=[i-9.5,j-9.5,a]}}return best})()''')
    if st:
        x, z, a = st
        ANSICHTEN['3_strasse'] = (x, .3, z, 6, 1.2, (0 if a == 2 else 1.5708))
    hoch = pg.evaluate('''(()=>{let best=null,bh=0;for(let j=0;j<20;j++)for(let i=0;i<20;i++){const c=NEON.G[j*20+i];if(!c.m)continue;const t=NEON.topOf(c.m);if(t>bh){bh=t;best=[i,j,t]}}
      const[i0,j0,t]=best;let az=0,sc=1e9;for(let k=0;k<8;k++){const a=k*Math.PI/4;let s=0;for(let r=1;r<=6;r++){const i=Math.round(i0+Math.sin(a)*r),j=Math.round(j0+Math.cos(a)*r),c=NEON.G[j*20+i];if(c&&c.m)s+=NEON.topOf(c.m)/r}if(s<sc){sc=s;az=a}}
      return[i0-9.5,j0-9.5,t,az]})()''')   # freieste Blickrichtung auf das höchste Gebäude
    if hoch:
        x, z, t, az = hoch
        ANSICHTEN['5_fassade'] = (x, 1.6, z, 6.5, 1.3, az)
        ANSICHTEN['7_spitze'] = (x, .14 + t * .62, z, 7.5, 1.12, az)   # Krone des höchsten Gebäudes
    for n, sty in (('8_container', 2), ('9_pagode', 3)):   # höchstes Gebäude des Stils, freie Blickrichtung
        v = pg.evaluate(f'''(()=>{{let best=null,bh=0;for(let j=0;j<20;j++)for(let i=0;i<20;i++){{const c=NEON.G[j*20+i];if(!c.m||c.s!=={sty})continue;const t=NEON.topOf(c.m);if(t>bh){{bh=t;best=[i,j,t]}}}}
          if(!best)return null;const[i0,j0,t]=best;let az=0,sc=1e9;for(let k=0;k<8;k++){{const a=k*Math.PI/4;let s=0;for(let r=1;r<=6;r++){{const i=Math.round(i0+Math.sin(a)*r),j=Math.round(j0+Math.cos(a)*r),c=NEON.G[j*20+i];if(c&&c.m)s+=NEON.topOf(c.m)/r}}if(s<sc){{sc=s;az=a}}}}
          return[i0-9.5,j0-9.5,t,az]}})()''')
        if v:
            x, z, t, az = v
            ANSICHTEN[n] = (x, .14 + t * .31, z, 3.2 + t * .45, 1.15, az)
    calls = {}
    for n, v in ANSICHTEN.items():
        if not v:
            continue
        tx, ty, tz, r, phi, th = v
        pg.evaluate(f"NEON.setHour({12 if n in ('6_tag', '8_container') else 22})")
        pg.evaluate(f"NEON.setTilt({'false' if n in ('5_fassade', '8_container', '9_pagode') else 'true'})")
        pg.evaluate(f"""(()=>{{const c=NEON.controls,cam=NEON.camera;c.minDistance=1;c.target.set({tx},{ty},{tz});cam.position.set({tx}+{r}*Math.sin({phi})*Math.sin({th}),{ty}+{r}*Math.cos({phi}),{tz}+{r}*Math.sin({phi})*Math.cos({th}));c.update()}})()""")
        pg.wait_for_timeout(2800)
        pg.screenshot(path=str(ZIEL / f'{n}.png'))
        calls[n] = pg.evaluate('''new Promise(res=>{const inf=NEON.renderer.info;inf.autoReset=false;requestAnimationFrame(()=>{inf.reset();requestAnimationFrame(()=>{const i=inf.render;const o={calls:i.calls,dreiecke:i.triangles};inf.autoReset=true;res(o)})})})''')   # ein ganzes Bild inkl. Schatten und Nachbearbeitung
        calls[n]['bild_ms'] = pg.evaluate('''new Promise(res=>{const t=[];let l=0;const f=now=>{if(l)t.push(now-l);l=now;if(t.length<20)requestAnimationFrame(f);else{t.sort((a,b)=>a-b);res(+t[10].toFixed(1))}};requestAnimationFrame(f)})''')   # Bildzeit: Median aus 20 Frames (Software-Renderer, nur relativ vergleichbar)
    fehler = [x for x in meld if 'ERR_FAILED' not in x]
    b.close()
m['ansichten'] = {n: {**calls.get(n, {}), **bildwerte(ZIEL / f'{n}.png')} for n in calls}
m['seitenfehler'] = fehler
(ZIEL / 'metriken.json').write_text(json.dumps(m, indent=1, ensure_ascii=False))
print(json.dumps(m, ensure_ascii=False))
