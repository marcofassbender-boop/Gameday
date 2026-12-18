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

    # --- Ansagen: MATCHBALL, COMEBACK!, UNAUFHALTSAM (Serie 3), ZU NULL!, Ergebnis am Handy ---
    pg.locator(".pos button[data-v='duell']").click(); pg.wait_for_timeout(150)
    pg.locator(".pos button[data-v='5']").first.click(); pg.wait_for_timeout(150)
    pg.locator("[data-start]").click(); pg.wait_for_timeout(300)
    check(wait(pg, "PPEngine.summary(G).phase !== 'countdown'", 8000), "Ansagen: Match läuft")
    a = pg.evaluate("courtSlotOf('demo-0')"); o = "R" if a == "L" else "L"
    def goal(me, op, gegen):
        sc = {a: me, o: op}
        pg.evaluate("([l, r, g]) => { G.score = {L:l, R:r}; handleEvents([{t:'tor', gegen:g, von:null}]); }", [sc["L"], sc["R"], gegen])
    for me, op, g in ((0, 1, a), (0, 2, a), (1, 2, o), (2, 2, o), (3, 2, o), (4, 2, o)):
        goal(me, op, g)
    calls = pg.evaluate("G.fx.calls.map(c => c.txt + '|' + c.sub)")
    check(any(c.startswith("MATCHBALL|ANNA") for c in calls), f"MATCHBALL bei 4:2 für Anna ({calls})")
    pg.wait_for_timeout(1700); pg.screenshot(path=str(SHOTS / "pp_5_matchball.png"))
    pg.evaluate("S.streak['demo-0'] = 2")
    win = {a: 5, o: 2}
    pg.evaluate("([l, r, w]) => { G.score = {L:l, R:r}; G.phase = 'ende'; G.phaseT = 0; G.winner = [w]; G.balls = []; handleEvents([{t:'ende', sieger:[w]}]); }", [win["L"], win["R"], a])
    calls = pg.evaluate("G.fx.calls.map(c => c.txt)")
    check(calls == ["COMEBACK!", "UNAUFHALTSAM"], f"Ende: COMEBACK! und UNAUFHALTSAM, MATCHBALL verdrängt ({calls})")
    pg.wait_for_timeout(900); pg.screenshot(path=str(SHOTS / "pp_6_comeback.png"))
    t0 = pg.locator(".mini").nth(0).inner_text(); t1 = pg.locator(".mini").nth(1).inner_text()
    check("SIEG!" in t0 and "COMEBACK!" in t0 and "UNAUFHALTSAM" in t0, "Handy Sieger: SIEG! mit Ansagen")
    check("VERLOREN" in t1 and "verspielt" in t1, "Handy Verlierer: VERLOREN mit Grund")
    pg.locator(".mini").nth(0).screenshot(path=str(SHOTS / "pp_7_phone_sieg.png"))
    pg.locator(".mini").nth(1).screenshot(path=str(SHOTS / "pp_7_phone_niederlage.png"))
    check(wait(pg, "S.phase==='next'", 8000), "Nach den Ansagen kommt das nächste Match")
    pg.wait_for_timeout(400)
    check("letztes match" in pg.locator(".mini").nth(1).inner_text().lower(), "Handy zeigt das letzte Ergebnis weiter")
    check("null" not in pg.locator(".deck").inner_text() if pg.locator(".deck").count() else True, "Kanalleiste ohne 'null'")
    pg.locator("[data-skip]").click(); pg.wait_for_timeout(300)
    check(wait(pg, "PPEngine.summary(G).phase !== 'countdown'", 8000), "Zweites Match läuft")
    w = pg.evaluate("courtSlotOf('demo-0')")
    pg.evaluate("([w]) => { G.score = {L: w === 'L' ? 5 : 0, R: w === 'L' ? 0 : 5}; G.phase = 'ende'; G.phaseT = 0; G.winner = [w]; G.balls = []; handleEvents([{t:'ende', sieger:[w]}]); }", [w])
    check(pg.evaluate("G.fx.calls.map(c => c.txt)") == ["ZU NULL!"], "ZU NULL! bei 5:0")
    pg.wait_for_timeout(400)
    check("zu null" in pg.locator(".mini").nth(1).inner_text().lower(), "Verlierer-Handy: Zu null verloren")
    # gemeinsamer Stumm-Schalter sa-sound
    pg.evaluate("localStorage.setItem('sa-sound','off')")
    check(pg.evaluate("soundOn()") is False, "sa-sound=off schaltet Pixelpuck stumm")
    pg.evaluate("setSound(true)")
    check(pg.evaluate("localStorage.getItem('sa-sound')") == "on" and pg.evaluate("soundOn()"), "Ton-Schalter schreibt sa-sound")
    b.close()

print("\n" + ("ALLES OK" if not errors else f"{len(errors)} FEHLER:\n  " + "\n  ".join(errors)))
sys.exit(1 if errors else 0)
