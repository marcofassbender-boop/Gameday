/* Session: ein Spieleabend, eine Anmeldung.
 *
 * Der Laptop startet auf der Startseite eine Session (eigener Raum "session-xmas-CODE" auf dem Relay-Server).
 * Handys scannen einmal den QR-Code (index.html?s=CODE), geben einmal ihren Namen ein und bleiben dann
 * den ganzen Abend dabei. Öffnet der Laptop ein Spiel, meldet das Spiel seinen Raum-Code an die Session,
 * alle Handys springen automatisch in den passenden Controller und sind dort ohne Namenseingabe angemeldet.
 * Zurück in der Lobby springen die Handys zurück auf den Warte-Bildschirm.
 *
 * Laptop (Host):
 *   Session.get() / start() / end()          Zustand in localStorage "sa-session" (Tab-Testmodus: sessionStorage)
 *   Session.connect(onChange)                 Session-Raum öffnen (Startseite und jedes Spiel)
 *   Session.setStage("register"|"lobby"), Session.clearGame()
 *   Session.isHostGame()                      Spiel wurde aus der Session-Lobby gestartet (?session=1)
 *   Session.resume(saved)                     gespeicherten Spielstand nur übernehmen, wenn er zum laufenden Session-Spiel gehört
 *   Session.attachHost(file, getCode)         Spiel meldet seinen Raum-Code (wird beobachtet, ändert sich z. B. bei "taken")
 *   Session.corner({lobby})                   Leiste oben rechts: Spielerzahl, „+ Spieler“ (QR), Lobby, „Session beenden“
 *   Session.joinUrl(), Session.qrSvg(url)
 *
 * Handy:
 *   Session.phoneApp(code, root)              index.html?s=CODE: Name einmal, dann Warte-Bildschirm
 *   Session.phoneName()                       Name aus "sa-name" (Spiele füllen damit ihre Anmeldung vor)
 *   Session.followPhone()                     in jedem Spiel-Controller: folgt dem Laptop zum nächsten Spiel / zurück zur Lobby
 *
 * Nachrichten  Handy → Laptop: {t:"hello", name} alle 3 s (ohne Namen {t:"ping"})
 *              Laptop → Handy: {t:"state", code, stage, game:{file,code}|null, players:[{name,on}], ended?}
 */
