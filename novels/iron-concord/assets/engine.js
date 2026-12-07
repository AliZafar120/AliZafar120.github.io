/* Iron Concord scene engine.
 * A small RPG-Maker-style stage: 20x12 tiles of 16px, everything drawn in code.
 * Public API: window.Stage = { create(canvas, overlay, chars) } -> stage
 *   stage.setScene(sceneSpec)            build map + cast
 *   stage.run(cmds, {instant})            run a paragraph's commands, returns a promise
 *   stage.cancel()                        abort running commands
 *   stage.setSpeed(x)
 */
(function () {
  "use strict";
  const T = 16, W = 20, H = 12, PW = W * T, PH = H * T;

  /* ---------- palettes ---------- */
  const CITY = {
    "vel-arcadia": { name: "Vel Arcadia", ground: "#d9dcd6", ground2: "#c9cdc5", wall: "#eef1ec", wallDark: "#b9c2c0", roof: "#5aa3a0", accent: "#38c6c0", window: "#9fe8ff", grass: "#6cb56a", water: "#3f8fbf", dirt: "#b49a76" },
    "ironmere":    { name: "Ironmere",    ground: "#6b5a4e", ground2: "#5d4d42", wall: "#8a5a3c", wallDark: "#5a3a28", roof: "#3c2a22", accent: "#ff8a3a", window: "#ffc36b", grass: "#5e6b3c", water: "#3b4a52", dirt: "#7a5f44" },
    "saltreach":   { name: "Saltreach",   ground: "#8e9aa3", ground2: "#7f8b94", wall: "#c3ccd2", wallDark: "#6f7d88", roof: "#2f4a63", accent: "#f2c14e", window: "#cfe6ff", grass: "#5f8a6a", water: "#2d6d9c", dirt: "#9c8f7a" },
    "greywater":   { name: "Greywater",   ground: "#5f6b6a", ground2: "#55605f", wall: "#7b8a86", wallDark: "#46524f", roof: "#2c3836", accent: "#9be3c4", window: "#d8f3e2", grass: "#4f6f52", water: "#36575a", dirt: "#6b6a5a" },
    "sunder":      { name: "Sunder",      ground: "#d2a86a", ground2: "#c39a5e", wall: "#b07a4a", wallDark: "#7c5232", roof: "#6a3f25", accent: "#e8553a", window: "#ffe0a0", grass: "#9a9a52", water: "#4a8aa0", dirt: "#c08f58" },
    "hollowmarch": { name: "Hollowmarch", ground: "#e6eef3", ground2: "#d4e0e8", wall: "#7e8c99", wallDark: "#4d5a66", roof: "#33404c", accent: "#6fb7ff", window: "#ffe9b0", grass: "#8fb0a0", water: "#5d88a8", dirt: "#9aa4ac" },
    "fringe":      { name: "The Fringe",  ground: "#8a7d62", ground2: "#7b6f56", wall: "#6e6a60", wallDark: "#4a463e", roof: "#5b4a3a", accent: "#e0603a", window: "#ffcf80", grass: "#6e7a44", water: "#4a5a4c", dirt: "#8f7a58" },
    "concord-core":{ name: "Concord Core", ground: "#10161e", ground2: "#141c26", wall: "#1c2836", wallDark: "#0c1118", roof: "#0a0f15", accent: "#38e0ff", window: "#38e0ff", grass: "#1f3a3a", water: "#0e3a52", dirt: "#202a33" },
  };
  const TYPES = ["plaza", "street", "garden", "slum", "foundry", "harbor", "council", "control", "barracks", "home", "wall", "battlefield", "wasteland", "tunnel", "rooftop", "camp", "snowfield", "core", "train", "market", "prison", "academy"];

  /* ---------- helpers ---------- */
  function rng(seed) { let s = 0; for (let i = 0; i < seed.length; i++) s = (s * 31 + seed.charCodeAt(i)) >>> 0; return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; }; }
  function shade(hex, f) { const n = parseInt(hex.slice(1), 16); let r = n >> 16, g = (n >> 8) & 255, b = n & 255; r = Math.max(0, Math.min(255, Math.round(r * f))); g = Math.max(0, Math.min(255, Math.round(g * f))); b = Math.max(0, Math.min(255, Math.round(b * f))); return "#" + ((1 << 24) | (r << 16) | (g << 8) | b).toString(16).slice(1); }
  function px(c, x, y, w, h, col) { c.fillStyle = col; c.fillRect(x | 0, y | 0, w, h); }

  /* ---------- tiles ---------- */
  const TILE = {
    floor(c, x, y, p, r, kind) {
      const base = { stone: p.ground, plate: shade(p.ground, 0.9), dirt: p.dirt, sand: p.dirt, snow: "#eef4f8", grass: p.grass, wood: "#8a6a48", marble: shade(p.wall, 0.97), road: shade(p.ground, 0.62), circuit: p.ground, deck: "#7a6248" }[kind] || p.ground;
      const tx = x / T, ty = y / T;
      px(c, x, y, T, T, base);
      if (kind === "stone" || kind === "marble") {
        // large slabs: 2x1 tiles, staggered rows, faint broken joints
        const joint = shade(base, kind === "marble" ? 0.965 : 0.91);
        if (ty % 2 === 0) px(c, x + 1, y, T - 2, 1, joint);
        if (((tx + ((ty >> 1) % 2)) % 2 === 0) && r() < (kind === "marble" ? 0.35 : (ty % 2 === 0 ? 0.9 : 0.6))) px(c, x, y + 1, 1, T - 2, joint);
        if (r() < 0.35) px(c, x + 2 + r() * 10, y + 3 + r() * 9, 3, 1, shade(base, 0.94));
        if (r() < 0.25) px(c, x + 3 + r() * 9, y + 3 + r() * 9, 2, 2, shade(base, 1.04));
        if (kind === "marble" && r() < 0.3) { const vx = x + r() * 12; for (let k = 0; k < 6; k++) px(c, vx + k, y + 4 + k + (k % 2), 1, 1, shade(base, 0.9)); }
      }
      else if (kind === "plate") { px(c, x, y, T, 1, shade(base, 1.1)); px(c, x, y + 15, T, 1, shade(base, 0.78)); px(c, x + 2, y + 2, 1, 1, shade(base, 0.7)); px(c, x + 13, y + 2, 1, 1, shade(base, 0.7)); px(c, x + 2, y + 13, 1, 1, shade(base, 0.7)); px(c, x + 13, y + 13, 1, 1, shade(base, 0.7)); if (r() < 0.2) px(c, x + 4, y + 6, 6, 2, shade(base, 0.84)); }
      else if (kind === "dirt" || kind === "sand") { if (r() < 0.35) { const bx = x + r() * 9, by = y + r() * 10; px(c, bx + 1, by, 4, 1, shade(base, 0.95)); px(c, bx, by + 1, 6, 2, shade(base, 0.95)); px(c, bx + 1, by + 3, 4, 1, shade(base, 0.95)); } for (let i = 0; i < 4; i++) px(c, x + r() * 15, y + r() * 15, 1, 1, shade(base, 0.75 + r() * 0.45)); if (r() < 0.15) px(c, x + r() * 12, y + r() * 12, 2, 1, "#6a6a5a"); }
      else if (kind === "snow") { for (let i = 0; i < 3; i++) px(c, x + r() * 15, y + r() * 15, 2, 1, "#d6e2ec"); if (r() < 0.2) px(c, x + r() * 10, y + r() * 12, 5, 1, "#ffffff"); }
      else if (kind === "grass") {
        const ramp = [shade(p.grass, 0.72), shade(p.grass, 0.88), shade(p.grass, 1.12), shade(p.grass, 1.28)];
        const n = r() < 0.4 ? 2 : 1;
        for (let k = 0; k < n; k++) { const cx = x + 2 + r() * 10, cy = y + 2 + r() * 10; for (let i = 0; i < 5; i++) px(c, cx + r() * 5, cy + r() * 4, 1, 2, ramp[1 + (i % 3)]); }
        if (r() < 0.12) { const fx = x + 3 + r() * 9, fy = y + 3 + r() * 9; px(c, fx, fy, 1, 1, ["#f2e27a", "#f4f4f4", "#e88aa8"][Math.floor(r() * 3)]); }
        if (r() < 0.25) px(c, x + r() * 12, y + r() * 12, 3, 2, ramp[0]);
      }
      else if (kind === "wood" || kind === "deck") { for (let k = 0; k < 4; k++) px(c, x, y + k * 4 + 3, T, 1, shade(base, 0.8)); px(c, x + ((ty + tx) % 2 ? 5 : 11), y, 1, T, shade(base, 0.72)); if (r() < 0.3) px(c, x + r() * 12, y + 1 + Math.floor(r() * 3) * 4, 2, 1, shade(base, 1.15)); }
      else if (kind === "road") { if (r() < 0.25) px(c, x + r() * 12, y + r() * 12, 3, 2, shade(base, 0.9)); if (r() < 0.1) px(c, x + r() * 10, y + r() * 14, 4, 1, shade(base, 1.15)); }
      else if (kind === "circuit") { px(c, x + 7, y, 1, T, shade(p.accent, 0.35)); px(c, x, y + 7, T, 1, shade(p.accent, 0.35)); if (r() < 0.4) px(c, x + 6, y + 6, 3, 3, shade(p.accent, 0.55)); }
    },
    steps(c, x, y, p) { const b = shade(p.wall, 0.95); for (let k = 0; k < 4; k++) { px(c, x, y + k * 4, T, 4, shade(b, 1 - k * 0.04)); px(c, x, y + k * 4 + 3, T, 1, shade(b, 0.8)); } },
    water(c, x, y, p, r) { px(c, x, y, T, T, p.water); for (let i = 0; i < 3; i++) px(c, x + r() * 12, y + r() * 14, 4, 1, shade(p.water, 1.25)); },
    facade(c, x, y, p, r, night) {
      px(c, x, y, T, T, p.wall); px(c, x, y + 15, T, 1, p.wallDark); px(c, x + 15, y, 1, T, shade(p.wall, 0.9));
      const lit = night ? (r() < 0.55 ? p.window : shade(p.wallDark, 0.8)) : shade(p.window, 0.8);
      px(c, x + 3, y + 4, 4, 5, lit); px(c, x + 9, y + 4, 4, 5, r() < 0.5 ? lit : shade(p.wallDark, 0.9));
      px(c, x + 3, y + 9, 4, 1, p.wallDark); px(c, x + 9, y + 9, 4, 1, p.wallDark);
    },
    roof(c, x, y, p, r) { px(c, x, y, T, T, p.roof); for (let k = 0; k < 4; k++) px(c, x, y + k * 4, T, 1, shade(p.roof, 1.2)); if (r() < 0.2) px(c, x + 6, y + 3, 3, 6, shade(p.roof, 0.7)); },
    door(c, x, y, p) { TILE.facade(c, x, y, p, () => 0.9, false); px(c, x + 4, y + 5, 8, 11, p.wallDark); px(c, x + 5, y + 6, 6, 10, shade(p.accent, 0.6)); },
    wallblock(c, x, y, p) { px(c, x, y, T, T, p.wallDark); for (let k = 0; k < 4; k++) px(c, x + (k % 2 ? 0 : 8), y + k * 4, 8, 1, shade(p.wallDark, 0.75)); px(c, x, y, T, 1, shade(p.wallDark, 1.25)); },
    shack(c, x, y, p, r) { px(c, x, y, T, T, shade(p.wall, 0.9 + r() * 0.2)); px(c, x, y, T, 3, p.roof); for (let k = 0; k < 3; k++) px(c, x + 2 + k * 5, y + 3, 1, 13, shade(p.wall, 0.7)); if (r() < 0.5) px(c, x + 5, y + 7, 5, 4, p.window); },
  };

  /* ---------- buildings (3/4 view volumes) ---------- */
  function drawBuilding(c, b, p, night, seed) {
    const r = rng(seed); const top = b.y - b.h, roofH = b.roof, front = top + roofH;
    const wall = b.tint ? shade(p.wall, b.tint) : p.wall, side = shade(wall, 0.78), dark = p.wallDark;
    // body
    px(c, b.x, front, b.w, b.h - roofH, wall);
    px(c, b.x + b.w - 4, front, 4, b.h - roofH, side);
    px(c, b.x, front, b.w, 1, shade(wall, 1.08));
    // plinth and cornice
    px(c, b.x, b.y - 3, b.w, 3, shade(dark, 1.05));
    px(c, b.x, front + 1, b.w - 4, 2, shade(dark, 0.9));
    // roof cap seen from above
    px(c, b.x - 1, top, b.w + 1, roofH, p.roof);
    for (let k = 2; k < roofH; k += 3) px(c, b.x - 1, top + k, b.w + 1, 1, shade(p.roof, 1.15));
    px(c, b.x - 1, top, b.w + 1, 1, shade(p.roof, 1.35));
    px(c, b.x - 1, front - 1, b.w + 1, 1, shade(p.roof, 0.6));
    if (b.chimney) { px(c, b.x + b.w - 12, top - 6, 5, 7, shade(dark, 0.9)); px(c, b.x + b.w - 13, top - 7, 7, 2, shade(dark, 1.1)); }
    if (b.antenna) { px(c, b.x + 6, top - 10, 1, 10, "#6a7076"); px(c, b.x + 4, top - 8, 5, 1, "#6a7076"); }
    // windows in a regular grid; lit state is stable per window
    const rows = Math.max(1, Math.floor((b.h - roofH - 14) / 11)), cols = Math.max(1, Math.floor((b.w - 10) / 10));
    const gx = b.x + Math.floor((b.w - 4 - cols * 10) / 2) + 2;
    for (let j = 0; j < rows; j++) for (let i = 0; i < cols; i++) {
      const wx = gx + i * 10, wy = front + 5 + j * 11;
      if (b.door != null && Math.abs(wx + 3 - b.door) < 8 && j === rows - 1) continue;
      const lit = r() < (night ? 0.55 : 0.15);
      px(c, wx - 1, wy - 1, 7, 8, shade(dark, 0.85));
      px(c, wx, wy, 5, 6, lit ? p.window : shade(p.window, night ? 0.35 : 0.7));
      px(c, wx, wy, 5, 1, shade(p.window, night && !lit ? 0.25 : 0.95));
      px(c, wx + 2, wy, 1, 6, shade(dark, 0.9));
      px(c, wx - 1, wy + 7, 7, 1, shade(wall, 1.12));
    }
    if (b.door != null) {
      const dx = Math.round(b.door - 5);
      px(c, dx - 1, b.y - 15, 12, 13, shade(dark, 0.8));
      px(c, dx, b.y - 14, 10, 12, shade(p.accent, 0.55));
      px(c, dx + 4, b.y - 14, 1, 12, shade(p.accent, 0.4));
      if (b.awning) { px(c, dx - 4, b.y - 19, 18, 4, p.accent); for (let k = 0; k < 18; k += 4) px(c, dx - 4 + k, b.y - 19, 2, 4, shade(p.accent, 1.3)); }
    }
    if (b.columns) for (let k = 0; k < b.columns; k++) { const cx = b.x + 6 + Math.round(k * (b.w - 16) / Math.max(1, b.columns - 1)); px(c, cx, front + 3, 4, b.h - roofH - 6, shade(wall, 1.06)); px(c, cx + 3, front + 3, 1, b.h - roofH - 6, shade(wall, 0.82)); }
  }
  function paintSky(c, p, city, time, y0, y1) {
    const sky = { dawn: ["#f2b48a", "#f7d6b0"], day: city === "hollowmarch" ? ["#b9cbd8", "#dde8ef"] : ["#8fc3e6", "#c8e4f2"], dusk: ["#5a4a7a", "#c07a6a"], night: ["#0c1430", "#1c2850"] }[time] || ["#8fc3e6", "#c8e4f2"];
    if (city === "concord-core") { px(c, 0, y0, PW, y1 - y0, "#05080c"); return; }
    const h = y1 - y0; for (let k = 0; k < h; k += 2) px(c, 0, y0 + k, PW, 2, k < h / 2 ? sky[0] : sky[1]);
    const r = rng(city + "#sky"); const far = shade(p.wallDark, time === "night" ? 0.6 : 1.25);
    for (let x = -8; x < PW; x += 10 + Math.floor(r() * 12)) {
      const bh = 6 + Math.floor(r() * (city === "vel-arcadia" ? 26 : 16)), bw = 8 + Math.floor(r() * 10);
      px(c, x, y1 - bh, bw, bh, far);
      if (city === "ironmere" && r() < 0.5) px(c, x + 2, y1 - bh - 9, 3, 9, far);
      if (city === "saltreach" && r() < 0.3) { px(c, x + 3, y1 - bh - 12, 1, 12, far); px(c, x + 3, y1 - bh - 12, 9, 1, far); }
      if (city === "vel-arcadia" && r() < 0.3) px(c, x + Math.floor(bw / 2) - 1, y1 - bh - 6, 2, 6, far);
      if (time === "night") { const wr = rng(city + "#win:" + x); if (wr() < 0.6) px(c, x + 2 + Math.floor(wr() * (bw - 4)), y1 - bh + 3 + Math.floor(wr() * Math.max(1, bh - 5)), 1, 1, p.window); }
    }
    if (time === "night") { const sr = rng(city + "#stars"); for (let i = 0; i < 30; i++) px(c, Math.floor(sr() * PW), y0 + Math.floor(sr() * (h * 0.6)), 1, 1, "#dfe8ff"); }
  }

  /* ---------- props (standing props are depth-sorted with actors; flat ones go on the ground layer) ---------- */
  const FLAT_PROPS = { crater: 1, rubble: 1, rail: 1, bed: 1, corenode: 1 };
  const PROP = {
    lamp(c, x, y, p) { px(c, x + 7, y - 4, 2, 19, "#3a3f44"); px(c, x + 8, y - 4, 1, 19, "#555c63"); px(c, x + 4, y - 8, 8, 4, "#2c3034"); px(c, x + 5, y - 5, 6, 2, p.window); px(c, x + 5, y + 14, 6, 2, "#2c3034"); },
    crate(c, x, y) { px(c, x + 2, y + 4, 12, 11, "#9a7446"); px(c, x + 2, y + 4, 12, 1, "#c09160"); px(c, x + 2, y + 9, 12, 1, "#6e5232"); px(c, x + 7, y + 4, 1, 11, "#6e5232"); },
    barrel(c, x, y) { px(c, x + 4, y + 4, 8, 11, "#6a7a5a"); px(c, x + 4, y + 6, 8, 1, "#45503a"); px(c, x + 4, y + 12, 8, 1, "#45503a"); px(c, x + 5, y + 4, 6, 1, "#8a9a76"); },
    tree(c, x, y, p, r) {
      const g0 = shade(p.grass, 0.62), g1 = shade(p.grass, 0.82), g2 = shade(p.grass, 1.02), g3 = shade(p.grass, 1.2);
      px(c, x + 3, y + 13, 11, 3, "rgba(0,0,0,0.18)");
      px(c, x + 7, y + 5, 3, 11, "#5a3f28"); px(c, x + 7, y + 5, 1, 11, "#7a5838");
      px(c, x - 2, y - 6, 20, 13, g0); px(c, x, y - 10, 16, 18, g0);
      px(c, x - 1, y - 8, 18, 12, g1); px(c, x + 2, y - 11, 12, 6, g1);
      px(c, x + 1, y - 9, 9, 7, g2); px(c, x + 3, y - 11, 6, 3, g2);
      px(c, x + 3, y - 9, 3, 2, g3); px(c, x + 10, y - 5, 3, 2, g3); px(c, x - 1, y - 3, 2, 2, g2);
    },
    pine(c, x, y) {
      px(c, x + 2, y + 13, 12, 3, "rgba(0,0,0,0.18)"); px(c, x + 7, y + 11, 2, 5, "#4a3626");
      const cols = ["#2f5a48", "#2a5242", "#244a3c", "#1f4234"];
      for (let k = 0; k < 4; k++) { const w = 4 + k * 4, yy = y - 12 + k * 6; px(c, x + 8 - w / 2, yy, w, 6, cols[k]); px(c, x + 8 - w / 2, yy, 2, 6, shade(cols[k], 1.25)); px(c, x + 8 - w / 2 + 1, yy, w - 2, 1, "#f2f6f8"); }
    },
    terminal(c, x, y, p) { px(c, x + 2, y + 3, 12, 12, "#2a333c"); px(c, x + 3, y + 4, 10, 6, shade(p.accent, 0.8)); px(c, x + 4, y + 5, 6, 1, "#e8ffff"); px(c, x + 4, y + 7, 4, 1, "#e8ffff"); px(c, x + 4, y + 12, 8, 1, "#11171c"); },
    pipe(c, x, y) { px(c, x, y + 5, T, 6, "#7a7f84"); px(c, x, y + 5, T, 1, "#a8adb2"); px(c, x, y + 10, T, 1, "#4a4f54"); px(c, x + 12, y + 4, 3, 8, "#5e6368"); },
    furnace(c, x, y) { px(c, x + 1, y + 1, 14, 15, "#3a3330"); px(c, x + 3, y + 6, 10, 8, "#ff7a2a"); px(c, x + 4, y + 8, 8, 5, "#ffd05a"); px(c, x + 1, y + 1, 14, 2, "#55493f"); },
    crane(c, x, y, p) { px(c, x + 7, y, 2, T, p.accent); px(c, x + 3, y + 2, 10, 2, p.accent); px(c, x + 3, y + 4, 1, 6, "#333"); px(c, x + 2, y + 10, 3, 2, "#333"); },
    banner(c, x, y, p) { px(c, x + 7, y, 1, T, "#555"); px(c, x + 3, y + 1, 9, 10, p.accent); px(c, x + 5, y + 4, 5, 4, "#ffffff"); px(c, x + 6, y + 5, 3, 2, p.accent); },
    statue(c, x, y, p) { const st = shade(p.wall, 0.9); px(c, x + 2, y + 10, 12, 6, shade(st, 0.8)); px(c, x + 2, y + 10, 12, 1, shade(st, 1.05)); px(c, x + 5, y - 2, 6, 12, st); px(c, x + 5, y - 2, 2, 12, shade(st, 1.1)); px(c, x + 6, y - 7, 4, 5, shade(st, 1.05)); px(c, x + 10, y - 6, 2, 6, st); px(c, x + 11, y - 9, 1, 4, st); },
    rubble(c, x, y, p, r) { for (let i = 0; i < 6; i++) px(c, x + r() * 12, y + 6 + r() * 8, 3 + r() * 3, 2 + r() * 2, shade(p.wallDark, 0.8 + r() * 0.5)); },
    crater(c, x, y) { const rim = "#6a5a4a", d1 = "#3b332c", d2 = "#241e19"; px(c, x + 4, y + 4, 8, 1, rim); px(c, x + 2, y + 5, 12, 1, rim); px(c, x + 1, y + 6, 14, 6, d1); px(c, x + 2, y + 12, 12, 1, d1); px(c, x + 4, y + 13, 8, 1, shade(rim, 0.9)); px(c, x + 3, y + 7, 10, 4, d2); px(c, x + 5, y + 11, 6, 1, d2); px(c, x + 2, y + 6, 1, 2, "#7a6a58"); },
    wreck(c, x, y) { px(c, x + 1, y + 7, 14, 7, "#4d5258"); px(c, x + 4, y + 3, 7, 5, "#5d636a"); px(c, x + 2, y + 13, 3, 3, "#2a2e32"); px(c, x + 11, y + 13, 3, 3, "#2a2e32"); px(c, x + 6, y + 5, 3, 1, "#ff5a3a"); },
    tent(c, x, y, p) { px(c, x + 1, y + 6, 14, 10, shade(p.dirt, 0.75)); px(c, x + 3, y + 3, 10, 3, shade(p.dirt, 0.85)); px(c, x + 6, y + 9, 4, 7, "#2a241e"); },
    table(c, x, y) { px(c, x, y + 5, T, 6, "#7a5a3a"); px(c, x, y + 5, T, 1, "#a07850"); px(c, x + 1, y + 11, 2, 5, "#5a4028"); px(c, x + 13, y + 11, 2, 5, "#5a4028"); },
    bed(c, x, y) { px(c, x + 1, y + 2, 14, 13, "#6a4a32"); px(c, x + 2, y + 3, 12, 11, "#c8cfd8"); px(c, x + 3, y + 4, 10, 3, "#f2f4f6"); },
    pillar(c, x, y, p) { const w = shade(p.wall, 1.02); px(c, x + 2, y + 13, 12, 3, "rgba(0,0,0,0.15)"); px(c, x + 4, y - 22, 8, 36, w); px(c, x + 4, y - 22, 2, 36, shade(p.wall, 1.1)); px(c, x + 10, y - 22, 2, 36, shade(p.wall, 0.82)); px(c, x + 3, y - 25, 10, 3, shade(p.wall, 0.92)); px(c, x + 2, y - 26, 12, 1, shade(p.wall, 1.1)); px(c, x + 3, y + 12, 10, 3, shade(p.wall, 0.88)); for (let k = 0; k < 3; k++) px(c, x + 6 + k * 2, y - 20, 1, 32, shade(w, 0.93)); },
    screen(c, x, y, p) { px(c, x, y + 1, T, 11, "#0a1218"); px(c, x + 1, y + 2, 14, 9, shade(p.accent, 0.45)); px(c, x + 3, y + 4, 10, 1, p.accent); px(c, x + 3, y + 7, 6, 1, p.accent); },
    rail(c, x, y) { px(c, x, y + 4, T, 2, "#8a8f94"); px(c, x, y + 10, T, 2, "#8a8f94"); for (let k = 0; k < 4; k++) px(c, x + k * 4 + 1, y + 3, 2, 10, "#5a4632"); },
    fence(c, x, y) { px(c, x, y + 6, T, 1, "#7a7f84"); px(c, x, y + 10, T, 1, "#7a7f84"); for (let k = 0; k < 4; k++) px(c, x + k * 4 + 1, y + 4, 1, 10, "#5a5f64"); },
    rock(c, x, y, p) { px(c, x + 3, y + 7, 10, 8, shade(p.wallDark, 1.1)); px(c, x + 5, y + 5, 6, 3, shade(p.wallDark, 1.25)); px(c, x + 3, y + 14, 10, 1, shade(p.wallDark, 0.7)); },
    stall(c, x, y, p) { px(c, x + 1, y + 8, 14, 7, "#7a5a3a"); px(c, x, y + 2, T, 5, p.accent); for (let k = 0; k < 4; k++) px(c, x + k * 4, y + 2, 2, 5, "#ffffff"); px(c, x + 3, y + 9, 3, 2, "#e0503a"); px(c, x + 8, y + 9, 3, 2, "#e8c04a"); },
    bars(c, x, y) { for (let k = 0; k < 5; k++) px(c, x + k * 3 + 1, y, 1, T, "#8a9096"); px(c, x, y + 1, T, 1, "#6a7076"); px(c, x, y + 14, T, 1, "#6a7076"); },
    corenode(c, x, y, p) { px(c, x + 3, y + 3, 10, 10, "#0e2230"); px(c, x + 5, y + 5, 6, 6, p.accent); px(c, x + 7, y + 7, 2, 2, "#ffffff"); },
    railcar(c, x, y, p) { px(c, x, y + 2, T, 12, shade(p.wall, 0.85)); px(c, x + 2, y + 4, 5, 4, p.window); px(c, x + 9, y + 4, 5, 4, p.window); px(c, x, y + 14, T, 2, "#333"); },
    desk(c, x, y) { px(c, x, y + 6, T, 5, "#5a6068"); px(c, x, y + 6, T, 1, "#7a828c"); px(c, x + 2, y + 11, 2, 5, "#3a3f44"); px(c, x + 12, y + 11, 2, 5, "#3a3f44"); },
  };
  const ANIM_PROPS = { fire: true, holo: true };

  /* ---------- map generators: return {tiles[y][x] = [tileFn, kind], props:[{t,x,y}], anim:[], glows:[]} ---------- */
  function genMap(loc, time) {
    const [city, type] = loc.split("/"); const p = CITY[city] || CITY["vel-arcadia"]; const r = rng(loc);
    const g = Array.from({ length: H }, () => Array.from({ length: W }, () => ["floor", "stone"]));
    const props = [], anim = [], glows = [], buildings = []; let skyBand = 0;
    const fill = (x0, y0, x1, y1, t) => { for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) if (g[y] && g[y][x]) g[y][x] = t; };
    const prop = (t, x, y) => { props.push({ t, x, y }); if (t === "lamp" || t === "furnace" || t === "terminal" || t === "screen" || t === "corenode") glows.push({ x: x * T + 8, y: y * T + (t === "lamp" ? -4 : 8), r: t === "lamp" ? 30 : 20, col: t === "furnace" ? "#ff8a3a" : (t === "lamp" ? p.window : p.accent) }); };
    const fire = (x, y) => { anim.push({ t: "fire", x, y }); glows.push({ x: x * T + 8, y: y * T + 10, r: 30, col: "#ff8a3a" }); };
    // A row of building volumes standing on row y1; the band above shows sky and a distant skyline.
    const facadeRow = (y0, y1, opts) => {
      opts = opts || {}; fill(0, y0, W - 1, y1, ["floor", "skyfloor"]); skyBand = Math.max(skyBand, (y1 + 1) * T);
      const base = (y1 + 1) * T, maxH = (y1 - y0 + 1) * T;
      for (let x = 0; x < PW;) {
        const w = Math.min(PW - x, (3 + Math.floor(r() * 3)) * 16);
        const h = Math.max(22, Math.min(maxH - 4, 34 + Math.floor(r() * 3) * 6));
        buildings.push({ x, y: base, w: w - (x + w >= PW ? 0 : 3), h, roof: 6 + Math.floor(r() * 3), door: r() < 0.7 ? x + Math.floor(w / 2) : null, awning: opts.shops && r() < 0.6, chimney: r() < (city === "ironmere" || city === "fringe" ? 0.7 : 0.25), antenna: r() < 0.2, tint: 0.94 + r() * 0.1 });
        x += w;
      }
    };
    const backRoofs = (y0, y1) => { fill(0, y0, W - 1, y1, ["roof"]); };
    const floorKind = city === "hollowmarch" ? "snow" : city === "sunder" ? "sand" : city === "fringe" ? "dirt" : city === "concord-core" ? "circuit" : "stone";
    fill(0, 0, W - 1, H - 1, ["floor", floorKind]);
    switch (type) {
      case "plaza": facadeRow(0, 2, { shops: true }); prop("statue", 9, 3); prop("statue", 10, 3); for (let x = 2; x < W; x += 5) { prop("lamp", x, 4); prop("lamp", x, 10); } prop("banner", 6, 3); prop("banner", 13, 3); break;
      case "street": facadeRow(0, 2, { shops: true }); fill(0, 6, W - 1, 8, ["floor", "road"]); backRoofs(10, 11); for (let x = 1; x < W; x += 6) prop("lamp", x, 4); prop("crate", 16, 9); prop("barrel", 3, 9); break;
      case "garden": fill(0, 0, W - 1, H - 1, ["floor", "grass"]); fill(0, 6, W - 1, 6, ["floor", "stone"]); fill(9, 0, 10, H - 1, ["floor", "stone"]); for (let i = 0; i < 9; i++) { const x = Math.floor(r() * W), y = Math.floor(r() * H); if (g[y][x][1] === "grass" && (y < 4 || y > 8)) prop("tree", x, y); } prop("statue", 9, 5); prop("lamp", 8, 4); prop("lamp", 11, 8); break;
      case "slum": fill(0, 0, W - 1, H - 1, ["floor", "dirt"]); for (let x = 0; x < W; x++) { if (r() < 0.7) g[0][x] = ["shack"]; if (r() < 0.5) g[1][x] = ["shack"]; if (r() < 0.4) g[11][x] = ["shack"]; } for (let i = 0; i < 6; i++) prop(r() < 0.5 ? "barrel" : "crate", Math.floor(r() * W), 2 + Math.floor(r() * 2)); fire(4, 9); fire(15, 3); prop("fence", 10, 10); prop("fence", 11, 10); break;
      case "foundry": fill(0, 0, W - 1, H - 1, ["floor", "plate"]); fill(0, 0, W - 1, 1, ["wallblock"]); for (let x = 0; x < W; x++) prop("pipe", x, 2); prop("furnace", 3, 3); prop("furnace", 8, 3); prop("furnace", 14, 3); prop("crate", 17, 9); prop("crate", 18, 9); prop("barrel", 1, 10); break;
      case "harbor": facadeRow(0, 1); fill(0, 9, W - 1, H - 1, ["water"]); fill(0, 6, W - 1, 8, ["floor", "deck"]); prop("crane", 3, 2); prop("crane", 15, 2); for (let i = 0; i < 5; i++) prop("crate", 6 + i * 2, 3 + (i % 2)); prop("lamp", 1, 5); prop("lamp", 18, 5); break;
      case "council": fill(0, 0, W - 1, H - 1, ["floor", "marble"]); fill(0, 0, W - 1, 1, ["wallblock"]); for (let y = 2; y < H; y += 3) { prop("pillar", 1, y); prop("pillar", 18, y); } for (let x = 6; x <= 13; x++) prop("table", x, 3); prop("banner", 9, 1); prop("banner", 10, 1); break;
      case "control": fill(0, 0, W - 1, H - 1, ["floor", "plate"]); fill(0, 0, W - 1, 0, ["wallblock"]); for (let x = 2; x < 18; x++) prop(x >= 8 && x <= 11 ? "screen" : "terminal", x, 1); for (let x = 3; x < 17; x += 3) prop("desk", x, 5); anim.push({ t: "holo", x: 10, y: 3 }); break;
      case "barracks": fill(0, 0, W - 1, H - 1, ["floor", "wood"]); fill(0, 0, W - 1, 1, ["wallblock"]); for (let x = 1; x < W; x += 3) prop("bed", x, 2); prop("table", 9, 8); prop("table", 10, 8); prop("crate", 18, 10); break;
      case "home": fill(0, 0, W - 1, H - 1, ["floor", "wood"]); fill(0, 0, W - 1, 1, ["wallblock"]); fill(0, 0, 0, H - 1, ["wallblock"]); fill(W - 1, 0, W - 1, H - 1, ["wallblock"]); prop("bed", 2, 2); prop("table", 9, 5); prop("table", 10, 5); prop("lamp", 13, 2); prop("crate", 17, 9); break;
      case "wall": fill(0, 0, W - 1, 3, ["wallblock"]); g[3][9] = ["floor", "road"]; g[3][10] = ["floor", "road"]; g[2][9] = ["floor", "road"]; g[2][10] = ["floor", "road"]; fill(9, 4, 10, H - 1, ["floor", "road"]); prop("banner", 7, 2); prop("banner", 12, 2); prop("lamp", 6, 4); prop("lamp", 13, 4); prop("fence", 2, 6); prop("fence", 3, 6); prop("fence", 16, 6); prop("fence", 17, 6); break;
      case "battlefield": fill(0, 0, W - 1, H - 1, ["floor", "dirt"]); for (let i = 0; i < 7; i++) prop("crater", Math.floor(r() * W), Math.floor(r() * H)); for (let i = 0; i < 6; i++) prop("rubble", Math.floor(r() * W), Math.floor(r() * H)); prop("wreck", 15, 3); prop("wreck", 4, 9); fire(6, 2); fire(13, 9); break;
      case "wasteland": fill(0, 0, W - 1, H - 1, ["floor", city === "hollowmarch" ? "snow" : "sand"]); for (let i = 0; i < 8; i++) prop("rock", Math.floor(r() * W), Math.floor(r() * H)); prop("rail", 0, 10); for (let x = 1; x < W; x++) prop("rail", x, 10); break;
      case "tunnel": fill(0, 0, W - 1, H - 1, ["floor", "plate"]); fill(0, 0, W - 1, 2, ["wallblock"]); fill(0, 10, W - 1, H - 1, ["wallblock"]); for (let x = 0; x < W; x++) prop("rail", x, 6); for (let x = 2; x < W; x += 6) prop("lamp", x, 3); break;
      case "rooftop": facadeRow(0, 2); fill(0, 3, W - 1, H - 1, ["roof"]); prop("pipe", 2, 5); prop("pipe", 3, 5); prop("crate", 15, 8); prop("terminal", 17, 4); prop("lamp", 8, 3); break;
      case "camp": fill(0, 0, W - 1, H - 1, ["floor", city === "hollowmarch" ? "snow" : "dirt"]); prop("tent", 3, 2); prop("tent", 7, 2); prop("tent", 13, 2); prop("tent", 16, 9); fire(10, 7); prop("crate", 2, 9); prop("barrel", 18, 3); for (let i = 0; i < 4; i++) prop(city === "hollowmarch" ? "pine" : "tree", Math.floor(r() * W), 0); break;
      case "snowfield": fill(0, 0, W - 1, H - 1, ["floor", "snow"]); for (let i = 0; i < 10; i++) { const y = r() < 0.5 ? Math.floor(r() * 3) : 9 + Math.floor(r() * 3); prop("pine", Math.floor(r() * W), y); } prop("rock", 12, 5); break;
      case "core": fill(0, 0, W - 1, H - 1, ["floor", "circuit"]); fill(0, 0, W - 1, 1, ["wallblock"]); prop("corenode", 9, 2); prop("corenode", 10, 2); for (let y = 3; y < H; y += 4) { prop("screen", 1, y); prop("screen", 18, y); } anim.push({ t: "holo", x: 10, y: 4 }); break;
      case "train": facadeRow(0, 3); fill(0, 9, W - 1, 9, ["floor", "plate"]); for (let x = 0; x < W; x++) { prop("rail", x, 10); prop("railcar", x, 10 - 1); } prop("lamp", 3, 4); prop("lamp", 16, 4); prop("banner", 10, 3); break;
      case "market": facadeRow(0, 2, { shops: true }); for (let x = 2; x < 18; x += 3) { prop("stall", x, 4); prop("stall", x, 9); } prop("lamp", 1, 6); prop("lamp", 18, 6); break;
      case "prison": fill(0, 0, W - 1, H - 1, ["floor", "plate"]); fill(0, 0, W - 1, 0, ["wallblock"]); for (let x = 0; x < W; x++) if (x % 4 !== 0) prop("bars", x, 3); prop("terminal", 10, 1); prop("lamp", 2, 1); prop("lamp", 17, 1); break;
      case "academy": {
        fill(0, 0, W - 1, 2, ["floor", "skyfloor"]); skyBand = 48; fill(0, 3, W - 1, H - 1, ["floor", "marble"]);
        // two low wings and a tall central hall with columns, steps and banners
        buildings.push({ x: 0, y: 48, w: 110, h: 36, roof: 7, door: 55, tint: 1, chimney: false });
        buildings.push({ x: 210, y: 48, w: 110, h: 36, roof: 7, door: 265, tint: 1, chimney: false });
        buildings.push({ x: 112, y: 52, w: 96, h: 52, roof: 9, door: 160, columns: 6, tint: 1.03, antenna: true });
        fill(7, 3, 12, 3, ["floor", "steps"]); prop("banner", 6, 3); prop("banner", 13, 3); for (let x = 3; x < 17; x += 4) prop("desk", x, 8); prop("statue", 10, 4); break; }
    }
    return { p, g, props, anim, glows, buildings, skyBand, city, type, cityName: p.name, time };
  }

  /* ---------- sprites ---------- */
  const SKIN = { pale: "#f2d6c0", light: "#e8c2a0", tan: "#c99a6e", brown: "#9a6a44", dark: "#6a4630" };
  // Humans are 16 wide and about 24 tall; feet stay on the tile (y+15) so script coordinates are unchanged.
  // Each pose is drawn once into a small canvas, outlined, and cached.
  const humanCache = new Map(); const specKeys = new WeakMap();
  function paintHuman(c, s, dir, step, blink, breathe) {
    const skin = SKIN[s.skin] || s.skin || SKIN.light, hair = s.hair || "#3a2a20", coat = s.coat || "#4a6a8a", pants = s.pants || "#2a3038", acc = s.accent || "#d0d0d0";
    const small = !!s.small, hs = s.hairStyle || "short", build = s.build || (small ? "small" : "normal");
    const bw = build === "broad" ? 12 : build === "slim" ? 8 : build === "small" ? 8 : 10;
    const L = 8 - bw / 2;
    const headY = (small ? 3 : -6) + breathe + (s.stoop ? 1 : 0), torsoY = (small ? 10 : 2) + breathe, legY = small ? 15 : 11;
    const legH = 16 - legY, shoe = "#1a1a1a";
    if (dir === "left" || dir === "right") { px(c, 6, legY, 2, legH - (step ? 1 : 0), pants); px(c, 8, legY, 2, legH - (step ? 0 : 1), shade(pants, 0.85)); px(c, step ? 5 : 6, 15, 3, 1, shoe); px(c, step ? 8 : 9, 15, 3, 1, shoe); }
    else { px(c, 5, legY, 3, legH - (step ? 1 : 0), pants); px(c, 9, legY, 3, legH - (step ? 0 : 1), pants); px(c, 5, step ? 14 : 15, 3, 1, shoe); px(c, 9, step ? 15 : 14, 3, 1, shoe); }
    const coatBottom = s.coatLong ? 14 : legY + 1;
    px(c, L, torsoY, bw, coatBottom - torsoY, coat);
    px(c, L, torsoY, bw, 1, shade(coat, 1.18));
    px(c, L, torsoY, 1, coatBottom - torsoY, shade(coat, 1.1)); px(c, L + bw - 1, torsoY, 1, coatBottom - torsoY, shade(coat, 0.72));
    if (s.coatLong && dir !== "up") px(c, 7, legY - 1, 2, coatBottom - legY + 1, shade(coat, 0.7));
    if (s.style === "warden") { px(c, L - 1, torsoY, bw + 2, 2, acc); if (dir !== "up") px(c, 7, torsoY + 2, 2, 5, acc); px(c, L, legY - 1, bw, 1, shade(acc, 0.7)); }
    else if (s.style === "rebel") { px(c, L, torsoY, bw, 2, acc); if (dir !== "up") px(c, L + 2, torsoY + 2, 2, 3, acc); }
    else if (dir !== "up") px(c, 7, torsoY + 1, 1, coatBottom - torsoY - 1, shade(coat, 0.78));
    if (s.collar) px(c, L + 1, torsoY - 1, bw - 2, 2, shade(coat, 1.25));
    if (s.belt) { px(c, L, legY - 2, bw, 1, "#3a2a1a"); px(c, L + 2, legY - 2, 2, 2, "#c8a050"); }
    if (s.apron && dir !== "up") px(c, L + 2, torsoY + 3, bw - 4, coatBottom - torsoY - 3, shade(acc, 0.85));
    const ao = step ? 1 : 0, armC = shade(coat, 0.86);
    const armL = small ? 3 : 6;
    if (dir !== "right") { px(c, L - 2, torsoY + 1 + ao, 2, armL, armC); px(c, L - 2, torsoY + 1 + armL + ao, 2, 1, skin); }
    if (dir !== "left") { px(c, L + bw, torsoY + 1 + (1 - ao), 2, armL, armC); px(c, L + bw, torsoY + 1 + armL + (1 - ao), 2, 1, skin); }
    const hx = 4, hy = headY;
    px(c, hx, hy, 8, 8, skin); px(c, hx, hy + 7, 8, 1, shade(skin, 0.85));
    const back = hs === "helmet" ? acc : hs === "hood" ? coat : hs === "bald" ? skin : hs === "grey" ? "#b8bcc0" : hair;
    if (hs === "helmet") { px(c, hx - 1, hy - 1, 10, 5, acc); px(c, hx - 1, hy + 4, 1, 3, acc); px(c, hx + 8, hy + 4, 1, 3, acc); px(c, hx, hy - 1, 8, 1, shade(acc, 1.25)); if (dir !== "up") px(c, hx + 1, hy + 3, 6, 2, "#1c2a34"); }
    else if (hs === "hood") { px(c, hx - 1, hy - 1, 10, 4, coat); px(c, hx - 1, hy + 3, 2, 5, coat); px(c, hx + 7, hy + 3, 2, 5, coat); }
    else if (hs !== "bald") {
      const hc = hs === "grey" ? "#b8bcc0" : hair;
      px(c, hx, hy - 1, 8, 3, hc); px(c, hx + 1, hy - 2, 6, 1, hc); px(c, hx, hy - 1, 8, 1, shade(hc, 1.25));
      if (hs === "short") { px(c, hx - 1, hy, 1, 3, hc); px(c, hx + 8, hy, 1, 3, hc); if (dir === "down") px(c, hx + 1, hy + 2, 3, 1, hc); }
      if (hs === "long") { px(c, hx - 1, hy, 1, 9, hc); px(c, hx + 8, hy, 1, 9, hc); if (dir === "up") px(c, hx, hy, 8, 9, hc); }
      if (hs === "spiky") { for (let k = 0; k < 4; k++) px(c, hx + k * 2, hy - 3 - (k % 2), 1, 2, hc); px(c, hx - 1, hy, 1, 3, hc); px(c, hx + 8, hy, 1, 3, hc); }
      if (hs === "tied") { px(c, hx - 1, hy, 1, 3, hc); px(c, hx + 8, hy, 1, 3, hc); const tx = dir === "left" ? hx + 8 : dir === "right" ? hx - 3 : hx + 3; const ty = dir === "up" || dir === "down" ? hy - 3 : hy + 1; if (dir !== "down") { px(c, tx, ty, 3, 2, hc); px(c, tx + (dir === "left" ? 1 : 0), ty + 2, 2, 5, hc); } else px(c, hx + 2, hy - 3, 4, 2, hc); }
      if (hs === "grey") { px(c, hx - 1, hy, 1, 3, hc); px(c, hx + 8, hy, 1, 3, hc); }
    }
    if (s.cap) { px(c, hx - 1, hy - 2, 10, 3, acc); px(c, dir === "left" ? hx - 3 : hx + 6, hy + 1, 5, 1, shade(acc, 0.8)); }
    if (dir === "up") { px(c, hx, hy, 8, 6, back); }
    else {
      const ey = hy + 4, eye = blink ? shade(skin, 0.7) : "#1a1a22";
      if (dir === "down") { px(c, hx + 1, ey, 2, blink ? 1 : 2, eye); px(c, hx + 5, ey, 2, blink ? 1 : 2, eye); px(c, hx + 3, ey + 3, 2, 1, shade(skin, 0.78)); }
      else if (dir === "left") { px(c, hx + 1, ey, 2, blink ? 1 : 2, eye); if (back !== skin) px(c, hx + 5, hy, 3, 4, back); }
      else { px(c, hx + 5, ey, 2, blink ? 1 : 2, eye); if (back !== skin) px(c, hx, hy, 3, 4, back); }
      if (s.glasses && hs !== "helmet") { if (dir !== "right") px(c, hx, ey - 1, 4, 1, "#3a3a3a"); if (dir !== "left") px(c, hx + 4, ey - 1, 4, 1, "#3a3a3a"); }
      if (s.scar && dir !== "right") px(c, hx + 2, hy + 2, 1, 2, "#b0503f");
      if (s.goggles && hs !== "helmet") { px(c, hx, hy - 1, 8, 2, "#6a5a3a"); px(c, hx + 1, hy - 1, 2, 2, "#b8d8e8"); px(c, hx + 5, hy - 1, 2, 2, "#b8d8e8"); }
    }
  }
  function outlined(src, w, h, col) {
    const o = document.createElement("canvas"); o.width = w; o.height = h; const oc = o.getContext("2d");
    const tint = document.createElement("canvas"); tint.width = w; tint.height = h; const tc = tint.getContext("2d");
    tc.drawImage(src, 0, 0); tc.globalCompositeOperation = "source-in"; tc.fillStyle = col; tc.fillRect(0, 0, w, h);
    for (const [dx, dy] of [[-1, 0], [1, 0], [0, -1], [0, 1]]) oc.drawImage(tint, dx, dy);
    oc.drawImage(src, 0, 0); return o;
  }
  function humanSprite(s, dir, step, blink, breathe) {
    let base = specKeys.get(s); if (!base) { base = JSON.stringify(s); specKeys.set(s, base); }
    const key = base + "|" + dir + step + blink + breathe;
    let im = humanCache.get(key);
    if (!im) {
      const raw = document.createElement("canvas"); raw.width = 24; raw.height = 32; const rc = raw.getContext("2d");
      rc.translate(4, 12); paintHuman(rc, s, dir, step, blink, breathe);
      im = outlined(raw, 24, 32, "#141a24");
      if (humanCache.size > 600) humanCache.delete(humanCache.keys().next().value);
      humanCache.set(key, im);
    }
    return im;
  }
  function drawHuman(c, x, y, s, dir, frame, alpha, t, a) {
    t = t || 0; const phase = a ? (a.phase || (a.phase = 1 + (a.id.length * 7 + a.id.charCodeAt(0)) % 97 / 15)) : 1;
    const idle = !a || !a.moving;
    const step = idle ? 0 : frame % 2;
    const blink = ((t + phase * 1000) % 4300) < 120 ? 1 : 0;
    const breathe = idle && Math.sin(t / 700 + phase) > 0.6 ? 1 : 0;
    c.globalAlpha = alpha * 0.28; px(c, x + 3, y + 14, 10, 2, "#000"); px(c, x + 4, y + 13, 8, 1, "#000"); c.globalAlpha = alpha;
    c.drawImage(humanSprite(s, dir, step, blink, breathe), x - 4, y - 12);
    c.globalAlpha = 1;
  }
  function drawDrone(c, x, y, s, dir, frame, alpha, t) {
    c.globalAlpha = alpha; const bob = Math.round(Math.sin(t / 220) * 1.5); y += bob - 3;
    c.globalAlpha = alpha * 0.2; px(c, x + 4, y + 16 - bob, 8, 2, "#000"); c.globalAlpha = alpha;
    px(c, x + 3, y + 6, 10, 5, s.coat || "#d8dde2"); px(c, x + 3, y + 6, 10, 1, "#ffffff"); px(c, x + 6, y + 8, 4, 2, "#20262c"); px(c, x + 7, y + 8, 2, 2, s.accent || "#ff3a3a");
    const rot = (Math.floor(t / 60) % 2) ? 4 : 2; px(c, x + 1, y + 4, rot + 2, 1, "#8a9096"); px(c, x + 15 - rot - 2, y + 4, rot + 2, 1, "#8a9096"); px(c, x + 2, y + 5, 1, 2, "#6a7076"); px(c, x + 13, y + 5, 1, 2, "#6a7076");
    c.globalAlpha = 1;
  }
  function drawRobot(c, x, y, s, dir, frame, alpha) {
    c.globalAlpha = alpha; const step = frame % 2;
    c.globalAlpha = alpha * 0.25; px(c, x + 3, y + 14, 10, 2, "#000"); c.globalAlpha = alpha;
    const b = s.coat || "#9aa4ae";
    px(c, x + 5, y + 12, 2, 3 - step, shade(b, 0.7)); px(c, x + 9, y + 12, 2, 2 + step, shade(b, 0.7));
    px(c, x + 3, y + 6, 10, 7, b); px(c, x + 3, y + 6, 10, 1, shade(b, 1.2)); px(c, x + 6, y + 8, 4, 3, shade(b, 0.75));
    px(c, x + 5, y + 1, 6, 5, shade(b, 1.05)); if (dir !== "up") px(c, x + 6, y + 3, 4, 1, s.accent || "#38e0ff");
    px(c, x + 7, y, 2, 1, "#555"); px(c, x + 2, y + 7, 1, 5, shade(b, 0.8)); px(c, x + 13, y + 7, 1, 5, shade(b, 0.8));
    c.globalAlpha = 1;
  }
  function drawMech(c, x, y, s, dir, frame, alpha, t) {
    // 32x32 walker anchored so its feet sit on the tile
    c.globalAlpha = alpha; x -= 8; y -= 16; const step = frame % 2; const b = s.coat || "#5d636a", a = s.accent || "#ff5a3a";
    c.globalAlpha = alpha * 0.3; px(c, x + 4, y + 29, 24, 3, "#000"); c.globalAlpha = alpha;
    px(c, x + 6, y + 20, 4, 9 - step, shade(b, 0.7)); px(c, x + 22, y + 20, 4, 8 + step, shade(b, 0.7)); px(c, x + 4, y + 28 - step, 8, 2, "#2a2e32"); px(c, x + 20, y + 27 + step, 8, 2, "#2a2e32");
    px(c, x + 4, y + 8, 24, 13, b); px(c, x + 4, y + 8, 24, 2, shade(b, 1.25)); px(c, x + 10, y + 11, 12, 5, shade(b, 0.6)); px(c, x + 12, y + 12, 8, 2, a);
    px(c, x, y + 11, 4, 3, "#3a3f44"); px(c, x - 4, y + 12, 5, 1, "#2a2e32"); px(c, x + 28, y + 11, 4, 3, "#3a3f44"); px(c, x + 31, y + 12, 5, 1, "#2a2e32");
    px(c, x + 12, y + 4, 8, 4, shade(b, 1.1)); if ((t / 400 | 0) % 2) px(c, x + 15, y + 5, 2, 1, a);
    c.globalAlpha = 1;
  }
  function drawAvatar(c, x, y, s, dir, frame, alpha, t) {
    // Concord's presence: a floating ring with an eye
    c.globalAlpha = alpha * (0.75 + 0.25 * Math.sin(t / 150)); const bob = Math.sin(t / 300) * 2; const cy = y + 6 + bob; const col = s.accent || "#38e0ff";
    for (let a = 0; a < 16; a++) { const ang = a / 16 * Math.PI * 2 + t / 900; px(c, x + 8 + Math.cos(ang) * 6, cy + Math.sin(ang) * 6, 1, 1, col); }
    px(c, x + 6, cy - 1, 4, 3, "#e8ffff"); px(c, x + 7, cy, 2, 1, col);
    c.globalAlpha = alpha * 0.25; px(c, x + 7, cy + 7, 2, 10 - bob, col); c.globalAlpha = 1;
  }
  const KINDS = {
    human: drawHuman, drone: drawDrone, robot: drawRobot, mech: drawMech, avatar: drawAvatar,
  };
  // generic extras usable via spawn kind
  const GENERIC = {
    warden: { type: "human", coat: "#e6ebef", pants: "#9aa6b0", accent: "#38c6c0", hairStyle: "helmet", style: "warden", skin: "light" },
    rebel: { type: "human", coat: "#6a5a44", pants: "#3a3228", accent: "#c8403a", hairStyle: "hood", style: "rebel", skin: "tan" },
    citizen: { type: "human", coat: "#8a9aa6", pants: "#4a525a", accent: "#ffffff", hairStyle: "short", skin: "light" },
    worker: { type: "human", coat: "#a86a3a", pants: "#3a3a3a", accent: "#ffd05a", hairStyle: "short", skin: "tan" },
    child: { type: "human", coat: "#c8a24a", pants: "#5a4a3a", hairStyle: "short", skin: "light", small: true },
    elder: { type: "human", coat: "#6a6a7a", pants: "#3a3a44", hairStyle: "grey", skin: "pale" },
    soldier: { type: "human", coat: "#4a5a3a", pants: "#3a4230", accent: "#7a8a5a", hairStyle: "helmet", style: "warden", skin: "tan" },
    drone: { type: "drone", coat: "#d8dde2", accent: "#ff3a3a" },
    "war-drone": { type: "drone", coat: "#3a3f44", accent: "#ff3a3a" },
    robot: { type: "robot", coat: "#9aa4ae", accent: "#38e0ff" },
    enforcer: { type: "robot", coat: "#e6ebef", accent: "#ff3a3a" },
    mech: { type: "mech", coat: "#5d636a", accent: "#ff5a3a" },
    "concord-mech": { type: "mech", coat: "#dfe6ea", accent: "#38e0ff" },
    "rebel-mech": { type: "mech", coat: "#7a5a3a", accent: "#ffb03a" },
    concord: { type: "avatar", accent: "#38e0ff" },
  };

  /* ---------- emote icons (pixel) ---------- */
  const EMOTE = {
    "!": ["..#..", "..#..", "..#..", ".....", "..#.."], "?": [".###.", "...#.", "..#..", ".....", "..#.."],
    "...": [".....", ".....", ".....", ".....", "#.#.#"], heart: [".#.#.", "#####", "#####", ".###.", "..#.."],
    anger: ["#...#", ".#.#.", ".....", ".#.#.", "#...#"], sweat: ["...#.", "..##.", ".###.", ".###.", "..#.."],
    music: ["..##.", "..#.#", "..#..", "###..", "##..."], zzz: ["####.", "..#..", ".#...", "####.", "....."],
    light: [".###.", "#####", ".###.", ".###.", "..#.."], skull: [".###.", "#.#.#", "#####", ".#.#.", "....."],
  };
  const EMOTE_COL = { "!": "#e83a3a", "?": "#3a7ae8", "...": "#555", heart: "#e8407a", anger: "#d83a3a", sweat: "#3aa0e8", music: "#7a3ae8", zzz: "#555", light: "#e8b03a", skull: "#333" };

  /* ---------- the stage ---------- */
  function create(canvas, overlay, chars) {
    const c = canvas.getContext("2d"); c.imageSmoothingEnabled = false;
    const o = overlay.getContext("2d");
    const mapLayer = document.createElement("canvas"); mapLayer.width = PW; mapLayer.height = PH; const mc = mapLayer.getContext("2d");
    const darkness = document.createElement("canvas"); darkness.width = PW; darkness.height = PH; const dc = darkness.getContext("2d");
    let map = null, actors = Object.create(null), paused = false, parts = [], bubbles = [], emotes = [], tracers = [], weather = "clear", wparts = [], flash = 0, shake = 0, caption = null, speed = 1, token = 0, timeOfDay = "day";
    let clock = 0, last = performance.now(), shakeX = 0, shakeY = 0, blasts = [], decals = [], flashes = [], amb = null, transition = null, cut = null, cutins = true;
    const timers = [];

    const own = (o, k) => Object.prototype.hasOwnProperty.call(o, k);
    function specFor(id, kind) {
      if (own(chars, id)) return chars[id].sprite;
      if (kind && own(GENERIC, kind)) return GENERIC[kind];
      return GENERIC.citizen;
    }
    function nameFor(id) { return own(chars, id) ? chars[id].name : null; }

    function buildMap(loc, time) { map = genMap(loc, time); paintMap(time); }
    function paintMap(time) {
      const loc = map.city + "/" + map.type; const night = time === "night" || time === "dusk";
      mc.clearRect(0, 0, PW, PH);
      for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
        const [t, kind] = map.g[y][x]; const X = x * T, Y = y * T; const r = rng(loc + "#tile:" + x + "," + y);
        if (t === "floor" && kind === "skyfloor") continue;
        if (t === "floor" && kind === "steps") { TILE.steps(mc, X, Y, map.p); continue; }
        if (t === "floor") TILE.floor(mc, X, Y, map.p, r, kind);
        else if (t === "water") TILE.water(mc, X, Y, map.p, r);
        else if (t === "facade") TILE.facade(mc, X, Y, map.p, r, night);
        else if (TILE[t]) TILE[t](mc, X, Y, map.p, r, night);
        else if (t === "floor") TILE.floor(mc, X, Y, map.p, r, kind);
      }
      // grass autotile edges: light rim where grass meets paving, dark where it meets below
      const key = (x, y) => (map.g[y] && map.g[y][x]) ? map.g[y][x].join(":") : null;
      for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
        if (key(x, y) !== "floor:grass") continue; const X = x * T, Y = y * T, same = (dx, dy) => { const k = key(x + dx, y + dy); return k === null || k === "floor:grass"; };
        const dk = shade(map.p.grass, 0.66), lt = shade(map.p.grass, 1.18);
        if (!same(0, -1)) px(mc, X, Y, T, 1, lt); if (!same(0, 1)) px(mc, X, Y + 15, T, 1, dk);
        if (!same(-1, 0)) px(mc, X, Y, 1, T, lt); if (!same(1, 0)) px(mc, X + 15, Y, 1, T, dk);
      }
      // road markings and curbs
      for (let y = 0; y < H; y++) { const row = map.g[y]; if (!row.every(t => t[1] === "road")) continue; const up = map.g[y - 1], dn = map.g[y + 1];
        if (up && up[0][1] !== "road") px(mc, 0, y * T, PW, 2, shade(map.p.ground, 1.1));
        if (dn && dn[0][1] !== "road") px(mc, 0, y * T + 14, PW, 2, shade(map.p.ground, 0.55));
        if (up && up[0][1] === "road" && dn && dn[0][1] === "road") for (let x = 4; x < PW; x += 24) px(mc, x, y * T + 7, 12, 2, "#e8dca0"); }
      // sky and distant skyline behind the building band
      if (map.skyBand) paintSky(mc, map.p, map.city, time, 0, map.skyBand);
      for (const b of map.buildings) drawBuilding(mc, b, map.p, night, loc + "#b:" + b.x);
      // contact shadows where walls meet the ground
      if (map.skyBand) for (let x = 0; x < PW; x++) { mc.fillStyle = "rgba(0,0,0,0.16)"; mc.fillRect(x, map.skyBand, 1, 3); mc.fillStyle = "rgba(0,0,0,0.08)"; mc.fillRect(x, map.skyBand + 3, 1, 3); }
      for (let y = 0; y < H - 1; y++) for (let x = 0; x < W; x++) { const t = map.g[y][x][0], u = map.g[y + 1][x][0]; if ((t === "wallblock" || t === "shack" || t === "roof") && u === "floor") { mc.fillStyle = "rgba(0,0,0,0.18)"; mc.fillRect(x * T, (y + 1) * T, T, 3); } }
      for (const pr of map.props) if (FLAT_PROPS[pr.t] && PROP[pr.t]) PROP[pr.t](mc, pr.x * T, pr.y * T, map.p, rng(loc + "#" + pr.t + ":" + pr.x + "," + pr.y));
      propCache.clear();
    }
    // standing props are cached individually and depth-sorted with actors every frame
    const propCache = new Map();
    function propImage(pr) {
      const k = pr.t + ":" + pr.x + "," + pr.y; let im = propCache.get(k);
      if (!im) { im = document.createElement("canvas"); im.width = 48; im.height = 64; const ctx = im.getContext("2d"); ctx.imageSmoothingEnabled = false; PROP[pr.t](ctx, 16, 40, map.p, rng(map.city + "/" + map.type + "#" + k)); propCache.set(k, im); }
      return im;
    }

    function setScene(sc) {
      shakeX = 0; shakeY = 0;
      if (!paused && map && map.city + "/" + map.type !== sc.location) { const old = document.createElement("canvas"); old.width = PW; old.height = PH; old.getContext("2d").drawImage(canvas, 0, 0); transition = { old, left: 220, max: 220 }; } else transition = null;
      settleAll(); token++; actors = Object.create(null); parts = []; bubbles = []; emotes = []; tracers = []; flash = 0; shake = 0; blasts = []; decals = []; flashes = []; cut = null;
      timeOfDay = sc.time || "day"; buildMap(sc.location, timeOfDay); setWeather(sc.weather || "clear"); seedAmbience(sc.location);
      for (const a of sc.cast || []) addActor(a.id, a.kind, a.at, a.face || "down");
      const nm = (sc.caption != null) ? sc.caption : (map.cityName + (map.type ? " · " + map.type.replace(/-/g, " ") : ""));
      caption = nm ? { text: nm, t: 2600 } : null;
    }
    function seedAmbience(loc) {
      const ar = rng(loc + "#ambient"); const outdoor = !["council", "control", "barracks", "home", "prison", "core", "tunnel", "foundry", "train"].includes(map.type);
      amb = { leaves: [], birds: [], chimneys: [], smokeT: 0, outdoor, water: [] };
      for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) if (map.g[y][x][0] === "water") amb.water.push([x, y]);
      if (map.type === "garden" || map.type === "camp") for (let i = 0; i < 10; i++) amb.leaves.push({ x: ar() * PW, y: ar() * PH, ph: ar() * 6.28, col: shade(map.p.grass, 0.8 + ar() * 0.5) });
      if (outdoor && map.city !== "concord-core") for (let i = 0; i < 3; i++) amb.birds.push({ x: ar() * PW, y: 6 + ar() * 30, v: 0.012 + ar() * 0.01, ph: ar() * 6.28 });
      for (const b of map.buildings) if (b.chimney) amb.chimneys.push({ x: b.x + b.w - 10, y: b.y - b.h - 7 });
      if (map.type === "foundry") amb.chimneys.push({ x: 3 * T + 8, y: 3 * T }, { x: 8 * T + 8, y: 3 * T }, { x: 14 * T + 8, y: 3 * T });
    }
    // ---- close-up cut-ins: two nearby characters shown as large illustrated busts ----
    const BUSTABLE = { human: 1, robot: 1, avatar: 1 };
    function nearestPartner(a) {
      let best = null, bd = 1e9;
      for (const id in actors) { const b = actors[id]; if (b === a || !BUSTABLE[b.type] || b.fade < 0) continue; const d = Math.hypot(b.x - a.x, b.y - a.y) / T; if (d < bd) { bd = d; best = b; } }
      return bd <= 6 ? best : null;
    }
    function openCut(a, b, ms) {
      if (!cutins || !window.Busts || !a || !BUSTABLE[a.type]) return false;
      if (cut && cut.ids.includes(a.id) && (!b || cut.ids.includes(b.id))) { const o2 = actors[cut.ids[0] === a.id ? cut.ids[1] : cut.ids[0]]; if (o2 && o2.fade >= 0 && Math.hypot(o2.x - a.x, o2.y - a.y) / T <= 6) { cut.until = Math.max(cut.until, clock + ms); return true; } cut = null; }
      b = b || nearestPartner(a); if (!b || !BUSTABLE[b.type]) return false;
      const [l, r] = a.x <= b.x ? [a, b] : [b, a];
      cut = { ids: [l.id, r.id], start: clock, until: clock + ms, strike: null, hurt: {}, speaker: a.id };
      return true;
    }
    function addActor(id, kind, at, face) {
      const spec = specFor(id, kind);
      actors[id] = { id, spec, type: spec.type || "human", x: at[0] * T, y: at[1] * T, dir: face || "down", frame: 0, moving: false, alpha: 1, fade: 0, walkT: 0 };
    }
    function setWeather(w) { weather = w || "clear"; wparts = []; const n = { rain: 120, snow: 80, ash: 60, fog: 0, clear: 0 }[weather] || 0; for (let i = 0; i < n; i++) wparts.push({ x: Math.random() * PW, y: Math.random() * PH, v: 0.6 + Math.random() * 0.8 }); }

    /* timing */
    function wait(ms, my) { return new Promise(res => { if (my !== token) return res(); timers.push({ at: clock + ms, res, my }); }); }

    // Path: the longer axis first, then the other. Final facing = direction of the last non-zero leg.
    function finalDir(a, tx, ty) {
      const dx = tx * T - a.x, dy = ty * T - a.y; const vFirst = Math.abs(dy) > Math.abs(dx);
      const h = dx > 0 ? "right" : "left", v = dy > 0 ? "down" : "up";
      if (Math.abs(dx) < 0.5 && Math.abs(dy) < 0.5) return a.dir;
      if (vFirst) return Math.abs(dx) >= 0.5 ? h : v;
      return Math.abs(dy) >= 0.5 ? v : h;
    }
    function settle(a) { const d = a.done; a.done = null; a.moving = false; a.path = null; if (d) d(); }
    function settleAll() { for (const id in actors) { const a = actors[id]; if (a.moving && a.path && a.path.length) { const [tx, ty] = a.path[a.path.length - 1]; a.x = tx; a.y = ty; } settle(a); } }
    function moveTo(a, tx, ty, my, instant) {
      if (a.done) { if (a.path && a.path.length) { const [px2, py2] = a.path[a.path.length - 1]; a.x = px2; a.y = py2; } settle(a); }
      if (instant) { a.dir = finalDir(a, tx, ty); a.x = tx * T; a.y = ty * T; return Promise.resolve(); }
      return new Promise(res => { a.path = [[tx * T, a.y], [tx * T, ty * T]]; if (Math.abs(ty * T - a.y) > Math.abs(tx * T - a.x)) a.path = [[a.x, ty * T], [tx * T, ty * T]]; a.moving = true; a.done = res; a.my = my; });
    }

    /* fx */
    const MAXP = 600; function budget(n) { const over = parts.length + (n || 0) - MAXP; if (over > 0) parts.splice(0, over); }
    function scorch(x, y, big) { decals.push({ x: x * T + 8, y: y * T + 10, big, seed: decals.length + x * 31 + y }); if (decals.length > 40) decals.shift(); }
    function explosion(x, y, big) { budget(big ? 100 : 66); const cx = x * T + 8, cy = y * T + 8; blasts.push({ x: cx, y: cy, born: clock, big }); scorch(x, y, big); if (big) cut = null; if (map) map.glows.push({ x: cx, y: cy, r: big ? 70 : 46, col: "#ffb84a", until: clock + 380 });
      for (let i = 0; i < (big ? 10 : 6); i++) { const ang = -Math.PI * (0.15 + Math.random() * 0.7), sp = 1 + Math.random() * 1.6; parts.push({ x: cx, y: cy, vx: Math.cos(ang) * sp, vy: Math.sin(ang) * sp, life: 900, max: 900, col: "#3a3430", size: 2, g: 0.006, debris: true, floor: cy + 4 + Math.random() * 8 }); } const n = big ? 70 : 40; for (let i = 0; i < n; i++) { const ang = Math.random() * 6.28, sp = 0.4 + Math.random() * (big ? 2.4 : 1.6); parts.push({ x: cx, y: cy, vx: Math.cos(ang) * sp, vy: Math.sin(ang) * sp - 0.3, life: 500 + Math.random() * 500, max: 1000, col: ["#fff6c0", "#ffd05a", "#ff8a3a", "#e0402a"][i % 4], g: 0.002, em: true }); } for (let i = 0; i < 20; i++) parts.push({ x: cx + (Math.random() - 0.5) * 10, y: cy, vx: (Math.random() - 0.5) * 0.3, vy: -0.25 - Math.random() * 0.3, life: 1400, max: 1400, col: "#5a5a5a", size: 3, smoke: true }); flash = Math.max(flash, big ? 0.6 : 0.35); shake = Math.max(shake, big ? 7 : 4); }
    function smoke(x, y) { budget(18); for (let i = 0; i < 18; i++) parts.push({ x: x * T + 8 + (Math.random() - 0.5) * 12, y: y * T + 10, vx: (Math.random() - 0.5) * 0.15, vy: -0.15 - Math.random() * 0.2, life: 2200, max: 2200, col: "#6a6a6a", size: 3, smoke: true }); }
    function sparks(x, y) { budget(24); for (let i = 0; i < 24; i++) { const a = Math.random() * 6.28; parts.push({ x: x * T + 8, y: y * T + 8, vx: Math.cos(a) * 1.4, vy: Math.sin(a) * 1.4, life: 300 + Math.random() * 300, max: 600, col: i % 2 ? "#fff6a0" : "#ffb03a", g: 0.004, em: true }); } }
    function fireAt(x, y, ms) { if (map.anim.filter(a => a.t === "fire").length > 24) return; map.anim.push({ t: "fire", x, y, until: clock + (ms || 8000) }); map.glows.push({ x: x * T + 8, y: y * T + 10, r: 28, col: "#ff8a3a", until: clock + (ms || 8000) }); }

    async function run(cmds, opt) {
      const my = token; const instant = !!(opt && opt.instant);
      const pending = [];
      for (const cmd of cmds || []) {
        if (my !== token) return;
        const p = exec(cmd, my, instant);
        if (cmd.async || instant) pending.push(p); else await p;
      }
      if (!instant) await Promise.all(pending);
    }

    function exec(cmd, my, instant) {
      const a = actors[cmd.who];
      switch (cmd.cmd) {
        case "move": if (!a) return Promise.resolve(); if (instant) { moveTo(a, cmd.to[0], cmd.to[1], my, true); if (cmd.face) a.dir = cmd.face; return Promise.resolve(); } return moveTo(a, cmd.to[0], cmd.to[1], my, false).then(() => { if (cmd.face && my === token && actors[a.id] === a) a.dir = cmd.face; });
        case "face": if (a) a.dir = cmd.dir; return Promise.resolve();
        case "spawn": if (actors[cmd.id || cmd.who]) settle(actors[cmd.id || cmd.who]); addActor(cmd.id || cmd.who, cmd.kind, cmd.at, cmd.face); if (cmd.fx === "explosion" && instant) scorch(cmd.at[0], cmd.at[1], false); if (!instant && cmd.fx) exec({ cmd: "fx", type: cmd.fx, at: cmd.at }, my, false); return instant ? Promise.resolve() : wait(150, my);
        case "despawn": if (!a) return Promise.resolve(); if (a.path && a.path.length) { const end = a.path[a.path.length - 1]; a.x = end[0]; a.y = end[1]; } settle(a); if (instant) { if (cmd.fx === "explode") scorch(Math.round(a.x / T), Math.round(a.y / T), false); delete actors[cmd.who]; return Promise.resolve(); } if (cmd.fx === "explode") { explosion(Math.round(a.x / T), Math.round(a.y / T), false); delete actors[cmd.who]; return wait(300, my); } a.fade = -1; return wait(600, my).then(() => { if (actors[cmd.who] === a) delete actors[cmd.who]; });
        case "say": if (instant || !a) return Promise.resolve(); { const ms = cmd.ms || Math.min(4200, 1200 + cmd.text.length * 45); const inCut = openCut(a, null, ms + 900); if (inCut) cut.speaker = a.id; bubbles.push({ who: cmd.who, text: cmd.text, t: ms, max: ms, mood: cmd.mood || (/!$/.test(cmd.text) ? "surprised" : null), cut: inCut }); return wait(ms, my); }
        case "closeup": if (instant) return Promise.resolve(); if (cmd.off) { cut = null; return Promise.resolve(); } { const p = actors[cmd.who], q = cmd.with ? actors[cmd.with] : null; openCut(p, q, cmd.ms || 3000); return wait(300, my); }
        case "strike": { const t2 = actors[cmd.target]; if (instant || !a || !t2 || a === t2) return Promise.resolve(); const opened = openCut(a, t2, 1600); const mine = opened && cut && cut.ids.includes(a.id) && cut.ids.includes(t2.id); if (mine) { cut.strike = { who: a.id, target: t2.id, born: clock }; cut.speaker = a.id; }
          a.lunge = { tx: t2.x - a.x, ty: t2.y - a.y, born: clock }; a.dir = Math.abs(t2.x - a.x) >= Math.abs(t2.y - a.y) ? (t2.x > a.x ? "right" : "left") : (t2.y > a.y ? "down" : "up");
          return wait(170, my).then(() => { if (my !== token || actors[a.id] !== a || actors[t2.id] !== t2 || t2.fade < 0) return; sparks(Math.round((a.x + t2.x) / 2 / T), Math.round((a.y + t2.y) / 2 / T)); t2.hurtT = clock; if (mine && cut) cut.hurt[t2.id] = clock; shake = Math.max(shake, 3); return wait(330, my); }); }
        case "hurt": if (instant || !a) return Promise.resolve(); a.hurtT = clock; if (cut && cut.ids.includes(a.id)) cut.hurt[a.id] = clock; shake = Math.max(shake, 2); return wait(300, my);
        case "emote": if (instant || !a) return Promise.resolve(); emotes.push({ who: cmd.who, icon: cmd.icon, t: 1400 }); return wait(cmd.ms || 900, my);
        case "weather": setWeather(cmd.type); return Promise.resolve();
        case "time": timeOfDay = cmd.time; if (map) paintMap(timeOfDay); return Promise.resolve();
        case "wait": return instant ? Promise.resolve() : wait(cmd.ms || 500, my);
        case "caption": if (!instant) caption = { text: cmd.text, t: cmd.ms || 2600 }; return Promise.resolve();
        case "shake": if (!instant) shake = cmd.power || 5; return instant ? Promise.resolve() : wait(250, my);
        case "fx": {
          if (instant) { const at0 = cmd.at || [10, 6]; if (cmd.type === "fire" && cmd.persist) fireAt(at0[0], at0[1], 1e9); if (cmd.type === "explosion") scorch(at0[0], at0[1], !!cmd.big); return Promise.resolve(); }
          const at = cmd.at || [10, 6];
          if (cmd.type === "explosion") explosion(at[0], at[1], !!cmd.big);
          else if (cmd.type === "smoke") smoke(at[0], at[1]);
          else if (cmd.type === "sparks") sparks(at[0], at[1]);
          else if (cmd.type === "fire") fireAt(at[0], at[1], cmd.persist ? 1e9 : cmd.ms);
          else if (cmd.type === "flash") flash = 0.8;
          else if (cmd.type === "gunfire" || cmd.type === "laser") { const to = cmd.to || [at[0] + 4, at[1]]; const n = Math.min(12, cmd.count || 4); for (let i = 0; i < n; i++) { tracers.push({ x1: at[0] * T + 8, y1: at[1] * T + 4, x2: to[0] * T + 8 + Math.round((Math.random() - 0.5) * 6), y2: to[1] * T + 4 + Math.round((Math.random() - 0.5) * 6), t: 120, delay: i * 160, laser: cmd.type === "laser", shot: false }); } if (cmd.type === "gunfire") wait(200, my).then(() => { if (my === token) sparks(to[0], to[1]); }); }
          else if (cmd.type === "emp") { budget(48); const cx = at[0] * T + 8, cy = at[1] * T + 8; for (let i = 0; i < 48; i++) { const ang = i / 48 * 6.28; parts.push({ x: cx, y: cy, vx: Math.cos(ang) * 1.2, vy: Math.sin(ang) * 1.2, life: 700, max: 700, col: "#9ff0ff", em: true }); } flash = 0.3; }
          else if (cmd.type === "hologram") { map.anim.push({ t: "holo", x: at[0], y: at[1], until: clock + (cmd.ms || 5000) }); }
          return wait(cmd.ms && cmd.type !== "fire" && cmd.type !== "hologram" ? cmd.ms : (cmd.type === "gunfire" || cmd.type === "laser" ? 700 : 450), my);
        }
      }
      return Promise.resolve();
    }

    /* frame loop */
    function update(dt) {
      clock += dt;
      for (let i = timers.length - 1; i >= 0; i--) if (timers[i].at <= clock || timers[i].my !== token) { const tm = timers.splice(i, 1)[0]; tm.res(); }
      for (const id in actors) {
        const a = actors[id];
        if (a.fade < 0) a.alpha = Math.max(0, a.alpha - dt / 500);
        if (a.moving && a.path && a.path.length) {
          if (a.my !== token) { settle(a); continue; }
          const [tx, ty] = a.path[0]; const dx = tx - a.x, dy = ty - a.y; const sp = (a.type === "mech" ? 0.035 : a.type === "drone" ? 0.07 : 0.055) * dt;
          if (Math.abs(dx) > 0.5) a.dir = dx > 0 ? "right" : "left"; else if (Math.abs(dy) > 0.5) a.dir = dy > 0 ? "down" : "up";
          if (Math.abs(dx) <= sp && Math.abs(dy) <= sp) { a.x = tx; a.y = ty; a.path.shift(); if (!a.path.length) { a.moving = false; a.frame = 0; const d = a.done; a.done = null; d && d(); } }
          else { a.x += Math.sign(dx) * Math.min(sp, Math.abs(dx)); a.y += Math.sign(dy) * Math.min(sp, Math.abs(dy)); a.walkT += dt; if (a.walkT > 160) { a.walkT = 0; a.frame++; } }
        }
      }
      let w2 = 0; for (let i = 0; i < parts.length; i++) { const q = parts[i]; q.life -= dt; if (q.life <= 0) continue; q.x += q.vx * dt / 16; q.y += q.vy * dt / 16; if (q.g) q.vy += q.g * dt; if (q.debris && q.y > q.floor) { q.y = q.floor; q.vx *= 0.5; q.vy = 0; q.g = 0; } if (q.smoke) q.size = 3 + (1 - q.life / q.max) * 4; parts[w2++] = q; } parts.length = w2;
      blasts = blasts.filter(b => clock - b.born < 420);
      if (cut && (clock > cut.until + 300 || !actors[cut.ids[0]] || !actors[cut.ids[1]] || actors[cut.ids[0]].fade < 0 || actors[cut.ids[1]].fade < 0)) cut = null;
      if (transition && (transition.left -= dt) <= 0) transition = null;
      if (amb) { amb.smokeT += dt; if (amb.smokeT > 380 && amb.chimneys.length && parts.length < 400) { amb.smokeT = 0; const ch = amb.chimneys[Math.floor(Math.random() * amb.chimneys.length)]; parts.push({ x: ch.x + Math.random() * 3, y: ch.y, vx: 0.08 + Math.random() * 0.06, vy: -0.12 - Math.random() * 0.08, life: 2600, max: 2600, col: map.city === "ironmere" ? "#5a4a44" : "#8a8a8a", size: 2, smoke: true }); } }
      for (let i = tracers.length - 1; i >= 0; i--) { const tr = tracers[i]; if (tr.delay > 0) { tr.delay -= dt; continue; } if (!tr.shot) { tr.shot = true; flashes.push({ x: tr.x1, y: tr.y1, t: 70, laser: tr.laser, dx: Math.sign(tr.x2 - tr.x1) }); } tr.t -= dt; if (tr.t <= 0) tracers.splice(i, 1); }
      for (let i = flashes.length - 1; i >= 0; i--) { flashes[i].t -= dt; if (flashes[i].t <= 0) flashes.splice(i, 1); }
      for (let i = bubbles.length - 1; i >= 0; i--) { bubbles[i].t -= dt; if (bubbles[i].t <= 0) bubbles.splice(i, 1); }
      for (let i = emotes.length - 1; i >= 0; i--) { emotes[i].t -= dt; if (emotes[i].t <= 0) emotes.splice(i, 1); }
      if (map) { map.anim = map.anim.filter(a => !a.until || a.until > clock); map.glows = map.glows.filter(g => !g.until || g.until > clock); }
      flash = Math.max(0, flash - dt / 600); shake = Math.max(0, shake - dt / 60);
      shakeX = shake ? Math.round((Math.random() - 0.5) * shake) : 0; shakeY = shake ? Math.round((Math.random() - 0.5) * shake) : 0;
      if (caption) { caption.t -= dt; if (caption.t <= 0) caption = null; }
      for (const w of wparts) {
        if (weather === "rain") { w.y += 4 * w.v * dt / 16; w.x -= 1 * dt / 16; } else if (weather === "snow") { w.y += 0.5 * w.v * dt / 16; w.x += Math.sin((clock + w.v * 1000) / 600) * 0.3 * dt / 16; } else if (weather === "ash") { w.y += 0.35 * w.v * dt / 16; w.x += 0.2 * dt / 16; }
        if (w.y > PH) { w.y = -4; w.x = Math.random() * PW; } if (w.x < 0) w.x += PW; if (w.x > PW) w.x -= PW;
      }
    }

    const texCache = new Map();
    function lightTex(r, col, mask) {
      const k = (mask ? "m" : col) + ":" + r; let t = texCache.get(k); if (t) return t;
      t = document.createElement("canvas"); t.width = t.height = r * 2; const tc = t.getContext("2d"); const gr = tc.createRadialGradient(r, r, 0, r, r, r);
      if (mask) { gr.addColorStop(0, "rgba(0,0,0,0.95)"); gr.addColorStop(0.5, "rgba(0,0,0,0.5)"); gr.addColorStop(1, "rgba(0,0,0,0)"); } else { gr.addColorStop(0, col + "40"); gr.addColorStop(1, col + "00"); }
      tc.fillStyle = gr; tc.fillRect(0, 0, r * 2, r * 2); if (texCache.size > 64) texCache.delete(texCache.keys().next().value); texCache.set(k, t); return t;
    }
    function disc(cx, cy, r, col) { cx = Math.round(cx); cy = Math.round(cy); for (let dy = -r; dy <= r; dy++) { const w = Math.round(Math.sqrt(r * r - dy * dy)); px(c, cx - w, cy + Math.round(dy * 0.8), w * 2 + 1, 1, col); } }
    function render() {
      c.setTransform(1, 0, 0, 1, 0, 0); c.fillStyle = "#000"; c.fillRect(0, 0, PW, PH);
      const sx = shakeX, sy = shakeY;
      c.setTransform(1, 0, 0, 1, sx, sy);
      if (map) c.drawImage(mapLayer, 0, 0);
      for (const d of decals) { const rr = rng("d" + d.seed), sz = d.big ? 12 : 8; c.globalAlpha = 0.55; px(c, d.x - sz, d.y - sz / 2, sz * 2, sz, "#1e1a17"); c.globalAlpha = 0.35; px(c, d.x - sz - 2, d.y - sz / 2 + 1, sz * 2 + 4, sz - 2, "#2a2420"); for (let k = 0; k < 6; k++) px(c, d.x - sz + rr() * sz * 2, d.y - sz / 2 - 2 + rr() * (sz + 4), 2, 1, "#14110f"); c.globalAlpha = 1; }
      if (map && amb) {
        for (const [x, y] of amb.water) { const ph = (Math.floor(clock / 260) + x * 3 + y * 5) % 9; px(c, x * T + ph, y * T + 4 + (x + y) % 6, 4, 1, shade(map.p.water, 1.3)); if ((x + y) % 3 === 0) px(c, x * T + 12 - ph, y * T + 11, 3, 1, shade(map.p.water, 1.18)); }
      }
      if (map) for (const a of map.anim) {
        const X = a.x * T, Y = a.y * T;
        if (a.t === "fire") { const f = Math.floor(clock / 110) % 3; px(c, X + 4, Y + 10, 8, 5, "#4a2a1a"); px(c, X + 5, Y + 6 - f, 6, 6 + f, "#ff6a2a"); px(c, X + 6, Y + 8 - f, 4, 4 + f, "#ffb03a"); px(c, X + 7, Y + 10 - f, 2, 2, "#fff0a0"); }
        if (a.t === "holo") { c.globalAlpha = 0.45 + 0.2 * Math.sin(clock / 120); const col = map.p.accent; px(c, X - 6, Y - 6, 28, 2, col); for (let k = 0; k < 5; k++) px(c, X - 4 + k * 5, Y - 2 + ((clock / 80 + k * 3) % 14), 3, 1, col); px(c, X + 4, Y + 2, 8, 8, col); c.globalAlpha = 1; }
      }
      // props and actors sorted together by where they touch the ground (props first on ties)
      const queue = [];
      if (map) for (const pr of map.props) if (!FLAT_PROPS[pr.t] && PROP[pr.t]) queue.push({ foot: (pr.y + 1) * T, o: 0, pr });
      for (const id in actors) queue.push({ foot: actors[id].y + T, o: 1, a: actors[id] });
      queue.sort((p, q) => p.foot - q.foot || p.o - q.o);
      for (const e of queue) {
        if (e.pr) { const X = e.pr.x * T, Y = e.pr.y * T; let hide = false; for (const b of bubbles) { const sa = actors[b.who]; if (sa && sa.y + T < e.foot && Math.abs(sa.x - X) < 14 && e.foot - (sa.y + T) <= 24) hide = true; } if (hide) c.globalAlpha = 0.4; c.drawImage(propImage(e.pr), X - 16, Y - 40); c.globalAlpha = 1; continue; }
        const a = e.a, fn = KINDS[a.type] || drawHuman;
        let lx = 0, ly = 0; if (a.lunge) { const p = (clock - a.lunge.born) / 340; if (p >= 1) a.lunge = null; else { const k = Math.sin(Math.PI * p) * 0.45; lx = Math.round(a.lunge.tx * k); ly = Math.round(a.lunge.ty * k); } }
        if (a.hurtT != null && clock - a.hurtT < 360) { if (Math.floor((clock - a.hurtT) / 60) % 2) continue; lx += a.dir === "left" ? 2 : -2; }
        if (lx || ly) { c.save(); c.translate(lx, ly); }
        if (a.spec.small && a.type !== "human") { c.save(); c.translate(Math.round(a.x) + 8, Math.round(a.y) + 16); c.scale(0.75, 0.75); fn(c, -8, -16, a.spec, a.dir, a.frame, a.alpha, clock, a); c.restore(); }
        else fn(c, Math.round(a.x), Math.round(a.y), a.spec, a.dir, a.frame, a.alpha, clock, a);
        if (lx || ly) c.restore();
      }
      if (amb) {
        for (const l of amb.leaves) { const x = ((l.x + clock * 0.006) % PW + PW) % PW, y = ((l.y + clock * 0.004 + Math.sin(clock / 800 + l.ph) * 3) % PH + PH) % PH; px(c, Math.round(x), Math.round(y), 2, 1, l.col); }
        if (timeOfDay !== "night") for (const bd of amb.birds) { const x = ((bd.x + clock * bd.v) % (PW + 40)) - 20, y = Math.round(bd.y + Math.sin(clock / 500 + bd.ph) * 3), wing = Math.floor(clock / 180 + bd.ph) % 2; px(c, Math.round(x), y, 1, 1, "#2a2a30"); px(c, Math.round(x) - 2, y - wing, 2, 1, "#2a2a30"); px(c, Math.round(x) + 1, y - wing, 2, 1, "#2a2a30"); }
      }
      for (const q of parts) { if (q.em) continue; c.globalAlpha = Math.max(0, Math.min(1, q.life / q.max)) * (q.smoke ? 0.5 : 1); const s = Math.max(1, Math.round(q.size || 1)); px(c, Math.round(q.x - s / 2), Math.round(q.y - s / 2), s, s, q.col); }
      c.globalAlpha = 1;
      // lighting: a darkness layer with holes cut by each light, then a faint coloured glow
      if (map) {
        const tint = { dawn: ["rgba(255,150,90,", 0.18], dusk: ["rgba(70,40,110,", 0.3], night: ["rgba(8,14,36,", 0.62] }[timeOfDay];
        const indoor = map.type === "tunnel" || map.type === "core" || map.type === "prison";
        const amt = Math.max(tint ? tint[1] : 0, indoor ? 0.45 : 0);
        if (amt > 0) {
          dc.globalCompositeOperation = "source-over"; dc.clearRect(0, 0, PW, PH);
          dc.fillStyle = (tint ? tint[0] : "rgba(8,14,36,") + amt + ")"; dc.fillRect(0, 0, PW, PH);
          if (timeOfDay !== "dawn" || indoor) {
            dc.globalCompositeOperation = "destination-out";
            for (const g of map.glows) { const fl = 1 + 0.04 * Math.sin(clock / 90 + g.x); const base = Math.round(g.r * 1.3), rr = base * fl; dc.drawImage(lightTex(base, null, true), g.x - rr, g.y - rr, rr * 2, rr * 2); }
            dc.globalCompositeOperation = "source-over";
          }
          c.drawImage(darkness, 0, 0);
          if (timeOfDay === "night" || timeOfDay === "dusk" || indoor) {
            c.globalCompositeOperation = "lighter";
            for (const g of map.glows) { const rr = Math.round(g.r); c.drawImage(lightTex(rr, g.col, false), g.x - rr, g.y - rr); }
            c.globalCompositeOperation = "source-over";
          }
        }
      }
      for (const q of parts) { if (!q.em) continue; c.globalAlpha = Math.max(0, Math.min(1, q.life / q.max)); const sz = Math.max(1, Math.round(q.size || 1)); px(c, Math.round(q.x), Math.round(q.y), sz, sz, q.col); } c.globalAlpha = 1;
      for (const tr of tracers) if (tr.delay <= 0) { // integer line so tracers stay crisp
        const col = tr.laser ? "#7ff4ff" : "#fff2a0"; let x0 = Math.round(tr.x1), y0 = Math.round(tr.y1); const x1 = Math.round(tr.x2), y1 = Math.round(tr.y2); const dx = Math.abs(x1 - x0), dy = -Math.abs(y1 - y0), sx2 = x0 < x1 ? 1 : -1, sy2 = y0 < y1 ? 1 : -1; let err = dx + dy, n = 0;
        const frac = 1 - Math.max(0, tr.t) / 120; const skip = tr.laser ? 0 : Math.floor(frac * Math.max(dx, -dy) * 0.6);
        while (n++ < 600) { if (n > skip) { px(c, x0, y0, 1, tr.laser ? 2 : 1, col); } if (x0 === x1 && y0 === y1) break; const e2 = 2 * err; if (e2 >= dy) { err += dy; x0 += sx2; } if (e2 <= dx) { err += dx; y0 += sy2; } }
      }
      for (const f of flashes) { const col = f.laser ? "#bff8ff" : "#fff6c0"; px(c, f.x - 1, f.y - 1, 3, 3, "#ffffff"); px(c, f.x + f.dx * 2, f.y - 2, 3, 5, col); px(c, f.x + f.dx * 4, f.y - 1, 2, 3, col); }
      for (const b of blasts) { const age = clock - b.born, fr = Math.min(4, Math.floor(age / 70)); const rad = Math.round([3, 7, 10, 12, 13][fr] * (b.big ? 1.5 : 1)); const cols = ["#ffffff", "#fff2b0", "#ffb84a", "#e8632e", "#7a3a2c"];
        c.globalAlpha = Math.max(0, 1 - age / 420); disc(b.x, b.y, rad, cols[Math.min(4, fr + 1)]); disc(b.x + (fr % 2 ? 2 : -2), b.y - 1, Math.round(rad * 0.7), cols[fr]); if (fr < 3) disc(b.x, b.y - 1, Math.round(rad * 0.35), "#ffffff"); c.globalAlpha = 1; }
      // weather
      if (weather === "rain") { c.fillStyle = "rgba(180,200,230,0.6)"; for (const w of wparts) c.fillRect(w.x, w.y, 1, 4); }
      else if (weather === "snow") { c.fillStyle = "#fff"; for (const w of wparts) c.fillRect(w.x, w.y, 1 + (w.v > 1.1), 1 + (w.v > 1.1)); }
      else if (weather === "ash") { c.fillStyle = "rgba(120,110,100,0.8)"; for (const w of wparts) c.fillRect(w.x, w.y, 1, 1); }
      else if (weather === "fog") { c.globalAlpha = 0.28 + 0.06 * Math.sin(clock / 900); c.fillStyle = "#c8d0d4"; c.fillRect(-8, -8, PW + 16, PH + 16); c.globalAlpha = 1; }
      // emotes (pixel)
      for (const e of emotes) { const a = actors[e.who]; if (!a) continue; const pat = EMOTE[e.icon] || EMOTE["!"]; const bx = Math.round(a.x + 3), by = Math.round(a.y - (a.type === "mech" ? 28 : a.type === "human" ? (a.spec.small ? 10 : 20) : 12)) - (e.t > 1200 ? (1400 - e.t) / 40 : 5); px(c, bx - 1, by - 1, 11, 9, "#ffffff"); px(c, bx - 1, by + 8, 11, 1, "#888"); px(c, bx + 3, by + 8, 3, 2, "#ffffff"); for (let yy = 0; yy < 5; yy++) for (let xx = 0; xx < 5; xx++) if (pat[yy][xx] === "#") px(c, bx + 2 + xx, by + 1 + yy, 1, 1, EMOTE_COL[e.icon] || "#e83a3a"); }
      if (flash > 0) { c.globalAlpha = flash; c.fillStyle = "#fff"; c.fillRect(-8, -8, PW + 16, PH + 16); c.globalAlpha = 1; }
      c.setTransform(1, 0, 0, 1, 0, 0);
      if (transition) { c.globalAlpha = Math.max(0, transition.left / transition.max); c.drawImage(transition.old, 0, 0); c.globalAlpha = 1; }
      renderOverlay();
    }

    const bustBuf = document.createElement("canvas"); const bb = bustBuf.getContext("2d"); const bustCache = new Map(); const bustKeys = new WeakMap();
    function bustImage(spec, w, h, H, opt) {
      if (spec.type === "avatar") { const c2 = document.createElement("canvas"); c2.width = w; c2.height = h; Busts.draw(c2.getContext("2d"), spec, w / 2, h, H, Object.assign({ time: clock }, opt)); return c2; }
      let base = bustKeys.get(spec); if (!base) { base = JSON.stringify(spec); bustKeys.set(spec, base); }
      const key = base + "|" + w + "|" + opt.facing + opt.mood + opt.mouth + opt.blink; let im = bustCache.get(key);
      if (!im) { im = document.createElement("canvas"); im.width = w; im.height = h; Busts.draw(im.getContext("2d"), spec, w / 2, h, H, opt); if (bustCache.size > 80) bustCache.delete(bustCache.keys().next().value); bustCache.set(key, im); }
      return im;
    }
    function drawCut(s, fs, dpr) {
      const vw = PW * s, vh = PH * s, A = actors[cut.ids[0]], B = actors[cut.ids[1]]; if (!A || !B) return;
      const fadeIn = Math.min(1, (clock - cut.start) / 220), fadeOut = Math.min(1, Math.max(0, (cut.until + 300 - clock) / 300)), al = Math.min(fadeIn, fadeOut);
      o.globalAlpha = al; o.fillStyle = "rgba(8,10,18,0.62)"; o.fillRect(0, 0, vw, vh);
      // diagonal backdrop band
      const grd = o.createLinearGradient(0, 0, vw, vh); grd.addColorStop(0, "rgba(56,198,192,0.10)"); grd.addColorStop(1, "rgba(224,96,58,0.10)"); o.fillStyle = grd; o.beginPath(); o.moveTo(0, vh * 0.12); o.lineTo(vw, vh * 0.02); o.lineTo(vw, vh * 0.86); o.lineTo(0, vh * 0.96); o.closePath(); o.fill();
      const H = vh * 0.8, speakerBubble = bubbles.filter(b => cut.ids.includes(b.who)).pop();
      const st = cut.strike, stP = st ? (clock - st.born) / 420 : 2;
      let jolt = 0;
      [[A, vw * 0.27, "right"], [B, vw * 0.73, "left"]].forEach(([act, x0, facing]) => {
        const talking = speakerBubble && speakerBubble.who === act.id; const active = talking || (st && st.who === act.id && stP < 1) || (!speakerBubble && cut.speaker === act.id);
        let x = x0; if (st && st.who === act.id && stP < 1) x += (facing === "right" ? 1 : -1) * Math.sin(Math.PI * Math.min(1, stP)) * vw * 0.13;
        const hurtAge = cut.hurt[act.id] != null ? clock - cut.hurt[act.id] : 1e9, hurt = hurtAge < 450 ? 1 - hurtAge / 450 : 0; if (hurt) { x += (facing === "right" ? -1 : 1) * hurt * vw * 0.03; jolt = Math.max(jolt, hurt); }
        const bw = Math.ceil(H * 1.25), bh = Math.ceil(H * 1.1); if (bustBuf.width !== bw || bustBuf.height !== bh) { bustBuf.width = bw; bustBuf.height = bh; }
        bb.setTransform(1, 0, 0, 1, 0, 0); bb.clearRect(0, 0, bw, bh);
        const mouthOpen = talking && speakerBubble.t > 250 && Math.floor((speakerBubble.max - speakerBubble.t) / 110) % 2 === 0 ? 0.7 : 0;
        const blink = ((clock + (act.phase || 1) * 1777) % 3900) < 130;
        const mood = (talking && speakerBubble.mood) || (st && st.who === act.id ? "angry" : hurt ? "sad" : "neutral");
        if (hurt) x += Math.sin(clock / 25) * hurt * vw * 0.008;
        bb.drawImage(bustImage(act.spec, bw, bh, H, { facing, mouth: mouthOpen, blink, mood }), 0, 0);
        if (hurt) { bb.globalCompositeOperation = "source-atop"; bb.fillStyle = `rgba(255,80,70,${0.35 * hurt})`; bb.fillRect(0, 0, bw, bh); bb.globalCompositeOperation = "source-over"; }
        if (!active) { bb.globalCompositeOperation = "source-atop"; bb.fillStyle = "rgba(10,12,20,0.5)"; bb.fillRect(0, 0, bw, bh); bb.globalCompositeOperation = "source-over"; }
        o.drawImage(bustBuf, x - bw / 2, vh - bh + vh * 0.04);
      });
      // impact burst and speed lines for strikes
      if (st && stP < 1) {
        const cx = vw / 2, cy = vh * 0.42, dir = actors[st.who] === A ? 1 : -1;
        o.strokeStyle = "rgba(255,255,255,0.55)"; o.lineWidth = Math.max(1, 2 * dpr);
        for (let k = 0; k < 14; k++) { const yy = vh * (0.1 + k * 0.055); o.beginPath(); o.moveTo(cx - dir * vw * (0.45 - (k % 3) * 0.05), yy); o.lineTo(cx - dir * vw * (0.15 + (k % 4) * 0.02), yy); o.stroke(); }
        if (stP > 0.35 && stP < 0.85) { const r = vh * 0.16 * (1 - Math.abs(stP - 0.6) * 2); o.fillStyle = "#fff6c0"; o.beginPath(); for (let k = 0; k < 16; k++) { const ang = k / 16 * Math.PI * 2, rad = k % 2 ? r * 0.45 : r; o.lineTo(cx + Math.cos(ang) * rad, cy + Math.sin(ang) * rad); } o.closePath(); o.fill(); o.fillStyle = "#ffb03a"; o.beginPath(); o.arc(cx, cy, r * 0.32, 0, Math.PI * 2); o.fill(); }
      }
      // dialogue box
      if (speakerBubble) {
        const pad = fs * 0.8, bwid = vw * 0.88, bx = vw * 0.06, bh2 = Math.max(vh * 0.24, fs * 5), by = vh - bh2 - vh * 0.03;
        o.fillStyle = "rgba(12,16,24,0.93)"; o.strokeStyle = "rgba(255,255,255,0.8)"; o.lineWidth = Math.max(1, dpr); o.beginPath(); o.rect(bx, by, bwid, bh2); o.fill(); o.stroke();
        const nf = Math.round(Math.max(fs * 1.2, vh * 0.055)); o.font = `600 ${nf}px ui-monospace, Menlo, Consolas, monospace`;
        const nm = nameFor(speakerBubble.who) || ""; if (nm) { const nw = Math.min(bwid - pad * 2, o.measureText(nm).width + pad * 2); const nx = actors[speakerBubble.who] === A ? bx + pad : bx + bwid - nw - pad; const ny = Math.max(0, by - nf * 1.5); o.fillStyle = "#1d2a2c"; o.fillRect(nx, ny, nw, nf * 1.6); o.strokeRect(nx, ny, nw, nf * 1.6); o.fillStyle = "#ffd36b"; o.save(); o.beginPath(); o.rect(nx, ny, nw, nf * 1.6); o.clip(); o.fillText(nm, nx + pad, ny + nf * 0.25); o.restore(); }
        const wrap = (txt, f) => { o.font = `${f}px ui-monospace, Menlo, Consolas, monospace`; const maxw = bwid - pad * 2, out = []; let line = "";
          for (let w of txt.split(" ")) { while (o.measureText(w).width > maxw && w.length > 1) { let k = w.length - 1; while (k > 1 && o.measureText(w.slice(0, k)).width > maxw) k--; if (line) { out.push(line); line = ""; } out.push(w.slice(0, k)); w = w.slice(k); }
            const t = line ? line + " " + w : w; if (o.measureText(t).width > maxw && line) { out.push(line); line = w; } else line = t; } if (line) out.push(line); return out; };
        let f2 = Math.round(Math.max(fs * 1.3, vh * 0.058)), full = wrap(speakerBubble.text, f2);
        while (f2 > 9 && full.length * f2 * 1.3 > bh2 - pad * 1.5) { f2 -= 1; full = wrap(speakerBubble.text, f2); }
        let left = Math.ceil((speakerBubble.max - speakerBubble.t) / 28); o.fillStyle = "#ffffff";
        full.forEach((l, i) => { if (left <= 0) return; const part = l.slice(0, left); left -= l.length + 1; o.fillText(part, bx + pad, by + pad + i * f2 * 1.3); });
        o.font = `${fs}px ui-monospace, Menlo, Consolas, monospace`;
      }
      o.globalAlpha = 1;
      if (jolt) { /* small screen jolt is carried by the pixel shake */ }
    }
    function renderOverlay() {
      const dpr = window.devicePixelRatio || 1; const rect = canvas.getBoundingClientRect();
      const ow = Math.round(rect.width * dpr), oh = Math.round(rect.height * dpr);
      if (overlay.width !== ow || overlay.height !== oh) { overlay.width = ow; overlay.height = oh; }
      o.setTransform(1, 0, 0, 1, 0, 0); o.clearRect(0, 0, ow, oh);
      const s = Math.min(ow / PW, oh / PH); const offX = (ow - PW * s) / 2 + shakeX * s, offY = (oh - PH * s) / 2 + shakeY * s; o.setTransform(1, 0, 0, 1, offX, offY);
      const fs = Math.max(11 * dpr, Math.round(5.2 * s));
      o.font = `${fs}px ui-monospace, Menlo, Consolas, monospace`; o.textBaseline = "top";
      if (cut) drawCut(s, fs, dpr);
      for (const b of (transition && transition.left > transition.max / 2) ? [] : bubbles) {
        const a = actors[b.who]; if (!a) continue; if (cut && cut.ids.includes(b.who)) continue;
        const name = nameFor(b.who); const maxW = Math.min(PW * s * 0.42, 260 * dpr);
        const words = []; for (const w of String(b.text).split(" ")) { let rest = w; while (o.measureText(rest).width > maxW && rest.length > 1) { let k = rest.length - 1; while (k > 1 && o.measureText(rest.slice(0, k)).width > maxW) k--; words.push(rest.slice(0, k)); rest = rest.slice(k); } words.push(rest); }
        const lines = []; let line = "";
        for (const w of words) { const test = line ? line + " " + w : w; if (o.measureText(test).width > maxW && line) { lines.push(line); line = w; } else line = test; }
        if (line) lines.push(line);
        const lh = fs * 1.25, pad = fs * 0.5; const nameH = name ? lh : 0;
        const bw = Math.max(...lines.map(l => o.measureText(l).width), name ? o.measureText(name).width : 0) + pad * 2;
        const bh = lines.length * lh + pad * 2 + nameH;
        let bx = (a.x + 8) * s - bw / 2, by = (a.y - (a.type === "mech" ? 22 : a.type === "human" ? (a.spec.small ? 2 : 12) : 4)) * s - bh - 6 * dpr;
        const vw = PW * s, vh = PH * s; bx = Math.max(4, Math.min(vw - bw - 4, bx)); if (by < 4) by = (a.y + 18) * s + 6; by = Math.max(4, Math.min(vh - bh - 4, by));
        const fade = Math.min(1, b.t / 200, (b.max - b.t) / 120 + 0.2); o.globalAlpha = fade;
        o.fillStyle = "rgba(14,18,24,0.88)"; o.strokeStyle = "rgba(255,255,255,0.85)"; o.lineWidth = Math.max(1, dpr);
        o.beginPath(); o.rect(bx, by, bw, bh); o.fill(); o.stroke();
        if (name) { o.fillStyle = "#ffd36b"; o.fillText(name, bx + pad, by + pad); }
        o.fillStyle = "#ffffff"; lines.forEach((l, i) => o.fillText(l, bx + pad, by + pad + nameH + i * lh));
        o.globalAlpha = 1;
      }
      if (caption) {
        const a = Math.min(1, caption.t / 400); o.globalAlpha = a; const fs2 = Math.max(12, Math.round(6 * s));
        o.font = `600 ${fs2}px ui-monospace, Menlo, Consolas, monospace`; const tw = o.measureText(caption.text).width;
        o.fillStyle = "rgba(0,0,0,0.6)"; o.fillRect(8 * dpr, 8 * dpr, tw + fs2 * 1.4, fs2 * 1.9);
        o.fillStyle = "#fff"; o.fillText(caption.text, 8 * dpr + fs2 * 0.7, 8 * dpr + fs2 * 0.45); o.globalAlpha = 1;
      }
    }

    function frame(now) { const dt = paused ? 0 : Math.min(64, now - last) * speed; last = now; if (dt) update(dt); render(); requestAnimationFrame(frame); }
    requestAnimationFrame(frame);

    return {
      setScene, run, setSpeed(x) { speed = x; },
      cancel() { token++; settleAll(); bubbles = []; emotes = []; cut = null; for (const id in actors) { actors[id].lunge = null; actors[id].hurtT = null; } for (let i = timers.length - 1; i >= 0; i--) if (timers[i].my !== token) { const tm = timers.splice(i, 1)[0]; tm.res(); } },
      pause(v) { paused = !!v; }, get paused() { return paused; }, setCutins(v) { cutins = !!v; if (!v) cut = null; },
      get token() { return token; },
    };
  }

  window.Stage = { create, CITY, TYPES, GENERIC, EMOTES: Object.keys(EMOTE), W, H };
})();
