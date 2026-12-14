"""Relay-Verbindung echt testen: Laptop und Handy in getrennten Browsern, Verbindung über den Relay-Server.

    cd relay && npm install && npx wrangler dev --port 8787     # lokaler Relay-Server
    python3 -m http.server 8000                                 # im Hauptordner
    python3 tests/e2e_relay.py                                  # gegen den lokalen Relay
    RELAY_URL=wss://spieleabend-relay.NAME.workers.dev python3 tests/e2e_relay.py   # gegen den echten

Prüft für jedes Spiel: Handy tritt bei → Laptop sieht die Person. Für Blitzrechner zusätzlich:
Laptop lädt neu → Handy meldet sich von selbst wieder; fremder Laptop mit demselben Code wird abgewiesen.
"""
import os, sys
from playwright.sync_api import sync_playwright

BASE = os.environ.get("BASE", "http://localhost:8000/")
RELAY = os.environ.get("RELAY_URL", "ws://127.0.0.1:8787")
GAMES = ["index.html", "schiffe-versenken.html", "farbenrausch.html", "besserwisser.html",
         "plaetzchenjagd.html", "blitzrechner.html", "pixelpuck.html"]
INIT = f"window.RELAY_URL = {RELAY!r};"


def ctx(b, **kw):
    c = b.new_context(**kw)
    c.add_init_script(INIT)
    return c


def open_host(c, game, errors):
    pg = c.new_page()
    pg.on("pageerror", lambda e: errors.append(f"{game} host: {e}"))
    pg.goto(BASE + game)
    pg.evaluate("hostStart(null)")
    pg.wait_for_function("netStatus === 'ready'", timeout=15000)
    return pg


def join(c, url, name, errors, game):
    ph = c.new_page()
    ph.on("pageerror", lambda e: errors.append(f"{game} phone: {e}"))
    ph.goto(url)
    inp = ph.locator("input:visible").first
    inp.fill(name)
    inp.press("Enter")
    return ph


def has(pg, name, timeout=15000):
    pg.wait_for_function(f"S.players.some(p => p.name === {name!r})", timeout=timeout)


def main():
    errors, fails = [], []
    with sync_playwright() as p:
        b = p.chromium.launch()
        for game in GAMES:
            try:
                host = open_host(ctx(b), game, errors)
                url = host.evaluate("joinUrl()")
                join(ctx(b, viewport={"width": 400, "height": 800}), url, "Testhandy", errors, game)
                has(host, "Testhandy")
                print(f"OK    {game}: Handy verbunden ({url.split('=')[-1]})")
            except Exception as e:
                fails.append(game); print(f"FEHLER {game}: {str(e).splitlines()[0]}")

        # Neuladen des Laptops und fremder Laptop mit demselben Code
        try:
            hc = ctx(b)
            host = open_host(hc, "blitzrechner.html", errors)
            code = host.evaluate("S.code")
            ph = join(ctx(b), host.evaluate("joinUrl()"), "Oma", errors, "reload")
            has(host, "Oma")
            host.reload()
            host.wait_for_function("typeof netStatus !== 'undefined'")
            host.evaluate("hostStart(JSON.parse(localStorage.getItem(STORE)))")
            host.wait_for_function("netStatus === 'ready'", timeout=15000)
            host.wait_for_function(f"S.code === {code!r}")
            host.wait_for_function("online(S.players.find(p=>p.name==='Oma').id)", timeout=15000)
            ph.wait_for_selector(".dot.on", timeout=15000)
            print("OK    Neuladen: Laptop behält den Code, Handy ist wieder verbunden")

            other = ctx(b).new_page()
            other.goto(BASE + "blitzrechner.html")
            got = other.evaluate(f"""() => new Promise(r => {{ const t = RelayNet.host(PREFIX + {code!r}, () => {{}}, st => {{ if (st !== 'reconnecting') r(st); }}); setTimeout(() => r('timeout'), 8000); }})""")
            if got != "taken":
                raise Exception(f"fremder Laptop bekam {got!r} statt 'taken'")
            print("OK    Fremder Laptop mit gleichem Code wird abgewiesen")
        except Exception as e:
            fails.append("reload/taken"); print(f"FEHLER Neuladen/Code belegt: {str(e).splitlines()[0]}")
        b.close()
    for e in errors:
        print("JS-Fehler:", e)
    sys.exit(1 if fails or errors else 0)


if __name__ == "__main__":
    main()
