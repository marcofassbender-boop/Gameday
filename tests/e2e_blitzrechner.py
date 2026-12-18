"""Blitzrechner: Demo-Durchlauf durch alle fünf Level (Serie ×2, Trostpunkt, Podest),
Tauziehen-Duell (Demo zu zweit und mit Zuschauern), klassisch zu zweit, Tab-Testmodus (?local=1).

    python3 -m http.server 8101      # im Hauptordner, für den Tab-Test
    BR_BASE=http://localhost:8101 python3 tests/e2e_blitzrechner.py
"""
import os
import pathlib
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
SHOTS = ROOT / "tests" / "screenshots"
SHOTS.mkdir(parents=True, exist_ok=True)
BASE = os.environ.get("BR_BASE", "http://localhost:8000").rstrip("/") + "/blitzrechner.html"

SKIP_READY = "phaseTo('task', 30000); save(); renderHost(); broadcast()"


def tap(phone, number, enter=True):
    for d in str(number):
        phone.locator(f".pad button[aria-label='{d}']").click()
    if enter:
        phone.locator(".pad button.enter").click()


def demo(b, errors):
    pg = b.new_page(viewport={"width": 1700, "height": 1000})
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("console", lambda m: m.type == "error" and errors.append(m.text))
    pg.goto((ROOT / "blitzrechner.html").as_uri())
    pg.click("text=Demo ohne Handys")
    pg.wait_for_timeout(800)
    pg.click(".demo-main .seg button:text-is('3')")          # 3 Aufgaben pro Level
    pg.screenshot(path=str(SHOTS / "br_1_lobby.png"))
    pg.click(".demo-main button[data-enter]")
    pg.wait_for_selector(".demo-main .lvl-big")
    pg.screenshot(path=str(SHOTS / "br_2_level.png"))
    pg.click(".demo-main button[data-enter]")                 # Level-Vorstellung überspringen
    pg.wait_for_selector(".demo-main .big-count")
    pg.screenshot(path=str(SHOTS / "br_3_ready.png"))
    pg.wait_for_selector(".demo-main .task", timeout=5000)    # 3-2-1 läuft von selbst ab
    ans = pg.evaluate("S.cur.task.ans")
    ben, clara = pg.locator(".mini").nth(1), pg.locator(".mini").nth(2)
    # Ben tippt falsch: gesperrt, Chip am Beamer
    tap(ben, ans + 1)
    pg.wait_for_selector(".demo-main .chip.bad")
    ben.locator(".disp.wrong").wait_for()
    assert ben.locator(".pad button.enter").is_disabled()
    pg.screenshot(path=str(SHOTS / "br_4_task.png"))
    # Löschen-Taste und Clara tippt richtig
    tap(clara, 9, enter=False)
    clara.locator(".pad button[aria-label='Löschen']").click()
    assert clara.locator(".disp").inner_text() == "Ergebnis tippen"
    tap(clara, ans)
    # Clara war Erste: Fenster für den Trostpunkt, Ben tippt (nach der Sperre) richtig = Platz 2
    pg.wait_for_selector(".demo-main .window")
    clara.locator(".wait").wait_for()
    pg.wait_for_timeout(2100)
    assert "Trostpunkt" in ben.inner_text()
    tap(ben, ans)
    pg.wait_for_selector(".demo-main .result-who")
    assert "Clara" in pg.inner_text(".demo-main .result-who")
    assert pg.evaluate("S.scores['demo-2']") == 1 and pg.evaluate("S.scores['demo-1']") == 1
    assert "Trostpunkt" in pg.inner_text(".demo-main .second")
    assert "Du warst's" in clara.locator(".big-res").inner_text()
    assert "Platz 2" in ben.locator(".big-res").inner_text()
    pg.screenshot(path=str(SHOTS / "br_5_result.png"))
    # Rest durchspielen: Bots lösen, Level 5 als Screenshot
    shot5 = False
    for _ in range(60):
        ph = pg.evaluate("S.phase")
        if ph == "over":
            break
        if ph in ("level", "result"):
            pg.click(".demo-main button[data-enter]")
        elif ph == "ready":
            pg.evaluate(SKIP_READY)
        elif ph == "task":
            if pg.evaluate("S.cur.lvl") == 5 and not shot5:
                pg.wait_for_timeout(300)
                pg.screenshot(path=str(SHOTS / "br_6_level5.png"))
                pg.locator(".mini").nth(0).screenshot(path=str(SHOTS / "br_7_phone_level5.png"))
                shot5 = True
            pg.evaluate("demoPhones[0].send({t:'try', n:String(S.cur.task.ans)})")   # Anna gewinnt alles: Serie
            pg.wait_for_function("S.cur.winner")
            pg.click("text=Bot: lösen")                                           # jemand anderes: Trostpunkt
            pg.wait_for_function("S.phase === 'result'")
            if pg.evaluate("S.cur.streak") == 3:
                pg.wait_for_selector(".pfx-banner:has-text('ON FIRE')")
                pg.wait_for_timeout(250)
                pg.screenshot(path=str(SHOTS / "br_5b_onfire.png"))
        pg.wait_for_timeout(120)
    assert pg.evaluate("S.phase") == "over", pg.evaluate("S.phase")
    assert shot5
    log = pg.evaluate("S.log")
    assert len(log) == 15 and all(l["winner"] for l in log), log
    assert all(l["second"] for l in log), "jede Aufgabe hatte einen Trostpunkt"
    total = pg.evaluate("Object.values(S.scores).reduce((a,b)=>a+b,0)")
    assert total == sum(l["pts"] + 1 for l in log), total
    assert any(l["pts"] == 2 * l["lvl"] for l in log), "Serie ×2 kam nie"
    assert pg.evaluate("S.streak['demo-0']") == 14
    pg.wait_for_selector(".pfx-podium")
    assert len(pg.query_selector_all(".pfx-podium .pfx-col")) == 3
    pg.wait_for_timeout(3800)
    pg.screenshot(path=str(SHOTS / "br_8_over.png"))
    pg.wait_for_function("document.querySelectorAll('.mini .pfx-result').length === 4", timeout=6000)
    assert "Du hast gewonnen" in pg.locator(".mini").nth(0).inner_text()
    pg.wait_for_timeout(900)
    pg.screenshot(path=str(SHOTS / "br_8b_phones_over.png"))
    # Zeit läuft von selbst ab: niemand gewinnt
    pg.click("text=Nochmal spielen")
    pg.evaluate("phaseTo('task', 600); save(); renderHost(); broadcast()")
    pg.wait_for_selector(".demo-main .result-who.none", timeout=3000)
    pg.close()
    return total


