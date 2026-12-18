# CLAUDE.md – Trust Me Baby! / Spieleabend

Ausführliche Übergabe: siehe `README.md`. Diese Datei ist die Kurzfassung.

## Projekt
Web-App für Marcos Weihnachts-Spieleabend. Laptop am Beamer = Host und Spielzentrale, jede Person spielt mit dem eigenen Handy (Beitritt per QR-Code). Startseite „Spieleabend“ mit Spiel 1 „Trust Me Baby!“ (Bluffspiel à la „Nobody is perfect“), weitere Spiele folgen. Sprache der Oberfläche: Deutsch.

## Stack
- `index.html` (App) + `terms.js` (Begriffe als `window.TERMS`), Vanilla JS, kein Build-Schritt, kein Framework.
- Verbindung über `relay.js` und den eigenen Relay-Server (siehe `docs/relay.md`, ersetzt PeerJS), qrcode-generator 1.4.4 per CDN.
- Kein Backend. Der Laptop ist autoritativ und speichert den Spielstand in localStorage.

## Spielregeln (nicht ohne Rücksprache ändern)
- Jeder spielt allein, keine Teams. 2–10 Personen; ab 3 das normale Spiel, mit genau 2 Verbundenen beim Rundenstart automatisch das **Duell** (`S.cur.duel`).
- Reihum liest eine Person vor; nur sie sieht die Wahrheit auf ihrem Handy. Die Frage steht sofort am Beamer und auf allen Handys, es gibt keinen „Vorgelesen“-Knopf.
- Alle anderen tippen Bluffs, sobald die Runde startet. Schließen: automatisch, wenn alle abgegeben haben, oder per Button „Schreiben beenden“ bzw. „Timer starten (30 s)“; beim Abstimmen „Jetzt auflösen“. Kein festes Zeitlimit.
- Antworttexte sieht beim Abstimmen **nur die Vorleserin** (auf dem Handy, mit Farbname und kleinem „✓ wahr“). Beamer und alle anderen Handys zeigen nur Farbfelder mit Buchstabe und Farbname (`COLOR_NAMES`), damit niemand Bluffs am Schreibstil oder an Tippfehlern erkennt. Abstimmen geht sofort, ändern bis alle gewählt haben. Eigene Antwort ist nicht wählbar.
- Die Vorleserin kann beim Vorlesen eine Antwort antippen, dann leuchtet die Farbe am Beamer (`S.cur.point`, Nachricht `point`). Erst die Auflösung zeigt alle Texte.
- Punkte: +1 für richtige Wahl, +1 pro Stimme auf den eigenen Bluff, +3 für die Vorleserin, wenn niemand die Wahrheit findet.
- Spiellänge in der Lobby (`S.goal`): jede Person liest 1×/2×/3× (`mode:"rounds"`, Rundenzahl `S.goal.total` wird beim Start aus der Lobby festgelegt), Punkteziel 10/15/20 (`mode:"points"`, geprüft nach jeder Auflösung) oder Endlos (`mode:"none"`, Standard für alte Spielstände). Standard für neue Spiele: 2× vorlesen.
- Finalrunde (nur Rundenmodus, Schalter `S.goal.double`, Standard an): alle Punkte ×2 (`S.cur.mult`), angekündigt mit großer Ansage-Karte „Finalrunde! Doppelte Punkte!“.
- Spielende: nach der letzten Auflösung „Zur Siegerehrung“ → Phase `final` (`S.final = {at, ranking, awards, rounds}`). Beamer: Fortschrittsbalken, Podest (3., 2., 1.), Konfetti, Titel. Handys warten `FINALE_MS` und zeigen dann Sieg (Glückwunsch-Fenster), Mittelfeld (Fehlermeldung) oder letzten Platz (Bluescreen). „Spiel beenden“ in der Werkzeugleiste beendet nach einer Auflösung vorzeitig. „Neues Spiel mit denselben Leuten“ setzt Punkte und Titel zurück, `S.used` bleibt.
- Titel (`S.stats[pid]` = `fooled`/`found`/`fell`/`poker`): Bester Lügner, Spürnase, Leichtgläubig, Pokerface (Vorleserin, bei der niemand die Wahrheit fand). Gleichstand = mehrere Namen.
- Duell: Die Vorleserin sieht die Wahrheit und schreibt den einzigen Bluff, die andere Person wartet. Dazu kommen 2 Lockvögel = echte Antworten anderer Begriffe (`pickDecoys`: gleicher Fragenanfang, dann gleiche Kategorie, bevorzugt schon gespielte; ungespielte landen danach in `S.used`). Abstimmen wie sonst (nur Farben). Punkte: +2 richtig geraten, +2 für die Vorleserin, wenn ihr Bluff gewählt wird, +1 bei einem Lockvogel. Rollen wechseln jede Runde.
- Gespielte Begriffe wiederholen sich nicht (`S.used`).

