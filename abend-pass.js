/* =====================================================================
   Abend-Pass (abend-pass.js) – spielübergreifende Wertung für den ganzen Spieleabend.
   Jedes Spiel meldet am Ende (nur der Host, einmal pro beendetem Spiel):
     AbendPass.report({game, title, ranking:[{name, rank, points}], duel, key?, demo?, light?, overlay?})
   Daraus entstehen Abend-Punkte, Level, Abzeichen und der Abend-Champion auf der Startseite.
   Speicher: localStorage "sa-abend" (echt) und "sa-abend-demo" (Demo / Tab-Testmodus).
   Keine Abhängigkeiten. Nutzt PartyFX (Töne), wenn vorhanden. Namen nur per textContent.
   Doku: docs/abend-pass.md
   ===================================================================== */
(function(){
  "use strict";
  const KEY = "sa-abend", KEY_DEMO = "sa-abend-demo";
  const AUTO_WINDOW = 30 * 60 * 1000;     // ohne key: gleiches Ergebnis im selben Spiel binnen 30 min = Doppelmeldung
  const MAX_GAMES = 400;

  /* ---------- Spiele (Anzeige-Namen und Symbole für die Startseite) ---------- */
  const GAMES = {
    tmb:{t:"Trust Me Baby!", i:"🃏"}, schiffe:{t:"Schiffe versenken", i:"⚓"}, farbenrausch:{t:"Farbenrausch", i:"🎨"},
    besserwisser:{t:"Besserwisser", i:"🎓"}, plaetzchenjagd:{t:"Plätzchenjagd", i:"🍪"}, blitzrechner:{t:"Blitzrechner", i:"🧮"},
    pixelpuck:{t:"Pixelpuck", i:"🏓"}, hinweisraten:{t:"Hinweis-Ratespiel", i:"🔎"}, arena:{t:"Arena", i:"🏟️"}, minigames:{t:"Mini-Games", i:"🕹️"},
  };

  /* ---------- Level: Erfahrungspunkte (XP) = Abend-Punkte + 5 je Spiel + 10 je Abzeichen ---------- */
  const LEVELS = [
    [0, "Couchkartoffel"], [15, "Plätzchenkrümel"], [40, "Partylöwe"], [75, "Glühwein-Gladiator"], [120, "Spielfuchs"],
    [175, "Rentier-Rakete"], [240, "Lametta-Legende"], [320, "Weihnachts-Titan"], [410, "Abend-Gottheit"],
  ];
  function levelOf(xp){
    let L = 1;
    LEVELS.forEach(([min], i) => { if (xp >= min) L = i + 1; });
    const next = LEVELS[L] ? LEVELS[L][0] : null;
    return {level:L, title:LEVELS[L-1][1], label:`Level ${L} · ${LEVELS[L-1][1]}`, xp, next};
  }

  /* ---------- Abzeichen: werden aus dem Verlauf berechnet ----------
     h = Verlauf einer Person (zeitlich sortiert): [{game, rank, n, duel, light, last, win, first}] */
  const wins = h => h.filter(e => e.win);
  const full = h => h.filter(e => !e.light);
  const BADGES = [
    {id:"eisbrecher", icon:"🧊", name:"Eisbrecher", desc:"Das erste Spiel des Abends gewonnen", test:h => h.some(e => e.first && e.win)},
    {id:"allrounder", icon:"🎪", name:"Allrounder", desc:"5 verschiedene Spiele gespielt", test:h => new Set(h.map(e => e.game)).size >= 5},
    {id:"tausendsassa", icon:"🎩", name:"Tausendsassa", desc:"3 verschiedene Spiele gewonnen", test:h => new Set(wins(h).map(e => e.game)).size >= 3},
    {id:"seriensieger", icon:"🔥", name:"Seriensieger", desc:"3 Spiele hintereinander gewonnen", test:h => { let s = 0; for (const e of full(h)){ s = e.win ? s + 1 : 0; if (s >= 3) return true; } return false; }},
    {id:"duellant", icon:"⚔️", name:"Duellant", desc:"3 Duelle gewonnen", test:h => h.filter(e => e.duel && e.win).length >= 3},
    {id:"comeback", icon:"🦅", name:"Comeback-Kid", desc:"Gewonnen direkt nach einem letzten Platz (Runde ab 3 Personen)", test:h => { const f = full(h); return f.some((e, i) => i > 0 && e.win && f[i-1].last); }},
    {id:"stammgast", icon:"🛋️", name:"Stammgast", desc:"10 Spiele an diesem Abend", test:h => full(h).length >= 10},
    {id:"silber", icon:"🥈", name:"Ewige Silbermedaille", desc:"3-mal Platz 2", test:h => full(h).filter(e => e.rank === 2 && e.n >= 2).length >= 3},
    {id:"laterne", icon:"🏮", name:"Rote Laterne", desc:"3-mal Letzte(r) in einer Runde ab 3 Personen – Dabeisein ist alles", test:h => full(h).filter(e => e.last).length >= 3},
    {id:"krone", icon:"👑", name:"Besserwisser-Krone", desc:"Besserwisser gewonnen", test:h => wins(h).some(e => e.game === "besserwisser")},
    {id:"arena", icon:"🏟️", name:"Arena-Champion", desc:"Die Arena gewonnen", test:h => wins(h).some(e => e.game === "arena")},
    {id:"rechnen", icon:"🧮", name:"Taschenrechner auf Beinen", desc:"Blitzrechner gewonnen", test:h => wins(h).some(e => e.game === "blitzrechner")},
    {id:"admiral", icon:"⚓", name:"Admiral", desc:"Schiffe versenken gewonnen", test:h => wins(h).some(e => e.game === "schiffe")},
  ];

  /* ---------- Punkte ----------
     Gruppe: Platz 1 = 10 (+1 je Person über 3, höchstens 14), Platz 2 = 6, Platz 3 = 4, sonst 2.
     Duell (2 Personen oder duel:true): Sieg 8, Niederlage 3 (Gleichstand auf Platz 1: beide 8).
     light (z. B. ein einzelnes Pixelpuck-Match): Sieg 3, Niederlage 1. Allein gespielt: 2. */
  function pointsFor(rank, n, duel, light){
    if (light) return rank === 1 ? 3 : 1;
    if (n <= 1) return 2;
    if (duel || n === 2) return rank === 1 ? 8 : 3;
    if (rank === 1) return Math.min(14, 10 + Math.max(0, n - 3));
    return rank === 2 ? 6 : rank === 3 ? 4 : 2;
  }

  /* ---------- Speicher ---------- */
  const normName = s => String(s == null ? "" : s).trim().replace(/\s+/g, " ").toLocaleLowerCase("de-DE");
  function urlFlag(){
    try { const p = new URLSearchParams(location.search); return p.has("demo") || p.has("local"); } catch(e){ return false; }
  }
  function globalDemo(){ try { return typeof DEMO !== "undefined" && !!DEMO; } catch(e){ return false; } }   // jedes Spiel hat „let DEMO“
  // Demo: ausdrücklich demo:true, Tab-Testmodus (?local=1), ?demo=… oder die globale DEMO-Variable des Spiels
  function isDemo(o){ o = o || {}; if (o.demo === true || urlFlag()) return true; if (o.demo === false) return false; return globalDemo(); }
  const storageKey = demo => demo ? KEY_DEMO : KEY;
  function empty(){ return {v:1, started:Date.now(), games:[]}; }
  function load(demo){
    try { const d = JSON.parse(localStorage.getItem(storageKey(demo))); if (d && Array.isArray(d.games)) return d; } catch(e){}
    return empty();
  }
  function store(demo, d){ try { localStorage.setItem(storageKey(demo), JSON.stringify(d)); } catch(e){} }

  /* ---------- Auswertung aus dem Verlauf ---------- */
  function compute(d){
    const P = {};
    d.games.forEach((g, gi) => {
      const n = g.ranking.length, maxRank = Math.max(...g.ranking.map(r => r.rank));
      g.ranking.forEach(r => {
        const p = P[r.key] || (P[r.key] = {key:r.key, name:r.name, points:0, games:0, matches:0, wins:0, duelWins:0, best:{}, hist:[]});
        p.name = r.name;   // zuletzt benutzte Schreibweise
        p.points += r.pts;
        if (g.light) p.matches++; else p.games++;
        const win = r.rank === 1 && n >= 2;
        if (win && !g.light) p.wins++;
        if (win && g.duel) p.duelWins++;
        if (!p.best[g.game] || r.rank < p.best[g.game]) p.best[g.game] = r.rank;
        p.hist.push({game:g.game, rank:r.rank, n, duel:!!g.duel, light:!!g.light, win, last:n >= 3 && r.rank === maxRank && r.rank > 1, first:gi === firstFull(d)});
      });
    });
    const list = Object.values(P).map(p => {
      p.badges = BADGES.filter(b => b.test(p.hist)).map(b => b.id);
      p.xp = p.points + 5 * p.games + 2 * p.matches + 10 * p.badges.length;
      Object.assign(p, levelOf(p.xp));
      return p;
    });
    list.sort((a, b) => b.points - a.points || b.wins - a.wins || b.xp - a.xp || a.name.localeCompare(b.name, "de"));
    list.forEach((p, i) => { const prev = list[i-1]; p.place = prev && prev.points === p.points && prev.wins === p.wins ? prev.place : i + 1; });
    return list;
  }
  function firstFull(d){ return d.games.findIndex(g => !g.light && g.ranking.length >= 2); }

  /* ---------- Melden ---------- */
  const cache = {};   // key -> Ergebnis (gleiche Seite, Doppelmeldung bekommt dasselbe Ergebnis zurück)
  function cleanRanking(ranking){
    const seen = new Map();
    (Array.isArray(ranking) ? ranking : []).forEach(r => {
      if (!r) return;
      const name = String(r.name == null ? "" : r.name).trim().replace(/\s+/g, " ").slice(0, 40), key = normName(name);
      if (!key) return;
      const e = {name, key, rank:Number(r.rank) > 0 ? Math.floor(Number(r.rank)) : 0, points:Number(r.points) || 0};
      const old = seen.get(key);
      if (!old || (e.rank && e.rank < old.rank)) seen.set(key, e);
    });
    const list = [...seen.values()];
    if (list.some(r => !r.rank)){   // fehlende Plätze aus den Punkten ableiten
      list.sort((a, b) => b.points - a.points);
      list.forEach(r => { r.rank = 1 + list.filter(o => o.points > r.points).length; });
    }
    return list.sort((a, b) => a.rank - b.rank);
  }
  function report(o){
    o = o || {};
    const game = String(o.game || "").trim();
    const ranking = cleanRanking(o.ranking);
    if (!game || !ranking.length) return null;
    const demo = isDemo(o), d = load(demo), now = Date.now();
    const sig = game + "|" + ranking.map(r => `${r.key}:${r.rank}:${r.points}`).join(",");
    const key = o.key != null ? "k:" + game + "|" + o.key : "auto:" + sig;
    if (cache[(demo ? "d|" : "r|") + key]) return Object.assign({}, cache[(demo ? "d|" : "r|") + key], {duplicate:true});
    const dup = d.games.find(g => g.key === key && (o.key != null || now - g.at < AUTO_WINDOW));
    if (dup) return {duplicate:true, game, demo, key, deltas:[], lines:[]};

    const before = compute(d), bmap = Object.fromEntries(before.map(p => [p.key, p]));
    const n = ranking.length, duel = o.duel === true || (o.duel !== false && n === 2 && !o.light);
    ranking.forEach(r => { r.pts = pointsFor(r.rank, n, duel, !!o.light); });
    d.games.push({key, game, title:String(o.title || (GAMES[game] && GAMES[game].t) || game), at:now, duel, light:!!o.light,
                  ranking:ranking.map(r => ({name:r.name, key:r.key, rank:r.rank, points:r.points, pts:r.pts}))});
    if (d.games.length > MAX_GAMES) d.games.splice(0, d.games.length - MAX_GAMES);
    store(demo, d);
    const after = compute(d), amap = Object.fromEntries(after.map(p => [p.key, p]));
    const deltas = ranking.map(r => {
      const a = amap[r.key], b = bmap[r.key];
      const nb = a.badges.filter(id => !(b && b.badges.includes(id))).map(id => badge(id));
      return {name:a.name, rank:r.rank, points:r.pts, total:a.points, place:a.place, placeBefore:b ? b.place : null,
              level:a.level, title:a.title, levelUp:!!(b && a.level > b.level), newBadges:nb};
    });
    const res = {ok:true, game, title:d.games[d.games.length-1].title, demo, key, duel, deltas, leader:after[0] ? after[0].name : null};
    res.lines = linesFor(res);
    cache[(demo ? "d|" : "r|") + key] = res;
    last = res;
    try { window.dispatchEvent(new CustomEvent("abendpass", {detail:res})); } catch(e){}
    // overlay.when(): optional, wird beim Anzeigen geprüft (z. B. „Endbildschirm noch zu sehen?“)
    if (o.overlay) setTimeout(() => { if (typeof o.overlay.when === "function" && !o.overlay.when()) return; overlay(o.overlay.within || null, res, o.overlay); }, (o.overlay && o.overlay.delay) || 0);
    return res;
  }
  const badge = id => { const b = BADGES.find(x => x.id === id); return b ? {id:b.id, icon:b.icon, name:b.name, desc:b.desc} : {id, icon:"⭐", name:id, desc:""}; };

  // Text für die Karte am Beamer: Sieger, wer den Abend anführt, neue Abzeichen, Level-Aufstiege
  function linesFor(res){
    const out = [], ds = res.deltas, top = ds.filter(x => x.rank === 1);
    if (top.length) out.push({k:"pts", text:`+${top[0].points} Abend-Punkte · ${top.map(x => x.name).join(" & ")}`});
    const lead = ds.find(x => x.place === 1);
    if (lead) out.push({k:"lead", text:`${lead.name} ${lead.placeBefore === 1 ? "bleibt" : "jetzt"} Platz 1 im Abend`});
    else if (res.leader) out.push({k:"lead", text:`Platz 1 im Abend: ${res.leader}`});
    ds.forEach(x => x.newBadges.forEach(b => out.push({k:"badge", icon:b.icon, text:`Neues Abzeichen: ${b.name} · ${x.name}`})));
    ds.filter(x => x.levelUp).forEach(x => out.push({k:"level", text:`${x.name} steigt auf: Level ${x.level} · ${x.title}`}));
    return out;
  }

  /* ---------- Karte am Beamer (unten links, schmal und höchstens 3 Zeilen, damit sie keine Knöpfe der Endbildschirme verdeckt, verschwindet nach ~8 s, klickt nicht im Weg) ---------- */
  let last = null;
  function css(){
    if (document.getElementById("abend-pass-css")) return;
    const s = document.createElement("style"); s.id = "abend-pass-css";
    s.textContent = `
.ap-card{position:fixed;left:18px;bottom:18px;z-index:9000;max-width:min(340px,calc(100vw - 36px));pointer-events:none;
  background:rgba(14,8,22,.94);color:#fff6e6;border:2px solid #ffd84a;border-radius:12px;padding:10px 14px 11px;
  box-shadow:0 10px 30px rgba(0,0,0,.45),0 0 0 4px rgba(255,216,74,.12);font:500 14px/1.3 "DM Sans",system-ui,sans-serif;text-align:left}
.ap-card.in{position:absolute}
.ap-k{font:700 11px/1 "DM Sans",system-ui,sans-serif;letter-spacing:.16em;text-transform:uppercase;color:#ffd84a;margin-bottom:7px;display:flex;gap:6px;align-items:center}
.ap-l{display:flex;gap:8px;align-items:baseline;overflow-wrap:anywhere}
.ap-l+.ap-l{margin-top:3px}
.ap-l.pts{font-weight:700;font-size:16px;color:#ffd84a}
.ap-l.badge{color:#ffc2ec}.ap-l.level{color:#5cf2c8}
.ap-l .ap-i{flex:none}
@media (prefers-reduced-motion:no-preference){.ap-card{animation:ap-in .45s cubic-bezier(.2,1.3,.4,1) both}.ap-card.out{animation:ap-out .5s ease-in both}}
@keyframes ap-in{from{opacity:0;transform:translateY(24px) scale(.96)}}
@keyframes ap-out{to{opacity:0;transform:translateY(16px)}}`;
    document.head.append(s);
  }
  function el(tag, cls, text){ const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = String(text); return e; }
  function overlay(within, res, opt){
    res = res || last; opt = opt || {};
    if (!res || !res.lines || !res.lines.length || !document.body) return null;
    css();
    document.querySelectorAll(".ap-card").forEach(e => e.remove());
    const card = el("div", "ap-card" + (within ? " in" : ""));
    card.setAttribute("role", "status"); card.dataset.game = res.game;
    card.append(el("div", "ap-k", "★ Abend-Pass" + (res.demo ? " · Demo" : "")));
    res.lines.slice(0, 3).forEach(l => {
      const row = el("div", "ap-l " + l.k);
      if (l.icon) row.append(el("span", "ap-i", l.icon));
      row.append(el("span", "", l.text));
      card.append(row);
    });
    if (res.lines.length > 3) card.append(el("div", "ap-l", `… und ${res.lines.length - 3} weitere (Startseite)`));
    (within || document.body).append(card);
    if (res.deltas.some(x => x.newBadges.length) && window.PartyFX && !res.demo) try { PartyFX.play("level"); } catch(e){}
    const ms = opt.ms || 8000;
    setTimeout(() => card.classList.add("out"), ms - 500);
    setTimeout(() => card.remove(), ms);
    return card;
  }

  /* ---------- Lesen / Zurücksetzen (Startseite) ---------- */
  function table(o){ return compute(load(isDemo(o))); }
  function data(o){ return load(isDemo(o)); }
  function reset(o){ try { localStorage.removeItem(storageKey(isDemo(o))); } catch(e){} }

  window.AbendPass = {
    report, overlay, table, data, reset, clear:reset, levelOf, pointsFor, normName, isDemo, storageKey,
    badge, BADGES:BADGES.map(b => badge(b.id)), LEVELS:LEVELS.map(([xp, title], i) => ({level:i+1, xp, title})), GAMES,
    get last(){ return last; },
  };
})();
