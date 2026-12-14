/* Spieleabend-Relay: leitet Nachrichten zwischen Laptop (Host) und Handys weiter.
 *
 * Ein Raum pro Spiel und Code (z. B. "blitzrechner-xmas-HLCX"), jeder Raum ist ein Durable Object,
 * damit Host und Handys garantiert auf derselben Instanz landen.
 *
 *   wss://<worker>/r/<raum>?role=host&key=<geheim>   Laptop
 *   wss://<worker>/r/<raum>?role=client              Handy
 *
 * Server → Host:    {t:"ready"} | {t:"taken"} | {c:<cid>, d:<Nachricht>}
 * Host → Server:    {c:<cid>, d:<Nachricht>}
 * Server → Handy:   {t:"host", up:true|false} | {d:<Nachricht>}
 * Handy → Server:   {d:<Nachricht>}
 * "ping" → "pong" beantwortet Cloudflare selbst (Herzschlag, weckt den Raum nicht).
 *
 * Der Server speichert nichts dauerhaft und schaut nicht in die Nachrichten.
 */

const ROOM_RE = /^[a-z0-9-]{3,60}$/i;
const MAX_MSG = 64 * 1024;

export default {
  async fetch(req, env) {
    const url = new URL(req.url);
    if (url.pathname === "/" || url.pathname === "/health") {
      return new Response("Spieleabend-Relay läuft.", { headers: { "content-type": "text/plain; charset=utf-8", "access-control-allow-origin": "*" } });
    }
    const m = url.pathname.match(/^\/r\/([^/]+)$/);
    if (!m || !ROOM_RE.test(m[1])) return new Response("Nicht gefunden", { status: 404 });
    if (req.headers.get("Upgrade") !== "websocket") return new Response("WebSocket erwartet", { status: 426 });
    const stub = env.ROOMS.get(env.ROOMS.idFromName(m[1].toLowerCase()));
    return stub.fetch(req);
  },
};

export class Room {
  constructor(ctx) {
    this.ctx = ctx;
    this.ctx.setWebSocketAutoResponse(new WebSocketRequestResponsePair("ping", "pong"));
  }

  // abgelöste Host-Verbindungen tragen noch das Etikett "host", bis sie ganz zu sind
  hosts() { return this.ctx.getWebSockets("host").filter(w => (w.deserializeAttachment() || {}).role === "host"); }
  clients() { return this.ctx.getWebSockets("client"); }

  async fetch(req) {
    const url = new URL(req.url);
    const role = url.searchParams.get("role") === "host" ? "host" : "client";
    const pair = new WebSocketPair();
    const [peer, ws] = Object.values(pair);

    if (role === "host") {
      const key = (url.searchParams.get("key") || "").slice(0, 64);
      const old = this.hosts();
      // Gleicher Laptop (gleicher Schlüssel, z. B. nach Neuladen): alte Verbindung ablösen.
      // Fremder Laptop mit demselben Code: abweisen, damit niemand ein laufendes Spiel übernimmt.
      if (old.some(o => (o.deserializeAttachment() || {}).key !== key)) {
        this.ctx.acceptWebSocket(ws, ["rejected"]);
        ws.send(JSON.stringify({ t: "taken" }));
        ws.close(4009, "taken");
        return new Response(null, { status: 101, webSocket: peer });
      }
      for (const o of old) { try { o.serializeAttachment({ role: "old" }); o.close(4000, "replaced"); } catch (e) {} }
      this.ctx.acceptWebSocket(ws, ["host"]);
      ws.serializeAttachment({ role: "host", key });
      ws.send(JSON.stringify({ t: "ready" }));
      this.tellClients(true);
    } else {
      const cid = crypto.randomUUID().slice(0, 8);
      this.ctx.acceptWebSocket(ws, ["client", "c-" + cid]);
      ws.serializeAttachment({ role: "client", cid });
      ws.send(JSON.stringify({ t: "host", up: this.hosts().length > 0 }));
    }
    return new Response(null, { status: 101, webSocket: peer });
  }

  tellClients(up) {
    const msg = JSON.stringify({ t: "host", up });
    for (const c of this.clients()) { try { c.send(msg); } catch (e) {} }
  }

  async webSocketMessage(ws, raw) {
    if (typeof raw !== "string" || raw.length > MAX_MSG) return;
    const me = ws.deserializeAttachment() || {};
    let m;
    try { m = JSON.parse(raw); } catch (e) { return; }
    if (!m || typeof m !== "object") return;

    if (me.role === "host") {
      if (typeof m.c !== "string") return;
      const out = JSON.stringify({ d: m.d });
      for (const c of this.ctx.getWebSockets("c-" + m.c)) { try { c.send(out); } catch (e) {} }
    } else if (me.role === "client") {
      const out = JSON.stringify({ c: me.cid, d: m.d });
      for (const h of this.hosts()) { try { h.send(out); } catch (e) {} }
    }
  }

  async webSocketClose(ws) { this.gone(ws); }
  async webSocketError(ws) { this.gone(ws); }

  gone(ws) {
    const me = ws.deserializeAttachment() || {};
    try { ws.close(1000, "bye"); } catch (e) {}
    if (me.role === "host" && !this.hosts().some(h => h !== ws)) this.tellClients(false);
  }
}
