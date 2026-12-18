"""Arena (Battle Royale): jedes Mini-Spiel einmal, neue Spiele (Auktion, Einzelgänger, Revier, Puck-Duell)
mit 4 und mit 2 Bots, Finalplan (drei Kategorien), ganzes Match mit 4 Bots bis zum Champion,
Match zu zweit (Herzen-Duell, Sudden Death), Tab-Testmodus (?local=1) mit 2 Handys, Neuladen des Hosts.

    python3 tests/e2e_arena.py          # startet selbst einen Server auf Port 8105
"""
import pathlib
import subprocess
import sys
import time
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
SHOTS = ROOT / "tests" / "screenshots"
SHOTS.mkdir(parents=True, exist_ok=True)
PORT = 8105
BASE = f"http://localhost:{PORT}/arena.html"
GAMES = ["rechnen", "quiz", "farbe", "reaktion", "zeit", "ziel", "schaetzen", "simon", "auktion", "einzel", "revier"]
NEW = ["auktion", "einzel", "revier", "puck"]
# Zwischenbilder der neuen Spiele: (Spiel, Bedingung im Spiel, Name)
MID = {
    "auktion": [("d.ph === 'bid' && d.k === 1", "auktion_bid"), ("d.ph === 'rev' && d.k >= 1", "auktion_rev")],
    "einzel": [("d.ph === 'pick' && d.k === 1", "einzel_pick"), ("d.ph === 'rev' && d.k >= 1", "einzel_rev")],
    "revier": [("d.ph === 'pick' && d.t === 4", "revier_pick"), ("d.ph === 'rev' && d.t >= 4", "revier_rev")],
    "puck": [("Object.values(d.goals).some(g => g > 0) || Date.now() - d.t0 > 2500", "puck")],
}


def watch(pg, errors, tag):
    def con(m):
        if m.type != "error":
            return
        t = m.text
        # abend-pass.js baut ein anderer Teil; fehlt die Datei, darf nur der 404 kommen. CDN/Fonts offline ebenso.
        if "Failed to load resource" in t:
            return
        errors.append(f"{tag}: {t}")
    pg.on("console", con)
    pg.on("pageerror", lambda e: errors.append(f"{tag}: {e}"))


def shot(pg, name):
    pg.screenshot(path=str(SHOTS / f"ar_{name}.png"))


def demo(b, errors, n, speed):
    pg = b.new_page(viewport={"width": 1800, "height": 1000})
    watch(pg, errors, f"demo{n}")
    pg.goto(f"{BASE}?speed={speed}")
    pg.evaluate("localStorage.removeItem('ar-host-v1-demo')")
    pg.click("text=Demo ohne Handys" if n == 4 else "text=Demo zu zweit")
    pg.wait_for_function(f"S.players.length === {n}", timeout=5000)
    return pg


