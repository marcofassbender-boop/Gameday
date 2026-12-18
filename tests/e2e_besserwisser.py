"""Demo-Durchlauf für Besserwisser: zwei Runden mit je drei Fragen,
dazu Tempo-Bonus/Serie, Finale „Alles oder nichts“, Duell-Modus (2 Personen und mit Zuschauern)
und klassisch zu zweit (Podest mit 2 Plätzen).

    python3 tests/e2e_besserwisser.py
"""
import pathlib
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
SHOTS = ROOT / "tests" / "screenshots"
SHOTS.mkdir(parents=True, exist_ok=True)


def main():
    errors = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1700, "height": 1000})
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.on("console", lambda m: m.type == "error" and errors.append(m.text))
        pg.goto((ROOT / "besserwisser.html").as_uri())
        pg.click("text=Demo ohne Handys")
        pg.wait_for_timeout(800)
        pg.screenshot(path=str(SHOTS / "qz_1_lobby.png"))
        # Rundenzahl: Regler 3 bis 12, Standard 8, Zahl und Regeltext live, kein Neuaufbau beim Ziehen
        rng = pg.locator(".demo-main input.rng")
        assert rng.get_attribute("min") == "3" and rng.get_attribute("max") == "12"
        assert pg.evaluate("S.rounds") == 8 and rng.input_value() == "8"
        assert "8 Runden" in pg.inner_text(".demo-main .rngnum") and "24 Fragen" in pg.inner_text(".demo-main .rules")
        rng.focus()
        pg.keyboard.press("ArrowLeft")
        assert pg.evaluate("S.rounds") == 7
        assert pg.evaluate("document.activeElement.classList.contains('rng')"), "Regler behält Fokus für Pfeiltasten"
        pg.evaluate("document.querySelector('.demo-main input.rng').dataset.keep = '1'; sliding = true")
        pg.evaluate("const r = document.querySelector('.demo-main input.rng'); r.value = 5; r.dispatchEvent(new Event('input',{bubbles:true}))")
        pg.evaluate("renderHost()")        # z. B. Online-Status-Timer mitten im Ziehen
        assert pg.evaluate("document.querySelector('.demo-main input.rng').dataset.keep") == "1", "Regler darf beim Ziehen nicht ersetzt werden"
        assert "5 Runden" in pg.inner_text(".demo-main .rngnum") and "15 Fragen" in pg.inner_text(".demo-main .rules")
        pg.evaluate("sliding = false; renderHost()")
        rng.fill("3")
        assert pg.evaluate("S.rounds") == 3 and "3 Runden" in pg.inner_text(".demo-main .rngnum")
        assert pg.evaluate("JSON.parse(localStorage.getItem('qz-host-v1-demo')).rounds") == 3
        pg.click('.demo-main .seg button:has-text("Schwer")')
        assert pg.evaluate("S.level") == "s"
        pg.click(".demo-main button[data-enter]")
        pg.wait_for_selector(".demo-main .cats")
        # Wählen: nur die wählende Person hat Knöpfe, alle anderen sehen den Wartebildschirm
        pg.wait_for_selector(".mini button.cat")
        assert not pg.query_selector_all(".ansage"), "keine Ansage-Karte beim Wählen (Jetzt-Zeile reicht)"
        assert "wählt eine Kategorie" in pg.inner_text(".demo-main .now")
        assert len(pg.query_selector_all(".mini .phone.waiting")) == 3, "3 Wartebildschirme erwartet"
        assert len(pg.query_selector_all(".mini button.cat")) == 3, "nur ein Handy zeigt die 3 Kategorien"
        assert "ist dran und wählt gerade eine Kategorie" in pg.inner_text(".mini .phone.waiting")
        assert not pg.query_selector_all(".demo-main button.cat"), "Beamer-Karten nur klickbar, wenn die Person offline ist"
        pg.screenshot(path=str(SHOTS / "qz_2_choose.png"))
        cats = set()
        for rnd in range(2):
            pg.click("text=Bot: Kategorie")
            pg.wait_for_selector(".demo-main .bar.read")
            cats.add(pg.inner_text(".demo-main .qhead .kicker").split("·")[0].strip())
            for q in range(3):
                pg.wait_for_selector(".demo-main .bar.read")
                if q == 0:
                    # Kein Vorlesen: alle Handys zeigen dieselbe Frage, niemand braucht einen Knopf
                    pg.evaluate("S.cur.t1 = Date.now() + 20000; arm(); save(); renderHost(); broadcast()")
                    pg.wait_for_function("document.querySelectorAll('.mini .phone .question').length === 4")
                    assert not pg.query_selector_all('.mini button:has-text("Vorgelesen")')
                    assert "liest" not in pg.inner_text("body")
                    assert "Frage lesen" in pg.inner_text(".demo-main .now")
                    lv = pg.evaluate("S.cur.qs.map(q => q.lvl)")
                    assert lv.count("s") >= 2, lv          # Schwer gewählt: (fast) nur schwere Fragen
                if rnd == 0 and q == 0:
                    pg.screenshot(path=str(SHOTS / "qz_3_read.png"))
                pg.click(".demo-main button[data-enter]")          # Antworten zeigen (Laptop)
                pg.wait_for_selector(".demo-main .cd")
                assert "Alle antworten jetzt" in pg.inner_text(".demo-main .now")
                # ein Handy von Hand, danach wartet es
                pg.locator(".mini").nth(1).locator("button.ans").first.click()
                pg.locator(".mini").nth(1).locator(".phone.waiting").wait_for()
                assert "noch" in pg.locator(".mini").nth(1).inner_text()
                if rnd == 0 and q == 0:
                    assert not pg.query_selector_all(".ansage")
                    pg.screenshot(path=str(SHOTS / "qz_4_answer.png"))
                pg.click("text=Bots: antworten")
                pg.wait_for_selector(".demo-main .ans.right")
                assert "Auflösung" in pg.inner_text(".demo-main .now")
                if q < 2:
                    # innerhalb der Kategorie geht es nach der Auflösung von selbst weiter
                    pg.wait_for_function("document.querySelectorAll('.mini .phone').length === 4 && [...document.querySelectorAll('.mini')].every(m => m.innerText.includes('Gleich kommt die nächste Frage'))")
                    assert not pg.query_selector_all('.mini button:has-text("Nächste Frage")')
                    assert pg.query_selector(".demo-main .bar.read")
                    assert "automatisch" in pg.inner_text(".demo-main .now")
                else:
                    pg.wait_for_selector('.mini button:has-text("Zum Zwischenstand")')
                    assert not pg.query_selector(".demo-main .bar.read")
                assert "[object" not in pg.inner_text("body"), "Array als Text gerendert"
                if rnd == 0 and q == 0:
                    pg.screenshot(path=str(SHOTS / "qz_5_reveal.png"))
                if q < 2 and rnd == 0:
                    qi = pg.evaluate("S.cur.qi")
                    pg.wait_for_function(f"S.phase === 'read' && S.cur.qi === {qi + 1}", timeout=9000)   # ohne Klick
                else:
                    pg.click(".demo-main button[data-enter]")
            pg.wait_for_selector("text=Zwischenstand")
            if rnd == 0:
                assert "Dann wählt" in pg.inner_text(".demo-main .now")
                pg.wait_for_selector('.mini button:has-text("Weiter:")')
                assert "[object" not in pg.inner_text("body"), "Array als Text gerendert"
                assert "Diese Runde:" in pg.inner_text(".demo-side")
                pg.screenshot(path=str(SHOTS / "qz_6_summary.png"))
            pg.click(".demo-main button[data-enter]")
            pg.wait_for_timeout(300)
        assert len(cats) == 2, cats
        assert pg.evaluate("S.order.length") == 3 and len(set(pg.evaluate("S.order"))) == 3, "3 Runden, 3 verschiedene Wählende"
        assert pg.evaluate("roundKicker()") == "Runde 3 von 3"
        total = pg.evaluate("Object.values(S.scores).reduce((a,b)=>a+b,0)")
        right = pg.evaluate("S.usedQ.length")
        assert right == 6, right
        assert 0 < total <= 24 * 45, total
        # Timer läuft von selbst ab
        pg.click("text=Bot: Kategorie")
        pg.wait_for_selector(".demo-main .bar.read")
        pg.evaluate("S.secs=1; startAnswer(); save(); renderHost(); broadcast()")
        pg.wait_for_selector(".demo-main .ans.right", timeout=4000)
        # Bildfrage: Bild erscheint auf Beamer und Handys (oder der Werktitel, falls offline)
        pg.evaluate("next(); save(); renderHost(); broadcast()")
        pg.evaluate("""(() => { const q = curQ(); q.img = 'Meisje met de parel.jpg'; q.alt = 'Testbild'; startAnswer(); save(); renderHost(); broadcast(); })()""")
        pg.wait_for_selector(".demo-main .withimg .qimg")
        pg.wait_for_function("document.querySelectorAll('.mini .qimg').length === 4")
        pg.wait_for_timeout(2500)
        pg.screenshot(path=str(SHOTS / "qz_7_bild.png"))
        # Siegerehrung: Podest mit 3 Figuren, Krone für Platz 1, Handys verraten nichts vor Ende der Show
        pg.evaluate("S.scores = {'demo-0':7,'demo-1':9,'demo-2':5,'demo-3':3}; S.phase = 'over'; S.cur = null; S.overAt = 0; arm(); save(); renderHost(); broadcast()")
        pg.wait_for_selector(".podest")
        assert pg.query_selector(".ansage"), "Siegerehrung bekommt ihre Ansage-Karte"
        assert len(pg.query_selector_all(".podest .pcol")) == 3
        assert len(pg.query_selector_all(".podest .crown")) == 1
        assert pg.inner_text(".podest .p1 .nm") == "Ben"
        pg.wait_for_function("[...document.querySelectorAll('.mini')].every(m => m.innerText.includes('Schau auf den Beamer'))")
        assert "gewonnen" not in pg.inner_text(".demo-side")
        pg.wait_for_timeout(5500)
        pg.screenshot(path=str(SHOTS / "qz_8_podest.png"))
        pg.wait_for_function("document.querySelector('.demo-side').innerText.includes('Du hast gewonnen')", timeout=8000)
        assert "Platz 2" in pg.inner_text(".demo-side")
        pg.screenshot(path=str(SHOTS / "qz_9_ende.png"))
        # Reihenfolge: zyklisch, 3 Personen und 8 Runden = 3/3/2; Migration alter Stände (laps)
        pg.evaluate("S = {...S, players: S.players.slice(0,3), rounds: 8, phase: 'lobby'}; startGame()")
        order = pg.evaluate("S.order")
        assert len(order) == 8 and order[:3] == order[3:6] and len(set(order[:3])) == 3, order
        assert sorted(order.count(x) for x in set(order)) == [2, 3, 3]
        pg.evaluate("""localStorage.setItem('qz-host-v1-demo', JSON.stringify({code:'ABCD', players:[], phase:'lobby', laps:2, secs:20, level:'l', order:[], round:0, cur:null, scores:{}, usedCats:[], usedQ:[]}))""")
        pg.reload()
        pg.click("text=Demo ohne Handys")
        pg.wait_for_selector(".demo-main input.rng")
        assert pg.evaluate("S.rounds") == 8 and pg.evaluate("'laps' in S") is False
        extras(b, errors)
        duel(b, errors)
        b.close()
    assert not errors, errors
    print("ok, Kategorien:", cats, "Punkte gesamt:", total, "· Finale, Duell, zu zweit: ok")


