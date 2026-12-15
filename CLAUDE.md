# CLAUDE.md – Spieleabend (Christmas Games)

Eine Web-App für Marcos Weihnachts-Spieleabend mit mehreren Mini-Partyspielen. Der Laptop am Beamer ist Host und Spielzentrale, jede Person spielt mit dem eigenen Handy (Beitritt per QR-Code). Oberfläche auf Deutsch.

## Aufbau
| Datei | Zweck |
|---|---|
| `index.html` | Startseite „Spieleabend“ mit den Spiel-Kacheln **und** Spiel 1 „Trust Me Baby!“ (Bluffen: Antworttexte sieht beim Abstimmen nur die Vorleserin, Beamer und andere Handys nur Farbfelder; keine Vorgelesen-Knöpfe) |
| `terms.js` | Begriffe für Trust Me Baby (`window.TERMS`) |
| `relay.js` | Gemeinsame Verbindung Laptop ↔ Handys für alle Spiele (`window.RelayNet`, WebSocket zum eigenen Relay-Server). Server-Adresse `RELAY_URL` steht oben in der Datei |
| `relay/` | Der Relay-Server: Cloudflare Worker mit Durable Object je Spielraum (`worker.js`, `wrangler.toml`). Anleitung in `docs/relay.md` |
| `arcade.css` | Gemeinsames Arcade-Theme für alle Spiele (Synthwave-Pink, Labyrinth-Doppellinien, Pixel-Schrift, Grain, Röhren-Zeilen). Wird nach dem eigenen `<style>` jeder Datei geladen |
| `arcade.js` | Zeichnet die 3D-Drahtgitter-Landschaft als Canvas hinter jedem Spiel; aus bei `<html data-theme="y2k">` |
| `schiffe-versenken.html` | Spiel 2 „Schiffe versenken“ (wird in einem eigenen Chat gebaut) |
| `farbenrausch.html` | Spiel 3 „Farbenrausch“ (Farben raten, Modus Klassisch und Team-Edition) |
| `besserwisser.html` | Spiel 4 „Besserwisser“ (Kategorien-Quiz: reihum Kategorie wählen, 3 Fragen, Timer, 1 Punkt pro richtiger Antwort). Schwierigkeit Leicht/Mittel/Schwer und Rundenzahl (Schieber 3–12, Standard 8, `S.rounds`; Wählende wechseln reihum) in der Lobby. Kein Vorlesen: Frage steht kurz allein, dann kommen die Antworten. Auflösung kommt, wenn alle geantwortet haben oder die Zeit um ist; innerhalb einer Kategorie geht es nach `REVEAL_MS` (6 s) automatisch zur nächsten Frage, erst der Zwischenstand nach Frage 3 braucht einen Klick. Siegerehrung als Podest-Animation (Handys zeigen das Ergebnis erst nach der Show). Eigene, lesbarere Pixelschrift Jersey 25 (`<style id="lesbar">`) |
| `plaetzchenjagd.html` | Spiel 5 „Plätzchenjagd“ (Labyrinth-Spiel, 1–4 Personen, Handy quer als Joystick; Spiellogik läuft nur auf dem Host, Handys senden nur Richtungen; verzeihende Steuerung: Abbiegen bis 0,4 Feld nach der Kreuzung (`CORNER`), schräger Stick schickt `d`+`alt` und der Host nimmt die Abbiegung, vorgemerkter Pfeil leuchtet am Handy und am Beamer) |
| `blitzrechner.html` | Spiel 6 „Blitzrechner“ (Kopfrechnen: Aufgabe am Beamer, Zahlenfeld am Handy, wer zuerst richtig tippt, bekommt Punkte = Level; 5 Level bis zu verketteten x-y-z-Gleichungen. Aufgaben werden zufällig erzeugt (`GEN` im Skript), Ergebnis immer ganze Zahl ≥ 0, weil das Handy nur Ziffern hat) |
| `pixelpuck.html` | Spiel 7 „Pixelpuck“ (Paddle-Ball, Formate 1 gegen 1 / 2 gegen 2 / Vier Tore, König der Platte: Sieger bleibt, Verlierer hinten anstellen; Modi Klassisch/Power-ups/Chaos plus Schalter Drall; Handy = Touch-Schieber; Spiellogik nur auf dem Host. Die Engine (`window.PPEngine`: Simulation, Bots, Zeichnen) steckt inline in `<script id="engine">`, Änderungen dort machen) |
| `hinweis-ratespiel.html` | Spiel 8 „Hinweis-Ratespiel“ (7 Hinweise von schwer nach leicht, Punkte = 8 − Hinweisnummer; Modi „Alle spielen“ (Tipp am Handy, automatische Prüfung im Block `<script id="pruefung">`, `window.HRCheck`) und „Quizmaster“ (buzzern, Quizmaster entscheidet per Handy, fest oder reihum). Spiellogik nur auf dem Host. Handy-Spielansicht wird pro Rätsel einmal aufgebaut und dann nur aktualisiert, damit Eingabefeld und Tastatur offen bleiben. Details in `docs/hinweis-ratespiel.md`) |
| `raetsel-katalog.json` | 200 Rätsel für das Hinweis-Ratespiel, wird per `fetch` geladen (Seite muss über HTTP laufen). Wird beim Laden geprüft, fehlerhafte Rätsel werden übersprungen und in der Konsole gemeldet. Bild-Hinweise: Feld `bild` (Pfad) und `bildquelle` am Rätsel |
| `assets/raetsel/` | Lokale Bilder für die 8 Bild-Hinweise (`<raetsel-id>.jpg`), Lizenzen und Urheber in `QUELLEN.md` |
| (in `besserwisser.html`) | Fragen für Besserwisser stehen direkt in der Datei (`window.QUIZ`, erster `<script>`-Block), damit nichts fehlen kann. Format `["Frage","richtig","falsch","falsch","falsch"]`, nur hinten anhängen (IDs = Kategorie + Position). Je Kategorie Listen `q` (Leicht, IDs `kat-3`), `m` (Mittel, `kat-m-3`), `s` (Schwer, `kat-s-3`); fehlt eine Stufe, wird mit der nächstliegenden aufgefüllt. Bildfrage: 6. Element `{img:"Commons-Dateiname", alt:"Werktitel"}`, Bild kommt per Hotlink von Wikimedia Commons |
| `docs/trust-me-baby.md` | Ausführliche Übergabe zu Trust Me Baby |
| `docs/trust-me-baby-claude.md` | Regeln und Invarianten für Trust Me Baby (Spielregeln, Begriffe, Speicher-Schlüssel) |
| `docs/relay.md` | Relay-Server: Einrichtung, Deploy, Protokoll, Grenzen |
| `docs/hinweis-ratespiel.md` | Spezifikation zum Hinweis-Ratespiel (Ablauf, Antwortprüfung, Katalogformat, Sonderfälle) |
| `docs/pixelpuck.md` | Spezifikation zu Pixelpuck (Regeln, Engine-Schnittstelle `PPEngine`, Dateien) |
| `tests/` | `check_terms.py`, `e2e_demo.py`, `e2e_tabs.py` (Trust Me Baby), `e2e_schiffe.py` (Schiffe versenken), `e2e_farbenrausch.py` (Farbenrausch), `e2e_besserwisser.py` (Besserwisser), `e2e_plaetzchenjagd.py` (Plätzchenjagd), `e2e_blitzrechner.py` (Blitzrechner), `e2e_pixelpuck.py` (Pixelpuck), `e2e_hinweis_ratespiel.py` und `unit_hinweis_ratespiel.mjs` (Hinweis-Ratespiel, Unit-Tests mit `node`), `e2e_relay.py` (echte Verbindung über den Relay-Server, alle Spiele) |

