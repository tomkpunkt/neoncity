# Audit FEEL: Animation & Characters · VFX & Physics · Game Feel · Audio

Grundlage: /home/claude/neoncity/index.html (2734 Zeilen), README.md, three.js r170 unter /tmp/neonlibs/three-0.170.0/package/.
Hinweis zum Prüfen: In diesem Paket gibt es kein `src/`, nur `build/` und `examples/jsm/`. Kernklassen sind deshalb in `build/three.module.js` belegt, TSL in `examples/jsm/tsl/` bzw. `build/three.webgpu.js`.
`/tmp/neonlibs/tone-14.8.49/package/` ist **leer**. Tone.js-Funktionen außerhalb dessen, was index.html schon nutzt, konnte ich lokal nicht prüfen. Sie sind mit „Tone-API, ungeprüft“ markiert.

Kurzbelege, die öfter vorkommen:
- Pop-Shader: `index.html:875-888` (`popify`). Federkurve `f=1-exp(-7pt)*cos(13pt)`, Dauer 0,55 s, y-Stauchung 0,72→1 und xz-Dehnung 1,18→1 (`:888`). Je Instanz `aPop` = Drehpunkt + Geburtszeit (`:1007-1008`), nur ab der geänderten Etage (`BLV`).
- `apply()`: `:2349-2350`. `BIRTH/BLV` werden gesetzt, Funken `burst`, `sfx`, bei Abriss `glitch(.5)`.
- `burst`/Funken: `:1204-1211`. 360 CPU-Punkte, Schwerkraft, additiv, Lebensdauer ≈0,7 s.
- Glitch-Pass: `:2047-2052`, abklingend `:2519`, `:2723`.
- Kamera: OrbitControls mit Dämpfung `:2127-2134`, Tastatur mit exp-Glättung `:2458-2462`, GSAP-Intro `:2705`, Tilt-Band folgt geglättet `:2716-2717`.
- Audio: `audioInit` `:2145-2154`, `sfx` `:2156`, Regen `:2151`/`:2158`, Donner `:2119-2120`.

## Animation & Characters