def new_page(b, errors):
    pg = b.new_page(viewport={"width": 1700, "height": 1000})
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("console", lambda m: m.type == "error" and errors.append(m.text))
    pg.goto((ROOT / "besserwisser.html").as_uri())
    return pg


def play_question(pg, answers):
    """answers: {phone index: 'right'|'wrong'} – Reihenfolge = Tempo."""
    pg.wait_for_function("S.phase === 'read'")
    pg.evaluate("startAnswer(); save(); renderHost(); broadcast()")
    for i, how in answers.items():
        pg.evaluate(f"demoPhones[{i}].send({{t:'ans', k: {'curQ().correct' if how == 'right' else '(curQ().correct + 1) % 4'}}})")
        pg.wait_for_timeout(120)
    pg.wait_for_function("S.phase === 'reveal' || S.phase === 'over'")


def extras(b, errors):
    # Tempo-Bonus und Serie: Anna dreimal richtig und als Erste
    pg = new_page(b, errors)
    pg.click("text=Demo ohne Handys")
    pg.wait_for_selector(".demo-main input.rng")
    pg.click('.demo-main .seg button:has-text("Alles oder nichts")')
    assert pg.evaluate("S.final") is True and "Alles oder nichts" in pg.inner_text(".demo-main .rules")
    pg.locator(".demo-main input.rng").fill("3")
    pg.click(".demo-main button[data-enter]")
    pg.click("text=Bot: Kategorie")
    for q in range(3):
        play_question(pg, {0: "right", 1: "right", 2: "wrong"})
        if q < 2:
            pg.evaluate("S.cur.t1 = Date.now(); arm()")
    res = pg.evaluate("curQ().res")
    assert res["demo-0"]["streak"] == 3 and res["demo-0"]["mult"] == 2, res
    assert res["demo-0"]["bonus"] >= res["demo-1"]["bonus"], res          # schneller = mehr Bonus
    assert res["demo-0"]["pts"] >= 20, res
    pg.wait_for_selector(".pfx-banner:has-text('SERIE')")
    pg.wait_for_selector(".demo-main .right-list .pfx-flame")
    pg.wait_for_timeout(300)
    pg.screenshot(path=str(SHOTS / "qz_10_serie.png"))
    assert "+" in pg.locator(".mini").nth(0).inner_text()
    # Finale: letzte Runde, doppelte Punkte, falsch kostet 10
    pg.evaluate("S.phase = 'summary'; S.round = S.order.length - 2; next(); save(); renderHost(); broadcast()")
    assert pg.evaluate("isFinal()")
    pg.wait_for_selector(".pfx-banner:has-text('FINALE')")
    assert "alles oder nichts" in pg.inner_text(".demo-main .now").lower()
    pg.screenshot(path=str(SHOTS / "qz_11_finale.png"))
    before = pg.evaluate("S.scores['demo-2']")
    pg.click("text=Bot: Kategorie")
    play_question(pg, {0: "right", 2: "wrong"})
    res = pg.evaluate("curQ().res")
    assert res["demo-0"]["fin"] and res["demo-0"]["pts"] % 2 == 0, res
    assert res["demo-2"]["pts"] == -min(10, before), (res, before)
    assert res["demo-1"]["pts"] == 0                                       # nicht geantwortet: kein Risiko
    pg.close()
    # Klassisch zu zweit: Hinweis auf das Duell, Podest mit genau 2 Plätzen
    pg = new_page(b, errors)
    pg.click("text=Demo zu zweit")
    pg.wait_for_selector(".demo-main .duelhint")
    assert len(pg.query_selector_all(".mini")) == 2
    pg.evaluate("startGame(); S.scores = {'demo-0':31,'demo-1':47}; S.phase = 'over'; S.cur = null; S.overAt = Date.now() - 20000; arm(); save(); renderHost(); broadcast()")
    pg.wait_for_selector(".podest")
    assert len(pg.query_selector_all(".podest .pcol")) == 2
    assert pg.inner_text(".podest .p1 .nm") == "Ben"
    pg.wait_for_function("document.querySelector('.demo-side').innerText.includes('Du hast gewonnen')", timeout=8000)
    pg.wait_for_selector(".ansage", state="detached", timeout=4000)
    pg.screenshot(path=str(SHOTS / "qz_12_zu_zweit_podest.png"))
    pg.close()


