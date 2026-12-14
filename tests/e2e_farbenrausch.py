"""Demo-Durchlauf für Farbenrausch (Playwright). Aufruf: python3 tests/e2e_farbenrausch.py"""
import pathlib, sys
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
SHOTS = ROOT / "tests" / "screenshots"; SHOTS.mkdir(parents=True, exist_ok=True)
URL = (ROOT / "farbenrausch.html").as_uri()
errors = []

def check(cond, msg):
    print(("OK   " if cond else "FAIL ") + msg)
    if not cond: errors.append(msg)

def host_enter(pg):
    pg.evaluate("(()=>{ const b=hostRoot.querySelector('[data-enter]:not([disabled])'); if(b) b.click(); })()")

def phone_of(pg, pid):
    return pg.locator(".mini").nth(int(pid.split("-")[1]))

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1800, "height": 1000})
    pg.on("pageerror", lambda e: errors.append(f"JS: {e}"))
    pg.goto(URL)
    check(pg.locator(".cgrid").count() == 0, "Startbildschirm ohne Farbfeld")
    pg.get_by_text("Demo ohne Handys").click()
    pg.wait_for_timeout(600)
    check(pg.locator(".slot:not(.empty)").count() == 4, "Vier Demo-Spieler in der Lobby")
    check(len(set(pg.evaluate("COLORS"))) == pg.evaluate("NC"), "Alle Farben verschieden")
    # Eindeutigkeit: Abstand im OKLab-Farbraum (wahrnehmungsnah)
    dist = pg.evaluate("""(()=>{
      const lab = hex => { const c=[1,3,5].map(k=>{ const v=parseInt(hex.slice(k,k+2),16)/255; return v<=0.04045?v/12.92:((v+0.055)/1.055)**2.4; });
        const l=Math.cbrt(0.4122214708*c[0]+0.5363325363*c[1]+0.0514459929*c[2]), m=Math.cbrt(0.2119034982*c[0]+0.6806995451*c[1]+0.1073969566*c[2]), s=Math.cbrt(0.0883024619*c[0]+0.2817188376*c[1]+0.6299787005*c[2]);
        return [0.2104542553*l+0.7936177850*m-0.0040720468*s, 1.9779984951*l-2.4285922050*m+0.4505937099*s, 0.0259040371*l+0.7827717662*m-0.8086757660*s]; };
      const L = COLORS.map(lab); let far=9, adj=9;
      for (let i=0;i<NC;i++) for (let j=i+1;j<NC;j++){ const d=Math.hypot(L[i][0]-L[j][0],L[i][1]-L[j][1],L[i][2]-L[j][2]), g=dist(i,j);
        if (g>=3) far=Math.min(far,d); else if (g===1) adj=Math.min(adj,d); }
      return {far, adj}; })()""")
    print(f"     OKLab-Abstand: weit >= {dist['far']:.4f}, Nachbarn >= {dist['adj']:.4f}")
    check(dist["far"] >= 0.04, "Felder ab 3 Feldern Abstand deutlich verschieden (OKLab >= 0,04)")
    check(dist["adj"] >= 0.012, "Direkte Nachbarn unterscheidbar (OKLab >= 0,012)")
    pg.screenshot(path=str(SHOTS / "fr_1_lobby.png"))

    # ---------- Klassisch ----------
    pg.keyboard.press("Enter")                      # Enter startet
    pg.wait_for_timeout(300)
    check(pg.evaluate("S.phase") == "pick", "Enter startet die erste Runde")
    giver = pg.evaluate("S.cur.giver")
    gp = phone_of(pg, giver)
    check(gp.locator(".sw").count() == 4, "Hinweisgeber sieht vier Farben zur Auswahl")
    others = [f"demo-{i}" for i in range(4) if f"demo-{i}" != giver]
    pg.wait_for_timeout(200)
    check(phone_of(pg, others[0]).locator(".phone.idle").count() == 1 and phone_of(pg, others[0]).locator(".cgrid").count() == 0, "Andere sehen nur den dunklen Wartebildschirm")
    check(pg.locator(".step.now").inner_text() == "Farbe wählen", "Beamer zeigt Schritt Farbe wählen")
    check(pg.locator(".ann").count() == 1, "Beamer zeigt zum Spielstart eine Ansage-Karte")
    gp.locator(".sw").nth(2).click()
    gp.get_by_text("Diese Farbe nehmen").click()
    pg.wait_for_timeout(300)
    check(pg.evaluate("S.phase") == "say", "Nach der Wahl: Begriff sagen")
    check(pg.evaluate("S.cur.target") == pg.evaluate("S.cur.options[2]"), "Gewählte Farbe ist das Ziel")
    check(gp.locator(".bigsw").count() == 1, "Hinweisgeber sieht seine Farbe groß")
    check(phone_of(pg, others[0]).get_by_text("Hör zu!").count() == 1, "Ratende werden zum Zuhören aufgefordert")
    check("sagt jetzt laut einen Begriff" in pg.locator(".nowbox").inner_text(), "Beamer sagt, wer den Begriff sagt")
    pg.screenshot(path=str(SHOTS / "fr_2a_say.png"))
    gp.screenshot(path=str(SHOTS / "fr_2a_phone_say.png"))
    gp.get_by_text("Begriff gesagt").click()
    pg.wait_for_timeout(300)
    check(pg.evaluate("S.phase") == "guess", "Nach „Begriff gesagt“ wird getippt")
    check(gp.locator(".phone.idle").count() == 1, "Hinweisgeber wartet beim Tippen")
    check(pg.locator(".host .tg").count() == 0, "Beamer verrät das Ziel nicht")

    # Ein Mitspieler tippt per Handy: Farbfeld antippen, Lupe, Festlegen
    me = phone_of(pg, others[0])
    target = pg.evaluate("S.cur.target")
    W, H = pg.evaluate("W"), pg.evaluate("H")
    tx, ty = target % W, target // W
    grid = me.locator(".cgrid").first; box = grid.bounding_box()
    me.locator(".cgrid").first.click(position={"x": (tx + .5) * box["width"] / W, "y": (ty + .5) * box["height"] / H})
    pg.wait_for_timeout(100)
    check(me.locator(".lupe button").count() == 25, "Lupe mit 5 × 5 Feldern erscheint")
    me.locator(".lupe button.on").click()
    me.get_by_text("Festlegen").click()
    pg.wait_for_timeout(300)
    check(pg.evaluate(f"S.cur.guess['{others[0]}'].a") == target, "Tipp kommt beim Host an")
    check(me.get_by_text("Festgelegt").count() == 1, "Handy zeigt Festgelegt")
    me.screenshot(path=str(SHOTS / "fr_2_phone_locked.png"))
    check(pg.locator(".host .chip.done").count() == 1, "Beamer zeigt, wer schon getippt hat")
    pg.screenshot(path=str(SHOTS / "fr_2_guess.png"))
    pg.get_by_text("Bots: tippen").click()
    pg.wait_for_timeout(400)
    check(pg.evaluate("S.phase") == "reveal", "Alle getippt: Auflösung")
    check(pg.locator(".host .tg").count() == 1, "Beamer zeigt das Ziel mit Ringen")
    check(pg.locator(".host .mk").count() == 3, "Drei Marker auf dem Beamer")
    sc = pg.evaluate("S.scores")
    check(sc[others[0]] == 3, "Volltreffer gibt 3 Punkte")
    check(sc[giver] >= 1, "Hinweisgeber bekommt Punkte")
    pg.wait_for_timeout(5500)   # Einflug der Tipps abwarten
    check(pg.locator(".host .mk.wait").count() == 0, "Alle Tipps sind gelandet")
    pg.screenshot(path=str(SHOTS / "fr_3_reveal.png"))
    phone_of(pg, giver).screenshot(path=str(SHOTS / "fr_3_phone_reveal.png"))
    # Hinweisgeber startet nächste Runde
    phone_of(pg, giver).get_by_text("Nächste Runde").click()
    pg.wait_for_timeout(300)
    check(pg.evaluate("S.round") == 1 and pg.evaluate("S.phase") == "pick", "Nächste Runde per Handy")
    pg.wait_for_timeout(100)
    check(pg.locator(".ann").count() == 0, "Ab Runde 2 keine Ansage-Karte mehr beim Farbe wählen")
    # Rest durchspielen
    for _ in range(10):
        if pg.evaluate("S.phase") == "over": break
        pg.evaluate("botPick()"); pg.wait_for_timeout(200)
        pg.evaluate("botSaid()"); pg.wait_for_timeout(200)
        pg.evaluate("botGuess()"); pg.wait_for_timeout(300)
        host_enter(pg); pg.wait_for_timeout(200)
    check(pg.evaluate("S.phase") == "over", "Klassisch endet nach 4 Runden")
    check("gewinnt" in pg.locator(".win").inner_text() or "gewinnen" in pg.locator(".win").inner_text(), "Siegerehrung")
    pg.screenshot(path=str(SHOTS / "fr_4_over.png"))

    # ---------- Team-Edition ----------
    pg.get_by_role("button", name="Lobby").last.click(); pg.wait_for_timeout(300)
    pg.get_by_role("button", name="Team-Edition").click(); pg.wait_for_timeout(200)
    check(pg.locator(".opt small").count() == 4, "Lobby erklärt Modus und Durchgänge")
    check("Bei 4 Personen: 4 Runden" in pg.locator(".opts").nth(1).inner_text(), "Rundenzahl für Team-Edition erklärt")
    pg.screenshot(path=str(SHOTS / "fr_4b_lobby_team.png"))
    pg.get_by_text("Teams bilden").first.click(); pg.wait_for_timeout(300)
    check(pg.evaluate("S.phase") == "teams", "Teams bilden wird angezeigt")
    check(pg.locator(".tslot.full").count() == 4 and pg.locator(".pool .pchip").count() == 0, "Teams sind gleich ausgelost")
    check(not pg.get_by_role("button", name="Los geht's").is_disabled(), "Ausgeloste Teams: sofort startbar")
    check(pg.locator(".ann").count() == 0, "Keine Ansage-Karte beim Teams bilden")
    pg.get_by_role("button", name="Alle Plätze leeren").click(); pg.wait_for_timeout(200)
    check(pg.locator(".tslot").count() == 4 and pg.locator(".pool .pchip").count() == 4, "Leeren: zwei Teams mit je zwei leeren Plätzen, vier Namen in der Liste")
    check(pg.get_by_role("button", name="Los geht's").is_disabled(), "Start erst, wenn alle Plätze voll sind")
    # Ziehen: erster Name in Team 1, Platz 1
    pg.locator(".pool .pchip").first.drag_to(pg.locator(".tslot").nth(0)); pg.wait_for_timeout(200)
    check(pg.evaluate("S.teams[0][0]") is not None, "Drag and Drop setzt Namen ins Team")
    # Klicken: Name anklicken, dann Platz
    pg.locator(".pool .pchip").first.click(); pg.wait_for_timeout(100)
    pg.locator(".tslot").nth(1).click(); pg.wait_for_timeout(200)
    check(pg.evaluate("S.teams[0][1]") is not None, "Klick-Variante setzt Namen ins Team")
    pg.locator(".pool .pchip").first.drag_to(pg.locator(".tslot").nth(2)); pg.wait_for_timeout(200)
    pg.locator(".pool .pchip").first.drag_to(pg.locator(".tslot").nth(3)); pg.wait_for_timeout(200)
    check(pg.locator(".pool .pchip").count() == 0 and not pg.get_by_role("button", name="Los geht's").is_disabled(), "Alle verteilt: Start möglich")
    pg.screenshot(path=str(SHOTS / "fr_5_teams.png"))
    a, b2 = pg.evaluate("S.teams[0][0]"), pg.evaluate("S.teams[1][0]")
    pg.locator(".tslot").nth(0).locator(".pchip").drag_to(pg.locator(".tslot").nth(2)); pg.wait_for_timeout(200)
    check(pg.evaluate("S.teams[0][0]") == b2 and pg.evaluate("S.teams[1][0]") == a, "Ziehen auf belegten Platz tauscht")
    teams = pg.evaluate("S.teams")
    check(len(teams) == 2 and all(len(t) == 2 for t in teams), "Zwei Zweierteams")
    pg.screenshot(path=str(SHOTS / "fr_5_teams.png"))
    host_enter(pg); pg.wait_for_timeout(300)
    check(pg.evaluate("S.order.length") == 4, "4 Runden (jedes Team 2×)")
    cur = pg.evaluate("S.cur")
    team = teams[cur["team"]]
    partner = [x for x in team if x != cur["giver"]][0]
    watcher = [x for x in ["demo-0","demo-1","demo-2","demo-3"] if x not in team][0]
    pg.evaluate("botPick()"); pg.wait_for_timeout(300)
    check(pg.evaluate("S.phase") == "say", "Erster Begriff wird gesagt")
    check(phone_of(pg, watcher).locator(".phone.idle").count() == 1, "Anderes Team schaut zu (Wartebildschirm)")
    pg.evaluate("botSaid()"); pg.wait_for_timeout(300)
    check(pg.evaluate("S.phase") == "guess1", "Erster Tipp")
    pg.evaluate("botGuess()"); pg.wait_for_timeout(300)
    check(pg.evaluate("S.phase") == "say" and pg.evaluate("S.cur.hint") == 2, "Nach erstem Tipp: zweiter Begriff")
    check(pg.locator(".host .mk").count() == 1, "Beamer zeigt den ersten Tipp")
    check(pg.locator(".ann").count() == 0, "Keine Ansage-Karte beim zweiten Begriff")
    pg.wait_for_timeout(700)
    check(pg.locator(".fly").count() == 1, "Erster Tipp fliegt auf dem Beamer ein")
    pg.screenshot(path=str(SHOTS / "fr_6_team_fly.png"))
    pp = phone_of(pg, partner)
    check(pp.get_by_text("zweiten Begriff").count() >= 1, "Partner hört den zweiten Begriff")
    gp = phone_of(pg, cur["giver"])
    check(gp.locator(".mk").count() == 1, "Hinweisgeber sieht den ersten Tipp")
    gp.screenshot(path=str(SHOTS / "fr_6_phone_giver_say2.png"))
    pg.evaluate("botSaid()"); pg.wait_for_timeout(300)
    check(pg.evaluate("S.phase") == "guess2", "Nachbessern")
    check(pp.get_by_text("Nachbessern!").count() == 1, "Partner wird zum Nachbessern aufgefordert")
    pg.wait_for_timeout(1500)
    pg.screenshot(path=str(SHOTS / "fr_6_team_guess2.png"))
    pp.screenshot(path=str(SHOTS / "fr_6_phone_partner.png"))
    target = pg.evaluate("S.cur.target")
    pg.evaluate(f"demoPhones.find(p=>p.pid==='{partner}').send({{t:'guess',i:{target}}})"); pg.wait_for_timeout(300)
    check(pg.evaluate("S.phase") == "reveal", "Zweiter Tipp: Auflösung")
    check(pg.evaluate(f"S.scores['t{cur['team']}']") == 3, "Team bekommt 3 Punkte für Volltreffer im zweiten Tipp")
    pg.screenshot(path=str(SHOTS / "fr_7_team_reveal.png"))
    host_enter(pg); pg.wait_for_timeout(300)
    nxt = pg.evaluate("S.cur")
    check(nxt["team"] != cur["team"], "Danach ist das andere Team dran")

    # ---------- Handy-Viewport ----------
    m = b.new_page(viewport={"width": 375, "height": 812}, has_touch=True, is_mobile=True)
    m.goto(URL + "?join=ABCD")
    check(m.locator("input").count() == 1, "Handy zeigt Namenseingabe")
    m.screenshot(path=str(SHOTS / "fr_8_phone_join.png"))
    b.close()

print("\n" + ("Alles grün." if not errors else "Fehler:\n- " + "\n- ".join(errors)))
sys.exit(1 if errors else 0)
