# Arena (Battle Royale) – `arena.html`

Viele kurze Mini-Spiele in **einem** Raum: Die Handys bleiben den ganzen Abend verbunden, der Laptop am Beamer führt durch die Runden. 2–8 Personen, gedacht für 4–6. Vanilla JS, Arcade-Look (`arcade.css`/`arcade.js`, aber lesbare Schrift Rubik statt Pixelschrift), Effekte über `party-fx.js`.

## Ablauf
Lobby (QR, Herzen 2/3/5, Mini-Spiele an/aus) → je Runde: **Intro** (Name, 1-Zeilen-Regel; wartet auf „Let's Go!“ am Laptop bzw. Enter, dann 3-2-1, `letsGo()`) → **Spiel** (45–90 s) → **Ergebnis** (Rangliste, Herz zerbricht, 9,5 s, „Weiter“/„Pause“) → nächste Runde … → **Finale** → **Champion-Show**.

Mini-Spiel-Auswahl: zufällig aus einem „Beutel“ der eingeschalteten Spiele, nie zweimal direkt hintereinander, erst alle einmal, dann neu gemischt. Spiele mit `only2` (Puck-Duell) kommen nur, wenn genau 2 mitspielen: zu zweit oder im Finale.

Lobby: Mini-Spiele nach Kategorie gruppiert (**Reflex**, **Wissen**, **Strategie**, **Arcade**, Feld `cat`), einzeln oder je Kategorie „alle an/aus“. Sind zu dritt oder mehr nur `only2`-Spiele an, lässt sich die Arena nicht starten.

## Leben, Geister, Finale
- Alle starten mit `S.cfg.hearts` Herzen. Jede Runde ergibt eine Rangliste (Gleichstand = gleicher Platz).
- **Letzter Platz unter den Lebenden verliert ein Herz**, bei Gleichstand alle Letzten – aber nie alle (dann verliert niemand).
- Würden dadurch weniger als 2 Lebende übrig bleiben (ab 3 Personen), verliert diesmal niemand ein Herz („fürs Finale braucht es zwei“).
- 0 Herzen = **Geist 👻**: spielt jedes Mini-Spiel weiter mit, Ergebnisse werden gezeigt, Handy hat einen eigenen Geister-Look.
- **Wiederauferstehung ✨**: Gewinnt ein Geist eine Runde (Platz 1, auch geteilt), bekommt er 1 Herz zurück – höchstens einmal pro Person (`S.revived`). Er ist in dieser Runde nicht gefährdet.
- Sind **genau 2** mit Herzen übrig (ab 3 Personen): **FINALE** (große Show), 1 gegen 1, Best of 3 Mini-Spiele; die Geister schauen zu. Unentschieden = kein Punkt.
- **Finalplan** (`finalePlan()`, gespeichert in `S.finale.plan`, gespielte in `S.finale.done`): drei **verschiedene** Spiele aus drei **verschiedenen** Kategorien – zuerst Arcade (Puck-Duell), dann Strategie und Wissen/Reflex in zufälliger Reihenfolge. Fehlt eine Kategorie (abgeschaltet), wird mit einer noch nicht benutzten Kategorie aufgefüllt. Nach Unentschieden kommt ein noch nicht gespieltes Spiel, möglichst aus einer neuen Kategorie. Die Finale-Show zeigt die drei geplanten Spiele mit Kategorie; das Intro jedes Mini-Spiels nennt die Kategorie.
- **Zu zweit**: Herzen-Duell. Wer ein Mini-Spiel verliert, verliert ein Herz. Haben beide nur noch eins: Show „FINALE · SUDDEN DEATH“. Wer zuerst 0 Herzen hat, verliert.
- Wer mitten im Match beitritt, steigt als Geist ein (kann also einmal zurückkommen).
- Endreihenfolge: Champion, Finalist, dann nach Herzen, späterem Ausscheiden, Rundensiegen.

## Mini-Spiele (Registry `GAMES` in `arena.html`)
| id | Kat. | Name | Regel | Wertung |
|---|---|---|---|---|
| `rechnen` | Wissen | 🧮 Rechen-Sprint | 60 s, jede Person bekommt eigene Aufgaben (Generatoren aus Blitzrechner, Level 1–3, schwerer ab 3 und 7 gelösten); falsch = 1,5 s Sperre | meiste gelöste, Gleichstand: wer früher fertig war |
| `quiz` | Wissen | ⚡ Quiz-Blitz | 5 Fragen, je 12 s, 4 Antworten am Handy und Beamer (168 Fragen, fast alle aus Besserwisser Leicht, Liste `QZ`, nur hinten anhängen – ID = Position) | richtig = 500 + bis 500 Tempo-Punkte (Zeit misst das Handy) |
| `farbe` | Reflex | 🎨 Farb-Schuss | 3 Farben: 3 s zeigen, 10 s am Handy auf Farbton×Helligkeit-Feld treffen | Treffer % = 100 − 0,9·ΔE (Lab), Summe |
| `reaktion` | Reflex | 🚦 Reaktion | 4 Signale, gleiche Zufallsverzögerung für alle; das Handy misst ab seinem eigenen Grün | Summe der Zeiten, Frühstart/zu spät = 1000 ms, unter 100 ms zählt als Frühstart |
| `zeit` | Reflex | ⏱️ Zeitgefühl | Start/Stopp am Handy bei 7,00 s, Uhr verschwindet nach 2 s, 2 Versuche; keine Restzeit-Uhr am Beamer und Handy (`noClock`), damit niemand mitzählt | kleinste Abweichung |
| `ziel` | Reflex | 🎯 Tipp-Sturm | 30 s springendes, schrumpfendes Ziel am Handy | Treffer − Fehlschüsse |
| `schaetzen` | Wissen | 🤔 Schätz-Duell | 3 Schätzfragen (95 in Liste `EST`, nur hinten anhängen – ID = Position), Zahl am Handy | relative Abweichung (bei Jahreszahlen Maßstab 50 Jahre), max. 100 % je Frage |
| `simon` | Reflex | 🧠 Memory-Muster | wachsende Leuchtfolge (für alle gleich) am Handy nachtippen, ein Fehler = raus, max. 90 s | längste geschaffte Folge, Gleichstand: wer schneller war |

| `auktion` | Strategie | 🔨 Auktion | Alle haben 100 Münzen. 5 Lose (Werte 1–10 Punkte, alle Lose und Münzstände sind am Beamer sichtbar) werden nacheinander versteigert, alle bieten geheim am Handy (15 s, „Passen“ = 0). Höchstes Gebot gewinnt und zahlt; Gleichstand ganz oben = niemand bekommt das Los, niemand zahlt | Punkte, Gleichstand: mehr Münzen übrig |
| `einzel` | Strategie | ☝️ Einzelgänger | 4 Runden, jede Person wählt geheim 1–10, **jede Zahl nur einmal pro Spiel** (benutzte Zahlen stehen am Beamer). Die höchste Zahl, die genau eine Person gewählt hat, bringt so viele Punkte. Auflösung als Show: Karten fallen von klein nach groß, Doppelte werden gestempelt, die Siegerzahl leuchtet | Punkte, Gleichstand: kleinere Summe gespielter Zahlen |
| `revier` | Strategie | 🗺️ Revier | Feld 4×4 (2 P., Start in den Ecken), 5×5 (3), 6×6 (4–5), 7×7 (6–8) – bewusst knapp, damit sich die Reviere treffen, jede Person startet mit einem Feld. 8 Züge à 11 s: geheim ein freies Feld antippen (ändern bis Zugende). Wollen zwei dasselbe Feld, wird es gesperrt ✗ | Felder + größtes zusammenhängendes Gebiet + 2 je ⭐ (n+1 Sterne liegen offen auf freien Feldern, nicht neben einem Start), Gleichstand: größeres Gebiet |
| `puck` | Arcade | 🏒 Puck-Duell | nur 1 gegen 1 (`only2`): Paddle-Duell am Beamer, Handy = Schieber. Erst 3 Tore gewinnt, nach 70 s Führung gewinnt, bei Gleichstand 20 s Golden Goal, danach unentschieden | Tore |

Kein Spiel ist reines Glück; alle funktionieren zu zweit und liefern eine klare Rangliste. Die Strategie-Spiele haben **gleichzeitige geheime Züge**: Die Wahl sieht nur das eigene Handy, der Beamer zeigt nur, wer schon gewählt hat.

### Puck-Duell technisch
- Eigene Mini-Physik in `arena.html` (Pixelpuck wird nicht geladen). Feld 1600×900, Schläger 190 hoch, Ball wird bei jedem Treffer 7 % schneller, Abprallwinkel je nach Trefferpunkt.
- Simulation nur auf dem Host in `PK` (nicht gespeichert, `setInterval` 16 ms), gezeichnet in ein bleibendes `<canvas>` (`PK.cv`), damit Neuzeichnen nicht flackert. In `d` stehen nur Tore, Schlägerziele `y` (0..1) und Zeiten.
- Handy sendet `{t:"mv", y}` höchstens alle 45 ms. `onHostMsg` nimmt `mv` über den schnellen Pfad `move(d, pid, m)` an: nicht speichern, nicht zeichnen, keine Antwort. Nur Tore lösen `commit()` aus.
- Schläger fahren mit Höchstgeschwindigkeit zum Ziel (glättet Funk-Ruckeln). Bots sagen den Aufprallpunkt mit Bande voraus, plus Fehler je nach Können.

### Fragen ohne Wiederholung
`drawFresh(kind, total, n)`: nicht im laufenden Match (`S.used`) und möglichst nicht in früheren Matches auf diesem Laptop (localStorage **`ar-seen`**, im Demo **`ar-seen-demo`**, Inhalt `{q:[IDs], e:[IDs]}`). Ist der Vorrat erschöpft, beginnt die Liste von vorn. Deshalb in `QZ`/`EST` nur hinten anhängen.

### Neues Mini-Spiel einbauen
`reg("id", {...})` mit:
- `title`, `icon`, `cat` (`reflex`/`wissen`/`strategie`/`arcade`), optional `only2` (nur 1 gegen 1), `rule` (eine Zeile), `better` (`"high"`/`"low"`), `award {key, title, fmt}` für den Abend-Titel
- `start(ids)` → Spieldaten `d` (muss JSON sein, wird gespeichert). `d.end` = Spielende (Host-Zeit, `FAR` = offen)
- optional `nextAt(d)` + `step(d, ids)` für Zwischenschritte (Fragen, Signale); am Ende `d.end = Date.now()`
- `msg(d, pid, m, ids)` → `true` bei Änderung; optional `move(d, pid, m)` für Dauer-Nachrichten `{t:"mv"}` (schneller Pfad); optional `done(d, ids)` (alle fertig → Runde endet nach 0,9 s)
- `score(d, ids)` → `{pid:{val, tb?, txt}}` (`val:null` = kein Ergebnis = letzter Platz), `stat(d, pid)` für Titel
- `host(d, ids)` → DOM; `phone(d, pid, now)` → Daten fürs Handy mit `key` (neuer Key = Ansicht neu aufbauen, sonst `upd`) und `left` (ms bis Ende)
- `draw(v, P)` → `{el, upd?(v), dispose?()}`; `P.send`, `P.snd` (Ton, nicht im Demo), `P.buzz` (Vibration), `P.pad(keypad)` für Tastatur
- `bot(d, pid, sk, mem, send, now)` für den Demo-Modus (`sk` = Können 0..1, `D(ms)` für Wartezeiten)

Zeitkritische Messungen (Reaktion, Zeitgefühl, Quiz-Tempo) macht das Handy selbst, damit die Funk-Verzögerung nicht zählt. Handy-Nachrichten tragen `r` (Rundennummer); veraltete werden ignoriert.

## Mini-Games (Einzelspiel)
Jedes Mini-Spiel lässt sich auch allein spielen: `arena.html?mini=<id>` (Startseite, Bereich „Mini-Games“ unter den Kacheln, Liste `MINI_GAMES` in `index.html` – ids müssen zur Registry passen). Gleiche Engine, nur ohne Herzen, Geister und Finale (`S.mini`, Konstante `MINI`):
- Lobby: nur „Wie oft spielen?“ 3×/5×/8×/12× (`S.cfg.rounds`, Standard 5), keine Spielauswahl.
- Jedes Spiel gibt Punkte nach Platz (`S.pts`, pro Spiel in `res.pts`): schlechtester Platz 0 (auch bei Gleichstand), jeder Platz darüber +1, kein Ergebnis = 0. Zu zweit: Sieg = 1 Punkt.
- `only2`-Spiele (Puck-Duell) mit mehr als 2 Personen: je Spiel die zwei, die am wenigsten gespielt haben (`st(pid).played`), die anderen schauen zu.
- Nach `S.cfg.rounds` Spielen Siegerehrung mit `PartyFX.podium` (Punkte), Titel des Mini-Spiels, Revanche.
- Wer mittendrin beitritt, steigt mit 0 Punkten ein.
- Speicher `ar-mini-v1` / `ar-mini-v1-demo` (enthält `mini`; ein anderer Spielstand wird auf der Startseite nicht angeboten). Gleicher Raum-Präfix `arena-xmas-`.
- Abend-Pass: `game:"minigames"`, `light:true`.

## Abend-Titel
Pro gespieltem Mini-Spiel der beste Einzelwert (Reaktionskönig, Rechenmaschine, Besserwisser, Farbauge, Uhrwerk, Scharfschütze, Schätzmeister, Elefantengedächtnis, Auktionator, Einzelgänger, Landvermesser, Puck-Profi), dazu „Rundenkönig“ (meiste Rundensiege) und „Comeback des Abends“ (war Geist oder bei 1 Herz – ab 3 Startherzen – und steht im Finale; zu zweit: lag hinten und hat gewonnen).

## Abend-Pass
Bei der Champion-Show einmal pro Match (`S.reported`), **nicht im Demo-Modus**:
`window.AbendPass && AbendPass.report({game:"arena", title:"Arena", ranking:[{name, rank, points}], duel})` – `points` = Rundensiege. Fehlt `abend-pass.js`, passiert nichts.

## Speicher und Namensräume
- localStorage `ar-host-v1` (Host-Stand, Neuladen setzt fort), `ar-host-v1-demo`, `ar-pid`, `ar-name` (im Tab-Testmodus in sessionStorage), `ar-seen` / `ar-seen-demo` (schon gestellte Quiz- und Schätzfragen über Matches hinweg)
- BroadcastChannel `ar-<CODE>` (nur `?local=1`), Raum-Präfix `arena-xmas-` (in `relay/worker.js` → `PREFIXES` als `"arena"`)

## Testen
- `python3 tests/e2e_arena.py` (startet selbst `http.server` auf 8105): jedes Mini-Spiel einmal mit 4 Bots, die neuen Spiele mit 4 (Puck-Duell im Finale) und mit 2 Bots (Bilder `ar_4*`), Finalplan, ganzes Match mit 4 bis zum Champion, Duell zu zweit mit Sudden Death, `?local=1` mit 2 Tabs inkl. Frühstart und Neuladen des Hosts. Bilder in `tests/screenshots/ar_*.png`.
- `?speed=N` (1–20) beschleunigt alle Host-Zeiten – nur für Tests gedacht.
- Demo: „Demo ohne Handys“ (4 Bots unterschiedlich stark) und „Demo zu zweit“; „Bots: an/aus“, „Weiter“ beendet auch ein laufendes Mini-Spiel.