def new_page(b, errors):
    pg = b.new_page(viewport={"width": 1700, "height": 1000})
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("console", lambda m: m.type == "error" and errors.append(m.text))
    pg.goto((ROOT / "blitzrechner.html").as_uri())
    return pg


def tug(b, errors):
    pg = new_page(b, errors)
    pg.click("text=Demo zu zweit")
    pg.wait_for_selector(".demo-main .duelhint")
    assert len(pg.query_selector_all(".mini")) == 2
    pg.click(".demo-main .duelhint button")
    assert pg.evaluate("S.mode") == "tug"
    assert "gegen" in pg.inner_text(".demo-main .tuginfo")
    pg.screenshot(path=str(SHOTS / "br_10_tug_lobby.png"))
    pg.click(".demo-main button[data-enter]")
    pg.wait_for_selector(".demo-main .track")
    anna, ben = pg.locator(".mini").nth(0), pg.locator(".mini").nth(1)
    # Runde 1: Anna zieht viermal (ab 3 in Folge zwei Felder) -> Runde an Anna
    rounds_seen, shot = [], False
    for _ in range(40):
        ph = pg.evaluate("S.phase")
        if ph == "over":
            break
        if ph == "ready":
            pg.evaluate(SKIP_READY)
        elif ph == "task":
            r = pg.evaluate("S.tug.round")
            who = anna if r != 2 else ben                # Runde 2 gewinnt Ben -> 1:1, Runde 3 Anna
            ans = pg.evaluate("S.cur.task.ans")
            pg.wait_for_function("document.querySelectorAll('.mini .pad').length >= 1")
            tap(who, ans)
            pg.wait_for_function("S.phase === 'result'")
            if not shot and pg.evaluate("S.tug.pos") <= -2:
                pg.wait_for_timeout(800)
                pg.screenshot(path=str(SHOTS / "br_11_tug_pull.png"))
                shot = True
        elif ph == "result":
            pg.click(".demo-main button[data-enter]")
        elif ph == "round":
            rounds_seen.append(pg.evaluate("S.tug.last"))
            pg.wait_for_selector(".demo-main .roundwin")
            if len(rounds_seen) == 1:
                pg.wait_for_timeout(500)
                pg.screenshot(path=str(SHOTS / "br_12_tug_round.png"))
                assert "Runde an" in anna.inner_text()
            pg.click(".demo-main button[data-enter]")
        pg.wait_for_timeout(120)
    assert pg.evaluate("S.phase") == "over"
    assert rounds_seen == ["demo-0", "demo-1"], rounds_seen
    assert pg.evaluate("S.tug.wins") == {"demo-0": 2, "demo-1": 1}
    assert "Anna gewinnt das Tauziehen" in pg.inner_text(".demo-main .win")
    pg.wait_for_timeout(700)
    pg.screenshot(path=str(SHOTS / "br_13_tug_over.png"))
    pg.wait_for_function("document.querySelectorAll('.mini .pfx-result').length === 2", timeout=5000)
    assert "SIEG" in anna.inner_text() and "Revanche" in ben.inner_text()
    pg.wait_for_timeout(900)
    pg.screenshot(path=str(SHOTS / "br_14_tug_phones.png"))
    pg.close()
    # Tauziehen mit Zuschauern: Clara und David schauen zu, ihre Eingaben zählen nicht
    pg = new_page(b, errors)
    pg.click("text=Demo ohne Handys")
    pg.click(".demo-main .seg button:text-is('Tauziehen 1 gegen 1')")
    pg.click(".demo-main button[data-enter]")
    pg.evaluate(SKIP_READY)
    pg.wait_for_function("document.querySelectorAll('.mini')[2].innerText.includes('Du schaust zu')")
    pg.evaluate("demoPhones[2].send({t:'try', n:String(S.cur.task.ans)})")
    pg.wait_for_timeout(200)
    assert pg.evaluate("S.phase") == "task" and pg.evaluate("S.cur.winner") is None
    pg.close()
    # Klassisch zu zweit: Podest mit genau 2 Plätzen, Trostpunkt für Platz 2
    pg = new_page(b, errors)
    pg.click("text=Demo zu zweit")
    pg.click(".demo-main .seg button:text-is('3')")
    for l in (2, 3, 4, 5):
        pg.click(f".demo-main .seg button:text-is('Level {l}')")
    pg.click(".demo-main button[data-enter]")
    for _ in range(30):
        ph = pg.evaluate("S.phase")
        if ph == "over":
            break
        if ph in ("level", "result"):
            pg.click(".demo-main button[data-enter]")
        elif ph == "ready":
            pg.evaluate(SKIP_READY)
        elif ph == "task":
            pg.evaluate("demoPhones[1].send({t:'try', n:String(S.cur.task.ans)})")
            pg.wait_for_function("S.cur.winner")
            pg.evaluate("demoPhones[0].send({t:'try', n:String(S.cur.task.ans)})")
            pg.wait_for_function("S.phase === 'result'")
        pg.wait_for_timeout(100)
    assert pg.evaluate("S.scores") == {"demo-0": 3, "demo-1": 1 + 1 + 2}, pg.evaluate("S.scores")
    pg.wait_for_selector(".pfx-podium")
    assert len(pg.query_selector_all(".pfx-podium .pfx-col")) == 2
    pg.wait_for_timeout(4200)
    pg.screenshot(path=str(SHOTS / "br_15_zu_zweit_podest.png"))
    pg.close()


