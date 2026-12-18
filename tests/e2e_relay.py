"""Relay-Verbindung echt testen: Laptop und Handys in getrennten Browsern, alles über den Relay-Server.

    cd relay && npm install && npx wrangler dev --port 8787     # lokaler Relay-Server
    python3 -m http.server 8000                                 # im Hauptordner
    python3 tests/e2e_relay.py                                  # gegen den lokalen Relay, alle Spiele
    python3 tests/e2e_relay.py blitzrechner arena               # nur einzelne Spiele (Teil des Dateinamens)
    QUICK=1 python3 tests/e2e_relay.py                          # ohne 4-Handy-Durchläufe
    RELAY_URL=wss://spieleabend-relay.NAME.workers.dev BASE=https://NAME.netlify.app/ python3 tests/e2e_relay.py

Pro Spiel (Laptop + 2 Handys, jede Person in eigenem Browser-Kontext):
  1. Beitritt per ?join=CODE mit Namen, Laufzeit (Hallo → Ansicht) messen
  2. Spiel starten und eine Weile spielen, Handy-Aktionen gehen echt über den Relay (window.__cli.send)
  3. Handy schließen und neu öffnen → gleiche pid/Name, Spiel läuft weiter
  4. Laptop lädt neu → Weiterspielen, Handys melden sich von selbst wieder, Spiel geht weiter
  5. bis zum Spielende spielen (Host-Funktionen spulen nur Wartezeiten vor)
Dazu eine 4-Handy-Runde je Spiel, Server-Grenzen (Präfix, Herkunft, Größe, MAX_CLIENTS), fremder Laptop
mit gleichem Code, Laptop-Tab ganz neu geöffnet, Handy kurz offline. Am Ende: größte Nachricht je Spiel.
"""
import os, sys, time, json, socket, statistics
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright

BASE = os.environ.get("BASE", "http://localhost:8000/")
RELAY = os.environ.get("RELAY_URL", "ws://127.0.0.1:8787")
QUICK = bool(os.environ.get("QUICK"))
MAX_MSG = 64 * 1024

# Vor jedem Seitenaufbau: Relay-Adresse setzen und die Verbindung mitschneiden (ändert relay.js nicht).
INIT = """
window.RELAY_URL = %s;
(function(){
  const N = window.__net = {tx:0, txMax:0, txMaxWhat:'', rx:0, rxMax:0, lastRx:0, lastView:null, views:0};
  const what = s => { try{ const m = JSON.parse(s); const d = m.d && (m.d.msg || m.d); return (d && d.t || '?') + (d && d.v && d.v.screen ? ':' + d.v.screen : ''); }catch(e){ return '?'; } };
  const send = WebSocket.prototype.send;
  WebSocket.prototype.send = function(s){
    if (typeof s === 'string' && s !== 'ping'){ N.tx++; if (s.length > N.txMax){ N.txMax = s.length; N.txMaxWhat = what(s); } }
    return send.call(this, s);
  };
  let RN;
  Object.defineProperty(window, 'RelayNet', {configurable:true, get(){ return RN; }, set(v){
    const client = v.client;
    v.client = (room, pid, onMsg, onStatus) => {
      const c = client(room, pid, m => {
        N.rx++; N.lastRx = Date.now();
        const n = JSON.stringify(m).length; if (n > N.rxMax) N.rxMax = n;
        if (m && m.t === 'view'){ N.lastView = m.v; N.views++; }
        onMsg(m);
      }, ok => { N.ok = ok; onStatus(ok); });
      window.__cli = c; window.__pid = pid; window.__room = room;
      return c;
    };
    RN = v;
  }});
})();
""" % json.dumps(RELAY)

RESULTS = {}      # game -> scenario -> "PASS" / "FAIL: …"
SIZES = {}        # game -> {host_max, host_what, phone_max}
LAT = {}          # game -> [ms]
ERRORS = []


def mark(game, scen, ok, info=""):
    RESULTS.setdefault(game, {})[scen] = "PASS" if ok else "FAIL: " + info
    print(("OK     " if ok else "FEHLER ") + f"{game} · {scen}" + (f" – {info}" if info else ""), flush=True)