## Gemeinsame Regeln für alle Spiele
- Jedes Spiel ist eine eigene HTML-Datei im Hauptordner, Vanilla JS, kein Build-Schritt. Einziges Backend ist der kleine Relay-Server in `relay/`, der nur Nachrichten weiterleitet und nichts speichert; Spiellogik bleibt im Browser.
- Gleicher Stack: `relay.js` (Verbindung über den Relay-Server, ersetzt PeerJS) und qrcode-generator 1.4.4 per CDN. In jedem Spiel rufen `hostTransport`/`clientTransport` außerhalb des Tab-Testmodus nur `RelayNet.host`/`RelayNet.client` auf.
- Design: Arcade-Look aus `arcade.css` + `arcade.js` (Schriften Pixelify Sans, Press Start 2P, DM Sans für Fließtext). Neue Spiele binden beide nach ihrem eigenen `<style>` ein. Farbenrausch hat zusätzlich einen eigenen Y2K-Look (`<style id="y2k">`, Himmel statt Gitter, Bubble-Schrift Bagel Fat One). Schiffe versenken zeigt große Automaten-Ansagen über dem Spielfeld (`arcWatch`), aber nur an Show-Momenten: PLACE YOUR SHIPS / READY? / LET'S GO! / NAME BEGINNT, VERSENKT!, SCHIFF VERSCHOBEN, GAME OVER.
- Einblendungen sparsam: keine Ansage-Karten oder Toasts, die nur wiederholen, was der Bildschirm schon zeigt (kein WASSER/TREFFER/„X ist dran“ nach jedem Zug, keine Karte bei jedem Phasenwechsel). Erlaubt sind Spielstart, Auflösung, Sieg und Ereignisse, die man sonst nicht sieht. Rückfragen nur, wenn wirklich etwas verloren geht.
- Jedes Spiel hat eigene Namensräume, die nicht geteilt werden. Speicher-Schlüssel nur mit Migration ändern.
  - Trust Me Baby: localStorage `tmb-…` (`tmb-host-v1`, `tmb-name`), BroadcastChannel `tmb-…`, Raum-Präfix `trustmebaby-xmas-`
  - Schiffe versenken: localStorage `bs-…` (`bs-host-v1`, `bs-host-v1-demo`, `bs-pid`, `bs-name`, `bs-draft-*`), BroadcastChannel `bs-…`, Raum-Präfix `schiffe-xmas-`
  - Farbenrausch: localStorage `fr-…` (`fr-host-v1`, `fr-host-v1-demo`, `fr-pid`, `fr-name`), BroadcastChannel `fr-…`, Raum-Präfix `farbenrausch-xmas-`
  - Plätzchenjagd: localStorage `pj-…` (`pj-host-v1`, `pj-host-v1-demo`, `pj-pid`, `pj-name`, `pj-best` = Bestenliste, `pj-best-demo` = Bestenliste im Demo-Modus), BroadcastChannel `pj-…`, Raum-Präfix `plaetzchenjagd-xmas-`
  - Blitzrechner: localStorage `br-…` (`br-host-v1`, `br-host-v1-demo`, `br-pid`, `br-name`), BroadcastChannel `br-…`, Raum-Präfix `blitzrechner-xmas-`
  - Pixelpuck: localStorage `pp-…` (`pp-host-v1`, `pp-host-v1-demo`, `pp-pid`, `pp-name`, `pp-stats` = Abend-Tabelle, `pp-stats-demo` = Abend-Tabelle im Demo-Modus), BroadcastChannel `pp-…`, Raum-Präfix `pixelpuck-xmas-`
  - Hinweis-Ratespiel: localStorage `hr-…` (`hr-host-v1`, `hr-host-v1-demo`, `hr-pid`, `hr-name`, `hr-seen` = schon gespielte Rätsel-IDs über Spieleabende hinweg, `hr-seen-demo`), BroadcastChannel `hr-…`, Raum-Präfix `hinweisraten-xmas-`
  - Besserwisser: localStorage `qz-…` (`qz-host-v1`, `qz-host-v1-demo`, `qz-pid`, `qz-name`, `qz-seen` = schon gespielte Fragen-IDs), BroadcastChannel `qz-…`, Raum-Präfix `besserwisser-xmas-`
