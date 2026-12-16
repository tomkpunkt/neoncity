# Audit LICHT – Lighting, Shadows & Occlusion (Neon City, three.js r170, WebGL)

Quellen: `/home/claude/neoncity/index.html` (Zeilen = `index.html:N`), three.js r170 unter
`/tmp/neonlibs/three-0.170.0/package/` (`build/three.module.js` = Kern, `build/three.webgpu.js` = WebGPU/TSL, `examples/jsm/...` = Addons).
Hinweis: Das Paket hat kein `src/`, Kernbelege daher mit Zeilen aus `build/three.module.js`.

## Bestandsaufnahme: wie wird heute beleuchtet?

**Echte Lichter: genau zwei.** `HemisphereLight` (`index.html:1111`) und ein `DirectionalLight` „moon“, der tagsüber als Sonne wandert (`index.html:1112-1113`, Richtung `lightDir` `index.html:2076`, Werte je Tageszeit `index.html:2045-2054`, gesetzt in `applyAP` `index.html:2099-2107`). Dazu eine PMREM-Umgebung aus einer Box mit sechs bunt leuchtenden Flächen, je eine für Tag und Nacht (`makeEnv`, `index.html:1105-1110`). Das ist eine „Neon-IBL“, die aber nicht vom Ort abhängt. Es gibt **keine Point-, Spot- oder RectArea-Lights** (grep: keine Treffer).

**Gemessene Leucht-Instanzen in der Startstadt** (headless, `NEON.B[k].n`, 92 Gebäudefelder):

| Eimer | Anzahl | Was | Material |
|---|---|---|---|
| win0–3 | 498 | Fenster (je Instanz 1 Fenster mit Interior-Mapping, eigener An/Aus-Takt) | `MeshBasicMaterial` + ROOM_GLSL (`index.html:956`, `770-800`) |
| winC0–3 | 37 | Fenster an Eckformen | dto. |
| shop | 54 | Schaufenster | `index.html:957` |
| glow | 842 | Leuchtbänder, Lampen, Soffit-Licht unter Überhängen, Bahn-Streifen usw. (44 `B.glow.add`-Stellen) | `MeshBasicMaterial` (`index.html:958`) |
| gsph | 121 | Laternen/Kugellichter | dto. |
| sign | 116 | 58 Leuchtschilder (Vorder- und Rückseite) | additiv (`index.html:961`) |
| ad/adP | 6 | Werbetafeln | Basic (`index.html:964-965`) |
| blink | 16 | Blinklichter | Basic (`index.html:963`, Takt `index.html:2715`) |
| refl | 46 | gefakte Spiegelflecken auf nassem Boden (Lampen `index.html:1264`, Schilder `index.html:1267`) | additiv (`index.html:959`) |

Insgesamt also **rund 1.700 leuchtende Instanzen, davon ~590 Fenster und ~1.100 Neon/Lampen**. **Keine davon beleuchtet irgendetwas.** Sie sind nur emissiv (Basic-Material, HDR-Farben >1, z. B. `WARM/PINK/CYAN` `index.html:563`), Bloom macht daraus Lichthöfe (`index.html:2036`). Der GTAO-Mix spart helle Pixel aus (`index.html:2031`).

**„Bounce“ in `popify`** (`index.html:874`, `905-922`): Das ist **kein** Licht von den Neonquellen. Ein **ortsunabhängiger Zweifarben-Sinus** `mix(uBA,uBB, 0.5+0.5*sin(x*.42+z*.29))` wird mit der Höhe abgeschwächt (`exp(-y*.5)`) und als `totalEmissiveRadiance` auf alle Standard-Materialien mit `bounce`/`wuv` addiert. Farben und Stärke kommen aus dem Tageszeit-Stützpunkt (`ba`,`bb`,`bs` in `index.html:2045ff`, gesetzt `index.html:2101`). Dazu kommt eine Höhen-Abdunklung `diffuseColor*=mix(.5,1,smoothstep(.05,1.1,y))` (`index.html:921`), eine Art Boden-AO-Fake. Ein pinkes Schild über einer Straße färbt diese also nicht pink. Die Wand wird dort pink oder cyan, wo der Sinus es will.

