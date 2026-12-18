# Trust Me Baby! – Übergabe

Stand: 16. Dezember 2026 · v0.3 (Spielende mit Siegerehrung, Duell zu zweit, 111 Begriffe)

Eine Web-App für den Weihnachts-Spieleabend. Ein Laptop hängt am Beamer und ist die Spielzentrale, jede Person spielt mit dem eigenen Handy. Die Handys treten per QR-Code bei. Es muss nichts installiert werden, alles läuft im Browser.

Die App ist als Sammlung von Mini-Spielen gedacht. Spiel 1 heißt **„Trust Me Baby!“**, weitere Spiele sollen später auf der Startseite dazukommen.

---

## 1. Inhalt dieses Ordners

| Datei | Zweck |
|---|---|
| `index.html` | Die komplette App: Startseite, Beamer-Ansicht, Handy-Ansicht, Demo-Modus. Ohne Build-Schritt. |
| `terms.js` | Die Begriffe (`window.TERMS`) mit Quellen. Wird von `index.html` geladen. |
| `tests/check_terms.py` | Prüft `terms.js` auf Format, doppelte ids, Kategorien und fehlende Quellen. |
| `README.md` | Diese Übergabe. |
| `CLAUDE.md` | Kurzfassung für Claude Code: Ziel, Regeln, Architektur, was nicht kaputtgehen darf. |
| `tests/e2e_demo.py` | Automatischer Durchlauf im Demo-Modus mit Playwright. |
| `tests/e2e_tabs.py` | Automatischer Durchlauf im Tab-Testmodus (Laptop + 3 Handy-Tabs). |
| `.gitignore` | Für ein Git-Repo. |

---

## 2. Das Spiel „Trust Me Baby!“

Ein Bluffspiel nach dem Prinzip von „Nobody is perfect“ bzw. „Balderdash“. Jeder spielt für sich allein, es gibt **keine Teams**.

### Ablauf einer Runde

1. **Wer ist dran?** Reihum ist eine Person die Vorleserin. Der Beamer zeigt „Anna liest die Frage vor, alle anderen erfinden eine Antwort“, die Kategorie und die Frage.
2. **Frage und Bluffen gleichzeitig:** Die Vorleserin liest die Frage laut vor, nur sie sieht die Wahrheit auf ihrem Handy. Die Frage steht auch auf allen anderen Handys, dort kann sofort eine erfundene Antwort eingetippt werden. Es gibt keinen Knopf „Frage vorgelesen“.
3. **Eingabe schließt**, wenn
   - alle abgegeben haben (automatisch), oder
   - jemand am Laptop „Schreiben beenden“ drückt (sofort; erst möglich, wenn mindestens eine Antwort da ist), oder
   - jemand am Laptop „Timer starten (30 s)“ drückt und der Countdown abläuft.
   Es gibt bewusst **kein festes Zeitlimit**.
4. **Vorlesen und Abstimmen:** Die Antworten werden gemischt und bekommen je eine Farbe mit Buchstabe (A–J, „Rot“, „Orange“ …). **Nur die Vorleserin sieht die Texte** auf ihrem Handy und liest sie Farbe für Farbe neutral vor („Orange: …“). Tippt sie eine Antwort an, leuchtet die Farbe am Beamer auf. Beamer und alle anderen Handys zeigen nur Farbfelder ohne Text, damit niemand einen Bluff an Schreibstil, Tippfehlern oder Länge erkennt. Alle anderen tippen auf dem Handy die Farbe, die sie für wahr halten. Die eigene Antwort ist gesperrt, die Wahl lässt sich ändern, bis alle gewählt haben. Schließen funktioniert wie in Schritt 3 (Knopf „Jetzt auflösen“).
5. **Auflösung:** Der Beamer zeigt die Wahrheit, wer welche Antwort erfunden hat, wer wofür gestimmt hat, und den Punktestand. Jedes Handy zeigt die eigenen Punkte mit Begründung („+1 richtig geraten“, „+2 – 2 Personen sind auf dich reingefallen“).