def every_game(b, errors):
    pg = demo(b, errors, 4, 3)
    shot(pg, "01_lobby")
    pg.evaluate("S.cfg.hearts = 5; commit()")
    pg.click(".demo-main button[data-enter]")
    for i, gid in enumerate(GAMES):
        if i:
            pg.evaluate(f"S.players.forEach(p => S.hearts[p.id] = 5); S.forceNext = {gid!r}; afterResult(); commit()")
        else:
            pg.evaluate(f"S.round = 0; S.forceNext = {gid!r}; nextIntro(); commit()")
        pg.wait_for_function(f"S.phase === 'intro' && S.cur.game === {gid!r}", timeout=5000)
        if i == 0:
            pg.wait_for_timeout(1500)
            assert pg.evaluate("S.t1 === 0"), "Intro darf nicht von selbst starten"
            shot(pg, "02_intro")
            pg.locator(".demo-side .mini").nth(0).screenshot(path=str(SHOTS / "ar_02_intro_phone.png"))
        pg.click(".demo-main button[data-enter]")      # Let's Go!
        if gid == "zeit":
            pg.wait_for_function("S.phase === 'play'", timeout=8000)
            pg.wait_for_timeout(500)
            assert pg.locator(".demo-main .cd").count() == 0, "Zeitgefühl: Uhr am Beamer sichtbar"
            assert pg.locator(".demo-side .ptime").count() == 0, "Zeitgefühl: Uhr am Handy sichtbar"
        pg.wait_for_function("S.phase === 'play'", timeout=8000)
        pg.wait_for_timeout(2600)
        shot(pg, f"10_play_{gid}")
        pg.wait_for_function("S.phase === 'result'", timeout=60000)
        pg.wait_for_timeout(1800)          # Herz-Zerbrechen läuft
        shot(pg, f"11_result_{gid}")
        res = pg.evaluate("S.cur.res")
        assert len(res["list"]) == 4, res
        assert any(e["val"] is not None for e in res["list"]), f"{gid}: niemand hat ein Ergebnis"
        print(f"OK    {gid}: {[(e['rank'], e['txt']) for e in res['list']]}")
    seen = pg.evaluate("JSON.parse(localStorage.getItem('ar-seen-demo'))")
    assert seen and len(seen["q"]) >= 5 and len(seen["e"]) >= 3, seen
    assert pg.evaluate("QZ.length") >= 150 and pg.evaluate("EST.length") >= 80
    print(f"OK    Fragen: {pg.evaluate('QZ.length')} Quiz, {pg.evaluate('EST.length')} Schätzen, ar-seen-demo {len(seen['q'])}/{len(seen['e'])}")
    pg.close()


def run_new(pg, gid, n, tag, finale=False):
    """Ein neues Mini-Spiel starten, Zwischenbilder machen, bis zum Ergebnis spielen."""
    if finale:
        pg.evaluate(f"""(() => {{ const [a, b] = S.players.map(p => p.id);
            S.players.forEach(p => S.hearts[p.id] = 0); S.hearts[a] = 1; S.hearts[b] = 1;
            S.finale = {{duel:[a, b], wins:{{[a]:0, [b]:0}}, done:[], plan:[{gid!r}]}}; nextIntro(); commit(); }})()""")
    else:
        pg.evaluate(f"S.players.forEach(p => S.hearts[p.id] = 5); S.forceNext = {gid!r}; nextIntro(); commit()")
    pg.wait_for_function(f"S.phase === 'intro' && S.cur.game === {gid!r}", timeout=5000)
    pg.evaluate("beginPlay(); commit()")
    for cond, name in MID.get(gid, []):
        pg.wait_for_function(f"S.phase !== 'play' || (d => {cond})(S.cur.data)", timeout=60000)
        if pg.evaluate("S.phase") != "play":
            break
        pg.wait_for_timeout(1700 if "rev" in name else 500)
        shot(pg, f"4{tag}_{name}")
        if name in ("auktion_bid", "einzel_pick", "revier_pick", "puck"):
            pg.locator(".demo-side").screenshot(path=str(SHOTS / f"ar_4{tag}_{name}_phones.png"))
    pg.wait_for_function("S.phase === 'result'", timeout=90000)
    pg.wait_for_timeout(1200)
    res = pg.evaluate("S.cur.res")
    want = 2 if finale else n
    assert len(res["list"]) == want, res
    assert all(e["val"] is not None for e in res["list"]), f"{gid}: Ergebnis fehlt {res}"
    print(f"OK    {gid} ({'Finale' if finale else n}): {[(e['rank'], e['txt']) for e in res['list']]}")
    return res


def new_games(b, errors, n):
    """Die neuen Spiele mit n Bots: Strategie-Spiele normal, Puck-Duell zu viert nur im Finale."""
    pg = demo(b, errors, n, 3)
    pg.evaluate("S.cfg.hearts = 5; commit()")
    if n == 4:
        shot(pg, "40_lobby_kategorien")
        assert pg.locator(".gcat").count() == 4
    pg.click(".demo-main button[data-enter]")
    pg.wait_for_function("S.phase === 'intro'", timeout=5000)
    tag = "1" if n == 4 else "2"
    for gid in NEW:
        if gid == "puck" and n == 4:
            # zu viert darf das Puck-Duell nur im Finale kommen
            assert "puck" not in pg.evaluate("playable(4)")
            run_new(pg, gid, n, tag, finale=True)
        else:
            run_new(pg, gid, n, tag)
        shot(pg, f"4{tag}_{gid}_result")
    pg.close()


