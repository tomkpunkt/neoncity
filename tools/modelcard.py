#!/usr/bin/env python3
"""Modelcard der Fahrzeuge: rendert alle Autotypen aus index.html und legt ein Datenblatt als Bild ab (JPG oder PNG).

Liest CARS, die Kenney-Modelle (KCAR/KWHEEL), Farbpaletten, Verkehrsanteile, Material (kMat) und die
Neon-Umgebung (makeEnv) direkt aus der Spieldatei. Je Typ: Ansicht schräg vorn, Seite, Front und Draufsicht, Maße, Dreiecke, Bauart, Lichter, Farben.
Bibliotheken wie im Smoke-Test (NEON_LIBCACHE, NEON_CHROME).
Aufruf: python3 tools/modelcard.py [ziel.png]   (Standard: docs/autos_modelcard.jpg)
"""
import os, re, sys, pathlib, tempfile
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tests'))
import pruefung as P
from playwright.sync_api import sync_playwright

ZIEL = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'docs' / 'autos_modelcard.jpg'
src = (ROOT / 'index.html').read_text(encoding='utf-8')


def grab(pat):
    m = re.search(pat, src, re.S | re.M)
    if not m:
        sys.exit('nicht gefunden: ' + pat)
    return m.group(0)


data = '\n'.join([
    grab(r'^const GLAS=.*?\};'),                       # Lichtfarben und Paletten
    grab(r'^const CARS=\{.*?\}\};'),
    grab(r'^const CARW=.*?;'),
    grab(r'/\*KENNEY-BEGIN\*/.*?/\*KENNEY-END\*/'),
    grab(r'^function kGeo\(.*?return g\}'),
    grab(r'^function kMat\(.*?return m\}'),
    grab(r'^function selfLit\(.*?return mat\}'),
    grab(r'^function makeEnv\(.*?return t\}'),
])

NAMEN = {'police': 'Polizei', 'hatch': 'Kleinwagen', 'taxi': 'Taxi', 'van': 'Lieferwagen', 'pickup': 'Pickup', 'suv': 'Geländewagen',
         'sport': 'Sportwagen', 'sweep': 'Kehrmaschine', 'scoot': 'Lieferroller'}