- Look: alle Spiele nutzen `arcade.css`/`arcade.js`. Ausnahmen: Farbenrausch (Y2K, `<style id="y2k">`), Pixelpuck (Vektor-Oszilloskop, `<style id="vektor">`, `<html data-theme="vektor">`, Strichschrift im Canvas) Hinweis-Ratespiel (Color Blocking im analogen 70er/80er-Plakatstil: Kobalt-Schreibtisch mit großen Farbblöcken, Papierkorn, runde Fenster mit tintenblauer Kontur; kein Grau, Schaltflächen dunkelblau, Hauptknopf rot; Schriften Shrikhand, Bricolage Grotesque, Space Mono; bindet `arcade.css`/`arcade.js` nicht ein) und Trust Me Baby (Windows-9x-Look, `<style id="win9x">` in `index.html`, greift nur über die Klasse `w9` auf `<html>`, die `win9x()` beim Spielstart setzt; die Startseite bleibt Arcade). Die Gitterlandschaft von `arcade.js` ist bei `data-theme` y2k und vektor aus.
- Neues Spiel: eigene Datei anlegen, auf `index.html` in `hostHome()` eine Kachel mit Link ergänzen und das Raum-Präfix in `relay/worker.js` (`PREFIXES`) eintragen, sonst lehnt der Relay-Server den Raum ab.
- Jedes Spiel braucht einen Weg zurück zur Startseite (`index.html`).
- Werte von Spielenden nie als HTML einsetzen.

## Testen
- Lokal starten: `python3 -m http.server 8000` im Hauptordner, dann http://localhost:8000.
- Demo-Modus („Demo ohne Handys“) und Tab-Testmodus (`?local=1`) müssen in jedem Spiel weiter funktionieren.

## Deploy
Den ganzen Ordner statisch über HTTPS hochladen (z. B. Netlify Drop). `index.html`, `terms.js`, `relay.js` und alle Spiel-Dateien gehören zusammen. Der Relay-Server wird getrennt mit `cd relay && npx wrangler deploy` hochgeladen (siehe `docs/relay.md`).
