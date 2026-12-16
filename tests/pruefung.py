"""Rauchtest für Neon City mit Playwright (Python).

Aufruf:  python3 tests/pruefung.py [ausgabeordner]

- Holt three.js, GSAP und Tone.js in genau den Versionen aus index.html per `npm pack`
  in einen Zwischenspeicher (Standard: <tmp>/neonstadt-libs, änderbar mit NEON_LIBCACHE)
  und leitet die CDN-Adressen dorthin um. So läuft der Test auch ohne Zugriff auf das CDN.
  Vorgehen nach gamedev/techniken/playwright-canvas-pruefung ("CDN-Bibliotheken aus npm einspielen").
- Chrome-Pfad über NEON_CHROME, sonst das von Playwright installierte Chromium.
- Screenshots landen im Ausgabeordner (Standard: <tmp>/neonstadt-pruefung), nie im Projektordner.
- Exit-Code 1, sobald eine Prüfung fehlschlägt.
"""
import os
import sys
import pathlib
import subprocess
import tempfile

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
LIBS = {'three': '0.170.0', 'gsap': '3.12.5', 'tone': '14.8.49'}
CACHE = pathlib.Path(os.environ.get('NEON_LIBCACHE', pathlib.Path(tempfile.gettempdir()) / 'neonstadt-libs'))
OUT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else pathlib.Path(tempfile.gettempdir()) / 'neonstadt-pruefung')
FEHLER = []


def libs_holen():
    html = (ROOT / 'index.html').read_text(encoding='utf-8')
    for name, ver in LIBS.items():
        if f'{name}@{ver}' not in html:
            sys.exit(f'Version {name}@{ver} steht nicht in index.html – LIBS in diesem Skript anpassen.')
        ziel = CACHE / f'{name}-{ver}'
        if (ziel / 'package').exists():
            continue
        ziel.mkdir(parents=True, exist_ok=True)
        tgz = subprocess.check_output(['npm', 'pack', f'{name}@{ver}', '--silent'], cwd=ziel, text=True).strip().splitlines()[-1]
        subprocess.check_call(['tar', 'xzf', tgz], cwd=ziel)


def umleiten(route):
    url = route.request.url
    for name, ver in LIBS.items():
        marke = f'{name}@{ver}/'
        if marke in url:
            pfad = CACHE / f'{name}-{ver}' / 'package' / url.split(marke, 1)[1]
            if pfad.exists():
                return route.fulfill(path=str(pfad), content_type='application/javascript')
    return route.abort()


def pruefe(name, ok, info=''):
    print(('ok    ' if ok else 'FEHLER ') + name + (f'  ({info})' if info else ''))
    if not ok:
        FEHLER.append(name)


def seite(p, w, h, touch=False):
    args = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']
    exe = os.environ.get('NEON_CHROME')
    browser = p.chromium.launch(executable_path=exe, args=args) if exe else p.chromium.launch(args=args)
    ctx = browser.new_context(viewport={'width': w, 'height': h}, has_touch=touch, is_mobile=touch)
    pg = ctx.new_page()
    meldungen = []
    pg.on('pageerror', lambda e: meldungen.append(str(e)))
    pg.on('console', lambda m: meldungen.append(m.text) if m.type == 'error' else None)
    pg.route('https://cdn.jsdelivr.net/**', umleiten)
    pg.route('https://fonts.googleapis.com/**', lambda r: r.fulfill(body='', content_type='text/css'))
    pg.route('https://fonts.gstatic.com/**', lambda r: r.abort())
    pg.goto((ROOT / 'index.html').as_uri())
    pg.wait_for_function('!!window.NEON', timeout=30000)
    return browser, pg, meldungen


def proj(pg, x, y, z):
    return pg.evaluate(f'NEON.project({x},{y},{z})')


LEER = "NEON.G=Array.from({length:400},()=>({g:0,m:0,s:0,c:0,sg:[]}));NEON.rebuild()"
D, H = 0.14, 0.62
BAUTEN = "NEON.G.filter(c=>c.m)"


def fortschritt(pg):
    """Aufträge, Baugebiet und Freischaltungen (frischer Spielstand)."""
    pruefe('Baugebiet 14 × 14 am Anfang', pg.evaluate('[NEON.inArea(2,2),NEON.inArea(3,3),NEON.inArea(16,16),NEON.inArea(17,10)]') == [False, True, True, False])
    pg.evaluate(LEER + ";NEON.progReset();NEON.setTool('build')")
    u0 = pg.evaluate('NEON.undoN')
    pg.mouse.click(*proj(pg, wxp(1), 0.02, wxp(10)))
    aussen, u1 = pg.evaluate('[NEON.G[10*20+1].m,NEON.undoN]')
    pg.evaluate('NEON.PROG.cnt.floors=29')
    pg.mouse.click(*proj(pg, wxp(10), 0.02, wxp(10)))
    pg.wait_for_timeout(300)
    innen, erledigt = pg.evaluate('NEON.G[10*20+10].m'), pg.evaluate('[!!NEON.PROG.done.wohn,NEON.PROG.styles.includes(0)]')
    pruefe('Außerhalb des Baugebiets wird nicht gebaut, innen schon', aussen == 0 and innen > 0, f'außen {aussen}, innen {innen}')
    erg = pg.evaluate("(()=>{const p=NEON.rectPlan({i0:0,i1:4,j0:10,j1:10,tool:'build',Lb:0,s:0,c:0}),q=NEON.rectPlan({i0:0,i1:1,j0:10,j1:10,tool:'build',Lb:0,s:0,c:0});return[p.cells.length,!!q.refuse]})()")
    pruefe('Rechteck über den Rand des Baugebiets baut innen, ganz außen wird abgelehnt', erg == [2, True], str(erg))
    erg = pg.evaluate("(()=>{const G=NEON.G,c=G[11*20+11],f=()=>NEON.PROG.cnt.floors;NEON.progCommit();const f0=f();c.m|=2;NEON.progCommit();const f1=f();c.m&=~2;NEON.progCommit();c.m|=2;NEON.progCommit();return[f1-f0,f()-f0]})()")
    pruefe('Abreißen und Neubauen zählt für Aufträge nur einmal', erg == [1, 1], str(erg))
    pruefe('Abgelehnter Klick legt keinen Rückgängig-Schritt an, gebauter schon', u1 == u0 and pg.evaluate('NEON.undoN') == u0 + 1, f'{u0} → {u1} → {pg.evaluate("NEON.undoN")}')
    pruefe('Auftrag „Wohnraum“ erfüllt und Stil „Konzern“ frei', erledigt == [True, True], str(erledigt))
    pg.click('#bGoals')
    pg.wait_for_timeout(300)
    karten = pg.evaluate("document.querySelectorAll('#gList .card').length")
    pg.click('[data-gt="erf"]')
    abzeichen = pg.evaluate("[document.querySelectorAll('#gList .badge').length,document.querySelectorAll('#gList .badge.got').length]")
    pg.screenshot(path=str(OUT / 'auftraege.png'))
    pg.click('#gClose')
    pruefe('Panel zeigt Aufträge und Erfolge', karten >= 6 and abzeichen[0] >= 10 and abzeichen[1] >= 1, f'{karten} Aufträge, Abzeichen {abzeichen}')


