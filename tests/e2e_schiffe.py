"""Demo-Durchlauf für Schiffe versenken (Playwright). Aufruf: python3 tests/e2e_schiffe.py"""
import pathlib, sys
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
SHOTS = ROOT / "tests" / "screenshots"; SHOTS.mkdir(parents=True, exist_ok=True)
URL = (ROOT / "schiffe-versenken.html").as_uri()
errors = []

def check(cond, msg):
    print(("OK   " if cond else "FAIL ") + msg)
    if not cond: errors.append(msg)

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1700, "height": 1000})
    pg.on("pageerror", lambda e: errors.append(f"JS: {e}"))
    pg.goto(URL)
    pg.get_by_text("Demo ohne Handys").click()
    pg.wait_for_timeout(500)
    pg.get_by_text("Schiffe platzieren").click()
    pg.wait_for_timeout(400)
    pg.screenshot(path=str(SHOTS / "bs_1_place.png"))

    anna = pg.locator(".mini").nth(0)
    grid = anna.locator(".board").first
    box = grid.bounding_box(); cell = box["width"] / 20
    def at(x, y): return (box["x"] + (x + .5) * cell, box["y"] + (y + .5) * cell)

    # 1) Tippen: erstes Schiff (6er, ausgewählt) auf A1 setzen
    pg.mouse.click(*at(0, 0))
    pg.wait_for_timeout(100)
    check(grid.locator(".ship").count() == 1, "Tippen setzt 6er-Schiff")
    # 2) Ziehen: nächstes Tray-Schiff (5er) per Drag auf C5
    tray = anna.locator(".tship").nth(1).bounding_box()
    pg.mouse.move(tray["x"] + 5, tray["y"] + 5); pg.mouse.down()
    pg.mouse.move(*at(2, 4), steps=8); pg.mouse.up()
    pg.wait_for_timeout(100)
    check(grid.locator(".ship").count() == 2, "Ziehen setzt 5er-Schiff")
    # 3) Berühren verboten: 5er direkt neben das 6er -> abgelehnt
    pg.mouse.click(*at(0, 1))
    pg.wait_for_timeout(100)
    check(grid.locator(".ship").count() == 2, "Berührung wird abgelehnt")
    check("berühren" in anna.locator(".hint").inner_text(), "Hinweis bei Berührung")
    # 4) Rest zufällig, dann festlegen
    anna.get_by_text("Zufällig").click()
    pg.wait_for_timeout(100); anna.screenshot(path=str(SHOTS / "bs_1b_phone_fleet.png"))
    anna.get_by_text("Flotte festlegen").click()
    pg.wait_for_timeout(300)
    check(anna.get_by_text("Flotte steht").count() == 1, "Anna ist gesperrt")
    pg.get_by_text("Bots: Flotten").click()
    pg.wait_for_timeout(400)
    check("ist dran" in pg.locator(".host .turn").inner_text().lower(), "Gefecht beginnt")
    turn_pid = pg.evaluate("S.turn"); idx_turn = int(turn_pid.split("-")[1])
    me_ph, other_ph = pg.locator(".mini").nth(idx_turn), pg.locator(".mini").nth(1 - idx_turn)
    check(me_ph.get_by_text("Du bist dran!").count() == 1, "Handy am Zug zeigt „Du bist dran!“")
    check(me_ph.get_by_role("button", name="⚓ Verteidigen (2)").count() == 1, "Verteidigen-Knopf direkt in der Zugleiste")
    check(other_ph.get_by_text("Zielt auf deine Flotte").count() == 1, "Anderes Handy: Gegner ist dran")
    check(pg.locator(".host .arc-tag").first.inner_text().find("zielt hierauf") >= 0 or pg.locator(".host .arc-tag").nth(1).inner_text().find("zielt hierauf") >= 0, "Beamer markiert das Ziel-Feld")
    me_ph.screenshot(path=str(SHOTS / "bs_2a_phone_turn.png"))
    me_ph.get_by_role("button", name="⚓ Verteidigen (2)").click(); pg.wait_for_timeout(150)
    check(me_ph.get_by_text("Verschieb ein unbeschädigtes Schiff").count() == 1, "Verteidigen öffnet den Verschiebe-Modus")
    me_ph.get_by_role("button", name="🎯 Doch schießen").click(); pg.wait_for_timeout(150)
    pg.screenshot(path=str(SHOTS / "bs_2_battle.png"))

    # Manueller Joker-Schuss vom Handy, das dran ist
    turn = pg.evaluate("S.turn")
    ph = pg.locator(".mini").nth(0 if turn == "demo-0" else 1)
    ph.get_by_role("tab").nth(1).click()
    pg.wait_for_timeout(500)
    ab = ph.locator(".board").nth(1)
    ab.locator(".c").nth(10 * 20 + 10).click()
    ph.locator(".jbtn").click()
    check(ab.locator(".c.pv").count() == 4, "Joker-Vorschau zeigt 4 Nachbarn")
    ph.locator(".fire").click()
    pg.wait_for_timeout(300)
    opp = "demo-1" if turn == "demo-0" else "demo-0"
    check(len(pg.evaluate(f"S.shots['{opp}']")) == 5, "Joker trifft 5 Felder")
    check(pg.evaluate(f"S.jokers['{turn}']") == 2, "Joker verbraucht")
    pg.screenshot(path=str(SHOTS / "bs_3_joker.png"))
    ph.screenshot(path=str(SHOTS / "bs_3_phone.png"))

    # Verteidigungsjoker über die Handy-Oberfläche: Schiff verschieben
    mover = pg.evaluate("S.turn"); other = pg.evaluate("opp(S.turn)")
    mp = pg.locator(".mini").nth(0 if mover == "demo-0" else 1)
    plan = pg.evaluate(f"""(()=>{{ const f=S.fleets['{mover}'], sh=S.shots['{mover}'];
      for (let k=0;k<f.length;k++){{ const d=shapeOf(f[k]).d;
        for (let y=0;y<N;y++) for (let x=0;x<N;x++){{ const c=moveCells(f,k,{{x,y,d}},sh); if(c) return {{k, from:f[k][0], to:c[0], cells:c}}; }} }} }})()""")
    mp.get_by_role("tab", name="🛡 Meine Flotte").click(); pg.wait_for_timeout(500)
    mp.get_by_text("Schiff verschieben (2)").click(); pg.wait_for_timeout(150)
    db = mp.locator(".board").nth(0)
    db.locator(".c").nth(plan["from"]).click(); pg.wait_for_timeout(100)
    db.locator(".c").nth(plan["to"]).click(); pg.wait_for_timeout(100)
    check(db.locator(".c.pv-ok").count() == len(plan["cells"]), "Vorschau für neue Stelle ist grün")
    mp.screenshot(path=str(SHOTS / "bs_3d_move.png"))
    mp.get_by_text("Hierhin verschieben").click(); pg.wait_for_timeout(300)
    check(pg.evaluate(f"S.fleets['{mover}'][{plan['k']}]") == plan["cells"], "Schiff wurde verschoben")
    check(pg.evaluate(f"S.moves['{mover}']") == 1, "Verteidigungsjoker verbraucht")
    check(pg.evaluate("S.turn") == other, "Zug geht an den Gegner")
    check("Verteidigungsjoker" in pg.locator(".shotmsg").inner_text(), "Beamer meldet Verschieben")
    # Regeln: getroffenes Schiff / beschossene Stelle werden abgelehnt
    pg.evaluate("botShot(false)"); pg.wait_for_timeout(200)
    t2 = pg.evaluate("S.turn")
    bad = pg.evaluate(f"""(()=>{{ const f=S.fleets['{t2}'], sh=S.shots['{t2}'];
      const shot = +Object.keys(sh)[0]; const k = f.findIndex(c=>!c.some(i=>sh[i])); const [x,y]=xy(shot);
      return {{k, s:{{x,y,d:'h'}}}}; }})()""") if pg.evaluate(f"Object.keys(S.shots['{pg.evaluate('S.turn')}']).length") else None
    if bad:
        before = pg.evaluate("S.seq")
        pg.evaluate(f"demoPhones.find(p=>p.pid==='{t2}').send({{t:'move',k:{bad['k']},s:{{x:{bad['s']['x']},y:{bad['s']['y']},d:'h'}}}})"); pg.wait_for_timeout(200)
        check(pg.evaluate("S.seq") == before, "Verschieben auf beschossene Stelle wird abgelehnt")

    # Ein Schiff gezielt versenken: Ziel-Flotte vom Host holen, letztes Feld zuletzt
    for _ in range(40):
        t = pg.evaluate("S.turn"); o = pg.evaluate("opp(S.turn)")
        ship = pg.evaluate(f"S.fleets['{o}'].find(c=>c.length===2 && !c.every(i=>S.shots['{o}'][i]==='h'))")
        free = [i for i in ship if pg.evaluate(f"S.shots['{o}'][{i}]") is None]
        if not free: continue
        pg.evaluate(f"demoPhones.find(p=>p.pid==='{t}').send({{t:'shoot',i:{free[0]},joker:false}})"); pg.wait_for_timeout(150)
        if pg.locator(".host .ship.sunk").count(): break
    check(pg.locator(".host .ship.sunk").count() >= 1, "Versenktes Schiff erscheint als Ganzes")
    pg.screenshot(path=str(SHOTS / "bs_3b_sunk.png"))
    sp = pg.locator(".mini").nth(0 if pg.evaluate("S.last.by") == "demo-0" else 1)
    check(sp.locator(".ship.sunk").count() >= 1, "Versenktes Schiff auch auf dem Handy")
    sp.screenshot(path=str(SHOTS / "bs_3c_phone_sunk.png"))

    # Bis zum Ende schießen
    for _ in range(900):
        if pg.evaluate("S.phase") == "over": break
        pg.evaluate("botShot(false)"); pg.wait_for_timeout(95)
    check(pg.evaluate("S.phase") == "over", "Spiel endet")
    check(pg.locator(".host .ship.sunk").count() >= 12, "Versenkte Schiffe als Schiffsform auf dem Beamer")
    check("gewinnt" in pg.locator(".win").inner_text(), "Sieg auf dem Beamer")
    pg.wait_for_timeout(300)
    pg.screenshot(path=str(SHOTS / "bs_4_over.png"))

    # Handy-Viewport: Platzieren muss in 375px passen
    m = b.new_page(viewport={"width": 375, "height": 812}, has_touch=True, is_mobile=True)
    m.goto(URL + "?join=ABCD")
    check(m.locator("input").count() == 1, "Handy zeigt Namenseingabe")
    m.screenshot(path=str(SHOTS / "bs_5_phone_join.png"))
    b.close()

print("\n" + ("Alles grün." if not errors else "Fehler:\n- " + "\n- ".join(errors)))
sys.exit(1 if errors else 0)
