"""Automatischer Durchlauf im Demo-Modus.

Öffnet index.html direkt als Datei, startet "Demo ohne Handys", spielt zwei
Runden (eine Antwort von Hand, Rest per Bot) und prüft Punkte und Ablauf.
Danach: ein komplettes Spiel (1× vorlesen) bis zur Siegerehrung mit Titeln,
und ein Duell zu zweit (?demo=2) bis zur Siegerehrung.

    pip install playwright && playwright install chromium
    python3 tests/e2e_demo.py

Ohne Internet: Umgebungsvariable LIBS_DIR auf einen Ordner setzen, der
peerjs.min.js und qrcode.js enthält. Dann werden die CDN-Aufrufe lokal bedient.
"""
import os, time, pathlib
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
SHOTS = ROOT / "tests" / "screenshots"
SHOTS.mkdir(parents=True, exist_ok=True)
LIBS = os.environ.get("LIBS_DIR")


def route_offline(ctx):
    if not LIBS:
        return
    ctx.route("https://unpkg.com/**", lambda r: r.fulfill(path=f"{LIBS}/peerjs.min.js", content_type="text/javascript"))
    ctx.route("https://cdnjs.cloudflare.com/**", lambda r: r.fulfill(path=f"{LIBS}/qrcode.js", content_type="text/javascript"))
    ctx.route("https://fonts.googleapis.com/**", lambda r: r.fulfill(body="", content_type="text/css"))


def play_rounds(pg, n_max=12):
    """Spielt per Bots Runde um Runde, bis „Zur Siegerehrung“ kommt. Gibt die Rundenzahl zurück."""
    for i in range(1, n_max + 1):
        pg.wait_for_selector(".host .question")
        pg.click("text=Bots: Antworten")
        pg.wait_for_selector(".host .ctile")
        pg.click("text=Bots: Abstimmen")
        pg.wait_for_selector('.host button:has-text("Nächste Runde"), .host button:has-text("Zur Siegerehrung")')
        if pg.query_selector('.host button:has-text("Zur Siegerehrung")'):
            return i
        pg.click('.host button:has-text("Nächste Runde")')
    raise AssertionError("Spiel endet nicht")


def check_final(pg, n_players, shot):
    pg.click('.host button:has-text("Zur Siegerehrung")')
    pg.wait_for_selector(".host .podium")
    # Handys warten während der Show
    pg.wait_for_selector('.mini:has-text("Trommelwirbel")')
    pg.wait_for_timeout(7500)
    pg.screenshot(path=str(SHOTS / shot))
    cols = pg.query_selector_all(".host .pcol")
    assert len(cols) == min(3, n_players), f"Podest: {len(cols)} Plätze"
    assert "gewinnt" in pg.inner_text(".host .fin-champ") or "Geteilter Sieg" in pg.inner_text(".host .fin-champ")
    # Jedes Handy zeigt sein Ergebnis: Sieg, Fehlermeldung oder Bluescreen
    minis = pg.query_selector_all(".mini")
    wins = [m for m in minis if "gewonnen" in m.inner_text().lower() or "Geteilter Sieg" in m.inner_text()]
    assert wins, "Mindestens ein Handy zeigt den Sieg"
    for m in minis:
        t = m.inner_text()
        assert "PLATZ 1" in t or "Platz " in t, f"Handy ohne Platz: {t[:80]}"
    assert "[object" not in pg.inner_text("body")
    return minis