| Punkt | Im Spiel? | three.js r170 | Weg | Nutzen (0–3) | Kosten | Empfehlung |
|---|---|---|---|---|---|---|
| Skeletal Animation | nein. Fußgänger bestehen aus Instanz-Boxen in `PartSet` (`:1787`, `:1953`), keine Knochen | Kern: `SkinnedMesh`/`Skeleton` (`build/three.module.js:32832`, `:33101`) | für dieses Spiel irrelevant. 180 Figuren mit 3,5 cm Größe; Skinning würde Instancing brechen (`SkinnedMesh` ist nicht instanzierbar) | 0 | L | nein |
| Control Rig | nein | nein | irrelevant | 0 | L | nein |
| IK | nein | Addon `examples/jsm/animation/CCDIKSolver.js` (nur für SkinnedMesh) | irrelevant | 0 | M | nein |
| Full-Body IK | nein | nein | irrelevant | 0 | L | nein |
| Foot IK | nein. Der Boden ist flach (alle stehen auf `D`, `:1998`) | nein | irrelevant, es gibt kein Gelände | 0 | M | nein |
| Motion Matching | nein | nein | irrelevant | 0 | L | nein |
| Animation Blending | teilweise: Schwung `sw` springt beim Anhalten hart auf 0 (`:1999`, `walk?…:0`), der Schirm-Arm schaltet hart um (`:2005`) | Kern `AnimationMixer` (`:51378`), passt aber nicht zu prozeduralen Instanzen | selbst bauen: `p.walkW` per exp-Glättung 0↔1 und `sw*walkW` (≈3 Zeilen) | 1 | S | später |
| Blend Spaces | nein | nein (Mixer-Gewichte) | irrelevant | 0 | M | nein |
| State Machines | teilweise: Fußgänger laufen/warten/ruhen (`advancePed` `:1979-1994`, `p.rest`), Ampelphasen `cars/drain/walk` (`:1886-1899`), Autos bremsen (`car.braking` `:1928`) | nein (Spiellogik) | vorhanden | 1 | – | – |
| Root Motion | nein. Position kommt aus dem Graph-Parameter `p.t`, Schrittfrequenz fest `T*8` (`:1999`) bei Tempo 0,25–0,42 (`:1975`). Dadurch rutschen die Füße leicht | nein | erweitern: Phase über zurückgelegten Weg integrieren (`p.ph+=dist*k`) statt `T*8`. Zwei Zeilen, nur aus der Nähe sichtbar | 1 | S | später |
| Motion Warping | nein | nein | irrelevant | 0 | M | nein |
| Procedural Animation | ja: Gliedmaßen pendeln am Gelenk (`limb` `:2002`), Kopfwippen `bob`, Schuhe, Schirm (`:1999-2013`). Räder rollen über die Wegstrecke (`:1943-1944`), Kehrbürsten drehen (`:1949`), Holos (`:2718`), Suchscheinwerfer (`:2719`), Luftschiff (`:2720`) | – | vorhanden | – | – | – |
| Procedural Animation: Drehung | Fußgänger drehen sich am Knoten sofort (`p.ry=atan2` `:1998`). Flugautos fahren starr geradeaus und springen bei ±20 an den anderen Rand (`:1717`) | – | erweitern: `ry` per Winkel-Lerp glätten. Flugautos am Rand aus- und einblenden oder unter dem Nebel wenden lassen | 1 | S | später |
| Additive Animation | teilweise: Flugautos schweben mit `sin(T*2+ph)*.02` (`:1718`), Fußgänger-`bob` | – | vorhanden | – | – | – |
| Ragdoll | nein | nur über Physik-Addons | irrelevant | 0 | L | nein |
| Physical Animation | nein | nein | irrelevant | 0 | L | nein |
| Cloth | nein. Fahnen und Planen sind statisch (Dach-Plane im README) | nein (kein Cloth-Addon in r170; `MMDPhysics.js` nur für MMD-Starrkörper) | selbst bauen als Vertex-Wind im Shader (Sinus über y) für Planen und Banner. Aus der Ferne kaum sichtbar | 1 | S | später |
| Hair/Groom | nein (Haare = eine Box, `:2008`) | nein | irrelevant | 0 | L | nein |
| Strand Hair | nein | nein | irrelevant / im Browser auf Handys nicht sinnvoll | 0 | L | nein |
| Facial Animation | nein | nein | irrelevant (Kopf = 2,25-cm-Würfel) | 0 | L | nein |
| Blend Shapes | nein | Kern: `morphTargetInfluences`, `MorphAnimMesh.js` | irrelevant | 0 | M | nein |
| Eye Shading | nein | nein | irrelevant | 0 | M | nein |
| Skin Shading | nein (`L.skin` als Flachfarbe `:2006`) | Kern `MeshPhysicalMaterial.sheen`/SSS-Beispiel | irrelevant | 0 | M | nein |
| Secondary Motion: Fahrzeuge | nein. Kenney-Autos stehen starr auf `D` (`:1943`). Sie bremsen und beschleunigen (`:1927-1929`), aber die Karosse nickt nicht und neigt sich in Kurven nicht. Flugautos legen sich nicht in die Kurve | – | selbst bauen: Nickwinkel ∝ `Δspeed/dt`, Rollwinkel ∝ Kurvenkrümmung aus `carPose`, gefedert. `PartSet.add` hat schon `rx` (`:1953` nutzt es bei Gliedmaßen). Für Fahrwerk und Karosse ein zusätzlicher Winkel | 2 | S (CPU: 70 Autos, vernachlässigbar) | jetzt |
| Secondary Motion: Bahn | teilweise: Der Zug bremst vor der Haltestelle weich (`sp=min(v,.25+dist*1.4)`, `index.html` `updTrains` ≈`:2293-2295`), fährt aber nach 2,5 s Halt **ohne Anfahren** sofort mit voller Geschwindigkeit los (gleiche Formel, `dist` ist groß). Er neigt sich nur entlang der Steigung | – | erweitern: eine Anfahrrampe (`t.v` steigt auf `v`, z. B. 0,6/s²) und ein leichtes Nachschwingen der Wagen beim Halt | 2 | S | jetzt |
| Retargeting | nein | Addon `examples/jsm/utils/SkeletonUtils.js:24` (`retarget`) | irrelevant | 0 | M | nein |

## VFX & Physics