def licht(pg, meldungen):
    """AAA-LICHT: Neon-Lichtkarte (P1) und Höhenkarte (P4)."""
    erg = pg.evaluate(LEER + """;(()=>{const L=NEON.licht;L.flush();const b0=L.bakes,lum=v=>v[0]+v[1]+v[2],G=NEON.G;let leer=0;for(let x=-9;x<=9;x+=.5)for(let z=-9;z<=9;z+=.5)leer=Math.max(leer,lum(L.at(x,z)));
      const mk=sg=>{G[10*20+10]={g:0,m:63,s:1,c:0,sg,na:1};for(const n of[11*20+10,11*20+9,11*20+11])G[n]={g:1,m:0,s:0,c:0,sg:[]};NEON.rebuild();L.flush()};
      mk([]);const M=NEON.B.sign,n0=M.n;mk([[1,2,0]]);if(M.n<=n0)return{fehler:'kein Schild'};const o=M.n-1,sx=M.M[o*16+12],sz=M.M[o*16+14],col=Array.from(M.C.slice(o*3,o*3+3)),mit=L.at(sx,sz);mk([]);const ohne=L.at(sx,sz);
      const d=[0,1,2].map(k=>mit[k]-ohne[k]),fern=L.at(sx+6,sz+6);return{bakes:L.bakes-b0,leer,ms:L.ms,d,col,fern:lum(fern),w:L.lm.value.image.width,on:L.on.value}})()""")
    pruefe('Lichtkarte wird bei jedem Neubau gebacken (Textur da, leer = schwarz)', erg.get('bakes', 0) >= 3 and erg.get('w') == 128 and erg.get('leer', 1) < 1e-4 and erg.get('on') == 1, str(erg))
    d, col = erg.get('d', [0, 0, 0]), erg.get('col', [0, 0, 0])
    pruefe('Leuchtschild färbt die Lichtkarte daneben in seiner Farbe', sum(d) > 0.05 and d.index(max(d)) == col.index(max(col)) and erg.get('fern', 1) < 0.02, f"Zuwachs {[round(v, 3) for v in d]}, Schildfarbe {[round(v, 2) for v in col]}, fern {erg.get('fern')}, {erg.get('ms', 0):.0f} ms")
    # P4: Höhenkarte, Sperrmaske gegen Light Leaking, Stärke je Stufe
    erg = pg.evaluate(LEER + """;(()=>{const L=NEON.licht,G=NEON.G;G[10*20+10]={g:0,m:1023,s:0,c:0,sg:[],na:1};NEON.rebuild();L.flush();
      return{dach:L.hAt(0.5,0.5),frei:L.hAt(7,7),fuss:L.hAt(1.1,0.5),gasse:L.hAt(1.6,0.5)}})()""")
    pruefe('Höhenkarte: Turm mit 10 Etagen, freies Feld 0, Fassadenfuß mit Kontakt-/Himmelsverdeckung', erg['dach'][0] > 6.2 and max(erg['frei']) < 0.01 and erg['fuss'][1] > 0.5 and erg['fuss'][2] > erg['gasse'][2] > 0.1, str({k: [round(x, 2) for x in v] for k, v in erg.items()}))
    erg = pg.evaluate(LEER + """;(()=>{const L=NEON.licht,G=NEON.G,src=[[0.5,1.0,-0.25,3,0,3,1]],lum=v=>v[0]+v[1]+v[2];
      const mess=wand=>{for(const i of[9,10,11])G[10*20+i]=wand?{g:0,m:3,s:1,c:0,sg:[],na:1}:{g:0,m:0,s:0,c:0,sg:[]};NEON.rebuild();L.flush();const a=[L.at(0.5,-0.4),L.at(0.5,1.4)];NEON.lichtBake(src);const b=[L.at(0.5,-0.4),L.at(0.5,1.4)];return[lum(b[0])-lum(a[0]),lum(b[1])-lum(a[1])]};
      return{offen:mess(false),wand:mess(true)}})()""")
    o, w = erg['offen'], erg['wand']
    pruefe('Lichtkarte leckt nicht durch Wände (Sperrmaske aus der Höhenkarte)', o[1] > 0.02 and w[0] > 0.02 and w[1] < 0.2 * o[1], f'offen vorn/hinten {o[0]:.3f}/{o[1]:.3f}, mit Wand {w[0]:.3f}/{w[1]:.3f}')
    stufen = pg.evaluate("(()=>{const r=[];for(const q of[0,1,2]){NEON.setQuality(q,false);r.push([NEON.licht.sky.value,NEON.licht.cs.value])}NEON.setQuality(1,false);return r})()")
    pg.wait_for_timeout(1500)
    shader = [m for m in meldungen if 'Shader Error' in m or 'WebGLProgram' in m or 'AAA-LICHT' in m]
    pruefe('Höhenkarten-AO je Stufe (Schonend voll, ab Hoch schwächer) und Shader fehlerfrei', stufen[0] == [1, 1] and stufen[1][0] < 1 and stufen[1] == stufen[2] and not shader, f"{stufen}; {'; '.join(shader[:2])}")


def wxp(i):
    return i - 9.5


