"""Demo-Durchlauf für Pixelpuck (Playwright). Aufruf: python3 tests/e2e_pixelpuck.py"""
import pathlib, re, sys
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
SHOTS = ROOT / "tests" / "screenshots"; SHOTS.mkdir(parents=True, exist_ok=True)
URL = (ROOT / "pixelpuck.html").as_uri()
errors = []

def check(cond, msg):
    print(("OK   " if cond else "FAIL ") + msg)
    if not cond: errors.append(msg)

def wait(pg, js, ms=8000):
    try:
        pg.wait_for_function(js, timeout=ms); return True
    except Exception:
        return False

# Nicht-schwarze Pixel auf dem Spielfeld-Canvas zählen
LIT = """(()=>{const c=document.querySelector('canvas'); if(!c) return -1;
  const d=c.getContext('2d').getImageData(0,0,c.width,c.height).data; let n=0;
  for(let i=0;i<d.length;i+=4*7) if(d[i]+d[i+1]+d[i+2]>60) n++; return n; })()"""

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1800, "height": 1000})
    pg.on("pageerror", lambda e: errors.append(f"JS: {e}"))
    pg.goto(URL); pg.wait_for_timeout(500)
    check(pg.locator("a[href='index.html']").count() == 1, "Link zurück zur Startseite")
    check(pg.evaluate("window.PPEngine && PPEngine.VERSION") == 1, "window.PPEngine vorhanden, VERSION 1")
    check(pg.locator("script[src*='pixelpuck-engine']").count() == 0 and pg.locator("script#engine").count() == 1,
          "Engine ist inline (<script id=engine>), kein externes Skript")
    check(not (ROOT / "pixelpuck-engine.js").exists(), "pixelpuck-engine.js existiert nicht mehr")
    check(pg.evaluate("document.documentElement.dataset.theme") == "vektor", "data-theme=vektor")
    check(pg.locator("canvas.arcade-terrain").count() == 0, "Keine Gitterlandschaft im Vektor-Look")
    check(wait(pg, f"({LIT})>50"), "Startbild (Attract) zeichnet")
    pg.screenshot(path=str(SHOTS / "pp_1_start.png"))

    pg.get_by_text("Demo ohne Handys").click(); pg.wait_for_timeout(600)
    check(pg.locator(".queue li").count() == 2, "Demo: zwei Personen in der Schlange")
    check(pg.locator("a[href='index.html']").count() == 1, "Lobby: Link zurück")
    pg.screenshot(path=str(SHOTS / "pp_2_lobby.png"))

    for layout, n in (("duell", 2), ("doppel", 4), ("vier", 4)):
        pg.locator(f".pos button[data-v='{layout}']").click(); pg.wait_for_timeout(150)
        pg.locator(".pos button[data-v='3']").first.click(); pg.wait_for_timeout(150)   # kurzes Match
        check(pg.evaluate("S.cfg.layout") == layout, f"{layout}: Format gewählt")
        pg.locator("[data-start]").click(); pg.wait_for_timeout(300)
        check(pg.evaluate("S.phase") == "game" and pg.evaluate("G.layout") == layout, f"{layout}: Match startet")
        check(pg.evaluate("G.pads.length") == n, f"{layout}: {n} Slots")
        check(wait(pg, "PPEngine.summary(G).phase !== 'countdown'", 8000), f"{layout}: Countdown läuft ab")
        pg.wait_for_timeout(500)
        check(pg.evaluate(LIT) > 50, f"{layout}: Canvas zeichnet nicht-schwarze Pixel")
        # Tastatur: W/S bewegt Anna (Platz 1), Pfeile Ben
        s0 = pg.evaluate("courtSlotOf('demo-0')")
        pg.keyboard.down("s"); pg.wait_for_timeout(350); pg.keyboard.up("s")
        t_s = pg.evaluate(f"G.pad['{s0}'].input")
        pg.keyboard.down("w"); pg.wait_for_timeout(350); pg.keyboard.up("w")
        t_w = pg.evaluate(f"G.pad['{s0}'].input")
        check(t_s > 0.5 and t_w < t_s - 0.05, f"{layout}: S/W bewegt Schläger von Anna ({t_s:.2f} -> {t_w:.2f})")
        pg.screenshot(path=str(SHOTS / f"pp_3_{layout}.png"))
        # Schnelldurchlauf: Engine direkt takten, bis das Match zu Ende ist
        pg.evaluate("""(()=>{ for(let i=0;i<200000 && PPEngine.summary(G).phase!=='ende';i++) PPEngine.step(G,0.1); })()""")
        check(pg.evaluate("PPEngine.summary(G).phase") == "ende", f"{layout}: Engine meldet Matchende")
        check(wait(pg, "S.phase==='next'", 8000), f"{layout}: Zwischenbild \"Nächstes Match\" erscheint")
        check("nächstes match" in pg.locator("body").inner_text().lower(), f"{layout}: Text \"Nächstes Match\" sichtbar")
        pg.screenshot(path=str(SHOTS / f"pp_4_next_{layout}.png"))
        pg.locator("[data-lobby]").click(); pg.wait_for_timeout(300)
        if pg.locator("[data-lobby]").count() and pg.evaluate("S.phase") != "lobby":
            pg.locator("[data-lobby]").click(); pg.wait_for_timeout(300)
        check(pg.evaluate("S.phase") == "lobby", f"{layout}: zurück in die Lobby")

    check(pg.evaluate("localStorage.getItem('pp-stats')") is None, "Demo schreibt nicht in pp-stats")
    check(pg.evaluate("Object.keys(JSON.parse(localStorage.getItem('pp-stats-demo')||'{}')).length") >= 1, "Demo-Tabelle pp-stats-demo gefüllt")
    check(pg.evaluate("localStorage.getItem('pp-host-v1-demo') !== null"), "Demo speichert in pp-host-v1-demo")
    b.close()

print("\n" + ("ALLES OK" if not errors else f"{len(errors)} FEHLER:\n  " + "\n  ".join(errors)))
sys.exit(1 if errors else 0)
