"""Hinweis-Ratespiel: Demo-Durchlauf beider Modi plus Tab-Testmodus (?local=1).

    python3 -m http.server 8000      # im Hauptordner (der Katalog wird per fetch geladen)
    python3 tests/e2e_hinweis_ratespiel.py
    node tests/unit_hinweis_ratespiel.mjs   # Unit-Tests der Antwortprüfung

Andere Adresse: HR_BASE=http://localhost:8090 python3 tests/e2e_hinweis_ratespiel.py
"""
import os
import pathlib
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
SHOTS = ROOT / "tests" / "screenshots"
SHOTS.mkdir(parents=True, exist_ok=True)
BASE = os.environ.get("HR_BASE", "http://localhost:8000") + "/hinweis-ratespiel.html"

NEXT_CLUE = "S.cur.t1 = Date.now(); arm()"          # Countdown sofort ablaufen lassen


def shot(pg, name):
    pg.screenshot(path=str(SHOTS / f"hr_{name}.png"))


def wait_phase(pg, ph, timeout=5000):
    pg.wait_for_function(f"S && S.phase === '{ph}'", timeout=timeout)


def mini(pg, i):
    return pg.locator(".mini").nth(i)


def phone_of(pg, pid):
    return mini(pg, int(pid.split("-")[1]))