def duel(b, errors):
    pg = new_page(b, errors)
    pg.click("text=Demo zu zweit")
    pg.click(".demo-main .duelhint button")
    assert pg.evaluate("S.mode") == "duel"
    assert "gegen" in pg.inner_text(".demo-main .duelinfo")
    pg.screenshot(path=str(SHOTS / "qz_13_duell_lobby.png"))
    pg.click(".demo-main button[data-enter]")
    pg.wait_for_selector(".demo-main .hud")
    pg.click("text=Bot: Kategorie")
    shots = 0
    for _ in range(20):
        if pg.evaluate("S.phase") == "over":
            break
        if pg.evaluate("S.phase") == "choose":
            pg.click("text=Bot: Kategorie")
        play_question(pg, {0: "right", 1: "wrong"})
        if pg.evaluate("S.phase") == "reveal":
            if shots == 0:
                pg.wait_for_timeout(500)
                assert pg.evaluate("S.hp['demo-1']") < 100
                pg.screenshot(path=str(SHOTS / "qz_14_duell_treffer.png"))
                assert "Treffer" in pg.locator(".mini").nth(0).inner_text()
                assert "Autsch" in pg.locator(".mini").nth(1).inner_text()
                shots += 1
            pg.evaluate("S.cur.t1 = Date.now(); arm()")
            pg.wait_for_function("S.phase !== 'reveal'")
    assert pg.evaluate("S.phase") == "over"
    assert pg.evaluate("S.ko.winner") == "demo-0" and pg.evaluate("S.hp['demo-1']") == 0
    pg.wait_for_selector(".demo-main .ko .big")
    assert "K.O." in pg.inner_text(".demo-main .ko .big") and "Anna" in pg.inner_text(".demo-main .ko .wn")
    pg.wait_for_timeout(1200)
    pg.screenshot(path=str(SHOTS / "qz_15_duell_ko.png"))
    pg.wait_for_function("document.querySelectorAll('.mini .pfx-result').length === 2", timeout=6000)
    assert "K.O.-SIEG" in pg.locator(".mini").nth(0).inner_text()
    assert "Revanche" in pg.locator(".mini").nth(1).inner_text()
    pg.wait_for_timeout(400)
    pg.screenshot(path=str(SHOTS / "qz_16_duell_handys.png"))
    pg.close()
    # Duell mit Zuschauern: die ersten beiden kämpfen, die anderen schauen zu
    pg = new_page(b, errors)
    pg.click("text=Demo ohne Handys")
    pg.click('.demo-main .seg button:has-text("Duell")')
    pg.click(".demo-main button[data-enter]")
    pg.click("text=Bot: Kategorie")
    pg.wait_for_function("S.phase === 'read'")
    pg.evaluate("startAnswer(); save(); renderHost(); broadcast()")
    pg.wait_for_function("document.querySelectorAll('.mini')[2].innerText.includes('du schaust zu')")
    assert len(pg.locator(".mini").nth(2).locator("button.ans").all()) == 0
    pg.evaluate("demoPhones[2].send({t:'ans', k:0})")
    pg.wait_for_timeout(200)
    assert pg.evaluate("curQ().ans['demo-2']") is None, "Zuschauer zählen nicht"
    pg.screenshot(path=str(SHOTS / "qz_17_duell_zuschauer.png"))
    pg.close()


if __name__ == "__main__":
    main()