class Phone:
    def __init__(self, b, url, name, game):
        self.ctx = b.new_context(viewport={"width": 400, "height": 800})
        self.ctx.add_init_script(INIT)
        self.name, self.game, self.url = name, game, url
        self.pg = None
        self.open()

    def open(self):
        self.pg = self.ctx.new_page()
        self.pg.on("pageerror", lambda e: ERRORS.append(f"{self.game} Handy {self.name}: {e}"))
        self.pg.goto(self.url)
        self.pg.wait_for_timeout(400)
        inp = self.pg.locator("input:visible")
        if inp.count() and not self.pg.evaluate("!!window.__cli"):
            inp.first.fill(self.name)
            inp.first.press("Enter")
        self.pg.wait_for_function("window.__cli && window.__net.views > 0", timeout=15000)
        self.pid = self.pg.evaluate("window.__pid")

    def send(self, msg):
        self.pg.evaluate("m => window.__cli.send(m)", msg)

    def view(self):
        return self.pg.evaluate("window.__net.lastView")

    def close_page(self):
        self.pg.close()


def host_ctx(b):
    c = b.new_context(viewport={"width": 1400, "height": 900})
    c.add_init_script(INIT)
    return c


def open_host(c, game, wait_catalog=False):
    pg = c.new_page()
    pg.on("pageerror", lambda e: ERRORS.append(f"{game} Laptop: {e}"))
    pg.goto(BASE + game)
    if wait_catalog:
        pg.wait_for_function("typeof CAT !== 'undefined' && CAT", timeout=15000)
    pg.evaluate("hostStart(null)")
    pg.wait_for_function("netStatus === 'ready'", timeout=15000)
    return pg


def wait_until(fn, timeout=20, every=0.15, what="Bedingung"):
    end = time.time() + timeout
    while time.time() < end:
        try:
            if fn():
                return True
        except Exception:
            pass
        time.sleep(every)
    raise TimeoutError(f"Zeitüberschreitung: {what}")


def act(h, js):
    h.evaluate(f"() => {{ {js}; }}")


# ---------------------------------------------------------------- Spiel-Adapter
# phase(h) → Phase als Text, setup(h, n) → Einstellungen für einen kurzen Durchlauf,
# step(h, phones) → einen Schritt spielen, True = Spielende erreicht.

class TMB:
    file, store, label = "index.html", "tmb-host-v1", "Trust Me Baby"
    def phase(self, h): return h.evaluate("S.phase")
    def setup(self, h, n): act(h, "S.goal = {mode:'rounds', n:2, double:true}; save()")
    def step(self, h, P):
        st = h.evaluate("""({ph:S.phase, w:S.cur ? writers().map(p=>p.id) : [], el:S.cur ? eligible().map(p=>p.id) : [],
            bl:S.cur ? Object.keys(S.cur.bluffs) : [], vo:S.cur ? Object.keys(S.cur.votes) : [],
            opts:S.cur ? S.cur.options.map(o=>({key:o.key, a:o.author})) : []})""")
        ph, by = st["ph"], {p.pid: p for p in P}
        if ph == "lobby": act(h, "startRound()")
        elif ph == "write":
            for pid in st["w"]:
                if pid not in st["bl"] and pid in by: by[pid].send({"t": "bluff", "text": f"Erfunden von {by[pid].name}"})
        elif ph == "vote":
            for pid in st["el"]:
                if pid not in st["vo"] and pid in by:
                    k = next(o["key"] for o in st["opts"] if o["a"] != pid)
                    by[pid].send({"t": "vote", "key": k})
        elif ph == "reveal": act(h, "nextRound()")
        return ph == "final"


class Schiffe:
    file, store, label = "schiffe-versenken.html", "bs-host-v1", "Schiffe versenken"
    max_players = 2
    def phase(self, h): return h.evaluate("S.phase")
    def setup(self, h, n): act(h, "S.cfg = normCfg({...S.cfg, preset:'blitz', bestOf:1}); applyCfg(S.cfg); save(); renderHost(); broadcast()")
    def step(self, h, P):
        ph, by = h.evaluate("S.phase"), {p.pid: p for p in P}
        if ph == "lobby": act(h, "startPlacing()")
        elif ph == "place":
            for pid in h.evaluate("S.players.filter(p=>!S.locked[p.id]).map(p=>p.id)"):
                by[pid].send({"t": "place", "ships": h.evaluate("randomFleet()")})
        elif ph == "battle":
            for _ in range(8 if getattr(self, 'finish', False) else 2):        # ein paar Schüsse je Schritt, jeder einzeln über den Relay
                t = h.evaluate("""(() => { if (S.phase !== 'battle') return null; const o = opp(S.turn), sh = S.shots[o];
                    const left = S.fleets[o].flat().filter(c => !sh[c]); return {turn:S.turn, i:left[0], seq:S.seq}; })()""")
                if not t: break
                by[t["turn"]].send({"t": "shoot", "i": t["i"]})
                h.wait_for_function(f"S.seq !== {t['seq']}", timeout=8000)
        return h.evaluate("S.phase") == "over"


