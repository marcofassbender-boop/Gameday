"""Abend-Pass (abend-pass.js): spielübergreifende Abend-Wertung.

Prüft Punkte, Abzeichen, Doppelmeldungen (mit und ohne key), Demo-Trennung (sa-abend / sa-abend-demo),
echte Spielenden (Blitzrechner-Tauziehen im Demo komplett gespielt, Besserwisser-Duell-K.O., Farbenrausch,
Blitzrechner als echter Host ohne Demo), die Karte am Beamer, die Abend-Tabelle auf der Startseite,
die Champion-Show und „Neuer Abend“.

    python3 -m http.server 8000      # im Hauptordner (läuft oft schon)
    python3 tests/e2e_abend_pass.py
"""
import os
import pathlib
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
SHOTS = ROOT / "tests" / "screenshots"
SHOTS.mkdir(parents=True, exist_ok=True)
BASE = os.environ.get("AP_BASE", "http://localhost:8000").rstrip("/")

REAL = "JSON.parse(localStorage.getItem('sa-abend') || '{\"games\":[]}')"
DEMO = "JSON.parse(localStorage.getItem('sa-abend-demo') || '{\"games\":[]}')"


def new_page(b, errors, path, w=1700, h=1000):
    pg = b.new_page()          # b = gemeinsamer Kontext: alle Seiten teilen localStorage wie am Laptop
    pg.set_viewport_size({"width": w, "height": h})
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(f"{BASE}/{path}")
    return pg


def rep(pg, **o):
    return pg.evaluate("o => AbendPass.report(o)", o)


def R(*names):
    return [{"name": n, "rank": i + 1, "points": 10 - i} for i, n in enumerate(names)]


