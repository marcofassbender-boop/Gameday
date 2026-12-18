# Spieleabend 🎄

Web-App für einen Weihnachts-Spieleabend mit acht Partyspielen plus der Arena (Battle Royale aus 12 Mini-Spielen) und einem Abend-Pass mit Abend-Champion. Der Laptop am Beamer ist Host, alle anderen spielen mit dem eigenen Handy (Beitritt per QR-Code). Kein Build-Schritt: reines HTML/JS. Laptop und Handys sind über einen kleinen eigenen Relay-Server verbunden (Cloudflare Worker, Ordner `relay/`, Anleitung in `docs/relay.md`).

## Spiele
| Datei | Spiel |
|---|---|
| `index.html` | Startseite mit Session (einmal anmelden, Lobby: Turnier / Einzelspiele) + Spiel 1 „Trust Me Baby!“ (Bluffen) |
| `session.js` | Session für den Abend: Handys folgen dem Laptop von Spiel zu Spiel (`docs/session.md`) |
| `schiffe-versenken.html` | Schiffe versenken |
| `farbenrausch.html` | Farbenrausch (Farben raten) |
| `besserwisser.html` | Besserwisser (Kategorien-Quiz) |
| `plaetzchenjagd.html` | Plätzchenjagd (Labyrinth, Handy als Joystick) |
| `blitzrechner.html` | Blitzrechner (Kopfrechnen) |
| `pixelpuck.html` | Pixelpuck (Paddle-Ball) |
| `hinweis-ratespiel.html` | Hinweis-Ratespiel (7 Hinweise, mit oder ohne Quizmaster). Braucht `raetsel-katalog.json` und `assets/raetsel/` |
| `arena.html` | Arena (Battle Royale: Mini-Spiele, Herzen, Geister, Finale 1 gegen 1) |

Gemeinsam genutzt: `arcade.css`, `arcade.js`, `terms.js`, `relay.js`, `party-fx.js` (Töne/Effekte), `abend-pass.js` (Abend-Wertung).

## Lokal starten
```bash
python3 -m http.server 8000
```
Dann http://localhost:8000 öffnen. Ohne Handys testen: „Demo ohne Handys“ oder `?local=1` (Tab-Testmodus).

## Online stellen (GitHub Pages)
1. Repository → **Settings** → **Pages**
2. Source: **Deploy from a branch**, Branch `main`, Ordner `/ (root)` → **Save**
3. Nach ein bis zwei Minuten läuft die Seite unter `https://<benutzername>.github.io/<repo-name>/`

Der Relay-Server läuft schon bei Cloudflare, seine Adresse steht in `relay.js` (Details in `docs/relay.md`). `relay.js` muss mit veröffentlicht werden.

## Weitere Infos
- `docs/` – Spezifikationen zu Trust Me Baby, Pixelpuck und Hinweis-Ratespiel
- `tests/` – End-to-End-Tests (Python)
- `CLAUDE.md` – Projektregeln und Speicher-Schlüssel