class Farben:
    file, store, label = "farbenrausch.html", "fr-host-v1", "Farbenrausch"
    def phase(self, h): return h.evaluate("S.phase")
    def setup(self, h, n): act(h, "S.mode = 'klassik'; S.laps = 2; save()")
    def step(self, h, P):
        st = h.evaluate("({ph:S.phase, c:S.cur && {giver:S.cur.giver, opt:S.cur.options, target:S.cur.target}, gs:S.cur && isGuessPhase() ? guessersOf(S.cur).filter(p => !(S.cur.guess[p] && S.cur.guess[p][stepNow()] != null)) : []})")
        ph, by = st["ph"], {p.pid: p for p in P}
        if ph == "lobby": act(h, "startGame()")
        elif ph == "pick": by[st["c"]["giver"]].send({"t": "pick", "i": st["c"]["opt"][0]})
        elif ph == "say": by[st["c"]["giver"]].send({"t": "said"})
        elif ph in ("guess", "guess1", "guess2"):
            for k, pid in enumerate(st["gs"]):
                by[pid].send({"t": "guess", "i": max(0, st["c"]["target"] - k)})
        elif ph == "reveal": by[st["c"]["giver"]].send({"t": "next"})
        return ph == "over"


class Besser:
    file, store, label = "besserwisser.html", "qz-host-v1", "Besserwisser"
    def phase(self, h): return h.evaluate("S.phase")
    def setup(self, h, n): act(h, f"S.mode = 'classic'; S.rounds = {max(2, n)}; S.secs = 60; save()")
    def step(self, h, P):
        st = h.evaluate("({ph:S.phase, ch:S.cur && S.cur.chooser, offer:S.cur && S.cur.offer, q:S.cur && S.cur.qs.length ? {c:curQ().correct, ans:Object.keys(curQ().ans)} : null})")
        ph, by = st["ph"], {p.pid: p for p in P}
        if ph == "lobby": act(h, "startGame()")
        elif ph == "choose": by[st["ch"]].send({"t": "cat", "id": st["offer"][0]})
        elif ph == "read": act(h, "startAnswer(); save(); renderHost(); broadcast()")
        elif ph == "answer":
            for k, p in enumerate(P):
                if p.pid not in st["q"]["ans"]: p.send({"t": "ans", "k": st["q"]["c"] if k % 2 == 0 else (st["q"]["c"] + 1) % 4})
        elif ph in ("reveal", "summary"): by[st["ch"]].send({"t": "next"})
        return ph == "over"


class Blitz:
    file, store, label = "blitzrechner.html", "br-host-v1", "Blitzrechner"
    def __init__(self): self.k = 0
    def phase(self, h): return h.evaluate("S.phase")
    def setup(self, h, n): act(h, "S.mode = 'classic'; S.levels = [1, 2]; S.per = 2; save()")
    def step(self, h, P):
        st = h.evaluate("({ph:S.phase, c:S.cur && {ans:S.cur.task.ans, w:S.cur.winner, s:S.cur.second}})")
        ph = st["ph"]
        if ph == "lobby": act(h, "startGame()")
        elif ph in ("level", "ready"): act(h, "phaseTo('task', 30000); save(); renderHost(); broadcast()")
        elif ph == "task":
            c = st["c"]
            if not c["w"]:
                self.k += 1
                P[self.k % len(P)].send({"t": "try", "n": str(c["ans"] + 1)})      # erst falsch: Sperre
                P[(self.k + 1) % len(P)].send({"t": "try", "n": str(c["ans"])})
            elif not c["s"]:
                for p in P:
                    if p.pid != c["w"]: p.send({"t": "try", "n": str(c["ans"])}); break
        elif ph == "result": act(h, "next(); save(); renderHost(); broadcast()")
        return ph == "over"


