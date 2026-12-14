"""Blitzrechner: Demo-Durchlauf durch alle fünf Level plus Tab-Testmodus (?local=1).

    python3 -m http.server 8000      # im Hauptordner, für den Tab-Test
    python3 tests/e2e_blitzrechner.py
"""
import pathlib
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
SHOTS = ROOT / "tests" / "screenshots"
SHOTS.mkdir(parents=True, exist_ok=True)
BASE = "http://localhost:8000/blitzrechner.html"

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
    pg.wait_for_selector(".demo-main .result-who")
    assert "Clara" in pg.inner_text(".demo-main .result-who")
    assert pg.evaluate("S.scores['demo-2']") == 1
    assert "Du warst's" in clara.locator(".big-res").inner_text()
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
            pg.click("text=Bot: lösen")
            pg.wait_for_function("S.phase === 'result'")
        pg.wait_for_timeout(120)
    assert pg.evaluate("S.phase") == "over", pg.evaluate("S.phase")
    assert shot5
    log = pg.evaluate("S.log")
    assert len(log) == 15 and all(l["winner"] for l in log), log
    total = pg.evaluate("Object.values(S.scores).reduce((a,b)=>a+b,0)")
    assert total == 3 * (1 + 2 + 3 + 4 + 5), total
    pg.screenshot(path=str(SHOTS / "br_8_over.png"))
    # Zeit läuft von selbst ab: niemand gewinnt
    pg.click("text=Nochmal spielen")
    pg.evaluate("phaseTo('task', 600); save(); renderHost(); broadcast()")
    pg.wait_for_selector(".demo-main .result-who.none", timeout=3000)
    pg.close()
    return total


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
        try:
            tabs(b, errors)
            tab = "ok"
        except Exception as e:  # Server läuft nicht
            if "ERR_CONNECTION_REFUSED" in str(e):
                tab = "übersprungen (kein Server auf :8000)"
            else:
                raise
        b.close()
    assert not errors, errors
    print("ok, Punkte gesamt:", total, "· Tab-Test:", tab)


if __name__ == "__main__":
    main()
