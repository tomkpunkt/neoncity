# Neon City

Ein ruhiges Aufbauspiel im Browser: Du baust eine Neon-Megastadt auf nassem, spiegelndem Wasser. Es gibt kein Geld, keine Ziele und keinen Druck, nur Bauen, Formen und Zuschauen. Vorbilder sind [Townscaper](https://store.steampowered.com/app/1291340/Townscaper/), [Altstadt](https://store.steampowered.com/app/5123730/Altstadt/) und [Miniopolis](https://store.steampowered.com/app/3814960/miniopolis/).

![Neon City: Startviertel bei Nacht und Regen, mit Tilt-Shift](docs/vorschau.jpg)

![Nahansicht: Fassaden mit Relief, Fenster mit Innenräumen](docs/nah.jpg)

## Spielen

Die Seite besteht aus einer einzigen Datei, `index.html`. Die Bibliotheken kommen vom CDN, darum braucht sie beim Laden Internet.

```sh
python3 -m http.server 8000   # dann http://localhost:8000 öffnen
```

Das Spiel läuft auch als Claude-Artefakt. Über GitHub Pages lässt es sich direkt aus dem Hauptordner ausliefern.

## Steuerung

| | Maus und Tastatur | Touch |
|---|---|---|
| Werkzeug anwenden | Linksklick | Tippen |
| Fläche aufziehen, Push/Pull | Linke Taste gedrückt ziehen | Mit einem Finger ziehen |
| Geklickte Etage abreißen | Rechtsklick | Lange drücken |
| Drehen | Rechte Taste ziehen oder `Q` / `E` halten | Zwei Finger |
| Zoomen | Mausrad oder `+` / `−` halten | Zwei Finger auseinander |
| Schieben | `WASD` oder Pfeiltasten halten (mit `Shift` schneller), mittlere Maustaste | – |

Die Kamera gleitet beim Halten der Tasten weich los und rollt nach dem Loslassen aus.

Bewegst du die Maus gut 3 Sekunden nicht, blendet sich die Oberfläche aus und der Mauszeiger verschwindet. Mausbewegung, Tippen oder eine Taste holen sie zurück; die Kamerasteuerung mit der Tastatur zählt nicht dazu, so kannst du ohne Leisten durch die Stadt fahren. Ruht die Maus über einer Leiste oder ist das Menü offen, bleibt alles sichtbar. Tippst du auf eine ausgeblendete Leiste, erscheint sie nur und es wird nichts darunter gebaut.

## Tageszeit und Wetter

- **Zeitregler** oben in der Mitte: links der Mond für Mitternacht, die Sonne markiert Mittag, rechts steht die Uhrzeit. Ziehen stellt die Tageszeit in 5-Minuten-Schritten; Himmel, Licht, Nebel, Wasser und Fenster folgen sofort. Morgens und abends steht die Sonne tief und wirft lange Schatten, nachts übernimmt der Mond. Tagsüber brennt nur noch in wenigen Wohnungen Licht, die Scheiben spiegeln den Himmel stärker und das Neon leuchtet schwächer. Die Zeit bleibt stehen, wo du sie hinstellst.
- **Wetter** (Wolken-Knopf oben rechts): ein Menü zum Ankreuzen, mehrere Wetter gleichzeitig sind möglich. Jedes blendet in gut 2 Sekunden ein oder aus.
  - **Regen**: Regenfäden, Ringe auf dem Wasser, Schirme bei den Fußgängern, Rauschen.
  - **Gewitter**: dunkler Himmel, Blitze in unregelmäßigen Abständen, oft doppelt, mit sichtbarem Blitz am Horizont und verzögertem Donner.
  - **Schnee**: treibende Flocken; Dächer, Straßen und Parks werden in etwa 30 Sekunden weiß und tauen danach langsam wieder.
  - **Nebel**: dichter, heller Dunst, Neon bekommt Lichthöfe.
  - **Smog**: gelbgrüner Dunst; zusammen mit Regen wird daraus Säureregen.
  - **Polarlicht**: wehende grüne und violette Bänder am Nachthimmel, tagsüber unsichtbar.
- Die Zahl am Wolken-Knopf zeigt, wie viele Wetter an sind, sobald es mehr als eines ist.

Abgelehnte Aktionen zeigt der Vorschau-Geist schon beim Zielen rot mit dem Grund an, etwa außerhalb des Baugebiets. Rückgängig nennt die Zahl der geänderten Felder. Aufträge zählen je Feld nur einmal: Abreißen und Neubauen bringt keinen zusätzlichen Fortschritt.

Weitere Tasten: `1`–`8` Werkzeuge, `Strg+Z` / `Strg+Y` Rückgängig und Wiederholen, `T` Tilt-Shift, `N` nächste Tageszeit (Morgen, Mittag, Abend, Nacht), `R` Regen, `M` Ton, `Leertaste` Rundflug, `P` Fotomodus, `Esc` abbrechen.

## Werkzeuge

- **Bauen**: Ein Klick aufs Wasser oder aufs Dach setzt einen Block, ein Klick auf eine Unterseite setzt ihn darunter. Klickst du an eine Wand, landet der Block im Nachbarfeld auf genau dieser Höhe; steht dort nichts darunter, ragt er frei aus (**Überhang**). Mit Ziehen entsteht ein Rechteck auf der Höhe, an der du ansetzt, zum Beispiel ein 4×4-Block auf dem Wasser oder eine Platte, die von einer Fassade aus über die Straße ragt.
- **Formen** (Push/Pull wie in Miniopolis): Du greifst ein Dach, eine Unterseite oder eine Fassade und ziehst. Dächer gehen hoch oder runter, Unterseiten wachsen nach unten oder werden hochgeschoben, Fassaden schiebst du Felder weit raus oder rein. Die betroffene Fläche leuchtet beim Zeigen auf und wandert beim Ziehen mit. Im Dock wählst du, was du greifst:

  | Auswahl | an der Fassade | auf Dach oder Unterseite |
  |---|---|---|
  | **Fläche** | die ganze Fassade dieses Gebäudes | die zusammenhängende Dachfläche gleicher Höhe |
  | **Etage** | nur diese eine Etage über die ganze Fassade, raus gezogen ergibt das eine auskragende Platte | alle Dachfelder des Gebäudes auf dieser Höhe |
  | **Reihe** | ein senkrechter Streifen von einem Feld Breite | eine Reihe von Feldern, waagerecht im Bild |
  | **Block** | ein einzelnes Feld auf dieser Etage | ein einzelnes Feld |
- **Kanten**: Außenecken werden **eckig**, **schräg**, **rund** (nach außen gewölbt) oder **hohl** (nach innen gezogen). **Innenecken** von L- oder U-förmigen Gebäuden werden schräg oder rund ausgefüllt. Ein Klick auf die Dachmitte ändert das ganze Gebäude, Ziehen eine ganze Fläche.
- **Straße**: Wahlweise Straße oder Platz. Zwei Straßenfelder nebeneinander werden eine **breite Straße** mit doppelter Mittellinie, gestrichelten Fahrstreifen und Zebrastreifen an Kreuzungen. Auf einem Gebäude wird das Erdgeschoss zum Durchgang mit Neon-Bogen. Auf einem Dach entsteht eine **Magnetbahn**: Ein Klick legt ein Stück Fahrweg, Ziehen legt ihn über mehrere gleich hohe Dächer. Die Bahn fährt immer auf einer Ebene, ohne Schrägen: Dächer gleicher Höhe verbinden sich zu einer Strecke, auch über Lücken von bis zu drei Feldern in gerader Linie, etwa über eine Straße oder ein niedrigeres Haus. Dort entsteht eine Brücke mit dunklem Träger; ab vier Feldern Spannweite stehen Stelzen auf dem Boden oder dem Dach darunter. Ein Hindernis in Fahrhöhe verhindert die Brücke. Ecken werden zu Viertelkreis-Kurven, Abzweige zu T-Weichen und Kreuzungen zu Sternweichen mit Kurven in alle Richtungen; die Züge fahren die Bögen nach. Fahrweg und Leuchtstreifen haben überall dieselbe Farbe, unabhängig vom Gebäude. An den Enden stehen Haltestellen mit Bahnsteig und Glasdach. Auf jeder Strecke ab zwei Feldern pendelt ein Zug, bremst an den Haltestellen und wartet kurz; auf einem Ring fährt er im Kreis.
- **Park**: Leuchtbäume und Glühwürmchen. Auf einem Dach entsteht ein **Dachgarten** (Klick oder über mehrere gleich hohe Dächer ziehen, nochmal klicken entfernt ihn). Die Ausstattung hängt vom Stil und der Höhe ab:
  - Konzern: Rasen mit Glasgeländer und Leuchtweg, Zypressen und Bank; ab 8 Etagen Pool mit Palme,
  - Megablock: Hochbeete mit Gemüse und Regentonne; mittelhoch eine Pergola mit Laterne, ab 8 Etagen ein Gewächshaus mit Pflanzenlicht,
  - Container: Kisten als Pflanzkübel, Baum im Fass, Lichterkette; ganz oben eine Satellitenschüssel,
  - Pagode: Zen-Garten mit geharktem Kies, Steinen und Steinlaterne; niedrig Bambus, mittelhoch Ahorn und Torii, ab 8 Etagen Kirschbaum.
- **Neon**: Ein Klick auf eine Fassade setzt ein kleines Leuchtschild, ein Klick aufs Dach schaltet die Werbetafel an oder aus. Ziehen an der Fassade spannt ein Rechteck über Etagen und Nachbarfelder auf:
  - über zwei Etagen ein **Doppelschild** in doppelter Höhe,
  - ab drei Feldern (z. B. 3 × 1, 1 × 3, 2 × 2 bis 6 × 6) oder zwei Felder nebeneinander eine **Leinwand** mit wechselnder Werbung; hohe Leinwände zeigen Hochformat-Motive, breite Querformat,
  - auf dem Dach über zwei gleich hohe Felder eine **doppelte Werbetafel**, beidseitig bespielt.
  Ein Klick auf ein vorhandenes Schild, eine Leinwand oder Tafel entfernt sie. Was darunter lag, wird beim Ziehen ersetzt; passt das Rechteck nicht (fehlende Etage, verdeckte Wand), steht „Kein Platz“ am Zeiger. Beim Zielen leuchtet genau die Fläche unter dem Zeiger mit einer hellen Kontur auf, und neben dem Zeiger steht, was ein Klick tut: „Wandschild“, „Werbetafel aufs Dach“ oder „… entfernen“, wenn dort schon etwas hängt. Die scharfe Zone des Tilt-Shift wandert dabei auf die anvisierte Fläche.
- **Gestalten**: Färbt das ganze Gebäude um oder wechselt den Stil, je nach Auswahl im Dock.
- **Abriss**: Ein Klick nimmt genau die geklickte Etage weg, auch aus der Mitte eines Turms; so entstehen Löcher und Überhänge. Mit Ziehen wird alles im Rechteck ab dieser Höhe abgeschnitten.

Farben und Stile (Konzern, Megablock, Container, Pagode) wählst du im Dock. Bei „Zufall“ übernehmen Anbauten den Stil des Gebäudes, an das du baust.

## Was sich von selbst ergibt

Nachbarn gleicher Farbe und gleichen Stils verschmelzen zu einem Gebäude. Je nach Lage entstehen dann:
- Läden mit Markise an Straßen, Plätzen und Parks,
- Leuchtschilder, große Hochformat-Werbung an hohen Fassaden, Klimageräte, Balkone, Vordächer mit Lampions,
- auf den Dächern Wassertanks, Antennen mit Blinklicht, Helipads und Werbetafeln,
- Licht unter Überhängen und **Stützen** je nach Länge des Überhangs:
  - ein Feld weit: schlanke L-Verbinder an den beiden Ecken der tragenden Wand, damit die Fenster frei bleiben,
  - länger: alle zwei Felder eine Stütze, vom äußeren Ende gezählt (2 Felder → unter Feld 2, 3 → 3, 4 → 2 und 4, 5 → 3 und 5, 6 → 2, 4 und 6 …),
  - über einer Straße statt der Stütze ein Portal mit Pfosten am Straßenrand; bei breiten Straßen über beide Spuren,
  - ganz frei schwebende Teile stehen auf Stützen bis zum Boden oder ins Wasser,
  - jeder Stil hat eigene Stützen: Konzern schlanke Stahlsäulen mit Leuchtringen und leuchtender Strebe, Megablock Betonpfeiler mit Kapitell und Betonkonsolen, Container rostige Stahlpfeiler mit Flanschplatten und orangem Warnband, Pagode rote Säulen und Torii-Portale mit Konsolen und Lampions,
- Simse zwischen den Etagen und Fensterbänke aus Beton,
- Glas-Skywalks zwischen Türmen und Lampionketten zwischen Containern,
- Suchscheinwerfer auf den höchsten Türmen.

Das Startviertel hat zweispurige Hauptachsen mit Brückenhäusern darüber, Nebenstraßen mit Durchgängen, einen Platz mit Hologramm und Gebäude, die übers Wasser auskragen. Autos fahren auf den Straßen (Rechtsverkehr), fliegende Autos suchen sich ihre Höhe über den Dächern, Fußgänger gehen auf Straßen und Plätzen.

## Technik

- **three.js 0.170.0** als ES-Modul über eine Importmap von jsDelivr, dazu OrbitControls, `Reflector` für das Wasser (Wellen- und Regenverzerrung, Nebel im Shader; Regen und Vorschau werden nicht gespiegelt), `EffectComposer` mit `UnrealBloomPass`, `OutputPass`, zwei Tilt-Shift-Pässen und einem eigenen Pass für Farbsaum, Sättigung, Vignette, Körnung, Scanlines und Glitch.
- **Tilt-Shift**: Ein 9-Tap-Weichzeichner, getrennt nach waagerecht und senkrecht. Er beginnt erst außerhalb eines scharfen Bandes, und dieses Band folgt dem Blickpunkt der Kamera. Dazu kommt etwas mehr Sättigung für den Miniatur-Look.
- **GSAP 3.12.5** für den Kameraflug beim Start und den Sprung zur nächsten Tageszeit (`lagSmoothing(0)`, damit langsame Geräte nicht hängen bleiben).
- **Tone.js 14.8.49** für Synth-Pad, Bass und Regenrauschen. Jede Etage spielt beim Bauen einen höheren Ton der Pentatonik.
- **Stadtmodell**: Jedes Feld hat eine Bodenart `g` und eine Etagen-Maske `m`, in der Bit `k` für Etage `k` steht. Damit sind Überhänge, Löcher, Durchgänge und Brücken dasselbe: Etagen, unter denen nichts liegt.
- **Rendering**: Jede Bauteilart ist ein `InstancedMesh`-„Eimer“ mit einem Draw-Call, insgesamt 65 Eimer. Leere Eimer werden nicht gezeichnet. Nach jeder Änderung wird die ganze Stadt aus dem Raster neu aufgebaut, das sind höchstens 20 × 20 × 18 Felder. Ein in `onBeforeCompile` eingesetzter Vertex-Shader lässt geänderte Etagen federnd aufploppen: Drehpunkt und Zeitpunkt je Instanz, und nur ab der geänderten Etage. Fassaden bekommen Welt-UVs, damit Texturen über verschmolzene Gebäude und runde Ecken durchlaufen. Ein Streulicht-Term färbt Wände in Bodennähe mit Neon ein.
- **Fassaden**: Jeder Stil hat eine eigene 512er-Textur mit passender Höhen- und Rauheitskarte: Konzern Metallpaneele mit Deckenbändern, Megablock Beton mit Fugen, Rissen und Regenschlieren unter den Fenstern, Container Wellblech mit Rost und Schablonenschrift, Pagode Holzbretter mit lackierten Balken. Höhen- und Rauheitskarte laufen über dieselben Welt-UVs wie die Farbe. Die Gebäudefarben sind entsättigt, die Nachtbeleuchtung von oben ist gedämpft, damit Dächer dunkelgrau statt lila wirken.
- **Innenraum-Shader** (Interior Mapping): Hinter jeder Scheibe liegt ein gedachter Raum, größer als das Fenster. Der Blickstrahl trifft Rückwand, Seitenwand, Boden oder Decke; daraus entstehen Schrank, Bild, Fernseher, Teppich und Deckenlampe, in Läden Regale mit Waren. Kanten sind weich gezeichnet, der Raum verschwimmt nach hinten im Dunst, und mit der Entfernung bleiben nur Lichtfarbe und Helligkeit übrig. Manche Fenster haben Vorhänge oder Jalousien.
  - **Silhouetten**: In vielen hellen Räumen steht oder sitzt jemand. Wer steht, bleibt eine Weile, geht weiter und verlässt manchmal den sichtbaren Teil des Raums. Die Figur wirft einen weichen Schatten auf die Rückwand, hinter Vorhängen sieht man nur den Schatten.
  - **Licht an und aus**: Jedes Fenster schaltet in seinem eigenen Takt (8 bis 30 Sekunden) an oder aus, beim Einschalten flackert die Röhre kurz. Ab und zu geht auch in einem dunklen Fenster Licht an. Fernseher tauchen den Raum in wechselndes blaues Licht.
  - **Spiegelung** (`/*FENSTER-SPIEGELUNG*/`, `probeFace`): Die Scheiben spiegeln die Stadt zu 22–30 % (frontal), unter flachem Blick bis 85 %. Grundlage ist eine Cubemap-Probe aus einem freien Feld nahe der Mitte in 3 Einheiten Höhe (Q0 64², Q1 128², Q2 256², Half-Float mit Mips). Die Fenster lesen sie box-projiziert auf das Spielfeld, damit die Spiegelung zur Lage des Fensters passt, nah scharf, fern weich; jede Scheibe ist minimal verkantet, sodass Nachbarfenster verschiedene Stellen zeigen. Erleuchtete Räume scheinen durch. Aufgenommen wird ohne Transparentes (Regen, Dampf, Lichtkegel, Schleier: aus der Nähe nur ein grauer Vorhang) und ohne die Planar-Spiegelung des Asphalts. Neu aufgenommen wird nach jedem Neubau und bei Wechsel von Tageslicht, Nässe, Schnee oder Stufe, gedrosselt auf alle 1,5 s (Q0: 4 s) und verteilt auf sechs Bilder, eine Würfelseite je Bild.
  - Der Zufallswert je Fenster kommt als `flat`-Varying aus der Position der Instanz, damit er über die Fläche nicht rauscht.
- **Eckformen**: Ein Stockwerk mit geformter Ecke besteht aus vier Viertel-Prismen (eckig, schräg, rund, hohl), die je nach Ecke gedreht und skaliert werden. Innenecken bekommen ein Füllstück im leeren Diagonalfeld (Dreieck oder Viertelkreis-Hohlkehle). Die Fenster der angrenzenden Wände werden passend gekürzt.
- **Straßen**: Jedes Straßenfeld wird eingeordnet als gerade (x oder z), Kreuzung oder Ende/Kurve. Dafür zählen nur Straßenfelder, Plätze daneben ändern die Einordnung nicht. Zwei gerade Felder gleicher Richtung nebeneinander ergeben eine breite Straße. Liegt in Fahrtrichtung eine Kreuzung oder ein Platz, kommt ein Zebrastreifen dazu.
- **Tageszeit**: Neun Stützpunkte über 24 Stunden (Nacht, späte Nacht, Morgendämmerung, Sonnenaufgang, Vormittag, Nachmittag, Abendsonne, Dämmerung, Nacht) halten Himmelsfarben, Nebel, Halbkugel- und Richtungslicht, Bloom, Neon-Streulicht, Wasserfarbe, Sterne, Tageslichtanteil, Umgebungslicht und Belichtung. Dazwischen wird weich überblendet. Das Richtungslicht wandert als Sonne von Osten nach Westen und nachts als Mond; für Tag und Nacht gibt es je eine eigene Umgebungskarte. Der Himmel zeichnet eine Sonnenscheibe mit Hof.
- **Wetter**: Jedes Wetter hat einen Wert von 0 bis 1, der weich nachläuft. Nach der Tageszeit verändert jedes aktive Wetter die Werte (Nebeldichte, Farben, Licht), deshalb lassen sie sich frei kombinieren. Schnee liegt über einen eigenen Wert in allen Standard-Materialien auf Flächen, die nach oben zeigen. Polarlicht und Blitzschein sitzen im Himmels-Shader.
- **Höhennebel** (`applyHFog`, Fog-Chunks): Zum bisherigen Exp²-Nebel kommt ein Bodennebel, dessen Dichte mit der Höhe exponentiell abnimmt (Skalenhöhe etwa 1 Feld, bei Regen, Nebel und Smog höher). Er wird längs des Sichtstrahls von der Kamera zum Pixel geschlossen integriert und ist global in `ShaderChunk.fog_*` eingebaut, sodass jedes Material mit `fog:true` ihn ohne eigenen Patch bekommt. Wasser, Himmel, Skyline-Ringe, Regen, Schnee, Dampf, Glühwürmchen, Funken und Suchscheinwerfer rechnen ihn in ihren eigenen Shadern mit. Die Dichte ist symmetrisch zur Wasserlinie, deshalb sieht die Spiegelkamera des Wassers denselben Weg wie das echte Auge. Nachts, bei Nebel, Smog, Regen und Schnee ist er dicht, mittags fast weg. Bei Nebel und Smog wandert ein Teil der Distanzdichte in den Bodennebel, dann versinken Gassen und Wasser, während die Turmspitzen herausragen. Seine Farbe ist die Nebelfarbe, nachts leicht mit der Neon-Mischfarbe der Stadt getönt und dann satter und dunkler gezogen, damit kein Grauschleier entsteht. Leuchtendes sticht durch: Die optische Dicke des Bodennebels sinkt mit der Helligkeit des Fragments vor dem Tone Mapping (`FOGP`), Neonschilder und der Heliport-Ring behalten so im Nebel ihren Punch und ihr Bloom. Er kostet auf allen Stufen praktisch nichts (ein Varying und zwei `exp` je Pixel), auch auf Schonend.
- **Stützen**: Eine Breitensuche je Etage geht von den getragenen Feldern aus, also Feldern mit einer Etage darunter. Sie misst für jede Überhang-Unterseite den Abstand `t` und die Länge `n` der Reihe nach außen. Bei `n = 1` entstehen L-Verbinder an den Wandecken, sonst eine Stütze, wenn `t ≥ 2` und `n − t` gerade ist.
- **Gebäude-Details**: Zusammenhängende Felder gleichen Stils und gleicher Farbe bilden ein Gebäude (`bHash`). Je Gebäude gibt es ein eigenes Fenstermaß, Technikgeschosse alle 4–6 Etagen und ein Dachgeschoss. Konzerngebäude bekommen entweder Lisenen oder Leuchtbrüstungen. Am Boden steht ein Sockel. Über einem niedrigeren fremden Nachbarn ist die Wand 1–3 Etagen lang als Brandwand geschlossen, mit Fallrohr, Ankern und teils Graffiti. Container wechseln je Etage die Farbe und haben Türen mit Verriegelungsstangen. Dachaufbauten (Tank, Treppenhaus, Klimageräte, Solar, Plane, Lüftung, Antenne, Kran) bekommen je ein eigenes Dachviertel und stehen nie über einer Eckform. Schildplätze werden vorab berechnet (`prepSigns`), damit Vordächer und Balkone dort eine Lücke lassen. Gleiche Motive in der Nachbarschaft weichen einander aus.
- **Spezialgebäude**: Konzerntürme ab 7 Etagen tragen eine zurückgesetzte Krone mit Warnlicht. Pagoden ab 4 Etagen bekommen auskragende Zwischendächer und ein gestuftes Dach. Hohe Containerstapel tragen einen Kran. Gleich hohe 2×2-Dächer ab 5 Etagen werden Landeplätze, höchstens einer je Gebäude und nicht neben viel höheren Türmen. Verbindungsröhren enden an beiden Gebäuden in einer Tür statt in Fenstern. Der Generator baut halbe Konzern- und Megablock-Regionen einheitlich hoch, damit diese Gebäude auch in neuen Städten entstehen. `tests/metriken.py` misst Bauzeit, Instanzen, Draw-Calls, Dreiecke und Bildzeit (Median aus 20 Bildern) und speichert feste Ansichten.
- **Plastizität**: Fassaden, Beton und Bitumen haben prozedurale Höhenkarten, aus denen `hNormal()` Normal-Maps macht: Pfosten mit Fase, versetzte Paneele, Wellblech im Trapezprofil, Pagodenbretter, Schalungsfugen und Dachbahnen. Diese Materialien liegen in Welt-UV. Die Tangentenbasis wird je Achse normiert, damit senkrechte Reliefs nicht schwächer wirken als waagerechte. Kleinteile blenden das Fugenraster aus (`gDet`). Echtes Displacement gibt es bewusst nicht, weil es unterteilte Boxen und ein Vielfaches an Dreiecken bräuchte. Die Tiefe entsteht im Shader:
  - Echte Außenecken tragen eine Kantenmaske je Instanz (`aEdg`) und bekommen eine 3 cm breite Lichtkante.
  - Fenster sitzen virtuell 4 cm in der Wand, Läden 3 cm; je nach Blick sieht man Laibung, Sturz und Bank.
  - Pagoden- und Vordächer zeigen Ziegelrinnen und Reihen.
  - Unter Simsen liegt ein Kontaktschatten, auf der Handy-Stufe voll, auf „Hoch“ halb, weil dort GTAO mitwirkt.
  - Dachgeräte stehen auf einem dunklen Standfleck.
  - Bei Regen werden Oberseiten glatter und dunkler, Pfützen sind Mulden im Asphalt.
- **Nasse Straßen** (`/*AAA-MAT*/`, `matUpd`): Der Wasser-`Reflector` spiegelt für die Ebene von Straßen und Plätzen (y = 0,152) statt für y = 0. Der Asphalt liest dasselbe Render-Target (kein zusätzlicher Szenen-Render; das Wasser darunter liest es mit kaum sichtbarem Versatz). Während des Spiegel-Renders sind Asphalt und Fake-Streifen ausgeblendet, Passes mit `overrideMaterial` (GTAO-Normalen) lösen keinen Spiegel-Render aus. Pfützen entstehen in den Mulden der Asphaltkarte unter einem Wasserstand, der bei Regen in etwa 25 s steigt und in etwa 45 s wieder fällt. In Pfützen ist die Spiegelung klar (Fresnel, Regenringe wie im Wasser), daneben nass und unscharf: Das Render-Target hat Mipmaps, die Mip-Stufe folgt der Rauheit. Trocken spiegelt nichts. Die Spiegelhelligkeit läuft durch ein weiches Knie: Neon und Scheinwerfer spiegeln kräftig, der matte Nebelhimmel kaum, sonst würden Pfützen zu grauen Flecken. Stufen: Schonend ohne echte Spiegelung (Env und Fake-Streifen, die nur bei Nässe leuchten), Hoch mit halber, Ultra mit voller Auflösung; auf Hoch und Ultra sind die Streifen schwächer.
- **Fahrzeuge**: Kleinwagen, Taxi, Lieferwagen, Pickup, Geländewagen, Sportwagen und Polizei stammen aus dem Kenney Car Kit. `tools/kenney_import.py` liest die GLB-Dateien, dreht sie ins Spielsystem und speichert sie kompakt in `index.html`: Positionen als int16, Normalen als int8, je Ecke eine Materialklasse aus der Kenney-Palette. Diese Klassen sind Lack, Glas, Scheinwerfer, Rücklicht, Blaulicht, Chrom und Taxischild. Der Lack bekommt die Farbe je Auto, dazu Klarlack mit Spiegelung der Neon-Umgebung und Neon-Glanz an flachen Blickwinkeln. Glas ist getönt und hat einen Reflexstreifen. Die Lichter leuchten aus der Karosse, das Blaulicht wechselt rot und blau. Die Räder sind eigene Instanzen und rollen mit. `tools/modelcard.py` erzeugt daraus das Datenblatt `docs/autos_modelcard.jpg`.
- **Magnetbahn-Zug**: Hochgeschwindigkeitszug aus dem Kenney Train Kit: Triebkopf, Mittelwagen und ein gedrehter Triebkopf am Heck, dessen Scheinwerfer als Rücklicht rot leuchten. Auf kurzen Strecken fahren nur die beiden Köpfe. Die Drehgestelle fehlen, weil der Zug knapp über dem Fahrweg schwebt. Die Seitenfenster sind von innen erleuchtet, die Frontscheibe spiegelt das Neon. `tools/kenney_train.py` liest die GLB-Dateien und schreibt sie im selben Format wie die Autos in `index.html`.
- **Qualitätsstufen und Bildzeit** (`setQuality`, `frameBudget`, `precompile`): Drei Stufen „Schonend“ (Q0), „Hoch“ (Q1) und „Ultra“ (Q2), im Menü zyklisch umschaltbar. Ultra hat alles von Hoch und erlaubt bis zu 2-fache Pixeldichte (Hoch 1,75, Schonend 1). Spätere Effekte hängen sich über `onQuality(fn)` ein und lesen die Stufe im Shader über die Uniform `UQ`. Eine laufende Regelung glättet die Bildzeit: Liegt sie länger als 2 s unter etwa 40 fps, sinkt zuerst die Pixeldichte in 0,25-Schritten bis 0,75. Erst danach geht es eine Stufe tiefer, aber nur, wenn die Stufe nicht selbst gewählt wurde. Bei über etwa 54 fps steigt die Pixeldichte langsam wieder. Damit nichts pendelt, verdoppelt sich die Wartezeit fürs Hochschalten, wenn ein Hochschalten gleich wieder zurückgenommen werden musste. Im Fotomodus wird nicht heruntergeregelt; für Tests schaltet `NEON.autoRes=false` die Regelung ab. Vor dem Ausblenden des Ladebildschirms baut `renderer.compileAsync` alle Shader vor. `setQuality` kompiliert Materialien nur noch beim Wechsel zwischen Schonend und Hoch/Ultra neu, weil nur dort Schatten an- oder ausgehen; währenddessen bleibt das letzte Bild höchstens 1,5 s stehen, statt zu ruckeln.
- **Neon-Lichtkarte** (`lichtBake`, `lichtPatch`): Rund 1.700 Leuchtquellen (Schilder, Leuchtbänder, Laternen, Schaufenster, Fenster, Werbetafeln, Blinker) beleuchten die Stadt über eine Welt-Textur statt über echte Lichter. Nach jedem Neubau werden sie von oben als farbige Kleckse in eine 128²-Karte über das Spielfeld samt Rand gesplattet. Flächen an Fassaden rücken dabei vor die Fassade, Blinker zählen gemittelt. Zwei Kastenfilter-Unschärfen (eng etwa 0,8 Felder, weit etwa 2 Felder) machen daraus weiches Licht; der Alpha-Kanal hält die mittlere Höhe der Quellen. Das kostet nur beim Neubau einige Millisekunden auf der CPU (zusammen mit der Höhenkarte gemessen 25–40 ms in Chrome headless auf einem stark ausgelasteten 2-Kern-Testrechner). Im Bild liest `popify` die Karte mit einer Texturabfrage über die Weltposition, auf allen Stufen. Wände lesen 0,35 vor sich und nehmen so das Licht ihrer Straßenseite an. Oberhalb der Quellen klingt das Licht ab, darunter kaum; Unterseiten bekommen Licht von unten. So färbt ein pinkes Schild Boden und Wände daneben pink. Die Stärke hängt am Neon-Streulicht des Tageszeit-Stützpunkts: nachts voll, tags schwach. Der ortsunabhängige Zweifarben-Sinus bleibt nur noch abgeschwächt als Grundton. Damit Mischlicht nicht grau wird, hebt der Shader die Sättigung farbtonerhaltend an (Nebenkanäle relativ zum stärksten Kanal hoch 5), und weiße oder warm-neutrale Quellen zählen schwächer: Werbetafeln (Instanzfarbe weiß, ihre Farbe steckt in der Textur), Fenster, Läden und Laternen.
- **Höhenkarte** (`lichtHeights`): Im selben Durchgang entsteht eine 256²-Karte der Max-Höhe je Texel. Sie wird nicht mit einer Orthokamera gerendert und zurückgelesen, sondern direkt aus den Instanzdaten der schattenwerfenden Eimer gerastert (Welt-AABB je Instanz, Antennen und Seile ausgenommen). Das vermeidet den GPU-Stall beim Zurücklesen. Dazu kommen drei gestaffelt weichgezeichnete Fassungen (etwa 0,2, 0,5 und 1,1 Felder). `popify` dämpft damit nach `aomap_fragment` das indirekte Licht (Halbkugel und Umgebung): Wo die Umgebung höher ist als der Punkt, also in Gassen und am Fuß von Fassaden, wird es dunkler. Wände messen dafür 0,55 vor sich, also die Gasse und das Gegenüber. Auf Böden und Dächern liegt ein Kontaktschatten um höhere Nachbarn. Die Spiegelung der Umgebung wird stärker gedämpft (Specular Occlusion), damit nasser Asphalt in engen Gassen nicht den offenen Himmel spiegelt. Gebäudekörper, die bis zum Boden reichen, sind außerdem eine Sperrmaske für die Unschärfe der Lichtkarte: Licht fließt nicht durch Wände, und Straßenlicht landet nicht auf Dächern. Auf „Schonend“ wirkt die Verdeckung voll und ersetzt dort teilweise GTAO. Ab „Hoch“ ist sie schwächer (Himmel 0,9, Kontakt 0,55), damit es mit GTAO nicht doppelt dunkelt. Neu gebacken wird kurz nach dem Neubau und gebündelt, beim Ziehen höchstens alle 150 ms.
- **Kantenglättung** (`aaQuality`, `aaThin`): Geglättet wird nach dem `OutputPass`, also nach Tone Mapping, und vor Tilt-Shift und Filmlook. Hoch und Ultra nutzen SMAA. Schonend bleibt ohne Nachglättung: FXAA war dort gemessen unruhiger (mehr Flimmern beim Drehen) und kostete 13 % Bildzeit; es lässt sich über `AA.fxaaQ0` wieder einschalten. Dazu rendert der `RenderPass` in Hoch mit 4×, in Ultra mit 8× MSAA in ein eigenes Ziel. SMAA allein glättet keine Teile unter einem Pixel. Die Ping-Pong-Ziele des Composers laufen ohne MSAA. Dünne Leucht-Instanzen (Material `matGlow`: Leisten, Röhren, Laternen) weitet der Vertex-Shader quer zur Linie auf mindestens 1 Pixel Bildbreite auf (höchstens 6×). Ihre Helligkeit sinkt im selben Verhältnis, damit sie beim Drehen nicht mehr in Striche zerfallen.
- **Bau-Juice** (`feelStagger`, `feelArm`, `feelResolve`, `feelPatch`): Die Felder einer Aktion poppen als Welle vom Startfeld aus (25 ms je Feld, höchstens 0,3 s), die Etagen wachsen im Pop-Shader von unten nach oben (45 ms je Etage, höchstens 0,5 s). Neue Etagen blitzen kurz in der Werkzeugfarbe auf, am Fuß läuft ein flacher additiver Schockring nach außen. Beim Abriss bleiben die entfernten Teile 0,35 s als Geister stehen, heben sich kurz und sacken dann zusammen; dazu eine kurze Staubwolke nach Art des Dampf-Shaders und 6/10/12 Trümmerkisten (Schonend/Hoch/Ultra) mit ballistischer Bahn und einem Aufsprung. Die Geister sind Kopien der alten Instanzen: Ein Haken in `Bucket.reset` nimmt sie vor dem Neubau mit, nur für Felder, die Etagen verlieren, und nur, wenn eine Spieleraktion (`apply`, Ziehen, Rückgängig/Wiederholen) vorher `feelArm()` aufgerufen hat. Laden und Generieren bleiben deshalb ruhig. Ringe, Geister mit Trümmern und Staub kosten je einen Draw-Call, solange sie laufen, danach steht `count` wieder auf 0. Bei `prefers-reduced-motion` sind Welle, Geister, Staub und Blitz abgeschwächt, Trümmer gibt es dann keine. Für Tests: `NEON.feel` (`active`, `last`).
- **Look-Abstimmung** (Kommentare `LOOK:` in den Blöcken AAA-FOG, AAA-LICHT und AAA-MAT): Nach dem Zusammenführen wirkte die Stadt nachts grauer als vorher. Gemessen über 36 Bilder (Q0–Q2; Tag, Nacht, Nacht mit Regen, Nebel; Übersicht, Straße, Gasse; Verkehr ausgeblendet, Bild eingefroren) kam die mittlere Sättigung von drei Stellen: von der Lichtkarte (graues Mischlicht weißer und warmer Quellen), von der Planarspiegelung (Pfützen spiegelten den Nebelhimmel als graue Flecken) und vom Bodennebel (zu dicht auf Straßenhöhe, graue Farbe). Abgestimmt wurden nur Parameter und kleine Shaderstellen: Die Lichtkarte wird farbtonerhaltend gesättigt, und weiße Quellen zählen schwächer. Die Spiegelung bekommt ein Helligkeitsknie und weniger Mip-Unschärfe. Der Bodennebel ist dünner und flacher, nachts satt statt grau, und Leuchtendes sticht durch ihn hindurch. Die Kantenglättung (SMAA, MSAA, Mindestbreite) änderte die Sättigung messbar nicht (±0,5). Ergebnis gegenüber main: Nacht 134,1 → 139,1, Nacht mit Regen 136,6 → 137,6, Nebel 130,2 → 148,6, Tag 78,0 → 80,5; vor der Abstimmung lagen die Werte bei 121,1, 117,6, 117,4 und 76,9.
- **Zufall**: Alles, was zum Bau gehört, kommt aus einem Hash von Feld, Etage und Richtung. Dieselbe Stadt sieht deshalb nach dem Laden genauso aus. `Math.random` steuert nur die Optik, also Partikel, Fensterflackern, Verkehr und Texturen.

### Spielstand

- Wird automatisch in `localStorage` gespeichert, Schlüssel `neonstadt-v2` (der Name stammt aus der Zeit vor der Umbenennung und bleibt, damit gespeicherte Städte erhalten bleiben). Ein alter Stand unter `neonstadt-v1` wird beim ersten Start gelesen und umgebaut. Effektstufe und Tilt-Shift liegen unter `neonstadt-q` und `neonstadt-tilt`, Tageszeit und Wetter unter `neonstadt-tageszeit` und `neonstadt-wetter`.
- Format 2: `{v:2, app:'neonstadt', n:20, name, cells:[[index, g, m, s, c, schilder?, werbetafel?, ecken?, parkstufe?, dach?], …]}`. Dabei ist `g` die Bodenart (0 Wasser, 1 Straße, 2 Park, 3 Platz) und `m` die Etagen-Maske. `s` ist der Stil, `c` die Farbe, `schilder` eine Liste von `[Richtung, Etage, Motiv]` (automatisch gesetzt) oder `[Richtung, Etage, Motiv, Breite, Höhe]` (selbst gesetzt; Anker ist das Feld mit dem kleinsten Index entlang der Fassade), `werbetafel` 0 aus, 1 einfach, 2 doppelt zum Nachbarn in +x, 3 doppelt zum Nachbarn in +z, und `ecken` die Form der vier Ecken (0 eckig, 1 schräg, 2 rund, 3 hohl). `dach` ist die Nutzung des obersten Dachs: 1 Dachgarten, 2 Magnetbahn.
- Format 1 (`[index, k, h, s, c, a, …]` mit Höhe `h` und Durchgang `a`) wird beim Laden in eine Maske umgerechnet.
- Der **Stadt-Code** im Menü ist das JSON als Base64 mit dem Präfix `NEON2:`. Codes mit `NEON1:` und reines JSON werden ebenfalls angenommen. Beim Laden werden alle Felder geprüft und begrenzt.

### Testschnittstelle

`window.NEON` bietet `G`, `idleState`, `faceHL`, `trains`, `signCover`, `wideOf`, `setHour`, `hour`, `setWeather`, `wth`, `nextDaytime`, `AP`, `setPullMode`, `roadAxis`, `rebuild`, `snap`, `load`, `restore`, `pick`, `makePlan`, `rectPlan`, `extrude`, `pullApply`, `regionOf`, `topRegion`, `botRegion`, `sideRegion`, `undo`, `redo`, `setTool`, `generate`, `project`, `setQuality`, `Q`, `qManual`, `pixelRatio`, `autoRes`, `onQuality`, `precompile`, `FB`, `feel`, `setTilt`, `tiltOn`, `killIntro`, `topOf`, `rng`, `segOf`, `hl`, `gcars`, `STATS`, `B`, `camera` und `controls`.

## Prüfen

```sh
pip install playwright && python3 -m playwright install chromium
python3 tests/pruefung.py            # Screenshots landen im Temp-Ordner
```

Das Skript holt die Bibliotheken per `npm pack` und leitet die CDN-Adressen auf diese Kopien um. Dann prüft es 52 Punkte, darunter:
- Startviertel und Autos auf den Straßen,
- 4×4-Fläche als ein Gebäude,
- Push/Pull an Dach und Fassade samt leuchtender Fläche,
- die vier Auswahlarten Fläche, Etage, Reihe und Block an Fassade und Dach,
- Abrunden und Undo/Redo,
- Stadt-Code-Rundreise und Umbau von Format 1,
- Überhang per Seitenklick, Etage aus der Mitte abreißen,
- gefüllte Innenecke und Hohlkehle,
- L-Verbinder, Stützenabstände 2, 3, 2-4, 3-5, 2-4-6, Portal über einer breiten Straße,
- Straße neben einem Platz bleibt gerade,
- Abriss-Rechteck,
- weiches Gleiten mit der Tastatur, Tilt-Shift-Schalter,
- Ausblenden der Oberfläche ohne Mausbewegung, Zurückholen per Klick ohne zu bauen, sichtbar bleiben über der Leiste,
- Titel „Neon City“,
- Zielhilfe des Neon-Werkzeugs (Kontur und Etikett für Wand und Dach),
- Schilder ziehen (Doppelschild, Leinwand, doppelte Werbetafel), Dachgarten, Magnetbahn mit Zug und Brücke über eine Lücke, alles auch nach dem Stadt-Code,
- Zeitregler (Mitte = Mittag, Tageslicht), Wetter-Menü mit Mehrfachauswahl, alte Knöpfe für Regen und Stimmung entfernt,
- Tippen am Handy,
- keine Seitenfehler.

**Stand 2026-11-26** (Commit mit diesem README):
- **Ausgeführt:** alle 52 Prüfungen grün, dazu `tests/strassenleben.py`, in Headless-Chrome mit Software-WebGL (SwiftShader) bei 1400×860 und 390×844.
- **Angesehen:** Morgen, Mittag, Abend und Nacht; Schnee, Nebel (Tag und Nacht), Smog (Tag und Nacht), Gewitter und Polarlicht; das Wetter-Menü auf Desktop und Handy.
- **Nicht geprüft:** die Bildrate auf echter Grafikkarte (der Innenraum-Shader kostet pro Fensterpixel etwas mehr als vorher), der Ton (headless startet kein AudioContext) und echtes Safari auf iPhone oder iPad.
- Läuft es zu langsam, senkt das Spiel zuerst die Pixeldichte und schaltet danach selbst auf „Effekte: Schonend“ (ohne Spiegelung, Schatten und Kantenglättung), sofern die Stufe nicht selbst gewählt wurde. Auf Touch-Geräten ist das die Grundeinstellung. Tilt-Shift lässt sich mit `T` oder im Menü ausschalten.

## Herkunft

- Gebaut mit Claude am 2026-11-25.
- Techniken aus [tomkpunkt/gamedev](https://github.com/tomkpunkt/gamedev):
  - [Pointer Events für Maus und Touch](https://github.com/tomkpunkt/gamedev/blob/main/techniken/touch-pointer-eingabe-sandbox/README.md) (Tippen und Ziehen trennen, lange drücken, zwei Finger brechen eine Geste ab)
  - [Undo als Schnappschuss](https://github.com/tomkpunkt/gamedev/blob/main/techniken/sandbox-editor-grundfunktionen/README.md)
  - [Speichern in Claude-Artefakten](https://github.com/tomkpunkt/gamedev/blob/main/techniken/claude-artifact-persistenz/README.md) (`localStorage` mit try/catch, ehrliche Rückmeldung, Code statt Download)
  - [Spielstände mit Migration](https://github.com/tomkpunkt/gamedev/blob/main/techniken/spielzustand-schreibgrenze-spielstaende/README.md) (Format 1 wird weiter gelesen)
  - [Zufall trennen](https://github.com/tomkpunkt/gamedev/blob/main/techniken/golden-master-umbau-absichern/README.md) (Logik und Optik)
  - [Playwright mit Bibliotheken aus npm](https://github.com/tomkpunkt/gamedev/blob/main/techniken/playwright-canvas-pruefung/README.md)
- Fahrzeugmodelle: [Car Kit von Kenney](https://kenney.nl/assets/car-kit) (CC0), Magnetbahn: [Train Kit von Kenney](https://kenney.nl/assets/train-kit) (CC0). Danke an Kenney!
- Alle Schilder, Werbetafeln und Namen sind frei erfunden. Es stecken keine Inhalte, Namen oder Logos aus Cyberpunk 2077 darin.