HTML = r'''<!doctype html><html><head><meta charset="utf-8">
<script type="importmap">{"imports":{"three":"https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js"}}</script>
<style>
body{margin:0;background:#0c0716;color:#e8e2f4;font:14px/1.35 system-ui,-apple-system,"Segoe UI",sans-serif;width:1600px}
header{padding:28px 36px 8px;display:flex;align-items:baseline;gap:18px}
h1{margin:0;font-size:30px;letter-spacing:.04em;color:#fff}h1 b{color:#ff3fa4}
header span{color:#9c8fb8}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:18px;padding:18px 36px 28px}
.card{background:linear-gradient(160deg,#1a1030,#130b22);border:1px solid #33224f;border-radius:14px;padding:16px 18px;display:grid;grid-template-columns:420px 1fr;gap:16px}
.card h2{margin:0 0 2px;font-size:21px;color:#fff}.card h2 small{font-size:12px;color:#7f74a0;font-weight:500;margin-left:8px;font-family:ui-monospace,monospace}
.tag{display:inline-block;font-size:11px;padding:2px 8px;border-radius:99px;margin:4px 6px 8px 0;border:1px solid}
.mesh{color:#3ff0ff;border-color:#1b7f8c}.box{color:#ffb34a;border-color:#8a5a1e}
.hero{width:420px;height:260px;border-radius:10px;background:radial-gradient(ellipse at 50% 70%,#2a1a48,#120a20 70%)}
.views{display:flex;gap:6px;margin-top:6px}.views div{flex:1;text-align:center;font-size:10px;color:#7f74a0}
.views img{width:100%;background:#100a1c;border-radius:6px;display:block;margin-bottom:2px}
table{border-collapse:collapse;width:100%;font-size:13px}td{padding:3px 0;border-bottom:1px solid #26193d}td:first-child{color:#9c8fb8;width:44%}
.sw{display:inline-block;width:18px;height:18px;border-radius:4px;margin-right:4px;vertical-align:middle;border:1px solid #ffffff30}
.note{color:#9c8fb8;font-size:12px;margin-top:8px}
footer{padding:0 36px 26px;color:#7f74a0;font-size:12px}
</style></head><body>
<header><h1>NEON CITY · <b>Fahrzeuge</b></h1><span>Modelcard · Maßstab 1 Feld = 5 m · Maße ohne Spiel-Skalierung (im Spiel × 0,8)</span></header>
<div class="grid" id="grid"></div>
<footer>Modelle: Kenney Car Kit (CC0, www.kenney.nl). Lack mit Klarlack und Spiegelung der Neon-Umgebung, getöntes Glas, Chrom, leuchtende Lichter aus der Palette; Räder getrennt und drehend. Alle Teile werden im Spiel instanziert gezeichnet.</footer>
<script type="module">
import * as THREE from 'three';
/*DATA*/
const NAMEN=/*NAMEN*/;
const r=new THREE.WebGLRenderer({antialias:true,preserveDrawingBuffer:true,alpha:true});r.setPixelRatio(2);const renderer=r,UT={value:0};
r.toneMapping=THREE.ACESFilmicToneMapping;r.outputColorSpace=THREE.SRGBColorSpace;
const box=new THREE.BoxGeometry(1,1,1),cyl=new THREE.CylinderGeometry(.5,.5,1,10);
const tris=g=>(g.index?g.index.count:g.attributes.position.count)/3;
function car(kind){const K=CARS[kind],KC=KCAR[kind],col=(CARPAL[kind]||[[.3,.3,.35]])[0],grp=new THREE.Group();let n=0,lights=0;
  const paint=new THREE.MeshStandardMaterial({color:new THREE.Color(...col),emissive:new THREE.Color(...col).multiplyScalar(.38),roughness:.35,metalness:.35});
  const glass=new THREE.MeshStandardMaterial({color:new THREE.Color(...GLAS),roughness:.12,metalness:.6});
  const add=(geo,mat,x,y,z,sx,sy,sz,rx=0)=>{const m=new THREE.Mesh(geo,mat);m.position.set(x,y,z);m.scale.set(sx,sy,sz);m.rotation.x=rx;grp.add(m);n+=tris(geo)};
  if(KC){const g=kGeo(KC.b),im=new THREE.InstancedMesh(g,kMat(),1);im.setMatrixAt(0,new THREE.Matrix4());im.setColorAt(0,new THREE.Color(...col));grp.add(im);n+=tris(g);
    const cl=g.attributes.aCls.array;lights=new Set([...cl].filter(c=>c>=3&&c!==7)).size;
    const wm=selfLit(new THREE.MeshStandardMaterial({vertexColors:true,roughness:.7,metalness:.2}),.25);
    for(const[x,y,z,w,s,l]of KC.w){const wg=kGeo(KWHEEL[w][0]),m=new THREE.Mesh(wg,wm);m.position.set(x,y,z);m.scale.setScalar(s);m.rotation.y=Math.PI/2+(l?Math.PI:0);grp.add(m);n+=tris(wg)}
    return{grp,n,lights,col}}
  for(const[x,y,z,sx,sy,sz,c]of K.body){const m=c==='b'?paint:c==='g'?glass:c==='a'?new THREE.MeshStandardMaterial({color:0xb03a80}):new THREE.MeshStandardMaterial({color:new THREE.Color(...c),emissive:new THREE.Color(...c).multiplyScalar(.3),roughness:.6});add(box,m,x,y,z,sx,sy,sz)}
  for(const[x,y,z,sx,sy,sz,c]of K.glow){add(box,new THREE.MeshBasicMaterial({color:new THREE.Color(...c)}),x,y,z,sx,sy,sz);lights++}
  const ws=K.wz?[[K.wx,K.wz],[K.wx,-K.wz],[-K.wx,K.wz],[-K.wx,-K.wz]]:[[K.wx,0],[-K.wx,0]];
  const tyre=new THREE.MeshStandardMaterial({color:0x121216,roughness:.8});
  for(const[x,z]of ws)add(cyl,tyre,x,K.wr,z,K.wr*2,K.ww||.04,K.wr*2,Math.PI/2);
  if(K.brush)for(const[x,z]of K.brush)add(cyl,new THREE.MeshBasicMaterial({color:new THREE.Color(2.2,2.2,2.4)}),x,.015,z,.13,.02,.13);
  return{grp,n,lights,col}}
const ENV=makeEnv();
function scene(g){const s=new THREE.Scene();s.environment=ENV;s.environmentIntensity=.8;s.add(new THREE.HemisphereLight(0xc8c0ff,0x301838,1.5));
  const d=new THREE.DirectionalLight(0xffffff,2.4);d.position.set(2,4,3);s.add(d);const k=new THREE.DirectionalLight(0xff3fa4,1.2);k.position.set(-3,1.5,-2);s.add(k);
  const c=new THREE.DirectionalLight(0x3ff0ff,.9);c.position.set(-1,1,3);s.add(c);s.add(g);return s}
function shot(s,cam,w,h){r.setSize(w,h);r.setClearColor(0x000000,0);r.render(s,cam);return r.domElement.toDataURL()}
const order=['hatch','taxi','van','pickup','suv','sport','police','sweep','scoot'].filter(k=>CARS[k]),wsum=CARW.reduce((a,[,w])=>a+w,0);
for(const kind of order){const K=CARS[kind],{grp,n,lights,col}=car(kind),b=new THREE.Box3().setFromObject(grp),sz=b.getSize(new THREE.Vector3()),c=b.getCenter(new THREE.Vector3());
  const s=scene(grp);
  const ground=new THREE.Mesh(new THREE.CircleGeometry(.62,48).rotateX(-Math.PI/2),new THREE.MeshStandardMaterial({color:0x1c1230,roughness:.9}));ground.position.y=-.001;s.add(ground);
  const p=new THREE.PerspectiveCamera(24,420/260,.01,20);p.position.set(c.x+1.05,c.y+.62,c.z+1.25);p.lookAt(c.x,c.y-.02,c.z);
  const hero=shot(s,p,420,260);ground.visible=false;
  const R=.46,o=(w,h)=>new THREE.OrthographicCamera(-R,R,R*h/w,-R*h/w,.01,20);
  const cs=o(140,90);cs.position.set(c.x,c.y,5);cs.lookAt(c.x,c.y,0);const side=shot(s,cs,140,90);
  const cf=o(140,90);cf.position.set(5,c.y,c.z);cf.lookAt(0,c.y,c.z);const front=shot(s,cf,140,90);
  const ct=o(140,90);ct.position.set(c.x,5,c.z);ct.up.set(0,0,-1);ct.lookAt(c.x,0,c.z);const top=shot(s,ct,140,90);
  const pal=(CARPAL[kind]||[]).map(v=>`<span class="sw" style="background:rgb(${v.map(x=>Math.min(255,Math.round(Math.pow(Math.min(1,x*1.38),1/2.2)*255))).join(',')})"></span>`).join('');
  const share=(CARW.find(([k])=>k===kind)||[0,0])[1]/wsum*100,m=v=>(v*5).toFixed(1).replace('.',',')+' m';
  const extra={hatch:'Limousine · Lack mit Klarlack',taxi:'leuchtendes Dachschild',van:'Kastenwagen',pickup:'offene Ladefläche',suv:'Geländewagen',police:'Blaulicht rot/blau im Wechsel',sport:'Sportlimousine mit Spoiler',sweep:'drehende Kehrbürsten, Rundumlicht',scoot:'Lieferbox, Fahrer'}[kind]||'';
  const el=document.createElement('div');el.className='card';
  el.innerHTML=`<div><img class="hero" src="${hero}"><div class="views"><div><img src="${side}">Seite</div><div><img src="${front}">Front</div><div><img src="${top}">oben</div></div></div>
  <div><h2>${NAMEN[kind]||kind}<small>${kind}</small></h2><span class="tag ${KCAR[kind]?'mesh':'box'}">${KCAR[kind]?'Kenney · '+KCAR[kind].m:'eigenes Modell · Boxen'}</span>
  <table><tr><td>Maße L × B × H</td><td>${m(sz.x)} × ${m(sz.z)} × ${m(sz.y)}</td></tr>
  <tr><td>Dreiecke</td><td>${Math.round(n).toLocaleString('de-DE')}</td></tr>
  <tr><td>Lichter</td><td>${lights}</td></tr>
  <tr><td>Anteil im Verkehr</td><td>${share.toFixed(0)} %${K.slow?' · langsam':''}</td></tr>
  <tr><td>Farben</td><td>${pal}</td></tr></table>
  <div class="note">${extra}</div></div>`;
  document.getElementById('grid').appendChild(el)}
window.FERTIG=true;
</script></body></html>'''