| Punkt | Im Spiel? | three.js r170 | Weg | Nutzen (0–3) | Kosten | Empfehlung |
|---|---|---|---|---|---|---|
| Particle Systems | ja: Funken `burst` (`:1204-1211`), Dampf `steamMat` (`:1198-1200`, statische Punkte aus `AUX.steam`), Glühwürmchen `flyMat` (`:1201-1203`), Regen als `LineSegments` (`:1176-1182`), Schnee als `Points` (`:1183-1191`) | Kern `Points`/`ShaderMaterial` | vorhanden | – | – | – |
| GPU Particles | teilweise: Regen, Schnee, Dampf und Glühwürmchen laufen zustandslos im Vertex-Shader. Die Funken rechnet die CPU (`updSparks` `:1211`, 360 Punkte, jedes Bild drei Uploads, auch ohne aktive Funken) | WebGL: Addon `examples/jsm/misc/GPUComputationRenderer.js`. Compute nur in WebGPU/TSL (`ComputeNode`, `build/three.webgpu.js:41322`) | für die Menge nicht nötig. Klein: `updSparks` früh abbrechen, wenn nichts lebt | 1 | S | später |
| Niagara-style VFX | nein (kein Emitter- oder Modul-System) | nein | selbst bauen: kleiner Emitter mit Typen (Funken, Staub, Rauch, Ring) über dem vorhandenen Punkte-Puffer. Das ist die Grundlage für Abriss-Staub und den Bau-Ring | 2 | M | jetzt (schlank) |
| Flipbooks | nein (Dampf = weicher Kreis `:1200`) | nein (selbst im Shader: Atlas-UV über `gl_PointCoord`) | selbst bauen. Rauch- und Staub-Flipbook als Canvas-Atlas | 1 | S | später |
| Soft Particles | nein. Dampf, Regen und Funken haben `depthWrite:false`, aber keinen Tiefenvergleich, daher harte Schnittkanten an Wänden | kein fertiges Addon in WebGL. In TSL gibt es `viewportDepthTexture` (nur WebGPU) | selbst bauen: Die Tiefe liegt in `composer` vor (GTAO nutzt sie, nur Q1). Auf Q0 fehlt sie | 1 | M | später |
| Fluid Sim | nein (Wasser = `Reflector` + Wellen/Regenringe im Shader `:1137-1160`) | Addon `Water2.js`, kein Fluid-Solver | im Browser für Q0 nicht sinnvoll / irrelevant | 0 | L | nein |
| Smoke/Fire | teilweise: Dampf aus Gullys und Dachlüftern (`:1295`, `:1478`). Kein Feuer | nein | erweitern: Abriss-Staubwolke aus dem Dampf-Shader (größer, kürzer, gefärbt). Feuer passt nicht zum Spiel | 2 (Staub) | S | jetzt (als Abriss-Staub) |
| Destruction | nein. Beim Abriss verschwinden die Etagen **sofort**: Der Pop-Shader animiert nur neue Instanzen (`aPop.w=BIRTH`, `:1008`), es gibt 14 Funken und `glitch(.5)` (`:2350`) | nein | selbst bauen: „Ent-Pop“. Die entfernten Etagen bleiben 0,3–0,4 s als Geister-Instanzen (gleiche Buckets oder eigener Kurz-Eimer) und stauchen sich mit umgekehrter Federkurve nach unten. Dazu Staub und Trümmer | 3 | M | jetzt |
| Fracture | nein | Addon `examples/jsm/misc/ConvexObjectBreaker.js` (CPU, Mesh-basiert, nicht für InstancedMesh-Boxen) | irrelevant. Voronoi-Bruch in Diorama-Größe lohnt nicht, „Ent-Pop“ + Trümmer reicht | 0 | L | nein |
| Rigid Body | nein | Addons `examples/jsm/physics/RapierPhysics.js`, `AmmoPhysics.js`, `JoltPhysics.js` (laden WASM per CDN) | für dieses Spiel irrelevant. Trümmer mit eigener ballistischer Rechnung wie in `updSparks` genügen | 0 | L (WASM ≈ MB) | nein |
| Vehicle Physics | nein. Kinematische Bezier-Fahrt mit Beschleunigen und Bremsen (`:1870-1879`, `:1927-1930`) | nur über Rapier/Ammo-Addons | irrelevant. Optik über Secondary Motion (siehe oben) | 0 | L | nein |
| Soft Body | nein | nein | irrelevant | 0 | L | nein |
| Debris | nein | nein | selbst bauen: 6–12 kleine Box-Instanzen je Abriss (eigenes `PartSet`, Farbe des Stils), Schwerkraft, Aufprall auf `D`, 1 s. Weitere Draw-Calls: 1 | 2 | S | jetzt (zusammen mit Destruction) |
| Impact Effects | teilweise: `burst` mit Werkzeugfarbe (`:2350`, `:2434`). Kein Boden-Ring, kein Lichtblitz | – | erweitern: Beim Setzen einer Etage einen flachen additiven Ring (Schockwelle) am Fuß. Sehr kurzes Neon-Aufblitzen an der neuen Etage über `aPop` (Emissive-Spitze in den ersten 0,15 s im Pop-Shader) | 3 | S | jetzt |
| Screen-Space Effects | ja: Bloom, Tilt-Shift, GTAO (Q1), Farbsaum, Körnung, Scanlines, Vignette, Glitch (`:2047-2052`) | Addons `postprocessing/*` | vorhanden. Zusatz: Glitch ist nur bei Abriss an (`:2350`) | – | – | – |