def tabs(b, errors):
    ctx = b.new_context(viewport={"width": 1400, "height": 900})
    host = ctx.new_page()
    host.on("pageerror", lambda e: errors.append("host: " + str(e)))
    host.goto(BASE + "?local=1")
    host.click("text=Spiel öffnen")
    code = host.evaluate("S.code")
    phone = ctx.new_page()
    phone.set_viewport_size({"width": 390, "height": 760})
    phone.on("pageerror", lambda e: errors.append("phone: " + str(e)))
    phone.goto(f"{BASE}?join={code}&local=1")
    phone.fill("input", "Tante Ulla")
    phone.click("text=Beitreten")
    host.wait_for_selector(".slot:has-text('Tante Ulla')")
    host.click(".seg button:text-is('Level 1')")  # nur Level 5 lassen
    for l in (2, 3, 4):
        host.click(f".seg button:text-is('Level {l}')")
    host.click("button[data-enter]")
    host.wait_for_selector(".lvl-big")
    host.click("button[data-enter]")
    host.evaluate(SKIP_READY)
    phone.wait_for_selector(".pad")
    phone.screenshot(path=str(SHOTS / "br_9_phone_tab.png"))
    ans = host.evaluate("S.cur.task.ans")
    phone.keyboard.type(str(ans))                 # echte Tastatur
    phone.keyboard.press("Enter")
    host.wait_for_selector(".result-who:has-text('Tante Ulla')")
    phone.wait_for_selector(".big-res.ok")
    assert host.evaluate("Object.values(S.scores)[0]") == 5
    ctx.close()


def main():
    errors = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        total = demo(b, errors)
        tug(b, errors)
        try:
            tabs(b, errors)
            tab = "ok"
        except Exception as e:  # Server läuft nicht
            if "ERR_CONNECTION_REFUSED" in str(e):
                tab = f"übersprungen (kein Server unter {BASE})"
            else:
                raise
        b.close()
    assert not errors, errors
    print("ok, Punkte gesamt:", total, "· Tab-Test:", tab)


if __name__ == "__main__":
    main()