class Plaetzchen:
    file, store, label = "plaetzchenjagd.html", "pj-host-v1", "Plätzchenjagd"
    max_players, resumes = 4, False          # Partie liegt nur im Speicher: nach Neuladen zurück in die Lobby
    def __init__(self): self.k = 0
    def phase(self, h): return h.evaluate("S.phase === 'lobby' ? 'lobby' : (G ? G.phase : 'none')")
    def setup(self, h, n): act(h, "S.mode = 'versus'; save()")
    def step(self, h, P):
        ph = self.phase(h)
        if ph == "lobby": act(h, "startGame()")
        elif ph in ("ready", "play"):
            self.k += 1
            d = "lrud"[self.k % 4]
            for p in P: p.send({"t": "dir", "d": d})
            pids = [p.pid for p in P]
            h.wait_for_function(f"{json.dumps(pids)}.every(id => !G.players[id] || G.players[id].state !== 'play' || G.players[id].next === {d!r})", timeout=5000)
            self.steered = getattr(self, "steered", 0) + 1
            if self.steered >= 6 and getattr(self, "finish", False): act(h, "G.timeLeft = Math.min(G.timeLeft, 0.3)")
        return ph == "over"


class Puck:
    file, store, label = "pixelpuck.html", "pp-host-v1", "Pixelpuck"
    resumes = False                       # Match liegt nur im Speicher: nach Neuladen zurück in die Lobby
    def __init__(self): self.k = 0
    def phase(self, h): return h.evaluate("S.phase === 'game' && matchEnded ? 'ended' : S.phase")
    def setup(self, h, n): act(h, f"S.cfg.layout = {'vier' if n >= 4 else 'duell'!r}; S.cfg.target = 3; save()")
    def step(self, h, P):
        ph = self.phase(h)
        if ph == "lobby": act(h, "startMatch()")
        elif ph == "game":
            self.k += 1
            v = round(0.1 + 0.8 * ((self.k * 0.37) % 1), 3)
            court = h.evaluate("Object.fromEntries(Object.entries(S.court).filter(([s,id]) => id).map(([s,id]) => [id, s]))")
            for p in P:
                if p.pid in court: p.send({"t": "pos", "p": v})
            for p in P:
                if p.pid in court:
                    h.wait_for_function(f"Math.abs(G.pad[{court[p.pid]!r}].input - {v}) < 1e-6", timeout=5000)
            if self.k >= 8 and getattr(self, "finish", False): act(h, f"endMatch({next(iter(court.values()))!r})")
        return ph in ("ended", "next")


class Hinweis:
    file, store, label = "hinweis-ratespiel.html", "hr-host-v1", "Hinweis-Ratespiel"
    catalog = True
    def __init__(self): self.k = 0
    def phase(self, h): return h.evaluate("S.phase")
    def setup(self, h, n): act(h, "S.cfg.mode = 'alle'; S.cfg.len = 'r4'; S.cfg.risk = 'minus'; save()")
    def step(self, h, P):
        ph = h.evaluate("S.phase")
        if ph == "lobby": act(h, "newGame(); save(); renderHost(); broadcast()")
        elif ph == "play":
            self.k += 1
            P[self.k % len(P)].send({"t": "guess", "text": "Sicher falsch Xyzzy"})
            P[(self.k + 1) % len(P)].send({"t": "guess", "text": h.evaluate("puzzle().loesung")})
        elif ph == "result": act(h, "nextPuzzle()")
        return ph == "over"


class Arena:
    file, store, label = "arena.html", "ar-host-v1", "Arena"
    max_players = 8
    def __init__(self): self.rounds_with_input = 0
    def phase(self, h): return h.evaluate("S.phase")
    def setup(self, h, n): act(h, f"S.cfg.hearts = {2 if n == 2 else 1}; save()")
    def step(self, h, P):
        ph = h.evaluate("S.phase")
        if ph == "lobby": act(h, "startMatch()")
        elif ph in ("intro", "result", "finale"): act(h, "skipNext()")
        elif ph == "play":
            st = h.evaluate("({g:S.cur.game, d:S.cur.data, ids:S.cur.ids, r:S.round})")
            # Die eingebauten Bots spielen, aber auf dem Handy und über den Relay (window.__cli)
            SC = "S.phase === 'play' ? JSON.stringify(GAMES[S.cur.game].score(S.cur.data, S.cur.ids)) : null"
            first, t0 = h.evaluate(SC), time.time()
            while time.time() - t0 < 9:
                st = h.evaluate("({g:S.cur && S.cur.game, d:S.cur && S.cur.data, ids:S.cur ? S.cur.ids : [], r:S.round, ph:S.phase})")
                if st["ph"] != "play": break
                for p in P:
                    if p.pid in st["ids"]:
                        p.pg.evaluate("""([g, d, pid, r]) => { const M = window.__botMem || (window.__botMem = {}), k = r + '|' + pid;
                            const mem = M[k] || (M[k] = {sk:.5 + Math.random() * .45});
                            GAMES[g].bot(d, pid, mem.sk, mem, m => window.__cli.send({...m, r}), Date.now()); }""",
                                      [st["g"], st["d"], p.pid, st["r"]])
                time.sleep(0.25)
                now = h.evaluate(SC)
                if now and now != first and time.time() - t0 > 5: break
            if h.evaluate(SC) not in (None, first): self.rounds_with_input += 1
            act(h, "endPlayNow()")
        return ph == "over"


