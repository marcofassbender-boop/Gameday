# Abend-Pass (`abend-pass.js`)

Spielübergreifende Wertung für den ganzen Spieleabend: Abend-Punkte, Level, Abzeichen und der **Abend-Champion** auf der Startseite. Alle Spiele laufen am selben Laptop im selben Browser (gleiche Herkunft), deshalb schreibt der Host jedes Spiels in denselben localStorage. Keine Abhängigkeiten, kein Build. Nutzt `PartyFX` für Töne, wenn es geladen ist.

```html
<script src="abend-pass.js"></script>
```

Namen werden nur per `textContent` eingesetzt, nie als HTML.

## Speicher (Namensraum `sa-…`)
| Schlüssel | Inhalt |
|---|---|
| `sa-abend` | Der echte Abend: `{v:1, started, games:[{key, game, title, at, duel, light, ranking:[{name, key, rank, points, pts}]}]}` |
| `sa-abend-demo` | Dasselbe für Demo-Modus und Tab-Testmodus. Demo-Ergebnisse landen **nie** in `sa-abend`. |

Alles Weitere (Punkte, Level, Abzeichen, Platz) wird bei jedem Lesen aus `games` berechnet. „Neuer Abend“ auf der Startseite löscht `sa-abend` (mit Rückfrage), die Demo-Tabelle bleibt.

**Demo erkennen:** `demo:true` im Aufruf, oder die Seite hat `?demo…` / `?local…` in der Adresse, oder (wenn `demo` fehlt) die globale `let DEMO`-Variable des Spiels ist `true`. `demo:false` gilt nur ohne `?local`/`?demo` in der Adresse.

## API
### `AbendPass.report(o)` → Ergebnis oder `null`
Vom **Host** eines Spiels einmal pro beendetem Spiel aufrufen.

| Feld | Bedeutung |
|---|---|
| `game` | Kennung: `tmb`, `schiffe`, `farbenrausch`, `besserwisser`, `plaetzchenjagd`, `blitzrechner`, `pixelpuck`, `hinweisraten`, `arena`, `minigames` (neue Spiele: eigene Kennung) |
| `title` | Anzeigename |
| `ranking` | `[{name, rank, points}]`. `rank` 1 = Sieg, Gleichstand = gleicher Rang. Fehlt `rank`, wird er aus `points` abgeleitet. Gleiche Namen (ohne Groß-/Kleinschreibung und Leerzeichen am Rand) = dieselbe Person. |
| `duel` | `true` = Duell-Wertung. Bei genau 2 Personen automatisch, außer `duel:false`. |
| `key` | Empfohlen: eindeutig für dieses Spielende (z. B. `S.code + "|" + S.overAt`). Gleicher key = Doppelmeldung, zählt nicht (Neuladen des Endbildschirms, Neuzeichnen). Ohne key gilt dasselbe Ergebnis im selben Spiel binnen 30 Minuten als Doppelmeldung. |
| `demo` | siehe oben |
| `light` | Kleines Einzelergebnis (Pixelpuck-Match): Sieg 3, Niederlage 1, zählt nicht als „Spiel“ |
| `overlay` | `true` oder `{delay, ms, within, when}`: zeigt danach die Karte am Beamer (siehe `overlay`). `when()` wird beim Anzeigen geprüft, z. B. `() => S.phase === "over"`, damit die Karte nicht im nächsten Spiel auftaucht. |

Ergebnis: `{ok, game, title, demo, key, duel, leader, deltas:[{name, rank, points, total, place, placeBefore, level, title, levelUp, newBadges:[{id, icon, name, desc}]}], lines:[{k, text, icon?}]}`. Doppelmeldung: `{duplicate:true, …}`. Außerdem wird das Fenster-Ereignis `abendpass` mit dem Ergebnis ausgelöst.

### `AbendPass.overlay(within?, result?, {ms?})`
Kleine Karte unten links am Beamer: „+10 Abend-Punkte · Anna“, „Anna jetzt Platz 1 im Abend“, „Neues Abzeichen: Seriensieger · Anna“, Level-Aufstiege. Verschwindet nach 8 s, fängt keine Klicks ab, liegt bewusst in der Ecke, damit der eigene Ergebnistext des Spiels frei bleibt (erlaubt nach CLAUDE.md: Ereignis, das man sonst nicht sieht). Ohne `result` = letztes Ergebnis dieser Seite.

### Lesen
- `AbendPass.table({demo?})` → sortierte Liste `[{name, place, points, games, matches, wins, duelWins, best:{game:rang}, badges:[id], xp, level, title, label, next}]`
- `AbendPass.data({demo?})` → Rohdaten, `AbendPass.reset({demo?})` (= `clear`) löscht den Abend
- `AbendPass.badge(id)`, `AbendPass.BADGES`, `AbendPass.LEVELS`, `AbendPass.levelOf(xp)`, `AbendPass.pointsFor(rank, n, duel, light)`, `AbendPass.normName(name)`, `AbendPass.storageKey(demo)`

