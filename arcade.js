/* =====================================================================
   Arcade-Hintergrund für alle Spiele (Spieleabend)
   Zeichnet eine 3D-Drahtgitter-Landschaft (Hügel aus pinken Linien),
   die langsam auf die Zuschauer zufließt. Liegt fest hinter allem.
   Aus bei <html data-theme="y2k"> (Farbenrausch hat Himmel statt Gitter)
   und bei <html data-theme="vektor"> (Pixelpuck hat ein Oszilloskop-Gehäuse).
   Bei „Bewegung reduzieren“ wird nur ein stilles Bild gezeichnet.
   ===================================================================== */
(function(){
  const theme = document.documentElement.dataset.theme;
  if (theme === "y2k" || theme === "vektor") return;
  const cv = document.createElement("canvas");
  cv.className = "arcade-terrain";
  cv.setAttribute("aria-hidden", "true");
  const ctx = cv.getContext("2d");
  const still = matchMedia("(prefers-reduced-motion: reduce)").matches;

  const COLS = 84, ROWS = 46, DX = .5, DZ = .55;   // Gitter in Welt-Einheiten
  const CAM_H = 3.2, NEAR = .9, SPEED = .5;       // Kamerahöhe, nächste Reihe, Einheiten pro Sekunde
  const HALF = COLS * DX / 2;
  let W = 0, H = 0, dpr = 1;

  // Höhe des Geländes: flaches Tal in der Mitte, große Hügel zu den Seiten, Wellen dazwischen
  function height(x, z){
    const side = Math.min(1, Math.abs(x) / HALF);
    const roll = Math.sin(x*.55 + z*.33) * .8 + Math.sin(x*.21 - z*.27) * 1.6 + Math.cos(z*.15 + x*.11) * 1.9;
    const hills = Math.pow(side, 1.4) * 9 * (.75 + .25 * Math.sin(z*.12 + (x>0 ? 1.7 : 0)));
    return Math.max(0, roll * (.18 + side * .9) + hills + .3);
  }

  function size(){
    dpr = Math.min(devicePixelRatio || 1, 1.5);
    W = innerWidth; H = Math.round(innerHeight * .7);
    cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr);
    cv.style.height = H + "px";
  }

  function draw(t){
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, W, H);
    const step = t * SPEED / DZ, off = (step % 1) * DZ, base = Math.floor(step);
    const horizon = H * .42, focal = Math.max(W, H * 1.4) * .5;
    const pts = [];                               // pts[r][c] = [sx, sy]
    for (let r = 0; r < ROWS; r++){
      const zc = NEAR + r * DZ - off;             // Abstand zur Kamera
      const zw = (base + r) * DZ;                 // Weltposition (für die Höhe)
      const row = [];
      for (let c = 0; c <= COLS; c++){
        const x = (c - COLS/2) * DX;
        row.push([W/2 + x * focal / zc, horizon + (CAM_H - height(x, zw)) * focal / zc]);
      }
      pts.push(row);
    }
    ctx.lineWidth = 1.15;
    ctx.lineJoin = "round";
    // von hinten nach vorn: Streifen mit Hintergrund füllen (verdeckt, was hinter Hügeln liegt), dann Linien
    for (let r = ROWS - 2; r >= 0; r--){
      const A = pts[r], B = pts[r+1];
      const a = Math.min(1, (1 - r / ROWS) * 1.15);
      ctx.beginPath();
      A.forEach(([x, y], c) => c ? ctx.lineTo(x, y) : ctx.moveTo(x, y));
      for (let c = COLS; c >= 0; c--) ctx.lineTo(...B[c]);
      ctx.closePath();
      ctx.fillStyle = "#1a0b17";
      ctx.fill();
      ctx.strokeStyle = `rgba(255,122,217,${(a * .9).toFixed(3)})`;
      ctx.beginPath();
      for (let c = 0; c <= COLS; c++){ ctx.moveTo(...A[c]); ctx.lineTo(...B[c]); }
      A.forEach(([x, y], c) => c ? ctx.lineTo(x, y) : ctx.moveTo(x, y));
      ctx.stroke();
    }
  }

  let last = 0;
  function loop(ms){
    // Trust Me Baby (Windows-9x-Look, <html class="w9">) zeigt kein Gitter: dann nicht zeichnen
    if (ms - last > 33 && !document.documentElement.classList.contains("w9")){ last = ms; draw(ms / 1000); } // ca. 30 Bilder/s reichen
    requestAnimationFrame(loop);
  }
  function start(){
    document.body.prepend(cv);
    size();
    addEventListener("resize", () => { size(); if (still) draw(0); });
    if (still) draw(0); else requestAnimationFrame(loop);
  }
  if (document.body) start(); else addEventListener("DOMContentLoaded", start);
})();