def main():
    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1600, "height": 1000})
        route_offline(ctx)
        pg = ctx.new_page()
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.goto((ROOT / "index.html").as_uri() + "?hub=1")   # alte Übersicht (ohne Session)

        pg.click("text=Demo ohne Handys")
        pg.wait_for_selector("text=4 von 4 verbunden")
        pg.screenshot(path=str(SHOTS / "demo_1_lobby.png"))

        pg.click('button:has-text("Spiel starten")')
        # Schritt 1: Ansage-Karte, Vorleserin liest die Frage, alle anderen schreiben sofort (kein Bestätigungsknopf)
        pg.wait_for_selector(".ansage", state="attached")
        assert pg.eval_on_selector(".ansage", "e => getComputedStyle(e).pointerEvents") == "none"
        pg.wait_for_selector(".mini textarea")
        boxes = pg.query_selector_all(".mini textarea")
        assert len(boxes) == 3, f"3 Bluff-Felder erwartet, gefunden: {len(boxes)}"
        assert "liest die Frage vor" in pg.inner_text(".host .now")
        assert not pg.query_selector_all('.mini button:has-text("vorgelesen")'), "Kein Vorgelesen-Knopf mehr"
        reader = pg.query_selector('.mini:has-text("Lies die Frage laut vor")')
        assert reader, "Vorleserin sieht die Frage zum Vorlesen"
        assert "Nur für dich" in reader.inner_text()
        pg.wait_for_timeout(500)
        pg.screenshot(path=str(SHOTS / "demo_2a_ansage.png"))
        pg.wait_for_selector(".ansage", state="detached", timeout=4000)

        boxes[0].fill("Von Hand getippte Testantwort.")
        pg.query_selector_all(".mini button.wide")[0].click()
        pg.wait_for_selector(".mini .phone.waiting:has-text('Abgeschickt')")
        pg.screenshot(path=str(SHOTS / "demo_2_write.png"))

        # Schritt 2: Beamer zeigt nur Farbfelder, nur die Vorleserin sieht die Texte, alle anderen stimmen sofort ab
        pg.click("text=Bots: Antworten")
        pg.wait_for_selector(".host .ctile")
        tiles = pg.query_selector_all(".host .ctile")
        assert len(tiles) == 4, f"4 Farbfelder erwartet, gefunden: {len(tiles)}"
        assert not pg.query_selector_all(".ansage"), "Keine Ansage-Karte beim Abstimmen (nur zum Rundenstart)"
        assert not pg.query_selector_all(".host .answer"), "Beamer darf beim Abstimmen keine Antworttexte zeigen"
        assert "Testantwort" not in pg.inner_text(".demo-main"), "Bluff-Text auf dem Beamer sichtbar"
        assert "liest alle Antworten vor" in pg.inner_text(".host .now")
        pg.wait_for_selector(".mini .vote.colors button")
        voters = pg.query_selector_all(".mini:has(.vote.colors)")
        assert len(voters) == 3, f"3 Handys mit Farbknöpfen erwartet, gefunden: {len(voters)}"
        for v in voters:
            assert "Testantwort" not in v.inner_text(), "Bluff-Text auf einem Abstimm-Handy sichtbar"
        reader = pg.query_selector('.mini:has-text("Lies alle Antworten vor")')
        assert reader and "Testantwort" in reader.inner_text(), "Vorleserin sieht alle Texte"
        assert "✓ wahr" in reader.inner_text()
        # Vorleserin tippt eine Antwort an: Farbe leuchtet am Beamer
        reader.query_selector_all(".list button.item")[1].click()
        pg.wait_for_selector(".host .ctile.on")
        assert len(pg.query_selector_all(".host .ctile.on")) == 1
        pg.wait_for_selector(".mini .list .item.on")
        pg.wait_for_timeout(2300)   # Ansage abwarten
        pg.screenshot(path=str(SHOTS / "demo_3_vote.png"))

        pg.click("text=Bots: Abstimmen")
        pg.wait_for_selector('button:has-text("Nächste Runde")')
        scores = [int(x.inner_text()) for x in pg.query_selector_all(".scores li b")]
        assert sum(scores) >= 3, f"Punkte zu niedrig: {scores}"  # 3 Stimmen verteilen mindestens 3 Punkte
        assert "Dann liest" in pg.inner_text(".host .now"), "Auflösung nennt die nächste Vorleserin"
        pg.wait_for_timeout(2300)
        pg.screenshot(path=str(SHOTS / "demo_4_reveal.png"))
        assert "[object" not in pg.inner_text("body"), "Array als Text gerendert"
        assert "Testantwort" in pg.inner_text(".demo-main"), "Auflösung zeigt die Texte"

        pg.click('button:has-text("Nächste Runde")')
        pg.wait_for_selector("text=Runde 2")
        pg.wait_for_selector(".mini textarea")
        pg.click("text=Timer starten (30 s)")
        time.sleep(1.3)
        left = int(pg.inner_text("#timer"))
        assert 27 <= left <= 30, f"Timer unplausibel: {left}"

        pg.reload()
        actions = pg.inner_text(".tile[data-game=tmb] .actions")
        assert "weiterspielen" not in actions.lower() and "demo" in actions.lower(), "Demo darf keinen echten Spielstand anlegen"

        # --- Komplettes Spiel: jede Person liest 1×, letzte Runde doppelt, Siegerehrung mit Titeln ---
        pg.click("text=Demo ohne Handys")
        pg.wait_for_selector("text=4 von 4 verbunden")
        pg.click('.seg button:has-text("1× vorlesen")')
        pg.wait_for_selector("text=4 Runden bei 4 Personen")
        pg.click('button:has-text("Spiel starten")')
        rounds = play_rounds(pg)
        assert rounds == 4, f"4 Runden erwartet, gespielt: {rounds}"
        assert "doppelt" in pg.inner_text(".host .scores"), "Finalrunde zählt doppelt"
        pg.wait_for_selector('.mini:has-text("Gleich kommt die Siegerehrung")')
        check_final(pg, 4, "demo_5_final.png")
        assert pg.query_selector_all(".host .award"), "Titel (Bester Lügner, Spürnase …) fehlen"
        titles = pg.inner_text(".host .awards")
        assert any(t in titles for t in ["Bester Lügner", "Spürnase", "Leichtgläubig"]), titles
        pg.screenshot(path=str(SHOTS / "demo_5_final_phones.png"), clip={"x": 1000, "y": 0, "width": 600, "height": 1000})
        # Neues Spiel mit denselben Leuten: Punkte wieder 0
        pg.click('button:has-text("Neues Spiel mit denselben Leuten")')
        pg.wait_for_selector('button:has-text("Spiel starten")')

        # --- Duell zu zweit (?demo=2) ---
        pg.goto((ROOT / "index.html").as_uri() + "?demo=2")
        pg.wait_for_selector("text=2 von 2 verbunden")
        assert len(pg.query_selector_all(".mini")) == 2
        pg.click('.seg button:has-text("1× vorlesen")')
        pg.click('button:has-text("Duell starten")')
        pg.wait_for_selector(".host .question")
        assert "Duell" in pg.inner_text(".host .now")
        pg.wait_for_selector(".mini textarea")
        pg.wait_for_selector('.mini:has-text("erfindet gerade einen Bluff")')
        reader = pg.query_selector('.mini:has(textarea)')
        assert reader and "Nur für dich" in reader.inner_text(), "Im Duell schreibt die Vorleserin den Bluff und sieht die Wahrheit"
        assert pg.query_selector('.mini:has-text("erfindet gerade einen Bluff")'), "Ratende Person wartet"
        reader.query_selector("textarea").fill("Ein Duell-Bluff zum Testen.")
        reader.query_selector("button.wide").click()
        pg.wait_for_selector(".host .ctile")
        assert len(pg.query_selector_all(".host .ctile")) == 4, "Duell: Wahrheit + Bluff + 2 Lockvögel"
        assert "Duell-Bluff" not in pg.inner_text(".demo-main")
        pg.wait_for_timeout(2400)
        pg.screenshot(path=str(SHOTS / "demo_6_duel_vote.png"))
        pg.click("text=Bots: Abstimmen")
        pg.wait_for_selector('.host button:has-text("Nächste Runde")')
        assert "Lockvogel" in pg.inner_text(".host .answers"), "Auflösung zeigt die Lockvögel"
        pg.screenshot(path=str(SHOTS / "demo_6_duel_reveal.png"))
        pg.click('.host button:has-text("Nächste Runde")')
        assert play_rounds(pg) == 1, "Duell 1×: zweite Runde ist die letzte"
        check_final(pg, 2, "demo_7_duel_final.png")
        browser.close()

    assert not errors, f"JavaScript-Fehler: {errors}"
    print("OK – Demo-Modus funktioniert. Screenshots in", SHOTS)


if __name__ == "__main__":
    main()