(function(){
  const P = new URLSearchParams(location.search);
  const LOCAL = P.has("local");
  const PREFIX = "session-xmas-";
  const SKEY = "sa-session";
  const st = () => LOCAL ? sessionStorage : localStorage;
  const jget = k => { try{ return JSON.parse(st().getItem(k)); }catch(e){ return null; } };
  const jset = (k, v) => { try{ st().setItem(k, JSON.stringify(v)); }catch(e){} };
  const jdel = k => { try{ st().removeItem(k); }catch(e){} };
  const rid = (n=8) => Array.from(crypto.getRandomValues(new Uint8Array(n))).map(b=>"abcdefghjkmnpqrstuvwxyz23456789"[b%31]).join("");
  const newCode = () => Array.from(crypto.getRandomValues(new Uint8Array(4))).map(b=>"ABCDEFGHJKLMNPQRSTUVWXYZ"[b%24]).join("");
  const cleanCode = c => String(c || "").toUpperCase().replace(/[^A-Z]/g, "").slice(0, 4);
  const localQ = LOCAL ? "&local=1" : "";

  function el(tag, attrs, ...kids){
    const e = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})){
      if (v == null || v === false) continue;
      if (k === "class") e.className = v;
      else if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
      else e.setAttribute(k, v === true ? "" : v);
    }
    for (const kid of kids.flat()){ if (kid == null || kid === false) continue; e.append(kid.nodeType ? kid : document.createTextNode(String(kid))); }
    return e;
  }

  /* ---------- Verbindung (Relay-Server oder BroadcastChannel im Tab-Testmodus) ---------- */
  function hostT(code, onMsg, onStatus){
    if (LOCAL){
      const ch = new BroadcastChannel("sa-session-" + code);
      ch.onmessage = e => { const d = e.data; if (d && d.dir === "up") onMsg(d.from, d.msg, m => ch.postMessage({dir:"down", to:d.from, msg:m})); };
      setTimeout(() => onStatus("ready"), 0);
      return { close(){ ch.close(); } };
    }
    if (!window.RelayNet){ setTimeout(() => onStatus("nolib"), 0); return { close(){} }; }
    return RelayNet.host(PREFIX + code, onMsg, onStatus);
  }
  function clientT(code, pid, onMsg, onStatus){
    if (LOCAL){
      const ch = new BroadcastChannel("sa-session-" + code);
      ch.onmessage = e => { const d = e.data; if (d && d.dir === "down" && d.to === pid) onMsg(d.msg); };
      setTimeout(() => onStatus(true), 0);
      return { send: m => ch.postMessage({dir:"up", from:pid, msg:m}) };
    }
    if (!window.RelayNet){ setTimeout(() => onStatus(false), 0); return { send(){} }; }
    return RelayNet.client(PREFIX + code, pid, onMsg, onStatus);
  }

  /* =====================================================================
     LAPTOP
     ===================================================================== */
  let H = null, conn = null, links = {}, seen = {}, status = "connecting", lastOn = "", takenTries = 0;
  const listeners = [];
  const get = () => (H = jget(SKEY));
  const save = () => { if (H) jset(SKEY, H); };
  const online = pid => Date.now() - (seen[pid] || 0) < 9000;
  const notify = () => { listeners.forEach(f => { try{ f(); }catch(e){ console.error(e); } }); refreshCorner(); };

  function start(){ H = { code:newCode(), stage:"register", players:[], game:null, at:Date.now() }; save(); return H; }
  function view(){
    return { t:"state", code:H.code, stage:H.stage, game:H.game || null,
             players:H.players.map(p => ({ name:p.name, on:online(p.id) })) };
  }
  function broadcast(extra){ if (!H) return; const v = Object.assign(view(), extra || {}); for (const pid of Object.keys(links)) links[pid](v); }

  function connect(onChange){
    if (onChange) listeners.push(onChange);
    if (!get() || conn) return;
    conn = hostT(H.code, (pid, msg, reply) => {
      if (!msg || typeof msg !== "object" || !H) return;
      links[pid] = reply;
      const was = online(pid); seen[pid] = Date.now();
      if (msg.t === "hello"){
        const name = String(msg.name || "").trim().slice(0, 24);
        if (name){
          let p = H.players.find(x => x.id === pid), changed = false;
          if (!p){ H.players.push(p = { id:pid, name }); changed = true; }
          else if (p.name !== name){ p.name = name; changed = true; }
          if (changed){ save(); notify(); broadcast(); return; }
        }
      }
      reply(view());
      if (!was){ notify(); broadcast(); }
    }, s => {
      status = s;
      if (s === "taken" && takenTries++ < 3){ const old = conn; conn = null; setTimeout(() => { try{ old && old.close(); }catch(e){} connect(); }, 4000); }
      if (s === "ready") takenTries = 0;
      notify();
    });
    setInterval(() => {
      if (!H) return;
      const on = H.players.filter(p => online(p.id)).map(p => p.id).join(",");
      if (on !== lastOn){ lastOn = on; notify(); broadcast(); }
    }, 2000);
  }

  function setStage(stage){ if (!H) return; H.stage = stage; save(); broadcast(); notify(); }
  function setGame(g){ if (!H) return; H.game = g; if (g) H.stage = "lobby"; save(); broadcast(); notify(); }
  function clearGame(){ if (H && H.game) setGame(null); }

  function end(){
    if (!H) return;
    broadcast({ ended:true });
    const c = conn; conn = null; H = null; jdel(SKEY);
    setTimeout(() => { try{ c && c.close(); }catch(e){} }, 600);
  }

  // Spiel-Seiten: vom Laptop aus der Session-Lobby geöffnet (game.html?session=1)
  const isHostGame = () => P.has("session") && !P.has("join") && !P.has("demo") && !!get();
  const resume = saved => (saved && get() && H.game && saved.code === H.game.code) ? saved : null;
  function attachHost(file, getCode){
    connect();
    corner({});
    const check = () => {
      let code = null; try{ code = getCode(); }catch(e){}
      if (code && H && (!H.game || H.game.code !== code || H.game.file !== file)) setGame({ file, code });
    };
    check(); setInterval(check, 700);
  }

  function base(){ return location.origin + location.pathname.replace(/[^/]*$/, ""); }
  function joinUrl(){ return H ? base() + "index.html?s=" + H.code + localQ : ""; }
  function qrSvg(url){
    try{ if (window.qrcode && url.length < 1500){ const q = qrcode(0, "M"); q.addData(url); q.make(); return q.createSvgTag({ cellSize:8, margin:0, scalable:true }); } }catch(e){}
    return "";
  }
  const onlineCount = () => H ? H.players.filter(p => online(p.id)).length : 0;

  /* ---------- Leiste oben rechts (Laptop, Startseite und alle Spiele) ---------- */
  let cornerEl = null, cornerOpt = {};
  function corner(opt){
    cornerOpt = opt || {};
    css();
    if (!cornerEl){ cornerEl = el("div", { id:"ses-corner", class:"ses-corner", role:"toolbar", "aria-label":"Session" }); document.body.append(cornerEl); }
    refreshCorner();
  }
  let cornerOpen = false;
  function refreshCorner(){
    if (!cornerEl) return;
    if (!H){ cornerEl.remove(); cornerEl = null; return; }
    const n = H.players.length, on = onlineCount(), inGame = !cornerOpt.lobby;
    const lamp = status === "ready" ? "on" : status === "taken" ? "bad" : "";
    cornerEl.classList.toggle("ses-mini", inGame);
    cornerEl.classList.toggle("open", inGame && cornerOpen);
    const count = el(inGame ? "button" : "span", { type:inGame ? "button" : null, class:"ses-count", "aria-expanded":inGame ? String(cornerOpen) : null,
        title:`${on} von ${n} Handys verbunden · Session ${H.code}`, onclick:inGame ? () => { cornerOpen = !cornerOpen; refreshCorner(); } : null },
      el("i", { class:"ses-lamp " + lamp, "aria-hidden":"true" }), `${n} Spieler`, inGame ? el("span", { class:"ses-car", "aria-hidden":"true" }, cornerOpen ? "▴" : "▾") : null);
    const acts = [
      el("button", { type:"button", class:"ses-b", onclick:() => { cornerOpen = false; refreshCorner(); addPlayers(); } }, "+ Spieler"),
      inGame ? el("a", { class:"ses-b", href:"index.html" + (LOCAL ? "?local=1" : "") }, "Lobby") : null,
      el("button", { type:"button", class:"ses-b ses-end", onclick:askEnd }, "Session beenden")].filter(Boolean);
    cornerEl.replaceChildren(count, ...(inGame && !cornerOpen ? [] : acts));
  }
  function askEnd(){
    if (!confirm("Session beenden? Alle Handys werden abgemeldet. Die Abend-Tabelle bleibt erhalten.")) return;
    end();
    setTimeout(() => { location.href = "index.html" + (LOCAL ? "?local=1" : ""); }, 650);
  }

  /* ---------- „+ Spieler“: QR-Code zum Nachmelden ---------- */
  function addPlayers(){
    if (!H) return;
    css();
    document.querySelectorAll(".ses-ov").forEach(e => e.remove());
    const url = joinUrl();
    const qr = el("div", { class:"ses-qr", role:"img", "aria-label":"QR-Code zum Beitreten" }); qr.innerHTML = qrSvg(url);
    const list = el("ul", { class:"ses-list" });
    const fill = () => {
      if (!H){ close(); return; }
      list.replaceChildren(...(H.players.length ? H.players.map(p => el("li", { class:online(p.id) ? "on" : "" }, el("i", { "aria-hidden":"true" }), p.name))
        : [el("li", { class:"none" }, "Noch niemand angemeldet")]));
    };
    const close = () => { ov.remove(); document.removeEventListener("keydown", onKey); const i = listeners.indexOf(fill); if (i >= 0) listeners.splice(i, 1); };
    const onKey = e => { if (e.key === "Escape") close(); };
    const ov = el("div", { id:"ses-ov", class:"ses-ov", role:"dialog", "aria-modal":"true", "aria-label":"Spieler hinzufügen", onclick:e => { if (e.target === ov) close(); } },
      el("div", { class:"ses-card" },
        el("div", { class:"ses-k" }, "Spieler hinzufügen"),
        el("div", { class:"ses-cols" },
          qr,
          el("div", { class:"ses-side" },
            el("p", { class:"ses-big" }, "QR-Code scannen, Namen eintippen, fertig."),
            el("p", { class:"ses-small" }, "Wer dazukommt, landet direkt im laufenden Spiel."),
            el("div", { class:"ses-code" }, "Code ", el("b", {}, H.code)),
            el("div", { class:"ses-url" }, url),
            list)),
        el("button", { type:"button", class:"ses-b ses-done", onclick:() => close() }, "Fertig")));
    document.body.append(ov);
    listeners.push(fill); fill();
    document.addEventListener("keydown", onKey);
    setTimeout(() => ov.querySelector(".ses-done").focus(), 30);
  }

  /* =====================================================================
     HANDY
     ===================================================================== */
  function phonePid(){ let p = jget("sa-pid"); if (!p){ p = rid(); jset("sa-pid", p); } return p; }
  const phoneName = () => P.has("s") ? (jget("sa-name") || "") : "";
  const gameUrl = (g, code) => g.file + "?join=" + g.code + "&s=" + code + localQ;
  const lobbyUrl = code => "index.html?s=" + code + localQ;
  function onPage(g){
    const f = location.pathname.split("/").pop() || "index.html";
    return f === g.file && cleanCode(P.get("join")) === g.code;
  }

  // Warte-Bildschirm auf dem Handy (index.html?s=CODE)
  function phoneApp(rawCode, root){
    css();
    const code = cleanCode(rawCode);
    const pid = phonePid();
    let name = jget("sa-name") || "", client = null, connected = false, v = null, editing = false;
    document.documentElement.classList.add("ses-phone-on");
    const shell = (...content) => el("div", { id:"ses-ph", class:"ses-phone" },
      el("div", { class:"ses-top" }, el("span", { class:"ses-brand" }, "Spieleabend"),
        (jget("sa-ended") === code || (v && v.ended)) ? null
          : el("span", { class:"ses-net" }, el("i", { class:"ses-lamp" + (connected ? " on" : ""), "aria-hidden":"true" }), connected ? (name || "verbunden") : "verbinde …")),
      el("div", { class:"ses-body" }, ...content));

    function askName(){
      editing = true;
      const input = el("input", { id:"ses-nm", value:name, maxlength:"24", autocomplete:"given-name", autocapitalize:"words", placeholder:"z. B. Tante Ulla" });
      const go = () => { const n = input.value.trim(); if (!n){ input.focus(); return; } name = n; jset("sa-name", n); editing = false; startConn(); render(); };
      input.addEventListener("keydown", e => { if (e.key === "Enter") go(); });
      root.replaceChildren(shell(
        el("h1", { class:"ses-h" }, "Let the Games begin"),
        el("p", { class:"ses-p" }, "Einmal anmelden, dann bist du den ganzen Abend dabei."),
        el("label", { for:"ses-nm", class:"ses-lbl" }, "Dein Name"), input,
        el("button", { type:"button", class:"ses-go", onclick:go }, "Mitspielen")));
      setTimeout(() => input.focus(), 50);
    }
    function hello(){ if (client) client.send(name ? { t:"hello", name } : { t:"ping" }); }
    function startConn(){
      if (client){ hello(); return; }
      client = clientT(code, pid, msg => { if (msg && msg.t === "state"){ v = msg; handle(); } }, ok => { connected = ok; if (ok) hello(); render(); });
      setInterval(hello, 3000);
    }
    function handle(){
      if (v.ended){ jset("sa-ended", code); render(); return; }
      if (v.game){ location.replace(gameUrl(v.game, code)); return; }
      render();
    }
    function render(){
      if (editing) return;
      if (jget("sa-ended") === code || (v && v.ended)){
        root.replaceChildren(shell(el("h1", { class:"ses-h" }, "Danke fürs Mitspielen!"), el("p", { class:"ses-p" }, "Die Session ist beendet. Für den nächsten Abend einfach den neuen QR-Code scannen.")));
        return;
      }
      if (!name){ askName(); return; }
      const players = v ? v.players : [];
      root.replaceChildren(shell(
        el("div", { class:"ses-k" }, v && v.stage === "register" ? "Anmeldung" : "Lobby"),
        el("h1", { class:"ses-h" }, `Hallo ${name}!`),
        el("p", { class:"ses-p" }, connected ? "Du bist dabei. Gleich geht's los, schau auf den Beamer. Dein Handy wechselt automatisch ins nächste Spiel." : "Verbinde mit dem Spieleabend …"),
        players.length ? el("ul", { class:"ses-list" }, players.map(p => el("li", { class:p.on ? "on" : "" }, el("i", { "aria-hidden":"true" }), p.name))) : null,
        el("button", { type:"button", class:"ses-link", onclick:askName }, "Namen ändern")));
    }
    if (jget("sa-ended") === code){ render(); return; }
    if (!name) askName(); else { startConn(); render(); }
  }

  // In jedem Spiel-Controller (game.html?join=X&s=CODE): dem Laptop folgen
  let following = false;
  function followPhone(){
    const code = cleanCode(P.get("s"));
    if (!code || following) return;
    following = true;
    const pid = phonePid();
    const client = clientT(code, pid, msg => {
      if (!msg || msg.t !== "state") return;
      if (msg.ended){ jset("sa-ended", code); location.replace(lobbyUrl(code)); return; }
      if (msg.game){ if (!onPage(msg.game)) location.replace(gameUrl(msg.game, code)); return; }
      location.replace(lobbyUrl(code));
    }, ok => { if (ok) hello(); });
    const hello = () => { const n = jget("sa-name"); client.send(n ? { t:"hello", name:n } : { t:"ping" }); };
    setInterval(hello, 3000);
  }

  /* ---------- Stil (eigenständig, damit er in jedem Spiel-Look funktioniert) ---------- */
  let cssDone = false;
  function css(){
    if (cssDone) return; cssDone = true;
    document.head.append(el("style", { id:"session-css" }, `
.ses-corner{position:fixed;top:10px;right:10px;z-index:9000;display:flex;gap:6px;align-items:center;padding:5px;border-radius:999px;
  background:rgba(18,6,20,.82);border:1px solid rgba(255,122,217,.45);box-shadow:0 4px 18px rgba(0,0,0,.35);
  font:600 13px/1 "DM Sans",system-ui,sans-serif;color:#ffe9f7;-webkit-backdrop-filter:blur(6px);backdrop-filter:blur(6px)}
.ses-count{display:flex;align-items:center;gap:7px;padding:0 8px 0 9px;white-space:nowrap}
#ses-corner.ses-mini{top:6px;right:auto;left:50%;transform:translateX(-50%);padding:3px;opacity:.72;transition:opacity .15s}
#ses-corner.ses-mini:hover,#ses-corner.ses-mini.open,#ses-corner.ses-mini:focus-within{opacity:1}
#ses-corner button.ses-count{all:unset;box-sizing:border-box;cursor:pointer;display:flex;align-items:center;gap:7px;padding:5px 10px;border-radius:999px;font:600 12px/1 "DM Sans",system-ui,sans-serif;color:#ffe9f7;white-space:nowrap}
#ses-corner button.ses-count:focus-visible{outline:2px solid #ffd84a}
.ses-car{font-size:10px;color:#d0a3c4}
.ses-lamp{display:inline-block;width:9px;height:9px;border-radius:50%;background:#7a6170;flex:none}
.ses-lamp.on{background:#5cf2a6;box-shadow:0 0 8px #5cf2a6}.ses-lamp.bad{background:#ff4f6d}
#ses-corner .ses-b,#ses-ov .ses-b{all:unset;box-sizing:border-box;cursor:pointer;padding:7px 12px;border-radius:999px;background:#ff4fa8;color:#1a0b17;font:700 13px/1 "DM Sans",system-ui,sans-serif;white-space:nowrap;text-decoration:none}
#ses-corner .ses-b:hover,#ses-ov .ses-b:hover{filter:brightness(1.1);transform:none}#ses-corner .ses-b:focus-visible,#ses-ov .ses-b:focus-visible{outline:2px solid #ffd84a;outline-offset:2px}
#ses-corner a.ses-b{background:rgba(255,233,247,.14);color:#ffe9f7}
#ses-corner .ses-b.ses-end{background:transparent;color:#d0a3c4;box-shadow:inset 0 0 0 1px rgba(208,163,196,.5)}
#ses-corner .ses-b.ses-end:hover{color:#ffe9f7;box-shadow:inset 0 0 0 1px #ff4f6d}
.ses-ov{position:fixed;inset:0;z-index:9500;display:grid;place-items:center;padding:24px;background:rgba(10,3,10,.82)}
.ses-card{background:#220d1d;border:2px solid #ff7ad9;border-radius:10px;padding:28px 32px;max-width:min(980px,100%);max-height:100%;overflow:auto;color:#ffe9f7;font-family:"DM Sans",system-ui,sans-serif;box-shadow:0 0 40px rgba(255,122,217,.3)}
.ses-k{font:700 13px/1.2 "DM Sans",system-ui,sans-serif;letter-spacing:.14em;text-transform:uppercase;color:#ffd84a;margin-bottom:14px}
.ses-cols{display:flex;gap:32px;align-items:flex-start;flex-wrap:wrap}
.ses-qr{width:min(340px,42vh);aspect-ratio:1;background:#fff;padding:16px;border-radius:6px;flex:none}
.ses-qr svg{width:100%;height:100%;display:block}
.ses-side{flex:1;min-width:240px;display:flex;flex-direction:column;gap:10px}
.ses-big{font-size:26px;font-weight:700;line-height:1.2;margin:0}.ses-small{color:#d0a3c4;font-size:16px;margin:0}
.ses-code{font-size:18px;color:#d0a3c4}.ses-code b{font:400 26px/1 "Press Start 2P",monospace;color:#ffd84a;letter-spacing:.12em;margin-left:6px}
.ses-url{font-size:13px;color:#d0a3c4;word-break:break-all}
.ses-list{list-style:none;margin:8px 0 0;padding:0;display:flex;flex-wrap:wrap;gap:8px}
.ses-list li{display:flex;align-items:center;gap:7px;padding:7px 12px;border-radius:999px;background:rgba(255,233,247,.08);font-size:16px;font-weight:600;color:#d0a3c4}
.ses-list li.on{color:#ffe9f7;background:rgba(92,242,166,.12)}
.ses-list li i{width:8px;height:8px;border-radius:50%;background:#7a6170}.ses-list li.on i{background:#5cf2a6}
.ses-list li.none{font-weight:400;font-style:italic}
#ses-ov .ses-done{margin-top:22px;padding:11px 22px;font-size:16px}
html.ses-phone-on .arcade-terrain{opacity:.5}
.ses-phone{min-height:100vh;min-height:100dvh;display:flex;flex-direction:column;padding:16px 20px 28px;color:#ffe9f7;font-family:"DM Sans",system-ui,sans-serif}
.ses-top{display:flex;justify-content:space-between;align-items:center;gap:10px;font-size:14px;color:#d0a3c4}
.ses-brand{font:400 12px/1 "Press Start 2P",monospace;color:#ff7ad9}
.ses-net{display:flex;align-items:center;gap:7px}
.ses-body{flex:1;display:flex;flex-direction:column;justify-content:center;gap:14px;max-width:460px;width:100%;margin:0 auto}
.ses-h{font:700 clamp(30px,9vw,44px)/1.05 "Pixelify Sans","Press Start 2P",monospace;margin:0;color:#ffe9f7;text-shadow:3px 3px 0 #8e2f72}
.ses-p{font-size:17px;line-height:1.45;color:#d0a3c4;margin:0}
.ses-lbl{font-size:14px;font-weight:700;color:#ffd84a;margin-top:8px}
#ses-ph #ses-nm{font:600 20px "DM Sans",system-ui,sans-serif;padding:14px 16px;border-radius:8px;border:2px solid #ff7ad9;background:#1a0b17;color:#ffe9f7;width:100%;box-sizing:border-box}
#ses-ph .ses-go{all:unset;box-sizing:border-box;text-align:center;cursor:pointer;padding:16px;border-radius:8px;background:#ff4fa8;color:#1a0b17;font:700 19px "DM Sans",system-ui,sans-serif}
#ses-ph .ses-link{all:unset;cursor:pointer;color:#d0a3c4;text-decoration:underline;font-size:15px;align-self:flex-start;margin-top:10px}
`));
  }

  window.Session = { get, start, end, connect, setStage, clearGame, isHostGame, resume, attachHost, corner, addPlayers,
                     joinUrl, qrSvg, online:pid => online(pid), status:() => status,
                     phoneApp, phoneName, followPhone, LOCAL };
})();
