/* =====================================================================
   PartyFX – gemeinsame Effekte für alle Spiele des Spieleabends.
   Keine Abhängigkeiten, läuft auf Laptop (Beamer) und Handy.

   - Töne per WebAudio (keine Audiodateien): PartyFX.play("correct") …
   - Ton aus/an für alle Spiele: localStorage „sa-sound“ ("off" = stumm)
   - Konfetti, Wackeln, große Einblendungen (achten auf prefers-reduced-motion)
   - Ergebnis-Karte fürs Handy (Sieg / Niederlage), Podest, Lebensbalken, Serien-Flamme
   Namen von Spielenden werden immer als Text eingesetzt, nie als HTML.
   Doku: docs/party-fx.md
   ===================================================================== */
(function(){
  "use strict";
  const SOUND_KEY = "sa-sound";

  /* ---------- Einstellungen ---------- */
  let muted = false;
  try { muted = localStorage.getItem(SOUND_KEY) === "off"; } catch(e){}
  const reducedMotion = () => !!(window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches);

  /* ---------- CSS einmal einfügen (neutral, folgt den Farben des Spiels über CSS-Variablen) ---------- */
  const CSS = `
.pfx-layer{position:fixed;inset:0;pointer-events:none;z-index:9998}
.pfx-layer.in{position:absolute}
.pfx-banner{position:fixed;inset:0;z-index:9999;display:grid;place-items:center;pointer-events:none;padding:16px;text-align:center}
.pfx-banner.in{position:absolute}
.pfx-banner .pfx-b-t{font-family:var(--display,inherit);font-weight:800;line-height:1;letter-spacing:.02em;font-size:var(--pfx-size,clamp(56px,10vw,170px));
  color:var(--pfx-c,var(--gold,#ffd84a));text-shadow:0 6px 0 rgba(0,0,0,.45),0 0 40px var(--pfx-glow,rgba(255,216,74,.55));-webkit-text-stroke:2px rgba(0,0,0,.35);overflow-wrap:anywhere}
.pfx-banner .pfx-b-s{font-family:var(--sans,inherit);font-weight:700;font-size:clamp(18px,2.2vw,34px);color:var(--ink,#fff);margin-top:12px;text-shadow:0 2px 8px rgba(0,0,0,.7)}
.pfx-banner.hot{--pfx-c:#ff8a3d;--pfx-glow:rgba(255,120,40,.7)}
.pfx-banner.bad{--pfx-c:var(--bad,#ff4f6d);--pfx-glow:rgba(255,60,90,.6)}
.pfx-banner.cool{--pfx-c:var(--ok,#5cf2a6);--pfx-glow:rgba(92,242,166,.55)}
.pfx-mute{min-width:44px;padding:8px 10px!important;font-size:18px!important;line-height:1;text-transform:none!important;letter-spacing:0!important}
.pfx-flame{display:inline-flex;align-items:center;gap:2px;font-weight:800;color:#ff9b3d;font-variant-numeric:tabular-nums;white-space:nowrap}
.pfx-flame.f3{color:#ffb02e;text-shadow:0 0 10px rgba(255,140,30,.7)}
.pfx-flame.f5{color:#ffd84a;text-shadow:0 0 14px rgba(255,180,30,.9)}
@media (prefers-reduced-motion:no-preference){.pfx-flame.f3 .pfx-fi{display:inline-block;animation:pfx-flick .5s ease-in-out infinite alternate}}
@keyframes pfx-flick{from{transform:scale(1) rotate(-4deg)}to{transform:scale(1.18) rotate(4deg)}}
.pfx-hp{display:flex;flex-direction:column;gap:6px;min-width:0}
.pfx-hp .pfx-hp-top{display:flex;justify-content:space-between;gap:10px;align-items:baseline;font-weight:800}
.pfx-hp .pfx-hp-name{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.pfx-hp .pfx-hp-val{font-variant-numeric:tabular-nums}
.pfx-hp .pfx-hp-track{position:relative;height:var(--pfx-hp-h,22px);border-radius:6px;background:rgba(0,0,0,.45);box-shadow:inset 0 0 0 2px var(--line,rgba(255,255,255,.3));overflow:hidden}
.pfx-hp .pfx-hp-lag,.pfx-hp .pfx-hp-fill{position:absolute;top:3px;bottom:3px;left:3px;border-radius:3px}
.pfx-hp .pfx-hp-lag{background:#fff;opacity:.75;transition:width .9s ease .45s}
.pfx-hp .pfx-hp-fill{background:var(--pfx-hp-c,var(--ok,#5cf2a6));transition:width .35s ease,background .3s}
.pfx-hp.mid .pfx-hp-fill{--pfx-hp-c:var(--gold,#ffd84a)}
.pfx-hp.low .pfx-hp-fill{--pfx-hp-c:var(--bad,#ff4f6d)}
.pfx-hp.flip .pfx-hp-top{flex-direction:row-reverse}
.pfx-hp.flip .pfx-hp-lag,.pfx-hp.flip .pfx-hp-fill{left:auto;right:3px}
.pfx-result{position:relative;overflow:hidden;border-radius:20px;padding:26px 16px 22px;text-align:center;display:flex;flex-direction:column;align-items:center;gap:8px}
.pfx-result.win{background:radial-gradient(circle at 50% 0%,#fff3b0 0%,#ffd84a 38%,#c98a10 100%);color:#2a1700;box-shadow:0 0 0 3px #fff3b8,0 0 40px rgba(255,216,74,.55)}
.pfx-result.lose{background:linear-gradient(180deg,#3a3440 0%,#24202a 100%);color:#e9e4ee;box-shadow:inset 0 0 0 2px #7a3442}
.pfx-result .pfx-r-k{font-family:var(--sans,inherit);font-weight:800;letter-spacing:.06em;font-size:15px;opacity:.85}
.pfx-result .pfx-r-t{font-family:var(--display,inherit);font-weight:800;font-size:clamp(44px,14vw,76px);line-height:1;overflow-wrap:anywhere}
.pfx-result.lose .pfx-r-t{color:#ff8a9a}
.pfx-result .pfx-r-p{font-family:var(--display,inherit);font-size:24px;font-weight:700}
.pfx-result .pfx-r-l{font-family:var(--sans,inherit);font-size:17px;font-weight:700;line-height:1.35;max-width:30ch}
.pfx-result .pfx-r-d{font-family:var(--sans,inherit);font-size:14px;opacity:.85;line-height:1.35}
@media (prefers-reduced-motion:no-preference){
  .pfx-result.win .pfx-r-t{animation:pfx-pop .6s cubic-bezier(.2,1.6,.4,1) both}
  .pfx-result.lose .pfx-r-t{animation:pfx-sink .9s ease both}
}
@keyframes pfx-pop{0%{transform:scale(.2);opacity:0}100%{transform:none;opacity:1}}
@keyframes pfx-sink{0%{transform:translateY(-20px);opacity:0}60%{transform:translateY(4px);opacity:1}100%{transform:none}}
.pfx-podium{position:relative;display:flex;justify-content:center;align-items:flex-end;gap:10px;min-height:var(--pfx-pod-h,400px);width:100%;max-width:900px;margin:0 auto 18px}
.pfx-podium .pfx-col{display:flex;flex-direction:column;align-items:center;width:clamp(130px,20vw,240px);min-width:0}
.pfx-podium .pfx-nm{font-family:var(--display,inherit);font-weight:800;font-size:clamp(22px,2.4vw,40px);line-height:1.05;color:var(--ink,#fff);text-align:center;padding:6px 12px;border-radius:8px;background:rgba(0,0,0,.55);max-width:100%;overflow-wrap:anywhere}
.pfx-podium .pfx-crown{font-size:clamp(40px,4vw,64px);line-height:1;height:1.1em}
.pfx-podium .pfx-av{width:clamp(58px,6vw,86px);height:clamp(58px,6vw,86px);border-radius:50%;display:grid;place-items:center;margin:8px 0;font-family:var(--display,inherit);font-weight:800;font-size:clamp(28px,3vw,44px);color:#1b1407;background:var(--pfx-m);box-shadow:0 0 0 4px rgba(0,0,0,.35),0 0 24px var(--pfx-mg,transparent)}
.pfx-podium .pfx-step{width:100%;height:var(--h);border-radius:8px 8px 0 0;display:flex;flex-direction:column;align-items:center;padding-top:12px;gap:4px;
  background:linear-gradient(180deg,var(--pfx-m) 0%,var(--pfx-m) 12%,rgba(0,0,0,.55) 100%),var(--pfx-m);color:#1b1407;box-shadow:inset 0 0 0 3px rgba(255,255,255,.35);transform-origin:bottom}
.pfx-podium .pfx-pl{font-family:var(--display,inherit);font-weight:800;font-size:clamp(40px,4vw,64px);line-height:.95}
.pfx-podium .pfx-pt{font-family:var(--sans,inherit);font-weight:800;font-size:clamp(15px,1.4vw,22px);color:#fff;text-shadow:0 2px 4px rgba(0,0,0,.6)}
.pfx-podium .r1{--pfx-m:var(--gold,#ffd84a);--pfx-mg:rgba(255,216,74,.6)}
.pfx-podium .r2{--pfx-m:#cfd8e3}
.pfx-podium .r3{--pfx-m:#d9904f}
@media (prefers-reduced-motion:no-preference){
  .pfx-podium .pfx-step{animation:pfx-rise .8s cubic-bezier(.2,.9,.3,1) both}
  .pfx-podium .pfx-who{animation:pfx-drop .8s cubic-bezier(.3,1.3,.5,1) both}
  .pfx-podium .pfx-crown{animation:pfx-crownin .7s cubic-bezier(.3,1.4,.5,1) both}
  .pfx-podium .r1 .pfx-who{animation:pfx-drop .8s cubic-bezier(.3,1.3,.5,1) both,pfx-cheer .8s ease-in-out infinite}
}
@media (prefers-reduced-motion:reduce){
  .pfx-podium .pfx-who,.pfx-podium .pfx-crown,.pfx-podium .pfx-step{animation:pfx-fade .4s ease both!important}
}
@keyframes pfx-rise{from{transform:scaleY(0)}to{transform:none}}
@keyframes pfx-drop{0%{opacity:0;transform:translateY(-60vh)}60%{opacity:1;transform:translateY(8px)}80%{transform:translateY(-10px)}100%{opacity:1;transform:none}}
@keyframes pfx-crownin{0%{opacity:0;transform:translateY(-200px) rotate(-30deg)}70%{opacity:1;transform:translateY(6px) rotate(6deg)}100%{opacity:1;transform:none}}
@keyframes pfx-cheer{0%,100%{transform:none}50%{transform:translateY(-12px)}}
@keyframes pfx-fade{from{opacity:0}to{opacity:1}}
`;
  function injectCss(){
    if (document.getElementById("party-fx-css")) return;
    const st = document.createElement("style");
    st.id = "party-fx-css"; st.textContent = CSS;
    (document.head || document.documentElement).append(st);
  }
  if (document.head) injectCss(); else document.addEventListener("DOMContentLoaded", injectCss);

  function el(tag, cls, text){
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = String(text);
    return e;
  }

  /* =====================================================================
     TÖNE
     ===================================================================== */
  let ctx = null, master = null, unlocked = false;
  function hasGesture(){
    if (unlocked) return true;
    const ua = navigator.userActivation;
    return !!(ua && ua.hasBeenActive);
  }
  function audio(){
    if (ctx) { if (ctx.state === "suspended") ctx.resume().catch(()=>{}); return ctx; }
    const AC = window.AudioContext || window.webkitAudioContext;
    if (!AC || !hasGesture()) return null;
    try {
      ctx = new AC();
      const comp = ctx.createDynamicsCompressor();
      master = ctx.createGain(); master.gain.value = 0.55;
      master.connect(comp); comp.connect(ctx.destination);
    } catch(e){ ctx = null; return null; }
    return ctx;
  }
  function unlock(){
    unlocked = true;
    const c = audio();
    if (c && c.state === "suspended") c.resume().catch(()=>{});
  }
  ["pointerdown","keydown","touchend"].forEach(ev => document.addEventListener(ev, unlock, {capture:true, passive:true}));

  // ein Ton: Frequenz f (Hz), Start at (s, relativ), Dauer d (s)
  function tone(f, at, d, o={}){
    const c = ctx, t = c.currentTime + at;
    const osc = c.createOscillator(), g = c.createGain();
    osc.type = o.type || "square";
    osc.frequency.setValueAtTime(f, t);
    if (o.to) osc.frequency.exponentialRampToValueAtTime(o.to, t + d);
    if (o.vib){ const l = c.createOscillator(), lg = c.createGain(); l.frequency.value = o.vib; lg.gain.value = f*0.03; l.connect(lg); lg.connect(osc.frequency); l.start(t); l.stop(t+d+.05); }
    const v = o.vol == null ? 0.18 : o.vol, a = o.attack || 0.005;
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(v, t + a);
    g.gain.setValueAtTime(v, t + Math.max(a, d*0.6));
    g.gain.exponentialRampToValueAtTime(0.0001, t + d);
    let node = osc;
    if (o.lp){ const f2 = c.createBiquadFilter(); f2.type = "lowpass"; f2.frequency.value = o.lp; osc.connect(f2); node = f2; }
    node.connect(g); g.connect(master);
    osc.start(t); osc.stop(t + d + 0.05);
  }
  function noise(at, d, o={}){
    const c = ctx, t = c.currentTime + at;
    const len = Math.max(1, Math.floor(c.sampleRate * d));
    const buf = c.createBuffer(1, len, c.sampleRate), data = buf.getChannelData(0);
    for (let i=0;i<len;i++) data[i] = Math.random()*2 - 1;
    const src = c.createBufferSource(); src.buffer = buf;
    const flt = c.createBiquadFilter(); flt.type = o.filter || "bandpass"; flt.Q.value = o.q || 1.2;
    flt.frequency.setValueAtTime(o.from || 800, t);
    if (o.to) flt.frequency.exponentialRampToValueAtTime(o.to, t + d);
    const g = c.createGain(), v = o.vol == null ? 0.25 : o.vol;
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(v, t + (o.attack || 0.01));
    g.gain.exponentialRampToValueAtTime(0.0001, t + d);
    src.connect(flt); flt.connect(g); g.connect(master);
    src.start(t); src.stop(t + d + 0.05);
  }
  const ST = n => Math.pow(2, n/12);
  const SOUNDS = {
    tick(){ tone(1400, 0, .04, {type:"square", vol:.06}); },
    countdown(final){ final ? tone(988, 0, .42, {type:"square", vol:.16}) : tone(587, 0, .14, {type:"square", vol:.14}); },
    correct(){ tone(659, 0, .1, {type:"triangle", vol:.22}); tone(988, .09, .22, {type:"triangle", vol:.22}); },
    wrong(){ tone(233, 0, .16, {type:"sawtooth", vol:.12, lp:1200}); tone(175, .14, .3, {type:"sawtooth", vol:.12, lp:900}); },
    streak(level){
      const lv = Math.max(1, Math.min(8, level|0 || 1)), base = 523 * ST((lv-1)*2);
      [0,4,7,12].forEach((s,i) => tone(base*ST(s), i*.065, .12 + (i===3?.18:0), {type:"square", vol:.13}));
    },
    win(){
      const n = [523,659,784,1047];
      [0,.13,.26].forEach((t,i) => tone(n[i], t, .12, {type:"square", vol:.15}));
      tone(1047, .4, .7, {type:"square", vol:.16, vib:6});
      tone(523, .4, .7, {type:"triangle", vol:.18});
      tone(784, .4, .7, {type:"triangle", vol:.1});
    },
    lose(){   // „Sad Trombone“
      [[392,0,.32],[370,.34,.32],[349,.68,.32],[330,1.02,1.0]].forEach(([f,t,d],i) =>
        tone(f, t, d, {type:"sawtooth", vol:.14, lp:1100, vib: i===3 ? 5 : 0, attack:.04}));
    },
    buzzer(){ tone(110, 0, .5, {type:"square", vol:.14, lp:1600}); tone(116, 0, .5, {type:"sawtooth", vol:.08, lp:1400}); },
    whoosh(){ noise(0, .38, {from:300, to:3200, q:.9, vol:.22, attack:.12}); },
    coin(){ tone(988, 0, .07, {type:"square", vol:.12}); tone(1319, .07, .28, {type:"square", vol:.12}); },
    hit(){ noise(0, .14, {filter:"lowpass", from:2400, to:300, vol:.35}); tone(150, 0, .2, {type:"sine", to:50, vol:.35}); },
    ko(){
      noise(0, .5, {filter:"lowpass", from:3000, to:120, vol:.45});
      tone(120, 0, .9, {type:"sine", to:35, vol:.5});
      tone(196, .5, .5, {type:"square", vol:.1, lp:900}); tone(147, .8, .9, {type:"square", vol:.1, lp:700, vib:5});
    },
  };
  // Weitere Namen, die andere Spiele benutzen (Aliase und eigene kurze Töne)
  Object.assign(SOUNDS, {
    blip(){ tone(880, 0, .06, {type:"triangle", vol:.1}); },
    crumb(){ tone(1568, 0, .025, {type:"triangle", vol:.045}); },              // sehr kurz und leise, darf oft kommen
    power(){ [0,4,7,12,16].forEach((s,i) => tone(392*ST(s), i*.05, .09, {type:"square", vol:.11})); },
    snow(){ noise(0, .5, {from:5000, to:8000, q:.6, vol:.08, attack:.15}); tone(1760, .05, .3, {type:"sine", vol:.05}); },
    steal(){ tone(880, 0, .08, {type:"square", vol:.12, to:440}); tone(660, .08, .16, {type:"square", vol:.12, to:220}); },
    freeze(){ tone(2093, 0, .4, {type:"sine", vol:.08, to:1046}); noise(0, .35, {from:6000, to:2500, q:2, vol:.08}); },
    go(){ tone(784, 0, .1, {type:"square", vol:.14}); tone(1175, .1, .3, {type:"square", vol:.15}); },
    whistle(){ tone(2200, 0, .45, {type:"sine", vol:.12, vib:9}); },
    level(){ [0,7,12].forEach((s,i) => tone(523*ST(s), i*.09, .14, {type:"triangle", vol:.16})); },
    double(){ tone(988, 0, .07, {type:"square", vol:.12}); tone(1319, .08, .07, {type:"square", vol:.12}); tone(1976, .16, .25, {type:"square", vol:.12}); },
  });
  const ALIAS = {powerup:"power", gameover:"lose", combo:"streak", right:"correct", fail:"wrong", start:"go", hurt:"hit"};
  const lastAt = {};
  function play(name, arg){
    if (muted) return;
    const key = SOUNDS[name] ? name : ALIAS[name] || "blip";   // unbekannte Namen: neutraler Blip, nie ein Fehler
    const c = audio(); if (!c) return;
    const now = c.currentTime;
    if (lastAt[key] != null && now - lastAt[key] < .03) return;   // Dauerfeuer bremsen
    lastAt[key] = now;
    try { SOUNDS[key](arg); } catch(e){}
  }

  /* ---------- Ton an/aus (gemeinsam für alle Spiele) ---------- */
  const listeners = new Set();
  function setMuted(m){
    muted = !!m;
    try { localStorage.setItem(SOUND_KEY, muted ? "off" : "on"); } catch(e){}
    document.querySelectorAll(".pfx-mute").forEach(paintMute);
    listeners.forEach(fn => { try { fn(muted); } catch(e){} });
    if (!muted) { unlock(); play("coin"); }
  }
  function paintMute(b){
    b.textContent = muted ? "🔇" : "🔊";
    b.setAttribute("aria-label", muted ? "Ton einschalten" : "Ton ausschalten");
    b.setAttribute("aria-pressed", muted ? "true" : "false");
    b.title = muted ? "Ton ist aus" : "Ton ist an";
  }
  function muteButton(opts={}){
    const b = el("button", "pfx-mute " + (opts.class || "ghost small"));
    b.type = "button";
    paintMute(b);
    b.addEventListener("click", e => { e.stopPropagation(); setMuted(!muted); });
    return b;
  }
  window.addEventListener("storage", e => { if (e.key === SOUND_KEY){ muted = e.newValue === "off"; document.querySelectorAll(".pfx-mute").forEach(paintMute); } });

  /* =====================================================================
     BEWEGUNG
     ===================================================================== */
  function overlayHost(within){
    if (!within) return document.body;
    if (getComputedStyle(within).position === "static") within.style.position = "relative";
    return within;
  }
  const COLORS = ["#ffd84a","#ff4fa8","#5cf2e0","#ffc2ec","#5cf2a6","#7ad3ff","#ff8a3d"];
  function confetti(opts={}){
    if (reducedMotion() || !document.body) return;
    const host = overlayHost(opts.within);
    const cv = el("canvas", "pfx-layer" + (opts.within ? " in" : ""));
    cv.setAttribute("aria-hidden", "true");
    host.append(cv);
    const W = opts.within ? host.clientWidth : innerWidth, H = opts.within ? Math.max(host.clientHeight, 200) : innerHeight;
    if (opts.within){ cv.style.top = (host.scrollTop || 0) + "px"; cv.style.height = H + "px"; cv.style.bottom = "auto"; }
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    cv.width = W * dpr; cv.height = H * dpr;
    const g = cv.getContext("2d"); if (!g){ cv.remove(); return; }
    g.scale(dpr, dpr);
    const colors = opts.colors || COLORS, n = opts.count || Math.round(Math.min(220, W*H/5500) + 30);
    const ox = opts.x == null ? null : opts.x * W;
    const P = Array.from({length:n}, () => {
      const burst = ox != null;
      return { x: burst ? ox : Math.random()*W, y: burst ? H*(opts.y == null ? .6 : opts.y) : -20 - Math.random()*H*.5,
        vx: burst ? (Math.random()-.5)*W*.012 : (Math.random()-.5)*2, vy: burst ? -(4 + Math.random()*H*.018) : 1.5 + Math.random()*3,
        r: Math.random()*Math.PI, vr: (Math.random()-.5)*.3, w: 6 + Math.random()*7, h: 4 + Math.random()*6,
        c: colors[Math.floor(Math.random()*colors.length)], wob: Math.random()*10 };
    });
    const dur = opts.duration || 3200, t0 = performance.now();
    (function frame(now){
      const t = now - t0;
      g.clearRect(0, 0, W, H);
      g.globalAlpha = t > dur - 600 ? Math.max(0, (dur - t)/600) : 1;
      for (const p of P){
        p.vy += .09; p.vx *= .99; p.x += p.vx + Math.sin((t/300) + p.wob)*.6; p.y += p.vy; p.r += p.vr;
        g.save(); g.translate(p.x, p.y); g.rotate(p.r); g.fillStyle = p.c; g.fillRect(-p.w/2, -p.h/2, p.w, p.h * Math.abs(Math.cos(p.r*2))); g.restore();
      }
      if (t < dur && cv.isConnected) requestAnimationFrame(frame); else cv.remove();
    })(t0);
  }
  function shake(target, strength=1){
    const node = target || document.body;
    if (reducedMotion() || !node || !node.animate) return;
    const s = 10 * strength;
    node.animate([
      {transform:"translate(0,0)"},{transform:`translate(${-s}px,${s*.4}px)`},{transform:`translate(${s}px,${-s*.4}px)`},
      {transform:`translate(${-s*.7}px,${-s*.3}px)`},{transform:`translate(${s*.6}px,${s*.3}px)`},{transform:`translate(${-s*.3}px,0)`},{transform:"translate(0,0)"}
    ], {duration:460, easing:"ease-out"});
  }
  function banner(text, opts={}){
    if (!document.body) return null;
    const host = overlayHost(opts.within);
    const b = el("div", "pfx-banner " + (opts.tone || "") + (opts.within ? " in" : ""));
    b.setAttribute("role", "status");
    if (opts.size) b.style.setProperty("--pfx-size", opts.size);
    const t = el("div", "pfx-b-t", text);
    b.append(t);
    if (opts.sub) b.append(el("div", "pfx-b-s", opts.sub));
    if (opts.within){ b.style.top = (host.scrollTop || 0) + "px"; b.style.height = host.clientHeight + "px"; b.style.bottom = "auto"; }
    host.append(b);
    const ms = opts.ms || 1600;
    if (b.animate){
      const kf = reducedMotion()
        ? [{opacity:0},{opacity:1,offset:.12},{opacity:1,offset:.8},{opacity:0}]
        : [{opacity:0,transform:"scale(.3) rotate(-6deg)"},{opacity:1,transform:"scale(1.12) rotate(2deg)",offset:.14},{opacity:1,transform:"scale(1)",offset:.24},{opacity:1,transform:"scale(1)",offset:.82},{opacity:0,transform:"scale(1.25)"}];
      b.animate(kf, {duration:ms, easing:"ease-out", fill:"forwards"});
    }
    setTimeout(() => b.remove(), ms + 50);
    return b;
  }
  function vibrate(pattern){ try { if (navigator.vibrate) navigator.vibrate(pattern); } catch(e){} }

  /* =====================================================================
     BAUSTEINE
     ===================================================================== */
  // Serien-Flamme: null unter 2, sonst „🔥3“
  function flame(n){
    if (!(n >= 2)) return null;
    const s = el("span", "pfx-flame" + (n >= 5 ? " f3 f5" : n >= 3 ? " f3" : ""));
    s.title = `${n} richtige in Folge`;
    s.append(el("span", "pfx-fi", "🔥"), document.createTextNode(String(n)));
    return s;
  }
  // Lebensbalken: value/max, prev = Wert vorher (weißer Nachlauf-Balken), flip = von rechts füllen
  function hpBar(o={}){
    const max = o.max || 100, v = Math.max(0, Math.min(max, o.value || 0)), pv = o.prev == null ? v : Math.max(0, Math.min(max, o.prev));
    const pct = x => (x/max*100).toFixed(1) + "%";
    const box = el("div", "pfx-hp" + (o.flip ? " flip" : "") + (v/max <= .25 ? " low" : v/max <= .5 ? " mid" : ""));
    if (o.height) box.style.setProperty("--pfx-hp-h", o.height);
    if (o.color) box.style.setProperty("--pfx-hp-c", o.color);
    if (o.name != null || o.showValue !== false){
      const top = el("div", "pfx-hp-top");
      top.append(el("span", "pfx-hp-name", o.name == null ? "" : o.name), el("span", "pfx-hp-val", `${Math.ceil(v)} HP`));
      box.append(top);
    }
    const track = el("div", "pfx-hp-track"), lag = el("i", "pfx-hp-lag"), fill = el("i", "pfx-hp-fill");
    track.setAttribute("role", "meter"); track.setAttribute("aria-valuemin", "0"); track.setAttribute("aria-valuemax", String(max)); track.setAttribute("aria-valuenow", String(Math.ceil(v)));
    if (o.name != null) track.setAttribute("aria-label", `Leben ${o.name}`);
    const inner = x => `calc(${pct(x)} - 6px * ${(x/max).toFixed(3)})`;
    lag.style.width = inner(pv); fill.style.width = inner(pv);
    track.append(lag, fill); box.append(track);
    if (pv !== v){
      if (reducedMotion()){ lag.style.width = inner(v); fill.style.width = inner(v); }
      else requestAnimationFrame(() => requestAnimationFrame(() => { lag.style.width = inner(v); fill.style.width = inner(v); }));
    }
    return box;
  }

  const fired = new Set();
  function once(key, fn){ if (key == null){ fn(); return; } if (fired.has(key)) return; fired.add(key); fn(); }
  function hash(s){ let x = 0; for (const ch of String(s)) x = (x*31 + ch.charCodeAt(0)) | 0; return Math.abs(x); }
  const LINES_LOSE = ["Knapp daneben – Revanche?", "Gut gekämpft. Nächstes Mal gehört der Pokal dir!", "Das war erst das Aufwärmen.", "Revanche? Der Laptop wartet schon.", "Nicht dein Abend – noch nicht."];
  const LINES_2 = ["Silber glänzt auch!", "So knapp! Revanche?", "Fast ganz oben – nächstes Mal!"];
  const LINES_WIN = ["Unschlagbar heute!", "Der Pokal gehört dir!", "Champion des Abends – vorerst."];
  function consolation(rank, key){
    const list = rank === 1 ? LINES_WIN : rank === 2 ? LINES_2 : LINES_LOSE;
    return list[hash(key || rank) % list.length];
  }

  /* Ergebnis-Karte fürs Handy.
     o: {win, rank, of, pts, unit:["Punkt","Punkte"], title, line, detail, key, silent, confetti}
     Effekte (Konfetti, Ton, Vibration) laufen einmal pro key, sobald die Karte im DOM hängt. */
  function resultCard(o={}){
    const win = !!o.win, rank = o.rank || (win ? 1 : 2);
    const box = el("div", "pfx-result " + (win ? "win" : "lose"));
    box.setAttribute("role", "status");
    box.append(el("div", "pfx-r-k", o.kicker || (o.of ? `Platz ${rank} von ${o.of}` : `Platz ${rank}`)));
    box.append(el("div", "pfx-r-t", o.title || (win ? "SIEG!" : rank === 2 ? "Platz 2" : `Platz ${rank}`)));
    if (o.pts != null){ const u = o.unit || ["Punkt","Punkte"]; box.append(el("div", "pfx-r-p", `${o.pts} ${o.pts === 1 ? u[0] : u[1]}`)); }
    box.append(el("div", "pfx-r-l", o.line || consolation(win ? 1 : rank, o.key)));
    if (o.detail) box.append(el("div", "pfx-r-d", o.detail));
    if (o.fx !== false){
      const run = () => {
        if (!box.isConnected) return;
        once(o.key, () => {
          if (win){
            if (o.confetti !== false) confetti({within: box, count: 90, duration: 3000});
            if (!o.silent){ play("win"); vibrate([90,60,90,60,260]); }
          } else if (!o.silent){ play("lose"); vibrate(220); }
        });
      };
      setTimeout(run, 30);
    }
    return box;
  }

  /* Podest für jedes Spiel.
     list: [{name, pts, rank}] (sortiert), o: {startAt, unit, sound, confetti, height}
     Die Show läuft über animation-delay relativ zu startAt: neu zeichnen setzt sie nahtlos fort. */
  function podium(list, o={}){
    const startAt = o.startAt || Date.now(), el0 = (Date.now() - startAt)/1000;
    const at = (...d) => `animation-delay:${d.map(x => (x - el0).toFixed(2) + "s").join(",")}`;
    const unit = o.unit || ["Punkt","Punkte"];
    const top = list.slice(0, 3);
    const box = el("div", "pfx-podium");
    box.setAttribute("role", "img");
    box.setAttribute("aria-label", "Siegerpodest: " + top.map(s => `Platz ${s.rank} ${s.name}`).join(", "));
    if (o.height) box.style.setProperty("--pfx-pod-h", o.height);
    const H = {1:190, 2:135, 3:100};
    const show = [{who:2.6, nm:3.2}, {who:1.4, nm:1.9}, {who:.4, nm:.9}];   // Platz 3, dann 2, dann Sieger
    const col = k => {
      const s = top[k]; if (!s) return null;
      const r = Math.min(3, s.rank), t = show[k];
      const c = el("div", `pfx-col r${r}`);
      c.style.setProperty("--h", H[r] + "px");
      const who = el("div", "pfx-who"); who.style.cssText = s.rank === 1 ? at(t.who, t.who + 1.2) : at(t.who);
      who.style.display = "flex"; who.style.flexDirection = "column"; who.style.alignItems = "center";
      const crown = el("div", "pfx-crown", s.rank === 1 ? "👑" : ""); if (s.rank === 1) crown.style.cssText = at(t.who + .7);
      const nm = el("div", "pfx-nm", s.name);
      const av = el("div", "pfx-av", (String(s.name).trim()[0] || "?").toUpperCase());
      who.append(crown, nm, av);
      const step = el("div", "pfx-step"); step.style.cssText = at(0);
      step.append(el("span", "pfx-pl", s.rank), el("span", "pfx-pt", `${s.pts} ${s.pts === 1 ? unit[0] : unit[1]}`));
      c.append(who, step);
      return c;
    };
    [col(1), col(0), col(2)].forEach(c => c && box.append(c));
    const winAt = (show[0].who + 1) * 1000, wait = startAt + winAt - Date.now();
    if (wait > -1500){
      setTimeout(() => {
        if (!box.isConnected) return;
        once("podium|" + startAt, () => {
          if (o.confetti !== false) confetti({});
          if (o.sound !== false) play("win");
        });
      }, Math.max(0, wait));
    }
    return box;
  }

  window.PartyFX = {
    play, sfx: play, sounds: Object.keys(SOUNDS).concat(Object.keys(ALIAS)),
    isMuted: () => muted, setMuted, toggleMute: () => setMuted(!muted), muteButton,
    onMute(fn){ listeners.add(fn); return () => listeners.delete(fn); },
    confetti, shake, banner, vibrate, reducedMotion,
    flame, hpBar, resultCard, podium, consolation, once,
  };
})();
