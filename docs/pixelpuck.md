# Pixelpuck – Spezifikation (Spiel 7)

Eigenes Paddle-Ball-Spiel für den Spieleabend. Genre wie Paddle-Tennis/Air Hockey, aber eigener Name, eigene Regeln, eigener Look. **Kein Nachbau** eines bestimmten Spiels: keine fremden Namen, Logos, Schriften oder Sounds.

Entscheidungen von Marco (11.12.2026):
- Steuerung: **Touch-Schieber** am Handy (hochkant, Finger-Position = Schläger-Position, 1:1 absolut).
- Formate: **1 gegen 1**, **2 gegen 2**, **Vier Tore** (quadratisches Feld, Leben), **Bots** füllen Lücken.
- Party-Rotation: **König der Platte** (Sieger bleibt, Verlierer ans Ende der Warteschlange).
- Look: **Vektor-Oszilloskop** (leuchtende Linien auf Schwarz, Nachleuchten, Glimmern). Eigene Welt, passt aber zum Arcade-Rest.
- Modi (Lobby): **Klassisch**, **Power-ups**, **Chaos/Multiball**, dazu Schalter **Drall** (Effet).
- Handy: **nur Steuerung + Vibration** (eigene Farbe, Spielstand, kein Mini-Feld).
- Match: **bis 5 Tore** (in der Lobby 3/5/7/11). Vier Tore: Leben statt Tore (3/5/7).

## Dateien
| Datei | Wer | Inhalt |
|---|---|---|
| `<script id="engine">` in `pixelpuck.html` | Engine-Agent | Simulation, Bots, Zeichnen aufs Canvas. Kein DOM außer dem übergebenen Canvas-Kontext, kein Netz, kein Storage. Setzt `window.PPEngine`. Liegt eingebettet in `pixelpuck.html` (früher eigene Datei `pixelpuck-engine.js`, entfernt); Änderungen an der Engine direkt dort machen. |
| `pixelpuck.html` | Shell-Agent | Startbildschirm, Lobby, König der Platte, Netz (Relay-Server/BroadcastChannel), Handy-Schieber, Demo-Modus, Look der Seite. Enthält die Engine inline. |
| Integration | Integrations-Agent | Engine in `pixelpuck.html` einbetten (`<script id="engine">`, erledigt), damit nichts fehlen kann; Kachel in `index.html`, Test `tests/e2e_pixelpuck.py`, `CLAUDE.md` ergänzen. |

Recherche mit Zahlen: `/private/tmp/claude-501/s/489795316890/scratchpad/pixelpuck-research.md` (wenn vorhanden lesen; diese Spezifikation geht vor).

## Gemeinsame Projektregeln (aus CLAUDE.md)
- Vanilla JS, kein Build. Verbindung über `relay.js` (Relay-Server, `docs/relay.md`) + qrcode-generator 1.4.4 per CDN wie in `plaetzchenjagd.html`.
- Namensräume: localStorage `pp-…` (`pp-host-v1`, `pp-host-v1-demo`, `pp-pid`, `pp-name`, `pp-stats` = Siege/Serien der Abend-Tabelle), BroadcastChannel `pp-…`, Raum-Präfix `pixelpuck-xmas-`.
- Demo-Modus („Demo ohne Handys“) und Tab-Testmodus (`?local=1`) müssen funktionieren.
- Link zurück zur Startseite (`index.html`). Werte von Spielenden nie als HTML einsetzen (`textContent` / `h()`-Helfer).
- Oberfläche auf Deutsch.

## Engine-Schnittstelle (fest, beide Seiten halten sich daran)

```js
window.PPEngine = {
  VERSION: 1,
  create(cfg) -> G,            // neues Match
  setInput(G, slot, pos),      // pos 0..1 entlang der Schiene des Schlägers (Handy-Schieber)
  setBot(G, slot, level),      // level: null (Mensch) | "leicht" | "mittel" | "schwer"; Bot übernimmt sofort
  step(G, dt) -> events[],     // dt in Sekunden (Echtzeit, max. 0.1 kappen); intern fester Takt mit Teilschritten
  draw(ctx, G, w, h, tMs),     // zeichnet ALLES vom Spielfeld (inkl. Spielstand, Namen, Ansagen) in w×h Pixel
  summary(G) -> { phase, score, lives, winner, slots, powers }  // klein, JSON-tauglich, für Handys/HUD
  // Optional: drawAttract(ctx, w, h, tMs)  -> animiertes Vektor-Titelbild „PIXELPUCK“ (Bots spielen im Hintergrund) für Start/Lobby
  callout(G, text, {sub?, col?, delay?, dur?, clear?})  // große Ansage in Strichschrift im unteren Feld-Drittel (Runde 3)
};
```