def demo(b, errors):
    pg = b.new_page(viewport={"width": 1920, "height": 1080})
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.on("console", lambda m: m.type == "error" and errors.append(m.text))
    pg.goto(BASE)
    pg.evaluate("localStorage.clear()")
    pg.reload()
    pg.wait_for_selector("text=250 Rätsel · 9 Kategorien")
    assert pg.evaluate("CAT.raetsel.length") == 250
    # Katalogprüfung: kaputte Rätsel werden übersprungen, gültige bleiben
    n = pg.evaluate("""validate({kategorien:['Musik'], raetsel:[
        {id:'kaputt-1', kategorie:'Musik', loesung:'X', hinweise:[]},
        null,
        {...CAT.raetsel[0], id:'neu-1', loesung:''},
        {...CAT.raetsel[0], id:'neu-2', hinweise:CAT.raetsel[0].hinweise.map((x,i)=>i===3?{...x, typ:'video'}:x)},
        {...CAT.raetsel[0], id:'neu-3'}]}).raetsel.map(r=>r.id).join()""")
    assert n == "neu-3", n
    shot(pg, "0_start")
    pg.click("text=Demo ohne Handys")
    pg.wait_for_function("document.querySelectorAll('.mini .wait').length === 4")
    # Voreinstellungen laut Briefing
    assert pg.evaluate("JSON.stringify([S.cfg.mode, S.cfg.qmVar, S.cfg.secs, S.cfg.len, S.cfg.per, activeKats().length])") == '["alle","reihum",15,"r10",2,9]'
    pg.click(".demo-main .seg button:text-is('20 s')")
    assert pg.evaluate("S.cfg.secs") == 20
    shot(pg, "1_lobby")

    # ---------- Modus 1: Alle spielen ----------
    pg.click(".demo-main button[data-enter]")
    wait_phase(pg, "play")
    assert pg.evaluate("S.cur.clue") == 1
    assert pg.inner_text(".demo-main .pts b") == "7"
    left = pg.evaluate("S.cur.t1 - Date.now()")
    assert 18000 < left <= 20000, left
    anna, ben, clara = mini(pg, 0), mini(pg, 1), mini(pg, 2)
    anna.locator(".kw.new").wait_for()
    assert "Hinweis 1" in anna.locator(".kw.new").inner_text()
    assert anna.locator(".guess button").is_disabled()          # leer → gesperrt
    shot(pg, "2_hinweis1")

    # Hinweis 2: Punkte 6, Liste wächst, neuester oben
    pg.evaluate(NEXT_CLUE)
    pg.wait_for_function("S.cur.clue === 2")
    assert pg.inner_text(".demo-main .pts b") == "6"
    anna.locator(".kw").nth(1).wait_for()
    assert "Hinweis 2" in anna.locator(".kw").nth(0).inner_text()
    assert anna.locator(".poss").inner_text().startswith("6")

    # Anna tippt falsch → raus, Feld gesperrt
    anna.locator(".guess input").fill("Weihnachtsmann")
    anna.locator(".guess button").click()
    anna.locator(".msg.out").wait_for()
    assert "du bist für dieses Rätsel raus" in anna.locator(".msg").inner_text()
    assert anna.locator(".guess input").is_disabled()
    assert pg.evaluate("S.cur.out['demo-0']") is True
    # Ben tippt knapp daneben → „Fast!“ zweimal, beim dritten Mal raus
    sol = pg.evaluate("puzzle().loesung")
    long_enough = len(pg.evaluate("HRCheck.norm(puzzle().loesung)")) >= 5
    if long_enough:
        for k in (1, 2):
            near = pg.evaluate("(()=>{const n=HRCheck.norm(puzzle().loesung),k=HRCheck.toleranz(n.length)+1;return n.slice(0,n.length-k)+'q'.repeat(k)})()")
            ben.locator(".guess input").fill(near)
            ben.locator(".guess button").click()
            pg.wait_for_function(f"S.cur.near['demo-1'] === {k}")
            ben.locator(".msg.fast").wait_for()
            assert "Fast! Prüf mal die Schreibweise." in ben.locator(".msg").inner_text()
            assert not ben.locator(".guess input").is_disabled()
        shot(pg, "3_fast")
        ben.locator(".guess input").fill(near)
        ben.locator(".guess button").click()
        pg.wait_for_function("S.cur.out['demo-1'] === true")
    # Eingabe bleibt beim Hinweiswechsel erhalten (Handy baut nicht neu auf)
    clara.locator(".guess input").fill("Zwischen")
    pg.evaluate(NEXT_CLUE)
    pg.wait_for_function("S.cur.clue === 3")
    clara.locator(".kw").nth(2).wait_for()
    assert clara.locator(".guess input").input_value() == "Zwischen"
    # Clara löst mit kleinem Tippfehler (ab 9 Zeichen sind 2 erlaubt) bzw. exakt
    clara.locator(".guess input").fill(sol.lower())
    clara.locator(".guess button").click()
    wait_phase(pg, "result")
    assert pg.evaluate("S.scores['demo-2']") == 5
    assert pg.evaluate("S.cur.reason") == "win"
    assert sol in pg.inner_text(".demo-main .sol .name")
    assert "Clara" in pg.inner_text(".demo-main .sol .who") and "Hinweis 3" in pg.inner_text(".demo-main .sol .who")
    clara.locator(".verdict.ok").wait_for()
    assert "+5" in clara.locator(".verdict").inner_text()
    assert sol in anna.locator(".res .name").inner_text()
    pg.wait_for_timeout(600)
    shot(pg, "4_aufloesung")
    first_id = pg.evaluate("S.cur.id")
    assert first_id in pg.evaluate("JSON.parse(localStorage.getItem('hr-seen-demo'))")

    # Einstellungen zwischen zwei Rätseln: Punkte bleiben, Takt und Kategorien ändern
    pg.click(".demo-main .menubar button:text-is('Einstellungen')")
    pg.click(".demo-main .seg button:text-is('5 s')")
    for k in ["Musik", "Film & Serien", "Sport", "Promis & Personen", "Essen & Trinken", "Marken & Produkte", "Kunst, Literatur & Kultur", "Gegenstände & Erfindungen"]:
        pg.click(f".demo-main .seg button.cat:text-is('{k}')")
    assert pg.evaluate("activeKats()") == ["Orte & Bauwerke"]
    shot(pg, "5_einstellungen")
    pg.click(".demo-main button:text-is('Fertig')")
    assert pg.evaluate("S.scores['demo-2']") == 5
    pg.click(".demo-main button[data-enter]")                      # Nächstes Rätsel
    wait_phase(pg, "play")
    assert pg.evaluate("puzzle().kategorie") == "Orte & Bauwerke"
    left = pg.evaluate("S.cur.t1 - Date.now()")
    assert 3500 < left <= 5000, left
    # Takt läuft wirklich: nach gut 5 Sekunden ist Hinweis 2 da
    pg.wait_for_function("S.cur.clue === 2", timeout=7000)
    # Alle raus → keine Punkte
    for i in range(4):
        pg.evaluate(f"onHostMsg('demo-{i}', {{t:'guess', text:'Quatschantwort'}}, ()=>{{}})")
    wait_phase(pg, "result")
    assert pg.evaluate("S.cur.reason") == "allout" and pg.evaluate("S.cur.gain") == 0

    # Zeit nach Hinweis 7 → keine Punkte
    pg.click(".demo-main button[data-enter]")
    wait_phase(pg, "play")
    for k in range(7):
        pg.evaluate(NEXT_CLUE)
        pg.wait_for_timeout(80)
    wait_phase(pg, "result")
    assert pg.evaluate("S.cur.reason") == "time"

    # Bild-Hinweis: lokales Bild mit Quellenangabe, fehlendes Bild → Text
    pg.click(".demo-main button[data-enter]")
    wait_phase(pg, "play")
    pg.evaluate("S.cur.id = 'orte-001'; S.cur.clue = 6; S.cur.t1 = Date.now() + 60000; arm(); renderHost(); broadcast()")
    pg.wait_for_function("document.querySelector('.demo-main .clue img') && document.querySelector('.demo-main .clue img').naturalWidth > 0")
    assert "Wikimedia Commons" in pg.inner_text(".demo-main .clue .credit")
    assert "Seine" in pg.inner_text(".demo-main .clue .cap")
    shot(pg, "6_bild")
    pg.evaluate("BYID['orte-008'].bild = 'assets/raetsel/gibts-nicht.jpg'; S.cur.id = 'orte-008'; S.cur.clue = 3; renderHost()")
    pg.wait_for_selector(".demo-main .clue.fakt .txt:has-text('Lama')", timeout=4000)
    for rid in pg.evaluate("CAT.raetsel.filter(r=>r.bild).map(r=>r.id)"):
        assert (ROOT / "assets" / "raetsel" / f"{rid}.jpg").exists(), rid
    # Emoji- und Zitat-Hinweise
    pg.evaluate("S.cur.id = 'musik-003'; S.cur.clue = 4; renderHost()")
    pg.wait_for_selector(".demo-main .clue.emoji .emo")
    shot(pg, "7_emoji")
    pg.evaluate("S.cur.id = 'film-001'; S.cur.clue = 5; renderHost()")
    if pg.evaluate("puzzle().hinweise[4].typ") == "zitat":
        pg.wait_for_selector(".demo-main .clue.zitat .bubble")
        shot(pg, "8_zitat")
    pg.click(".demo-main .menubar button:text-is('Rätsel überspringen')")
    wait_phase(pg, "result")
    assert pg.evaluate("S.cur.reason") == "skip"
    # Nach dem Überspringen: gleiche Rätselnummer, aber die Handys zeigen das neue Rätsel
    n_before = pg.evaluate("S.cur.n")
    pg.click(".demo-main button[data-enter]")
    wait_phase(pg, "play")
    assert pg.evaluate("S.cur.n") == n_before
    sw1 = pg.evaluate("puzzle().hinweise[0].stichwort")
    mini(pg, 0).locator(f".kw.new:has-text('{sw1}')").wait_for()
    assert mini(pg, 0).locator(".kw").count() == 1
    pg.click(".demo-main .menubar button:text-is('Rätsel überspringen')")
    wait_phase(pg, "result")

    # Wiederholungen: nur ungespielte, sind alle durch → Verlauf von vorn mit Hinweis
    orte = pg.evaluate("CAT.raetsel.filter(r=>r.kategorie==='Orte & Bauwerke').map(r=>r.id)")
    pg.evaluate("ids => localStorage.setItem('hr-seen-demo', JSON.stringify(ids))", orte[:-1])
    assert pg.evaluate("draw().r.id") == orte[-1]
    r = pg.evaluate("(()=>{const d=draw(); return [d.r.kategorie, !!d.notice]})()")
    assert r == ["Orte & Bauwerke", True], r
    seen_now = pg.evaluate("JSON.parse(localStorage.getItem('hr-seen-demo'))")
    assert len([x for x in seen_now if x in orte]) == 1
    pg.click(".demo-main button[data-enter]")
    wait_phase(pg, "play")
    pg.evaluate("S.cur.notice = 'Alle Rätsel dieser Kategorien waren schon dran. Der Verlauf beginnt von vorn.'; S.cur.noticeUntil = Date.now() + 5000; renderHost()")
    pg.wait_for_selector(".demo-main .toast:has-text('Verlauf beginnt von vorn')")
    pg.click(".demo-main .menubar button:text-is('Rätsel überspringen')")

    # ---------- Risiko: 1 Hinweis Pause ----------
    pg.evaluate("S.cfg.kats = null; S.cfg.risk = 'pause'; S.cfg.secs = 30; newGame()")
    wait_phase(pg, "play")
    anna = mini(pg, 0)
    pg.wait_for_timeout(300)
    anna.locator(".guess input:not([disabled])").wait_for()
    anna.locator(".guess input").fill("Weihnachtsmann")
    anna.locator(".guess button").click()
    pg.wait_for_function("S.cur.lock['demo-0'] === 1")
    anna.locator(".msg.out:has-text('Pause')").wait_for()
    assert anna.locator(".guess input").is_disabled()
    assert pg.evaluate("S.cur.out['demo-0']") is None or pg.evaluate("!S.cur.out['demo-0']")
    assert "Pause" in pg.inner_text(".demo-main .side")
    pg.evaluate("demoPhones[0].send({t:'guess', text:puzzle().loesung})")   # gesperrt: zählt nicht
    pg.wait_for_timeout(300)
    assert pg.evaluate("S.phase") == "play"
    shot(pg, "17_pause")
    anna.screenshot(path=str(SHOTS / "hr_17_handy_pause.png"))
    pg.evaluate(NEXT_CLUE)
    pg.wait_for_function("S.cur.clue === 2")
    anna.locator(".guess input:not([disabled])").wait_for()
    # Genie: Anna löst bei Hinweis 2 → 6 + 2
    anna.locator(".guess input").fill(pg.evaluate("puzzle().loesung"))
    anna.locator(".guess button").click()
    wait_phase(pg, "result")
    assert pg.evaluate("S.scores['demo-0']") == 8 and pg.evaluate("S.cur.genie") == 2
    pg.wait_for_selector(".demo-main .tag.genie")
    # Serie: Anna löst das nächste auch (Hinweis 4) → 4 + Serie 1
    pg.click(".demo-main button[data-enter]"); wait_phase(pg, "play")
    for _ in range(3):
        pg.evaluate(NEXT_CLUE); pg.wait_for_timeout(60)
    pg.wait_for_function("S.cur.clue === 4")
    pg.evaluate("demoPhones[0].send({t:'guess', text:puzzle().loesung})")
    wait_phase(pg, "result")
    assert pg.evaluate("S.cur.streakN") == 2 and pg.evaluate("S.cur.gain") == 4 + 1, pg.evaluate("S.cur")
    pg.wait_for_selector(".demo-main .tag.fire")
    pg.wait_for_timeout(500)
    shot(pg, "18_serie")
    anna.locator(".ptop .score:has-text('🔥2')").wait_for()
    # Drittes in Folge: +2
    pg.click(".demo-main button[data-enter]"); wait_phase(pg, "play")
    for _ in range(6):
        pg.evaluate(NEXT_CLUE); pg.wait_for_timeout(60)
    pg.wait_for_function("S.cur.clue === 7")
    pg.evaluate("demoPhones[0].send({t:'guess', text:puzzle().loesung})")
    wait_phase(pg, "result")
    assert pg.evaluate("S.cur.gain") == 1 + 2
    # Jemand anderes löst: Annas Serie reißt
    pg.click(".demo-main button[data-enter]"); wait_phase(pg, "play")
    pg.evaluate("demoPhones[1].send({t:'guess', text:puzzle().loesung})")
    wait_phase(pg, "result")
    assert pg.evaluate("S.streak['demo-0']") == 0 and pg.evaluate("S.streak['demo-1']") == 1
    # ---------- Risiko: −1 Punkt ----------
    pg.evaluate("S.cfg.risk = 'minus'")
    pg.click(".demo-main button[data-enter]"); wait_phase(pg, "play")
    before = pg.evaluate("S.scores['demo-2']")
    clara = mini(pg, 2)
    # Veralteter Tipp (Handy zeigte wegen Verzögerung noch das vorige Rätsel) zählt nicht gegen das neue Rätsel
    pg.evaluate("demoPhones[2].send({t:'guess', text:'Weihnachtsmann', seq:S.cur.seq - 1})")
    pg.wait_for_timeout(150)
    assert pg.evaluate("S.scores['demo-2']") == before and not pg.evaluate("S.cur.minus['demo-2']"), "veralteter Tipp gewertet"
    # Erst tippen, wenn das Handy das neue Rätsel zeigt: in den 30 ms Demo-Verzögerung steht sonst noch das alte
    # Eingabefeld da, und der Text landet im vorigen Rätsel (echte Spieler sehen das neue Rätsel ja auch erst dann)
    clara.locator(".guess input:enabled").wait_for()
    clara.locator(".guess input").fill("Weihnachtsmann")
    clara.locator(".guess button").click()
    pg.wait_for_function(f"S.scores['demo-2'] === {before - 1}")
    clara.locator(".msg.out:has-text('−1 Punkt')").wait_for()
    assert not clara.locator(".guess input").is_disabled()               # darf weiter raten
    pg.evaluate("demoPhones[2].send({t:'guess', text:puzzle().loesung})")
    wait_phase(pg, "result")
    pg.evaluate("S.cfg.risk = 'raus'; S.cfg.secs = 15")
    pg.click(".demo-main .menubar button:text-is('Einstellungen')")
    assert "falscher tipp" in pg.inner_text(".demo-main .settings").lower()
    pg.click(".demo-main button:text-is('Fertig')")

    # Spielende nach Rätselzahl: 5 Rätsel
    pg.evaluate("S.cfg.len = 'r5'; S.cfg.kats = null; newGame()")
    while pg.evaluate("S.phase") != "over":
        if pg.evaluate("S.phase") == "result":
            pg.click(".demo-main button[data-enter]")
            pg.wait_for_function("S.phase !== 'result'")
            continue
        pg.evaluate("botGuess('ok')")
        wait_phase(pg, "result")
    assert pg.evaluate("S.played") == 5
    pg.wait_for_timeout(1500)
    assert pg.locator(".demo-main .podium .c1").count() == 1
    shot(pg, "9a_siegerehrung_laeuft")
    mini(pg, 0).locator("text=Siegerehrung!").wait_for()                   # Handys warten auf die Show
    pg.wait_for_timeout(5500)
    shot(pg, "9_siegerehrung")
    win_i = pg.evaluate("S.players.findIndex(p=>p.id===ranked()[0].id)")
    mini(pg, win_i).locator(".vic.yes").wait_for()
    mini(pg, win_i).screenshot(path=str(SHOTS / "hr_9b_handy_sieg.png"))
    lose_i = pg.evaluate("S.players.findIndex(p=>p.id===ranked()[3].id)")
    if pg.evaluate("ranked()[3].rank") > 1:
        mini(pg, lose_i).locator(".vic.no").wait_for()
        mini(pg, lose_i).screenshot(path=str(SHOTS / "hr_9c_handy_niederlage.png"))
    mini(pg, 0).locator("text=Eine neue Runde startet am Laptop.").wait_for()

    # Spielende nach Punkten: bis 25
    pg.evaluate("S.cfg.len = 'p25'; newGame()")
    wait_phase(pg, "play")
    pg.evaluate("S.scores['demo-3'] = 24")
    pg.evaluate("onHostMsg('demo-3', {t:'guess', text:puzzle().loesung}, ()=>{})")
    wait_phase(pg, "result")
    assert pg.evaluate("isOver()") is True
    assert "Zur Siegerehrung" in pg.inner_text(".demo-main button[data-enter]")
    pg.click(".demo-main button[data-enter]")
    wait_phase(pg, "over")
    # Gleichstand teilt sich den Platz
    pg.evaluate("S.scores = {'demo-0':9,'demo-1':9,'demo-2':4,'demo-3':1}; renderHost()")
    assert pg.evaluate("ranked().map(s=>s.rank).join()") == "1,1,3,4"
    assert "&" in pg.inner_text(".demo-main .podium .c1 .names")

    # ---------- Modus 2: Quizmaster reihum ----------
    pg.click(".demo-main button:text-is('Zurück zum Menü')")
    wait_phase(pg, "lobby")
    pg.click(".demo-main .seg button:text-is('Quizmaster')")
    pg.click(".demo-main .seg button:text-is('1')")             # 1 Runde pro Person
    assert "= 4 Rätsel" in pg.inner_text(".demo-main .settings")
    pg.click(".demo-main button[data-enter]")
    wait_phase(pg, "play")
    qms = []
    for rnd in range(4):
        qm = pg.evaluate("S.cur.qm")
        qms.append(qm)
        qp = phone_of(pg, qm)
        assert f"rätsel {rnd+1} von 4" in pg.inner_text(".demo-main .main > .tb").lower()
        assert "Quizmaster" in pg.inner_text(".demo-main .side")
        if rnd == 0:
            # Kachel dreht sich
            qp.locator(".flip").wait_for()
            assert pg.evaluate("puzzle().loesung") in qp.locator(".flip .b").inner_text()
            qp.locator(".flip").click()
            assert "open" in qp.locator(".flip").get_attribute("class")
            pg.wait_for_timeout(700)
            shot(pg, "10_qm_kachel")
            qp.locator(".flip").click()
            assert "open" not in qp.locator(".flip").get_attribute("class")
            # Erster Buzzer gewinnt, Countdown pausiert
            raters = [p for p in ["demo-0", "demo-1", "demo-2", "demo-3"] if p != qm]
            a, bb = phone_of(pg, raters[0]), phone_of(pg, raters[1])
            a.locator(".buzzer button").click()
            bb.locator(".buzzer button").click()
            pg.wait_for_function("S.cur.buzz")
            assert pg.evaluate("S.cur.buzz") == raters[0]
            assert pg.evaluate("S.cur.t1") is None and pg.evaluate("S.cur.left") > 0
            left1 = pg.evaluate("S.cur.left")
            pg.wait_for_selector(".demo-main .dialog:has-text('ist dran!')")
            bb.locator(".buzzer button:disabled:has-text('ist dran')").wait_for()
            qp.locator(".judge .q").wait_for()
            assert "Hat" in qp.locator(".judge .q").inner_text()
            pg.wait_for_timeout(1200)
            assert pg.evaluate("S.cur.left") == left1 and pg.evaluate("S.cur.clue") == 1
            shot(pg, "11_qm_buzz")
            # ✗ → raus, Countdown läuft weiter
            qp.locator(".judge .no").click()
            pg.wait_for_function(f"S.cur.out['{raters[0]}'] === true && !S.cur.buzz")
            assert pg.evaluate("S.cur.t1") is not None
            a.locator(".buzzer button:disabled:has-text('raus')").wait_for()
            pg.evaluate(NEXT_CLUE)
            pg.wait_for_function("S.cur.clue === 2")
            # ✓ → Punkte für aktuellen Hinweis
            bb.locator(".buzzer button:not([disabled])").wait_for()
            bb.locator(".buzzer button").click()
            pg.wait_for_function("S.cur.buzz")
            qp.locator(".judge .yes").click()
            wait_phase(pg, "result")
            assert pg.evaluate(f"S.scores['{raters[1]}']") == 6 + 2          # Hinweis 2: 6 Punkte + Genie-Bonus
            assert pg.evaluate(f"S.scores['{qm}']") == 0
        else:
            pg.evaluate("botBuzz()")
            pg.wait_for_function("S.cur.buzz")
            pg.evaluate("botJudge(true)")
            wait_phase(pg, "result")
        pg.click(".demo-main button[data-enter]")
        pg.wait_for_function("S.phase !== 'result'")
    wait_phase(pg, "over")
    assert sorted(qms) == ["demo-0", "demo-1", "demo-2", "demo-3"], qms     # jeder genau einmal

    # Quizmaster fest: taucht nicht in der Rangliste auf
    pg.click(".demo-main button:text-is('Zurück zum Menü')")
    pg.click(".demo-main .seg button:text-is('Fest')")
    pg.click(".demo-main .seg button:text-is('David')")
    pg.click(".demo-main .seg button:text-is('5 Rätsel')")
    pg.click(".demo-main button[data-enter]")
    wait_phase(pg, "play")
    assert pg.evaluate("S.cur.qm") == "demo-3"
    assert "David" not in [s["name"] for s in pg.evaluate("ranked()")]
    pg.evaluate("botBuzz()"); pg.wait_for_function("S.cur.buzz"); pg.evaluate("botJudge(true)")
    wait_phase(pg, "result")
    pg.click(".demo-main button[data-enter]")
    wait_phase(pg, "play")
    assert pg.evaluate("S.cur.qm") == "demo-3"
    pg.close()


