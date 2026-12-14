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

    # Steuerung verzeihend: Kurven-Toleranz, Vormerken, schräger Stick
    pg.evaluate("""(()=>{ G.snow.forEach(s=>{ s.mode='house'; s.wait=99; s.p=0; }); for (const r of Object.values(G.players)) r.inv = 99;
      const open=(x,y)=>passable(G.players['demo-0'],x,y);
      for (let y=1;y<MH-1;y++) for (let x=2;x<MW-3;x++)
        if (open(x-1,y)&&open(x,y)&&open(x+1,y)&&open(x,y-1)&&!open(x+1,y-1)){ window.__X={x,y}; return; } })()""")
    X = pg.evaluate("window.__X")
    check(bool(X), f"Kreuzung mit Abzweig nach oben gefunden ({X})")
    late = pg.evaluate("""(()=>{ const r=G.players['demo-0'], {x,y}=window.__X;
      Object.assign(r,{state:'play', ix:x, iy:y, p:.3, dir:'r', next:'r', moving:true}); const t0=r.turns;
      setDir('demo-0','u'); return {dir:r.dir, ix:r.ix, iy:r.iy, p:r.p, turned:r.turns-t0}; })()""")
    check(late["dir"] == "u" and late["ix"] == X["x"] and late["iy"] == X["y"] and abs(late["p"] - .3) < 1e-9 and late["turned"] == 1,
          f"Kurven-Toleranz: 0.3 Felder hinter der Kreuzung biegt er dort noch ab ({late})")
    miss = pg.evaluate("""(()=>{ const r=G.players['demo-0'], {x,y}=window.__X;
      Object.assign(r,{state:'play', ix:x, iy:y, p:.6, dir:'r', next:'r', moving:true});
      setDir('demo-0','u'); return {dir:r.dir, next:r.next, ix:r.ix}; })()""")
    check(miss["dir"] == "r" and miss["next"] == "u", f"Zu spät (0.6 Felder): kein Abbiegen, Richtung bleibt vorgemerkt ({miss})")
    pg.wait_for_timeout(250)
    check(pg.locator(".mini").nth(0).locator(".arr.u.on.wait").count() == 1, "Handy: vorgemerkter Pfeil leuchtet und blinkt")
    check(wait(pg, "G.players['demo-0'].dir === 'u' || !G.players['demo-0'].moving", 6000) and pg.evaluate("G.players['demo-0'].dir") == "u"
          and pg.evaluate("G.players['demo-0'].ix") != X["x"], "Vorgemerkte Abbiegung wird an der nächsten passenden Kreuzung ausgeführt")
    pg.wait_for_timeout(250)
    check(pg.locator(".mini").nth(0).locator(".arr.u.on").count() == 1 and pg.locator(".mini").nth(0).locator(".arr.wait").count() == 0,
          "Handy: nach dem Abbiegen hört der Pfeil auf zu blinken")
    diag = pg.evaluate("""(()=>{ const r=G.players['demo-0'], {x,y}=window.__X, out=[];
      Object.assign(r,{ix:x-1, iy:y, p:.7, dir:'r', next:'r', moving:true});
      setDir('demo-0','r','u'); out.push(r.next); r.next='r'; setDir('demo-0','u','r'); out.push(r.next);
      r.next='r'; setDir('demo-0','l','u'); out.push(r.dir); return out; })()""")
    check(diag[:2] == ["u", "u"] and diag[2] == "l", f"Schräger Stick: Abbiegung gewinnt, klar rückwärts kehrt um ({diag})")
    # Joystick schräg nach rechts oben ziehen, während der Wichtel nach rechts läuft -> oben vorgemerkt
    pg.evaluate("""(()=>{ const r=G.players['demo-0'], {x,y}=window.__X; Object.assign(r,{ix:x-1, iy:y, p:.7, dir:'r', next:'r', moving:true}); })()""")
    pg.mouse.move(cx, cy); pg.mouse.down(); pg.mouse.move(cx + bb["width"]*.2, cy - bb["height"]*.22, steps=3)
    pg.wait_for_timeout(200)
    check(pg.evaluate("G.players['demo-0'].next") == "u", "Joystick schräg rechts-oben bei Lauf nach rechts merkt oben vor")
    pg.mouse.up(); pg.wait_for_timeout(100)
    check(pg.evaluate("G.players['demo-0'].next") == "u" or pg.evaluate("G.players['demo-0'].dir") == "u", "Loslassen überschreibt die vorgemerkte Richtung nicht")
    pg.evaluate("(()=>{ G.snow.forEach(s=>{ s.wait=0; }); for (const r of Object.values(G.players)) r.inv = 0; })()")
    check(abs(pg.evaluate("lvlSpeed().me") - 5.2) < 1e-9, "Tempo Level 1: 5.2 Felder/s")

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