GAMES = [TMB, Schiffe, Farben, Besser, Blitz, Plaetzchen, Puck, Hinweis, Arena]


def play(g, h, P, max_steps=400, stop=None, timeout=150):
    end = time.time() + timeout
    for i in range(max_steps):
        if time.time() > end: raise TimeoutError(f"Spiel nach {timeout}s nicht fertig (Phase {g.phase(h)})")
        if g.step(h, P): return True
        if stop and stop(i): return False
        time.sleep(0.12)
    raise TimeoutError(f"nach {max_steps} Schritten nicht fertig (Phase {g.phase(h)})")


def latency(P, n=8):
    out = []
    for _ in range(n):
        for p in P:
            ms = p.pg.evaluate("""(name) => new Promise(res => { const n0 = window.__net.views, t = performance.now();
                window.__cli.send({t:'hello', name}); const iv = setInterval(() => { if (window.__net.views > n0){ clearInterval(iv); res(performance.now() - t); } }, 2);
                setTimeout(() => { clearInterval(iv); res(-1); }, 4000); })""", p.name)
            out.append(ms)
    return out


def online_all(h, P):
    return h.evaluate(f"{json.dumps([p.pid for p in P])}.every(id => online(id))")


def size_note(game, h, P):
    s = SIZES.setdefault(game, {"host_max": 0, "host_what": "", "phone_max": 0})
    try:
        n = h.evaluate("window.__net")
        if n["txMax"] > s["host_max"]: s["host_max"], s["host_what"] = n["txMax"], n["txMaxWhat"]
    except Exception: pass
    for p in P:
        try: s["phone_max"] = max(s["phone_max"], p.pg.evaluate("window.__net.txMax"))
        except Exception: pass