def tabs(b, errors):
    """Tab-Testmodus: echte Handy-Ansichten, Neuladen, Quizmaster weg, zu wenige Leute."""
    ctx = b.new_context(viewport={"width": 1600, "height": 900})
    host = ctx.new_page()
    host.on("pageerror", lambda e: errors.append(str(e)))
    host.goto(BASE + "?local=1")
    host.evaluate("localStorage.clear()")
    host.goto(BASE + "?local=1")
    host.click("text=Spiel öffnen")
    host.wait_for_selector(".code")
    code = host.inner_text(".code").strip()
    phones = []
    for n in ["Lisa", "Lisa", "Tom"]:
        p = ctx.new_page()
        p.set_viewport_size({"width": 390, "height": 760})
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.goto(f"{BASE}?join={code}&local=1")
        p.fill("input", n)
        p.click("text=Beitreten")
        p.wait_for_selector(".wait .big")
        phones.append(p)
    host.wait_for_function("S.players.length === 3")
    names = host.evaluate("S.players.map(p=>p.name)")
    assert names == ["Lisa", "Lisa 2", "Tom"], names                       # doppelte Namen
    assert "Hallo Lisa 2!" in phones[1].inner_text(".wait .big")
    host.click("button[data-enter]")
    wait_phase(host, "play")
    lisa, lisa2, tom = phones
    lisa.wait_for_selector(".kw.new")
    lisa.screenshot(path=str(SHOTS / "hr_12_handy_alle.png"))
    # Fokus und Text bleiben beim nächsten Hinweis erhalten
    lisa.click(".guess input")
    lisa.keyboard.type("Ich ueberle")
    host.evaluate(NEXT_CLUE)
    lisa.wait_for_selector(".kw >> nth=1")
    assert lisa.evaluate("document.activeElement && document.activeElement.tagName") == "INPUT"
    assert lisa.input_value(".guess input") == "Ich ueberle"
    # Tom tippt falsch und lädt neu: bleibt raus, behält Namen
    tom.fill(".guess input", "Kartoffelsalat")
    tom.click(".guess button")
    tom.wait_for_selector(".msg.out")
    tom.reload()
    tom.wait_for_selector(".msg.out")
    assert "Tom" in tom.inner_text(".ptop")
    # Lisa löst, lädt neu: Punkte bleiben
    lisa.fill(".guess input", host.evaluate("puzzle().loesung"))
    lisa.click(".guess button")
    wait_phase(host, "result")
    pts = host.evaluate(f"S.scores['{host.evaluate('S.players[0].id')}']")
    assert pts == 8, pts                                                    # Hinweis 2: 6 + Genie 2
    lisa.reload()
    lisa.wait_for_selector(".verdict")
    assert "8 P." in lisa.inner_text(".ptop .score")
    assert "Genie" in lisa.inner_text(".verdict")
    lisa.screenshot(path=str(SHOTS / "hr_13_handy_ergebnis.png"))

    # Quizmaster-Modus: Quizmaster verliert die Verbindung → Pause mit Auswahl
    host.evaluate("S.cfg.mode = 'qm'; S.cfg.qmVar = 'reihum'; renderHost()")
    host.click("button[data-enter]")
    wait_phase(host, "play")
    qm = host.evaluate("S.cur.qm")
    idx = host.evaluate(f"S.players.findIndex(p=>p.id==='{qm}')")
    qpage = phones[idx]
    qpage.wait_for_selector(".flip")
    qpage.screenshot(path=str(SHOTS / "hr_14_handy_quizmaster.png"))
    other = phones[(idx + 1) % 3]
    other.wait_for_selector(".buzzer button")
    other.screenshot(path=str(SHOTS / "hr_15_handy_buzzer.png"))
    qpage.close()
    host.wait_for_selector(".dialog:has-text('ist weg')", timeout=20000)
    assert host.evaluate("S.cur.t1") is None
    host.screenshot(path=str(SHOTS / "hr_16_qm_weg.png"))
    host.click(".dialog button:text-is('Rätsel überspringen')")
    wait_phase(host, "result")
    # Zu wenige Leute: im Modus Alle spielen bleiben nur zwei, einer geht
    host.evaluate("S.cfg.mode = 'alle'; S.players = S.players.filter(p => p.id !== '%s'); renderHost()" % qm)
    host.click("button[data-enter]")
    wait_phase(host, "play")
    rest = [p for p in phones if not p.is_closed()]
    rest[0].close()
    host.wait_for_function("S.phase === 'result' && S.cur.reason === 'few'", timeout=20000)
    assert "Zu wenige Spieler" in host.inner_text(".sol .who")
    ctx.close()