## Game Feel

| Punkt | Im Spiel? | three.js r170 | Weg | Nutzen (0–3) | Kosten | Empfehlung |
|---|---|---|---|---|---|---|
| Hit Stop | nein | nein | für dieses Spiel weitgehend irrelevant. Höchstens 40–60 ms `dt`-Verlangsamung nur für Verkehr und Partikel bei großem Abriss. Das Einfrieren der ganzen Stadt würde eher stören | 0 | S | nein |
| Screen Shake | nein (nur der Glitch-Pass versetzt Bildzeilen, `:2050`) | nein (selbst: Offset auf `camera` nach `controls.update()`) | selbst bauen: Trauma-Modell (Wert², Perlin), sehr klein (≤0,05 Welteinheiten). Nur bei Abriss ab N Etagen, bei Blitz/Donner und beim Bau-Meilenstein. `RM` (reduced motion, `:2703`) beachten | 2 | S | jetzt |
| Camera Lag/Smoothing | ja: `enableDamping`, `dampingFactor:.08` (`:2128`), Tastatur mit `1-exp(-dt*7)` (`:2458-2461`), GSAP-Intro `power3.out` (`:2705`). Tilt-Band `dt*4` (`:2717`) | Addon `OrbitControls` | vorhanden. Kleiner Mangel: `dampingFactor` wirkt je Bild, nicht je `dt`. Auf 30-FPS-Handys fühlt sich die Kamera deshalb anders an als auf 120-Hz-Geräten | 1 | S | später |
| Camera Look-Ahead | nein | nein | für dieses Spiel kaum relevant (keine Spielfigur). Ähnlich und sinnvoller: ein sanfter Fokus-Schwenk zur Baustelle bei Belohnungen bzw. „Ausprobieren“ (`achGo` `:2656`) per GSAP | 1 | S | später |
| Coyote Time | nein | – | irrelevant (kein Springen). Analog wäre eine Pick-Toleranz am Rand; das Ziel wird beim Hover schon angezeigt | 0 | – | nein |
| Input Buffering | teilweise: Hover wird über `requestAnimationFrame` gebündelt (`:2402`), Ziehen sammelt Zellen | – | vorhanden / irrelevant | 0 | – | nein |
| Animation Canceling | ja: Das Intro bricht bei Rad- oder Tasteneingabe ab (`killIntro` `:2699-2700`, `:2585`). Ein neuer Pop überschreibt `BIRTH` | – | vorhanden | – | – | – |
| Juice | teilweise: Pop mit Überschwingen, Funken, Pentatonik je Etage (`sfx('up',lv)`), Glitch bei Abriss, Ghost-Pulsieren (`:2709`), Bereichsblinken (`:2712`), Erfolgs-Toasts. Es fehlt: zeitversetzter Pop über mehrere Zellen/Etagen, Abriss-Animation, Boden-Ring, Licht-Aufblitzen | – | erweitern (siehe einzelne Zeilen) | 3 | S–M | jetzt |
| Juice: Stagger | nein. Alle Zellen einer Aktion bekommen dasselbe `BIRTH=now` (`:2349`, `:2450`). Rechteck-Bau und Ziehen poppen gleichzeitig | – | erweitern: `BIRTH[n]=now+δ·(Abstand zum Startfeld)` (δ≈25 ms, Rechteck wellenförmig). Etagenweise geht es im Shader über `aPop.y`: `pt` um die Höhe über `aPop.y` verzögern, dann wächst der Turm von unten nach oben. Shader-Änderung ≈1 Zeile, Kosten im Bild 0 | 3 | S | jetzt |
| Haptics/Rumble | teilweise: `navigator.vibrate(18)` nur beim Lang-Druck-Abriss (`:2396`) | nein (Web-API) | erweitern: kurze Muster bei Bauen (8 ms), Abriss (20+20 ms), Erfolg und „nope“. iOS Safari unterstützt `vibrate` nicht, dort fehlt es einfach | 1 | S | jetzt (trivial) |
| Responsive Controls | ja: Ghost-Vorschau mit Lerp (`:2709`), Hover-Regionen, Ablehnung mit Ton und Toast (`refuse` `:2610`). Ghost-Lerp `.35` je Bild ist nicht an `dt` gebunden | – | vorhanden. Klein: Lerp an `dt` koppeln | 1 | S | später |
| Easing Curves | ja: GSAP `power3.out`/`power2.inOut` (`:2705`, `:2531`), Federkurve im Pop-Shader (`:888`), CSS-Eases | – | vorhanden | – | – | – |
| Squash & Stretch | ja: Pop staucht y auf 0,72 und dehnt xz auf 1,18, dann federt es zurück (`:888`) | – | vorhanden. Möglich: Stärke nach Etagenzahl staffeln | – | – | – |
| Anticipation | nein: Der Pop beginnt sofort bei `pt=0` mit f=0 (unsichtbar → wachsen) | – | erweitern: Der Ghost-Rahmen „zieht sich zusammen“ (Skalierung 0,9 für 60 ms) im Moment des Klicks. Alternativ beim Ziehen nach oben leichtes Strecken der obersten Etage. Shader/Ghost, S | 1 | S | später |
| Follow-Through | ja: gedämpfte Schwingung `cos(13pt)` nach dem Pop (`:888`). Fahrzeuge und Bahn haben keines (siehe Secondary Motion) | – | vorhanden (Bau) / erweitern (Fahrzeuge) | – | – | – |
| Glitch (spielspezifisch) | ja, nur bei Abriss (`glitch(.5)` `:2350`) mit Abklingen `pow(.02,dt)` (`:2723`) | Addon `GlitchPass.js` vorhanden, aber das eigene ist leichter | vorhanden. Möglich: kurz bei Blitz und beim Ein- und Ausschalten von Werbe-Screens | 1 | S | später |