def api(b, errors):
    pg = new_page(b, errors, "index.html?hub=1")
    pg.evaluate("localStorage.removeItem('sa-abend'); localStorage.removeItem('sa-abend-demo')")
    pg.reload()
    # leere Tabelle: Hinweis, kein Champion-Knopf, Arena-Kachel breit und ganz vorne
    pg.wait_for_selector(".abend.empty")
    assert "Noch keine Ergebnisse" in pg.inner_text(".abend")
    assert not pg.query_selector(".ab-champ")
    first = pg.locator(".tiles .tile").first
    assert "Arena" in first.inner_text() and "wide" in first.get_attribute("class")
    assert first.locator("a[href='arena.html']").count() == 1
    assert "Battle Royale · 2–8 Personen." in first.inner_text()
    assert len(pg.query_selector_all(".tiles .tile")) == 9

    # Spiel 1: Trust Me Baby, 4 Personen -> 11 / 6 / 4 / 2, Eisbrecher für Anna
    r = rep(pg, game="tmb", title="Trust Me Baby!", key="t1", demo=False, ranking=R("Anna", "Ben", "Clara", "David"))
    assert [d["points"] for d in r["deltas"]] == [11, 6, 4, 2], r
    assert [b["id"] for b in r["deltas"][0]["newBadges"]] == ["eisbrecher"]
    # gleicher key nochmal (z. B. Neuladen des Endbildschirms): zählt nicht
    r2 = rep(pg, game="tmb", key="t1", demo=False, ranking=R("Anna", "Ben", "Clara", "David"))
    assert r2["duplicate"] and len(pg.evaluate(REAL)["games"]) == 1
    # Spiel 2: Farbenrausch, David (vorher Letzter) gewinnt -> Comeback-Kid; Namen werden normalisiert
    r = rep(pg, game="farbenrausch", key="f1", ranking=R(" david ", "ANNA", "Ben", "Clara"))
    assert "comeback" in [b["id"] for b in r["deltas"][0]["newBadges"]], r
    # Spiele 3–5: Anna gewinnt drei Duelle in Folge
    rep(pg, game="schiffe", key="s1", ranking=R("Anna", "Ben"), duel=True)
    r = rep(pg, game="blitzrechner", key="b1", ranking=R("Anna", "Clara"), duel=True)
    assert "tausendsassa" in [b["id"] for b in r["deltas"][0]["newBadges"]], r   # dritter verschiedener Sieg
    r = rep(pg, game="besserwisser", key="q1", ranking=R("Anna", "David"), duel=True)
    ids = [b["id"] for b in r["deltas"][0]["newBadges"]]
    for need in ("seriensieger", "duellant", "allrounder", "krone"):
        assert need in ids, (need, ids)
    assert r["deltas"][0]["points"] == 8 and r["deltas"][1]["points"] == 3
    assert any("Neues Abzeichen: Seriensieger" in l["text"] for l in r["lines"])
    # Arena ruft ohne key und ohne demo-Flag auf (Signatur aus arena.html): zweiter Aufruf = Doppelmeldung
    arena = "AbendPass.report({game:'arena', title:'Arena', ranking:[{name:'Ben',rank:1,points:4},{name:'Clara',rank:2,points:2},{name:'Anna',rank:3,points:1}], duel:false})"
    a1 = pg.evaluate(arena)
    assert a1["ok"] and a1["deltas"][0]["newBadges"][0]["id"] == "arena", a1
    assert pg.evaluate(arena)["duplicate"]
    # Pixelpuck-Match: leicht (3 / 1), zählt nicht als Spiel
    rep(pg, game="pixelpuck", key="p1", light=True, ranking=R("Clara", "Ben"), duel=True)
    games = pg.evaluate(REAL)["games"]
    assert len(games) == 7, len(games)
    tab = pg.evaluate("AbendPass.table()")
    anna = next(p for p in tab if p["name"] == "Anna")
    assert anna["points"] == 11 + 6 + 8 + 8 + 8 + 4 and anna["games"] == 6 and anna["wins"] == 4, anna
    assert tab[0]["name"] == "Anna" and tab[0]["place"] == 1
    clara = next(p for p in tab if p["name"] == "Clara")
    assert clara["matches"] == 1 and clara["games"] == 4
    assert anna["label"].startswith("Level ") and " · " in anna["label"]
    # Demo bleibt getrennt
    rep(pg, game="tmb", key="demo1", demo=True, ranking=R("Xaver", "Yvonne"))
    assert len(pg.evaluate(REAL)["games"]) == 7 and len(pg.evaluate(DEMO)["games"]) == 1
    assert not any(p["name"] == "Xaver" for p in pg.evaluate("AbendPass.table()"))
    pg.close()


def real_game_over(b, errors):
    """Blitzrechner als echter Host (kein Demo): Spielende -> sa-abend, genau einmal, Karte am Beamer."""
    pg = new_page(b, errors, "blitzrechner.html")
    pg.click("text=Spiel öffnen")
    pg.wait_for_function("S && S.phase === 'lobby'")
    n0 = len(pg.evaluate(REAL)["games"])
    pg.evaluate("""S.players = [{id:'p1',name:'Anna'},{id:'p2',name:'Ben'},{id:'p3',name:'Clara'}];
      S.scores = {p1:9, p2:12, p3:3}; S.log = []; S.phase = 'over'; S.overAt = 0; save(); renderHost()""")
    pg.evaluate("renderHost(); renderHost()")              # Neuzeichnen zählt nicht doppelt
    g = pg.evaluate(REAL)["games"]
    assert len(g) == n0 + 1 and g[-1]["game"] == "blitzrechner", g[-1]
    assert g[-1]["ranking"][0]["name"] == "Ben"
    pg.reload()                                             # Neuladen + Weiterspielen am Endbildschirm
    pg.locator("button", has_text="Weiterspielen").first.click()
    pg.wait_for_function("S && S.phase === 'over'")
    assert len(pg.evaluate(REAL)["games"]) == n0 + 1
    assert len(pg.evaluate(DEMO)["games"]) == 1, "echtes Spiel landet nicht im Demo-Speicher"
    pg.close()


