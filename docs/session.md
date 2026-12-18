# Session (Spieleabend-Ablauf)

Ein Abend, eine Anmeldung. Der Laptop führt durch den Abend, die Handys folgen automatisch.

## Ablauf am Beamer (`index.html`)
1. **Let the Games begin** → „Session starten“ (neuer Code, Raum `session-xmas-CODE`).
2. **Spieler registrieren**: großer QR-Code (`index.html?s=CODE`), Namen erscheinen live. „Weiter zur Lobby“, sobald mindestens eine Person da ist.
3. **Lobby**: Reiter **Turnier** (Arena) und **Einzelspiele** (alle anderen Spiele + Mini-Games). Darunter die Abend-Tabelle.
4. Ein Spiel wird mit `?session=1` geöffnet (`arena.html?session=1`, `arena.html?mini=quiz&session=1`, `index.html?tmb=1&session=1` …). Das Spiel macht gleich ein neues Spiel auf, die Handys springen hinein und sind ohne Namenseingabe angemeldet.
5. „← Alle Spiele“ / „Lobby“ führt zurück in die Lobby, die Handys springen mit.

Oben rechts (Lobby) bzw. als kleine aufklappbare Pille oben in der Mitte (in Spielen):
Spielerzahl mit Verbindungslampe, **+ Spieler** (QR-Code zum Nachmelden, Nachzügler landen direkt im laufenden Spiel), **Lobby**, **Session beenden** (Handys zeigen „Danke fürs Mitspielen!“, Abend-Tabelle bleibt).

Ohne Session: alte Übersicht mit Demos und „Weiterspielen“ unter `index.html?hub=1` (Link „Ohne Session“ auf der Startseite).

## Technik (`session.js`, `window.Session`)
- Eigener Relay-Raum mit Präfix `session` (in `relay/worker.js` → `PREFIXES`). **Nach dem Einbau einmal `cd relay && npx wrangler deploy`**, sonst lehnt der Server den Raum ab.
- Laptop-Zustand in localStorage `sa-session` (`{code, stage, players:[{id,name}], game:{file,code}|null}`), im Tab-Testmodus in sessionStorage. Jede Seite des Laptops (Startseite und jedes Spiel) öffnet den Session-Raum neu; der Relay-Schlüssel liegt in sessionStorage, deshalb klappt das Weiterreichen im selben Tab.
- Spiele: `Session.attachHost("<datei>.html", () => S && S.code)` meldet den Raum-Code des Spiels (wird alle 0,7 s geprüft, ändert sich z. B. nach „taken“). `Session.resume(saved)` übernimmt einen gespeicherten Spielstand nur, wenn er zum laufenden Session-Spiel gehört (Neuladen mitten im Spiel), sonst neues Spiel.
- Handy: `sa-pid`, `sa-name` (localStorage, im Tab-Testmodus sessionStorage), `sa-ended` = Code der zuletzt beendeten Session. Spiel-Controller werden mit `?join=X&s=CODE` geöffnet; `Session.phoneName()` füllt den Namen vor, `Session.followPhone()` hält eine zweite Verbindung zum Session-Raum und springt zum nächsten Spiel bzw. zurück zur Lobby.
- Nachrichten: Handy → Laptop `{t:"hello", name}` alle 3 s; Laptop → Handy `{t:"state", code, stage, game, players:[{name,on}], ended?}`.
- Wer den QR-Code eines Spiels statt der Session scannt, spielt wie bisher nur dieses eine Spiel mit.

## Testen
Tab-Testmodus: Laptop `index.html?local=1`, Handys in weiteren Tabs `index.html?s=CODE&local=1`. Spielwechsel über die Lobby; alle Handy-Tabs springen mit.