## Audio

| Punkt | Im Spiel? | three.js r170 | Weg | Nutzen (0–3) | Kosten | Empfehlung |
|---|---|---|---|---|---|---|
| Spatial Audio | nein. Alles läuft stereo-mittig auf `AU.master` (`:2146`) | Kern `AudioListener`/`PositionalAudio` (`build/three.module.js:48564`, `:49091`). Tone `Panner3D` (Tone-API, ungeprüft) | Addon/Kern nutzen oder Tone-Panner: Bau-Plucks nach Bildschirm-x panoramieren (`Tone.Panner`, Stereo reicht). Volles 3D ist bei schräger Diorama-Kamera wenig wert | 2 (Stereo-Pan) | S | jetzt (als Stereo-Pan) |
| HRTF | nein | Kern: `PositionalAudio` setzt `panningModel='HRTF'` (`build/three.module.js:49098`) | irrelevant. Lautsprecher am Handy, Draufsicht. HRTF kostet CPU je Quelle | 0 | M | nein |
| Occlusion/Obstruction | nein | nein | irrelevant | 0 | M | nein |
| Reverb Zones | nein, ein globaler `Tone.Reverb` (decay 7) (`:2146`) | nein | irrelevant. Ein Hall genügt für ein Diorama | 0 | M | nein |
| Convolution Reverb | nein (`Tone.Reverb` baut intern selbst eine Impulsantwort) | WebAudio `ConvolverNode`, Tone `Convolver` (Tone-API, ungeprüft) | irrelevant, `Tone.Reverb` reicht | 0 | S | nein |
| Ambisonics | nein | nein | im Browser ohne Zusatzbibliothek nicht vorhanden / irrelevant | 0 | L | nein |
| Procedural Audio | ja: Pad, Bass, FM-Pluck, Pink-Noise-Regen, Brown-Noise-Donner (`:2148-2151`, `:2119`). Alles synthetisch, keine Samples | Tone.js (nicht three.js) | erweitern: synthetische Bau-Sounds je Aktion. Abriss als Rausch-Burst + tiefer Sweep statt nur `E3`-Pluck (`:2156`), Ziehen als Tonleiter (läuft schon über `lv`), Bahn-Summen, Ampel-Piepen | 3 | S | jetzt |
| Adaptive Music | teilweise: Bau-Plucks liegen auf der Pentatonik (`SCALE`). Pad und Bass laufen in festen 4-Akkord-Schleifen bei 72 BPM (`:2152-2154`), unabhängig von Tageszeit, Wetter und Stadtgröße | Tone `Transport`/`Loop` (genutzt) | erweitern: Pad-Filter und Akkordwahl nach `AP.day` (Nacht dunkler), Bass-Muster nach Sturm, zusätzliche Stimme ab Stadtgröße oder Höhe. Plucks auf `Transport`-Achtel quantisieren (`'@16n'`), damit Bauen musikalisch einrastet | 2 | S–M | jetzt (Quantisierung + Tag/Nacht-Filter) |
| Dynamic Mixing | teilweise: Regenlautstärke folgt dem Wetter (`rainVol` `:2158`). Kein Ducking, kein Kompressor | Tone `Compressor`/`Gain` (Tone-API, ungeprüft) | erweitern: Pad kurz absenken bei Donner und Erfolg. Lautstärke von Verkehr und Regen nach Zoom (`dist`) | 1 | S | später |
| Footstep Surface Detection | nein | nein | irrelevant (Figuren 3,5 cm, keine Spielfigur) | 0 | – | nein |
| Doppler | nein | Kern: `PannerNode` hat in WebAudio keinen Doppler mehr (entfernt). `PositionalAudio` bietet keinen | im Browser nicht eingebaut. Selbst als Pitch-Bend für vorbeifliegende Flugautos möglich, aber kaum hörbar | 0 | M | nein |
| Ambient Soundscapes | teilweise: Regen-Rauschen und Donner. Kein Stadtgrundrauschen, kein Verkehr, kein Hafen, kein Neon-Summen | Tone `Noise`/`Filter` (genutzt) | erweitern: 2–3 Rausch- und Brumm-Schichten (Stadt-Rumpeln gefiltert, Neon-Brummen 50 Hz leise, Möwen/Wasser nur bei Zoom zum Hafen). Lautstärke nach Zoom und Tageszeit (Verkehr tags lauter). Alles synthetisch, keine Downloads | 2 | S–M | jetzt |

