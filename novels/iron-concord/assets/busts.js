/* Iron Concord close-up busts: smooth vector characters drawn at screen resolution.
 * window.Busts.draw(ctx, spec, cx, baseY, H, opts)
 *   spec  : the character's sprite spec from characters.json (skin, hair, hairStyle, coat, accent, style, eyes, ...)
 *   cx    : horizontal centre of the bust; baseY: bottom edge (shoulders); H: bust height in pixels
 *   opts  : { facing: "left"|"right", mouth: 0..1, blink: bool, mood: "neutral"|"angry"|"sad"|"surprised"|"smile", hurt: 0..1, dim: 0..1 }
 */
(function () {
  "use strict";
  const SKIN = { pale: "#f4dcc8", light: "#ecc7a6", tan: "#cf9f74", brown: "#9c6b46", dark: "#6b4631" };
  function hex(c) { const n = parseInt(c.slice(1), 16); return [n >> 16, (n >> 8) & 255, n & 255]; }
  function mix(a, b, t) { const A = hex(a), B = hex(b); return "#" + A.map((v, i) => Math.round(v + (B[i] - v) * t).toString(16).padStart(2, "0")).join(""); }
  const darken = (c, t) => mix(c, "#000000", t), lighten = (c, t) => mix(c, "#ffffff", t);
  function rr(ctx, x, y, w, h, r) { ctx.beginPath(); ctx.moveTo(x + r, y); ctx.arcTo(x + w, y, x + w, y + h, r); ctx.arcTo(x + w, y + h, x, y + h, r); ctx.arcTo(x, y + h, x, y, r); ctx.arcTo(x, y, x + w, y, r); ctx.closePath(); }

  function draw(ctx, s, cx, baseY, H, opts) {
    opts = opts || {}; const u = H / 100; const right = opts.facing !== "left";
    ctx.save(); ctx.translate(cx, baseY); if (!right) ctx.scale(-1, 1);
    ctx.lineJoin = "round"; ctx.lineCap = "round";
    if (opts.hurt) ctx.translate(Math.sin((opts.time || 0) / 25) * 3 * u * opts.hurt, 0);
    if (s.type === "robot") drawRobot(ctx, s, u, opts);
    else if (s.type === "avatar") drawAvatar(ctx, s, u, opts);
    else if (s.type === "human") drawHuman(ctx, s, u, opts);
    if (opts.hurt) { ctx.globalCompositeOperation = "source-atop"; ctx.fillStyle = `rgba(255,80,70,${0.35 * opts.hurt})`; ctx.fillRect(-60 * u, -110 * u, 120 * u, 112 * u); ctx.globalCompositeOperation = "source-over"; }
    ctx.restore();
  }

  function drawHuman(ctx, s, u, o) {
    const skin = SKIN[s.skin] || s.skin || SKIN.light, hair = s.hairStyle === "grey" ? "#c3c7cc" : (s.hair || "#3a2a20");
    const coat = s.coat || "#4a6a8a", acc = s.accent || "#d0d0d0", hs = s.hairStyle || "short";
    const eye = s.eyes || "#4a3a30", line = "#2a1f22";
    const build = s.build === "broad" ? 1.12 : s.build === "slim" ? 0.9 : 1;
    const small = !!s.small; const headScale = small ? 1.08 : 1;
    const hx = 3 * u, hy = -64 * u;               // head centre (face turned slightly to the right)
    const fw = 19 * u * headScale, fh = 24 * u * headScale;

    // ---------- back hair ----------
    ctx.fillStyle = darken(hair, 0.12);
    if (hs === "long") { ctx.beginPath(); ctx.moveTo(hx - fw * 1.15, hy - fh * 0.4); ctx.quadraticCurveTo(hx - fw * 1.45, hy + fh * 1.2, hx - fw * 0.9, hy + fh * 1.75); ctx.lineTo(hx + fw * 0.95, hy + fh * 1.75); ctx.quadraticCurveTo(hx + fw * 1.45, hy + fh * 1.1, hx + fw * 1.1, hy - fh * 0.4); ctx.closePath(); ctx.fill(); }
    if (hs === "tied") { ctx.beginPath(); ctx.ellipse(hx - fw * 1.05, hy - fh * 0.55, fw * 0.35, fh * 0.3, -0.5, 0, Math.PI * 2); ctx.fill(); ctx.beginPath(); ctx.moveTo(hx - fw * 1.2, hy - fh * 0.5); ctx.quadraticCurveTo(hx - fw * 1.9, hy + fh * 0.3, hx - fw * 1.45, hy + fh * 1.25); ctx.quadraticCurveTo(hx - fw * 1.25, hy + fh * 0.4, hx - fw * 0.85, hy - fh * 0.35); ctx.closePath(); ctx.fill(); }
    if (hs === "hood") { ctx.fillStyle = darken(coat, 0.2); ctx.beginPath(); ctx.ellipse(hx - 2 * u, hy, fw * 1.45, fh * 1.35, 0, 0, Math.PI * 2); ctx.fill(); }

    // ---------- shoulders and clothing ----------
    const sw = 37 * u * build * (small ? 0.82 : 1), top = -30 * u, neckW = 8 * u;
    const g = ctx.createLinearGradient(-sw, top, sw, 0); g.addColorStop(0, lighten(coat, 0.12)); g.addColorStop(1, darken(coat, 0.18));
    ctx.fillStyle = g; ctx.strokeStyle = line; ctx.lineWidth = 1.6 * u;
    ctx.beginPath(); ctx.moveTo(-sw, 2 * u); ctx.lineTo(-sw * 0.98, top + 14 * u); ctx.quadraticCurveTo(-sw * 0.92, top + 1 * u, -sw * 0.55, top - 2 * u); ctx.lineTo(-neckW, top - 4 * u); ctx.lineTo(neckW + 2 * u, top - 4 * u); ctx.lineTo(sw * 0.58, top - 2 * u); ctx.quadraticCurveTo(sw * 0.95, top + 1 * u, sw, top + 14 * u); ctx.lineTo(sw * 1.02, 2 * u); ctx.closePath(); ctx.fill(); ctx.stroke();
    // neck
    const ng = ctx.createLinearGradient(-neckW, 0, neckW, 0); ng.addColorStop(0, darken(skin, 0.18)); ng.addColorStop(1, darken(skin, 0.05));
    ctx.fillStyle = ng; ctx.beginPath(); ctx.moveTo(hx - 7 * u, hy + fh * 0.6); ctx.lineTo(hx - 8 * u, top - 1 * u); ctx.quadraticCurveTo(hx, top + 5 * u, hx + 9 * u, top - 1 * u); ctx.lineTo(hx + 8 * u, hy + fh * 0.6); ctx.closePath(); ctx.fill();
    // collar / shirt opening
    if (s.style === "warden") {
      ctx.fillStyle = darken(coat, 0.06); ctx.beginPath(); ctx.moveTo(-neckW - 4 * u, top - 4 * u); ctx.lineTo(hx, top + 10 * u); ctx.lineTo(neckW + 6 * u, top - 4 * u); ctx.lineTo(neckW + 9 * u, top - 1 * u); ctx.lineTo(hx, top + 15 * u); ctx.lineTo(-neckW - 7 * u, top - 1 * u); ctx.closePath(); ctx.fill();
      // pauldrons with teal trim and a chest crest
      for (const side of [-1, 1]) { ctx.fillStyle = lighten(coat, 0.1); ctx.beginPath(); ctx.ellipse(side * sw * 0.78, top + 6 * u, 13 * u, 8 * u, side * 0.25, 0, Math.PI * 2); ctx.fill(); ctx.stroke(); ctx.strokeStyle = acc; ctx.lineWidth = 2.2 * u; ctx.beginPath(); ctx.ellipse(side * sw * 0.78, top + 6 * u, 10 * u, 5.5 * u, side * 0.25, Math.PI * 1.05, Math.PI * 1.95); ctx.stroke(); ctx.strokeStyle = line; ctx.lineWidth = 1.6 * u; }
      ctx.strokeStyle = acc; ctx.lineWidth = 2.4 * u; ctx.beginPath(); ctx.moveTo(-sw * 0.45, top + 22 * u); ctx.lineTo(sw * 0.45, top + 22 * u); ctx.stroke();
      ctx.fillStyle = acc; ctx.beginPath(); ctx.moveTo(sw * 0.32, top + 12 * u); ctx.lineTo(sw * 0.38, top + 17 * u); ctx.lineTo(sw * 0.32, top + 22 * u); ctx.lineTo(sw * 0.26, top + 17 * u); ctx.closePath(); ctx.fill();
      ctx.strokeStyle = line; ctx.lineWidth = 1.6 * u;
    } else {
      ctx.fillStyle = s.style === "rebel" ? "#2a2420" : lighten(coat, 0.55); ctx.beginPath(); ctx.moveTo(-neckW, top - 3 * u); ctx.lineTo(hx + 1 * u, top + 12 * u); ctx.lineTo(neckW + 3 * u, top - 3 * u); ctx.closePath(); ctx.fill();
      // lapels
      ctx.fillStyle = darken(coat, 0.15);
      ctx.beginPath(); ctx.moveTo(-neckW - 1 * u, top - 4 * u); ctx.lineTo(hx + 1 * u, top + 13 * u); ctx.lineTo(-neckW - 9 * u, top + 2 * u); ctx.closePath(); ctx.fill(); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(neckW + 3 * u, top - 4 * u); ctx.lineTo(hx + 1 * u, top + 13 * u); ctx.lineTo(neckW + 12 * u, top + 2 * u); ctx.closePath(); ctx.fill(); ctx.stroke();
      if (s.collar) { ctx.fillStyle = lighten(coat, 0.2); ctx.beginPath(); ctx.moveTo(-neckW - 2 * u, top - 4 * u); ctx.lineTo(-neckW - 6 * u, top - 14 * u); ctx.lineTo(-neckW + 3 * u, top - 6 * u); ctx.closePath(); ctx.fill(); ctx.stroke(); ctx.beginPath(); ctx.moveTo(neckW + 4 * u, top - 4 * u); ctx.lineTo(neckW + 9 * u, top - 14 * u); ctx.lineTo(neckW - 1 * u, top - 6 * u); ctx.closePath(); ctx.fill(); ctx.stroke(); }
      if (s.style === "rebel") { ctx.fillStyle = acc; ctx.beginPath(); ctx.moveTo(-neckW - 8 * u, top - 4 * u); ctx.quadraticCurveTo(hx, top + 6 * u, neckW + 11 * u, top - 4 * u); ctx.lineTo(neckW + 12 * u, top + 3 * u); ctx.quadraticCurveTo(hx, top + 13 * u, -neckW - 10 * u, top + 3 * u); ctx.closePath(); ctx.fill(); ctx.stroke(); ctx.beginPath(); ctx.moveTo(neckW + 2 * u, top + 6 * u); ctx.lineTo(neckW + 8 * u, top + 24 * u); ctx.lineTo(neckW + 14 * u, top + 22 * u); ctx.lineTo(neckW + 8 * u, top + 5 * u); ctx.closePath(); ctx.fill(); ctx.stroke(); }
      if (s.apron) { ctx.fillStyle = "#5a4636"; ctx.beginPath(); ctx.moveTo(-sw * 0.3, top + 16 * u); ctx.lineTo(sw * 0.32, top + 16 * u); ctx.lineTo(sw * 0.36, 2 * u); ctx.lineTo(-sw * 0.34, 2 * u); ctx.closePath(); ctx.fill(); ctx.stroke(); ctx.strokeStyle = "#5a4636"; ctx.lineWidth = 2.4 * u; ctx.beginPath(); ctx.moveTo(-sw * 0.28, top + 16 * u); ctx.lineTo(-neckW - 4 * u, top - 3 * u); ctx.moveTo(sw * 0.3, top + 16 * u); ctx.lineTo(neckW + 6 * u, top - 3 * u); ctx.stroke(); ctx.strokeStyle = line; ctx.lineWidth = 1.6 * u; }
      if (s.belt) { ctx.strokeStyle = "#5a3a22"; ctx.lineWidth = 3 * u; ctx.beginPath(); ctx.moveTo(-sw * 0.7, top + 8 * u); ctx.lineTo(sw * 0.6, top + 30 * u); ctx.stroke(); ctx.strokeStyle = line; ctx.lineWidth = 1.6 * u; }
    }
    if (s.augmented) { ctx.strokeStyle = "#38e0ff"; ctx.lineWidth = 1.4 * u; ctx.beginPath(); ctx.moveTo(hx - 6 * u, top - 2 * u); ctx.lineTo(hx - 6 * u, top + 6 * u); ctx.lineTo(hx - 2 * u, top + 10 * u); ctx.stroke(); }

    // ---------- head ----------
    if (hs !== "hood" && hs !== "helmet") { // ear on the far side
      ctx.fillStyle = darken(skin, 0.08); ctx.strokeStyle = line; ctx.lineWidth = 1.4 * u;
      ctx.beginPath(); ctx.ellipse(hx - fw * 0.92, hy + 1 * u, 4 * u, 6 * u, 0.1, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
    }
    const fg = ctx.createLinearGradient(hx - fw, hy, hx + fw, hy); fg.addColorStop(0, darken(skin, 0.1)); fg.addColorStop(0.55, skin); fg.addColorStop(1, lighten(skin, 0.06));
    ctx.fillStyle = fg; ctx.strokeStyle = line; ctx.lineWidth = 1.6 * u;
    ctx.beginPath(); ctx.moveTo(hx - fw, hy - fh * 0.35);
    ctx.bezierCurveTo(hx - fw, hy - fh * 1.05, hx + fw, hy - fh * 1.05, hx + fw * 1.02, hy - fh * 0.3);
    ctx.bezierCurveTo(hx + fw * 1.05, hy + fh * 0.25, hx + fw * 0.75, hy + fh * 0.62, hx + fw * 0.22, hy + fh * 0.86);
    ctx.quadraticCurveTo(hx + fw * 0.05, hy + fh * 0.94, hx - fw * 0.2, hy + fh * 0.8);
    ctx.bezierCurveTo(hx - fw * 0.75, hy + fh * 0.5, hx - fw * 1.0, hy + fh * 0.15, hx - fw, hy - fh * 0.35);
    ctx.closePath(); ctx.fill(); ctx.stroke();
    // soft cheek shadow and blush
    ctx.fillStyle = "rgba(120,60,50,0.10)"; ctx.beginPath(); ctx.ellipse(hx - fw * 0.55, hy + fh * 0.25, fw * 0.35, fh * 0.28, 0, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = "rgba(230,110,110,0.16)"; ctx.beginPath(); ctx.ellipse(hx + fw * 0.45, hy + fh * 0.22, fw * 0.2, fh * 0.1, 0, 0, Math.PI * 2); ctx.fill();

    // ---------- face ----------
    const mood = o.mood || "neutral";
    const eyY = hy + fh * 0.06, eL = hx - fw * 0.4, eR = hx + fw * 0.42, ew = fw * 0.32, eh = fh * 0.25;
    for (const [ex, sc] of [[eL, 0.86], [eR, 1]]) {
      const w2 = ew * sc;
      if (o.blink) { ctx.strokeStyle = line; ctx.lineWidth = 2 * u; ctx.beginPath(); ctx.moveTo(ex - w2, eyY + eh * 0.2); ctx.quadraticCurveTo(ex, eyY + eh * 0.75, ex + w2, eyY + eh * 0.2); ctx.stroke(); continue; }
      const open = mood === "surprised" ? 1.2 : mood === "angry" ? 0.8 : 1;
      ctx.fillStyle = "#fbfbf8"; ctx.beginPath(); ctx.moveTo(ex - w2, eyY); ctx.bezierCurveTo(ex - w2 * 0.6, eyY - eh * 1.25 * open, ex + w2 * 0.6, eyY - eh * 1.3 * open, ex + w2, eyY - eh * 0.15); ctx.bezierCurveTo(ex + w2 * 0.6, eyY + eh * 0.95 * open, ex - w2 * 0.6, eyY + eh * 0.9 * open, ex - w2, eyY); ctx.closePath(); ctx.fill();
      ctx.save(); ctx.clip();
      const ig = ctx.createRadialGradient(ex + w2 * 0.12, eyY - eh * 0.25, 0, ex + w2 * 0.12, eyY, eh * 1.05); ig.addColorStop(0, lighten(eye, 0.35)); ig.addColorStop(0.7, eye); ig.addColorStop(1, darken(eye, 0.45));
      ctx.fillStyle = ig; ctx.beginPath(); ctx.ellipse(ex + w2 * 0.1, eyY - eh * 0.15, w2 * 0.6, eh * 0.98, 0, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = "#16121a"; ctx.beginPath(); ctx.ellipse(ex + w2 * 0.12, eyY - eh * 0.1, w2 * 0.26, eh * 0.46, 0, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = "#ffffff"; ctx.beginPath(); ctx.arc(ex + w2 * 0.32, eyY - eh * 0.4, w2 * 0.17, 0, Math.PI * 2); ctx.fill(); ctx.beginPath(); ctx.arc(ex - w2 * 0.05, eyY + eh * 0.32, w2 * 0.08, 0, Math.PI * 2); ctx.fill();
      ctx.restore();
      ctx.strokeStyle = line; ctx.lineWidth = 2.6 * u; ctx.beginPath(); ctx.moveTo(ex - w2 * 1.08, eyY + eh * 0.05); ctx.bezierCurveTo(ex - w2 * 0.6, eyY - eh * 1.3 * open, ex + w2 * 0.6, eyY - eh * 1.35 * open, ex + w2 * 1.1, eyY - eh * 0.25); ctx.stroke(); ctx.lineWidth = 1.6 * u; ctx.beginPath(); ctx.moveTo(ex + w2 * 0.95, eyY - eh * 0.2); ctx.lineTo(ex + w2 * 1.25, eyY - eh * 0.5); ctx.stroke();
      ctx.lineWidth = 1 * u; ctx.beginPath(); ctx.moveTo(ex - w2 * 0.7, eyY + eh * 0.55); ctx.quadraticCurveTo(ex, eyY + eh * 0.95 * open, ex + w2 * 0.8, eyY + eh * 0.35); ctx.stroke();
    }
    // brows
    const browC = hs === "bald" ? darken(skin, 0.45) : darken(hair, 0.25); ctx.strokeStyle = browC; ctx.lineWidth = 2.6 * u;
    const bt = mood === "angry" ? 1 : mood === "sad" ? -1 : mood === "surprised" ? -0.4 : 0;
    ctx.beginPath(); ctx.moveTo(eL - ew * 0.95, eyY - eh * 1.75 - bt * 1 * u); ctx.quadraticCurveTo(eL, eyY - eh * 2.25, eL + ew * 0.95, eyY - eh * 1.75 + bt * 3 * u); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(eR - ew * 1.0, eyY - eh * 1.75 + bt * 3 * u); ctx.quadraticCurveTo(eR, eyY - eh * 2.3, eR + ew * 1.05, eyY - eh * 1.7 - bt * 1 * u); ctx.stroke();
    // nose and mouth
    ctx.strokeStyle = darken(skin, 0.28); ctx.lineWidth = 1.3 * u; ctx.beginPath(); ctx.moveTo(hx + fw * 0.2, eyY + eh * 1.3); ctx.quadraticCurveTo(hx + fw * 0.27, eyY + eh * 1.75, hx + fw * 0.12, eyY + eh * 1.85); ctx.stroke();
    const my = hy + fh * 0.52, mx = hx + fw * 0.12, mo = Math.max(0, Math.min(1, o.mouth || 0));
    if (mo > 0.15) { ctx.fillStyle = "#6a2a30"; ctx.beginPath(); ctx.ellipse(mx, my, fw * 0.2, fh * 0.035 + fh * 0.09 * mo, 0, 0, Math.PI * 2); ctx.fill(); ctx.fillStyle = "#c8605e"; ctx.beginPath(); ctx.ellipse(mx, my + fh * 0.04 * mo, fw * 0.12, fh * 0.03 * mo, 0, 0, Math.PI * 2); ctx.fill(); }
    else { ctx.strokeStyle = darken(skin, 0.45); ctx.lineWidth = 1.8 * u; ctx.beginPath(); const curve = mood === "smile" ? 3 : mood === "sad" || mood === "angry" ? -2 : 0.6; ctx.moveTo(mx - fw * 0.2, my); ctx.quadraticCurveTo(mx, my + curve * u, mx + fw * 0.2, my - 0.5 * u); ctx.stroke(); }
    if (s.scar) { ctx.strokeStyle = "#b0503f"; ctx.lineWidth = 1.8 * u; ctx.beginPath(); ctx.moveTo(eL - ew * 0.2, eyY - eh * 2.8); ctx.lineTo(eL + ew * 0.25, eyY - eh * 0.9); ctx.stroke(); }

    // ---------- front hair, headgear ----------
    const hg = ctx.createLinearGradient(0, hy - fh * 1.1, 0, hy); hg.addColorStop(0, lighten(hair, 0.18)); hg.addColorStop(1, darken(hair, 0.12));
    ctx.fillStyle = hg; ctx.strokeStyle = darken(hair, 0.55); ctx.lineWidth = 1.5 * u;
    const crown = () => { ctx.moveTo(hx - fw * 1.12, hy - fh * 0.05); ctx.bezierCurveTo(hx - fw * 1.25, hy - fh * 1.25, hx + fw * 1.2, hy - fh * 1.3, hx + fw * 1.12, hy - fh * 0.15); };
    if (hs === "short" || hs === "grey") {
      ctx.beginPath(); crown(); ctx.lineTo(hx + fw * 0.95, hy - fh * 0.42); ctx.lineTo(hx + fw * 0.55, hy - fh * 0.5); ctx.lineTo(hx + fw * 0.6, hy - fh * 0.28); ctx.lineTo(hx + fw * 0.15, hy - fh * 0.48); ctx.lineTo(hx - fw * 0.1, hy - fh * 0.3); ctx.lineTo(hx - fw * 0.45, hy - fh * 0.5); ctx.lineTo(hx - fw * 0.85, hy - fh * 0.3); ctx.lineTo(hx - fw * 0.95, hy - fh * 0.0); ctx.closePath(); ctx.fill(); ctx.stroke();
    } else if (hs === "spiky") {
      ctx.beginPath(); ctx.moveTo(hx - fw * 1.12, hy - fh * 0.05);
      const pts = [[-1.25, -0.75], [-0.95, -1.0], [-0.95, -1.45], [-0.45, -1.15], [-0.25, -1.6], [0.15, -1.2], [0.55, -1.55], [0.7, -1.05], [1.25, -1.2], [1.05, -0.65], [1.35, -0.35], [1.0, -0.4], [0.75, -0.3], [0.5, -0.55], [0.25, -0.25], [0.0, -0.55], [-0.3, -0.3], [-0.55, -0.55], [-0.85, -0.25]];
      for (const [px, py] of pts) ctx.lineTo(hx + fw * px, hy + fh * py); ctx.lineTo(hx - fw * 1.0, hy + fh * 0.05); ctx.closePath(); ctx.fill(); ctx.stroke();
    } else if (hs === "long" || hs === "tied") {
      ctx.beginPath(); crown(); ctx.quadraticCurveTo(hx + fw * 0.95, hy - fh * 0.2, hx + fw * 0.5, hy - fh * 0.42); ctx.quadraticCurveTo(hx + fw * 0.2, hy - fh * 0.25, hx - fw * 0.05, hy - fh * 0.5); ctx.quadraticCurveTo(hx - fw * 0.55, hy - fh * 0.25, hx - fw * 0.95, hy + fh * 0.1); ctx.closePath(); ctx.fill(); ctx.stroke();
      if (hs === "long") { ctx.beginPath(); ctx.moveTo(hx + fw * 0.95, hy - fh * 0.3); ctx.quadraticCurveTo(hx + fw * 1.3, hy + fh * 0.6, hx + fw * 1.0, hy + fh * 1.4); ctx.quadraticCurveTo(hx + fw * 0.8, hy + fh * 0.6, hx + fw * 0.78, hy - fh * 0.1); ctx.closePath(); ctx.fill(); ctx.stroke(); }
    } else if (hs === "bald") {
      ctx.fillStyle = "rgba(255,255,255,0.25)"; ctx.beginPath(); ctx.ellipse(hx + fw * 0.2, hy - fh * 0.78, fw * 0.35, fh * 0.12, -0.2, 0, Math.PI * 2); ctx.fill();
    } else if (hs === "helmet") {
      const hc = acc; ctx.fillStyle = lighten(hc, 0.1); ctx.strokeStyle = line;
      ctx.beginPath(); ctx.moveTo(hx - fw * 1.2, hy + fh * 0.2); ctx.bezierCurveTo(hx - fw * 1.35, hy - fh * 1.3, hx + fw * 1.35, hy - fh * 1.35, hx + fw * 1.2, hy + fh * 0.1); ctx.lineTo(hx + fw * 1.05, hy - fh * 0.3); ctx.lineTo(hx - fw * 0.95, hy - fh * 0.3); ctx.closePath(); ctx.fill(); ctx.stroke();
      ctx.fillStyle = "rgba(20,40,52,0.85)"; rr(ctx, hx - fw * 0.95, hy - fh * 0.42, fw * 2.0, fh * 0.2, 3 * u); ctx.fill();
    } else if (hs === "hood") {
      ctx.fillStyle = coat; ctx.strokeStyle = line; ctx.beginPath(); ctx.moveTo(hx - fw * 1.25, hy + fh * 0.9); ctx.bezierCurveTo(hx - fw * 1.55, hy - fh * 1.45, hx + fw * 1.55, hy - fh * 1.45, hx + fw * 1.25, hy + fh * 0.9); ctx.lineTo(hx + fw * 1.02, hy + fh * 0.5); ctx.bezierCurveTo(hx + fw * 1.15, hy - fh * 0.95, hx - fw * 1.15, hy - fh * 0.95, hx - fw * 1.02, hy + fh * 0.5); ctx.closePath(); ctx.fill(); ctx.stroke();
    }
    if (!["bald", "helmet", "hood"].includes(hs)) { ctx.strokeStyle = "rgba(255,255,255,0.28)"; ctx.lineWidth = 2.2 * u; ctx.beginPath(); ctx.arc(hx + fw * 0.1, hy - fh * 0.3, fw * 0.75, Math.PI * 1.15, Math.PI * 1.5); ctx.stroke(); }
    if (hs === "grey") { ctx.strokeStyle = "rgba(255,255,255,0.35)"; ctx.lineWidth = 1 * u; ctx.beginPath(); ctx.moveTo(hx - fw * 0.6, hy - fh * 0.85); ctx.quadraticCurveTo(hx, hy - fh * 1.0, hx + fw * 0.6, hy - fh * 0.8); ctx.stroke(); }
    if (s.cap) { ctx.fillStyle = acc; ctx.strokeStyle = line; ctx.beginPath(); ctx.moveTo(hx - fw * 1.15, hy - fh * 0.35); ctx.bezierCurveTo(hx - fw * 1.1, hy - fh * 1.3, hx + fw * 1.1, hy - fh * 1.3, hx + fw * 1.15, hy - fh * 0.4); ctx.closePath(); ctx.fill(); ctx.stroke(); ctx.fillStyle = darken(acc, 0.25); ctx.beginPath(); ctx.moveTo(hx - fw * 0.2, hy - fh * 0.42); ctx.quadraticCurveTo(hx + fw * 1.3, hy - fh * 0.55, hx + fw * 1.75, hy - fh * 0.3); ctx.quadraticCurveTo(hx + fw * 1.0, hy - fh * 0.25, hx - fw * 0.2, hy - fh * 0.3); ctx.closePath(); ctx.fill(); ctx.stroke(); }
    if (s.goggles && hs !== "helmet") { ctx.strokeStyle = "#4a3a22"; ctx.lineWidth = 3 * u; ctx.beginPath(); ctx.moveTo(hx - fw * 1.1, hy - fh * 0.62); ctx.lineTo(hx + fw * 1.1, hy - fh * 0.66); ctx.stroke(); for (const gx of [-0.4, 0.42]) { ctx.fillStyle = "#8a6a3a"; ctx.beginPath(); ctx.ellipse(hx + fw * gx, hy - fh * 0.66, fw * 0.3, fh * 0.17, 0, 0, Math.PI * 2); ctx.fill(); ctx.stroke(); const lg = ctx.createLinearGradient(0, hy - fh * 0.8, 0, hy - fh * 0.5); lg.addColorStop(0, "#d8f0f8"); lg.addColorStop(1, "#6a9ab0"); ctx.fillStyle = lg; ctx.beginPath(); ctx.ellipse(hx + fw * gx, hy - fh * 0.66, fw * 0.21, fh * 0.11, 0, 0, Math.PI * 2); ctx.fill(); } }
    if (s.glasses && hs !== "helmet") { ctx.strokeStyle = "#2a2a30"; ctx.lineWidth = 1.6 * u; for (const [ex, sc] of [[eL, 0.86], [eR, 1]]) { rr(ctx, ex - ew * sc * 1.25, eyY - eh * 1.25, ew * sc * 2.5, eh * 2.4, 3 * u); ctx.stroke(); } ctx.beginPath(); ctx.moveTo(eL + ew * 1.05, eyY - eh * 0.4); ctx.lineTo(eR - ew * 1.2, eyY - eh * 0.4); ctx.stroke(); }
    if (s.augmented) { ctx.strokeStyle = "#38e0ff"; ctx.lineWidth = 1.4 * u; ctx.beginPath(); ctx.moveTo(hx - fw * 0.95, hy - fh * 0.1); ctx.lineTo(hx - fw * 0.75, hy + fh * 0.1); ctx.lineTo(hx - fw * 0.78, hy + fh * 0.35); ctx.stroke(); ctx.fillStyle = "#9ff4ff"; ctx.beginPath(); ctx.arc(hx - fw * 0.78, hy + fh * 0.35, 1.6 * u, 0, Math.PI * 2); ctx.fill(); }
  }

  function drawRobot(ctx, s, u, o) {
    const b = s.coat || "#9aa4ae", acc = s.accent || "#38e0ff", line = "#1c2228";
    ctx.strokeStyle = line; ctx.lineWidth = 1.8 * u;
    const g = ctx.createLinearGradient(-30 * u, -90 * u, 30 * u, -20 * u); g.addColorStop(0, lighten(b, 0.25)); g.addColorStop(1, darken(b, 0.2));
    ctx.fillStyle = darken(b, 0.15); rr(ctx, -34 * u, -24 * u, 68 * u, 26 * u, 8 * u); ctx.fill(); ctx.stroke();
    ctx.fillStyle = g; rr(ctx, -30 * u, -86 * u, 60 * u, 56 * u, 14 * u); ctx.fill(); ctx.stroke();
    ctx.fillStyle = "#121820"; rr(ctx, -22 * u, -74 * u, 44 * u, 28 * u, 8 * u); ctx.fill();
    const ex = 2 * u, ey = -60 * u, er = o.blink ? 2 * u : 9 * u;
    const eg = ctx.createRadialGradient(ex, ey, 0, ex, ey, 14 * u); eg.addColorStop(0, "#ffffff"); eg.addColorStop(0.35, acc); eg.addColorStop(1, "rgba(0,0,0,0)");
    ctx.fillStyle = eg; ctx.beginPath(); ctx.ellipse(ex, ey, 14 * u, o.blink ? 3 * u : 14 * u, 0, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = "#ffffff"; ctx.beginPath(); ctx.ellipse(ex, ey, er * 0.45, er * 0.45, 0, 0, Math.PI * 2); ctx.fill();
    ctx.strokeStyle = line; ctx.beginPath(); ctx.moveTo(0, -86 * u); ctx.lineTo(0, -98 * u); ctx.stroke(); ctx.fillStyle = acc; ctx.beginPath(); ctx.arc(0, -100 * u, 3.5 * u, 0, Math.PI * 2); ctx.fill();
    if ((o.mouth || 0) > 0.15) { ctx.fillStyle = acc; for (let k = 0; k < 3; k++) ctx.fillRect(-10 * u + k * 8 * u, -42 * u, 5 * u, 3 * u); }
  }
  function drawAvatar(ctx, s, u, o) {
    const acc = s.accent || "#38e0ff"; const t = o.time || 0;
    ctx.save(); ctx.translate(0, -58 * u);
    const glow = ctx.createRadialGradient(0, 0, 0, 0, 0, 52 * u); glow.addColorStop(0, "rgba(120,240,255,0.35)"); glow.addColorStop(1, "rgba(0,0,0,0)"); ctx.fillStyle = glow; ctx.beginPath(); ctx.arc(0, 0, 52 * u, 0, Math.PI * 2); ctx.fill();
    ctx.strokeStyle = acc; ctx.lineWidth = 3 * u; ctx.beginPath(); ctx.arc(0, 0, 36 * u, 0, Math.PI * 2); ctx.stroke();
    ctx.lineWidth = 1.2 * u; for (let k = 0; k < 24; k++) { const a = k / 24 * Math.PI * 2 + t / 2400; ctx.beginPath(); ctx.moveTo(Math.cos(a) * 30 * u, Math.sin(a) * 30 * u); ctx.lineTo(Math.cos(a) * 33 * u, Math.sin(a) * 33 * u); ctx.stroke(); }
    ctx.fillStyle = "#e8ffff"; ctx.beginPath(); ctx.ellipse(0, 0, 18 * u, o.blink ? 2 * u : 11 * u, 0, 0, Math.PI * 2); ctx.fill();
    if (!o.blink) { const ig = ctx.createRadialGradient(2 * u, -1 * u, 0, 0, 0, 9 * u); ig.addColorStop(0, "#ffffff"); ig.addColorStop(0.4, acc); ig.addColorStop(1, "#0a5a70"); ctx.fillStyle = ig; ctx.beginPath(); ctx.arc(0, 0, 8 * u, 0, Math.PI * 2); ctx.fill(); ctx.fillStyle = "#04121a"; ctx.beginPath(); ctx.arc(0, 0, 3 * u, 0, Math.PI * 2); ctx.fill(); }
    ctx.restore();
  }

  window.Busts = { draw };
})();