def finale_plan(b, errors):
    pg = demo(b, errors, 4, 3)
    for _ in range(20):
        plan = pg.evaluate("finalePlan().map(id => GAMES[id].cat)")
        assert len(plan) == 3 and len(set(plan)) == 3, plan
        assert plan[0] == "arcade" and "strategie" in plan and ({"wissen", "reflex"} & set(plan)), plan
    # ohne Arcade: trotzdem drei verschiedene Kategorien
    pg.evaluate("S.cfg.off = ['puck']; commit()")
    plan = pg.evaluate("finalePlan().map(id => GAMES[id].cat)")
    assert len(set(plan)) == 3 and "arcade" not in plan, plan
    # nur Puck an, 4 Personen: Start gesperrt
    pg.evaluate("S.cfg.off = Object.keys(GAMES).filter(id => id !== 'puck'); commit()")
    assert pg.locator(".demo-main button[data-enter]").is_disabled()
    print(f"OK    Finalplan: drei verschiedene Kategorien, Arcade zuerst ({plan} ohne Puck)")
    pg.close()


def full_match(b, errors, n):
    pg = demo(b, errors, n, 6)
    pg.evaluate("S.cfg.hearts = 2; commit()")
    pg.click(".demo-main button[data-enter]")
    if n == 2:
        # beide auf ein Herz setzen: Sudden Death sofort zeigen
        pg.evaluate("S.players.forEach(p => S.hearts[p.id] = 1); afterResult(); commit()")
    seen_finale = seen_break = False
    t0 = time.time()
    while time.time() - t0 < 420:
        ph = pg.evaluate("S.phase")
        if ph == "over":
            break
        if ph == "intro" and pg.evaluate("!S.t1"):
            pg.evaluate("letsGo(); commit()")
        if ph == "result" and not seen_break and pg.evaluate("S.cur.res.lost.length > 0"):
            pg.evaluate("S.hold = true; arm(); renderHost()")     # Show anhalten fürs Bildschirmfoto
            pg.wait_for_timeout(2600)
            shot(pg, f"2{n}_heartbreak")
            pg.evaluate("S.hold = false; S.t1 = Date.now() + 300; arm(); renderHost()")
            seen_break = True
        if ph == "finale" and not seen_finale:
            pg.evaluate("S.t1 = Date.now() + 5000; arm()")     # Show fürs Bildschirmfoto verlängern
            pg.wait_for_timeout(2500)
            shot(pg, f"2{n}_finale")
            if n == 4:
                pg.locator(".mini").nth(0).screenshot(path=str(SHOTS / "ar_24_finale_phone.png"))
            seen_finale = True
        if ph == "play" and n == 4 and pg.evaluate("!!S.finale"):
            pass
        pg.wait_for_timeout(400)
    assert pg.evaluate("S.phase") == "over", "Match nicht fertig geworden"
    assert seen_finale, "Finale/Sudden Death nie gezeigt"
    pg.wait_for_timeout(5000)            # Podest-Show
    shot(pg, f"2{n}_champion")
    pg.wait_for_timeout(1500)
    pg.locator(".demo-side").screenshot(path=str(SHOTS / f"ar_2{n}_champion_phones.png"))
    if n == 4 and pg.evaluate("!!S.finale"):
        cats = pg.evaluate("S.finale.done.map(id => GAMES[id].cat)")
        assert len(set(cats[:3])) == len(cats[:3]), f"Finale wiederholt Kategorie: {cats}"
        print(f"OK    Finale gespielt: {pg.evaluate('S.finale.done')}")
    order = pg.evaluate("S.order.map(nameOf)")
    assert len(order) == n
    titles = pg.evaluate("awards().map(a => a.title)")
    assert pg.locator(".demo-side .pfx-result").count() == n
    print(f"OK    Match mit {n}: Champion {order[0]}, Reihenfolge {order}, Titel {titles}, Runden {pg.evaluate('S.round')}")
    if n == 2:
        assert pg.evaluate("S.sd"), "Sudden Death fehlt"
    pg.close()


