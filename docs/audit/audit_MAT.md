# Audit MAT: Reflections · Ray/Path Tracing · Materials & Surfaces · Geometry & Detail

Grundlage: `/home/claude/neoncity/index.html` (2734 Zeilen, nur gelesen), three.js r170 unter `/tmp/neonlibs/three-0.170.0/package/`.
Hinweis: Im Paket gibt es kein `src/`. Der Kern liegt gebündelt in `build/three.module.js`, die Addons in `examples/jsm/`, TSL/WebGPU in `examples/jsm/tsl/` und `build/three.webgpu.js`.
Abkürzungen: `I:` = index.html:Zeile, `TM:` = build/three.module.js:Zeile, `JSM/` = examples/jsm/.

## Kernbefund: Wie die nassen Straßen heute entstehen

1. **Material**: Straßen **und Plätze** nutzen dasselbe `matAsph` (I:952, `metalness .4, envMapIntensity 1.6`, Pfützen-Rauheitskarte `asphR` I:637). Beide Platten liegen auf **einer Höhe**: `B.asph.add(x,D+.006,…,.012)`, Oberkante y = D+0.012 = 0.152 (I:1270 roadCell, I:1296 plazaCell, `D=0.14` I:547).
2. **Nässe**: Bei Regen setzt `WETU` (I:2110) im `popify`-Shader die Rauheit herab (Untergrenze 0.3 außer dort, wo die Karte schon glatter ist, also in den Pfützen) und dunkelt die Farbe ab (I:908–909).
3. **Was sich spiegelt**: Nur die **statische PMREM-Umgebung** `makeEnv()` (I:1104–1110). Das ist eine Box mit 6 farbigen Panels, nicht die Stadt. Gewechselt wird per Tag/Nacht (I:2107). Spiegelungen stimmen also weder in Position noch in Farbe mit den echten Schildern überein.
4. **Fake-Streifen**: `wetRefl()` (I:1265–1267) legt additive Quads mit Verlaufstextur `tex.refl` (I:664, Material `matRefl` I:959) neben Fassaden mit Neonfarbe `PG[n.c]` sowie Lampen-Lichtflecken (I:1264). **Die Streifen hängen nicht an `WETU`**: Es gibt kein Uniform und keine Sichtbarkeitsumschaltung, sie liegen also auch bei Trockenheit und mittags (grep `matRefl`/`B.refl`: nur I:959, 1264, 1267).
5. **Wasser**: `Reflector` (JSM/objects/Reflector.js) als 400×400-Ebene auf y=0, RT auf **halbe Bildschirmauflösung** (I:1171, 2135). Nur in Q1, Q0 nutzt `waterLow` mit envMap (I:1174, 2139). Regen, Schnee und Vorschau werden beim Spiegel-Render ausgeblendet (I:1173). Das Wasser rendert damit in Q1 **schon jetzt die ganze Szene ein zweites Mal**.

## Kernbefund: SSR oder Planarspiegelung?

**Planar gewinnt deutlich, und zwar als geteilte Spiegelung:**
- Alle begehbaren Flächen (Straße und Platz) sind eine einzige waagerechte Ebene auf y=0.152. Das ist der Idealfall für eine Planarspiegelung: exakt, ohne Screen-Space-Lücken, mit Schildern und Türmen, die außerhalb des Bildes liegen (die Kamera blickt schräg von oben, also liegt das Gespiegelte oft über dem Bildrand, genau dort versagt SSR).
- Der vorhandene Reflector kann **auf y=D+0.012 gelegt und auch von `matAsph` gelesen werden** (Projektion von `vWp` mit `textureMatrix · matrixWorld⁻¹`, Reflector.js:108–116). Das kostet **keinen zusätzlichen Szenen-Render**, denn das Wasser auf y=0 liest dann eine 0.15 zu hohe Ebene, was unter Wellenverzerrung (I:1161) nicht auffällt. Im Asphalt-Shader: Normal-Map-Offset auf die UV, Mischung nach `WETU × (1−roughness)² × Fresnel`, Unschärfe über `textureLod`/Mip oder einen kleinen Blur für rauen Asphalt.
- Fallstrick: Während des Reflector-Renders darf `matAsph` sein eigenes RT nicht sampeln (Feedback-Loop). `B.asph.mesh` muss in `onBeforeRender` (I:1173, gleiche Stelle wie Regen) ausgeblendet oder das Uniform auf eine Dummy-Textur gesetzt werden.
- **SSRPass** (JSM/postprocessing/SSRPass.js) rendert selbst Beauty (Z. 350–360), dazu einen Normal-Pass mit **einem** Override-`MeshNormalMaterial` (Z. 232, 365), der die `popify`-Vertexänderungen und Normal-Maps (Pfützen) ignoriert, und bei `selects` noch einen Metalness-Pass. Das sind +2 Szenen-Renders plus Raymarch und 2 Blur-Pässe, ohne MSAA-Ziel, bei Spiegelungen nur aus dem Bildinhalt. Für Handys (Q0) ausgeschlossen, für Q1 teurer und schlechter als planar. `ReflectorForSSRPass` existiert, löst aber nur Boden-Planar im SSR-Kontext. SSR lohnt höchstens später für **nasse Dächer und Glasfassaden** (nicht eben), und das neuere `SSRNode` gibt es nur in TSL/WebGPU (JSM/tsl/display/SSRNode.js).
- Q0: Planar aus, dafür die Fake-Streifen an `WETU` koppeln und aus dem echten Neon-Instanzbestand ableiten (heute zufällig per Hash).