def duo(b, errors):
    """Zu zweit im Tab-Testmodus: Quizmaster gesperrt, Duell bis 30, Pause-Risiko, Podest mit zwei Plätzen."""
    ctx = b.new_context(viewport={"width": 1600, "height": 900})
    host = ctx.new_page()
    host.on("pageerror", lambda e: errors.append(str(e)))
    host.goto(BASE + "?local=1")
    host.evaluate("localStorage.clear()")
    host.goto(BASE + "?local=1")
    host.click("text=Spiel öffnen")
    host.wait_for_selector(".code")
    code = host.inner_text(".code").strip()
    phones = []
    for n in ["Mia", "Leo"]:
        p = ctx.new_page()
        p.set_viewport_size({"width": 390, "height": 760})
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.goto(f"{BASE}?join={code}&local=1")
        p.fill("input", n)
        p.click("text=Beitreten")
        p.wait_for_selector(".wait .big")
        phones.append(p)
    host.wait_for_function("S.players.length === 2")
    assert host.locator(".seg button:text-is('Quizmaster')").is_disabled()       # zu zweit bleibt nur ein Rater
    assert "Quizmaster ab 3 Personen" in host.inner_text(".settings")
    host.wait_for_selector(".duo:has-text('Duell bis 30')")
    host.screenshot(path=str(SHOTS / "hr_19_lobby_zwei.png"))
    host.click(".duo button")
    assert host.evaluate("[S.cfg.len, S.cfg.risk].join()") == "d30,pause"
    host.click("button[data-enter]")
    wait_phase(host, "play")
    mia, leo = phones
    host.wait_for_selector(".side .duel")
    # Mia tippt falsch → Pause, Leo bleibt im Rennen
    mia.fill(".guess input", "Kartoffelsalat")
    mia.click(".guess button")
    mia.wait_for_selector(".msg.out:has-text('Pause')")
    host.evaluate(NEXT_CLUE)
    host.wait_for_function("S.cur.clue === 2")
    mia.wait_for_selector(".guess input:not([disabled])")
    leo.fill(".guess input", host.evaluate("puzzle().loesung"))
    leo.click(".guess button")
    wait_phase(host, "result")
    assert host.evaluate("S.scores[S.players[1].id]") == 8
    host.wait_for_timeout(600)
    host.screenshot(path=str(SHOTS / "hr_20_duell_ergebnis.png"))
    # bis 30: Leo steht auf 26 und holt das nächste bei Hinweis 3
    host.evaluate("S.scores[S.players[1].id] = 26")
    host.click("button[data-enter]")
    wait_phase(host, "play")
    host.wait_for_timeout(300)
    host.screenshot(path=str(SHOTS / "hr_21_duell_spiel.png"))
    host.evaluate("S.cur.clue = 3; S.cur.t1 = Date.now() + 30000; arm(); renderHost(); broadcast()")
    leo.wait_for_selector(".kw >> nth=2")
    leo.fill(".guess input", host.evaluate("puzzle().loesung"))
    leo.click(".guess button")
    wait_phase(host, "result")
    assert host.evaluate("isOver()") is True
    host.click("button[data-enter]")
    wait_phase(host, "over")
    assert host.locator(".podium .col").count() == 2                      # zu zweit: zwei Säulen
    assert host.locator(".podium .c3").count() == 0
    mia.wait_for_selector("text=Siegerehrung!")
    host.wait_for_timeout(6800)
    host.screenshot(path=str(SHOTS / "hr_22_podest_zwei.png"))
    leo.wait_for_selector(".vic.yes")
    mia.wait_for_selector(".vic.no")
    leo.screenshot(path=str(SHOTS / "hr_23_handy_sieg_zwei.png"))
    mia.screenshot(path=str(SHOTS / "hr_24_handy_niederlage_zwei.png"))
    ctx.close()


with sync_playwright() as p:
    b = p.chromium.launch()
    errors = []
    demo(b, errors)
    tabs(b, errors)
    duo(b, errors)
    b.close()
    errors = [e for e in errors if "favicon" not in e and "gibts-nicht" not in e and "404" not in e]
    assert not errors, errors
    print("Hinweis-Ratespiel: alles ok")
