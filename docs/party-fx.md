# PartyFX (`party-fx.js`)

Gemeinsame Effekte für alle Spiele: Töne, Konfetti, Einblendungen, Ergebnis-Karte am Handy, Podest, Lebensbalken, Serien-Flamme. Keine Abhängigkeiten, kein Build. Einbinden im `<head>` **vor** dem eigenen `<style>`:

```html
<script src="party-fx.js"></script>
```

Das Skript fügt einmal ein `<style id="party-fx-css">` ein. Alle Klassen heißen `pfx-…`, Farben kommen über die CSS-Variablen des Spiels (`--gold`, `--ok`, `--bad`, `--ink`, `--line`, `--display`, `--sans`) mit neutralen Rückfallwerten. Damit passt es zu Arcade, Y2K, Vektor und dem 70er-Plakatstil; Spiele können `pfx-…`-Klassen in ihrem eigenen CSS überschreiben.

Namen von Spielenden werden immer per `textContent` eingesetzt, nie als HTML.

## Speicher
| Schlüssel | Inhalt |
|---|---|
| `sa-sound` (localStorage) | `"off"` = stumm, sonst Ton an. Gilt für alle Spiele (gemeinsamer Namensraum `sa-…`), wird über das `storage`-Ereignis zwischen Tabs abgeglichen. |

## Töne
`PartyFX.play(name, arg?)` – WebAudio-Synthese, keine Dateien. Spielt nur, wenn nicht stumm und schon eine Nutzergeste passiert ist (erster Tipp/Klick/Taste schaltet Audio frei, sonst würde der Browser warnen).

| Name | Wofür | Argument |
|---|---|---|
| `tick` | letzte Sekunden eines Timers | – |
| `countdown` | 3-2-1 | `true` = Schlusston (höher, lang) |
| `correct` | richtige Antwort | – |
| `wrong` | falsche Antwort | – |
| `streak` | Serie/Combo, Tonhöhe steigt | Stufe 1–8 |
| `win` | Sieger-Fanfare | – |
| `lose` | „Sad Trombone“ | – |
| `buzzer` | Zeit um / Buzzer | – |
| `whoosh` | Übergang, Seil zieht | – |
| `coin` | Punkte bekommen | – |
| `hit` | Treffer (Duell) | – |
| `ko` | K.O. | – |

Weitere Töne für die anderen Spiele: `blip` (neutral), `crumb` (sehr kurz und leise, darf schnell hintereinander kommen), `power`, `snow`, `steal`, `freeze`, `go`, `whistle`, `level`, `double`. Aliase: `powerup` → `power`, `gameover` → `lose`, `combo` → `streak`, `right` → `correct`, `fail` → `wrong`, `start` → `go`, `hurt` → `hit`. **Unbekannte Namen werfen nie einen Fehler**, sie spielen einen neutralen Blip. Derselbe Ton wird höchstens alle 30 ms gespielt (Schutz bei Dauerfeuer).

`PartyFX.sfx(name, arg?)` ist ein Alias von `play` (so rufen Trust Me Baby, Plätzchenjagd und Farbenrausch es auf). `PartyFX.confetti()` ohne Argumente = Konfetti über das ganze Fenster.

`PartyFX.sounds` listet alle Namen.

Ton an/aus: `PartyFX.isMuted()`, `setMuted(bool)`, `toggleMute()`, `onMute(fn)` (gibt eine Abmelde-Funktion zurück), `muteButton({class})` liefert einen fertigen Knopf (🔊/🔇, Standardklasse `ghost small`), alle Knöpfe auf der Seite bleiben synchron.

Empfehlung: Am Beamer spielt der Host Töne; Handys spielen nur ihre eigenen (richtig/falsch, Sieg/Niederlage). Im Demo-Modus nur der Beamer, sonst klingen fünf Geräte gleichzeitig.