## Tabelle

| Punkt | Im Spiel? | three.js r170 | Weg | Nutzen 0–3 | Kosten | Empfehlung |
|---|---|---|---|---|---|---|
| **Reflections** | | | | | | |
| SSR (Screen Space Reflections) | nein | Addon `JSM/postprocessing/SSRPass.js` + `JSM/shaders/SSRShader.js`; TSL `JSM/tsl/display/SSRNode.js` | Addon nutzen (umbauen nötig) | 1 (Boden besser planar) | L Bildzeit (+2 Szenen-Renders, Raymarch) / M Aufwand | nein (später allenfalls für Dächer/Glas) |
| Hi-Z SSR | nein | nein (SSRShader linearer Marsch, `MAX_STEP` Z.15/166) | selbst bauen | 1 | L/L | nein |
| Reflection Probes | teilweise: 2 globale PMREM-Probes Tag/Nacht (I:1104–1110, 2107) | Kern `PMREMGenerator` (TM:16516), `CubeCamera` (TM:12895) | erweitern: Probe einmal aus echter Stadt (`CubeCamera` + `fromCubemap`) nach `rebuild()` | 2 | S Bildzeit (nur bei Umbau) / S–M | jetzt |
| Reflection Captures (lokal) | nein | Kern CubeCamera | selbst bauen (mehrere Probes, Blend je Fragment) | 1 | M/M | später |
| Box-Projected / Parallax-Corrected Cubemaps | nein | nein im Kern r170 (nur `envMapRotation`, TM:9510); Beispielcode nur per onBeforeCompile | selbst bauen (Box = 20×20-Feld) | 1 (Boden planar besser) | S/M | später, für Glas/Dächer |
| Planar Reflections | ja, nur Wasser (I:1136–1173), Q1 | Addon `JSM/objects/Reflector.js` (vorhanden) | erweitern: Ebene auf Straßenhöhe, RT auch in `matAsph` sampeln | **3** | S Bildzeit (Render existiert schon) / M Aufwand | **jetzt** |
| Ray-Traced Reflections | nein | nein (WebGL2 ohne RT-Hardware) | im Browser nicht machbar (Hardware); Software-BVH s. u. | 0 | – | nein |
| Hybrid Reflections | nein | nein | selbst bauen (planar Boden + SSR Rest + Probe-Fallback) | 1 | L/L | nein |
| Stochastic SSR | nein | nein | selbst bauen | 0 | L/L | nein |
| Glossy Reflections | teilweise: PMREM-Rauheitsstufen (Kern), Wasser scharf + Wellen (I:1161) | Kern PMREM; für Planar keine Mips im Reflector-RT | erweitern: Reflector-RT mit `generateMipmaps` + `textureLod` nach Rauheit oder 1 Blur-Pass | 2 | S/S | jetzt (mit Planar) |
| Fresnel | ja: Kern-GGX/Schlick in Standard; eigener Term Fenster (I:864–866), Wasser (I:1164–1165), Autolack (I:1838) | Kern | vorhanden | 2 | – | vorhanden (in Planar-Mischung wiederverwenden) |
| Specular Highlights | ja: Mond/Sonne + Hemi über MeshStandard/Physical | Kern | vorhanden | 1 | – | vorhanden |
| Specular Anti-Aliasing | ja implizit: Kern-`geometryRoughness` (Ableitung der Geometrienormalen, TM:14084) | Kern | vorhanden; Normal-Map-Varianz (Toksvig) fehlt | 1 | S/S | später (Toksvig für nassen Asphalt bei Flimmern) |
| **Ray Tracing & Path Tracing** | | | | | | |
| Hardware RT | nein | nein | im Browser nicht machbar (WebGL2/WebGPU ohne RT-Extension) | 0 | – | nein |
| Ray Queries | nein | nein | im Browser nicht machbar | 0 | – | nein |
| BVH | nein (Picking via Raster/`pick`) | nicht im Paket; extern `three-mesh-bvh` (npm, nicht geprüft in /tmp/neonlibs) | Fremdbibliothek | 0 (Picking per Raster reicht) | M | nein |
| TLAS/BLAS | nein | nein | im Browser nicht machbar als HW-Struktur; Software-Äquivalent nur via externe BVH | 0 | – | nein |
| RTGI | nein | nein | im Browser nicht machbar (Echtzeit) | 0 | – | nein |
| RT Reflections | nein | nein | im Browser nicht machbar (Echtzeit); Planar deckt Boden ab | 0 | – | nein |
| RT Shadows | nein | nein | im Browser nicht machbar | 0 | – | nein |
| RT Translucency | nein | nein | im Browser nicht machbar | 0 | – | nein |
| RT Caustics | nein | nein | im Browser nicht machbar; Fake-Kaustik am Kai per Textur möglich | 0 | – | nein |
| Path Tracing (Fotomodus) | nein | nicht im Paket; extern `three-gpu-pathtracer` (WebGL2, BVH in Texturen; nicht lokal geprüft) | Fremdbibliothek, Szene flach backen (InstancedMesh → Geometrie, ~770 Tsd. Dreiecke) | 1: Interior-Mapping, `popify`-Shader, Schnee/Nässe und Schilder-Atlas (onBeforeCompile I:875–945) würden **nicht** übernommen, das Bild sähe anders aus als das Spiel | L/L, Handy ungeeignet | nein (allenfalls Experiment) |
| Denoising | nein | TSL `JSM/tsl/display/DenoiseNode.js` (nur WebGPU) | nur WebGPU-TSL | 0 | – | nein |
| SVGF | nein | nein | selbst bauen, ohne RT nutzlos | 0 | – | nein |
| NRD-style Denoising | nein | nein | im Browser nicht machbar sinnvoll | 0 | – | nein |
| Importance Sampling | ja implizit: PMREM-Vorfilterung (Kern) | Kern | vorhanden | 0 | – | vorhanden |
| Blue Noise Sampling | nein (Körnung im FX-Pass weiß, GTAO intern) | nein (keine Blue-Noise-Textur im Paket) | selbst bauen (64² Textur) für Dither/Rauschen | 1 | S/S | später |
| **Materials & Surfaces** | | | | | | |
| PBR | ja: MeshStandard überall, Physical für Kenney-Autos (I:948–962, 1828) | Kern | vorhanden | 3 | – | vorhanden |
| Metallic/Roughness | ja: je Stil (I:948), Rauheitskarten facR/asphR/concR/bitR | Kern | vorhanden | 2 | – | vorhanden |
| Albedo | ja: prozedurale Canvas-Texturen je Stil (I:598–680) | Kern | vorhanden | 2 | – | vorhanden |
| Normal Maps | ja: `hNormal()` aus Höhenkarten (I:586, 598, 636, 672, 678) | Kern | vorhanden | 3 | – | vorhanden |
| Detail Normal Maps | nein (eine Normal-Map je Material, bei Nahzoom 512er-Auflösung) | nein (kein Kern-Slot; per onBeforeCompile) | selbst bauen: 2. kachelnde Mikro-Normal-Map ab Nähe einblenden | 2 (Zoom bis an Fassaden) | S/S | später |
| Roughness Maps | ja (I:948–952, 637, 677) | Kern | vorhanden | 2 | – | vorhanden |
| Height Maps | ja, als Quelle für Normalen; nicht direkt im Shader | Kern (displacement/bump) | vorhanden | 1 | – | vorhanden |
| POM (Parallax Occlusion Mapping) | teilweise: analytische Laibung (Fenster 4 cm, Läden 3 cm, I:776, 870) + Interior Mapping | nein im Kern | erweitern (analytisch ist billiger als POM) | 1 | M/M | nein (analytisch reicht) |
| Displacement | nein, bewusst (README „Plastizität“) | Kern `displacementMap` (nur Vertex) | für dieses Spiel irrelevant (Boxen ohne Unterteilung) | 0 | L Dreiecke | nein |
| Tessellation | nein | WebGL2 ohne Tess-Shader; Addon `JSM/modifiers/TessellateModifier.js` (CPU) | im Browser nicht machbar (GPU) | 0 | – | nein |
| Micro-Displacement | nein | nein | im Browser nicht machbar (sinnvoll) | 0 | – | nein |
| Triplanar | teilweise: Box-/Welt-UV je dominanter Achse ohne Blend (I:913–915) | nein im Kern; TSL hat `triplanarTexture` (nur WebGPU) | vorhanden (harte Achse reicht bei Würfelwelt) | 1 | – | vorhanden |
| Layered Materials | teilweise: Schnee- und Nässe-Schicht im Shader (I:908, 918) | Kern Physical (clearcoat/sheen) | erweitern | 2 | S/S | später |
| Material Blending | teilweise: Snow/Wet-Mix (I:908–919) | – | vorhanden | 1 | – | vorhanden |
| Vertex Color Blending | teilweise: instanceColor je Teil, Kenney-Vertexfarben + Materialklasse `aCls` (I:1828–1840) | Kern | vorhanden | 1 | – | vorhanden |
| Height-Based Blending | nein (Pfützen = Rauheit + Höhenmulde, kein Füllstand) | nein | selbst bauen: Pfützenmaske = `asph`-Höhe < Wasserstand(WETU), wachsende Pfützen | 2 | S/S | jetzt (mit Planar, sehr billig) |
| Clear Coat | ja: Kenney-Autolack (I:1828, 1836) | Kern Physical | vorhanden | 2 | – | vorhanden |
| Anisotropy | nein | Kern Physical `anisotropy` (TM:9447) | Addon/Kern nutzen (gebürstetes Metall Konzern) | 0–1 | S/S | nein |
| Sheen | nein | Kern Physical (TM:9395) | für dieses Spiel irrelevant (Stoff nur Planen) | 0 | – | nein |
| Thin-Film Iridescence | nein | Kern Physical (TM:9430) | Kern nutzen: Ölfilm auf Pfützen (Cyberpunk-Klischee) | 1 | S Bildzeit, Physical-Shader teurer / S | später |
| SSS | nein | nein im Kern (Physical: nur thickness/transmission) | für dieses Spiel irrelevant (keine Haut, Laub winzig) | 0 | – | nein |
| Screen-Space SSS | nein | nein | irrelevant | 0 | – | nein |
| Translucency | teilweise: Vorhänge/Silhouetten im Interior-Shader (I:855–862) | – | vorhanden | 1 | – | vorhanden |
| Two-Sided Foliage Shading | nein: `matLeaf` einseitig, flat (I:960) | nein | selbst bauen (Wrap-Lighting), bei Diorama-Größe kaum sichtbar | 0 | S/S | nein |
| Transmission | nein: Glas als `opacity .3` (I:962) | Kern Physical `transmission` (TM:9522, extra Szenen-Render) | Kern nutzen, aber teuer | 0 | M Bildzeit | nein |
| Multi-Scatter Energy Compensation | ja (Kern, IBL: `computeMultiscattering`, TM:14086) | Kern | vorhanden | 0 | – | vorhanden |
| GGX | ja (Kern-BRDF) | Kern | vorhanden | – | – | vorhanden |
| Detail Textures | teilweise: `gDet`-Ausblendung für Kleinteile (I:914–915), kein Nah-Detail | – | selbst bauen (s. Detail Normal) | 2 | S/S | später |
| Texture Atlases | ja: Schilder-Atlas (I:640–646), Bewohner-Atlas (I:686–769) | Kern | vorhanden | 2 | – | vorhanden |
| Trim Sheets | teilweise: Fassaden-Textur mit Bändern/Brüstungen je Stil (I:598–625) | – | vorhanden | 1 | – | vorhanden |
| Tileable Textures | ja: `rep:true` + Kachel-Blit in `hNormal` (I:581, 586) | Kern | vorhanden | 2 | – | vorhanden |
| Texture Bombing / Anti-Tiling | nein: 256er Asphalt kachelt, die gleichen 9 Pfützen auf jedem Feld (I:633–637) | nein | selbst bauen: Feld-Hash-Rotation/Offset der Asphalt-UV | 2 (Wiederholung bei nassen Straßen auffällig) | S/S | jetzt |
| Stochastic Texturing | nein | nein | selbst bauen (Heitz-Neyret), teurer als Hash-Offset | 1 | S–M/M | nein |
| Decals | teilweise: Schilder, Graffiti-Streifen, Zebra als Instanz-Quads (I:1371, 1277) | Addon `JSM/geometries/DecalGeometry.js` | vorhanden (Instanz-Quads passen besser als DecalGeometry) | 2 | – | vorhanden |
| Deferred Decals | nein | nein (Forward-Renderer) | im WebGL-Forward nicht sinnvoll | 0 | – | nein |
| Mesh Decals | ja: `B.refl`, Zebra, Schilder als Instanz-Ebenen (I:1023, 1264–1267) | Kern | vorhanden | 2 | – | vorhanden |
| Wear & Tear / Edge Wear | teilweise: Lichtkante `aEdg` (I:934–943), Lackschäden in Container-Textur (I:614) | – | erweitern: Kantenmaske auch für Abrieb/Rost an Außenecken | 1 | S/S | später |
| Weathering | teilweise: Regenschlieren, Risse, Rost gebacken (I:608, 614) | – | vorhanden | 1 | – | vorhanden |
| Grime / Dirt Masks | teilweise: in Albedo gebacken, Kontaktschatten unter Simsen (README) | – | erweitern (Welt-Höhen-Gradient Schmutz unten) | 1 | S/S | später |
| Curvature Maps | teilweise: `cavity()` aus Höhe (I:598, 672) | – | vorhanden | 1 | – | vorhanden |
| Wetness / Rain Puddles | teilweise: Rauheit/Farbe per `WETU` (I:908–909), Pfützenmulden (I:635–637); Spiegelung nur Env + Fake-Streifen, Streifen ohne `WETU` | Reflector (Addon) | erweitern: Planar + Pfützenfüllstand + Regentropfen-Ringe (Code aus WaterShader I:1150–1160 wiederverwenden), Streifen an `WETU` koppeln | **3** | S Bildzeit / M Aufwand | **jetzt** |
| Snow Accumulation | ja: `uSnow` auf Oberseiten (I:918–919), langsamer Aufbau (I:2112) | – | vorhanden | 2 | – | vorhanden |
| Moss / Age Layers | nein | nein | selbst bauen (Welt-Noise auf Beton unten/Nordseite) | 1 | S/S | später |
| Procedural Materials | ja: alle Texturen per Canvas, Interior-Shader (I:580–770, 772–870) | – | vorhanden | 3 | – | vorhanden |
| **Geometry & Detail** | | | | | | |
| LOD | teilweise: Shader-LOD im Interior (`det`, Distanz → nur Lichtfarbe, I:868), `gDet`-Mip (I:915); keine Mesh-LODs | Kern `LOD` (TM:32592), nicht für InstancedMesh | für dieses Spiel weitgehend irrelevant (Boxen, ~770 Tsd. Dreiecke, 1 Ansicht) | 1 | – | nein |
| HLOD | nein | nein | irrelevant (20×20-Karte immer ganz im Bild) | 0 | – | nein |
| Nanite-style Virtual Geometry | nein | nein | im Browser nicht machbar (WebGL2) / irrelevant | 0 | – | nein |
| Meshlets | nein | nein | im Browser nicht machbar (keine Mesh-Shader) | 0 | – | nein |
| GPU-Driven Rendering | nein | nur WebGPU (Compute) | nur WebGPU-TSL | 0 | – | nein |
| Indirect Draw | nein | WebGL2 ohne Indirect; Kern `BatchedMesh` nutzt `WEBGL_multi_draw` (TM:15875, 33799) | für dieses Spiel irrelevant (65 Eimer bereits je 1 Draw-Call) | 0 | – | nein |
| Instancing | ja: 65 `InstancedMesh`-Eimer (I:1002–1025), PartSet (I:1787) | Kern | vorhanden | 3 | – | vorhanden |
| Hierarchical Instanced Meshes | nein (Instanzen ohne Cluster, `frustumCulled=false` I:1013) | nein | irrelevant (Karte fast immer ganz sichtbar) | 0 | – | nein |
| Impostors | teilweise: Skyline-Ringe als Textur-Zylinder (I:1131–1135) | – | vorhanden | 1 | – | vorhanden |
| Octahedral Impostors | nein | nein | irrelevant (wenige Objekttypen, nah betrachtet) | 0 | – | nein |
| Billboards | ja: Regen-Linien, Schnee-Points, Lichtkegel (I:1182, 1191, 1795) | Kern | vorhanden | 1 | – | vorhanden |
| Mesh Simplification | nein | Addon `JSM/modifiers/SimplifyModifier.js` | irrelevant (Low-Poly-Boxen, Kenney schon simpel) | 0 | – | nein |
| Bevel/Chamfer | teilweise: Fake-Lichtkante im Shader (I:934–943) statt Geometrie; Eckformen schräg/rund (README „Eckformen“) | Addon `JSM/geometries/RoundedBoxGeometry.js` | vorhanden (Shader-Fase ist die richtige Wahl) | 1 | – | vorhanden |
| Weighted Normals | nein (BoxGeometry harte Kanten) | nein | irrelevant (Shader-Kante übernimmt) | 0 | – | nein |
| Smoothing Groups | teilweise: `flatShading` Dach/Laub (I:955, 960) | Kern | vorhanden | 0 | – | vorhanden |
| Silhouette Detail | teilweise: Dachaufbauten, Kronen, Antennen (README „Gebäude-Details“) | – | vorhanden | 1 | – | vorhanden |
| Kitbashing | ja: Kenney Car/Train Kit (I:1819ff), Dachaufbau-Baukasten | – | vorhanden | 1 | – | vorhanden |
| Modular Assets | ja: Viertel-Prismen, Füllstücke (QGEO/FGEO I:1021) | – | vorhanden | 2 | – | vorhanden |
| Frustum Culling | bewusst aus: `frustumCulled=false` für alle Eimer (I:1013, 1711, 1788) | Kern | erweitern nur bei Nahzoom: Bounding-Sphere je Eimer statt aus; bei Zoom an Fassade spart das Draw-Calls im Reflector-Render | 1 | S/S | später |
| Occlusion Culling | nein | nein (keine Occlusion Queries im Kern) | irrelevant (Draufsicht, wenig Verdeckung) | 0 | – | nein |
| Hi-Z Occlusion | nein | nein | irrelevant / WebGL2 ungeeignet | 0 | – | nein |
| Distance Culling | teilweise: Kamera-far 320 (I:575), Nebel | Kern | irrelevant | 0 | – | nein |
| Streaming | nein | – | irrelevant (eine Datei, prozedural) | 0 | – | nein |
| Virtual Texturing | nein | nein | im Browser schwer machbar / irrelevant (kleine prozedurale Texturen) | 0 | – | nein |
| Runtime Virtual Texturing | nein | nein | irrelevant (könnte Straßenmarkierungen backen, aber Draw-Calls sind kein Engpass) | 0 | – | nein |
| Mipmapping | ja: CanvasTexture mit Mips, `anisotropy=8` (I:581), Mip-Bias für Kleinteile (I:915); Reflector-RT ohne Mips | Kern | erweitern: Mips für Reflector-RT (glossy) | 1 | S/S | jetzt (mit Planar) |
| Texture Streaming | nein | Addon `JSM/loaders/KTX2Loader.js` (Kompression) | irrelevant (Texturen prozedural, klein) | 0 | – | nein |

## Belege für Kosten
- Q-Stufen: `setQuality` (I:2138–2142) schaltet Reflector, GTAO, Schatten und MSAA. Pixel-Ratio Q1 ≤ 1.75, Q0 ≤ 1 (I:2135).
- Reflector-RT = halbe Bildauflösung (I:2135), ohne MSAA (`multisample:0`, I:1171).
- SSRPass: eigener Beauty-Render + `MeshNormalMaterial`-Override + optional Metalness-Render (JSM/postprocessing/SSRPass.js:232, 350–372).