`cfg`:
```js
{
  layout: "duell" | "doppel" | "vier",
  mode:   "klassisch" | "powerups" | "chaos",
  spin:   true | false,              // Drall
  target: 5,                         // Tore bis Sieg (duell/doppel)
  lives:  5,                         // Leben je Tor (vier)
  slots: [ { slot, name, color, bot } ]   // bot: null | "leicht" | "mittel" | "schwer"
}
```

Slot-Namen:
- `duell`: `L`, `R` (Teams = Seiten L/R)
- `doppel`: `L1` (hinten, an der Torlinie), `L2` (vorne, etwa 1/3 Feldbreite davor), `R1`, `R2`. Die Schienen dürfen sich nicht überlappen; Vorderleute decken das ganze Feld vertikal, Hinterleute auch.
- `vier`: `L`, `R`, `T`, `B`. T/B-Schläger bewegen sich waagerecht. `pos` 0..1 läuft für L/R von oben nach unten, für T/B von links nach rechts (so wie man es am Beamer sieht).

`events` (Arrays von Objekten, die Shell nutzt sie für Vibration, Ton und Statistik):
`{t:"hit", slot}`, `{t:"wand"}`, `{t:"tor", gegen:<Seite/Slot>, von:<slot|null>}`, `{t:"power", slot, art}`, `{t:"raus", slot}` (vier: keine Leben mehr), `{t:"anstoss"}`, `{t:"ende", sieger:["L"]|["L1","L2"]|["T"]}`.

`summary(G).phase`: `"countdown" | "spiel" | "tor" | "ende"`. `score`: `{L:3,R:2}` (doppel: Teams `L`/`R`), `lives`: `{L:5,R:4,T:0,B:2}` (nur vier).

Die Engine verwaltet Anstoß-Countdown (3-2-1), Torpause und Matchende selbst. Die Shell ruft nur `step` und `draw` im `requestAnimationFrame`-Takt.

## Spielregeln
- **Feld** (logische Einheiten, aufs Canvas skaliert, Seitenverhältnis bleibt): duell/doppel 16:9, vier quadratisch, mittig auf dem Beamer, mit Schrägen in den Ecken, damit kein Ball festhängt.
- **Banden**: oben/unten (duell/doppel). Bei vier sind alle Seiten Tore; wer raus ist, dessen Seite wird zur leuchtenden Wand.
- **Abprall am Schläger**: Winkel hängt von der Trefferstelle ab (Mitte gerade, Rand steil, Maximalwinkel begrenzen, damit es nicht senkrecht pendelt). Jeder Treffer macht den Ball etwas schneller bis zu einer Obergrenze. Keine Tunnel-Effekte (Teilschritte/Sweep).
- **Drall** (Schalter): Schlägergeschwindigkeit beim Treffer gibt dem Ball Spin, der die Flugbahn kurvt und abklingt. Sichtbar als leicht spiralige Spur.
- **Anstoß**: nach einem Tor zur Seite, die das Tor kassiert hat (vier: zum Getroffenen), nach 3-2-1 Countdown in der Feldmitte.
- **Klassisch**: ein Ball.
- **Power-ups**: Symbole (Vektor-Icons) erscheinen auf dem Feld, wer den Ball zuletzt berührt hat, bekommt sie, wenn der Ball durchfliegt. Mindestens: GROSS (eigener Schläger +50 %, 10 s), MINI (Gegner −40 %, 10 s), MULTI (+2 Bälle), ZEITLUPE (Bälle langsamer, 6 s), SCHILD (Linie hinter dem eigenen Tor hält einen Ball), WIRBEL (nächster Schlag mit starkem Drall). Faire Spawns: nicht zu nah an einem Tor, höchstens 2 gleichzeitig, Ansage am Beamer.
- **Chaos**: Start mit 3 Bällen, dazu 2–3 Hindernisse in der Mitte (z. B. drehender Balken, runde Bumper). Tore zählen pro Ball.
- **Bots**: sagen den Aufprallpunkt inkl. Bandenreflexion voraus, mit Reaktionszeit, Fehler und Tempolimit je Stufe. „leicht“ muss für Gäste schlagbar sein.
- **Schienen-Tempo**: Schläger folgt der Zielposition geglättet mit Höchstgeschwindigkeit (gleich für Menschen und Bots), damit Wischen nicht teleportiert.