def run_game(b, G, n_phones=2):
    g = G()
    game = g.file
    tag = "" if n_phones == 2 else f" ({n_phones} Handys)"
    hc = host_ctx(b)
    h = open_host(hc, game, getattr(g, "catalog", False))
    url = h.evaluate("joinUrl()")
    names = ["Anna", "Ben", "Clara", "David", "Ella", "Finn"][:n_phones]
    P = []
    try:
        P = [Phone(b, url, nm, game) for nm in names]
        wait_until(lambda: h.evaluate("S.players.length") == n_phones and online_all(h, P), 15, what="alle Handys in der Lobby")
        assert sorted(h.evaluate("S.players.map(p=>p.name)")) == sorted(names)
        mark(game, "join" + tag, True, f"Code {url.split('=')[-1]}")
    except Exception as e:
        mark(game, "join" + tag, False, str(e).splitlines()[0]); hc.close(); [p.ctx.close() for p in P]; return
    if n_phones == 2:
        LAT[game] = [x for x in latency(P) if x >= 0]
    g.setup(h, n_phones)
    room = url.split("=")[-1]

    if n_phones != 2:
        try:
            g.finish = True
            play(g, h, P, timeout=300)
            mark(game, "full game" + tag, True)
        except Exception as e:
            mark(game, "full game" + tag, False, str(e).splitlines()[0])
        size_note(game, h, P); hc.close(); [p.ctx.close() for p in P]; return

    # 2) spielen, bis das Spiel richtig läuft
    try:
        play(g, h, P, stop=lambda i: i >= 3 and g.phase(h) not in ("lobby",))
        mark(game, "play over relay (2 players)", True, f"Phase {g.phase(h)}")
    except Exception as e:
        mark(game, "play over relay (2 players)", False, str(e).splitlines()[0])

    # 3) Handy schließen und wieder öffnen
    try:
        p = P[1]; old_pid, n_before = p.pid, h.evaluate("S.players.length")
        p.close_page()
        time.sleep(1.5)
        if hasattr(g, "step"):   # Spiel läuft weiter, während das Handy weg ist
            try: g.step(h, [P[0]])
            except Exception: pass
        p.open()
        assert p.pid == old_pid, f"neue pid {p.pid} statt {old_pid}"
        wait_until(lambda: h.evaluate(f"online({p.pid!r})"), 15, what="Host sieht Handy wieder")
        v = p.view()
        assert h.evaluate("S.players.length") == n_before, "Person doppelt angelegt"
        assert v and v.get("screen") not in ("join", "late", "full", "freed"), f"Handy-Ansicht {v and v.get('screen')}"
        assert h.evaluate(f"S.players.find(x => x.id === {p.pid!r}).name") == p.name
        mark(game, "phone reconnect", True, f"Ansicht {v.get('screen')}")
    except Exception as e:
        mark(game, "phone reconnect", False, str(e).splitlines()[0])

    # weiterspielen
    try:
        if g.phase(h) not in ("over", "final", "ended"):
            play(g, h, P, stop=lambda i: i >= 1)
    except Exception as e:
        mark(game, "play after phone reconnect", False, str(e).splitlines()[0])

    # 4) Laptop lädt neu
    try:
        time.sleep(1.0)                      # letzte Handy-Nachrichten ankommen lassen
        ph_before = g.phase(h)
        t0 = int(time.time() * 1000)
        h.reload()
        h.wait_for_function("typeof netStatus !== 'undefined'")
        if getattr(g, "catalog", False): h.wait_for_function("typeof CAT !== 'undefined' && CAT", timeout=15000)
        h.evaluate(f"hostStart(JSON.parse(localStorage.getItem({g.store!r})))")
        h.wait_for_function("netStatus === 'ready'", timeout=15000)
        assert h.evaluate("S.code") == room, "Code hat sich geändert"
        wait_until(lambda: online_all(h, P), 20, what="Handys melden sich beim neu geladenen Laptop")
        wait_until(lambda: all(p.pg.evaluate(f"window.__net.lastRx > {t0}") for p in P), 15, what="Handys bekommen neue Ansicht")
        ph_after = g.phase(h)
        if getattr(g, "resumes", True):
            # Zeitgesteuerte Phasen dürfen während des Neuladens von selbst weiterlaufen, nur nicht zurück in die Lobby
            assert ph_before == "lobby" or ph_after != "lobby", f"Phase {ph_before} → {ph_after}"
            mark(game, "host reload", True, f"Phase {ph_before} → {ph_after}")
        else:
            assert ph_after == "lobby"
            assert all(p.view().get("screen") == "lobby" for p in P), "Handys nicht in der Lobby"
            mark(game, "host reload", True, f"Match {ph_before} → Lobby (gewollt), Handys verbunden")
    except Exception as e:
        mark(game, "host reload", False, str(e).splitlines()[0])

    # 5) bis zum Ende
    try:
        g.finish = True
        play(g, h, P, timeout=300)
        if isinstance(g, Arena) and not g.rounds_with_input: raise Exception("keine Handy-Eingabe kam in einer Arena-Runde an")
        info = ""
        if isinstance(g, Arena): info = f"{g.rounds_with_input} Runden mit Handy-Eingaben"
        # Handys sehen das Ende
        time.sleep(1.0)
        scr = [ (p.view() or {}).get("screen") for p in P ]
        mark(game, "game end reached", True, (info + " " if info else "") + f"Handys: {scr}")
    except Exception as e:
        mark(game, "game end reached", False, str(e).splitlines()[0])
    size_note(game, h, P)
    hc.close(); [p.ctx.close() for p in P]


# ---------------------------------------------------------------- Server und Transport

def raw_handshake(path, origin):
    u = urlparse(RELAY.replace("wss://", "https://").replace("ws://", "http://"))
    port = u.port or (443 if u.scheme == "https" else 80)
    s = socket.create_connection((u.hostname, port), timeout=5)
    if u.scheme == "https":
        import ssl; s = ssl.create_default_context().wrap_socket(s, server_hostname=u.hostname)
    req = (f"GET {path} HTTP/1.1\r\nHost: {u.hostname}:{port}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
           f"Sec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\nSec-WebSocket-Version: 13\r\n" + (f"Origin: {origin}\r\n" if origin else "") + "\r\n")
    s.sendall(req.encode()); line = s.recv(200).decode(errors="replace").split("\r\n")[0]; s.close()
    return int(line.split()[1])