**Weitere Fakes:** Lichtkegel der Scheinwerfer als additive Decals (`carConeS` `index.html:1795`, `1942`), Suchscheinwerfer als additive Kegel ohne Lichtwirkung (`index.html:1688-1691`, `2719`), Holo-Strahl (`index.html:1685`), Blitz über die Stärke des Hemi-Lichts (`computeAP` `index.html:2085`), Autos und Figuren über `selfLit` (`index.html:1785`).

**Schatten/AO heute:** PCFSoft mit 2048² für das eine Richtungslicht, Ortho ±14 bei einem Feld von ±10 (`index.html:572`, `1112-1113`), nur in Q1 (`setQuality` `index.html:2139`). GTAO in halber Auflösung, nur Q1, als Nachbearbeitung auf das **fertige** Bild multipliziert, also auch auf direktes Licht und Spiegelungen (`index.html:2024-2034`). Kontaktschatten unter Simsen im Shader (`CSU`, `band` `index.html:873`, `938-940`), Kavitäten in die Texturen gebacken (`cavity()` `index.html:~604`).

## Tabelle

| Punkt | Im Spiel? | three.js r170 | Weg | Nutzen 0–3 | Kosten Bildzeit/Aufwand | Empfehlung |
|---|---|---|---|---|---|---|
| **LIGHTING** | | | | | | |
| Global Illumination (GI) allgemein | teilweise, nur als Fake: Sinus-Bounce `index.html:917-922`, Hemi + PMREM `1105-1111` | keine GI im Kern; Bausteine LightProbe (`three.module.js:46361`), lightMap (`:14090`) | selbst bauen (siehe Neon-Lichtkarte) | 3 | M/M | jetzt (als Neon-Lichtkarte) |
| Real-time GI | nein | nein (WebGL); auch TSL hat nichts Fertiges | selbst bauen, nur vereinfacht (2D-Lichtkarte) | 2 | M–L/L | später |
| Baked GI | nein | `ProgressiveLightMap` (`examples/jsm/misc/ProgressiveLightMap.js:20`), braucht UV2 je Mesh | für dieses Spiel unpassend: Stadt wird nach jeder Änderung neu gebaut, nur Instancing, keine UV2 | 1 | S/L | nein |
| Lightmaps | nein (`lightMap` nirgends genutzt) | Kern `lights_fragment_maps` (`three.module.js:14090`) | erweitern: statt UV-Lightmap eine Top-Down-Welt-Textur über `vWp.xz` in `popify` lesen | 3 | S/M | jetzt (als Top-Down-Lichtkarte, s. u.) |
| Light Probes | nein | Kern `LightProbe` (`:46361`), `LightProbeGenerator.fromCubeRenderTarget` (`examples/jsm/lights/LightProbeGenerator.js:130`); nur **eine** globale Probe im WebGL-Renderer | Addon nutzen bringt wenig (global = Hemi); ein Gitter aus Proben selbst bauen | 1 | S/M | nein |
| Irradiance Volumes | nein | nur WebGPU: `IrradianceNode`/`LightProbeNode` (`three.webgpu.js:44882`, `:63191`), kein Volumen | selbst bauen (3D-Textur oder 2–3 Höhenlagen der Lichtkarte) | 2 | S/M | später (Höhenlagen der Neon-Lichtkarte) |
| DDGI | nein | nein | im Browser/WebGL praktisch nicht machbar (braucht Raytracing oder Compute) | 0 | L/L | nein |
| Radiance Cache | nein | nein | im Browser nicht sinnvoll machbar | 0 | L/L | nein |
| Surfel GI | nein | nein | nicht machbar (Compute/RT) | 0 | L/L | nein |
| Voxel GI (VXGI) | nein | nein | WebGL2 ohne Compute/3D-Rasterisierung: nicht praktikabel; Mobile Q0 ausgeschlossen | 0 | L/L | nein |
| Screen-Space GI (SSGI) | nein | nein (kein SSGI-Pass in `examples/jsm/postprocessing`, kein SSGI-Node in `tsl/display`) | selbst bauen; teuer, Rauschen + TAA nötig | 1 | L/L | nein |
| Lumen-style Hybrid GI | nein | nein | im Browser nicht machbar | 0 | L/L | nein |
| Multi-Bounce Indirect Light | nein | nein | irrelevant bzw. per Lichtkarte (1 Bounce) ausreichend | 0 | –/– | nein |
| Color Bleeding | teilweise: Sinus-Neonfarbe auf Bodennähe `index.html:922`, ortsunabhängig | – | erweitern: Farbe aus echter Emissions-Lichtkarte | 3 | S/M | jetzt |
| Sky Light | ja: HemisphereLight `index.html:1111`, Farben je Tageszeit `2100` | Kern `HemisphereLight` (`three.module.js:45578`) | vorhanden | – | – | – |
| Skylight Occlusion | teilweise: Höhen-Abdunklung `index.html:921`, GTAO nur Q1 | nein | selbst bauen: Top-Down-Höhenkarte (beim Neubau rendern), Himmels-Sichtbarkeit in Gassen und am Fassadenfuß, auch in Q0 | 3 | S/M | jetzt |
| Bent Normals | nein | nein (GTAOPass gibt nur AO/Denoise aus, `GTAOPass.js:572`) | selbst bauen; bei Diorama-Abstand kaum sichtbar | 0 | M/M | nein |
| Spherical Harmonics Lighting | nein (nur über PMREM) | Kern `LightProbe` mit SH9 (`:46361`) | Addon nutzen möglich, ersetzt aber nur Hemi/Env | 1 | S/S | nein |
| IBL | ja: PMREM aus Box mit Neonflächen `index.html:1105-1110`, `scene.environment` | Kern `PMREMGenerator` (`:16516`) | vorhanden; Verbesserung: Env aus der echten Stadt (CubeCamera `:12895`) einmal je Neubau | 1 | S beim Neubau/S | später |
| HDRI Environment Lighting | nein (prozedural statt HDRI) | Kern + `RGBELoader`/`EXRLoader` | für dieses Spiel irrelevant (prozeduraler Neon-Look passt besser, eine Datei/CDN) | 0 | –/– | nein |
| Physical Sun & Sky | teilweise: eigener Himmel mit Sonnenscheibe `index.html:1114`, Farb-Stützpunkte `2045-2054` | Addon `Sky` (`examples/jsm/objects/Sky.js:24`, Preetham) | vorhanden (stilisiert passt besser) | 1 | S/S | nein |
| Directional Light | ja: Sonne/Mond `index.html:1112`, wandert `2076`, `2105` | Kern `DirectionalLight` (`:46016`) | vorhanden | – | – | – |
| Point/Spot/Rect/Area Lights | **nein** (keine Instanz im Code) | Kern `PointLight` (`:45951`), `SpotLight` (`:45797`), `RectAreaLight` (`:46068`) | Addon/Kern nutzen: 2–4 „Hero“-PointLights nur in Q1, an die hellsten Quellen nahe `controls.target` gehängt und jedes Bild neu verteilt (feste Anzahl, sonst Shader-Neukompilierung) | 2 | M (jede Standard-Instanz durchläuft die Lichtschleife)/S | jetzt (nur Q1, ≤4) |
| LTC Area Lights | nein | Kern-Shader LTC (`:14086`), LUT per `RectAreaLightUniformsLib.init` (`examples/jsm/lights/RectAreaLightUniformsLib.js:6`) | Addon nutzen, z. B. 1–2 für große Werbetafeln; pro Licht teuer, keine Schatten | 1 | M/S | später |
| IES Light Profiles | nein | nur WebGPU: `IESSpotLight` (`three.webgpu.js:77872`) | im WebGL nur selbst bauen; im Diorama irrelevant | 0 | –/– | nein |
| Light Functions/Gobos/Cookies | nein (Suchscheinwerfer nur als Kegel `index.html:1688-1691`) | Kern: `SpotLight.map` (`three.module.js:45817`, `spotLightMap` im Shader) | Kern nutzen, z. B. ein Suchlicht-Spot mit Cookie auf Wolken/Dächern; eher Kür | 1 | M/S | später |
| Emissive Lighting | teilweise: ~1.700 emissive Instanzen ohne Lichtwirkung (Tabelle oben) | Kern hat keine emissive→Licht-Kopplung | selbst bauen: Emissions-Lichtkarte (Many-Light über Textur) | 3 | S/M | jetzt |
| Practical Lights | teilweise: Laternen, Soffits, Lampen als Glühkörper (`index.html:1264`, `1400`, `1451`) + Spiegelfleck `refl` nur für Lampen und Schilder (`1264`, `1267`) | – | erweitern: `refl`-Decals auch für Schaufenster, untere Leuchtbänder, Bogen; später über Lichtkarte | 2 | S/S | jetzt |
| Motivated Lighting | teilweise: Licht ist Stimmung (Sinus), nicht von Quellen motiviert | – | erweitern über Lichtkarte (Licht kommt dann sichtbar vom Schild) | 2 | –/– | jetzt (Folge der Lichtkarte) |
| Three-Point Lighting | nein | – | für dieses Spiel irrelevant (keine Figuren-Nahaufnahmen) | 0 | –/– | nein |
| Rim Light | teilweise: Lichtkante an Gebäudeecken `index.html:933-943`, Neon-Glanz bei flachem Winkel an Autos (README Fahrzeuge) | – | vorhanden | 1 | –/– | nein |
| Bounce Card/Fill Light | ja als Fake: Hemi + Sinus-Bounce `index.html:874`, `922` | – | vorhanden, durch Lichtkarte ersetzen | 1 | –/– | (in Lichtkarte) |
| Light Portals | nein | nein | irrelevant (Außenszene; Innenräume sind Shader) | 0 | –/– | nein |
| Clustered Forward/Deferred Lighting | nein | nein für WebGL; nur WebGPU-TSL `TiledLightsNode` (`examples/jsm/tsl/lighting/TiledLightsNode.js:37`, importiert `three/tsl`) | WebGL: selbst bauen (Lichtliste als DataTexture, Zellen-Index im Fragment-Shader), sehr aufwendig; WebGPU-Umstieg wäre ein Renderer-Wechsel | 1 | M/L | nein (Lichtkarte ist billiger) |
| Tiled Lighting | nein | nur WebGPU (`TiledLightsNode.js`) | wie oben | 1 | M/L | nein |
| Many-Light Sampling | nein | nein | selbst bauen als **Textur-Many-Light**: Emissions-Splat in Top-Down-RT, weichgezeichnet | 3 | S/M | jetzt |
| ReSTIR | nein | nein | im Browser/WebGL nicht machbar | 0 | L/L | nein |
| MegaLights-style Stochastic Lighting | nein | nein | im Browser nicht machbar (braucht RT + Denoiser) | 0 | L/L | nein |
| Light Leaking Prevention | n/a (keine GI) | – | erst relevant, wenn Lichtkarte Wände durchdringt: Höhenkarte als Maske (Licht nur auf Seite der Quelle) | 1 | S/S | später (mit Lichtkarte) |
| Physically Based Light Units | nein (Werte frei gestimmt, `index.html:2045ff`) | Kern: `power` in Lumen (`three.module.js:45823`) | für dieses Spiel irrelevant (stilisiert, ACES + Belichtung je Stützpunkt) | 0 | –/– | nein |
| Kelvin Color Temperature | nein (Hex-Farben je Stützpunkt) | nein | irrelevant; Farben sind bereits art-directed | 0 | –/– | nein |
| Time-of-Day Lighting | ja: 9 Stützpunkte, weich überblendet, Wetter darüber (`index.html:2045-2107`) | – | vorhanden | – | – | – |
| **SHADOWS & OCCLUSION** | | | | | | |
| Shadow Maps | ja: 2048², ein Licht, nur Q1 (`index.html:572`, `1112-1113`, `2139`) | Kern | vorhanden. Kosten: `autoUpdate` (Standard) zeichnet jedes Bild alle `cast`-Eimer noch einmal | – | – | jetzt: Shadow-Map nur bei Bedarf neu (Neubau, Uhrzeit, Kamera) oder halbe Rate; Autos werfen Schatten (`index.html:1796`, `2271`), d. h. Abwägung |
| CSM | nein | Addon `CSM` (WebGL, `examples/jsm/csm/CSM.js`), `CSMShadowNode` für WebGPU | für dieses Spiel irrelevant: Spielfeld ±10, eine Karte deckt alles | 0 | –/– | nein |
| Cascade Blending | nein | in CSM-Addon | irrelevant (keine Kaskaden) | 0 | –/– | nein |
| Virtual Shadow Maps | nein | nein | im Browser nicht machbar | 0 | L/L | nein |
| PCF | ja: `PCFSoftShadowMap` (`index.html:572`) | Kern (`three.module.js:16`) | vorhanden | – | – | – |
| PCSS | nein | nein im Kern (nur als Beispiel-Shader-Patch, kein Addon) | selbst bauen per `onBeforeCompile` auf `shadowmap_pars_fragment`; macht Sonne nah weich, fern hart | 1 | M/M | später |
| Contact Shadows | teilweise: unter Simsen im Shader (`CSU`/`band`, `index.html:938-940`), GTAO hilft in Q1 | nein (r170 hat kein ContactShadows-Addon; `ShadowMesh` `examples/jsm/objects/ShadowMesh.js:15` ist planarer Projektionsschatten) | erweitern: Höhenkarten-Kontaktschatten am Boden um Gebäude/Autos, auch Q0 | 2 | S/S | jetzt (mit Top-Down-Höhenkarte) |
| Screen-Space Shadows | nein | nein | selbst bauen (Raymarch im Tiefenpuffer zum Licht); bei Mond-Nacht kaum sichtbar | 1 | M/M | später |
| Distance Field Shadows | nein | nein | Variante machbar: 2.5D-Höhenkarte als „Height-Field-Shadow“ zur Sonne, billig und auch Q0 (die Stadt ist ein Höhenfeld) | 2 | S–M/M | später (Q0-Schatten ohne Shadow-Map) |
| Capsule Shadows | nein | nein | irrelevant (keine Charakter-Rigs; Fußgänger winzig) | 0 | –/– | nein |
| Ray-Traced Shadows | nein | nein | im WebGL nicht machbar (kein Hardware-RT) | 0 | –/– | nein |
| Cloud Shadows | nein | nein | selbst bauen: wandernde Rausch-Textur über `vWp.xz` auf Sonnenlicht, nur tagsüber; eine Textur-Abfrage | 1 | S/S | später |
| Shadow Bias/Slope Bias | ja: `bias=-.0005`, `normalBias=.02` (`index.html:1113`) | Kern | vorhanden. Nah an Fassaden: 2048² über 28 Einheiten ≈ 73 Texel/Feld, beim Zoom bis 6 Einheiten grob; Frustum an Zoom anpassen | 2 | S/S | jetzt (Frustum-Fit, Bias mitskalieren) |
| AO | ja: GTAO Q1 (`index.html:2024-2034`) | Addon `GTAOPass` (`examples/jsm/postprocessing/GTAOPass.js:29`) | vorhanden | – | – | – |
| SSAO | nein (GTAO statt dessen) | Addon `SSAOPass.js:32`, `SAOPass.js:30` | irrelevant, GTAO ist besser | 0 | –/– | nein |
| HBAO+ | nein | nein | irrelevant (GTAO deckt es ab) | 0 | –/– | nein |
| GTAO | ja, halbe Auflösung, 12 Samples, Denoise, nur Q1; wird aufs **Endbild** multipliziert, Leuchtendes ausgespart (`index.html:2025-2031`) | Addon `GTAOPass` | vorhanden; Verbesserung: AO nur auf indirektes Licht wirken lassen (AO-Textur im Material statt Nachbearbeitung), sonst verdunkelt AO auch sonnenbeschienene Flächen | 1 | M/M | später |
| RTAO | nein | nein | im WebGL nicht machbar | 0 | –/– | nein |
| Distance Field AO | nein | nein | selbst bauen als Top-Down-Höhenkarten-AO (gleiche Textur wie Skylight-Occlusion) | 2 | S/M | jetzt (= Skylight-Occlusion) |
| Baked AO | teilweise: Kavitäten in Texturen (`cavity()` `index.html:~604`), Höhen-Abdunklung `921`, Sims-Kontaktschatten | Kern `aoMap` (`three.module.js:13994`, braucht UV) | erweitern: beim Neubau Höhenkarte backen (s. o.); per-Instanz-AO für Dachaufbauten wäre Kür | 2 | S/M | jetzt (Höhenkarte) |
| Specular Occlusion | nein (Spiegelung ungedämpft; GTAO wirkt nur als Bild-Multiplikation) | Kern `computeSpecularOcclusion` nur mit `aoMap` (`three.module.js:13994`) | erweitern: Höhenkarten-AO in `popify` auch auf `radiance` (Env-Spiegelung) anwenden, wichtig für nassen Asphalt in Gassen (`envMapIntensity 1.6`, `index.html:952`) | 2 | S/S | jetzt (mit Höhenkarte) |
| Micro-Shadowing | nein | nein | irrelevant bei Diorama-Abstand (Normalmaps + Kavität reichen) | 0 | –/– | nein |
| Horizon-Based Occlusion | teilweise (GTAO ist horizon-basiert, Q1) | Addon GTAO | vorhanden | – | – | – |

