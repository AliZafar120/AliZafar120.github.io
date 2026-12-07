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
      const base = { stone: p.ground, plate: shade(p.ground, 0.9), dirt: p.dirt, sand: p.dirt, snow: "#eef4f8", grass: p.grass, wood: "#8a6a48", marble: shade(p.wall, 0.97), road: shade(p.ground, 0.72), circuit: p.ground, deck: "#7a6248" }[kind] || p.ground;
      px(c, x, y, T, T, base);
      if (kind === "stone" || kind === "marble") { px(c, x, y + 15, T, 1, shade(base, 0.85)); px(c, x + 15, y, 1, T, shade(base, 0.85)); if (r() < 0.3) px(c, x + 3 + r() * 9, y + 3 + r() * 9, 2, 1, shade(base, 0.9)); }
      else if (kind === "plate") { px(c, x, y, T, 1, shade(base, 1.12)); px(c, x, y + 15, T, 1, shade(base, 0.75)); px(c, x + 2, y + 2, 1, 1, shade(base, 0.7)); px(c, x + 13, y + 13, 1, 1, shade(base, 0.7)); }
      else if (kind === "dirt" || kind === "sand") { for (let i = 0; i < 5; i++) px(c, x + r() * 15, y + r() * 15, 1, 1, shade(base, 0.82 + r() * 0.3)); }
      else if (kind === "snow") { for (let i = 0; i < 3; i++) px(c, x + r() * 15, y + r() * 15, 1, 1, "#d2e0ea"); }
      else if (kind === "grass") { for (let i = 0; i < 6; i++) px(c, x + r() * 15, y + r() * 14, 1, 2, shade(base, 0.8 + r() * 0.4)); }
      else if (kind === "wood" || kind === "deck") { for (let k = 0; k < 4; k++) px(c, x, y + k * 4 + 3, T, 1, shade(base, 0.78)); px(c, x + ((y / T) % 2 ? 5 : 11), y, 1, T, shade(base, 0.7)); }
      else if (kind === "road") { if (r() < 0.15) px(c, x + 2, y + 7, 12, 1, shade(base, 1.2)); }
      else if (kind === "circuit") { px(c, x + 7, y, 1, T, shade(p.accent, 0.35)); px(c, x, y + 7, T, 1, shade(p.accent, 0.35)); if (r() < 0.4) px(c, x + 6, y + 6, 3, 3, shade(p.accent, 0.55)); }
    },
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

  /* ---------- props (drawn on map layer; some animated) ---------- */
  const PROP = {
    lamp(c, x, y, p) { px(c, x + 7, y + 2, 2, 13, "#3a3f44"); px(c, x + 5, y, 6, 3, "#2c3034"); px(c, x + 6, y + 2, 4, 2, p.window); px(c, x + 5, y + 14, 6, 2, "#2c3034"); },
    crate(c, x, y) { px(c, x + 2, y + 4, 12, 11, "#9a7446"); px(c, x + 2, y + 4, 12, 1, "#c09160"); px(c, x + 2, y + 9, 12, 1, "#6e5232"); px(c, x + 7, y + 4, 1, 11, "#6e5232"); },
    barrel(c, x, y) { px(c, x + 4, y + 4, 8, 11, "#6a7a5a"); px(c, x + 4, y + 6, 8, 1, "#45503a"); px(c, x + 4, y + 12, 8, 1, "#45503a"); px(c, x + 5, y + 4, 6, 1, "#8a9a76"); },
    tree(c, x, y, p) { px(c, x + 7, y + 9, 2, 7, "#5a3f28"); px(c, x + 3, y + 1, 10, 9, shade(p.grass, 0.8)); px(c, x + 5, y, 6, 2, shade(p.grass, 1.05)); px(c, x + 4, y + 3, 3, 3, shade(p.grass, 1.15)); },
    pine(c, x, y) { px(c, x + 7, y + 12, 2, 4, "#4a3626"); px(c, x + 6, y, 4, 4, "#2f5a48"); px(c, x + 4, y + 4, 8, 4, "#2a5242"); px(c, x + 2, y + 8, 12, 4, "#244a3c"); px(c, x + 5, y + 1, 2, 2, "#ffffff"); px(c, x + 3, y + 8, 3, 1, "#ffffff"); },
    terminal(c, x, y, p) { px(c, x + 2, y + 3, 12, 12, "#2a333c"); px(c, x + 3, y + 4, 10, 6, shade(p.accent, 0.8)); px(c, x + 4, y + 5, 6, 1, "#e8ffff"); px(c, x + 4, y + 7, 4, 1, "#e8ffff"); px(c, x + 4, y + 12, 8, 1, "#11171c"); },
    pipe(c, x, y) { px(c, x, y + 5, T, 6, "#7a7f84"); px(c, x, y + 5, T, 1, "#a8adb2"); px(c, x, y + 10, T, 1, "#4a4f54"); px(c, x + 12, y + 4, 3, 8, "#5e6368"); },
    furnace(c, x, y) { px(c, x + 1, y + 1, 14, 15, "#3a3330"); px(c, x + 3, y + 6, 10, 8, "#ff7a2a"); px(c, x + 4, y + 8, 8, 5, "#ffd05a"); px(c, x + 1, y + 1, 14, 2, "#55493f"); },
    crane(c, x, y, p) { px(c, x + 7, y, 2, T, p.accent); px(c, x + 3, y + 2, 10, 2, p.accent); px(c, x + 3, y + 4, 1, 6, "#333"); px(c, x + 2, y + 10, 3, 2, "#333"); },
    banner(c, x, y, p) { px(c, x + 7, y, 1, T, "#555"); px(c, x + 3, y + 1, 9, 10, p.accent); px(c, x + 5, y + 4, 5, 4, "#ffffff"); px(c, x + 6, y + 5, 3, 2, p.accent); },
    statue(c, x, y, p) { px(c, x + 3, y + 11, 10, 5, shade(p.wall, 0.8)); px(c, x + 6, y + 2, 4, 9, shade(p.wall, 0.95)); px(c, x + 6, y, 4, 3, shade(p.wall, 1.05)); px(c, x + 4, y + 4, 2, 4, shade(p.wall, 0.95)); },
    rubble(c, x, y, p, r) { for (let i = 0; i < 6; i++) px(c, x + r() * 12, y + 6 + r() * 8, 3 + r() * 3, 2 + r() * 2, shade(p.wallDark, 0.8 + r() * 0.5)); },
    crater(c, x, y) { px(c, x + 2, y + 5, 12, 8, "#3b332c"); px(c, x + 4, y + 7, 8, 4, "#241e19"); px(c, x + 2, y + 5, 12, 1, "#5a4d40"); },
    wreck(c, x, y) { px(c, x + 1, y + 7, 14, 7, "#4d5258"); px(c, x + 4, y + 3, 7, 5, "#5d636a"); px(c, x + 2, y + 13, 3, 3, "#2a2e32"); px(c, x + 11, y + 13, 3, 3, "#2a2e32"); px(c, x + 6, y + 5, 3, 1, "#ff5a3a"); },
    tent(c, x, y, p) { px(c, x + 1, y + 6, 14, 10, shade(p.dirt, 0.75)); px(c, x + 3, y + 3, 10, 3, shade(p.dirt, 0.85)); px(c, x + 6, y + 9, 4, 7, "#2a241e"); },
    table(c, x, y) { px(c, x, y + 5, T, 6, "#7a5a3a"); px(c, x, y + 5, T, 1, "#a07850"); px(c, x + 1, y + 11, 2, 5, "#5a4028"); px(c, x + 13, y + 11, 2, 5, "#5a4028"); },
    bed(c, x, y) { px(c, x + 1, y + 2, 14, 13, "#6a4a32"); px(c, x + 2, y + 3, 12, 11, "#c8cfd8"); px(c, x + 3, y + 4, 10, 3, "#f2f4f6"); },
    pillar(c, x, y, p) { px(c, x + 4, y, 8, T, shade(p.wall, 1.02)); px(c, x + 4, y, 2, T, shade(p.wall, 0.85)); px(c, x + 3, y, 10, 2, shade(p.wall, 0.9)); px(c, x + 3, y + 14, 10, 2, shade(p.wall, 0.9)); },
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
    const props = [], anim = [], glows = [];
    const fill = (x0, y0, x1, y1, t) => { for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) if (g[y] && g[y][x]) g[y][x] = t; };
    const prop = (t, x, y) => { props.push({ t, x, y }); if (t === "lamp" || t === "furnace" || t === "terminal" || t === "screen" || t === "corenode") glows.push({ x: x * T + 8, y: y * T + (t === "lamp" ? 3 : 8), r: t === "lamp" ? 26 : 20, col: t === "furnace" ? "#ff8a3a" : (t === "lamp" ? p.window : p.accent) }); };
    const fire = (x, y) => { anim.push({ t: "fire", x, y }); glows.push({ x: x * T + 8, y: y * T + 10, r: 30, col: "#ff8a3a" }); };
    const facadeRow = (y0, y1) => { fill(0, y0, W - 1, y0, ["roof"]); fill(0, y0 + 1, W - 1, y1, ["facade"]); for (let x = 2; x < W; x += 5 + Math.floor(r() * 3)) g[y1][x] = ["door"]; };
    const floorKind = city === "hollowmarch" ? "snow" : city === "sunder" ? "sand" : city === "fringe" ? "dirt" : city === "concord-core" ? "circuit" : "stone";
    fill(0, 0, W - 1, H - 1, ["floor", floorKind]);
    switch (type) {
      case "plaza": facadeRow(0, 2); prop("statue", 9, 3); prop("statue", 10, 3); for (let x = 2; x < W; x += 5) { prop("lamp", x, 4); prop("lamp", x, 10); } prop("banner", 6, 3); prop("banner", 13, 3); break;
      case "street": facadeRow(0, 2); fill(0, 6, W - 1, 8, ["floor", "road"]); facadeRow(10, 11); g[10] = g[10].map(() => ["roof"]); for (let x = 1; x < W; x += 6) prop("lamp", x, 4); prop("crate", 16, 9); prop("barrel", 3, 9); break;
      case "garden": fill(0, 0, W - 1, H - 1, ["floor", "grass"]); fill(0, 6, W - 1, 6, ["floor", "stone"]); fill(9, 0, 10, H - 1, ["floor", "stone"]); for (let i = 0; i < 9; i++) { const x = Math.floor(r() * W), y = Math.floor(r() * H); if (g[y][x][1] === "grass" && (y < 4 || y > 8)) prop("tree", x, y); } prop("statue", 9, 5); prop("lamp", 8, 4); prop("lamp", 11, 8); break;
      case "slum": fill(0, 0, W - 1, H - 1, ["floor", "dirt"]); for (let x = 0; x < W; x++) { if (r() < 0.7) g[0][x] = ["shack"]; if (r() < 0.5) g[1][x] = ["shack"]; if (r() < 0.4) g[11][x] = ["shack"]; } for (let i = 0; i < 6; i++) prop(r() < 0.5 ? "barrel" : "crate", Math.floor(r() * W), 2 + Math.floor(r() * 2)); fire(4, 9); fire(15, 3); prop("fence", 10, 10); prop("fence", 11, 10); break;
      case "foundry": fill(0, 0, W - 1, H - 1, ["floor", "plate"]); fill(0, 0, W - 1, 1, ["wallblock"]); for (let x = 0; x < W; x++) prop("pipe", x, 2); prop("furnace", 3, 3); prop("furnace", 8, 3); prop("furnace", 14, 3); prop("crate", 17, 9); prop("crate", 18, 9); prop("barrel", 1, 10); break;
      case "harbor": fill(0, 0, W - 1, 1, ["facade"]); fill(0, 0, W - 1, 0, ["roof"]); fill(0, 9, W - 1, H - 1, ["water"]); fill(0, 6, W - 1, 8, ["floor", "deck"]); prop("crane", 3, 2); prop("crane", 15, 2); for (let i = 0; i < 5; i++) prop("crate", 6 + i * 2, 3 + (i % 2)); prop("lamp", 1, 5); prop("lamp", 18, 5); break;
      case "council": fill(0, 0, W - 1, H - 1, ["floor", "marble"]); fill(0, 0, W - 1, 1, ["wallblock"]); for (let y = 2; y < H; y += 3) { prop("pillar", 1, y); prop("pillar", 18, y); } for (let x = 6; x <= 13; x++) prop("table", x, 3); prop("banner", 9, 1); prop("banner", 10, 1); break;
      case "control": fill(0, 0, W - 1, H - 1, ["floor", "plate"]); fill(0, 0, W - 1, 0, ["wallblock"]); for (let x = 2; x < 18; x++) prop(x >= 8 && x <= 11 ? "screen" : "terminal", x, 1); for (let x = 3; x < 17; x += 3) prop("desk", x, 5); anim.push({ t: "holo", x: 10, y: 3 }); break;
      case "barracks": fill(0, 0, W - 1, H - 1, ["floor", "wood"]); fill(0, 0, W - 1, 1, ["wallblock"]); for (let x = 1; x < W; x += 3) prop("bed", x, 2); prop("table", 9, 8); prop("table", 10, 8); prop("crate", 18, 10); break;
      case "home": fill(0, 0, W - 1, H - 1, ["floor", "wood"]); fill(0, 0, W - 1, 1, ["wallblock"]); fill(0, 0, 0, H - 1, ["wallblock"]); fill(W - 1, 0, W - 1, H - 1, ["wallblock"]); prop("bed", 2, 2); prop("table", 9, 5); prop("table", 10, 5); prop("lamp", 13, 2); prop("crate", 17, 9); break;
      case "wall": fill(0, 0, W - 1, 3, ["wallblock"]); g[3][9] = ["floor", "road"]; g[3][10] = ["floor", "road"]; g[2][9] = ["floor", "road"]; g[2][10] = ["floor", "road"]; fill(9, 4, 10, H - 1, ["floor", "road"]); prop("banner", 7, 2); prop("banner", 12, 2); prop("lamp", 6, 4); prop("lamp", 13, 4); prop("fence", 2, 6); prop("fence", 3, 6); prop("fence", 16, 6); prop("fence", 17, 6); break;
      case "battlefield": fill(0, 0, W - 1, H - 1, ["floor", "dirt"]); for (let i = 0; i < 7; i++) prop("crater", Math.floor(r() * W), Math.floor(r() * H)); for (let i = 0; i < 6; i++) prop("rubble", Math.floor(r() * W), Math.floor(r() * H)); prop("wreck", 15, 3); prop("wreck", 4, 9); fire(6, 2); fire(13, 9); break;
      case "wasteland": fill(0, 0, W - 1, H - 1, ["floor", city === "hollowmarch" ? "snow" : "sand"]); for (let i = 0; i < 8; i++) prop("rock", Math.floor(r() * W), Math.floor(r() * H)); prop("rail", 0, 10); for (let x = 1; x < W; x++) prop("rail", x, 10); break;
      case "tunnel": fill(0, 0, W - 1, H - 1, ["floor", "plate"]); fill(0, 0, W - 1, 2, ["wallblock"]); fill(0, 10, W - 1, H - 1, ["wallblock"]); for (let x = 0; x < W; x++) prop("rail", x, 6); for (let x = 2; x < W; x += 6) prop("lamp", x, 3); break;
      case "rooftop": fill(0, 0, W - 1, 2, ["facade"]); fill(0, 3, W - 1, H - 1, ["roof"]); prop("pipe", 2, 5); prop("pipe", 3, 5); prop("crate", 15, 8); prop("terminal", 17, 4); prop("lamp", 8, 3); break;
      case "camp": fill(0, 0, W - 1, H - 1, ["floor", city === "hollowmarch" ? "snow" : "dirt"]); prop("tent", 3, 2); prop("tent", 7, 2); prop("tent", 13, 2); prop("tent", 16, 9); fire(10, 7); prop("crate", 2, 9); prop("barrel", 18, 3); for (let i = 0; i < 4; i++) prop(city === "hollowmarch" ? "pine" : "tree", Math.floor(r() * W), 0); break;
      case "snowfield": fill(0, 0, W - 1, H - 1, ["floor", "snow"]); for (let i = 0; i < 10; i++) { const y = r() < 0.5 ? Math.floor(r() * 3) : 9 + Math.floor(r() * 3); prop("pine", Math.floor(r() * W), y); } prop("rock", 12, 5); break;
      case "core": fill(0, 0, W - 1, H - 1, ["floor", "circuit"]); fill(0, 0, W - 1, 1, ["wallblock"]); prop("corenode", 9, 2); prop("corenode", 10, 2); for (let y = 3; y < H; y += 4) { prop("screen", 1, y); prop("screen", 18, y); } anim.push({ t: "holo", x: 10, y: 4 }); break;
      case "train": fill(0, 0, W - 1, 3, ["facade"]); fill(0, 0, W - 1, 0, ["roof"]); fill(0, 9, W - 1, 9, ["floor", "plate"]); for (let x = 0; x < W; x++) { prop("rail", x, 10); prop("railcar", x, 10 - 1); } prop("lamp", 3, 4); prop("lamp", 16, 4); prop("banner", 10, 3); break;
      case "market": facadeRow(0, 2); for (let x = 2; x < 18; x += 3) { prop("stall", x, 4); prop("stall", x, 9); } prop("lamp", 1, 6); prop("lamp", 18, 6); break;
      case "prison": fill(0, 0, W - 1, H - 1, ["floor", "plate"]); fill(0, 0, W - 1, 0, ["wallblock"]); for (let x = 0; x < W; x++) if (x % 4 !== 0) prop("bars", x, 3); prop("terminal", 10, 1); prop("lamp", 2, 1); prop("lamp", 17, 1); break;
      case "academy": facadeRow(0, 2); fill(0, 3, W - 1, H - 1, ["floor", "marble"]); prop("banner", 4, 3); prop("banner", 15, 3); for (let x = 3; x < 17; x += 4) prop("desk", x, 8); prop("statue", 10, 3); break;
    }
    return { p, g, props, anim, glows, city, type, cityName: p.name, time };
  }

  /* ---------- sprites ---------- */
  const SKIN = { pale: "#f2d6c0", light: "#e8c2a0", tan: "#c99a6e", brown: "#9a6a44", dark: "#6a4630" };
  function drawHuman(c, x, y, s, dir, frame, alpha) {
    c.globalAlpha = alpha;
    const skin = SKIN[s.skin] || s.skin || SKIN.light, hair = s.hair || "#3a2a20", coat = s.coat || "#4a6a8a", pants = s.pants || "#2a3038", acc = s.accent || "#d0d0d0";
    const step = frame % 2 ? 1 : 0;
    // shadow
    c.globalAlpha = alpha * 0.25; px(c, x + 3, y + 14, 10, 2, "#000"); c.globalAlpha = alpha;
    // legs
    if (dir === "left" || dir === "right") { px(c, x + 6, y + 12, 2, 3 - step, pants); px(c, x + 8, y + 12, 2, 2 + step, pants); }
    else { px(c, x + 5, y + 12, 2, 3 - step, pants); px(c, x + 9, y + 12, 2, 2 + step, pants); }
    px(c, x + 5, y + 15 - step, 2, 1, "#1a1a1a"); px(c, x + 9, y + 14 + step, 2, 1, "#1a1a1a");
    // body
    px(c, x + 4, y + 7, 8, 6, coat); px(c, x + 4, y + 7, 8, 1, shade(coat, 1.2));
    if (s.style === "warden") { px(c, x + 7, y + 8, 2, 4, acc); }
    else if (s.style === "rebel") { px(c, x + 4, y + 7, 8, 2, acc); }
    else { px(c, x + 7, y + 8, 1, 5, shade(coat, 0.75)); }
    // arms
    const armSwing = step ? 1 : 0;
    if (dir !== "right") px(c, x + 3, y + 8 + armSwing, 1, 4, shade(coat, 0.85));
    if (dir !== "left") px(c, x + 12, y + 8 + (1 - armSwing), 1, 4, shade(coat, 0.85));
    // head
    px(c, x + 5, y + 2, 6, 6, skin);
    // hair by style
    const hs = s.hairStyle || "short";
    if (hs === "helmet") { px(c, x + 4, y + 1, 8, 4, acc); px(c, x + 4, y + 5, 1, 2, acc); px(c, x + 11, y + 5, 1, 2, acc); if (dir !== "up") px(c, x + 5, y + 4, 6, 1, "#20303a"); }
    else if (hs === "hood") { px(c, x + 4, y + 1, 8, 3, coat); px(c, x + 4, y + 4, 1, 4, coat); px(c, x + 11, y + 4, 1, 4, coat); }
    else {
      px(c, x + 5, y + 1, 6, 2, hair);
      if (hs === "long") { px(c, x + 4, y + 2, 1, 6, hair); px(c, x + 11, y + 2, 1, 6, hair); }
      if (hs === "spiky") { px(c, x + 5, y, 1, 1, hair); px(c, x + 7, y, 1, 1, hair); px(c, x + 9, y, 1, 1, hair); px(c, x + 4, y + 2, 1, 2, hair); px(c, x + 11, y + 2, 1, 2, hair); }
      if (hs === "tied") { px(c, x + 4, y + 2, 1, 3, hair); px(c, x + 11, y + 2, 1, 3, hair); if (dir !== "down") px(c, dir === "left" ? x + 11 : x + 3, y + 3, 2, 3, hair); }
      if (hs === "bald") { px(c, x + 5, y + 1, 6, 2, skin); }
      if (hs === "grey") { px(c, x + 5, y + 1, 6, 2, "#b8bcc0"); }
    }
    if (dir === "up") { px(c, x + 5, y + 2, 6, 4, hs === "helmet" ? acc : (hs === "hood" ? coat : hair)); }
    else {
      const ey = y + 5;
      if (dir === "down") { px(c, x + 6, ey, 1, 1, "#1a1a1a"); px(c, x + 9, ey, 1, 1, "#1a1a1a"); }
      else if (dir === "left") { px(c, x + 6, ey, 1, 1, "#1a1a1a"); px(c, x + 5, y + 2, 1, 3, hs === "hood" ? coat : hair); }
      else { px(c, x + 9, ey, 1, 1, "#1a1a1a"); px(c, x + 10, y + 2, 1, 3, hs === "hood" ? coat : hair); }
      if (s.scar) px(c, x + (dir === "left" ? 6 : 8), y + 4, 1, 2, "#a04a40");
      if (s.glasses) { px(c, x + 5, ey, 3, 1, "#2a2a2a"); px(c, x + 8, ey, 3, 1, "#2a2a2a"); }
    }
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
    let map = null, actors = Object.create(null), paused = false, parts = [], bubbles = [], emotes = [], tracers = [], weather = "clear", wparts = [], flash = 0, shake = 0, caption = null, speed = 1, token = 0, timeOfDay = "day";
    let clock = 0, last = performance.now();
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
      const loc = map.city + "/" + map.type; const r = rng(loc + "#tiles"); const night = time === "night" || time === "dusk";
      for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
        const [t, kind] = map.g[y][x]; const X = x * T, Y = y * T;
        if (t === "floor") TILE.floor(mc, X, Y, map.p, r, kind);
        else if (t === "water") TILE.water(mc, X, Y, map.p, r);
        else if (t === "facade") TILE.facade(mc, X, Y, map.p, r, night);
        else TILE[t](mc, X, Y, map.p, r, night);
      }
      for (const pr of map.props) if (PROP[pr.t]) PROP[pr.t](mc, pr.x * T, pr.y * T, map.p, r);
    }

    function setScene(sc) {
      settleAll(); token++; actors = Object.create(null); parts = []; bubbles = []; emotes = []; tracers = []; flash = 0; shake = 0;
      timeOfDay = sc.time || "day"; buildMap(sc.location, timeOfDay); setWeather(sc.weather || "clear");
      for (const a of sc.cast || []) addActor(a.id, a.kind, a.at, a.face || "down");
      const nm = (sc.caption != null) ? sc.caption : (map.cityName + (map.type ? " · " + map.type.replace(/-/g, " ") : ""));
      if (nm) caption = { text: nm, t: 2600 };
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
    function budget() { if (parts.length > 700) parts.splice(0, parts.length - 700); }
    function explosion(x, y, big) { budget(); const cx = x * T + 8, cy = y * T + 8; const n = big ? 70 : 40; for (let i = 0; i < n; i++) { const ang = Math.random() * 6.28, sp = 0.4 + Math.random() * (big ? 2.4 : 1.6); parts.push({ x: cx, y: cy, vx: Math.cos(ang) * sp, vy: Math.sin(ang) * sp - 0.3, life: 500 + Math.random() * 500, max: 1000, col: ["#fff6c0", "#ffd05a", "#ff8a3a", "#e0402a"][i % 4], g: 0.002 }); } for (let i = 0; i < 20; i++) parts.push({ x: cx + (Math.random() - 0.5) * 10, y: cy, vx: (Math.random() - 0.5) * 0.3, vy: -0.25 - Math.random() * 0.3, life: 1400, max: 1400, col: "#5a5a5a", size: 3, smoke: true }); flash = Math.max(flash, big ? 0.6 : 0.35); shake = Math.max(shake, big ? 7 : 4); }
    function smoke(x, y) { for (let i = 0; i < 18; i++) parts.push({ x: x * T + 8 + (Math.random() - 0.5) * 12, y: y * T + 10, vx: (Math.random() - 0.5) * 0.15, vy: -0.15 - Math.random() * 0.2, life: 2200, max: 2200, col: "#6a6a6a", size: 3, smoke: true }); }
    function sparks(x, y) { for (let i = 0; i < 24; i++) { const a = Math.random() * 6.28; parts.push({ x: x * T + 8, y: y * T + 8, vx: Math.cos(a) * 1.4, vy: Math.sin(a) * 1.4, life: 300 + Math.random() * 300, max: 600, col: i % 2 ? "#fff6a0" : "#ffb03a", g: 0.004 }); } }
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
        case "spawn": if (actors[cmd.id || cmd.who]) settle(actors[cmd.id || cmd.who]); addActor(cmd.id || cmd.who, cmd.kind, cmd.at, cmd.face); if (!instant && cmd.fx) exec({ cmd: "fx", type: cmd.fx, at: cmd.at }, my, false); return instant ? Promise.resolve() : wait(150, my);
        case "despawn": if (!a) return Promise.resolve(); settle(a); if (instant) { delete actors[cmd.who]; return Promise.resolve(); } if (cmd.fx === "explode") { explosion(a.x / T, a.y / T, false); delete actors[cmd.who]; return wait(300, my); } a.fade = -1; return wait(600, my).then(() => { if (actors[cmd.who] === a) delete actors[cmd.who]; });
        case "say": if (instant || !a) return Promise.resolve(); { const ms = cmd.ms || Math.min(4200, 1200 + cmd.text.length * 45); bubbles.push({ who: cmd.who, text: cmd.text, t: ms, max: ms }); return wait(ms, my); }
        case "emote": if (instant || !a) return Promise.resolve(); emotes.push({ who: cmd.who, icon: cmd.icon, t: 1400 }); return wait(cmd.ms || 900, my);
        case "weather": setWeather(cmd.type); return Promise.resolve();
        case "time": timeOfDay = cmd.time; if (map) paintMap(timeOfDay); return Promise.resolve();
        case "wait": return instant ? Promise.resolve() : wait(cmd.ms || 500, my);
        case "caption": if (!instant) caption = { text: cmd.text, t: cmd.ms || 2600 }; return Promise.resolve();
        case "shake": if (!instant) shake = cmd.power || 5; return instant ? Promise.resolve() : wait(250, my);
        case "fx": {
          if (instant) { if (cmd.type === "fire" && cmd.persist) fireAt(cmd.at[0], cmd.at[1], 1e9); return Promise.resolve(); }
          const at = cmd.at || [10, 6];
          if (cmd.type === "explosion") explosion(at[0], at[1], !!cmd.big);
          else if (cmd.type === "smoke") smoke(at[0], at[1]);
          else if (cmd.type === "sparks") sparks(at[0], at[1]);
          else if (cmd.type === "fire") fireAt(at[0], at[1], cmd.persist ? 1e9 : cmd.ms);
          else if (cmd.type === "flash") flash = 0.8;
          else if (cmd.type === "gunfire" || cmd.type === "laser") { const to = cmd.to || [at[0] + 4, at[1]]; for (let i = 0; i < Math.min(12, cmd.count || 4); i++) tracers.push({ x1: at[0] * T + 8, y1: at[1] * T + 7, x2: to[0] * T + 8, y2: to[1] * T + 7, t: 140, delay: i * 160, laser: cmd.type === "laser" }); if (cmd.type === "gunfire") wait(200, my).then(() => { if (my === token) sparks(to[0], to[1]); }); }
          else if (cmd.type === "emp") { const cx = at[0] * T + 8, cy = at[1] * T + 8; for (let i = 0; i < 48; i++) { const ang = i / 48 * 6.28; parts.push({ x: cx, y: cy, vx: Math.cos(ang) * 1.2, vy: Math.sin(ang) * 1.2, life: 700, max: 700, col: "#9ff0ff" }); } flash = 0.3; }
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
      for (let i = parts.length - 1; i >= 0; i--) { const q = parts[i]; q.life -= dt; if (q.life <= 0) { parts.splice(i, 1); continue; } q.x += q.vx * dt / 16; q.y += q.vy * dt / 16; if (q.g) q.vy += q.g * dt; if (q.smoke) q.size = 3 + (1 - q.life / q.max) * 4; }
      for (let i = tracers.length - 1; i >= 0; i--) { const tr = tracers[i]; if (tr.delay > 0) { tr.delay -= dt; continue; } tr.t -= dt; if (tr.t <= 0) tracers.splice(i, 1); }
      for (let i = bubbles.length - 1; i >= 0; i--) { bubbles[i].t -= dt; if (bubbles[i].t <= 0) bubbles.splice(i, 1); }
      for (let i = emotes.length - 1; i >= 0; i--) { emotes[i].t -= dt; if (emotes[i].t <= 0) emotes.splice(i, 1); }
      if (map) { map.anim = map.anim.filter(a => !a.until || a.until > clock); map.glows = map.glows.filter(g => !g.until || g.until > clock); }
      flash = Math.max(0, flash - dt / 600); shake = Math.max(0, shake - dt / 60);
      if (caption) { caption.t -= dt; if (caption.t <= 0) caption = null; }
      for (const w of wparts) {
        if (weather === "rain") { w.y += 4 * w.v * dt / 16; w.x -= 1 * dt / 16; } else if (weather === "snow") { w.y += 0.5 * w.v * dt / 16; w.x += Math.sin((clock + w.v * 1000) / 600) * 0.3; } else if (weather === "ash") { w.y += 0.35 * w.v * dt / 16; w.x += 0.2 * dt / 16; }
        if (w.y > PH) { w.y = -4; w.x = Math.random() * PW; } if (w.x < 0) w.x += PW; if (w.x > PW) w.x -= PW;
      }
    }

    function render() {
      c.setTransform(1, 0, 0, 1, 0, 0); c.fillStyle = "#000"; c.fillRect(0, 0, PW, PH);
      const sx = shake ? Math.round((Math.random() - 0.5) * shake) : 0, sy = shake ? Math.round((Math.random() - 0.5) * shake) : 0;
      c.setTransform(1, 0, 0, 1, sx, sy);
      if (map) c.drawImage(mapLayer, 0, 0);
      if (map) for (const a of map.anim) {
        const X = a.x * T, Y = a.y * T;
        if (a.t === "fire") { const f = Math.floor(clock / 110) % 3; px(c, X + 4, Y + 10, 8, 5, "#4a2a1a"); px(c, X + 5, Y + 6 - f, 6, 6 + f, "#ff6a2a"); px(c, X + 6, Y + 8 - f, 4, 4 + f, "#ffb03a"); px(c, X + 7, Y + 10 - f, 2, 2, "#fff0a0"); }
        if (a.t === "holo") { c.globalAlpha = 0.45 + 0.2 * Math.sin(clock / 120); const col = map.p.accent; px(c, X - 6, Y - 6, 28, 2, col); for (let k = 0; k < 5; k++) px(c, X - 4 + k * 5, Y - 2 + ((clock / 80 + k * 3) % 14), 3, 1, col); px(c, X + 4, Y + 2, 8, 8, col); c.globalAlpha = 1; }
      }
      // actors sorted by y
      const list = Object.values(actors).sort((a, b) => a.y - b.y);
      for (const a of list) {
        const fn = KINDS[a.type] || drawHuman;
        if (a.spec.small) { c.save(); c.translate(a.x + 8, a.y + 16); c.scale(0.75, 0.75); fn(c, -8, -16, a.spec, a.dir, a.frame, a.alpha, clock); c.restore(); }
        else fn(c, Math.round(a.x), Math.round(a.y), a.spec, a.dir, a.frame, a.alpha, clock);
      }
      for (const tr of tracers) if (tr.delay <= 0) { c.strokeStyle = tr.laser ? "#7ff4ff" : "#fff2a0"; c.lineWidth = tr.laser ? 2 : 1; c.beginPath(); c.moveTo(tr.x1, tr.y1); c.lineTo(tr.x2, tr.y2); c.stroke(); px(c, tr.x1 - 1, tr.y1 - 1, 3, 3, "#fff"); }
      for (const q of parts) { c.globalAlpha = Math.max(0, Math.min(1, q.life / q.max)) * (q.smoke ? 0.5 : 1); const s = q.size || 1.5; px(c, q.x - s / 2, q.y - s / 2, s, s, q.col); }
      c.globalAlpha = 1;
      // time of day tint + glows
      const tint = { dawn: ["#ff9a5a", 0.22], day: null, dusk: ["#6a3a8a", 0.26], night: ["#0a1430", 0.5] }[timeOfDay];
      if (tint) { c.globalAlpha = tint[1]; c.fillStyle = tint[0]; c.fillRect(-8, -8, PW + 16, PH + 16); c.globalAlpha = 1; }
      if (map && (timeOfDay === "night" || timeOfDay === "dusk" || map.type === "core" || map.type === "tunnel")) {
        c.globalCompositeOperation = "lighter";
        for (const g of map.glows) { const gr = c.createRadialGradient(g.x, g.y, 0, g.x, g.y, g.r); gr.addColorStop(0, g.col + "66"); gr.addColorStop(1, g.col + "00"); c.fillStyle = gr; c.fillRect(g.x - g.r, g.y - g.r, g.r * 2, g.r * 2); }
        c.globalCompositeOperation = "source-over";
      }
      // weather
      if (weather === "rain") { c.fillStyle = "rgba(180,200,230,0.6)"; for (const w of wparts) c.fillRect(w.x, w.y, 1, 4); }
      else if (weather === "snow") { c.fillStyle = "#fff"; for (const w of wparts) c.fillRect(w.x, w.y, 1 + (w.v > 1.1), 1 + (w.v > 1.1)); }
      else if (weather === "ash") { c.fillStyle = "rgba(120,110,100,0.8)"; for (const w of wparts) c.fillRect(w.x, w.y, 1, 1); }
      else if (weather === "fog") { c.globalAlpha = 0.28 + 0.06 * Math.sin(clock / 900); c.fillStyle = "#c8d0d4"; c.fillRect(-8, -8, PW + 16, PH + 16); c.globalAlpha = 1; }
      // emotes (pixel)
      for (const e of emotes) { const a = actors[e.who]; if (!a) continue; const pat = EMOTE[e.icon] || EMOTE["!"]; const bx = Math.round(a.x + 3), by = Math.round(a.y - (a.type === "mech" ? 28 : 12)) - (e.t > 1200 ? (1400 - e.t) / 40 : 5); px(c, bx - 1, by - 1, 11, 9, "#ffffff"); px(c, bx - 1, by + 8, 11, 1, "#888"); px(c, bx + 3, by + 8, 3, 2, "#ffffff"); for (let yy = 0; yy < 5; yy++) for (let xx = 0; xx < 5; xx++) if (pat[yy][xx] === "#") px(c, bx + 2 + xx, by + 1 + yy, 1, 1, EMOTE_COL[e.icon] || "#e83a3a"); }
      if (flash > 0) { c.globalAlpha = flash; c.fillStyle = "#fff"; c.fillRect(-8, -8, PW + 16, PH + 16); c.globalAlpha = 1; }
      c.setTransform(1, 0, 0, 1, 0, 0);
      renderOverlay();
    }

    function renderOverlay() {
      const dpr = window.devicePixelRatio || 1; const rect = canvas.getBoundingClientRect();
      const ow = Math.round(rect.width * dpr), oh = Math.round(rect.height * dpr);
      if (overlay.width !== ow || overlay.height !== oh) { overlay.width = ow; overlay.height = oh; }
      o.setTransform(1, 0, 0, 1, 0, 0); o.clearRect(0, 0, ow, oh);
      const s = ow / PW; const fs = Math.max(11 * dpr, Math.round(5.2 * s));
      o.font = `${fs}px ui-monospace, Menlo, Consolas, monospace`; o.textBaseline = "top";
      for (const b of bubbles) {
        const a = actors[b.who]; if (!a) continue;
        const name = nameFor(b.who); const maxW = Math.min(ow * 0.42, 260 * dpr);
        const words = []; for (const w of String(b.text).split(" ")) { let rest = w; while (o.measureText(rest).width > maxW && rest.length > 1) { let k = rest.length - 1; while (k > 1 && o.measureText(rest.slice(0, k)).width > maxW) k--; words.push(rest.slice(0, k)); rest = rest.slice(k); } words.push(rest); }
        const lines = []; let line = "";
        for (const w of words) { const test = line ? line + " " + w : w; if (o.measureText(test).width > maxW && line) { lines.push(line); line = w; } else line = test; }
        if (line) lines.push(line);
        const lh = fs * 1.25, pad = fs * 0.5; const nameH = name ? lh : 0;
        const bw = Math.max(...lines.map(l => o.measureText(l).width), name ? o.measureText(name).width : 0) + pad * 2;
        const bh = lines.length * lh + pad * 2 + nameH;
        let bx = (a.x + 8) * s - bw / 2, by = (a.y - (a.type === "mech" ? 22 : 4)) * s - bh - 6 * dpr;
        bx = Math.max(4, Math.min(ow - bw - 4, bx)); if (by < 4) by = (a.y + 18) * s + 6; by = Math.max(4, Math.min(oh - bh - 4, by));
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
      cancel() { token++; settleAll(); bubbles = []; emotes = []; },
      pause(v) { paused = !!v; }, get paused() { return paused; },
      get token() { return token; },
    };
  }

  window.Stage = { create, CITY, TYPES, GENERIC, EMOTES: Object.keys(EMOTE), W, H };
})();