## Begriffe
- Alle Antworten müssen wahr und belegbar sein. Lieber weglassen als unsicher.
- Kategorien: Seltenes Wort, Geschichte, Ereignis, Brauch, Vergessener Beruf, Fachbegriff, Erfindung (nur ca. 10–12 insgesamt, als Warum-Frage).
- Keine Orte, keine Tiere. Nichts aus dem Originalspiel übernehmen.
- Ziel: mindestens 500. Aktuell 172 in `terms.js`, `check_terms.py` verlangt mindestens 100 und prüft auch doppelte Antworten.
- Jeder Eintrag: `id`, `cat`, `q`, `a`, `src` (Quellen-URL). JSON-Schreibweise beibehalten, Prüfung mit `python3 tests/check_terms.py` (`--strict` verlangt Quellen).

## Wichtige Invarianten
- Werte von Spielenden (Namen, Bluffs) nie als HTML einsetzen. `h()` setzt Kinder immer als Textknoten.
- Das Handy rendert nur neu, wenn sich seine Ansicht ändert (sonst gehen Eingaben verloren).
- Begriff-`id`s sind dauerhaft, weil `S.used` sie speichert.
- Phasen: `lobby` → (`write` → `vote` → `reveal`)× → `final`. Ablauf pro Runde: `write` (Frage vorlesen + Bluffs schreiben) → `vote` (Vorleserin liest alle Antworten vor, die anderen tippen eine Farbe) → `reveal`. Die früheren Felder `asked`/`readOut` gibt es nicht mehr; stehen sie in einem alten Spielstand, werden sie ignoriert.
- Antworttexte nie in `viewFor()` für Nicht-Vorlesende oder in `hostVote()` ausgeben.
- Beamer zeigt immer oben die Jetzt-Zeile (`nowLine()`), nur zum Rundenstart kurz eine Ansage-Karte „Name liest vor“ (`.ansage`, pointer-events:none). Abstimmung und Auflösung bekommen bewusst keine Karte, keine Pop-ups, die nur erzählen, was der Bildschirm schon zeigt. Wer nichts zu tun hat, bekommt am Handy `waitShell()` statt Bedienelementen.
- Demo-Modus und Tab-Testmodus (`?local=1`) müssen weiter funktionieren. Demo speichert unter eigenem Schlüssel. `index.html?demo=2` startet die Demo mit zwei Handys (Duell), Link auch im Demo-Kopf.
- Töne: `fx(name)` ruft `PartyFX.sfx(name)`, wenn `party-fx.js` geladen ist, sonst ein paar lokale Pieptöne (`win`, `double`).
- Speicher-Schlüssel `tmb-host-v1` nur mit Migration ändern, sonst ist ein laufender Spielstand weg. Neue Felder (`goal`, `stats`, `startRound`, `final`) ergänzt `hostStart()` bei alten Spielständen. Runde im aktuellen Spiel = `mr()` = `S.round - S.startRound`.

## Testen
- Schnell: `index.html` öffnen → „Demo ohne Handys“.
- Begriffe: `python3 tests/check_terms.py`
- Automatisch: `python3 tests/e2e_demo.py` und `python3 tests/e2e_tabs.py` (Playwright).
- Offen: echter Test mit Handys über den Relay-Server.

## Deploy
Statisch über HTTPS (Netlify, GitHub Pages, Vercel, Cloudflare Pages). `index.html` und `terms.js` immer zusammen hochladen.