def local_tabs(b, errors):
    ctx = b.new_context(viewport={"width": 1500, "height": 950})
    host = ctx.new_page()
    watch(host, errors, "local-host")
    host.goto(f"{BASE}?local=1")
    host.click("text=Arena öffnen")
    url = host.evaluate("joinUrl()")
    phones = []
    for name in ["Oma", "Opa"]:
        ph = ctx.new_page()
        ph.set_viewport_size({"width": 390, "height": 800})
        watch(ph, errors, f"local-{name}")
        ph.goto(url)
        ph.fill("input", name)
        ph.press("input", "Enter")
        phones.append(ph)
    host.wait_for_function("S.players.length === 2", timeout=8000)
    host.bring_to_front()
    shot(host, "30_local_lobby")
    host.evaluate("S.forceNext = 'reaktion'; startMatch(); commit()")
    host.evaluate("beginPlay(); commit()")
    oma, opa = phones
    oma.wait_for_selector(".rx-pad", timeout=5000)
    # Oma tippt zu früh (Frühstart), Opa wartet auf Grün
    oma.locator(".rx-pad").dispatch_event("pointerdown")
    opa.bring_to_front()          # Hintergrund-Tabs drosseln Timer: Opa misst sein Grün selbst
    opa.wait_for_selector(".rx-pad.go", timeout=8000)
    opa.wait_for_timeout(220)     # unter 100 ms zählt als Frühstart – menschlich reagieren
    opa.locator(".rx-pad").dispatch_event("pointerdown")
    opa.wait_for_selector(".rx-pad.done", timeout=3000)
    taps = host.evaluate("S.cur.data.taps")
    vals = list(taps.values())
    assert any(t[0].get("early") for t in vals), taps
    assert any(not t[0].get("early") for t in vals), taps
    oma.screenshot(path=str(SHOTS / "ar_31_local_phone_early.png"))
    host.evaluate("endPlayNow()")
    oma.wait_for_selector(".pfx-result, .safecard", timeout=5000)
    opa.wait_for_selector(".pfx-result, .safecard", timeout=5000)
    oma.screenshot(path=str(SHOTS / "ar_32_local_phone_result.png"))
    opa.screenshot(path=str(SHOTS / "ar_33_local_phone_win.png"))
    res = host.evaluate("S.cur.res")
    assert len(res["lost"]) == 1, res
    # Neuladen des Hosts: Spielstand und Code bleiben
    code = host.evaluate("S.code")
    host.reload()
    host.click("text=Weiterspielen")
    host.wait_for_function(f"S.code === {code!r} && S.round === 1")
    host.wait_for_function("S.phase === 'intro' || S.phase === 'play'", timeout=15000)
    opa.wait_for_function("document.querySelector('.sub2') && /Runde 2/.test(document.querySelector('.sub2').textContent)", timeout=15000)
    print("OK    ?local=1: 2 Tabs beigetreten, Frühstart/Reaktion, Herz verloren, Host neu geladen und weiter")
    ctx.close()


def main():
    srv = subprocess.Popen([sys.executable, "-m", "http.server", str(PORT)], cwd=ROOT,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    errors = []
    try:
        time.sleep(0.8)
        with sync_playwright() as p:
            b = p.chromium.launch()
            every_game(b, errors)
            finale_plan(b, errors)
            new_games(b, errors, 4)
            new_games(b, errors, 2)
            full_match(b, errors, 4)
            full_match(b, errors, 2)
            local_tabs(b, errors)
            b.close()
    finally:
        srv.terminate()
    if errors:
        print("FEHLER in der Konsole:")
        for e in errors:
            print("  ", e)
        sys.exit(1)
    print("Alles grün.")


if __name__ == "__main__":
    main()