## Look: Vektor-Oszilloskop
- Schwarzer Bildschirm mit Raster (Oszilloskop-Teilung 10×8, sehr dunkel), Linien leuchten: dünner heller Kern + breiter schwacher Schein ('lighter'-Mischung, gestapelte Striche statt teurem shadowBlur).
- Nachleuchten: jedes Frame mit halbtransparentem Schwarz übermalen, dadurch Phosphor-Schweif hinter dem Ball.
- Leichtes Glimmern/Zittern der Linien, Helligkeitspuls bei Toren, kurzer „Strahl“-Effekt beim Anstoß.
- Farben wie ein Farb-Vektormonitor: Feld/Text Phosphor-Grün `#39ff88`, Spielerfarben Grün, Bernstein `#ffb000`, Cyan `#3ef0ff`, Magenta `#ff4fd8` (kein Synthwave-Pink-Verlauf).
- Ziffern und Texte im Feld als **Strichschrift** (eigene Vektor-Glyphen aus Linien, z. B. Sieben-Segment für Zahlen), keine Webfont.
- Dezenter Weihnachtsbezug: vereinzelte Vektor-Schneeflocken, die im Hintergrund sinken; ein Vektor-Stern als Ball im Modus Chaos optional.
- Seite drumherum (Shell): Oszilloskop-Gehäuse/Messgeräte-Panel (dunkles Grau, Beschriftungen wie „CH1 · CH2 · TIME/DIV“, Drehknopf-Optik, Phosphor-Grün für Akzente). Basis bleibt `arcade.css` (Fonts, Knöpfe), eigene Überschreibungen in `<style id="vektor">`. Die 3D-Gitterlandschaft aus `arcade.js` ist auf dieser Seite aus (`<html data-theme="vektor">`, `arcade.js` prüft künftig y2k **oder** vektor).
- Töne (optional, mit Stumm-Schalter, Standard an): kurze WebAudio-Pieptöne (Rechteck/Sinus) bei Treffer, Bande, Tor. Nur auf dem Host.

## Ablauf in der Shell
1. **Start**: Titel (animiertes Vektor-Titelbild über `drawAttract`, falls vorhanden), Knöpfe „Neues Spiel“, „Demo ohne Handys“, Link „Zurück zur Startseite“.
2. **Lobby**: QR-Code + Code, Liste der Beigetretenen (Warteschlange), Einstellungen: Format (1 gegen 1 / 2 gegen 2 / Vier Tore), Modus (Klassisch / Power-ups / Chaos), Drall an/aus, Ziel (3/5/7/11 Tore bzw. 3/5/7 Leben), Bots auffüllen an/aus + Bot-Stärke. Unter den Schaltern eine Zeile, die den gewählten Modus (und Drall) in einem Satz erklärt. Knopf „Match starten“.
3. **König der Platte**: Erste N aus der Warteschlange spielen (duell 2, doppel 4 → Teams in Reihenfolge, vier 4). Fehlende Plätze füllen Bots (wenn an). Nach dem Match: Sieger bleiben auf ihrem Platz, Verlierer ans Ende der Schlange, die Nächsten rücken nach. Siegesserie („Krone“) wird angezeigt. Zwischenbildschirm „Nächstes Match: A gegen B“ mit 5-s-Countdown, Host kann überspringen oder pausieren. Die Kanalleiste im Match zeigt das Ziel („Bis 5 Tore“ / „5 Leben“).
4. **Abend-Tabelle** (`pp-stats`): Siege, längste Serie, Tore je Name. Am Beamer in der Lobby/zwischen Matches.
5. **Zurück in die Lobby** jederzeit (mit Rückfrage, wenn Match läuft).
6. **Verbindung weg**: nach ~4 s übernimmt ein Bot („mittel“) den Schläger, kommt die Person zurück, übernimmt sie wieder.

