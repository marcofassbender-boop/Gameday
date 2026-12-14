"""Automatischer Durchlauf im Tab-Testmodus (?local=1).

Startet einen lokalen Server, öffnet den Laptop und drei Handy-Tabs, spielt eine
Runde und prüft Ablauf, Timer und das Fortsetzen des Spielstands.

    pip install playwright && playwright install chromium
    python3 tests/e2e_tabs.py

Ohne Internet: LIBS_DIR setzen (siehe e2e_demo.py).
"""
import os, sys, time, pathlib, subprocess
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
SHOTS = ROOT / "tests" / "screenshots"
SHOTS.mkdir(parents=True, exist_ok=True)
LIBS = os.environ.get("LIBS_DIR")
PORT = 8765
BASE = f"http://localhost:{PORT}/index.html"


def route_offline(ctx):
    if not LIBS:
        return
    ctx.route("https://unpkg.com/**", lambda r: r.fulfill(path=f"{LIBS}/peerjs.min.js", content_type="text/javascript"))
    ctx.route("https://cdnjs.cloudflare.com/**", lambda r: r.fulfill(path=f"{LIBS}/qrcode.js", content_type="text/javascript"))
    ctx.route("https://fonts.googleapis.com/**", lambda r: r.fulfill(body="", content_type="text/css"))


def main():
    srv = subprocess.Popen([sys.executable, "-m", "http.server", str(PORT), "-d", str(ROOT)],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1)
    errors = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            ctx = browser.new_context(viewport={"width": 1440, "height": 900})
            route_offline(ctx)

            def page(url, phone=False):
                x = ctx.new_page()
                if phone:
                    x.set_viewport_size({"width": 390, "height": 844})
                x.on("pageerror", lambda e: errors.append(str(e)))
                x.goto(url)
                return x

            host = page(BASE + "?local=1")
            host.click('.tile button:has-text("Spiel öffnen")')
            code = host.inner_text(".code").strip()

            phones = []
            for name in ["Anna", "Ben", "Clara"]:
                ph = page(f"{BASE}?join={code}&local=1", phone=True)
                ph.fill("input", name)
                ph.click("text=Beitreten")
                phones.append(ph)
            host.wait_for_selector("text=3 von 3 verbunden")
            host.screenshot(path=str(SHOTS / "tabs_1_lobby.png"))

            host.click('button:has-text("Spiel starten")')
            time.sleep(1)
            readers = [ph for ph in phones if "nur für dich" in ph.inner_text("body").lower()]
            assert len(readers) == 1, "Genau ein Handy muss die Wahrheit sehen"
            reader = readers[0]
            writers = [ph for ph in phones if ph not in readers]
            assert "Lies die Frage laut vor" in reader.inner_text("body")
            assert not reader.query_selector("textarea")
            writers[0].screenshot(path=str(SHOTS / "tabs_phone_write.png"))
            reader.screenshot(path=str(SHOTS / "tabs_phone_reader.png"))
            # Kein Vorgelesen-Knopf: alle anderen schreiben sofort
            for i, w in enumerate(writers):
                w.wait_for_selector("textarea")
                w.fill("textarea", f"Testbluff Nummer {i + 1}.")
                w.click("text=Antwort abschicken")
            host.wait_for_selector(".ctile")
            host.wait_for_selector('button:has-text("Jetzt auflösen")')
            assert "Testbluff" not in host.inner_text("body"), "Beamer zeigt beim Abstimmen keine Texte"
            reader.wait_for_selector("text=Lies alle Antworten vor")
            assert "Testbluff Nummer 1." in reader.inner_text("body")
            for w in writers:
                w.wait_for_selector(".vote.colors button")
                assert "Testbluff" not in w.inner_text("body"), "Abstimm-Handy zeigt keine Texte"
            reader.click(".list button.item")
            host.wait_for_selector(".ctile.on")
            host.screenshot(path=str(SHOTS / "tabs_2_vote.png"))
            writers[0].screenshot(path=str(SHOTS / "tabs_phone_vote.png"))
            reader.screenshot(path=str(SHOTS / "tabs_phone_reader_vote.png"))

            for w in writers:
                w.wait_for_selector(".vote button:not([disabled])")
                w.query_selector_all(".vote button:not([disabled])")[0].click()
            host.wait_for_selector('button:has-text("Nächste Runde")')
            host.screenshot(path=str(SHOTS / "tabs_3_reveal.png"))

            host.click('button:has-text("Nächste Runde")')
            host.wait_for_selector("text=Runde 2")
            host.reload()
            assert "weiterspielen" in host.inner_text(".tile.live .actions").lower(), "Spielstand wurde nicht gespeichert"
            browser.close()
    finally:
        srv.terminate()

    assert not errors, f"JavaScript-Fehler: {errors}"
    print("OK – Tab-Testmodus funktioniert. Screenshots in", SHOTS)


if __name__ == "__main__":
    main()