def server_checks(b):
    G = "worker"
    cases = [("/r/arena-xmas-ABCD", "http://localhost:8000", 101, "arena prefix accepted"),
             ("/r/blitzrechner-xmas-abcd", "http://127.0.0.1:5500", 101, "localhost/127.0.0.1 origin accepted"),
             ("/r/fremd-xmas-ABCD", "http://localhost:8000", 404, "unknown prefix rejected"),
             ("/r/arena-xmas-AB", "http://localhost:8000", 404, "too-short code rejected"),
             ("/r/arena-xmas-ABCD", "https://evil.example", 403, "foreign origin rejected"),
             ("/r/arena-xmas-ABCD", None, 403, "missing origin rejected"),
             ("/r/arena-xmas-ABCD", "https://marco.netlify.app", 101, "*.netlify.app origin accepted"),
             ("/r/arena-xmas-ABCD", "https://x.github.io", 101, "*.github.io origin accepted")]
    for path, origin, want, label in cases:
        try:
            got = raw_handshake(path, origin)
            mark(G, label, got == want, f"HTTP {got}" if got != want else f"HTTP {got}")
        except Exception as e:
            mark(G, label, False, str(e))

    c = host_ctx(b); pg = c.new_page(); pg.goto(BASE + "blitzrechner.html")
    # Nachricht über MAX_MSG wird verworfen, darunter kommt sie an
    try:
        res = pg.evaluate("""async () => {
            const room = 'blitzrechner-xmas-zz' + Math.random().toString(36).slice(2,6);
            const got = [];
            const H = RelayNet.host(room, (from, msg) => got.push(JSON.stringify(msg).length), () => {});
            await new Promise(r => setTimeout(r, 800));
            const C = RelayNet.client(room, 'p1', () => {}, () => {});
            await new Promise(r => setTimeout(r, 800));
            C.send({t:'x', pad:'a'.repeat(60000)});
            C.send({t:'x', pad:'a'.repeat(70000)});
            C.send({t:'x', pad:'small'});
            await new Promise(r => setTimeout(r, 1200));
            H.close(); return got; }""")
        ok = len(res) == 2 and res[0] > 59000 and res[1] < 100
        mark(G, "MAX_MSG: 60 KB passes, 70 KB dropped silently", ok, f"angekommen: {res}")
    except Exception as e:
        mark(G, "MAX_MSG: 60 KB passes, 70 KB dropped silently", False, str(e))
    # MAX_CLIENTS
    try:
        res = pg.evaluate("""async (base) => {
            const room = 'arena-xmas-mc' + Math.random().toString(36).slice(2,6);
            const codes = []; const ws = [];
            for (let i = 0; i < 31; i++){ const w = new WebSocket(base + '/r/' + room + '?role=client'); w.onclose = e => codes.push(e.code); ws.push(w);
              await new Promise(r => setTimeout(r, 40)); }
            await new Promise(r => setTimeout(r, 4000));
            const open = ws.filter(w => w.readyState === 1).length; ws.forEach(w => w.close()); return {open, codes}; }""", RELAY)
        mark(G, "MAX_CLIENTS 30: 31st phone closed with 4029", res["open"] == 30 and 4029 in res["codes"], json.dumps(res))
    except Exception as e:
        mark(G, "MAX_CLIENTS 30: 31st phone closed with 4029", False, str(e))
    c.close()