## Bewegung (respektiert `prefers-reduced-motion`)
- `PartyFX.confetti({within?, count?, duration?, colors?, x?, y?})` – Canvas über dem ganzen Fenster oder über `within` (Element bekommt bei Bedarf `position:relative`). Mit `x`/`y` (0–1) als Explosion von einem Punkt. Bei reduzierter Bewegung: nichts.
- `PartyFX.shake(el, stärke=1)` – kurzes Wackeln per Web Animations (das Element selbst wird nicht ersetzt, eignet sich also auch für einen Container, dessen Inhalt neu gezeichnet wird).
- `PartyFX.banner(text, {sub?, tone?, within?, ms?, size?})` – große Einblendung („SERIE ×3!“, „K.O.!“), verschwindet nach `ms` (Standard 1600). `tone`: `""` (Gold), `"hot"` (Orange), `"bad"` (Rot), `"cool"` (Grün). Bei reduzierter Bewegung nur Ein-/Ausblenden. Regel aus CLAUDE.md beachten: nur für Ereignisse, die man sonst nicht sieht.
- `PartyFX.vibrate(muster)` – `navigator.vibrate` mit Schutz.

Tipp Demo-Modus: eine feste Ebene über der Beamer-Hälfte anlegen (z. B. `.fx-layer{position:fixed;left:0;top:0;bottom:0;right:620px;pointer-events:none}`) und als `within` übergeben, damit Banner und Konfetti nicht über den simulierten Handys liegen.

## Bausteine
- `PartyFX.flame(n)` – `<span class="pfx-flame">🔥n</span>` ab n ≥ 2, sonst `null` (kann direkt als Kind übergeben werden). Ab 3 flackert sie, ab 5 glüht sie gold.
- `PartyFX.hpBar({value, max=100, prev?, name?, flip?, height?, color?, showValue?})` – Lebensbalken mit weißem Nachlauf von `prev` auf `value`; unter 50 % gelb, unter 25 % rot. `flip` füllt von rechts (für die rechte Seite im Duell). `prev` nur beim ersten Zeichnen nach einer Änderung übergeben, sonst läuft die Animation bei jedem Neuzeichnen.
- `PartyFX.resultCard({win, rank, of?, pts?, unit?, kicker?, title?, line?, detail?, key, silent?, confetti?, fx?})` – Ergebnis fürs Handy. Sieg: Gold, Konfetti, Fanfare, Vibrationsmuster. Niederlage: Grau/Rot, kurze Vibration, Trost-Spruch (z. B. „Knapp daneben – Revanche?“, stabil pro `key`). Effekte laufen **einmal pro `key`**, sobald die Karte im DOM hängt – also z. B. `key: spielId + pid + overAt`. `silent:true` (Demo) = ohne Ton und Vibration.
- `PartyFX.podium(list, {startAt, unit?, height?, sound?, confetti?})` – Podest für Platz 1–3 (`list` = sortierte `[{name, pts, rank}]`). Auftritt 3 → 2 → 1 mit Krone, dann Konfetti und Fanfare. Die Animation rechnet relativ zu `startAt` (z. B. `S.overAt`), Neuzeichnen setzt sie nahtlos fort. Mit nur 2 Personen erscheinen nur 2 Stufen, ohne Lücke.
- `PartyFX.consolation(rank, key)` – nur der Spruch.
- `PartyFX.once(key, fn)` – führt `fn` pro Seite nur einmal pro Schlüssel aus.
- `PartyFX.reducedMotion()` – `true`, wenn die Person weniger Bewegung möchte.

## Benutzt von
- `besserwisser.html`: Töne, Serien-Banner, Finale-Banner, Duell (Lebensbalken, Treffer, K.O.), Ergebnis-Karten. Eigenes Pixel-Podest bleibt (nur Fanfare von PartyFX).
- `blitzrechner.html`: Töne, ON-FIRE-Banner, Tauziehen-Effekte, `podium()` am Ende, Ergebnis-Karten.
