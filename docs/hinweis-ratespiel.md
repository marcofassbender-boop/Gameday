# Hinweis-Ratespiel

Gesucht ist eine Person, ein Ort, ein Begriff oder ein Gegenstand. Am Beamer erscheinen nacheinander 7 Hinweise, vom schwersten zum leichtesten. Wer zuerst richtig liegt, bekommt **8 − Hinweisnummer** Punkte (Hinweis 1 = 7, Hinweis 7 = 1). Wer falsch liegt, ist für dieses Rätsel raus.

## Dateien
| Datei | Inhalt |
|---|---|
| `hinweis-ratespiel.html` | Das ganze Spiel: Host (Beamer), Handy, Demo, Antwortprüfung (`<script id="pruefung">`) |
| `raetsel-katalog.json` | Der Katalog, wird per `fetch` geladen (Seite muss über HTTP laufen, nicht als `file://`) |
| `assets/raetsel/<id>.jpg` | Bilder für Bild-Hinweise, Quellen in `assets/raetsel/QUELLEN.md` |
| `tests/unit_hinweis_ratespiel.mjs` | Unit-Tests der Antwortprüfung: `node tests/unit_hinweis_ratespiel.mjs` |
| `tests/e2e_hinweis_ratespiel.py` | Beide Modi mit simulierten Handys, Tab-Testmodus, Neuladen, Quizmaster weg |

## Katalogformat
```json
{ "version": 1, "kategorien": ["Musik", "…"],
  "raetsel": [{ "id": "musik-001", "kategorie": "Musik", "schwierigkeit": "mittel",
    "loesung": "Red Hot Chili Peppers", "alternativen": ["RHCP"],
    "bild": "assets/raetsel/musik-001.jpg", "bildquelle": "Bild: … · CC BY-SA 2.0 · Wikimedia Commons",
    "hinweise": [{ "nr": 1, "typ": "fakt", "text": "…", "stichwort": "Floh" }, …7 Stück] }] }
```
- `typ`: `fakt`, `zitat`, `bild`, `emoji`. `text` steht am Beamer, `stichwort` auf den Handys.
- `bild`/`bildquelle` gehören zum Rätsel (höchstens ein Bild-Hinweis je Rätsel). Fehlt die Datei, zeigt der Beamer den `text` als normalen Hinweis.
- Beim Laden wird geprüft: Pflichtfelder, genau 7 Hinweise, gültiger Typ, eindeutige ID. Fehlerhafte Rätsel werden übersprungen und mit Grund in der Konsole gemeldet.
- Neue Rätsel einfach hinten anhängen. IDs nicht ändern, sonst stimmt der Verlauf (`hr-seen`) nicht mehr.

## Antwortprüfung (Modus „Alle spielen“)
1. Kleinbuchstaben, trimmen; ä→ae, ö→oe, ü→ue, ß→ss; Akzente weg
2. Satzzeichen, Bindestriche, Apostrophe, Punkte weg; Leerzeichen zusammenfassen
3. Führenden Artikel entfernen (der, die, das, ein, eine, the, la, le, el)
4. Levenshtein gegen Lösung und alle Alternativen. Toleranz nach Länge der Lösung: bis 4 Zeichen 0, 5–8 Zeichen 1, ab 9 Zeichen 2. Leerzeichen zählen nicht als Fehler („AC DC“ = „ACDC“).

Ergebnis: **richtig** (innerhalb der Toleranz), **knapp** (genau 1 Fehler mehr als erlaubt: „Fast! Prüf mal die Schreibweise.“, höchstens 2× pro Person und Rätsel, danach zählt knapp als falsch), sonst **falsch** (raus).
Abweichung vom Briefing, bewusst: Bei Lösungen bis 4 Zeichen gibt es kein „Fast!“, weil sonst ein Ein-Buchstaben-Fehler fast die ganze Lösung verrät („Ron“ bei „Rom“ ist einfach falsch).

## Modus „Quizmaster“
- Fest (eine Person, nicht in der Rangliste) oder reihum (wer am seltensten dran war, ist es; bei Gleichstand der Nächste in der Reihenfolge; in der eigenen Runde keine Punkte).
- Reihum: Gesamtzahl = Spieler × Runden pro Person, wird bei Beitritt/Entfernen neu berechnet (`S.played + Summe der offenen Quizmaster-Runden`).
- Buzzer: Es zählt der erste, der beim Host ankommt. Countdown pausiert (`cur.left` hält die Restzeit), ✓ gibt die Punkte des aktuellen Hinweises, ✗ wirft raus und lässt den Countdown weiterlaufen.
- Quizmaster offline (9 s ohne Ping): Rätsel pausiert, Beamer bietet „Warten“ oder „Rätsel überspringen“. Kommt er zurück, läuft es weiter.

## Ablauf und Spielende
- Rätsel endet bei richtiger Antwort, wenn alle Rater raus sind, nach Ablauf von Hinweis 7, beim Überspringen oder wenn weniger als 2 Rater verbunden sind („Zu wenige Spieler“). Nur die ersten drei zählen als gespieltes Rätsel.
- Spiellänge: bis 25/50/100 Punkte oder 5/10/20 Rätsel; bei Quizmaster reihum Runden pro Person (1–4). Das Spiel endet nach der Auflösung, wenn die Länge erreicht ist.
- Einstellungen (Menüleiste „Einstellungen“) lassen sich zwischen zwei Rätseln ändern, der Punktestand bleibt.
- Verlauf: gezogene IDs landen sofort in `hr-seen`. Sind alle Rätsel der aktiven Kategorien gespielt, werden deren IDs aus dem Verlauf gelöscht, der Beamer zeigt kurz einen Hinweis. Zurücksetzen in den Einstellungen.
- Spätere Beitritte: mit 0 Punkten, im laufenden Rätsel erst ab dem nächsten (`cur.out[pid] = "late"`). Doppelte Namen bekommen eine Zahl („Lisa 2“).
- Neuladen: Handy behält `hr-pid`/`hr-name` und bekommt vom Host den aktuellen Stand (auch „raus“).

## Look
Color Blocking im Stil der 70er/80er, analog gedacht (Plakat, Siebdruck, Papier), mit digitalen Fenstern als Zitat. Kobaltblauer Schreibtisch mit großen Farbblöcken (Regenbogen-Halbkreis, gestreifte Sonne, Pillen in Pink und Rot), feines Papierkorn über allem (`body::after`). Kein Grau: Farben Tomatenrot, Sonnengelb, Pink, Mint, Orange, Himmelblau, Lila auf Creme, Konturen und Schatten in Tintenblau (`--ink`). Schaltflächen dunkelblau (`--navy`), der Hauptknopf jeder Ansicht (`data-enter` oder Klasse `red`) rot. Schriften: Shrikhand (Titel, Lösung, „ist dran!“), Bricolage Grotesque (Hinweise, Text), Space Mono (Labels, Zahlen). Titelleisten-Farben: Rot (Lobby), Himmelblau (Rätsel läuft), Gelb (Buzzer, Siegerehrung), Grün (Auflösung). Kein `arcade.css`/`arcade.js`. Sounds über WebAudio nur am Laptop, Schalter „Ton“ in der Menüleiste.