def transport_checks(b):
    G = "transport"
    # Fremder Laptop mit gleichem Code; Laptop-Tab ganz neu (neuer Schlüssel) nach sauberem Schließen
    try:
        hc = host_ctx(b)
        h = open_host(hc, "blitzrechner.html")
        code = h.evaluate("S.code")
        ph = Phone(b, h.evaluate("joinUrl()"), "Oma", "transport")
        wait_until(lambda: h.evaluate("S.players.length") == 1, 15, what="Oma in der Lobby")
        other = host_ctx(b).new_page(); other.goto(BASE + "blitzrechner.html")
        got = other.evaluate(f"""() => new Promise(r => {{ RelayNet.host(PREFIX + {code!r}, () => {{}}, st => {{ if (st !== 'reconnecting') r(st); }}); setTimeout(() => r('timeout'), 8000); }})""")
        mark(G, "foreign laptop with same code gets 'taken'", got == "taken", got)
        other.context.close()
        # Tab schließen, neuer Tab im selben Browser (sessionStorage-Schlüssel neu) → muss sofort 'ready' bekommen
        saved = h.evaluate(f"localStorage.getItem('br-host-v1')")
        h.close()
        h2 = hc.new_page(); h2.goto(BASE + "blitzrechner.html")
        h2.evaluate("hostStart(JSON.parse(localStorage.getItem('br-host-v1')))")
        t = time.time()
        h2.wait_for_function("netStatus === 'ready'", timeout=20000)
        same = h2.evaluate("S.code") == code
        wait_until(lambda: h2.evaluate("S.players.every(p => online(p.id))"), 15, what="Oma wieder online")
        mark(G, "host tab closed + reopened (new key) gets room back", same, f"{time.time()-t:.1f}s, Code {'gleich' if same else 'NEU'}")
        # Handy kurz offline (WLAN weg) → kommt von selbst wieder
        ph.ctx.set_offline(True)
        time.sleep(15)                    # länger als STALE (13 s) in relay.js: Herzschlag muss neu verbinden
        ph.ctx.set_offline(False)
        t0 = int(time.time() * 1000)
        h2.evaluate("S.players.length && broadcast()")
        wait_until(lambda: ph.pg.evaluate(f"window.__net.lastRx > {t0} && window.__net.ok"), 30, what="Handy nach Offline wieder verbunden")
        mark(G, "phone offline 15 s → reconnects", True)
        hc.close(); ph.ctx.close()
    except Exception as e:
        mark(G, "host takeover / reopen / offline", False, str(e).splitlines()[0])

    # Laptop-Verbindung hängt (kein Ping, kein Close, z. B. WLAN weg), neuer Tab mit neuem Schlüssel:
    # muss den Raum nach spätestens HOST_SILENT_MS (20 s) bekommen statt ewig "taken"
    try:
        room = "blitzrechner-xmas-st" + str(int(time.time()) % 100000)
        u = urlparse(RELAY.replace("wss://", "https://").replace("ws://", "http://"))
        if u.scheme != "http": raise Exception("nur gegen lokalen Relay (ws://)")
        sk = socket.create_connection((u.hostname, u.port or 80), timeout=5)
        sk.sendall((f"GET /r/{room}?role=host&key=OLDKEY HTTP/1.1\r\nHost: {u.hostname}:{u.port}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                    "Sec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\nSec-WebSocket-Version: 13\r\nOrigin: http://localhost:8000\r\n\r\n").encode())
        assert b" 101 " in sk.recv(300)
        pg = host_ctx(b).new_page(); pg.goto(BASE + "blitzrechner.html")
        t0, seen = time.time(), []
        while time.time() - t0 < 40:
            st = pg.evaluate(f"""() => new Promise(r => {{ const t = RelayNet.host({room!r}, () => {{}}, st => {{ if (st !== 'reconnecting'){{ t.close(); r(st); }} }}); setTimeout(() => r('timeout'), 6000); }})""")
            seen.append(st)
            if st == "ready": break
            time.sleep(4)
        sk.close(); pg.context.close()
        mark(G, "silent dead host is replaced by new tab within ~20 s", seen[-1] == "ready" and seen[0] == "taken", f"{time.time()-t0:.0f}s, {seen}")
    except Exception as e:
        mark(G, "silent dead host is replaced by new tab within ~20 s", False, str(e).splitlines()[0])


def main():
    only = [a.lower() for a in sys.argv[1:]]
    games = [G for G in GAMES if not only or any(o in G.file for o in only)]
    with sync_playwright() as p:
        b = p.chromium.launch()
        if not only:
            server_checks(b)
            transport_checks(b)
        for G in games:
            t = time.time()
            run_game(b, G, 2)
            if not QUICK:
                n = min(4, getattr(G, "max_players", 4))
                if n > 2: run_game(b, G, n)
            print(f"       ({G.file}: {time.time()-t:.0f}s)", flush=True)
        b.close()

    print("\n=== Ergebnis")
    fails = 0
    for game, sc in RESULTS.items():
        for k, v in sc.items():
            if v != "PASS": fails += 1
            print(f"{game:26} {k:52} {v}")
    print("\n=== Größte Nachrichten (Zeichen, Grenze MAX_MSG = 65536)")
    for game, s in SIZES.items():
        print(f"{game:26} Laptop→Handy {s['host_max']:6} ({s['host_what']})   Handy→Laptop {s['phone_max']:5}")
    print("\n=== Laufzeit Hallo → Ansicht (ms, lokal)")
    for game, xs in LAT.items():
        if xs: print(f"{game:26} median {statistics.median(xs):6.1f}   max {max(xs):6.1f}   n={len(xs)}")
    for e in ERRORS:
        print("JS-Fehler:", e)
    sys.exit(1 if fails or ERRORS else 0)


if __name__ == "__main__":
    main()