## Ansagen (Runde 3)
Die Shell entscheidet, die Engine zeichnet (`PPEngine.callout`): groß, 1,4–1,6 s, im unteren Feld-Drittel (Spielstand oben und „SIEG!“ in der Mitte bleiben frei). Mehrere laufen nacheinander, `clear` verdrängt eine laufende Ansage. Läuft in Spielzeit, Pause hält sie an.

| Ansage | Wann |
|---|---|
| `MATCHBALL` | nach einem Tor, wenn die treffende Seite nur noch ein Tor vom Sieg entfernt ist (Untertitel: Namen bzw. „für beide Seiten“). Vier Tore: einmal pro Match, wenn nur noch zwei im Spiel sind und eine Person nur noch 1 Leben hat. |
| `ZU NULL!` | Sieg ohne Gegentor (Vier Tore: ohne verlorenes Leben) |
| `COMEBACK!` | Sieg nach mindestens 2 Toren Rückstand (Untertitel „nach 0:2 Rückstand“) |
| `UNAUFHALTSAM` | König der Platte gewinnt das 3., 5., 10., 15. … Match in Folge |

Am Matchende verlängert sich die Siegpause, bis alle Ansagen gelaufen sind. Handys: großes Ergebnis über dem Schieber (SIEG! grün / VERLOREN bernstein, Spielstand, Ansagen als Marken, Verlierer bekommen eine Zeile wie „Knapp! Nur ein Tor hat gefehlt.“), danach als Karte „Letztes Match“ auf dem Warte- bzw. Du-bist-dran-Bildschirm. Töne: eigene WebAudio-Pieptöne `ansage` und `matchball`. Der Ton gilt nur, wenn der eigene Schalter an ist **und** der gemeinsame Stumm-Schalter `sa-sound` nicht `off` ist; der Ton-Schalter in Pixelpuck schreibt `sa-sound` mit.

## Handy
- Name eingeben → Warteschirm (Platz in der Schlange, „Noch N vor dir“ bzw. „Du bist im nächsten Match dran“; Steuerungs-Erklärung nur, bis man einmal gespielt hat) → vor dem Match „Du bist dran!“ mit Seite, Farbname, Gegner (und Partner), Ziel → beim Match: **großer Schieber** über fast den ganzen Bildschirm in der eigenen Farbe, Spielstand oben, „Du spielst LINKS / OBEN“, darunter das Ziel („Sieg bei 5 Toren“) bzw. „Noch N im Spiel“. Bei einem Power-up steht 3 s lang, was es bewirkt (z. B. „GROSS: dein Schläger 10 s größer“; bei MINI auch auf den Handys der Gegner). Vier-Tore-Format mit T/B: Schieber waagerecht.
- Finger-Position absolut auf 0..1 abbilden, senden bei Bewegung, gedrosselt ~30/s, plus beim Loslassen. Kleine Nachricht: `{t:"pos", p:0.42}`.
- Vibration (`navigator.vibrate`, Android) bei eigenem Treffer (kurz), Gegentor (lang), Power-up (Muster). iPhone kann nicht vibrieren → kurzes Aufblitzen des Bildschirms als Ersatz.
- Bildschirm wach halten (Wake Lock wie in Plätzchenjagd), Scrollen/Zoomen/Pull-to-refresh im Schieber verhindern (`touch-action:none`, `overscroll-behavior:none`).
- Host → Handy: `{t:"view", v:{screen, color, side, axis:"v"|"h", score, queuePos, …}}` nur bei Änderungen, `{t:"buzz", art, pw?}` für Vibration (`art` u. a. `hit`, `tor`, `gegentor`, `power`, `mini` = Gegner hat MINI geholt; `pw` = Power-up-Art für den Hinweistext).

## Demo-Modus
- Wie Plätzchenjagd: links Beamer, rechts zwei simulierte Handys (Schieber mit der Maus ziehbar). Tastatur: W/S für Spieler 1, Pfeil hoch/runter für Spieler 2. Bots füllen die übrigen Plätze.

## Abnahme
- `python3 -m http.server 8000` → `http://localhost:8000/pixelpuck.html`: Demo läuft in allen drei Formaten und allen Modi, keine JS-Fehler, 60 fps am Laptop.
- `?local=1` mit zwei Tabs als Handys funktioniert.
- `tests/e2e_pixelpuck.py` (Playwright, Muster wie `tests/e2e_plaetzchenjagd.py`) grün.