def demo_games(b, errors):
    # 1) Blitzrechner-Tauziehen im Demo komplett durchgespielt: landet nur in sa-abend-demo, Karte am Beamer
    pg = new_page(b, errors, "blitzrechner.html")
    real0 = len(pg.evaluate(REAL)["games"])
    pg.click("text=Demo zu zweit")
    pg.click(".demo-main .duelhint button")
    pg.click(".demo-main button[data-enter]")
    pg.wait_for_selector(".demo-main .track")
    for _ in range(60):
        ph = pg.evaluate("S.phase")
        if ph == "over":
            break
        if ph == "ready":
            pg.evaluate("phaseTo('task', 30000); save(); renderHost(); broadcast()")
        elif ph == "task":
            pg.evaluate("demoPhones[0].send({t:'try', n:String(S.cur.task.ans)})")
            pg.wait_for_function("S.phase === 'result'")
        elif ph in ("result", "round"):
            pg.click(".demo-main button[data-enter]")
        pg.wait_for_timeout(100)
    assert pg.evaluate("S.phase") == "over"
    d = pg.evaluate(DEMO)["games"]
    assert d[-1]["game"] == "blitzrechner" and d[-1]["duel"] and d[-1]["ranking"][0]["name"] == "Anna", d[-1]
    assert len(pg.evaluate(REAL)["games"]) == real0, "Demo verschmutzt nie den echten Abend"
    card = pg.wait_for_selector(".ap-card", timeout=5000)
    ct = card.inner_text().lower()
    assert "abend-pass" in ct and "demo" in ct, ct
    assert "Anna" in card.inner_text()
    # Karte liegt unten links und überdeckt den Sieger-Text nicht
    box, win = card.bounding_box(), pg.locator(".demo-main .win").bounding_box()
    assert box["x"] < 40 and box["y"] + box["height"] > 900, box
    assert box["y"] > win["y"] + win["height"] or box["x"] > win["x"] + win["width"], (box, win)
    pg.wait_for_timeout(500)
    pg.screenshot(path=str(SHOTS / "ap_3_overlay_blitzrechner.png"))
    pg.wait_for_selector(".ap-card", state="detached", timeout=9000)   # verschwindet von selbst
    pg.close()

    # 2) Besserwisser-Duell bis zum K.O.: einmal gemeldet, K.O.-Banner nie über dem Ergebnis
    pg = new_page(b, errors, "besserwisser.html")
    pg.click("text=Demo zu zweit")
    pg.click(".demo-main .duelhint button")
    pg.click(".demo-main button[data-enter]")
    pg.wait_for_selector(".demo-main .hud")
    pg.click("text=Bot: Kategorie")
    pg.wait_for_function("S.phase === 'read'")
    pg.evaluate("startAnswer(); save(); renderHost(); broadcast()")
    pg.evaluate("S.hp['demo-1'] = 5; demoPhones[0].send({t:'ans', k:curQ().correct}); demoPhones[1].send({t:'ans', k:(curQ().correct+1)%4})")
    pg.wait_for_function("S.phase === 'reveal' && S.ko")
    pg.wait_for_selector(".pfx-banner")                       # K.O.-Banner beim Treffer
    pg.evaluate("next(); save(); renderHost(); broadcast()")  # sofort „Zum Ergebnis“
    pg.wait_for_selector(".demo-main .ko .big")
    assert not pg.query_selector(".pfx-banner"), "K.O.-Banner darf den Ergebnis-Bildschirm nicht überdecken"
    pg.wait_for_timeout(1500)
    assert not pg.query_selector(".pfx-banner")
    d = pg.evaluate(DEMO)["games"]
    assert d[-1]["game"] == "besserwisser" and d[-1]["duel"] and d[-1]["ranking"][0]["name"] == "Anna", d[-1]
    n = len(d)
    pg.evaluate("renderHost(); renderHost()")
    assert len(pg.evaluate(DEMO)["games"]) == n
    pg.close()

    # 3) Farbenrausch: Spielende über nextRound(), Plätze aus dem Punktestand
    pg = new_page(b, errors, "farbenrausch.html")
    pg.click("text=Demo ohne Handys")
    pg.click(".demo-main button[data-enter]")
    pg.wait_for_function("S.phase !== 'lobby'")
    pg.evaluate("S.players.forEach((p,i) => S.scores[p.id] = 10*i); S.round = S.order.length - 1; nextRound(); save(); renderHost(); broadcast()")
    assert pg.evaluate("S.phase") == "over"
    d = pg.evaluate(DEMO)["games"]
    assert d[-1]["game"] == "farbenrausch" and len(d[-1]["ranking"]) == 4 and d[-1]["ranking"][0]["rank"] == 1, d[-1]
    assert len(pg.evaluate(REAL)["games"]) == real0
    pg.close()