def desktop(p):
    browser, pg, meldungen = seite(p, 1400, 860)
    pg.wait_for_timeout(6000)
    pg.evaluate('NEON.killIntro()')
    st = pg.evaluate('NEON.STATS')
    pruefe('Startviertel erzeugt', st['floors'] > 100, f"{st['floors']} Etagen")
    pruefe('Autos auf den Straßen', pg.evaluate('NEON.gcars') > 0, f"{pg.evaluate('NEON.gcars')} Autos")
    pg.screenshot(path=str(OUT / 'start.png'))
    fortschritt(pg)
    pg.evaluate('NEON.PROG.sandbox=true')   # die übrigen Prüfungen bauen überall und nutzen alles

    pg.evaluate(LEER)
    a, b = proj(pg, -1.5, 0, -1.5), proj(pg, 1.5, 0, 1.5)
    pg.mouse.move(*a)
    pg.mouse.down()
    for t in range(1, 11):
        pg.mouse.move(a[0] + (b[0] - a[0]) * t / 10, a[1] + (b[1] - a[1]) * t / 10)
    lbl = pg.evaluate("document.getElementById('lbl').textContent")
    pg.mouse.up()
    n = pg.evaluate(BAUTEN + '.length')
    pruefe('Fläche 4×4 aufziehen', n == 16 and lbl == '4 × 4', f'{n} Zellen, Etikett „{lbl}“')
    pruefe('Fläche ist ein Gebäude (gleicher Stil und gleiche Farbe)', pg.evaluate(f"new Set({BAUTEN}.map(c=>c.s+'/'+c.c)).size") == 1)

    pg.evaluate("NEON.setTool('shape')")
    p0 = proj(pg, 0, D + H, 0)
    pg.mouse.move(*p0)
    pg.wait_for_timeout(200)
    hl0 = pg.evaluate('NEON.hl.count')
    pg.mouse.down()
    for t in range(1, 11):
        pg.mouse.move(p0[0], p0[1] - t * 15)
    hl1 = pg.evaluate('NEON.hl.count')
    pg.mouse.up()
    hs = pg.evaluate(f'[...new Set({BAUTEN}.map(c=>NEON.topOf(c.m)))]')
    pruefe('Dach hochziehen (Push/Pull)', len(hs) == 1 and hs[0] > 3, f'Höhe {hs}')
    pruefe('Push/Pull-Fläche leuchtet beim Zeigen und Ziehen', hl0 == 16 and hl1 == 16, f'{hl0} / {hl1} Felder')

    q, qq = proj(pg, 2.0, D + 1.5 * H, 0.5), proj(pg, 4.0, D + 1.5 * H, 0.5)
    pg.mouse.move(*q)
    pg.mouse.down()
    for t in range(1, 11):
        pg.mouse.move(q[0] + (qq[0] - q[0]) * t / 10, q[1] + (qq[1] - q[1]) * t / 10)
    pg.mouse.up()
    n = pg.evaluate(BAUTEN + '.length')
    pruefe('Fassade herausziehen', n > 16, f'{n} Zellen')

    pg.evaluate("NEON.setTool('corner')")
    h = pg.evaluate('NEON.topOf(NEON.G.find(c=>c.m).m)')
    pg.mouse.click(*proj(pg, 0.5, D + h * H, 0.5))
    pruefe('Ganzes Gebäude abrunden (Dachmitte)', pg.evaluate(BAUTEN + '.every(c=>c.cn&&c.cn.every(v=>v===2))'))
    pg.wait_for_timeout(1200)
    pg.screenshot(path=str(OUT / 'formen.png'))

    vorher = pg.evaluate('NEON.snap()')
    pg.evaluate('NEON.undo()')
    meldung = pg.evaluate("document.querySelector('#toast').textContent")
    pg.evaluate('NEON.redo()')
    pruefe('Rückgängig und Wiederholen', pg.evaluate('NEON.snap()') == vorher)
    pruefe('Rückgängig meldet die Zahl der Felder', meldung.startswith(('Rückgängig ·', 'Undone ·')), meldung)
    pruefe('Stadt-Code Rundreise', pg.evaluate('(()=>{const s=NEON.snap();NEON.load(s);return NEON.snap()===s})()'))
    alt = '{"v":1,"app":"neonstadt","n":20,"cells":[[210,3,3,1,2,0],[211,3,4,1,2,1],[212,1,0,0,0,0]]}'
    erg = pg.evaluate(f"(()=>{{NEON.load({alt!r});const G=NEON.G;return[G[210].m,G[211].m,G[211].g,G[212].g]}})()")
    pruefe('Spielstand im alten Format 1 wird umgebaut', erg == [7, 14, 1, 1], str(erg))

    # Überhang: Seitenklick auf Höhe 3 setzt einen frei auskragenden Block, Rechtsklick nimmt eine Etage aus der Mitte
    pg.evaluate(LEER + ";NEON.G[10*20+10]={g:0,m:63,s:1,c:0,sg:[]};NEON.rebuild();NEON.setTool('build')")
    pg.mouse.click(*proj(pg, 1.0, D + 3.5 * H, 0.5))
    m = pg.evaluate('NEON.G[10*20+11].m')
    pruefe('Überhang auf Höhe 3 per Seitenklick', m == 8, f'Maske {m}')
    pg.mouse.click(*proj(pg, 0.5, D + 1.5 * H, 1.0), button='right')
    m = pg.evaluate('NEON.G[10*20+10].m')
    pruefe('Etage aus der Mitte abreißen', m == 61, f'Maske {m}')

    # Innenecke einer L-Form wird gefüllt, Hohlkehle an Außenecken
    n = pg.evaluate(LEER + """;(()=>{const G=NEON.G,s=(n)=>G[n]={g:0,m:15,s:1,c:3,sg:[],cn:[2,2,2,2]};s(210);s(211);s(230);G[250]={g:0,m:15,s:0,c:1,sg:[],cn:[3,3,3,3]};NEON.rebuild();return[NEON.B.f12.n,NEON.B.q03.n]})()""")
    pruefe('Innenecke gefüllt und Hohlkehle gebaut', n[0] >= 4 and n[1] >= 4, f'Füllstücke {n[0]}, Hohlkehlen-Viertel {n[1]}')

    # Formen: Fläche, Etage, Reihe, Block
    BLOCK = LEER + ";(()=>{for(let j=8;j<12;j++)for(let i=8;i<12;i++)NEON.G[j*20+i]={g:0,m:7,s:1,c:0,sg:[]};NEON.rebuild();NEON.setTool('shape')})()"
    seite_p, raus = proj(pg, 1.97, D + 1.5 * H, -0.5), proj(pg, 3.4, D + 1.5 * H, -0.5)
    def ziehen(a, b):
        pg.mouse.move(*a)
        pg.mouse.down()
        for t in range(1, 11):
            pg.mouse.move(a[0] + (b[0] - a[0]) * t / 10, a[1] + (b[1] - a[1]) * t / 10)
        pg.mouse.up()
    erg = {}
    for modus in ['flaeche', 'etage', 'reihe', 'block']:
        pg.evaluate(BLOCK + f";NEON.setPullMode('{modus}')")
        pg.mouse.move(*seite_p)
        pg.wait_for_timeout(150)
        anz = pg.evaluate('NEON.hl.count')
        ziehen(seite_p, raus)
        erg[modus] = (anz, pg.evaluate('[8,9,10,11].map(j=>NEON.G[j*20+12].m)'))
    pruefe('Formen „Fläche“: ganze Fassade raus', erg['flaeche'] == (4, [7, 7, 7, 7]), str(erg['flaeche']))
    pruefe('Formen „Etage“: nur diese Etage raus (Überhang)', erg['etage'] == (4, [2, 2, 2, 2]), str(erg['etage']))
    pruefe('Formen „Reihe“: ein senkrechter Streifen raus', erg['reihe'] == (1, [0, 7, 0, 0]), str(erg['reihe']))
    pruefe('Formen „Block“: ein einzelnes Feld raus', erg['block'] == (1, [0, 2, 0, 0]), str(erg['block']))
    pg.evaluate(BLOCK + ";NEON.setPullMode('reihe')")
    dach = proj(pg, 0.5, D + 3 * H, 0.5)
    pg.mouse.move(*dach)
    pg.wait_for_timeout(150)
    pruefe('Formen „Reihe“ auf dem Dach markiert 4 Felder', pg.evaluate('NEON.hl.count') == 4)
    pg.evaluate("NEON.setPullMode('block')")
    ziehen(dach, (dach[0], dach[1] - 120))
    hs = pg.evaluate('[...new Set(NEON.G.filter(c=>c.m).map(c=>NEON.topOf(c.m)))].sort()')
    pruefe('Formen „Block“ auf dem Dach hebt nur ein Feld', len(hs) == 2 and hs[0] == 3 and pg.evaluate('NEON.G.filter(c=>c.m&&NEON.topOf(c.m)>3).length') == 1, str(hs))
    pg.evaluate("NEON.setPullMode('flaeche')")

    # Stützen für Überhänge: 1 Feld = L-Verbinder, sonst alle zwei Felder vom Ende gezählt; über Straßen ein Portal
    def stuetzen(n, strasse=False):
        js = LEER + f""";(()=>{{const G=NEON.G;G[10*20+3]={{g:0,m:31,s:1,c:2,sg:[]}};for(let t=1;t<={n};t++)G[10*20+3+t]={{g:{1 if strasse else 0},m:16,s:1,c:2,sg:[]}};
          NEON.rebuild();const M=NEON.B.conc.M,xs=[];for(let q=0;q<NEON.B.conc.n;q++)if(M[q*16+5]>1)xs.push(+(M[q*16+12]+9.5).toFixed(2));return[NEON.B.wedgeC.n,xs]}})()"""
        return pg.evaluate(js)
    w, xs = stuetzen(1)
    pruefe('Überhang 1 Feld: L-Verbinder', w == 2 and not xs, f'{w} Keile')
    # Park-Ebenen: 0 Wiese, 1-2 Bäume, 3 Statue, 4 Brunnen, 5 Monument; unter einem Überhang wird abgestuft
    def park(pk, m=0):
        return pg.evaluate(LEER + f""";(()=>{{NEON.G[210]={{g:2,m:{m},s:1,c:0,sg:[],pk:{pk}}};NEON.rebuild();const B=NEON.B;return[B.leaf.n,B.ring.n,B.roof.n]}})()""")
    ebenen = [park(k) for k in range(6)]
    pruefe('Park-Ebenen: Wiese, Bäume, Statue, Brunnen, Monument',
           ebenen[0][0] == 0 and ebenen[1][0] >= 1 and ebenen[2][0] >= 2 and ebenen[3][1] >= 1 and ebenen[4][1] >= 1 and ebenen[5][2] >= 1, str(ebenen))
    unter, frei = park(5, 2), park(0, 2)
    pruefe('Monument unter Überhang wird zum Brunnen', unter[2] == frei[2] and unter[1] > frei[1], f'{unter} gegen {frei}')
    pg.evaluate(LEER + ";NEON.G[210]={g:2,m:0,s:0,c:0,sg:[],pk:0};NEON.rebuild();NEON.setTool('park')")
    mitte = proj(pg, 0.5, D + .02, 0.5)
    pg.mouse.click(*mitte)
    nach_klick = pg.evaluate('NEON.G[210].pk')
    oben = proj(pg, 0.5, D + .02 + 3 * H, 0.5)
    pg.mouse.move(*mitte)
    pg.mouse.down()
    for t in range(1, 11):
        pg.mouse.move(mitte[0] + (oben[0] - mitte[0]) * t / 10, mitte[1] + (oben[1] - mitte[1]) * t / 10)
    pg.mouse.up()
    nach_ziehen = pg.evaluate('NEON.G[210].pk')
    pruefe('Park: Klick hebt eine Ebene, Hochziehen mehrere', nach_klick == 1 and nach_ziehen == 4, f'Klick {nach_klick}, Ziehen {nach_ziehen}')
    neu = pg.evaluate(LEER + ";(()=>{NEON.setTool('park');return 0})()")
    pg.mouse.click(*proj(pg, 2.5, D + .02, 0.5))
    pruefe('Neuer Park startet als Wiese', pg.evaluate('NEON.G[212].g===2&&NEON.G[212].pk===0'))
    pruefe('Park-Ebene bleibt im Stadt-Code', pg.evaluate("(()=>{NEON.G[212].pk=4;const s=NEON.snap();NEON.load(s);return NEON.G[212].pk})()") == 4)
    pg.evaluate("NEON.setTool('build')")
    # Landeplatz nur auf 2×2-Dächern, einzelne hohe Dächer bekommen keinen
    einzeln = pg.evaluate(LEER + ";(()=>{for(let n=0;n<6;n++)NEON.G[42+n*3]={g:0,m:(1<<12)-1,s:0,c:0,sg:[]};NEON.rebuild();return NEON.heliPads})()")
    quadrate = pg.evaluate(LEER + ";(()=>{for(const[i0,j0]of[[1,1],[5,1],[9,1],[13,1],[1,6],[5,6],[9,6],[13,6]])for(const[a,b]of[[0,0],[1,0],[0,1],[1,1]])NEON.G[(j0+b)*20+i0+a]={g:0,m:(1<<10)-1,s:0,c:1,sg:[]};NEON.rebuild();return NEON.heliPads})()")
    pruefe('Landeplatz nur auf 2×2-Dächern', einzeln == 0 and 3 <= quadrate <= 8, f'einzeln {einzeln}, 2×2-Quadrate {quadrate} von 8')
    # höchstens ein Landeplatz je Gebäude: 2×4-Block gleichen Stils und gleicher Farbe gegenüber zwei getrennten 2×2-Blöcken
    ein_gebaeude = pg.evaluate(LEER + ";(()=>{for(let b=0;b<4;b++)for(let a=0;a<2;a++)NEON.G[(3+b)*20+3+a]={g:0,m:(1<<6)-1,s:1,c:1,sg:[]};NEON.rebuild();return NEON.heliPads})()")
    zwei = pg.evaluate(LEER + ";(()=>{for(const i0 of[3,9])for(let b=0;b<2;b++)for(let a=0;a<2;a++)NEON.G[(3+b)*20+i0+a]={g:0,m:(1<<6)-1,s:1,c:1,sg:[]};NEON.rebuild();return NEON.heliPads})()")
    pruefe('Höchstens ein Landeplatz je Gebäude', ein_gebaeude == 1 and 1 <= zwei <= 2, f'2×4-Gebäude {ein_gebaeude}, zwei Gebäude {zwei}')
    # Verbindungsröhre: an beiden Enden eine Tür statt Fenstern
    roehre = pg.evaluate(LEER + ";(()=>{const G=NEON.G;for(const[i,j]of[[3,3],[6,3],[3,9],[7,9],[12,3],[15,3]])G[j*20+i]={g:0,m:(1<<7)-1,s:1,c:2,sg:[]};NEON.rebuild();return[NEON.skyList.length,NEON.STAT.tuer]})()")
    pruefe('Verbindungsröhren mit Türen an beiden Enden', roehre[0] >= 1 and roehre[1] == 2 * roehre[0], f'{roehre[0]} Röhren, {roehre[1]} Türen')
    # Spezialgebäude und Übergänge: Krone auf freistehendem Konzernturm, Brandwand über niedrigerem fremden Nachbarn, Kran auf hohem Containerstapel
    krone = pg.evaluate(LEER + ";(()=>{NEON.G[5*20+5]={g:0,m:(1<<9)-1,s:0,c:0,sg:[]};NEON.rebuild();return NEON.crowns})()")
    pruefe('Konzernturm ab 7 Etagen bekommt eine Krone', krone >= 1, f'{krone} Kronen')
    wand = pg.evaluate(LEER + ";(()=>{for(const[i,j]of[[2,2],[8,2],[2,8],[8,8]]){NEON.G[j*20+i]={g:0,m:(1<<6)-1,s:1,c:2,sg:[]};NEON.G[j*20+i+1]={g:0,m:3,s:0,c:5,sg:[]}}NEON.rebuild();return NEON.STAT.brandwand})()")
    gleich = pg.evaluate(LEER + ";(()=>{for(const[i,j]of[[2,2],[8,2],[2,8],[8,8]]){NEON.G[j*20+i]={g:0,m:(1<<6)-1,s:1,c:2,sg:[]};NEON.G[j*20+i+1]={g:0,m:(1<<6)-1,s:0,c:5,sg:[]}}NEON.rebuild();return NEON.STAT.brandwand})()")
    pruefe('Brandwand nur über niedrigerem fremden Nachbarn', wand >= 1 and gleich == 0, f'mit Höhensprung {wand}, gleich hoch {gleich}')
    kran = pg.evaluate(LEER + ";(()=>{for(const[i,j]of[[2,2],[8,2],[2,8],[8,8]])NEON.G[j*20+i]={g:0,m:(1<<6)-1,s:2,c:3,sg:[]};NEON.rebuild();return NEON.STAT.kran})()")
    pruefe('Kran auf hohen Containerstapeln', kran >= 1, f'{kran} Kräne auf 4 Stapeln')
    # Eckmodifikation an der tragenden Wand: an dieser Ecke kein L-Verbinder
    def keile(cn):
        return pg.evaluate(LEER + f""";(()=>{{const G=NEON.G;G[10*20+3]={{g:0,m:31,s:1,c:2,sg:[],cn:{cn}}};G[10*20+4]={{g:0,m:16,s:1,c:2,sg:[]}};
          NEON.rebuild();const M=NEON.B.wedgeC.M,zs=[];for(let q=0;q<NEON.B.wedgeC.n;q++)zs.push(+(M[q*16+14]+9.5).toFixed(2));return zs}})()""")
    alle, eine = keile('[2,2,2,2]'), keile('[2,0,0,0]')
    pruefe('Abgerundete Ecken: kein L-Verbinder an diesen Ecken', alle == [] and len(eine) == 1 and eine[0] < 10, f'alle rund {alle}, eine Ecke rund {eine}')
    erg = {n: sorted(stuetzen(n)[1]) for n in [2, 3, 4, 5, 6]}
    soll = {2: [5.0], 3: [6.0], 4: [5.0, 7.0], 5: [6.0, 8.0], 6: [5.0, 7.0, 9.0]}
    pruefe('Stützen alle zwei Felder: 2, 3, 2-4, 3-5, 2-4-6', erg == soll, str(erg))
    port = pg.evaluate(LEER + """;(()=>{const G=NEON.G;for(let i=2;i<18;i++){G[9*20+i]={g:1,m:0,s:0,c:0,sg:[]};G[10*20+i]={g:1,m:0,s:0,c:0,sg:[]}}
      G[8*20+9]={g:0,m:31,s:1,c:2,sg:[]};G[9*20+9].m=16;G[9*20+9].s=1;G[10*20+9].m=16;G[10*20+9].s=1;NEON.rebuild();
      const M=NEON.B.conc.M,zs=[];for(let q=0;q<NEON.B.conc.n;q++)if(M[q*16+5]>1)zs.push(+(M[q*16+14]).toFixed(2));return zs.sort()})()""")
    pruefe('Portal über breiter Straße: Pfosten an beiden Rändern', port == [-0.96, 0.96], str(port))
    ax = pg.evaluate(LEER + """;(()=>{const G=NEON.G;for(let i=2;i<18;i++){G[9*20+i]={g:1,m:0,s:0,c:0,sg:[]};G[10*20+i]={g:1,m:0,s:0,c:0,sg:[]}}G[11*20+6]={g:3,m:0,s:0,c:0,sg:[]};NEON.rebuild();return NEON.roadAxis(6,10)})()""")
    pruefe('Straße neben einem Platz bleibt gerade (keine falsche Kreuzung)', ax == 1, f'Einordnung {ax}')

    # Breite Straßen: T-Einmündung über beide Spuren, Kurve, Ende, Abzweig am Ende
    STR = "NEON.G=Array.from({length:400},()=>({g:0,m:0,s:0,c:0,sg:[]}));const S=(i,j)=>NEON.G[j*20+i]={g:1,m:0,s:0,c:0,sg:[]};"
    def art(bau, frage):
        return pg.evaluate(f"(()=>{{{STR}{bau};NEON.rebuild();return {frage}}})()")
    t = art("for(let i=0;i<9;i++){S(i,2);S(i,3)}for(let j=4;j<8;j++)S(3,j)", "[NEON.roadKind(3,3),NEON.roadKind(3,2),NEON.roadKind(5,2)]")
    pruefe('Breite Straße: T-Einmündung gilt für beide Spuren', t == [3, 3, 1], str(t))
    k = art("for(let i=2;i<9;i++){S(i,2);S(i,3)}for(let j=4;j<9;j++){S(7,j);S(8,j)}", "[7,8].flatMap(i=>[2,3].map(j=>NEON.roadKind(i,j)))")
    pruefe('Breite Kurve: kein Kreuzungsfeld', k == [5, 5, 5, 5], str(k))
    e = art("for(let i=2;i<9;i++){S(i,5);S(i,6)}", "[NEON.roadKind(2,5),NEON.roadKind(8,6)]")
    pruefe('Ende einer breiten Straße bleibt gerade', e == [1, 1], str(e))
    h = art("for(let i=10;i<18;i++)S(i,10);for(let j=11;j<16;j++){S(15,j);S(16,j)}", "[NEON.roadKind(15,10),NEON.roadKind(16,10)]")
    pruefe('Schmale Querstraße am Ende einer breiten: Kreuzung über beide Spuren', h == [3, 3], str(h))

    # Abriss-Rechteck schneidet auf Höhe 2
    erg = pg.evaluate("""(()=>{NEON.generate(7);NEON.rebuild();NEON.rectPlan({tool:'erase',i0:0,j0:0,i1:19,j1:19,Lb:2}).run();return Math.max(...NEON.G.filter(c=>c.m).map(c=>NEON.topOf(c.m)))})()""")
    pruefe('Abriss-Rechteck schneidet auf Höhe 2', erg == 2, f'höchstes Gebäude {erg}')

    # Tastatur: gedrückt halten gleitet und rollt nach dem Loslassen aus
    pg.evaluate('NEON.generate(7);NEON.rebuild()')
    z0 = pg.evaluate('NEON.controls.target.z')
    pg.keyboard.down('w')
    pg.wait_for_timeout(300)
    z1 = pg.evaluate('NEON.controls.target.z')
    pg.wait_for_timeout(700)
    z2 = pg.evaluate('NEON.controls.target.z')
    pg.keyboard.up('w')
    pg.wait_for_timeout(500)
    z3 = pg.evaluate('NEON.controls.target.z')
    weich = abs(z1 - z0) < abs(z2 - z1) and abs(z3 - z2) > 0.001
    pruefe('Tastatur gleitet weich (anfahren und ausrollen)', weich, f'{z0:.2f} → {z1:.2f} → {z2:.2f} → {z3:.2f}')

    pg.evaluate('NEON.setTilt(false)')
    aus = pg.evaluate('NEON.tiltOn')
    pg.evaluate('NEON.setTilt(true)')
    pruefe('Tilt-Shift schaltbar', aus is False and pg.evaluate('NEON.tiltOn') is True)

    # Ruhemodus: ohne Mausbewegung blendet die Oberfläche aus; der erste Klick auf die leere Stelle der Leiste holt sie zurück, ohne zu bauen
    pg.mouse.move(700, 300)
    pg.wait_for_timeout(4300)
    weg = pg.evaluate("document.body.classList.contains('idle')")
    vorher = pg.evaluate('NEON.snap()')
    mitte = pg.evaluate("(()=>{const r=document.querySelector('.dock').getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]})()")
    pg.mouse.click(*mitte)
    pg.wait_for_timeout(200)
    da = not pg.evaluate("document.body.classList.contains('idle')")
    pruefe('Oberfläche blendet ohne Mausbewegung aus, Klick holt sie zurück', weg and da and pg.evaluate('NEON.snap()') == vorher, f'aus {weg}, zurück {da}')
    pg.wait_for_timeout(4300)
    pruefe('Maus über der Leiste hält die Oberfläche sichtbar', not pg.evaluate("document.body.classList.contains('idle')"))
    pruefe('Titel „Neon City“', pg.title() == 'Neon City' and pg.evaluate("document.querySelector('.brand h1').textContent") == 'Neon City', pg.title())
    # Neon-Werkzeug: Kontur auf der Fläche unter dem Zeiger und Etikett neben dem Zeiger
    pg.evaluate(LEER + ";NEON.G[10*20+10]={g:0,m:63,s:1,c:0,sg:[]};NEON.rebuild();NEON.setTool('neon')")
    def zielen(x, y, z):
        q = proj(pg, x, y, z)
        pg.mouse.move(q[0] - 3, q[1] - 3)
        pg.mouse.move(*q)
        pg.wait_for_timeout(250)
        return pg.evaluate("[NEON.faceHL.visible, document.getElementById('lbl').style.display==='block'?document.getElementById('lbl').textContent:'']"), q
    (sichtbar_w, wand), q = zielen(1.0, D + 2.5 * H, 0.5)
    pg.mouse.click(*q)
    pg.wait_for_timeout(250)
    (_, wand2), _ = zielen(1.0, D + 2.5 * H, 0.45)
    (sichtbar_d, dach), _ = zielen(0.5, D + 6 * H, 0.5)
    pruefe('Neon zielt sichtbar: Wandschild, nach dem Setzen „entfernen“, Dach-Werbetafel',
           sichtbar_w and sichtbar_d and wand in ('Wandschild', 'Wall sign') and wand2 in ('Wandschild entfernen', 'Remove wall sign') and dach in ('Werbetafel aufs Dach', 'Roof billboard'),
           f'{wand} / {wand2} / {dach}')
    # Automatische Startschilder lassen sich mit dem Neon-Werkzeug entfernen; danach bleiben sie weg, auch nach Speichern und Laden
    pos = pg.evaluate(LEER + ''';(()=>{const cam=NEON.camera.position,DX=[1,0,-1,0],DZ=[0,1,0,-1];
      for(let j=4;j<16;j++)for(let i=4;i<16;i++){NEON.G=Array.from({length:400},()=>({g:0,m:0,s:0,c:0,sg:[]}));NEON.G[j*20+i]={g:0,m:63,s:1,c:0,sg:[]};NEON.rebuild();
        const au=NEON.autoSigns(i,j);if(!au||!au.length)continue;for(const[d,L]of au){const fx=i-9.5+DX[d]*.5,fz=j-9.5+DZ[d]*.5;if((cam.x-fx)*DX[d]+(cam.z-fz)*DZ[d]>0)return[i,j,d,L,fx,fz,au.length]}}return null})()''')
    if pos:
        i, j, d, L, fx, fz, n_auto = pos
        pg.evaluate("NEON.setTool('neon')")
        q = proj(pg, fx, D + L * H + H / 2, fz)
        pg.mouse.move(q[0] - 3, q[1] - 3); pg.mouse.move(*q); pg.wait_for_timeout(250)
        vorher = pg.evaluate("document.getElementById('lbl').textContent")
        pg.mouse.click(*q); pg.wait_for_timeout(300)
        nach = pg.evaluate(f"(()=>{{const c=NEON.G[{j}*20+{i}];return[c.na||0,c.sg.length,!!NEON.neonCover({i},{j},{d},{L})]}})()")
        geladen = pg.evaluate(f"(()=>{{const s=NEON.snap();NEON.load(s);NEON.rebuild();const c=NEON.G[{j}*20+{i}];return[c.na||0,c.sg.length,!!NEON.neonCover({i},{j},{d},{L})]}})()")
        pruefe('Startschild mit dem Neon-Werkzeug entfernbar, bleibt nach Laden weg',
               vorher in ('Wandschild entfernen', 'Remove wall sign') and nach == [1, n_auto - 1, False] and geladen == nach,
               f'Ziel „{vorher}“, danach na/Schilder/Treffer {nach}, geladen {geladen}')
    else:
        pruefe('Startschild mit dem Neon-Werkzeug entfernbar, bleibt nach Laden weg', False, 'kein automatisches Schild gefunden')
    # Automatische Dach-Werbetafel und Fassaden-Screen lassen sich ebenfalls entfernen
    bb = pg.evaluate(LEER + ''';(()=>{for(let j=4;j<16;j++)for(let i=4;i<16;i++){NEON.G=Array.from({length:400},()=>({g:0,m:0,s:0,c:0,sg:[]}));NEON.G[j*20+i]={g:0,m:31,s:1,c:0,sg:[]};NEON.rebuild();if(NEON.BBON.has(j*20+i))return[i,j]}return null})()''')
    tafel = None
    if bb:
        pg.evaluate("NEON.setTool('neon')"); q = proj(pg, bb[0] - 9.5, D + 5 * H + .001, bb[1] - 9.5)
        pg.mouse.move(q[0] - 3, q[1] - 3); pg.mouse.move(*q); pg.wait_for_timeout(250); pg.mouse.click(*q); pg.wait_for_timeout(300)
        tafel = pg.evaluate(f"NEON.BBON.has({bb[1] * 20 + bb[0]})")
    sc = pg.evaluate(LEER + ''';(()=>{const cam=NEON.camera.position,DX=[1,0,-1,0],DZ=[0,1,0,-1];for(let j=4;j<16;j++)for(let i=4;i<16;i++){NEON.G=Array.from({length:400},()=>({g:0,m:0,s:0,c:0,sg:[]}));NEON.G[j*20+i]={g:0,m:(1<<9)-1,s:1,c:0,sg:[]};NEON.rebuild();
       for(const d of[0,1,2,3]){const c=NEON.neonCover(i,j,d,3);if(c&&c.screen){const fx=i-9.5+DX[d]*.5,fz=j-9.5+DZ[d]*.5;if((cam.x-fx)*DX[d]+(cam.z-fz)*DZ[d]>0)return[i,j,d,fx,fz]}}}return null})()''')
    screen = None
    if sc:
        pg.evaluate("NEON.setTool('neon')"); q = proj(pg, sc[3], D + 3.5 * H, sc[4])
        pg.mouse.move(q[0] - 3, q[1] - 3); pg.mouse.move(*q); pg.wait_for_timeout(250); pg.mouse.click(*q); pg.wait_for_timeout(300)
        screen = pg.evaluate(f"(()=>{{const s=NEON.snap();NEON.load(s);NEON.rebuild();return[NEON.G[{sc[1]}*20+{sc[0]}].nsc||0,!!NEON.neonCover({sc[0]},{sc[1]},{sc[2]},3)]}})()")
    pruefe('Automatische Dach-Werbetafel und Fassaden-Screen entfernbar', bb is not None and tafel is False and screen == [1, False], f'Tafel noch sichtbar: {tafel}, Screen nach Laden: {screen}')
    pg.evaluate("NEON.setTool('build')")

    # Schilder ziehen: zwei Etagen = Doppelschild, drei Felder = Leinwand; Dach über zwei Felder = doppelte Werbetafel
    pg.evaluate(LEER + ";for(const n of [210,211,212])NEON.G[n]={g:0,m:63,s:1,c:0,sg:[]};for(const n of [214,215,216])NEON.G[n]={g:0,m:15,s:1,c:2,sg:[]};NEON.rebuild();NEON.setTool('neon')")
    ziehen(proj(pg, 0.5, D + 1.5 * H, 1.0), proj(pg, 0.5, D + 2.5 * H, 1.0))
    ziehen(proj(pg, 0.5, D + 3.5 * H, 1.0), proj(pg, 2.5, D + 4.5 * H, 1.0))
    ziehen(proj(pg, 0.5, D + 6 * H, 0.5), proj(pg, 1.5, D + 6 * H, 0.5))
    sg, bb = pg.evaluate('JSON.stringify(NEON.G[210].sg.map(q=>[q[0],q[1],q[3],q[4]]))'), pg.evaluate('[NEON.G[210].bb,NEON.G[211].bb]')
    pruefe('Schilder ziehen: Doppelschild, Leinwand 3 × 2, doppelte Werbetafel', sg == '[[1,1,1,2],[1,3,3,2]]' and bb == [2, 0], f'{sg} {bb}')
    # Dachgarten per Klick, Magnetbahn über drei Dächer gezogen
    pg.evaluate("NEON.setTool('park')")
    pg.mouse.click(*proj(pg, 2.5, D + 6 * H, 0.5))
    pg.evaluate("NEON.setTool('street')")
    ziehen(proj(pg, 4.5, D + 4 * H, 0.5), proj(pg, 6.5, D + 4 * H, 0.5))
    rt = pg.evaluate('[NEON.G[212].rt,NEON.G[214].rt,NEON.G[215].rt,NEON.G[216].rt,NEON.trains.length]')
    pruefe('Dachgarten und Magnetbahn mit Zug', rt == [1, 2, 2, 2, 1], str(rt))
    pruefe('Schilder, Dachgarten und Bahn überstehen den Stadt-Code', pg.evaluate('(()=>{const s=NEON.snap();NEON.load(s);NEON.rebuild();return NEON.snap()===s&&NEON.G[212].rt===1&&NEON.G[210].sg[1].length===5})()'))
    br = pg.evaluate(LEER + ";(()=>{const G=NEON.G;G[202]={g:0,m:15,s:1,c:2,sg:[],rt:2};G[206]={g:0,m:15,s:1,c:2,sg:[],rt:2};G[204]={g:0,m:3,s:0,c:1,sg:[]};G[230]={g:0,m:15,s:1,c:2,sg:[],rt:2};G[250]={g:0,m:31,s:1,c:2,sg:[],rt:2};G[240]={g:0,m:255,s:1,c:2,sg:[],rt:2};NEON.rebuild();return [NEON.trains.length,+NEON.trains[0].len.toFixed(2)]})()")
    pruefe('Magnetbahn: Brücke über drei Felder Lücke (auch über ein niedriges Haus), nur auf einer Ebene', br[0] == 1 and 3.99 < br[1] < 4.01, str(br))
    pg.evaluate("NEON.setTool('build')")

    # Tageszeit-Regler und Wetter-Auswahl mit Mehrfachauswahl
    regler = pg.evaluate("(()=>{const r=document.getElementById('tday').getBoundingClientRect();return [r.left,r.top+r.height/2,r.width]})()")
    pg.mouse.click(regler[0] + regler[2] * 0.5, regler[1])
    pg.wait_for_timeout(300)
    stunde, anzeige = pg.evaluate('NEON.hour'), pg.evaluate("document.getElementById('tdayLbl').textContent")
    pruefe('Zeitregler stellt die Tageszeit (Mitte = Mittag)', 11.5 <= stunde <= 12.5 and anzeige.startswith('12:'), f'{stunde:.2f} h, Anzeige {anzeige}')
    pruefe('Tageslicht am Mittag', pg.evaluate('NEON.AP.day') > 0.9)
    alte = pg.evaluate("[!!document.getElementById('bRain'),!!document.getElementById('bAtmo')]")
    pg.click('#bWx')
    offen = pg.evaluate("!document.getElementById('wxMenu').hidden")
    for k in ['snow', 'fog']:
        pg.click(f'.wxi[data-wx="{k}"]')
    an = pg.evaluate("Object.entries(NEON.wth).filter(([k,v])=>v.on).map(([k])=>k).sort().join(',')")
    pg.keyboard.press('Escape')
    zu = pg.evaluate("document.getElementById('wxMenu').hidden")
    pruefe('Wetter-Menü: mehrere gleichzeitig wählbar', offen and zu and an == 'fog,rain,snow', an)
    pruefe('Knöpfe für Regen und Stimmung sind weg', alte == [False, False], str(alte))
    pg.evaluate("['snow','fog'].forEach(k=>NEON.setWeather(k,false,true,true))")
    # Nasse Straßen (AAA-MAT): Pfützenfüllstand folgt der Nässe, Asphalt liest das Reflector-RT nur ab Q1
    pg.evaluate("NEON.setQuality(1,true);NEON.setWeather('rain',false,true,true);NEON.setHour(13);NEON.mat.pud=0")
    pg.wait_for_timeout(1500)
    trocken = pg.evaluate('[NEON.mat.pud,NEON.mat.U.stk.value]')
    pg.evaluate("NEON.setWeather('rain',true,true,true)")
    pg.wait_for_timeout(2500)
    nass = pg.evaluate('[NEON.mat.pud,NEON.mat.U.stk.value,NEON.mat.U.pr.value,NEON.mat.asphProgram,NEON.mat.U.refT.value===NEON.mat.rt.texture,NEON.mat.rt.texture.generateMipmaps]')
    pruefe('Pfützen: trocken leer und ohne Spiegelstreifen, bei Regen steigt der Füllstand', trocken == [0, 0] and nass[0] > 0 and nass[1] > 0, f'trocken {trocken}, Regen {nass[:2]}')
    pruefe('Asphalt liest in Q1 das Reflector-RT (Mipmaps, eigenes Programm)', nass[2] == 1 and '|mat' in nass[3] and nass[4] and nass[5], str(nass[2:]))
    rs = pg.evaluate("(()=>{const r=[];for(const q of[0,1,2]){NEON.setQuality(q,true);r.push([NEON.mat.U.pr.value,NEON.mat.rtSize[0],NEON.renderer.getPixelRatio()*innerWidth])}NEON.setQuality(1,true);return r})()")
    pruefe('Spiegelung: Q0 aus, Q1 halbe, Q2 volle Auflösung', [x[0] for x in rs] == [0, 1, 1] and abs(rs[1][1] - rs[1][2] / 2) <= 1 and abs(rs[2][1] - rs[2][2]) <= 1, str(rs))
    pg.evaluate("NEON.setWeather('rain',false,true,true)")
    # Höhennebel (AAA-FOG): global in den Fog-Chunks, Parameter je Tageszeit und Wetter
    hf = pg.evaluate("""(()=>{const gl=NEON.renderer.getContext(),ps=NEON.renderer.info.programs||[];let n=0;
      for(const p of ps){try{if(gl.getShaderSource(p.fragmentShader).includes('hFogOD'))n++}catch(e){}}
      return [n,ps.length,NEON.FOGH[0],NEON.FOGH[1],NEON.FOGHC[0]+NEON.FOGHC[1]+NEON.FOGHC[2]]})()""")
    pruefe('Höhennebel: Shader enthalten ihn, Parameter gesetzt', hf[0] >= 5 and hf[2] > 0 and hf[3] > 0 and hf[4] > 0, str(hf))
    h0 = pg.evaluate('NEON.hour')
    def fogA(hr, wx):
        pg.evaluate("['rain','fog','smog'].forEach(k=>NEON.setWeather(k,%s.includes(k),true,true));NEON.setHour(%s)" % (str(wx), hr))
        pg.wait_for_timeout(400)
        return pg.evaluate('[NEON.FOGH[0],NEON.FOGH[1]]')
    nacht, nebel, smog, mittag = fogA(22, []), fogA(22, ['fog']), fogA(22, ['smog']), fogA(12, [])
    pg.evaluate("NEON.setWeather('rain',true,true,true);NEON.setWeather('fog',false,true,true);NEON.setWeather('smog',false,true,true);NEON.setHour(%s)" % h0)
    pruefe('Höhennebel: dicht bei Nacht, Nebel und Smog, dünn am Mittag', nebel[0] > 2.5 * nacht[0] and smog[0] > 1.5 * nacht[0] and mittag[0] < 0.5 * nacht[0] and nebel[1] < nacht[1],
           f'Nacht {nacht}, Nebel {nebel}, Smog {smog}, Mittag {mittag}')
    # Look-Abstimmung (AAA-LOOK): Neon sticht durch den Bodennebel, Nebelfarbe nachts satt statt grau, Spiegel-Knie, satte Lichtkarte
    pg.evaluate("['rain','fog','smog'].forEach(k=>NEON.setWeather(k,false,true,true));NEON.setHour(22)")
    pg.wait_for_timeout(600)
    lk = pg.evaluate("""(()=>{const gl=NEON.renderer.getContext(),ps=NEON.renderer.info.programs||[];let pun=0,knie=0;
      for(const p of ps){try{const f=gl.getShaderSource(p.fragmentShader);if(f.includes('fogHPun.z'))pun++;if(f.includes('uRefC'))knie++}catch(e){}}
      const c=Array.from(NEON.FOGHC),mx=Math.max(...c),mn=Math.min(...c);
      return {pun,knie,P:Array.from(NEON.FOGP),fsat:mx>0?1-mn/mx:0,rc:NEON.mat.U.rc.value,sat:NEON.licht.sat.value}})()""")
    pg.evaluate("NEON.setWeather('rain',true,true,true);NEON.setHour(%s)" % h0)
    pruefe('Look: Neon sticht durch den Bodennebel, Nebelfarbe nachts satt, Spiegel-Knie und satte Lichtkarte aktiv',
           lk['pun'] >= 5 and lk['P'][2] > 0.3 and lk['fsat'] > 0.5 and lk['rc'] > 0 and lk['sat'] > 1, str(lk))
    # Fenster-Spiegelung: Cubemap-Probe der Stadt (frei stehend, ohne Transparentes aufgenommen), Größe je Stufe, Neuaufnahme nach Neubau Seite für Seite
    fs = pg.evaluate("""(()=>{const P=NEON.PROBE,S=NEON.scene,tr=()=>{let n=0;S.traverse(o=>{const m=o.material;if(o.visible&&m&&(Array.isArray(m)?m[0]:m).transparent)n++});return n};
      const t0=tr(),r=[];for(const q of[0,2,1]){NEON.setQuality(q,true);NEON.probeCapture();r.push(P.rt.width)}
      const n=P.rt.width,buf=new Uint16Array(n*n*4);let nz=0;for(let f=0;f<6;f++){NEON.renderer.readRenderTargetPixels(P.rt,0,0,n,n,buf,f);for(let i=0;i<buf.length;i+=4)if(buf[i]|buf[i+1]|buf[i+2])nz++}
      const p=P.pos.value,c=NEON.G[Math.round(p.z+9.5)*20+Math.round(p.x+9.5)];
      const gl=NEON.renderer.getContext();let prog=0;for(const pr of NEON.renderer.info.programs||[]){try{if(gl.getShaderSource(pr.fragmentShader).includes('uProbe'))prog++}catch(e){}}
      return {r,on:P.on.value,ready:P.ready,tex:P.u.value===P.rt.texture,frei:!c.m,anteil:nz/(6*n*n),tr:[t0,tr()],prog}})()""")
    pruefe('Fenster-Spiegelung: Probe je Stufe 64/256/128, frei stehend, gefüllt, Transparentes danach wieder sichtbar',
           fs['r'] == [64, 256, 128] and fs['on'] == 1 and fs['ready'] and fs['tex'] and fs['frei'] and fs['anteil'] > 0.5 and fs['tr'][0] == fs['tr'][1] and fs['prog'] >= 1, str(fs))
    l0 = pg.evaluate('NEON.PROBE.last')
    pg.evaluate('NEON.rebuild()')
    pg.wait_for_function(f'NEON.PROBE.last>{l0}&&NEON.PROBE.face<0&&!NEON.PROBE.dirty', timeout=60000)
    pruefe('Fenster-Spiegelung wird nach einem Neubau neu aufgenommen', pg.evaluate('NEON.PROBE.on.value===1&&NEON.PROBE.ready'))
    # Qualitätsstufen und Bildzeit-Regelung (AAA-P0)
    pg.evaluate('NEON.autoRes=false')
    pg.evaluate('NEON.setQuality(1,false)')
    vor = pg.evaluate('[NEON.Q,NEON.pixelRatio,NEON.FB.dyn]')
    pg.evaluate("document.body.classList.remove('photo')")
    pg.wait_for_timeout(4000)
    nach = pg.evaluate('[NEON.Q,NEON.pixelRatio,NEON.FB.dyn]')
    soll = pg.evaluate('Math.min(devicePixelRatio,1.75)')
    pruefe('Bildzeit-Regelung mit autoRes=false verstellt nichts', vor == nach and abs(nach[1] - soll) < 1e-6, f'vorher {vor}, nachher {nach}')
    n0 = len(meldungen)
    pg.evaluate('NEON.setQuality(2,true)')
    pg.wait_for_timeout(2500)
    q2 = pg.evaluate("[NEON.Q,document.getElementById('qLbl').textContent,NEON.pixelRatio<=Math.min(devicePixelRatio,2)+1e-6,NEON.renderer.info.render.calls,+localStorage.getItem('neonstadt-q')]")
    neu = meldungen[n0:]
    pruefe('Ultra (Q2) gesetzt und rendert ohne Seitenfehler', q2[0] == 2 and q2[4] == 2 and q2[1] == 'Ultra' and q2[2] and q2[3] > 0 and not neu, f"{q2}; {'; '.join(neu[:2])}")
    zyklus = pg.evaluate("(()=>{const b=document.querySelector('[data-m=quality]'),r=[];for(let k=0;k<3;k++){b.click();r.push(NEON.Q+':'+document.getElementById('qLbl').textContent)}return r.join(',')})()")
    pruefe('Menü schaltet Schonend → Hoch → Ultra zyklisch', zyklus in ('0:Schonend,1:Hoch,2:Ultra', '0:Low,1:High,2:Ultra'), zyklus)
    # Kantenglättung (AAA-AA): Q0 ohne Nachglättung (nur Neon-Mindestbreite), SMAA + Szenen-MSAA in Q1/Q2, direkt nach dem OutputPass, Ping-Pong-Ziele ohne MSAA
    aa = pg.evaluate("""(()=>{const A=NEON.aa,ps=A.composer.passes,io=ps.findIndex(p=>p.constructor.name==='OutputPass'),r=[];
      for(const q of[0,1,2]){NEON.setQuality(q,true);r.push([q,+A.fxaa.enabled,+A.smaa.enabled,+A.ms,A.ms?A.rt.samples:0,A.composer.renderTarget1.samples+A.composer.renderTarget2.samples].join(':'))}
      return [r.join(' '),ps.indexOf(A.smaa)===io+1&&ps.indexOf(A.fxaa)===io+2]})()""")
    pruefe('Kantenglättung je Stufe: Q0 nur Mindestbreite, Q1 SMAA+4×MSAA, Q2 SMAA+8×MSAA (nur Szene), direkt nach OutputPass',
           aa[0] == '0:0:0:0:0:0 1:0:1:1:4:0 2:0:1:1:8:0' and aa[1], str(aa))
    hell = pg.evaluate("""(()=>{const r=[];for(const q of[0,2]){NEON.setQuality(q,true);NEON.aa.composer.render(0.016);const c=document.createElement('canvas');c.width=64;c.height=40;
      const x=c.getContext('2d');x.drawImage(NEON.renderer.domElement,0,0,64,40);const d=x.getImageData(0,0,64,40).data;let s=0;for(let i=0;i<d.length;i+=4)s+=d[i]+d[i+1]+d[i+2];r.push(Math.round(s/(d.length/4*3)))}return r})()""")
    pruefe('Bild mit FXAA (Q0) und mit SMAA+MSAA-Kopie (Q2) ist nicht leer', all(v > 3 for v in hell), str(hell))
    pg.wait_for_timeout(1500)
    breite = pg.evaluate("[NEON.aa.AAW.value,NEON.renderer.info.programs.some(p=>p.cacheKey.includes('aa1'))]")
    pruefe('Mindestbreite für dünne Leucht-Instanzen aktiv (Shader-Patch kompiliert)', breite[0] >= 1 and breite[1], str(breite))
    pg.evaluate('NEON.setQuality(1,true);NEON.autoRes=true')
    pg.keyboard.press('Escape')
    licht(pg, meldungen)
    # Bau-Juice (AAA-FEEL): Abriss hinterlässt kurz Geister, Trümmer und Staub, nach spätestens 1 s ist alles weg; Bauen setzt einen Aufprall-Ring; Laden bleibt ruhig
    pg.evaluate(LEER + ";(()=>{const G=NEON.G;for(let i=8;i<=10;i++)G[10*20+i]={g:0,m:63,s:1,c:2,sg:[]};NEON.rebuild()})()")
    pg.wait_for_function('!NEON.feel.active', timeout=60000)
    t0 = pg.evaluate("(()=>{const t=NEON.feel.T;NEON.apply(NEON.rectPlan({tool:'erase',i0:8,j0:10,i1:10,j1:10,Lb:3}));return t})()")
    pg.wait_for_function(f'NEON.feel.last&&NEON.feel.last.t>={t0}', timeout=60000)
    st = pg.evaluate("[NEON.feel.active,NEON.feel.last.ghosts,NEON.feel.last.debris,NEON.feel.last.dust,NEON.feel.ghost.count,NEON.G[10*20+9].m]")
    pruefe('Abriss startet Ent-Pop: Geister, 6–12 Trümmer und Staub', st[0] and st[1] > 0 and 6 <= st[2] <= 12 and st[3] > 0 and st[5] == 7, str(st))
    pg.wait_for_function('!NEON.feel.active', timeout=60000)
    d = pg.evaluate("[NEON.feel.T-NEON.feel.last.t,NEON.feel.ghost.count,NEON.feel.ring.count,NEON.feel.dust.geometry.drawRange.count]")
    pruefe('Abriss-Effekt ist nach höchstens 1 s weg, keine Restinstanzen', d[0] <= 1.05 and d[1:] == [0, 0, 0], f'Dauer {d[0]:.2f} s, Reste {d[1:]}')
    pg.evaluate("NEON.apply(NEON.rectPlan({tool:'build',i0:3,j0:3,i1:5,j1:5,Lb:0,s:1,c:2}))")
    pg.wait_for_function('NEON.feel.ring.count>0', timeout=60000)
    ring = pg.evaluate("NEON.feel.U.value.x<1e8")
    pg.wait_for_function('!NEON.feel.active', timeout=60000)
    ruhig = pg.evaluate("(()=>{const a=NEON.snap();NEON.generate(3);const b=NEON.snap();NEON.load(a);NEON.rebuild();const l=NEON.feel.last;NEON.restore(b);return new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r([NEON.feel.active,NEON.feel.last===l]))))})()")
    pruefe('Bauen: Aufprall-Ring und Aufblitzen; Laden einer Stadt startet keine Effekte', ring and ruhig == [False, True], f'Blitz {ring}, Laden {ruhig}')
    pruefe('Keine Seitenfehler (Desktop)', not meldungen, '; '.join(meldungen[:3]))
    browser.close()


def handy(p):
    browser, pg, meldungen = seite(p, 390, 844, touch=True)
    pg.wait_for_timeout(5000)
    pg.evaluate('NEON.killIntro()')
    pg.evaluate(LEER)
    pg.touchscreen.tap(*proj(pg, 0.5, 0, 0.5))
    pg.wait_for_timeout(300)
    pg.touchscreen.tap(*proj(pg, 0.5, D + H, 0.5))
    pg.wait_for_timeout(300)
    hs = pg.evaluate("NEON.G.filter(c=>c.m).map(c=>NEON.topOf(c.m)).join(',')")
    pruefe('Tippen baut und stockt auf', hs == '2', hs)
    pg.screenshot(path=str(OUT / 'handy.png'))
    pruefe('Keine Seitenfehler (Handy)', not meldungen, '; '.join(meldungen[:3]))
    browser.close()


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    libs_holen()
    with sync_playwright() as p:
        desktop(p)
        handy(p)
    print(f'\nScreenshots: {OUT}')
    sys.exit(1 if FEHLER else 0)
