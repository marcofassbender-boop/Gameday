# Product-Roadmap Spieleabend (PO, Stand 16.12.2026)

## Ausgangslage (Bewertung vor Runde 1: 3,0 / 5)
| Spiel | 1v1 | Inhalt/Varianz | Gamification | Sieg/Niederlage | Ton |
|---|---|---|---|---|---|
| Trust Me Baby | nein | 21 Begriffe | Punkte | **kein Spielende** | – |
| Schiffe versenken | ja | fest 20×20, keine Optionen | Joker | Banner | – |
| Farbenrausch | halb | endlos generiert, 2 Optionen | Punkte | Liste | – |
| Besserwisser | nein | ~1.100 Fragen | Punkte, Tempo egal | Podest-Show | – |
| Plätzchenjagd | nein | **1 Labyrinth** | Ketten, Bestenliste | Game Over | – |
| Blitzrechner | ja | endlos | Punkte | Liste | – |
| Pixelpuck | ja | 3 Modi, Power-ups | Serie, Abend-Tabelle | Animation | ja |
| Hinweis-Ratespiel | ja | 200 Rätsel | Frühraten | statisches Podest | ja |

Kernprobleme: 6 von 8 Spielen stumm, kaum echte Duelle, keine Spielübergreifende Motivation, Verlierer bekommen keine Emotion, dünne Inhalte bei TMB und Plätzchenjagd, kein Battle Royale.

## Entscheidungen mit Marco
- Kein fester Termin. Gruppe 4–6 Personen.
- **Pflicht: Jedes Spiel (und die Arena) bleibt zu zweit voll spielbar und macht zu zweit Spaß.** Trust Me Baby bekommt dafür einen Duell-Modus.
- Battle Royale als **neue Arena-Seite** (ein Raum, Mini-Spiel-Runden, Leben/K.-o., Finale 1 gegen 1).
- Neue Raum-Präfixe in `relay/worker.js` erlaubt, Marco deployt selbst.

## Runde 1: Tiefe, Duelle, Inhalte (parallel, getrennte Dateien)
1. **FX-Kern + Quiz/Rechnen:** `party-fx.js` (Töne, Konfetti, Sieg-/Niederlage-Screens am Handy, Combo-/Serien-Einblendung, Podest). Besserwisser: Tempo-Bonus, Serien, Duell-Modus 1v1 mit Lebensbalken. Blitzrechner: Serien-Multiplikator, Tauziehen-Duell 1v1, Podest.
2. **Trust Me Baby:** Spielende (Rundenzahl / Punkteziel) mit Siegerehrung, ≥ 80 Begriffe, Sonderrunden.
3. **Schiffe versenken:** Schnellmodus 10×10 / 14×14, Best-of-3-Serie, Lobby-Optionen, Sieg/Niederlage am Handy.
4. **Plätzchenjagd:** mehrere Labyrinthe, Versus-Modus 1v1 (klarer Sieger), Spieler-gegen-Spieler-Power-ups.
5. **Farbenrausch + Hinweis-Ratespiel:** Finalrunde mit doppelten Punkten, Risiko-Einsätze, Serien, bewegte Siegerehrung.

## Runde 2: Arena (Battle Royale) und Abend-Pass
Entscheidungen Marco (16.12.): Leben statt Rauswurf (3 Herzen, Ausgeschiedene spielen als Geist weiter). Mini-Spiele: Kurzfassungen der vorhandenen Spiele **und** neue Spiele mit Arcade-Charakter oder Strategie, **keine reinen Glücksspiele**. Abend-Pass mit Abend-Champion auf der Startseite: ja.

- `arena.html`: Lobby → Mini-Spiele (Rechenduell, Quiz-Blitz, Farb-Schuss, Reaktion, Pixelpuck-Duell …) → Leben verlieren → Finale 1v1 → Champion-Show.
- Abend-Pass: spielübergreifendes Profil (Namensraum `sa-…`), XP, Abzeichen, Abend-Champion auf der Startseite.
- FX-Kern in alle übrigen Spiele (Pixelpuck-Ansagen: Zu-Null, Comeback).
- Startseite: neue Kacheln, Arena prominent.

## Runde 3: Bewertung, Feinschliff, Gesamttest
Zielbewertung: ≥ 4,3 / 5.

## Bewertung nach Runde 1 (16.12.): 3,7 / 5
Alle 10 Testreihen grün (eigener Lauf). Geliefert: party-fx.js; Duelle in Besserwisser (K.O. mit HP), Blitzrechner (Tauziehen), Farbenrausch (Farbgedächtnis), Hinweis (Duell bis 30), Trust Me Baby (Duell mit Lockvögeln), Plätzchenjagd (Versus), Schiffe (Blitz 10×10, Best of 3, Radar). Jedes Spiel hat jetzt ein echtes Ende mit Sieg/Niederlage am Handy, Serien/Boni, 111 Begriffe, 250 Rätsel, 5 Labyrinthe.
Noch offen: Arena, spielübergreifende Motivation (Abend-Pass), Pixelpuck-Ansagen (Zu-Null, Comeback), Sounds noch nicht mit echten Ohren geprüft, kein Test über den echten Relay, kleine Überlappungen (Besserwisser K.O.-Banner, Plätzchenjagd KLAU-Text, TMB-Finale unter 1000 px Höhe).

## Bewertung nach Runde 2 (17.12.): 4,1 / 5
Geliefert: Arena (8 Mini-Spiele, Herzen, Geister mit Wiederauferstehung, Finale, Duell zu zweit), Abend-Pass (13 Abzeichen, 9 Level, Abend-Tabelle, Champion-Show, alle 9 Spiele melden), Arena-Kachel vorne, zwei Überlappungen behoben. Alle Testreihen grün (laut Agenten).
Offen für Runde 3: Arena hat kaum Strategie-Spiele (nur Reflex/Wissen), kein Pixelpuck-Duell in der Arena, Pixelpuck ohne Ansagen, Champion-Show lässt Startseite durchscheinen, TMB-Finale unter 1000 px, Test über echten Relay fehlt, Töne nie mit Ohren geprüft.

## Abschlussbewertung nach Runde 3 (18.12.): 4,4 / 5 – Ziel erreicht
Kompletter eigener Testlauf: 13 Testreihen + Unit-Tests grün, inkl. aller 9 Spiele über lokalen Relay (Beitritt, zu zweit, Neuverbindung, Laptop-Neuladen, 4 Handys).
Geliefert in Runde 3: Arena mit 12 Mini-Spielen (neu: Auktion, Einzelgänger, Revier, Puck-Duell), Finale aus drei Kategorien, 168 Quiz- / 95 Schätzfragen; Pixelpuck-Ansagen; Relay-Fix (toter Laptop-Tab wird nach 20 s abgelöst); Hinweis-Fix (verspätete Tipps); Champion-Show deckend; TMB-Finale für 1280×720; 172 Begriffe, 1.161 Besserwisser-Fragen.
Was nur Marco prüfen kann: Töne mit echten Ohren, Bedienung mit echten Handys, Spieldauer der Arena in echter Runde.
Restliste (klein): Farbenrausch-Endbildschirm bei Komplett-Gleichstand auf 1280×720; Puck-Duell wird langsamer, wenn der Beamer-Tab im Hintergrund ist; Schätzfragen nur aus dem Gedächtnis geprüft.