def home(b, errors):
    pg = new_page(b, errors, "index.html?hub=1", 1600, 1000)
    pg.wait_for_selector(".abend .ab-row")
    rows = pg.query_selector_all(".ab-row")
    assert len(rows) == 4, len(rows)
    assert "Anna" in rows[0].inner_text() and "👑" in rows[0].inner_text()
    assert pg.query_selector(".ab-row .ab-b[title*='Seriensieger']"), "Abzeichen mit Tooltip"
    assert "Level" in rows[0].inner_text()
    pg.wait_for_timeout(1500)                               # Einblend-Animationen der Kacheln abwarten
    pg.screenshot(path=str(SHOTS / "ap_1_home.png"), full_page=True)
    pg.locator(".abend").screenshot(path=str(SHOTS / "ap_1b_tabelle.png"))
    # Demo-Tabelle getrennt einsehbar
    pg.goto(f"{BASE}/index.html?hub=1&abend=demo")
    pg.wait_for_selector(".abend")
    assert "demo-tabelle" in pg.inner_text(".abend").lower() and "Xaver" in pg.inner_text(".abend")
    pg.goto(f"{BASE}/index.html?hub=1")
    pg.wait_for_selector(".ab-champ")
    # Champion-Show
    pg.click(".ab-champ")
    pg.wait_for_selector(".ab-show .pfx-podium")
    pg.wait_for_timeout(6200)
    assert "Anna ist Abend-Champion!" in pg.inner_text(".ab-show .ab-cn")
    assert "Titel der Nacht" in pg.inner_text(".ab-show")
    assert len(pg.query_selector_all(".ab-show .ab-rc")) == 4
    assert "Seriensieger" in pg.inner_text(".ab-show .ab-recap")
    pg.screenshot(path=str(SHOTS / "ap_2_champion.png"))
    pg.keyboard.press("Escape")
    assert not pg.query_selector(".ab-show")
    # Neuer Abend: Rückfrage, löscht nur den echten Abend
    pg.once("dialog", lambda d: d.accept())
    pg.click(".ab-new")
    pg.wait_for_selector(".abend.empty")
    assert pg.evaluate("localStorage.getItem('sa-abend')") is None
    assert len(pg.evaluate(DEMO)["games"]) >= 1, "Neuer Abend lässt die Demo-Tabelle in Ruhe"
    pg.evaluate("localStorage.removeItem('sa-abend-demo')")
    pg.close()


def main():
    errors = []
    with sync_playwright() as p:
        br = p.chromium.launch()
        b = br.new_context()
        api(b, errors)
        real_game_over(b, errors)
        demo_games(b, errors)
        home(b, errors)
        br.close()
    errors = [e for e in errors if "WebSocket" not in e]
    assert not errors, errors
    print("OK Abend-Pass")


if __name__ == "__main__":
    main()
