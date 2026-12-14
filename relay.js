/* Verbindung Laptop ↔ Handys über den eigenen Relay-Server (Ordner relay/, Cloudflare Worker).
 * Ersetzt PeerJS. Alle Spiele nutzen dieselbe Schnittstelle:
 *
 *   RelayNet.host(raum, onMsg(from, msg, reply), onStatus("ready"|"reconnecting"|"taken"|"error:…"))  → {close()}
 *   RelayNet.client(raum, pid, onMsg(msg), onStatus(true|false))                                       → {send(msg)}
 *
 * raum = PeerJS-Präfix des Spiels + Code, z. B. "blitzrechner-xmas-HLCX".
 */
(function(){
  // Nach dem Deploy hier die Adresse des Workers eintragen (siehe docs/relay.md)
  const RELAY_URL = "wss://spieleabend-relay.spieleabend-relay.workers.dev";

  const base = () => String(window.RELAY_URL || RELAY_URL).replace(/\/+$/, "");
  const configured = () => !/DEIN-NAME/.test(base());
  const HEARTBEAT = 5000, STALE = 13000;

  function socket(room, query, handlers){
    const ws = new WebSocket(base() + "/r/" + encodeURIComponent(room) + "?" + query);
    let lastRx = Date.now();
    const beat = setInterval(() => {
      if (ws.readyState !== 1) return;
      if (Date.now() - lastRx > STALE){ try{ ws.close(); }catch(e){} return; }   // Leitung tot (z. B. WLAN ↔ Mobilfunk)
      try{ ws.send("ping"); }catch(e){}
    }, HEARTBEAT);
    ws.onopen = () => { lastRx = Date.now(); handlers.open && handlers.open(); };
    ws.onmessage = e => {
      lastRx = Date.now();
      if (e.data === "pong") return;
      let m; try{ m = JSON.parse(e.data); }catch(err){ return; }
      handlers.msg(m);
    };
    ws.onclose = () => { clearInterval(beat); handlers.close(); };
    ws.onerror = () => {};
    return {
      ws,
      fresh: () => ws.readyState === 1 && Date.now() - lastRx < STALE,
      send: obj => { if (ws.readyState === 1){ try{ ws.send(JSON.stringify(obj)); }catch(e){} } },
      close: () => { clearInterval(beat); try{ ws.close(); }catch(e){} }
    };
  }

  function hostKey(room){
    const k = "relay-key-" + room;
    try{
      let v = sessionStorage.getItem(k);
      if (!v){ v = Math.random().toString(36).slice(2) + Date.now().toString(36); sessionStorage.setItem(k, v); }
      return v;
    }catch(e){ return "k" + Math.random().toString(36).slice(2); }
  }

  function host(room, onMsg, onStatus){
    if (!configured()){ console.warn("relay.js: RELAY_URL ist noch nicht eingetragen (docs/relay.md)"); setTimeout(() => onStatus("error:norelay"), 0); return { close(){} }; }
    const key = hostKey(room);
    let s = null, dead = false, wasReady = false, retry = null, tries = 0;
    function connect(){
      clearTimeout(retry);
      if (dead) return;
      const me = socket(room, "role=host&key=" + encodeURIComponent(key), {
        msg: m => {
          if (s !== me) return;
          if (m.t === "ready"){ wasReady = true; tries = 0; onStatus("ready"); return; }
          if (m.t === "taken"){ dead = true; onStatus("taken"); return; }
          if (typeof m.c === "string" && m.d && m.d.from){
            const c = m.c;
            onMsg(m.d.from, m.d.msg, out => me.send({ c, d: out }));
          }
        },
        close: () => {
          if (s !== me || dead) return;
          tries++;
          onStatus(wasReady ? "reconnecting" : "error:unreachable");
          retry = setTimeout(connect, Math.min(1000 * tries, 5000));
        }
      });
      s = me;
    }
    connect();
    document.addEventListener("visibilitychange", () => { if (!document.hidden && !dead && s && !s.fresh()) { const o = s; s = null; o.close(); connect(); } });
    return { close(){ dead = true; clearTimeout(retry); if (s) s.close(); } };
  }

  function client(room, pid, onMsg, onStatus){
    if (!configured()){ console.warn("relay.js: RELAY_URL ist noch nicht eingetragen (docs/relay.md)"); setTimeout(() => onStatus(false), 0); return { send(){} }; }
    let s = null, retry = null, tries = 0, ok = false;
    const set = v => { if (v !== ok){ ok = v; onStatus(v); } };
    function connect(){
      clearTimeout(retry);
      const me = socket(room, "role=client", {
        msg: m => {
          if (s !== me) return;
          if (m.t === "host"){ tries = 0; if (m.up) { ok = false; set(true); } else set(false); return; }   // Host (wieder) da: neu melden
          if ("d" in m) onMsg(m.d);
        },
        close: () => {
          if (s !== me) return;
          set(false); tries++;
          retry = setTimeout(connect, Math.min(800 * tries, 4000));
        }
      });
      s = me;
    }
    connect();
    document.addEventListener("visibilitychange", () => { if (!document.hidden && s && !s.fresh()) { const o = s; s = null; o.close(); set(false); connect(); } });
    return { send: m => { if (s) s.send({ d: { from: pid, msg: m } }); } };
  }

  window.RelayNet = { host, client, configured };
})();
