# CLAUDE.md – Trust Me Baby! / Spieleabend

Ausführliche Übergabe: siehe `README.md`. Diese Datei ist die Kurzfassung.

## Projekt
Web-App für Marcos Weihnachts-Spieleabend. Laptop am Beamer = Host und Spielzentrale, jede Person spielt mit dem eigenen Handy (Beitritt per QR-Code). Startseite „Spieleabend“ mit Spiel 1 „Trust Me Baby!“ (Bluffspiel à la „Nobody is perfect“), weitere Spiele folgen. Sprache der Oberfläche: Deutsch.

## Stack
- `index.html` (App) + `terms.js` (Begriffe als `window.TERMS`), Vanilla JS, kein Build-Schritt, kein Framework.
- Verbindung über `relay.js` und den eigenen Relay-Server (siehe `docs/relay.md`, ersetzt PeerJS), qrcode-generator 1.4.4 per CDN.
- Kein Backend. Der Laptop ist autoritativ und speichert den Spielstand in localStorage.

## Spielregeln (nicht ohne Rücksprache ändern)
- Jeder spielt allein, keine Teams. 3–10 Personen.
- Reihum liest eine Person vor; nur sie sieht die Wahrheit auf ihrem Handy. Die Frage steht sofort am Beamer und auf allen Handys, es gibt keinen „Vorgelesen“-Knopf.
- Alle anderen tippen Bluffs, sobald die Runde startet. Schließen: automatisch, wenn alle abgegeben haben, oder per Button „Schreiben beenden“ bzw. „Timer starten (30 s)“; beim Abstimmen „Jetzt auflösen“. Kein festes Zeitlimit.
- Antworttexte sieht beim Abstimmen **nur die Vorleserin** (auf dem Handy, mit Farbname und kleinem „✓ wahr“). Beamer und alle anderen Handys zeigen nur Farbfelder mit Buchstabe und Farbname (`COLOR_NAMES`), damit niemand Bluffs am Schreibstil oder an Tippfehlern erkennt. Abstimmen geht sofort, ändern bis alle gewählt haben. Eigene Antwort ist nicht wählbar.
- Die Vorleserin kann beim Vorlesen eine Antwort antippen, dann leuchtet die Farbe am Beamer (`S.cur.point`, Nachricht `point`). Erst die Auflösung zeigt alle Texte.
- Punkte: +1 für richtige Wahl, +1 pro Stimme auf den eigenen Bluff, +3 für die Vorleserin, wenn niemand die Wahrheit findet.
- Bis zu 100 Runden über mehrere Tage, gespielte Begriffe wiederholen sich nicht.

## Begriffe
- Alle Antworten müssen wahr und belegbar sein. Lieber weglassen als unsicher.
- Kategorien: Seltenes Wort, Geschichte, Ereignis, Brauch, Vergessener Beruf, Fachbegriff, Erfindung (nur ca. 10–12 insgesamt, als Warum-Frage).
- Keine Orte, keine Tiere. Nichts aus dem Originalspiel übernehmen.
- Ziel: mindestens 500. Aktuell 21 in `terms.js`.
- Jeder Eintrag: `id`, `cat`, `q`, `a`, `src` (Quellen-URL). JSON-Schreibweise beibehalten, Prüfung mit `python3 tests/check_terms.py` (`--strict` verlangt Quellen).

## Wichtige Invarianten
- Werte von Spielenden (Namen, Bluffs) nie als HTML einsetzen. `h()` setzt Kinder immer als Textknoten.
- Das Handy rendert nur neu, wenn sich seine Ansicht ändert (sonst gehen Eingaben verloren).
- Begriff-`id`s sind dauerhaft, weil `S.used` sie speichert.
- Ablauf pro Runde: `write` (Frage vorlesen + Bluffs schreiben) → `vote` (Vorleserin liest alle Antworten vor, die anderen tippen eine Farbe) → `reveal`. Die früheren Felder `asked`/`readOut` gibt es nicht mehr; stehen sie in einem alten Spielstand, werden sie ignoriert.
- Antworttexte nie in `viewFor()` für Nicht-Vorlesende oder in `hostVote()` ausgeben.
- Beamer zeigt immer oben die Jetzt-Zeile (`nowLine()`), nur zum Rundenstart kurz eine Ansage-Karte „Name liest vor“ (`.ansage`, pointer-events:none). Abstimmung und Auflösung bekommen bewusst keine Karte, keine Pop-ups, die nur erzählen, was der Bildschirm schon zeigt. Wer nichts zu tun hat, bekommt am Handy `waitShell()` statt Bedienelementen.
- Demo-Modus und Tab-Testmodus (`?local=1`) müssen weiter funktionieren. Demo speichert unter eigenem Schlüssel.
- Speicher-Schlüssel `tmb-host-v1` nur mit Migration ändern, sonst ist ein laufender Spielstand weg.

## Testen
- Schnell: `index.html` öffnen → „Demo ohne Handys“.
- Begriffe: `python3 tests/check_terms.py`
- Automatisch: `python3 tests/e2e_demo.py` und `python3 tests/e2e_tabs.py` (Playwright).
- Offen: echter Test mit Handys über den Relay-Server.

## Deploy
Statisch über HTTPS (Netlify, GitHub Pages, Vercel, Cloudflare Pages). `index.html` und `terms.js` immer zusammen hochladen.
