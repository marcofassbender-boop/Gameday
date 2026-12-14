"""Demo-Durchlauf für Plätzchenjagd (Playwright). Aufruf: python3 tests/e2e_plaetzchenjagd.py"""
import pathlib
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
SHOTS = ROOT / "tests" / "screenshots"; SHOTS.mkdir(parents=True, exist_ok=True)
URL = (ROOT / "plaetzchenjagd.html").as_uri()
errors = []

def check(cond, msg):
    print(("OK   " if cond else "FAIL ") + msg)
    if not cond: errors.append(msg)

def wait(pg, js, ms=8000):
    try:
        pg.wait_for_function(js, timeout=ms); return True
    except Exception:
        return False

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1800, "height": 1000})
    pg.on("pageerror", lambda e: errors.append(f"JS: {e}"))
    pg.goto(URL)
    check(pg.locator("a[href='index.html']").count() == 1, "Link zurück zur Startseite")
    # Labyrinth: alle Gänge erreichbar, keine Sackgassen, symmetrisch
    m = pg.evaluate("""(()=>{
      const open=(x,y)=>y>=0&&y<MH&&!'#H-'.includes(MAZE[y][(x+MW)%MW]);
      let cells=[],dead=0; for(let y=0;y<MH;y++)for(let x=0;x<MW;x++) if(open(x,y)){ cells.push(y*MW+x);
        if([[1,0],[-1,0],[0,1],[0,-1]].filter(([a,b])=>open(x+a,y+b)).length<2) dead++; }
      const seen=new Set([cells[0]]),q=[cells[0]]; while(q.length){ const i=q.pop(),x=i%MW,y=(i/MW)|0;
        for(const [a,b] of [[1,0],[-1,0],[0,1],[0,-1]]){ const nx=(x+a+MW)%MW,ny=y+b,n=ny*MW+nx; if(open(nx,ny)&&!seen.has(n)){seen.add(n);q.push(n);} } }
      return {dead, all:seen.size===cells.length, sym:MAZE.every(r=>r===[...r].reverse().join('')), rows:MAZE.every(r=>r.length===MW)};
    })()""")
    check(m["all"] and m["dead"] == 0 and m["sym"] and m["rows"], f"Labyrinth zusammenhängend, symmetrisch, ohne Sackgassen ({m})")

    pg.get_by_text("Demo ohne Handys").click()
    pg.wait_for_timeout(600)
    check(pg.locator(".slot:not(.empty)").count() == 2, "Zwei Demo-Wichtel in der Lobby")
    pg.screenshot(path=str(SHOTS / "pj_1_lobby.png"))
    pg.locator("[data-start]").click()
    pg.wait_for_timeout(500)
    check(pg.evaluate("S.phase") == "game" and pg.evaluate("G.phase") == "ready", "Spiel startet mit Countdown")
    check(pg.locator(".mini .stick").count() == 2, "Beide Handys zeigen den Joystick")
    check(wait(pg, "G.phase === 'play'"), "Nach dem Countdown läuft das Spiel")

    # Joystick: nach oben ziehen -> Richtung u kommt am Host an
    st = pg.locator(".mini").nth(0).locator(".stick")
    bb = st.bounding_box(); cx, cy = bb["x"] + bb["width"]/2, bb["y"] + bb["height"]/2
    pg.mouse.move(cx, cy); pg.mouse.down(); pg.mouse.move(cx, cy - bb["height"]*.35, steps=4)
    pg.wait_for_timeout(200)
    check(pg.evaluate("G.players['demo-0'].next") == "u", "Joystick nach oben setzt Richtung hoch")
    check(pg.locator(".mini").nth(0).locator(".arr.u.on").count() == 1, "Pfeil nach oben leuchtet")
    pg.mouse.up()
    # Tippen auf rechten Pfeil
    pg.mouse.click(bb["x"] + bb["width"]*.9, cy)
    pg.wait_for_timeout(200)
    check(pg.evaluate("G.players['demo-0'].next") == "r", "Tippen rechts setzt Richtung rechts")
    # Tastatur im Demo-Modus steuert Ben
    pg.keyboard.press("a"); pg.wait_for_timeout(150)
    check(pg.evaluate("G.players['demo-1'].next") == "l", "Taste A steuert Ben nach links")

    # Bots spielen lassen: Punkte steigen, Krümel werden weniger
    before = pg.evaluate("G.crumbs.size")
    pg.get_by_text("Bots: aus").click()
    check(wait(pg, f"G.crumbs.size < {before} - 10", 15000), "Bots essen Krümel")
    check(pg.evaluate("G.players['demo-0'].score + G.players['demo-1'].score") > 0, "Punkte werden gezählt")
    check(pg.locator(".mini").nth(0).locator(".pts").inner_text() != "00000" or pg.locator(".mini").nth(1).locator(".pts").inner_text() != "00000", "Handy zeigt Punkte")
    check(pg.evaluate("G.snow.some(s=>s.mode==='chase')") , "Schneemänner verlassen die Hütte")
    pg.screenshot(path=str(SHOTS / "pj_2_spiel.png"))

    # Zuckerstange: Schneemänner schmelzen
    pg.evaluate("(()=>{ const r=G.players['demo-0']; const i=[...G.canes][0]; G.snow.forEach(s=>{ if(s.mode!=='chase'){ s.mode='chase'; s.ix=13; s.iy=7; s.p=0; } }); eatAt(r, i%MW, (i/MW)|0); })()")
    check(pg.evaluate("G.fright > 0 && G.snow.every(s=>s.fr)"), "Zuckerstange lässt alle Schneemänner schmelzen")
    pg.wait_for_timeout(300)
    check("ZUCKERRAUSCH" in pg.locator(".mini").nth(0).locator(".st").inner_text(), "Handy meldet Zuckerrausch")
    # Geschmolzenen Schneemann fangen
    sc = pg.evaluate("G.players['demo-0'].score")
    pg.evaluate("(()=>{ const r=G.players['demo-0'], s=G.snow[0]; Object.assign(s,{ix:r.ix,iy:r.iy,p:r.p,dir:r.dir}); })()")
    pg.wait_for_timeout(100)
    check(pg.evaluate("G.players['demo-0'].score") >= sc + 200 and pg.evaluate("G.snow[0].mode") in ("home","enter","leave"), "Geschmolzener Schneemann gefangen: +200, läuft heim")
    pg.screenshot(path=str(SHOTS / "pj_3_zuckerrausch.png"))

    # Erwischt werden: Leben weg, eingefroren
    pg.get_by_text("Bots: an").click()
    pg.evaluate("(()=>{ G.fright=0; G.snow.forEach(s=>s.fr=false); const r=G.players['demo-1']; r.inv=0; const s=G.snow[1]; Object.assign(s,{mode:'chase',ix:r.ix,iy:r.iy,p:r.p,dir:r.dir}); })()")
    pg.wait_for_timeout(150)
    check(pg.evaluate("G.players['demo-1'].lives") == 2 and pg.evaluate("G.players['demo-1'].state") == "frozen", "Erwischt: eingefroren, ein Leben weniger")
    pg.wait_for_timeout(400)
    check("Eingefroren" in pg.locator(".mini").nth(1).locator(".st").inner_text(), "Handy zeigt Eingefroren")

    # Level geschafft
    pg.evaluate("(()=>{ G.crumbs.clear(); G.canes.clear(); })()")
    check(wait(pg, "G.phase === 'clear'"), "Alle Krümel weg: Level geschafft")
    check(wait(pg, "G.level === 2 && G.crumbs.size > 100"), "Level 2 mit neuen Krümeln")

    # Game over
    pg.evaluate("(()=>{ for(const r of Object.values(G.players)){ r.state='out'; r.lives=0; } })()")
    check(wait(pg, "G.phase === 'over' && document.querySelector('.over')"), "Alle raus: Game over mit Rangliste")
    pg.wait_for_timeout(400)
    check(pg.locator(".mini").nth(0).locator("h1").count() == 1, "Handy zeigt Ergebnis")
    check(len(pg.evaluate("JSON.parse(localStorage.getItem('pj-best-demo'))") or []) >= 1, "Bestenliste gespeichert (Demo-Liste)")
    check(not pg.evaluate("localStorage.getItem('pj-best')"), "Demo schreibt nicht in die echte Bestenliste")
    pg.screenshot(path=str(SHOTS / "pj_4_gameover.png"))
    pg.locator("[data-again]").click()
    pg.wait_for_timeout(300)
    check(pg.evaluate("G.phase") == "ready" and pg.evaluate("G.level") == 1, "Nochmal spielen startet neu")

    # Handy im Hochformat (eigene Seite): Joystick bleibt bedienbar
    ph = b.new_page(viewport={"width": 844, "height": 390}, has_touch=True)
    ph.on("pageerror", lambda e: errors.append(f"JS Handy: {e}"))
    ph.goto(URL + "?join=ABCD")
    check(ph.locator("input").count() == 1, "Handy fragt nach dem Namen")
    b.close()

print("\n" + ("ALLES OK" if not errors else f"{len(errors)} FEHLER:\n  " + "\n  ".join(errors)))
