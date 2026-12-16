# Audit ATMO: Atmosphäre, Wasser, Natur, Post, Kantenglättung (Neon City)

Grundlage: `/home/claude/neoncity/index.html` (2734 Zeilen), `README.md`, three.js r170 unter `/tmp/neonlibs/three-0.170.0/package/`.
Hinweis: Im Paket gibt es **kein `src/`**, nur `build/` (three.module.js, three.webgpu.js) und `examples/jsm`. Kern-Aussagen sind deshalb gegen `build/three.module.js` geprüft.
Abkürzungen: `I:` = index.html-Zeile, `P/` = `/tmp/neonlibs/three-0.170.0/package/`. Das Spiel lief bei diesem Audit nicht im Browser, alles ist aus dem Code gelesen (Flimmern ist also hergeleitet, nicht angesehen).

## Ist-Zustand in Kürze

**Post-Kette** (I:2021–2053): `RenderPass` → `GTAOPass` (halbe Auflösung, nur Q1, `needsSwap=false`) → `aoMix` (ShaderPass, AO außer auf Leuchtendem) → `UnrealBloomPass(.85,.4,.95)` → `OutputPass` (Tone Mapping + sRGB) → `tiltH` → `tiltV` (9-Tap, Band folgt Blickpunkt, I:2721) → `fx` (Farbsaum, Sättigung, Vignette, Körnung, Scanlines, Glitch; I:2047–2053) → Bildschirm.
- Render-Target: `HalfFloatType`, `samples: Q?4:0` (I:2022). `setQuality` setzt `samples` auf beiden Ping-Pong-Targets (I:2140). `EffectComposer` klont das Target (P/examples/jsm/postprocessing/EffectComposer.js:38). Deshalb laufen **alle** Vollbild-Pässe (aoMix, Output, Tilt×2, fx) in Q1 in 4×-MSAA-HalfFloat-Targets, mit Resolve nach jedem Pass. Das kostet Bandbreite und bringt nichts.
- Tone Mapping: `ACESFilmicToneMapping`, Belichtung 1.15 (I:571). Je Tageszeit-Stützpunkt wird sie geskriptet über `AP.ex` (I:2107), Bloom-Stärke über `AP.bl` (I:2101).
- Pixel Ratio: Q1 ≤ 1.75, Q0 = 1 (I:2135). Einmaliger fps-Test nach 6 s schaltet auf Q0 (I:2725). Touch startet in Q0 (I:573).

**Kantenglättung**: Q1 nutzt 4× MSAA im Composer-Target, Q0 hat **gar keine Kantenglättung** (`antialias:false`, I:570). Kein FXAA/SMAA/TAA.
- Problem 1, MSAA vor dem Tone Mapping: Das Resolve mittelt lineare HDR-Werte. Ein Neonpixel mit Wert ~2.6 (z. B. `LAMP_A`, `WATERLINE` I:558) neben Schwarz wird gemittelt zu ~1.3, und das bildet ACES fast auf Weiß ab. Helle Neon- und Fensterkanten bleiben deshalb **auch in Q1 treppig**, MSAA hilft fast nur an dunklen Kanten.
- Problem 2, Geometrie unter einem Pixel: Glow-Leisten sind 0,006–0,022 Einheiten dick (z. B. Kaikante I:1241–1242, Schaumlinie I:1243). In der Standardansicht (Abstand 23,5, fov 38°, I:576/2704) ist ein Pixel bei 1080p und pr=1 rund 0,015 Einheiten groß. Die Leisten sind also unter einem Pixel breit, krabbeln und blitzen beim Orbit, in Q0 ohne jede Glättung.
- Positiv: Shader-seitiges `fwidth`-AA gibt es schon an Fensterkanten (I:773), Fassaden-Details (I:927), Lichtkanten `aEdg` (I:935), Sternen (I:1120) und Regenringen (I:1152). Die Texturen haben Anisotropie 8 (I:581).

