# Relay-Server (Verbindung Laptop ↔ Handys)

Alle Spiele schicken ihre Nachrichten über einen eigenen kleinen Server bei Cloudflare (kostenloser Tarif).
Früher lief das direkt per WebRTC (PeerJS). Das scheiterte, sobald das Netz oder macOS die direkte Verbindung blockierte,
und PeerJS hat keinen TURN-Server mehr als Ersatzweg.

```
Handy ──WebSocket──► Cloudflare Worker (ein Raum je Spiel+Code) ──WebSocket──► Laptop
```

## Dateien
| Datei | Zweck |
|---|---|
| `relay/worker.js` | Der Server: Worker + Durable Object `Room`, leitet nur weiter, speichert nichts |
| `relay/wrangler.toml` | Cloudflare-Einstellungen (Name `spieleabend-relay`) |
| `relay/package.json` | `npm run dev` (lokal, Port 8787) und `npm run deploy` |
| `relay.js` | Gemeinsamer Client für alle Spiele (`window.RelayNet`). Hier steht die Server-Adresse `RELAY_URL` |
| `tests/e2e_relay.py` | Echter Verbindungstest für alle 9 Spiele inkl. Arena (Beitritt, zu zweit, Handy-Neuverbindung, Laptop-Neuladen, Spielende, 4 Handys) plus Server-Prüfungen. `python3 tests/e2e_relay.py [spiel …]`, `QUICK=1` ohne 4-Handy-Läufe, ca. 6 Min. |

## Aktueller Stand
Hochgeladen am 14.12.2026 als `spieleabend-relay` (Cloudflare-Konto von Marco). Adresse: `wss://spieleabend-relay.marco-labs.workers.dev`, schon in `relay.js` eingetragen.
Nach Änderungen an `relay/worker.js`: `cd relay && npx wrangler deploy`.

## Einmalig einrichten (ca. 10 Minuten)
1. Kostenloses Konto auf https://dash.cloudflare.com/sign-up anlegen (E-Mail bestätigen).
2. Im Terminal:
   ```bash
   cd relay
   npm install
   npx wrangler login        # öffnet den Browser, dort "Allow" klicken
   npx wrangler deploy
   ```
   Beim ersten Deploy fragt Cloudflare evtl. nach einer eigenen `workers.dev`-Subdomain, einfach einen Namen wählen.
3. Am Ende zeigt `wrangler deploy` die Adresse, z. B. `https://spieleabend-relay.marco.workers.dev`.
4. In `relay.js` oben eintragen, mit `wss://` statt `https://`:
   ```js
   const RELAY_URL = "wss://spieleabend-relay.marco.workers.dev";
   ```
5. Prüfen: Die Adresse mit `/health` im Browser öffnen, dort steht „Spieleabend-Relay läuft.“
6. Den Spiele-Ordner wie gewohnt hochladen (Netlify Drop / GitHub Pages). `relay.js` gehört dazu, der Ordner `relay/` muss nicht mit hoch.

Solange `RELAY_URL` noch `DEIN-NAME` enthält, zeigt der Laptop „Verbindungsserver nicht erreichbar“.
Demo-Modus und Tab-Testmodus (`?local=1`) brauchen den Server nicht.

## Protokoll
- Raum = PeerJS-Präfix des Spiels + Code, z. B. `blitzrechner-xmas-HLCX` (die Präfixe aus CLAUDE.md bleiben die Namensräume).
- Laptop: `wss://…/r/<raum>?role=host&key=<zufall>`. Der Schlüssel liegt in `sessionStorage` (`relay-key-<raum>`).
  Gleicher Schlüssel (Neuladen im selben Tab) löst die alte Verbindung ab, ein anderer Laptop mit demselben Code bekommt `taken`, solange die alte Laptop-Verbindung lebt. Ist sie seit `HOST_SILENT_MS` (20 s) stumm (z. B. WLAN weg ohne sauberes Schließen), übernimmt der neue Tab den Raum. Hinweis: „Tab duplizieren“ im Browser kopiert den Schlüssel, dann lösen sich beide Tabs ständig ab – Spiel-Tab nie duplizieren.
- Handy: `wss://…/r/<raum>?role=client`. Bekommt `{t:"host",up}`; kommt der Laptop zurück, meldet sich das Handy neu (`hello`).
- Nutzdaten wie bisher: Handy schickt `{from:pid, msg}`, Laptop antwortet je Verbindung.
- Herzschlag: `ping`/`pong` alle 5 s, nach 13 s Stille wird neu verbunden (WLAN ↔ Mobilfunk).

## Schutz vor Fremdnutzung
Der Server nimmt nur an, was nach den eigenen Spielen aussieht:
- **Raumnamen:** nur `<präfix>-xmas-<code>` mit den acht Spiel-Präfixen aus CLAUDE.md (`PREFIXES` in `worker.js`). Neues Spiel → Präfix dort ergänzen und neu deployen.
- **Herkunft (Origin):** nur Seiten von den Adressen in `wrangler.toml` → `[vars] ALLOWED_ORIGINS` (Standard: `localhost`, `127.0.0.1`, `*.github.io`, `*.netlify.app`). Läuft die Seite woanders, die Adresse dort ergänzen. Ist die eigene Adresse bekannt, besser genau die eintragen, z. B. `https://NAME.github.io`. Verbindungen ohne passende Herkunft bekommen 403.
- **Höchstens 30 Handys pro Raum** (`MAX_CLIENTS`), das 31. wird mit Code 4029 abgewiesen.

Programme außerhalb des Browsers können die Herkunft fälschen, ein vollständiger Schutz ist das also nicht. Es hält aber Gelegenheitsmissbrauch ab. Nach dem Spieleabend kann der Server mit `cd relay && npx wrangler delete` ganz entfernt und beim nächsten Mal mit `npx wrangler deploy` wieder hochgeladen werden.

## Grenzen des Gratis-Tarifs
Durable Objects im Free-Plan: 100 000 Anfragen pro Tag, eingehende WebSocket-Nachrichten zählen 20:1.
Das reicht für einen langen Abend mit allen Spielen, auch mit Pixelpuck und Plätzchenjagd, die laufend Steuerdaten schicken.

## Lokal testen
```bash
cd relay && npm run dev                 # Relay auf ws://127.0.0.1:8787
python3 -m http.server 8000             # im Hauptordner
python3 tests/e2e_relay.py
```
Zum Ausprobieren im Browser vor dem Laden der Seite `window.RELAY_URL = "ws://127.0.0.1:8787"` setzen (der Test macht das automatisch).