## Punkte
| Fall | Punkte |
|---|---|
| Gruppe (ab 3) | Platz 1: 10 (+1 je Person über 3, höchstens 14) · Platz 2: 6 · Platz 3: 4 · sonst 2 |
| Duell (2 Personen) | Sieg 8 · Niederlage 3 (Gleichstand auf Platz 1: beide 8) |
| `light` (Pixelpuck-Match) | Sieg 3 · Niederlage 1 |
| allein gespielt | 2 |

XP = Abend-Punkte + 5 je Spiel + 2 je Pixelpuck-Match + 10 je Abzeichen. Level: 1 Couchkartoffel (0), 2 Plätzchenkrümel (15), 3 Partylöwe (40), 4 Glühwein-Gladiator (75), 5 Spielfuchs (120), 6 Rentier-Rakete (175), 7 Lametta-Legende (240), 8 Weihnachts-Titan (320), 9 Abend-Gottheit (410). Anzeige „Level 3 · Partylöwe“.

Abend-Tabelle: sortiert nach Abend-Punkten, dann Siegen, dann XP.

## Abzeichen
| | Name | Bedingung |
|---|---|---|
| 🧊 | Eisbrecher | erstes Spiel des Abends gewonnen |
| 🎪 | Allrounder | 5 verschiedene Spiele gespielt |
| 🎩 | Tausendsassa | 3 verschiedene Spiele gewonnen |
| 🔥 | Seriensieger | 3 Spiele hintereinander gewonnen (ohne Pixelpuck-Matches) |
| ⚔️ | Duellant | 3 Duelle gewonnen (Pixelpuck-Duelle zählen) |
| 🦅 | Comeback-Kid | gewonnen direkt nach einem letzten Platz (Runde ab 3 Personen) |
| 🛋️ | Stammgast | 10 Spiele |
| 🥈 | Ewige Silbermedaille | 3-mal Platz 2 |
| 🏮 | Rote Laterne | 3-mal Letzte(r) in einer Runde ab 3 Personen |
| 👑 | Besserwisser-Krone | Besserwisser gewonnen |
| 🏟️ | Arena-Champion | Arena gewonnen |
| 🧮 | Taschenrechner auf Beinen | Blitzrechner gewonnen |
| ⚓ | Admiral | Schiffe versenken gewonnen |

## Was die Spiele melden
| Spiel | Wann | Wertung |
|---|---|---|
| Trust Me Baby (`index.html`) | `finishGame()` (Phase `final`) | Plätze nach Punkten, zu zweit Duell; Karte nach der Podest-Show |
| Schiffe versenken | letzter Schuss eines Einzelspiels bzw. wenn die Best-of-Serie entschieden ist | Duell, Seriensieger = Sieg |
| Farbenrausch | `nextRound()` → `over` | Plätze nach Punkten; Team-Edition: jedes Teammitglied bekommt den Team-Platz; Duell-Modus = Duell |
| Besserwisser | `hostOver()` (key `S.overAt`) | klassisch nach Punkten, Duell: K.O.-/Zeit-Sieger gegen Verlierer (Zuschauer zählen nicht) |
| Plätzchenjagd | `saveBest()` bei Game over | klassisch und Versus nach Punkten, Versus zu zweit = Duell |
| Blitzrechner | `hostOver()` (key `S.overAt`) | klassisch nach Punkten, Tauziehen = Duell |
| Pixelpuck | `endMatch()` | jedes Match `light`, nur mit mindestens 2 echten Personen (keine Bots) und unterschiedlichem Ergebnis; Karte nur bei neuem Abzeichen/Level |
| Hinweis-Ratespiel | `hostOver()` (key `S.overAt`) | nach Punkten, fester Quizmaster zählt nicht |
| Arena | Champion-Show | Aufruf ohne key; Doppelmeldungen fängt das 30-Minuten-Fenster ab |
| Mini-Games (`arena.html?mini=<id>`) | Siegerehrung | `game:"minigames"`, Titel „Mini-Game: <Name>“, immer `light` (Sieg 3, sonst 1), nicht im Demo-Modus |

Neue Spiele müssen am Spielende `AbendPass.report` aufrufen (einmal, mit `key`, `demo:DEMO`).

## Startseite
Panel „Abend-Tabelle“ über den Kacheln: Platz, Name, Level mit XP-Balken, Abzeichen als Symbole (Tooltip mit Name und Bedingung), Spiele/Siege, Abend-Punkte. Knöpfe „👑 Abend-Champion küren“ (Show: Podest 3 → 2 → 1 aus PartyFX, Konfetti, Fanfare, dann Champion mit „Titel der Nacht“ und Rückblick aller Abzeichen; Escape oder Knopf schließt) und „Neuer Abend“. `index.html?abend=demo` zeigt die Demo-Tabelle. PartyFX wird erst für die Show nachgeladen, damit Trust Me Baby unverändert bleibt. Die Tabelle aktualisiert sich, wenn ein anderer Tab ein Ergebnis meldet.

## Test
`python3 tests/e2e_abend_pass.py` (Server auf `localhost:8000`).