**Nebel/Volumetrik**: Ein einziger `FogExp2` (I:578). Farbe und Dichte kommen je Tageszeit und Wetter aus `computeAP` (I:2091–2098, Nebel +.055, Smog +.032). Der Wasser-Shader rechnet eigenen Exp²-Nebel (I:1166), Himmel und Skyline-Ringe sind `fog:false` (I:1114, 1131). Es gibt keinen Höhennebel und keine Volumetrik. Vorhanden sind gefälschte Lichtkegel: Suchscheinwerfer (additiver Zylinder, Alpha .07, I:1688–1691) und Holo-Strahlen (I:1683–1685). Bei Nebel bekommt Neon „Lichthöfe“ nur über mehr Bloom (`AP.bl += .18*f`, I:2096).

## Tabelle

| Punkt | Im Spiel? | three.js r170 | Weg | Nutzen 0–3 | Kosten Bildzeit/Aufwand | Empfehlung |
|---|---|---|---|---|---|---|
| **Atmosphere & Sky** | | | | | | |
| Physical Sky Atmosphere | nein, Gradient-Himmel mit 3 Farben je Stützpunkt (I:1114–1129, DAYK I:2058ff.) | Addon `P/examples/jsm/objects/Sky.js` (Preetham), TSL `SkyMesh.js` | Addon nutzen möglich, passt aber nicht zum stilisierten Neon-Himmel | 0 | S/S | nein |
| Rayleigh | nein (Farben handgesetzt) | in Sky.js (`rayleigh`, Sky.js:53) | irrelevant (Stil) | 0 | S/S | nein |
| Mie | nein. Sonnen-/Mondhof als `pow(sd,24)`+`pow(sd,4)` (I:1123) | in Sky.js (`mieCoefficient`, Sky.js:54) | vorhanden (stilisiert) | 0 | –/– | nein |
| Aerial Perspective | teilweise: FogExp2 färbt mit Distanz ein (I:578, 2100), Skyline-Ringe in Nebelfarbe (I:2103) | Kern Fog | vorhanden | 1 | –/– | nein |
| Height Fog | nein | nein (nur Distanz-Fog in Kern-Chunk `fog_fragment`) | selbst bauen: `ShaderChunk.fog_fragment`/`fog_pars_*` global ersetzen (Weltposition, exp-Abfall mit der Höhe), Wasser-Shader I:1166 gleich mitziehen | 3 | S/S | **jetzt** |
| Exponential Height Fog | nein | nein | wie Height Fog (dieselbe Formel: Dichte·exp(−y/H) integriert) | 3 | S/S | **jetzt** (mit Height Fog) |
| Volumetric Fog | nein | nein (WebGL); TSL hat nur `VolumeNodeMaterial` für 3D-Texturen (build/three.webgpu.js) | selbst bauen (Raymarch) wäre zu teuer für Handys | 2 | L/L | nein |
| Froxel Fog | nein | nein | im Browser (WebGL2, ohne Compute) praktisch nicht machbar in Handy-Budget | 1 | L/L | nein |
| God Rays / Light Shafts | teilweise: Suchscheinwerfer-Kegel (I:1688–1691), Holo-Strahl (I:1683–1685) | Addon-Shader `P/examples/jsm/shaders/GodRaysShader.js` (Screen-Space, braucht Depth/Occlusion-Pass) | erweitern: additive Kegel für Laternen/große Schilder, Stärke ∝ Regen/Nebel/Smog. Mond-God-Rays per Screen-Space lohnen kaum (Kamera blickt schräg nach unten, Mond meist außerhalb des Bildes) | 2 (Neon) / 0–1 (Mond) | S/S (Overdraw auf Handy begrenzen) | **jetzt** (Neon-Kegel), Mond nein |
| Crepuscular Rays | nein | GodRaysShader.js | selbst bauen/Addon; Sonne steht selten im Bild | 0 | M/M | nein |
| Volumetric Clouds | nein | nein (WebGL); nur Beispiel-Material in TSL | irrelevant: Himmel ist aus der Draufsicht kaum zu sehen | 0 | L/L | nein |
| Cloud Shadows | nein | nein | selbst bauen: wandernde Rausch-Maske, multipliziert ins Richtungslicht (onBeforeCompile) | 1 | S/S | später (Tag + Sturm) |
| Sky Dome | ja, Kugel r=200 mit ShaderMaterial (I:1129) + 2 Skyline-Ringe (I:1131–1135) | Kern | vorhanden | – | – | – |
| Star Field / Night Sky | ja, prozedural mit fwidth-AA (I:1118–1122), Polarlicht (I:1124–1127) | – | vorhanden | – | – | – |
| Moonlight | ja, DirectionalLight `moon` mit Schatten 2048 (I:1112–1113), wandert als Sonne/Mond (I:2105), Scheibe im Himmel (I:1123/2106) | Kern | vorhanden | – | – | – |
| Weather System | ja: Regen, Sturm, Schnee, Nebel, Smog, Polarlicht kombinierbar, weich überblendet (I:2072–2118) | – | vorhanden | – | – | – |
| Rain/Snow Particles | ja: 6500 Regen-LineSegments (I:1176–1182), 3600 Schnee-Points (I:1183–1191), Blitz (I:1192–1197) | – | vorhanden. Möglich: Regenfäden im Laternenlicht aufhellen | 1 | S/S | später |
| Wind System | nein (Schnee driftet fest um +x, I:1188) | nein | selbst bauen: ein globaler Wind-Uniform für Regen-Neigung, Schnee, Bäume, Dampf | 1 | S/S | später |
| Dust/Haze | teilweise: Smog-Wetter (I:2095), Dampf-Partikel (I:1198–1200) | – | vorhanden | – | – | – |
| Heat Shimmer | nein | nein | irrelevant (Cyberpunk-Nacht/Regen) | 0 | S/S | nein |
| **Water** | | | | | | |
| FFT Ocean | nein | nein (nur WebGPU-Demos) | irrelevant: ruhiges Hafenbecken | 0 | L/L | nein |
| Gerstner Waves | nein; flache Ebene, Wellen nur als UV-Verzerrung der Spiegelung (I:1149–1150) | Addon `Water.js` ähnlich (normal-map-basiert) | irrelevant, Verzerrung reicht | 0 | M/M | nein |
| Water Caustics | nein | nein | selbst bauen (Kaustik-Textur auf Stützen nahe der Wasserlinie); man sieht kaum etwas davon | 1 | S/S | nein |
| Underwater Fog | nein | nein | irrelevant (kein Unterwasser) | 0 | – | nein |
| Refraction | nein, Wasser deckend | Addon `P/examples/jsm/objects/Refractor.js`, `Water2.js` | irrelevant: Spiegel-Look ist gewollt (README) | 0 | M/M | nein |
| Foam | teilweise: „Schaumlinie“ als Glow-Leiste an der Kaikante (I:1243) | nein | erweitern: weicher Schaum-/Kontaktsaum im Wasser-Shader, Abstand zum Land aus 20×20-Raster als kleine Textur | 2 | S/S | später |
| Shoreline Waves | nein | nein | selbst bauen, mit Foam zusammen | 1 | S/M | später |
| Flow Maps | nein | Addon `Water2.js` (flowMap, Water2.js:48) | irrelevant (stehendes Hafenwasser) | 0 | – | nein |
| Depth-Based Water Color | nein; `uTint` + Spiegelung (I:1165), kein Depth-Texture | nein | selbst bauen: statt Tiefe den Abstand zum Kai (Raster-SDF) → hellerer Saum, Lichtband | 2 | S/S | später (zusammen mit Foam) |
| Water Reflections | ja: `Reflector` mit halber Auflösung (I:1171, 2136), Regen/Vorschau ausgeblendet (I:1173). Q0: metallisches Standard-Material mit Env-Map (I:1174) | Addon `Reflector.js` | vorhanden | – | – | – |
| Wet Surfaces | ja: `uWet` senkt Rauheit und dunkelt ein (I:908–909), Pfützen in Asphalt-Farbe/Höhe/Rauheit (I:633–637), additive Lichtspiegelungen `matRefl`/`wetRefl` (I:959, 1266) | SSR: Addon `SSRPass.js` (teuer) | vorhanden. SSR wäre zu teuer | – | L für SSR | nein (SSR) |
| Ripples | teilweise: Regenringe auf dem Wasser (I:1153–1160); nicht in Pfützen auf Straßen | – | erweitern: denselben Ring-Code in die Asphalt-Rauheit/Normale bei `uWet` | 1 | S/S | später |
| **Foliage & Nature** (Parks, Dachgärten) | | | | | | |
| Foliage Wind | nein | nein | selbst bauen im vorhandenen `popify`-Vertex-Hook (I:880ff.): Laubkugeln pendeln, stärker bei Sturm | 1 (2 bei Sturm) | S/S | später |
| Vertex Wind | nein | nein | wie oben | 1 | S/S | später |
| Pivot Painter | nein | nein | irrelevant (Kugelbäume aus Instanzen) | 0 | – | nein |
| Grass Instancing | nein; Wiese = texturierter Quader (I:1308, 954) | Kern InstancedMesh | selbst bauen; bei Zoom an Fassaden kaum sichtbar, Dreiecks-Budget | 1 | M/M | nein |
| Grass Interaction | nein | nein | irrelevant | 0 | – | nein |
| Tree Impostors | nein | nein | irrelevant (wenige, billige instanzierte Bäume) | 0 | – | nein |
| Foliage Translucency | nein; Laub `MeshStandardMaterial` flatShading (I:960), Leuchtbäume `matGlow` | Kern hat `MeshPhysicalMaterial.transmission`/Sheen, keine Blatt-Transluzenz | irrelevant (Leuchtbäume sind selbst Lichtquelle) | 0 | – | nein |
| Leaf Backlighting | nein | nein | irrelevant | 0 | – | nein |
| Alpha-to-Coverage | nein (keine Alpha-Test-Vegetation) | Kern `material.alphaToCoverage` | irrelevant | 0 | – | nein |
| Dithered LOD Transition | nein (kein LOD) | Kern `LOD` ohne Dither | irrelevant | 0 | – | nein |
| Procedural Scattering | ja, hash-basiert: Bäume, Blumen, Laternen je Park-Ebene (I:1307–1331) | Addon `P/examples/jsm/math/MeshSurfaceSampler.js` (nicht nötig) | vorhanden | – | – | – |
| Biome Rules | teilweise: Park-Ebenen (I:1034, PKN), Dachgarten je Stil/Höhe (I:1490–1514) | – | vorhanden | – | – | – |
| Ground Cover | teilweise: Blumen in der Wiese (I:1318), Kieswege (I:1315) | – | vorhanden | – | – | – |
| Rocks & Debris Scattering | teilweise: Zen-Garten-Steine/Kies (I:1492) | – | vorhanden | – | – | – |
| Terrain Blending | nein | nein | irrelevant (kein Terrain, Raster auf Wasser) | 0 | – | nein |
| Landscape Layers | nein | nein | irrelevant | 0 | – | nein |
| **Post-Processing & Camera** | | | | | | |
| HDR | ja, HalfFloat-Composer (I:2022) | Kern | vorhanden | – | – | – |
| Tone Mapping | ja, im OutputPass (I:2036) mit `renderer.toneMapping` | Kern; OutputPass kann ACES/AgX/Neutral (P/examples/jsm/postprocessing/OutputPass.js:60–65) | vorhanden | – | – | – |
| ACES | ja (I:571) | Kern (build/three.module.js:62) | vorhanden. Achtung: ACES verschiebt gesättigtes Pink/Blau in heller Neonlast Richtung Weiß und Farbstich | – | – | Vergleich mit AgX |
| Filmic | = ACES Filmic | Kern | vorhanden | – | – | – |
| AgX | nein | Kern (`AgXToneMapping`, build/three.module.js:64), auch `NeutralToneMapping` (:65) | vorhanden, nur umschalten und Bloom/Belichtung neu abstimmen | 2 | S/S (0 ms) | **jetzt** (A/B-Test) |
| Color Grading | teilweise: Sättigung im fx-Pass (I:2051, 2054), Farben je Stützpunkt | Addon `LUTPass.js` | erweitern | 2 | S/S | **jetzt** (mit LUTs) |
| LUTs | nein | Addon `P/examples/jsm/postprocessing/LUTPass.js` + `loaders/LUTCubeLoader.js`, `LUT3dlLoader.js`, `LUTImageLoader.js` | Addon nutzen: 2–4 LUTs (Nacht/Tag/Smog/Sturm) nach Wetter überblenden oder 32³-LUT im fx-Pass sampeln | 2 | S/S (1 Textur-Lookup) | **jetzt** |
| Auto-Exposure | teilweise: geskriptet je Tageszeit (`AP.ex`, I:2107), keine Histogramm-Anpassung | nein | irrelevant: Diorama mit gesteuerter Stimmung, geskriptet ist besser | 0 | M/M | nein |
| EV100 | nein | Kern hat physikalische Lichteinheiten, keine Kamera-EV | irrelevant | 0 | – | nein |
| Local Exposure | nein | nein | selbst bauen, kaum Nutzen | 0 | M/M | nein |
| Bloom | ja, UnrealBloomPass, Stärke je Tageszeit/Wetter (I:2036, 2101) | Addon | vorhanden | – | – | – |
| Lens Flare | nein | Addon `P/examples/jsm/objects/Lensflare.js` (mit Occlusion-Readback) | Addon möglich, wirkt bei Blimp/Mond eher kitschig | 0–1 | S/S | nein |
| Anamorphic Flare | nein | nur WebGPU/TSL (`P/examples/jsm/tsl/display/AnamorphicNode.js`) | selbst bauen: horizontaler Blur auf Bloom-Hellpass (eine Mip-Stufe), dazuaddieren. Typisch Cyberpunk | 2 | S–M/S (1–2 kleine Pässe) | später |
| DoF | teilweise: Tilt-Shift in Bildschirm-Band ohne Tiefe (I:2037–2045, 2721) | Addon `BokehPass.js` (tiefenbasiert) | vorhanden (passt zum Miniatur-Look). Tiefenbasiert nur bei nahem Fassaden-Zoom besser | 1 | M/M | später |
| Bokeh | nein | Addon `BokehPass.js`, `shaders/BokehShader2.js` | selbst bauen (Neon-Kreise in der Unschärfe) wäre schön, aber teuer | 1 | M/M | nein |
| Motion Blur | nein | nur TSL `tsl/display/MotionBlur.js`; WebGL nur `AfterimagePass.js` | irrelevant (ruhiges Aufbauspiel) | 0 | M/M | nein |
| Per-Object Motion Blur | teilweise gefälscht: Lichtspuren der Autos (`carTrail`, I:1710) | `shaders/VelocityShader.js` (Addon-Baustein) | vorhanden (Trails) | – | – | – |
| Chromatic Aberration | ja, radial im fx-Pass (`uCA`, I:2050) | Addon RGBShiftShader | vorhanden | – | – | – |
| Vignette | ja (`uVig`, I:2051) | – | vorhanden | – | – | – |
| Film Grain | ja (`uGrain`, I:2051), Grain auf Canvas-Texturen (I:582) | Addon FilmPass | vorhanden | – | – | – |
| Lens Distortion | nein | nein | irrelevant | 0 | – | nein |
| Sharpening | nein | nein | selbst bauen (CAS-artig im fx-Pass), hilft in Q0 bei pr=1 nach SMAA/FXAA | 1 | S/S | später |
| Physical Camera | nein | Kern `PerspectiveCamera.setFocalLength/filmGauge` | irrelevant | 0 | – | nein |
| Cine Camera | nein | nein | irrelevant | 0 | – | nein |
| Focal Length / Sensor Size | fov 38° fest (I:576) | Kern | vorhanden/irrelevant | 0 | – | nein |
| Camera Shake | nein (Blitz nur Licht + Glitch-Effekt, I:2115, 2519) | nein | selbst bauen, leichtes Zittern bei Donner; Zugänglichkeit (reduced-motion I:2705 berücksichtigen) | 1 | S/S | später |
| White Balance | nein explizit; Licht-/Nebelfarben je Stützpunkt | nein | über LUT erledigt | 0 | – | nein |
| **Anti-Aliasing & Upscaling** | | | | | | |
| TAA | nein | Addon `TAARenderPass.js` (nur Akkumulation bei stehender Szene, **ohne** Reprojektion; TAARenderPass.js:11, 26) | Addon nur für Standbild sinnvoll; im Spiel ziehen Autos, Regen und Schilder Geisterbilder | 1 | M/M | nein (Spiel) / Fotomodus siehe SSAA |
| TSR | nein | nein | im Browser nicht machbar (UE-eigen) | 0 | – | nein |
| DLSS | nein | nein | im Browser nicht machbar | 0 | – | nein |
| FSR | nein | nein | FSR2/3 braucht Motion Vectors und Compute: nicht machbar. FSR1 (EASU+RCAS) als Shader selbst baubar, lohnt bei pr≤1,75 kaum | 1 | M/M | nein |
| XeSS | nein | nein | im Browser nicht machbar | 0 | – | nein |
| MSAA | ja, 4× nur Q1 (I:2022, 2140) | Kern (WebGL2 `samples`) | erweitern: Resolve vor Tone Mapping lässt helle Neonkanten treppig; zudem MSAA auf allen Ping-Pong-Targets (EffectComposer.js:38). Entweder MSAA nur für die Szene (eigenes Target vor dem Composer) oder durch SMAA ersetzen | 2 | S–M/spart Bildzeit | **jetzt** (mit SMAA) |
| FXAA | nein | Addon-Shader `P/examples/jsm/shaders/FXAAShader.js` (kein FXAAPass in r170), per ShaderPass | Addon nutzen, nach OutputPass vor Tilt; für Q0 (heute ganz ohne AA) | 2 | S/S (1 Pass) | **jetzt** (Q0) |
| SMAA | nein | Addon `P/examples/jsm/postprocessing/SMAAPass.js` | Addon nutzen nach OutputPass (LDR, also nach Tone Mapping, wo MSAA versagt) | 3 | S/S–M (3 Pässe) | **jetzt** (Q1) |
| Temporal Reprojection | nein | nur TSL `TRAAPassNode.js` (WebGPU) | in WebGL selbst bauen = L, Ghosting bei Neon/Regen | 1 | L/L | nein |
| Jitter | nein | in TAA/SSAARenderPass (Addon), TRAA (TSL) | siehe TAA | 0 | – | nein |
| Motion Vectors | nein | Addon-Shader `VelocityShader.js`; MRT-Velocity nur TSL | nur nötig für TAA/Motion Blur → nein | 0 | M/M | nein |
| Dynamic Resolution | teilweise: feste Pixel-Ratio-Kappen (I:2135) + einmaliger fps-Test → Q0 (I:2725) | Kern `setPixelRatio` | erweitern: laufend Pixel Ratio 0,75–1,75 nach Frame-Zeit nachregeln (mit Hysterese, Composer und Reflector-Target mit, I:2135–2136) | 2 | S/S | später (bald) |
| Frame Generation | nein | nein | im Browser nicht machbar | 0 | – | nein |
| *Zusatz:* SSAA im Fotomodus | nein (`photo()` blendet nur UI aus, I:2548) | Addon `SSAARenderPass.js` / `TAARenderPass.js` mit `accumulate` | Addon nutzen: bei stehender Kamera im Fotomodus akkumulieren → saubere Neonkanten auf Screenshots | 2 | S/S (nur im Fotomodus) | später |
| *Zusatz:* Mindestbreite für Neon unter einem Pixel | nein | nein | selbst bauen: im `popify`-Vertex-Hook (I:880–886) dünne Glow-Instanzen auf ≥1 px Bildbreite aufweiten und Helligkeit im Verhältnis senken (wie Linien-AA „Phone-Wire“) | 3 | S–M/S (0 ms) | **jetzt** |

## „Jetzt“-Kandidaten (Reihenfolge nach Nutzen/Aufwand)
1. **SMAA (Q1) / FXAA (Q0) nach dem OutputPass**, dafür MSAA auf den Ping-Pong-Targets aus oder nur für die Szene. Addon. Behebt die treppigen hellen Neonkanten, die das MSAA-Resolve vor dem Tone Mapping übrig lässt. Q0 bekommt überhaupt erst Kantenglättung.
2. **Mindestbreite für Neon unter einem Pixel** (Vertex-Hook): beseitigt das Krabbeln der 0,006–0,022 breiten Leisten, kostet keine Bildzeit. Selbst bauen.
3. **Exponentieller Höhennebel** über `ShaderChunk.fog_*`, plus Wasser-Shader. Selbst bauen, ~0 ms. Gibt Tiefe zwischen den Türmen bei Nacht, Nebel und Smog.
4. **Lichtkegel für Laternen und große Schilder bei Regen/Nebel**: den vorhandenen `searchMat` erweitern. Overdraw auf Handys begrenzen (Anzahl kappen, Q0 schwächer).
5. **Tone Mapping AgX gegen ACES testen und Wetter-LUTs**: Kern + Addon `LUTPass`, ~0–0,3 ms.