Die Lobby zeigt vor dem ersten Start eine Kurzregel („So geht's“, drei Schritte plus Punkte), unter dem QR-Code den Code und die Beitrittsadresse zum Abtippen. Eine Ansage-Karte gibt es nur zum Rundenstart („Anna liest vor“), nicht bei Abstimmung und Auflösung. „Pause“ (oben) führt zurück in die Lobby mit Zwischenstand nach Punkten; mitten in einer Runde nur nach Rückfrage, weil die Runde dann ohne Punkte abgebrochen wird. „Zur Startseite“ führt zur Spieleauswahl.

### Spiellänge, Finalrunde und Siegerehrung (seit v0.3)

- **Lobby → Spiellänge:** „1× / 2× / 3× vorlesen“ (Runden = n × Personen beim Start), „10 / 15 / 20 Punkte“ (wer nach einer Auflösung das Ziel erreicht, beendet das Spiel) oder „Endlos“ (wie früher; alte Spielstände starten so). Häkchen „Letzte Runde mit doppelten Punkten“.
- **Finalrunde:** große Ansage „Finalrunde! Doppelte Punkte!“, gelbes Schild in der Werkzeugleiste und auf den Handys, alle Punkte ×2.
- **Siegerehrung:** Nach der letzten Auflösung „Zur Siegerehrung“. Am Beamer läuft „Siegerehrung.exe“: Fortschrittsbalken, dann steigt das Podest (3., 2., 1.), Konfetti, Sieger-Zeile, Titel, weitere Plätze. Die Handys zeigen erst „Trommelwirbel“ und nach der Show das Ergebnis: Platz 1 als Glückwunsch-Fenster mit Konfetti, Mittelfeld als Windows-Fehlermeldung, letzter Platz als Bluescreen.
- **Titel:** 🤥 Bester Lügner (meiste Stimmen auf Erfundenes), 🔍 Spürnase (am häufigsten die Wahrheit erkannt), 🐑 Leichtgläubig (am häufigsten reingefallen), 🎭 Pokerface (beim Vorlesen hat niemand die Wahrheit gefunden).
- „Spiel beenden“ (Werkzeugleiste, nach einer Auflösung) springt vorzeitig zur Siegerehrung. „Neues Spiel mit denselben Leuten“ setzt Punkte zurück, gespielte Begriffe bleiben gesperrt.

### Duell zu zweit

Sind beim Rundenstart genau zwei Personen verbunden, wird die Runde als Duell gespielt: Die Vorleserin sieht die Wahrheit und erfindet **einen** Bluff. Dazu mischt das Spiel zwei **Lockvögel**, echte Erklärungen anderer Begriffe mit möglichst gleichem Fragenanfang. Die Vorleserin liest alle vier vor, die andere Person tippt die Farbe. Punkte: +2 fürs richtige Raten, +2 für die Vorleserin, wenn ihr Bluff gewählt wird, +1, wenn es ein Lockvogel war. Die Rollen wechseln jede Runde. Demo zu zweit: `index.html?demo=2`.

### Punkte

| Wer | Wofür | Punkte |
|---|---|---|
| Abstimmende | hat die richtige Antwort gewählt | +1 |
| Bluffende | pro Stimme auf die eigene erfundene Antwort | +1 je Stimme |
| Vorleserin | niemand hat die richtige Antwort gefunden | +3 (Konstante `READER_BONUS`) |

### Rahmen

- 2 bis 10 Personen (`MIN_PLAYERS = 2`, zu zweit als Duell; 10 Farben/Buchstaben vorhanden).
- Bis zu 100 Runden, verteilt über mehrere Tage. Der Spielstand bleibt auf dem Laptop gespeichert, Begriffe wiederholen sich nicht.
- Zielgruppe: Erwachsene.

---

## 3. Getroffene Entscheidungen (mit Marco abgestimmt)

- **Web-App statt iPhone-App.** Kein App Store, keine Installation. QR-Code scannen, Seite geht in Safari auf.
- **Laptop am Beamer ist die Spielzentrale.** Ursprünglich war ein Haupthandy geplant. Mit Beamer muss niemand ein Gerät „opfern“ und alle sehen dasselbe.
- **Antworttexte sieht nur die Vorleserin** (Änderung vom 11. Dezember 2026). Beamer und andere Handys zeigen nur Farbfelder, weil man Bluffs sonst am Schriftbild erkennt. Früher: volle Antworten am Beamer, Antwortanfang auf den Handys.
- **Keine Bestätigungsknöpfe für die Vorleserin** („Frage vorgelesen“, „Alle vorgelesen“), wie bei Besserwisser. Frage und Abstimmung laufen sofort los.
- **Ohne Beamer** geht es inzwischen auch weitgehend: Die Vorleserin hat alle Texte auf dem Handy, die anderen stimmen per Farbe ab. Nur Frage und Auflösung stehen am Beamer.
- **Begriffe kommen aus einer fertigen Liste**, nicht von den Spielenden.
- **Alle Antworten müssen echte, nachprüfbare Fakten sein.** Das ist Marco wichtig.
- **Keine Teams** in diesem Spiel. (Die ursprüngliche Idee mit wechselnden Teams, ein Handy pro Team, kann für spätere Spiele wieder relevant werden.)

---

## 4. Begriffe

### Aktueller Stand

172 Begriffe in `terms.js`, alle mit Quelle. Jeder Eintrag:

```js
{"id":"e1", "cat":"Ereignis", "q":"Was geschah am 17. Oktober 1814 in London?", "a":"In einer Brauerei platzte …", "src":"https://en.wikipedia.org/wiki/London_Beer_Flood"}
```

`id` muss eindeutig sein und darf nie geändert werden, darüber merkt sich das Spiel, was schon dran war. Präfixe: `w` Wort, `g` Geschichte, `e` Ereignis, `b` Brauch, `p` Beruf, `f` Fachbegriff, `x` Erfindung. Die Datei ist in JSON-Schreibweise gehalten, damit `python3 tests/check_terms.py` sie prüfen kann. Alle Begriffe haben eine Quelle (`--strict` läuft durch).

### Ziel

**Mindestens 500 Begriffe** (100 Runden, bis zu 10 Personen, Reserve).

### Kategorien

| Kategorie | Status | Beispiel |
|---|---|---|
| Seltenes Wort | drin | „Was ist ein Hagestolz?“ |
| Geschichte (kuriose historische Fakten) | drin, Marcos Favorit | „Wofür mussten Männer unter Peter dem Großen Steuern zahlen?“ |
| Ereignis | drin | „Was geschah am 17. Oktober 1814 in London?“ |
| Brauch | drin | „Was müssen Unverheiratete in Norddeutschland am 30. Geburtstag tun?“ |
| Vergessener Beruf | drin, Fragestellung wichtig | „Was machte ein Abtrittanbieter?“ |
| Fachbegriff | drin | „Was ist ein Borborygmus?“ |
| Erfindung / Patent | **nur vereinzelt, ca. 10–12 insgesamt**, als Warum-Frage formuliert | „Warum hingen in den 1930ern in London Drahtkäfige vor Fenstern?“ |

**Bewusst ausgeschlossen:**
- **Orte** – wenn die Kategorie „Ort“ heißt, ist die Antwort immer „ein Ort“, das ist reines Raten.
- **Tiere** – zu langweilig (Marco).

### Regeln für neue Begriffe

1. Jede Antwort ist wahr und belegbar. Lieber weglassen als unsicher. Zu jedem Begriff sollte eine Quelle notiert werden (Vorschlag: Feld `src` mit URL).
2. Die Antwort ist kurz genug, um sie vorzulesen (1–2 Sätze), und klingt nicht offensichtlicher als ein guter Bluff.
3. Die Frage verrät die Antwort nicht (siehe Orte).
4. Keine allzu bekannten Begriffe (Blobfisch, Kummerspeck …).
5. Abwechslung: nicht zehn Fachbegriffe hintereinander. Das Spiel zieht zufällig, eine ausgewogene Verteilung über die Kategorien reicht.
6. Keine Inhalte aus dem Originalspiel „Nobody is perfect“ abschreiben, nur das Prinzip übernehmen.

### Empfehlung

Die Liste in Etappen erstellen (z. B. 50 pro Durchgang) und jede Etappe faktisch gegenprüfen. Nach jeder Etappe `python3 tests/check_terms.py --strict` laufen lassen.

---

## 5. Architektur

### Überblick

```
┌──────────────────────────┐        ┌───────────────┐
│ Laptop (Host, Beamer)    │◄──────►│ Handy Anna    │
│ hält den ganzen Spielstand│        └───────────────┘
│ entscheidet alles        │        ┌───────────────┐
│ speichert in localStorage│◄──────►│ Handy Ben     │
└──────────────────────────┘        └───────────────┘
        ▲ WebSocket über den Relay-Server   …bis 10 Handys
```

- **Kein eigener Server.** Der Laptop ist die einzige Instanz mit Spiellogik („autoritativer Host“).
- **Verbindung über den eigenen Relay-Server** (`relay.js`, Cloudflare Worker in `relay/`, siehe `docs/relay.md`). Früher PeerJS/WebRTC; das scheiterte, weil der PeerJS-TURN-Server abgeschaltet ist und die Direktverbindung oft blockiert wird.
- Die Handys sind „dumm“: Sie schicken nur Eingaben (Name, Bluff, Stimme) und zeigen an, was der Laptop ihnen schickt.

### Externe Bibliotheken (per CDN)

| Bibliothek | Version | URL |
|---|---|---|
| Relay | – | `relay.js` (lokal) + Worker aus `relay/` |
| qrcode-generator | 1.4.4 | `https://cdnjs.cloudflare.com/ajax/libs/qrcode-generator/1.4.4/qrcode.min.js` |
| Schriften | – | Google Fonts: Fraunces (Titel), DM Sans (Text) |

### Betriebsarten (über die URL gesteuert)

| URL | Was passiert |
|---|---|
| `index.html` | Startseite „Spieleabend“ → Laptop wird Host. |
| `index.html?join=ABCD` | Handy-Ansicht, tritt dem Spiel mit Code `ABCD` bei. Das steckt im QR-Code. |
| `index.html?local=1` | **Tab-Testmodus**: statt des Relay-Servers läuft die Verbindung über `BroadcastChannel` zwischen Tabs im selben Browser. In der Lobby gibt es den Link „Testspieler in neuem Tab öffnen“. Funktioniert nur über http(s), nicht per Doppelklick auf die Datei. |
| Button „Demo ohne Handys“ | **Demo-Modus**: Beamer links, vier simulierte Handys (Anna, Ben, Clara, David) rechts im selben Fenster, verbunden über Funktionsaufrufe. Buttons „Bots: Antworten“ und „Bots: Abstimmen“ füllen die übrigen Handys aus. Funktioniert auch per Doppelklick auf die Datei. Eigener Speicherplatz, überschreibt kein echtes Spiel. |

### Code-Aufbau in `index.html`

| Bereich | Wichtige Funktionen |
|---|---|
| Daten & Konstanten | `TERMS` (aus `terms.js`), `COLORS`, `LETTERS`, `PREFIX`, `STORE`, `READER_BONUS`, `MIN_PLAYERS` |
| Helfer | `h()` baut DOM-Elemente (setzt Text immer als Text, nie als HTML), `shuffle`, `snippet`, `ls` (localStorage), `ps` (Spieler-Speicher: im Tab-Testmodus sessionStorage) |
| Verbindung | `hostTransport()`, `clientTransport()` (Relay-Server oder BroadcastChannel), `demoTransport()` |
| Host-Logik | `hostHome`, `hostStart`, `onHostMsg`, `startRound`, `closeWrite`, `closeVote`, `nextRound`, `autoAdvance`, `startTimer`, `timerTick`, `presenceTick` |
| Handy-Ansichten | `viewFor(pid)` berechnet, was ein bestimmtes Handy sehen soll; `sendView`, `broadcast` |
| Beamer-Ansichten | `renderHost`, `hostLobby`, `hostWrite`, `hostVote`, `hostReveal` |
| Demo | `startDemo`, `botBluffs`, `botVotes` |
| Handy-App | `playerApp(code, opt)` – Namenseingabe, Verbindung, alle Handy-Bildschirme |

### Spielstand (`S`, gespeichert unter `localStorage["tmb-host-v1"]`, Demo unter `tmb-host-v1-demo`)

```js
{
  code: "HXTL",               // Raumcode, steckt im QR-Code und im Relay-Raum
  players: [{ id, name, score }],  // Reihenfolge = Beitrittsreihenfolge = Vorlese-Reihenfolge
  round: 3,
  turnIdx: 1,                 // Index in players: wer liest als Nächstes
  used: ["e1","w3", …],       // schon gespielte Begriffe
  phase: "lobby" | "write" | "vote" | "reveal",
  cur: {                      // aktuelle Runde
    term: "e1", reader: "<pid>",
    bluffs: { "<pid>": "Text" },
    options: [{ key:"A", idx:0, text, author:"<pid>"|null }],  // author null = Wahrheit
    votes: { "<pid>": "A" },
    point: 2 | null,          // Farbe, die die Vorleserin gerade vorliest (leuchtet am Beamer)
    timerEnd: 1733650000000 | null,
    gained: { "<pid>": 2 }, correctKey: "C"
  }
}
```

Auf dem Handy liegen nur `tmb-pid` (zufällige Spieler-ID) und `tmb-name`. Darüber erkennt der Laptop ein Handy wieder, wenn es die Verbindung verliert oder am nächsten Tag neu scannt.

### Nachrichten

Handy → Laptop (über den Relay-Server als `{from: pid, msg}`):

| `t` | Inhalt | Wann |
|---|---|---|
| `hello` | `name` | beim Verbinden |
| `ping` | – | alle 3 s, für die Online-Anzeige (offline nach 9 s Stille) |
| `bluff` | `text` (max. 240 Zeichen) | Phase `write`, nicht von der Vorleserin |
| `vote` | `key` (Buchstabe) | Phase `vote`, nicht für die eigene Antwort |
| `point` | `idx` (Farbnummer) | Phase `vote`, nur Vorleserin: Farbe am Beamer hervorheben (nochmal = aus) |

Laptop → Handy: nur `{t:"view", v:{…}}`. `v.screen` ist einer von `join`, `lobby`, `reader-write`, `write`, `reader-vote`, `vote`, `reveal`. Nur `reader-vote` enthält Antworttexte, `vote` nur Buchstabe, Farbe und `own`. Der Laptop schickt nach jeder Änderung jedem Handy seine eigene Ansicht. Das Handy baut die Seite nur neu, wenn sich seine Ansicht wirklich geändert hat, damit angefangene Eingaben nicht verloren gehen. Entwürfe werden zusätzlich lokal gespeichert.

### Regeln, die die Logik durchsetzt

- Mindestens 3 verbundene Spielende zum Starten bzw. für „Nächste Runde“.
- Vorleserin: die nächste verbundene Person in Beitrittsreihenfolge, nicht verbundene werden übersprungen.
- Automatisches Schließen zählt nur Personen, die gerade verbunden sind.
- Wer mitten in der Runde beitritt, kann noch mitbluffen.
- Sind alle Begriffe verbraucht, beginnt die Liste von vorn.

---

## 6. Testen

### Ohne Handys (schnellster Weg)

`index.html` per Doppelklick im Browser öffnen → „Demo ohne Handys“.

### Mit Tabs

Datei über einen lokalen Server öffnen, z. B.:

```bash
python3 -m http.server 8000
# dann http://localhost:8000/index.html?local=1
```

### Automatisch

```bash
pip install playwright && playwright install chromium
python3 tests/e2e_demo.py     # Demo-Modus, öffnet die Datei direkt
python3 tests/e2e_tabs.py     # Tab-Testmodus, startet selbst einen lokalen Server
```

Beide Skripte spielen mindestens eine komplette Runde durch, prüfen Punktevergabe, Timer und das Fortsetzen des Spielstands, und legen Screenshots in `tests/screenshots/` ab.

### Mit echten Geräten (noch offen!)

Die Verbindung über den Relay-Server ist automatisch getestet (`tests/e2e_relay.py`), aber **noch nicht auf echten Handys**. Siehe Abschnitt 8.

---

## 7. Deployment

Die App besteht aus zwei statischen Dateien (`index.html`, `terms.js`), die immer zusammen hochgeladen werden. Sie muss nur über **HTTPS** erreichbar sein, damit die Handys sie per QR-Code öffnen können.

| Weg | Aufwand | Hinweis |
|---|---|---|
| **Netlify Drop** (app.netlify.com/drop) | 1 Minute | Ordner hineinziehen, fertig. Für eine feste Adresse kostenloses Konto anlegen. |
| GitHub Pages | 5 Minuten | Repo anlegen, Pages aktivieren. Gut, wenn mit Claude Code weiterentwickelt wird. |
| Vercel / Cloudflare Pages | 5 Minuten | Wie GitHub Pages, mit automatischem Deploy bei jedem Push. |

Die Datei muss `index.html` heißen bleiben oder der QR-Link muss passen. `joinUrl()` baut den Link aus der aktuellen Adresse, also funktioniert jeder Pfad.

**Am Spieleabend:** Laptop und Handys möglichst im selben WLAN. Laptop-Tab offen lassen und Bildschirmsperre am Laptop ausschalten.

---

## 8. Bekannte Lücken und Risiken

| Thema | Beschreibung | Vorschlag |
|---|---|---|
| **Echte Handys ungetestet** | Verbindung über den Relay-Server noch nicht mit echten Geräten ausprobiert. | Als Erstes mit 2–3 echten Handys testen. |
| Relay-Server bei Cloudflare | Gratis-Tarif, eigener Worker. | Erledigt: ersetzt PeerJS, siehe `docs/relay.md`. |
| Netzwerke ohne Direktverbindung | Kein Thema mehr: alles läuft über den Relay-Server, auch im Mobilfunk. | – |
| Laptop ist alleiniger Speicher | Spielstand liegt nur im Browser des Laptops (localStorage). Anderer Browser oder gelöschte Daten = Spielstand weg. | Optional Export/Import als JSON-Datei. |
| Handy im Standby | iOS trennt die Verbindung, wenn das Handy gesperrt wird. Die App verbindet sich beim Entsperren neu, die Person ist nach 9 s ohne Ping „offline“. | Testen, ggf. Hinweis „Bildschirm anlassen“ in der Lobby. |
| 172 Begriffe | Reicht für mehrere Spiele, aber nicht für 100 Runden. | Weiter Richtung 500 (Abschnitt 4). |
| Spielerverwaltung | Laptop kann niemanden entfernen oder umbenennen, Namen sind nicht eindeutig. | Kleine Verwaltung in der Lobby. |
| Gleiche Bluffs | Zwei identische Bluffs oder ein Bluff, der die Wahrheit trifft, werden nicht erkannt. | Vor dem Mischen prüfen und zusammenfassen. |
| Plan B ohne Beamer | Nicht gebaut. | Siehe Abschnitt 3. |
| Pause-Button | „Pause“ bricht eine laufende Runde ohne Punkte ab und startet danach eine neue (mit Rückfrage). | – |

---

## 9. Vorgeschlagene nächste Schritte

1. **Echttest** mit 2–3 Handys über Netlify Drop. Wenn die Verbindung klemmt: TURN-Server ergänzen oder auf Firebase/Supabase umsteigen.
2. ~~Begriffe auslagern~~ – erledigt: `terms.js` mit Feld `src`, Prüfung per `tests/check_terms.py`.
3. **500 Begriffe erstellen und prüfen**, etappenweise, Verteilung grob: Geschichte 100, Ereignis 90, Seltenes Wort 90, Brauch 80, Fachbegriff 80, Vergessener Beruf 50, Erfindung 10–12.
4. **Kleinigkeiten:** Spieler entfernen/umbenennen, optional Wake Lock API auf den Handys (Hinweis „Lass den Bildschirm an“ steht schon in der Lobby), Spielstand-Export.
5. **Weitere Mini-Spiele** auf der Startseite. Die Kacheln „Spiel 2“ und „Spiel 3“ sind Platzhalter. Ideen aus dem Gespräch: Weihnachtsquiz (schnellste Antwort gewinnt), Schätzfragen, „Wer von uns würde am ehesten …“, Reaktionsspiel, ein persönliches Quiz über die Anwesenden. Dafür lohnt es sich, die Verbindungsschicht (Lobby, QR, Spielerliste) vom eigentlichen Spiel zu trennen, damit alle Spiele sie teilen.

---

## 10. Design

- Dunkles Tannengrün (`--bg #0d211b`) mit Creme-Schrift, Akzente Rot (`--red`) und Gold (`--gold`). Alle Farben als CSS-Variablen in `:root`.
- Titel in Fraunces (Serifenschrift), Text in DM Sans.
- Beamer: große Schrift, auf Lesbarkeit aus mehreren Metern ausgelegt.
- 10 Antwortfarben, immer zusammen mit Buchstaben A–J, damit niemand nur nach Farbe unterscheiden muss.
- Handy-Ansicht ist für ca. 375–520 px Breite gebaut.