## Antworten auf die Leitfragen

1. **Wie viele Neon- und Fensterlichter, wie beleuchtet?** Startstadt: ~590 Fenster/Eckfenster, 54 Schaufenster, ~1.100 Neon-/Lampen-Instanzen (glow 842, gsph 121, sign 116, blink 16, ads 6), dazu 46 Spiegel-Decals. Sie leuchten **nur emissiv** plus Bloom. Der „Bounce“ in `popify` ist ein ortsunabhängiger Zweifarben-Sinus nach Höhe (`index.html:922`), kein Licht von Quellen. Echte Lichter gibt es nur zwei: Hemi und Sonne/Mond.
2. **Many-Light sinnvoll?** Ja, aber **nicht** als geclusterte Point-Lights. Im WebGLRenderer gibt es kein Clustering. `TiledLightsNode` gibt es nur in WebGPU/TSL. Bei 1.100 Quellen und dem Shader-Aufbau von three (jedes Licht läuft in der Schleife jedes Standard-Fragments mit) ist das auf Q0 nicht machbar. Sinnvoll ist eine **Top-Down-Emissions-Lichtkarte**: Beim Neubau oder bei Änderungen der Leucht-Instanzen alle Leuchtquellen als weiche Farbflecken (Größe nach Helligkeit, Höhe als Abschwächung) in ein 256²-RT über das 20×20-Feld splatten und weichzeichnen. Optional 2–3 Höhenlagen (Boden, Etage 3, Etage 8) für Fassaden. In `popify` wird dann statt des Sinus diese Textur über `vWp.xz` gelesen (1–3 Abfragen). Statisch kostet das ~0 ms je Bild und funktioniert auf Q0. Flackernde Fenster ändern sich nicht in der Karte, das ist akzeptabel. Screen-Space-Lichtkarte: eher nicht. Sie flackert beim Orbit und kennt nichts außerhalb des Bildes. Ergänzend für Q1 2–4 echte PointLights als „Hero“-Quellen nahe dem Kamerafokus.
