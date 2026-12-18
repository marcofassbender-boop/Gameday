"""Demo-Durchlauf für Plätzchenjagd (Playwright). Aufruf: python3 tests/e2e_plaetzchenjagd.py
Prüft alle Labyrinthe, Klassisch mit 2 Wichteln, Versus 1 gegen 1 (Power-ups, Klauen, Zeitende, Siegerehrung)
und eine Person allein im Tab-Testmodus (?local=1, startet dafür kurz einen Server auf Port 8103)."""
import pathlib, subprocess, sys, time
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
    pg.on("dialog", lambda d: d.accept())
    pg.goto(URL)
    check(pg.locator("a[href='index.html']").count() == 1, "Link zurück zur Startseite")
    # Labyrinthe: jedes zusammenhängend, symmetrisch, ohne Sackgassen, gleiche Hütte, Start- und Versus-Punkte frei
    mz = pg.evaluate("""(()=>MAZES.map(M=>{ const R=M.rows;
      const open=(x,y)=>y>=0&&y<MH&&!'#H-'.includes(R[y][(x+MW)%MW]);
      let cells=[],dead=0; for(let y=0;y<MH;y++)for(let x=0;x<MW;x++) if(open(x,y)){ cells.push(y*MW+x);
        if([[1,0],[-1,0],[0,1],[0,-1]].filter(([a,b])=>open(x+a,y+b)).length<2) dead++; }
      const seen=new Set([cells[0]]),q=[cells[0]]; while(q.length){ const i=q.pop(),x=i%MW,y=(i/MW)|0;
        for(const [a,b] of [[1,0],[-1,0],[0,1],[0,-1]]){ const nx=(x+a+MW)%MW,ny=y+b,n=ny*MW+nx; if(open(nx,ny)&&!seen.has(n)){seen.add(n);q.push(n);} } }
      const house = R[DOOR_OUT.y+1][DOOR_OUT.x]==='-' && R[HOUSE_IN.y][HOUSE_IN.x]==='H' && [11,13,15].every(x=>R[9][x]==='H') && open(DOOR_OUT.x,DOOR_OUT.y);
      const spawns = open(SPAWN.x,SPAWN.y) && VS_SPAWN.every(p=>open(p.x,p.y) && !'o'.includes(R[p.y][p.x]));
      return {name:M.name, dead, all:seen.size===cells.length, sym:R.every(r=>r===[...r].reverse().join('')),
              size:R.length===MH && R.every(r=>r.length===MW), house, spawns, canes:R.join('').split('o').length-1,
              crumbs:R.join('').split('.').length-1, sig:R.join('')}; }))()""")
    check(len(mz) >= 5, f"Mindestens 5 Labyrinthe ({len(mz)})")
    check(len({m["sig"] for m in mz}) == len(mz), "Alle Labyrinthe sind verschieden")
    for m in mz:
        ok = m["all"] and m["dead"] == 0 and m["sym"] and m["size"] and m["house"] and m["spawns"] and m["canes"] >= 4 and m["crumbs"] > 150
        check(ok, f"Labyrinth {m['name']}: zusammenhängend, symmetrisch, ohne Sackgassen, Hütte/Start ok "
                  f"({ {k: v for k, v in m.items() if k != 'sig'} })")
    # Snowman-KI: in jedem Labyrinth findet ein Schneemann von der Hüttentür überall hin (Breitensuche mit passable)
    reach = pg.evaluate("""(()=>MAZES.map((M,i)=>{ MAZE=M.rows; const s={snow:true,mode:'chase'};
      const seen=new Set([DOOR_OUT.y*MW+DOOR_OUT.x]), q=[[DOOR_OUT.x,DOOR_OUT.y]];
      while(q.length){ const [x,y]=q.pop(); for(const d of DIRS){ const nx=wrapX(x+DX[d]), ny=y+DY[d], n=ny*MW+nx; if(!seen.has(n)&&passable(s,nx,ny)){seen.add(n);q.push([nx,ny]);} } }
      let need=0; for(let y=0;y<MH;y++)for(let x=0;x<MW;x++) if('. o'.includes(M.rows[y][x])) need++;
      return seen.size===need; }).concat([MAZE=MAZES[0].rows][0] && []))()""")
    check(all(reach), f"Schneemänner erreichen in jedem Labyrinth jeden Gang ({reach})")

    pg.get_by_text("Demo ohne Handys").click()
    pg.wait_for_timeout(600)
    check(pg.locator(".slot:not(.empty)").count() == 2, "Zwei Demo-Wichtel in der Lobby")
    check(pg.locator("[data-opt='Modus:versus'].on").count() == 1 and "versus" in pg.locator("[data-start]").inner_text().lower(),
          "Zu zweit ist Versus vorausgewählt")
    pg.locator("[data-opt='Modus:classic']").click()
    pg.wait_for_timeout(200)
    check(pg.locator("[data-opt='Modus:classic'].on").count() == 1 and pg.locator("[data-opt='Zeit:3']").count() == 0, "Klassisch gewählt, keine Zeitwahl")
    pg.screenshot(path=str(SHOTS / "pj_1_lobby.png"))
    pg.locator("[data-start]").click()
    pg.wait_for_timeout(500)
    check(pg.evaluate("S.phase") == "game" and pg.evaluate("G.phase") == "ready", "Spiel startet mit Countdown")
    check(pg.locator(".mini .stick").count() == 2, "Beide Handys zeigen den Joystick")
    pg.wait_for_timeout(200)
    check("null" not in pg.locator(".hud").inner_text().lower() and "undefined" not in pg.locator(".hud").inner_text().lower(), "Seitenleiste ohne leere Werte")
    check(pg.evaluate("G.vs") is False and pg.evaluate("MAZES[G.maze].name") == "Backstube", "Klassisch zu zweit, erstes Labyrinth Backstube")
    pg.evaluate("G.itemT = 1e9")   # für die folgenden Prüfungen keine zufälligen Power-ups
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
    pg.evaluate("(()=>{ G.item=null; G.itemT=1e9; G.snowIce=0; G.fright=0; G.snow.forEach(s=>s.fr=false); const r=G.players['demo-1']; r.inv=0; const s=G.snow[1]; Object.assign(s,{mode:'chase',ix:r.ix,iy:r.iy,p:r.p,dir:r.dir}); })()")
    pg.wait_for_timeout(150)
    check(pg.evaluate("G.players['demo-1'].lives") == 2 and pg.evaluate("G.players['demo-1'].state") == "frozen", "Erwischt: eingefroren, ein Leben weniger")
    pg.wait_for_timeout(400)
    check("Eingefroren" in pg.locator(".mini").nth(1).locator(".st").inner_text(), "Handy zeigt Eingefroren")

    # Level geschafft
    pg.evaluate("(()=>{ G.crumbs.clear(); G.canes.clear(); })()")
    check(wait(pg, "G.phase === 'clear'"), "Alle Krümel weg: Level geschafft")
    check(wait(pg, "G.level === 2 && G.crumbs.size > 100"), "Level 2 mit neuen Krümeln")
    check(pg.evaluate("MAZES[G.maze].name") == "Tannenwald" and pg.evaluate("MAZE === MAZES[1].rows"), "Level 2: nächstes Labyrinth (Reihenfolge)")
    check(pg.evaluate("G.total === G.crumbs.size + G.canes.size"), "Krümelzahl passt zum neuen Labyrinth")
    order = pg.evaluate("[1,2,3,4,5,6,7].map(mazeFor)")
    check(order == [0, 1, 2, 3, 4, 0, 1], f"Reihenfolge: alle Labyrinthe, dann von vorn ({order})")
    rnd = pg.evaluate("(()=>{ const keep=[G.mazeMode,G.mazeBag]; G.mazeMode='random'; G.mazeBag=[]; const o=[]; for(let l=1;l<=20;l++) o.push(mazeFor(l)); [G.mazeMode,G.mazeBag]=keep; return o; })()")
    n = pg.evaluate("MAZES.length")
    check(all(sorted(rnd[i:i+n]) == list(range(n)) for i in range(0, 20 - n + 1, n)) and all(rnd[i] != rnd[i+1] for i in range(19)),
          f"Zufall: jedes Labyrinth einmal pro Durchgang, nie zweimal hintereinander ({rnd})")
    # Klassisch: Eisblock friert die Schneemänner ein
    pg.evaluate("(()=>{ const r=G.players['demo-0']; G.item={type:'ice',x:r.ix,y:r.iy,t:5}; takeItem(r); })()")
    check(pg.evaluate("G.snowIce > 2.5"), "Klassisch: Eisblock friert die Schneemänner ein")
    pg.evaluate("G.snowIce = 0; G.itemT = 1e9")

    # Game over
    pg.evaluate("(()=>{ for(const r of Object.values(G.players)){ r.state='out'; r.lives=0; } })()")
    check(wait(pg, "G.phase === 'over' && document.querySelector('.over')"), "Alle raus: Game over mit Rangliste")
    pg.wait_for_timeout(400)
    check(pg.locator(".mini").nth(0).locator(".endcard").count() == 1, "Handy zeigt Ergebnis-Karte")
    check(pg.locator(".mini .endcard.win").count() + pg.locator(".mini .endcard.tie").count() >= 1, "Ein Handy zeigt Sieg oder Gleichstand")
    check(len(pg.evaluate("JSON.parse(localStorage.getItem('pj-best-demo'))") or []) >= 1, "Bestenliste gespeichert (Demo-Liste)")
    check(not pg.evaluate("localStorage.getItem('pj-best')"), "Demo schreibt nicht in die echte Bestenliste")
    classic_best = pg.evaluate("localStorage.getItem('pj-best-demo')")
    pg.screenshot(path=str(SHOTS / "pj_4_gameover.png"))
    pg.locator("[data-again]").click()
    pg.wait_for_timeout(300)
    check(pg.evaluate("G.phase") == "ready" and pg.evaluate("G.level") == 1 and pg.evaluate("MAZES[G.maze].name") == "Backstube", "Nochmal spielen startet neu (Labyrinth 1)")

    # ===================== VERSUS 1 gegen 1 =====================
    pg.evaluate("window.__fx=[]; window.PartyFX={ sfx:n=>window.__fx.push(n) }")   # Ton-Haken prüfen
    pg.locator("button", has_text="Zur Lobby").first.click()
    pg.wait_for_timeout(300)
    pg.locator("[data-opt='Modus:versus']").click(); pg.wait_for_timeout(150)
    pg.locator("[data-opt='Zeit:2']").click(); pg.wait_for_timeout(150)
    pg.locator("[data-opt='Labyrinthe:random']").click(); pg.wait_for_timeout(150)
    check(pg.locator("[data-opt='Zeit:2'].on").count() == 1 and pg.evaluate("S.vsMin") == 2 and pg.evaluate("S.mazeMode") == "random", "Lobby: Versus, 2 Min, Zufall gewählt")
    check(pg.locator("text=Bestenliste Versus").count() == 0, "Noch keine Versus-Bestenliste")
    pg.screenshot(path=str(SHOTS / "pj_5_versus_lobby.png"))
    pg.locator("[data-start]").click()
    pg.wait_for_timeout(300)
    check(pg.evaluate("G.vs") and abs(pg.evaluate("G.timeLeft") - 120) < .5, "Versus startet mit 2:00")
    a0 = pg.evaluate("[G.players['demo-0'].ix, G.players['demo-0'].iy, G.players['demo-1'].ix, G.players['demo-1'].iy]")
    check(a0 == [6, 19, 20, 19], f"Versus: eigene Startpunkte unten links/rechts ({a0})")
    check(pg.locator(".vclock").count() == 1, "Beamer zeigt die Versus-Uhr")
    check(wait(pg, "G.phase === 'play'"), "Versus läuft")
    pg.evaluate("G.itemT = 1e9")
    pg.wait_for_timeout(300)
    check(pg.evaluate("G.timeLeft") < 120, "Uhr läuft")
    check("platz" in pg.locator(".mini").nth(0).locator(".lives").inner_text().lower(), "Handy zeigt Zeit und Platz statt Herzen")
    # Power-up Turbo
    pg.evaluate("(()=>{ const r=G.players['demo-0']; G.item={type:'turbo',x:r.ix,y:r.iy,t:5}; takeItem(r); })()")
    check(pg.evaluate("G.players['demo-0'].turbo") > 4.5 and pg.evaluate("G.item") is None, "Turbo eingesammelt")
    pg.wait_for_timeout(350)
    check("turbo" in pg.locator(".mini").nth(0).locator(".fxrow").inner_text().lower(), "Handy zeigt aktives Turbo")
    check("turbo" in pg.locator(".hud").inner_text().lower(), "Beamer zeigt Turbo an der Spielerkarte")
    # Magnet zieht Krümel in der Nähe an
    mg = pg.evaluate("""(()=>{ const r=G.players['demo-0']; G.item={type:'magnet',x:r.ix,y:r.iy,t:5}; takeItem(r);
      const before=r.crumbsEaten; const near=[...G.crumbs].filter(i=>{ const x=i%MW,y=(i/MW)|0; return Math.hypot(x-posX(r),y-posY(r))<2.2; }).length;
      magnetPull(r); return {near, got:r.crumbsEaten-before, mag:r.magnet}; })()""")
    check(mg["mag"] > 6 and mg["got"] >= mg["near"], f"Magnet zieht nahe Krümel an ({mg})")
    # Eisblock friert den Gegner 2 s ein
    pg.evaluate("(()=>{ const r=G.players['demo-0']; G.item={type:'ice',x:r.ix,y:r.iy,t:5}; takeItem(r); })()")
    ice = pg.evaluate("[G.players['demo-1'].ice, G.players['demo-1'].iceBy, G.players['demo-0'].ice, G.snowIce]")
    check(ice[0] > 1.5 and ice[1] == "demo-0" and ice[2] == 0 and ice[3] == 0, f"Versus: Eisblock friert nur den Gegner ein ({ice})")
    p1 = pg.evaluate("[G.players['demo-1'].ix, G.players['demo-1'].iy, G.players['demo-1'].p]")
    pg.wait_for_timeout(500)
    check(pg.evaluate("[G.players['demo-1'].ix, G.players['demo-1'].iy, G.players['demo-1'].p]") == p1, "Eingefrorener Gegner bewegt sich nicht")
    check("eisblock von anna" in pg.locator(".mini").nth(1).locator(".st").inner_text().lower(), "Handy des Gegners: Eisblock von Anna!")
    pg.screenshot(path=str(SHOTS / "pj_6_versus_powerups.png"))
    pg.evaluate("G.players['demo-1'].ice = 0; G.players['demo-1'].iceBy = null")
    # Ohne Zuckerrausch kann man im Versus keinen geschmolzenen Schneemann fangen
    nf = pg.evaluate("""(()=>{ const r=G.players['demo-1'], s=G.snow[0]; G.fright=5; r.rush=0; r.inv=0; const sc=r.score;
      Object.assign(s,{mode:'chase',fr:true,ix:r.ix,iy:r.iy,p:r.p,dir:r.dir}); update(1/120); return {mode:s.mode, d:r.score-sc, st:r.state}; })()""")
    check(nf["mode"] == "chase" and nf["d"] == 0 and nf["st"] == "play", f"Versus: ohne Rausch kein Schneemann-Fang ({nf})")
    # Zuckerrausch + Rempeln = Punkte klauen
    pg.evaluate("(()=>{ for (const s of G.snow){ s.mode='house'; s.wait=99; s.fr=false; } G.fright=0; })()")
    st = pg.evaluate("""(()=>{ const a=G.players['demo-0'], b=G.players['demo-1']; const i=[...G.canes][0];
      a.score=0; b.score=500; b.inv=0; b.rush=0; eatAt(a, i%MW, (i/MW)|0); const rush=a.rush;
      Object.assign(b,{ix:a.ix,iy:a.iy,p:a.p,dir:a.dir,state:'play'}); update(1/120);
      return {rush, a:a.score, b:b.score, bst:b.state, steals:a.steals, knock:b.knockBy}; })()""")
    check(st["rush"] > 1 and st["b"] == 400 and st["a"] in (150, 160) and st["bst"] == "frozen" and st["steals"] == 1 and st["knock"] == "demo-0",
          f"Zuckerrausch-Rempler klaut 20 % und friert den Gegner ein ({st})")
    pg.wait_for_timeout(350)
    check("anna hat dir punkte geklaut" in pg.locator(".mini").nth(1).locator(".st").inner_text().lower(), "Handy des Gegners meldet den Klau")
    check("rausch" in pg.locator(".mini").nth(0).locator(".st").inner_text().lower(), "Handy im Rausch: Ramm die anderen")
    pg.screenshot(path=str(SHOTS / "pj_7_versus_klau.png"))
    check(wait(pg, "G.players['demo-1'].state === 'play'", 4000) and pg.evaluate("[G.players['demo-1'].ix, G.players['demo-1'].iy]") == [20, 19]
          and pg.evaluate("G.players['demo-1'].inv") > 0, "Geklauter Wichtel startet wieder an seinem Startpunkt, kurz geschützt")
    # Beide im Rausch: nichts passiert
    bo = pg.evaluate("""(()=>{ const a=G.players['demo-0'], b=G.players['demo-1']; a.rush=b.rush=3; b.inv=0; G.fright=3; const s=[a.score,b.score];
      Object.assign(b,{ix:a.ix,iy:a.iy,p:a.p,dir:a.dir}); update(1/120); return [a.score-s[0], b.score-s[1], b.state]; })()""")
    check(bo == [0, 0, "play"], f"Beide im Rausch: kein Klau ({bo})")
    pg.evaluate("(()=>{ for (const r of Object.values(G.players)){ r.rush=0; r.inv=0; } G.fright=0; })()")
    # Schneemann erwischt im Versus: 100 Punkte weg, keine Leben
    cg = pg.evaluate("""(()=>{ const r=G.players['demo-0'], s=G.snow[1]; r.score=350; r.inv=0; const lv=r.lives;
      Object.assign(s,{mode:'chase',fr:false,ix:r.ix,iy:r.iy,p:r.p,dir:r.dir}); update(1/120); s.mode='house'; s.wait=99; return [r.score, r.state, r.lives===lv]; })()""")
    check(cg == [250, "frozen", True], f"Versus: Schneemann kostet 100 Punkte, kein Leben ({cg})")
    # Bots spielen eine Weile (mit Power-ups) ohne Fehler
    pg.evaluate("(()=>{ G.itemT=0.5; for (const s of G.snow){ s.wait=0; } })()")
    pg.get_by_text("Bots: aus").click()
    check(wait(pg, "!!G.item", 4000), "Power-up taucht im Labyrinth auf")
    pg.wait_for_timeout(2500)
    pg.screenshot(path=str(SHOTS / "pj_8_versus_spiel.png"))
    pg.get_by_text("Bots: an").click()
    check(len(set(pg.evaluate("window.__fx"))) >= 3 and "power" in pg.evaluate("window.__fx"), f"Ton-Haken PartyFX.sfx wird aufgerufen ({sorted(set(pg.evaluate('window.__fx')))[:8]})")
    # Labyrinth geschafft im Versus: nächstes (zufälliges) Labyrinth, Uhr läuft weiter
    m1 = pg.evaluate("G.maze"); t1 = pg.evaluate("G.timeLeft")
    pg.evaluate("(()=>{ G.crumbs.clear(); G.canes.clear(); })()")
    check(wait(pg, "G.level === 2 && G.phase !== 'clear'", 8000) and pg.evaluate("G.maze") != m1 and pg.evaluate("G.timeLeft") <= t1, "Versus: nächstes Labyrinth, Zeit läuft weiter")
    # Zeit um: Siegerehrung
    pg.evaluate("(()=>{ G.phase='play'; G.players['demo-0'].score=1230; G.players['demo-1'].score=880; G.timeLeft=0.3; })()")
    check(wait(pg, "G.phase === 'timeup'", 3000), "Zeit um: ZEIT!-Ansage")
    check(wait(pg, "G.phase === 'over' && document.querySelector('.over .finale')", 5000), "Versus-Siegerehrung erscheint")
    check("anna" in pg.locator(".finale .wname").inner_text().lower() and pg.locator(".over .confetti").count() == 1, "Siegerin groß mit Konfetti")
    check(pg.locator(".finale .rank li").count() == 2 and "geklaut" in pg.locator(".finale .rank").inner_text().lower(), "Rangliste mit 2 Plätzen und Werten")
    pg.wait_for_timeout(500)
    check(pg.locator(".mini").nth(0).locator(".endcard.win").count() == 1 and "sieg" in pg.locator(".mini").nth(0).inner_text().lower(), "Handy Anna: SIEG!")
    check(pg.locator(".mini").nth(1).locator(".endcard.lose").count() == 1 and "platz 2" in pg.locator(".mini").nth(1).inner_text().lower()
          and "sieg für anna" in pg.locator(".mini").nth(1).inner_text().lower(), "Handy Ben: Platz 2, Sieg für Anna")
    check("geklaut" in pg.locator(".mini").nth(0).inner_text().lower(), "Handy zeigt Statistik")
    vsb = pg.evaluate("JSON.parse(localStorage.getItem('pj-best-vs-demo'))") or []
    check(len(vsb) == 2 and vsb[0]["score"] >= 1230 and vsb[0]["name"] == "Anna", f"Versus-Bestenliste (Demo) gespeichert ({vsb})")
    check(not pg.evaluate("localStorage.getItem('pj-best-vs')"), "Demo schreibt nicht in die echte Versus-Liste")
    check(pg.evaluate("localStorage.getItem('pj-best-demo')") == classic_best, "Klassik-Bestenliste bleibt unverändert")
    pg.wait_for_timeout(900)
    pg.screenshot(path=str(SHOTS / "pj_9_versus_sieg.png"))
    # Gleichstand
    pg.evaluate("(()=>{ G.players['demo-0'].score=G.players['demo-1'].score=500; G.seq++; renderOver(); pushViews(); })()")
    pg.wait_for_timeout(400)
    check("unentschieden" in pg.locator(".over").inner_text().lower() and pg.locator(".mini .endcard.tie").count() == 2, "Gleichstand: Unentschieden, beide Handys Gleichstand")
    pg.screenshot(path=str(SHOTS / "pj_10_versus_gleichstand.png"))
    pg.locator("[data-again]").click()
    pg.wait_for_timeout(300)
    check(pg.evaluate("G.vs && G.phase === 'ready' && G.timeLeft === 120"), "Revanche startet neues Versus")
    pg.locator("button", has_text="Zur Lobby").first.click()
    pg.wait_for_timeout(300)
    check(pg.locator("text=Bestenliste Versus").count() == 1, "Lobby zeigt Versus-Bestenliste")

    # Handy im Hochformat (eigene Seite): Joystick bleibt bedienbar
    ph = b.new_page(viewport={"width": 844, "height": 390}, has_touch=True)
    ph.on("pageerror", lambda e: errors.append(f"JS Handy: {e}"))
    ph.goto(URL + "?join=ABCD")
    check(ph.locator("input").count() == 1, "Handy fragt nach dem Namen")

    # ===================== Eine Person allein (Tab-Testmodus ?local=1 über HTTP) =====================
    srv = subprocess.Popen([sys.executable, "-m", "http.server", "8103"], cwd=str(ROOT), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        time.sleep(1)
        ctx = b.new_context(viewport={"width": 1500, "height": 900})
        hp = ctx.new_page(); hp.on("pageerror", lambda e: errors.append(f"JS Tab-Host: {e}"))
        hp.goto("http://localhost:8103/plaetzchenjagd.html?local=1")
        hp.evaluate("localStorage.removeItem('pj-host-v1')")
        hp.get_by_text("Spiel öffnen").click(); hp.wait_for_timeout(400)
        code = hp.evaluate("S.code")
        tp = ctx.new_page(); tp.on("pageerror", lambda e: errors.append(f"JS Tab-Handy: {e}"))
        tp.set_viewport_size({"width": 844, "height": 390})
        tp.goto(f"http://localhost:8103/plaetzchenjagd.html?join={code}&local=1")
        tp.fill("input", "Solo"); tp.get_by_text("Beitreten").click()
        check(wait(hp, "S.players.length === 1"), "Tab-Testmodus: eine Person tritt bei")
        hp.wait_for_timeout(300)
        check(hp.locator("[data-opt='Modus:classic'].on").count() == 1 and hp.locator("[data-start]").is_enabled(), "Allein: Klassisch vorausgewählt, Start möglich")
        hp.locator("[data-opt='Modus:versus']").click(); hp.wait_for_timeout(200)
        check(hp.locator("[data-start]").is_disabled() and hp.locator("text=Versus braucht mindestens 2 Handys").count() == 1, "Allein: Versus gesperrt mit Hinweis")
        hp.locator("[data-opt='Modus:classic']").click(); hp.wait_for_timeout(200)
        hp.locator("[data-start]").click()
        check(wait(hp, "G && G.phase === 'play'", 6000) and not hp.evaluate("G.vs"), "Allein: Klassisch läuft")
        check(wait(tp, "!!document.querySelector('.stick')", 4000), "Handy-Tab zeigt den Joystick")
        hp.evaluate("(()=>{ for(const r of Object.values(G.players)){ r.state='out'; r.lives=0; } })()")
        check(wait(tp, "!!document.querySelector('.endcard.solo')", 5000), "Handy-Tab: Ergebnis-Karte allein (Game over)")
        tp.screenshot(path=str(SHOTS / "pj_11_handy_ende.png"))
        ctx.close()
    finally:
        srv.terminate()
    b.close()

print("\n" + ("ALLES OK" if not errors else f"{len(errors)} FEHLER:\n  " + "\n  ".join(errors)))