html = HTML.replace('/*DATA*/', data).replace('/*NAMEN*/', repr(NAMEN).replace("'", '"'))
tmp = pathlib.Path(tempfile.gettempdir()) / 'neon_modelcard.html'
tmp.write_text(html, encoding='utf-8')
P.libs_holen()
with sync_playwright() as p:
    args = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']
    exe = os.environ.get('NEON_CHROME')
    b = p.chromium.launch(executable_path=exe, args=args) if exe else p.chromium.launch(args=args)
    pg = b.new_page(viewport={'width': 1600, 'height': 900})
    fehler = []
    pg.on('pageerror', lambda e: fehler.append(str(e)))
    pg.on('console', lambda m: fehler.append(m.text) if m.type == 'error' else None)
    pg.route('https://cdn.jsdelivr.net/**', P.umleiten)
    pg.goto(tmp.as_uri())
    try:
        pg.wait_for_function('window.FERTIG || window.FEHLER', timeout=120000)
    except Exception:
        b.close(); sys.exit('Zeitüberschreitung: ' + '; '.join(fehler))
    pg.wait_for_timeout(500)
    ZIEL.parent.mkdir(parents=True, exist_ok=True)
    jpg = ZIEL.suffix.lower() in ('.jpg', '.jpeg')
    pg.screenshot(path=str(ZIEL), full_page=True, type='jpeg' if jpg else 'png', **({'quality': 88} if jpg else {}))
    b.close()
if fehler:
    sys.exit('Fehler auf der Seite: ' + '; '.join(fehler))
print('geschrieben:', ZIEL)