## Was ist Charakter-Spiel-Zubehör (irrelevant)?
Skelette, Control Rig, IK/FBIK/Foot IK, Motion Matching, Blend Spaces, Root Motion, Motion Warping, Ragdoll, Physical Animation, Haare/Strähnen, Gesicht, Blend Shapes, Augen, Haut, Retargeting, Fußschritt-Oberflächen, Coyote Time, Hit Stop, Occlusion, Reverb Zones, HRTF, Ambisonics, Rigid-Body-/Fahrzeug-/Soft-Body-Physik, Fracture. Die Fußgänger sind etwa 3,5 cm groß und bestehen aus rund 18 Instanz-Boxen je Figur (`PMAX*18`, `:1953`). Ihre prozedurale Animation ist für die Zoomstufe angemessen.

## Was hebt das Spielgefühl am meisten?
1. Abriss-Animation mit Staub und Trümmern. Bauen fühlt sich gut an, Abreißen dagegen „löscht“ nur. (`:1008`, `:2350`)
2. Zeitversetzter Pop von unten nach oben und wellenförmig über Rechtecke. (`:888`, `:2349`, `:2450`)
3. Aufprall beim Bauen: Boden-Ring und kurzes Neon-Aufblitzen der neuen Etage.
4. Bau- und Abriss-Sounds stärker ausarbeiten, auf den Takt quantisieren, mit Stereo-Pan.
5. Fahrzeuge nicken und rollen, die Bahn fährt mit Rampe an, kleiner Screen Shake bei großen Aktionen und Blitz.
