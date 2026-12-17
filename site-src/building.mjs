// Builds the isometric building on the public page: site-src/building.svg and site-src/building.js.
// Needs the `anatomy` skill (MIT, wheresryan22/anatomy) installed; its path comes from ANATOMY_DIR,
// default ~/.agents/skills/anatomy. Run: node site-src/building.mjs, then python3 scripts/build-site.py.
// The floors mirror docs/solo-architecture.md ("The building"): ground floor (your application),
// floors 1-9, and the team layer on the roof, which the standard skips (drawn as unbuilt scaffolding).

import { writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ANATOMY = process.env.ANATOMY_DIR || join(homedir(), ".agents/skills/anatomy");
const k = await import(pathToFileURL(join(ANATOMY, "kit/iso-kit.mjs")).href);
const { kitScript } = await import(pathToFileURL(join(ANATOMY, "scripts/inline-kit.mjs")).href);
const HERE = dirname(fileURLToPath(import.meta.url));

export const FLOORS = 9;
const WIDTH = 640;
const HEIGHT = 760;

// World units. x right, y depth, z up; the camera sees the +x and +y faces.
const PLATE = { x: -122, y: -96, w: 256, d: 196, r: 8 };
const B = { x: -70, y: -52, w: 120, d: 104, r: 1.5 }; // building footprint
const PLINTH_H = 8;
const GROUND_Z = PLINTH_H;
const GROUND_H = 26;
const FH = 18; // storey height
const SLAB = 3;
const floorZ = (n) => GROUND_Z + GROUND_H + (n - 1) * FH; // n = 1..9
const ROOF_Z = floorZ(FLOORS + 1);
const PARAPET = 4;
const TOWER = { x: B.x + B.w + 2, y: -16, w: 26, d: 32, r: 1 };
const TOWER_TOP = ROOF_Z + 22;
const CAR = { x: TOWER.x + 4, y: TOWER.y + 5, w: 18, d: 22, r: 1 };
const CAR_H = 13;
const carZ = (n) => (n === 0 ? GROUND_Z : floorZ(n)) + 1.2; // car floor at each landing

const P = k.fitProjection(
  [...k.boxCorners(PLATE, -18, 0), ...k.boxCorners(B, 0, ROOF_Z + 40), ...k.boxCorners(TOWER, 0, TOWER_TOP + 8)],
  WIDTH, HEIGHT, { pad: 26, azimuth: 40 },
);
const at = (p) => k.iso(p, P);
const S = (paths, style) => k.solidSvg(paths, style);
const L = (d, style) => k.lineSvg(d, style);
const D = (points, style) => k.dotsSvg(points, style);
const byDepth = (pts) => [...pts].sort((a, b) => k.depthOf([a[0], a[1], 0], P) - k.depthOf([b[0], b[1], 0], P));
const seg = (a, b) => k.segment(a, b, P);
const xFace = (plan) => plan.x + plan.w; // visible +x face
const yFace = (plan) => plan.y + plan.d; // visible +y face

function site() {
  const out = [`<path class="iso-halo" d="${k.haloOf(PLATE, -18, 12, P)}"/>`];
  for (const [x, y] of byDepth(k.corners(PLATE, 22))) {
    out.push(S(k.cylinder(x, y, 7, -18, 1.6, P, 28), { tone: "lo" }));
    out.push(S(k.cylinder(x, y, 5.4, -16.4, 4.4, P, 28), { tone: "mid" }));
  }
  out.push(S(k.slabOf(PLATE, -12, 12, P, 8, 1.6), { tone: "mid" }));
  out.push(L(k.planOutline(k.insetPlan(PLATE, 5), 0, P), { tone: "lo" }));
  const screws = k.corners(PLATE, 10);
  out.push(L(screws.map(([x, y]) => k.ring(x, y, 2.2, 0, P, 16)).join(""), { tone: "lo" }));
  out.push(D(screws.map(([x, y]) => at([x, y, 0])), { size: 0.5 }));
  // ruler strip along the front edge
  const strip = { x: PLATE.x + 20, y: PLATE.y + PLATE.d - 16, w: PLATE.w - 40, d: 7, r: 1 };
  out.push(S(k.slabOf(strip, 0, 0.6, P, 3), { tone: "lo", crease: "none" }));
  const t = k.topTicks(strip.x + 4, strip.x + strip.w - 4, 4, 5, strip.y + 0.8, 0.6, [2, 3.6], P);
  out.push(L(t.minor, { tone: "lo" }), L(t.major, { tone: "mid" }));
  out.push(D([at([strip.x + 2, strip.y + 3.5, 0.6]), at([strip.x + strip.w - 2, strip.y + 3.5, 0.6])], { size: 0.45 }));
  // label plate on the right
  const label = { x: PLATE.x + PLATE.w - 58, y: PLATE.y + 14, w: 40, d: 22, r: 1.5 };
  out.push(S(k.slabOf(label, 0, 0.8, P, 4), { tone: "lo" }));
  out.push(L(k.planOutline(k.insetPlan(label, 1.6), 0.8, P), { tone: "faint" }));
  [24, 32, 18].forEach((w, i) => out.push(L(k.lineOnTop([label.x + 5, label.y + 6 + i * 5], [label.x + 5 + w, label.y + 6 + i * 5], 0.8, P), { tone: "lo", free: true })));
  out.push(D([at([label.x + 3, label.y + 3, 0.8]), at([label.x + label.w - 3, label.y + label.d - 3, 0.8])], { size: 0.4 }));
  // a path from the plate edge to the entrance
  const walk = { x: B.x + 30, y: yFace(B), w: 26, d: PLATE.y + PLATE.d - 18 - yFace(B), r: 1 };
  out.push(S(k.slabOf(walk, 0, 0.5, P, 3), { tone: "lo", crease: "none" }));
  for (let y = walk.y + 6; y < walk.y + walk.d - 2; y += 6) out.push(L(k.lineOnTop([walk.x, y], [walk.x + walk.w, y], 0.5, P), { tone: "faint" }));
  return `<g data-part="site">${out.join("")}</g>`;
}

function plinth() {
  const plan = { ...k.insetPlan(B, -4), r: 2 };
  const seam = k.sideSeam(plan, PLINTH_H / 2, P, 4);
  return `<g data-part="foundation">${S(k.slabOf(plan, 0, PLINTH_H, P, 4, 0.8), { tone: "lo", inner: L(seam, { tone: "faint" }) })}</g>`;
}

// One storey: a slab, a glazed band with mullions on the two visible faces, corner columns.
function storey(z0, height, { id, ground = false } = {}) {
  const out = [];
  const slab = { ...k.insetPlan(B, -1.5), r: 1.5 };
  out.push(S(k.slabOf(slab, z0, SLAB, P, 4, 0.5), { tone: "mid", className: "fl-slab" }));
  const glass = k.insetPlan(B, 2.5);
  const gz = z0 + SLAB;
  const gh = height - SLAB;
  const mullions = [];
  const step = ground ? 20 : 12;
  for (let x = glass.x + step; x < glass.x + glass.w - 4; x += step) mullions.push(seg([x, yFace(glass), gz], [x, yFace(glass), gz + gh]));
  for (let y = glass.y + step; y < glass.y + glass.d - 4; y += step) mullions.push(seg([xFace(glass), y, gz], [xFace(glass), y, gz + gh]));
  const sill = k.sideSeam(glass, gz + gh * 0.32, P, 2);
  out.push(S(k.slabOf(glass, gz, gh, P, 2, 0), {
    tone: "hi", className: "fl-glass",
    inner: L(mullions.join(""), { tone: "lo", className: "fl-mullion" }) + (ground ? "" : L(sill, { tone: "faint" })),
  }));
  for (const [x, y] of byDepth(k.corners(B, 3))) {
    out.push(S(k.slabOf({ x: x - 2.2, y: y - 2.2, w: 4.4, d: 4.4, r: 0.6 }, gz, gh, P, 2, 0.3), { tone: "mid" }));
  }
  if (ground) {
    // entrance: a door in the +y face, a canopy above it, two planters
    const door = { x: B.x + 34, w: 18 };
    const dz = gz;
    const fy = yFace(glass);
    out.push(L([seg([door.x, fy, dz], [door.x, fy, dz + 16]), seg([door.x + door.w, fy, dz], [door.x + door.w, fy, dz + 16]),
      seg([door.x, fy, dz + 16], [door.x + door.w, fy, dz + 16]), seg([door.x + door.w / 2, fy, dz], [door.x + door.w / 2, fy, dz + 16])].join(""), { tone: "mid" }));
    out.push(D([at([door.x + door.w / 2 - 1.5, fy, dz + 8]), at([door.x + door.w / 2 + 1.5, fy, dz + 8])], { size: 0.5, tone: "mid" }));
    const canopy = { x: door.x - 6, y: fy, w: door.w + 12, d: 9, r: 0.8 };
    out.push(S(k.slabOf(canopy, dz + 18, 2, P, 3, 0.3), { tone: "mid" }));
    for (const px of [canopy.x + 2.5, canopy.x + canopy.w - 2.5]) out.push(S(k.cylinder(px, canopy.y + canopy.d - 2, 0.9, dz - SLAB, 18 + SLAB, P, 12), { tone: "mid", crease: "none" }));
    for (const px of [door.x - 16, door.x + door.w + 8]) {
      const pot = { x: px, y: fy + 3, w: 8, d: 6, r: 1 };
      out.push(S(k.slabOf(pot, 0, 6, P, 3, 0.4), { tone: "lo" }));
      out.push(L(k.planOutline(k.insetPlan(pot, 1), 6, P), { tone: "faint" }));
    }
  }
  return `<g data-floor="${id}" class="fl">${out.join("")}</g>`;
}

function roof() {
  const out = [];
  const slab = { ...k.insetPlan(B, -1.5), r: 1.5 };
  out.push(S(k.slabOf(slab, ROOF_Z, SLAB + PARAPET, P, 4, 0.5), { tone: "mid", inner: L(k.sideSeam(slab, ROOF_Z + SLAB, P, 4), { tone: "faint" }) }));
  out.push(L(k.planOutline(k.insetPlan(slab, 2), ROOF_Z + SLAB + PARAPET, P), { tone: "lo" }));
  // plant units on the roof
  const top = ROOF_Z + SLAB + PARAPET;
  for (const unit of [{ x: B.x + 12, y: B.y + 12, w: 22, d: 16, r: 1 }, { x: B.x + 42, y: B.y + 12, w: 14, d: 12, r: 1 }]) {
    out.push(S(k.slabOf(unit, top - PARAPET, PARAPET + 8, P, 3, 0.5), { tone: "mid" }));
    const fan = [unit.x + unit.w / 2, unit.y + unit.d / 2];
    out.push(L(k.ring(fan[0], fan[1], Math.min(unit.w, unit.d) / 3, top + 8, P, 24), { tone: "lo" }));
    out.push(D([at([fan[0], fan[1], top + 8])], { size: 0.5 }));
  }
  return `<g data-part="roof">${out.join("")}</g>`;
}

// The team layer the standard skips: scaffolding on the roof, never built out.
function scaffold() {
  const out = [];
  const top = ROOF_Z + SLAB + PARAPET;
  const plan = { x: B.x + 8, y: B.y + 36, w: 72, d: 56 };
  const xs = [plan.x, plan.x + plan.w / 2, plan.x + plan.w];
  const ys = [plan.y, plan.y + plan.d];
  const lifts = [top + 10, top + 20, top + 30];
  const tube = (a, b) => seg(a, b);
  const back = [], front = [];
  // ledgers: the far sides first, then the near sides
  for (const z of lifts) {
    back.push(tube([plan.x, plan.y, z], [plan.x + plan.w, plan.y, z]), tube([plan.x, plan.y, z], [plan.x, plan.y + plan.d, z]));
    front.push(tube([plan.x, plan.y + plan.d, z], [plan.x + plan.w, plan.y + plan.d, z]), tube([plan.x + plan.w, plan.y, z], [plan.x + plan.w, plan.y + plan.d, z]));
  }
  // diagonal braces on the two visible faces, post to post
  front.push(tube([xs[0], ys[1], top], [xs[1], ys[1], lifts[1]]), tube([xs[1], ys[1], lifts[1]], [xs[2], ys[1], lifts[2]]));
  front.push(tube([xs[2], ys[0], top], [xs[2], ys[1], lifts[1]]));
  out.push(L(back.join(""), { tone: "faint", className: "sc-tube" }));
  const posts = byDepth(xs.flatMap((x) => ys.map((y) => [x, y])));
  posts.forEach(([x, y]) => {
    out.push(S(k.cylinder(x, y, 1.4, top, 1, P, 12), { tone: "lo" })); // base plate
    out.push(S(k.cylinder(x, y, 0.8, top + 1, lifts[2] + 4 - top - 1, P, 10), { tone: "lo", crease: "none" }));
  });
  for (const z of [lifts[0], lifts[2]]) {
    out.push(S(k.slabOf({ x: plan.x + 1, y: plan.y + plan.d - 9, w: plan.w - 2, d: 8, r: 0.3 }, z, 0.8, P, 2), { tone: "lo", crease: "none",
      inner: L([1, 2, 3].map((i) => k.lineOnTop([plan.x + 1, plan.y + plan.d - 9 + i * 2], [plan.x + plan.w - 1, plan.y + plan.d - 9 + i * 2], z + 0.8, P)).join(""), { tone: "faint" }) }));
  }
  out.push(L(front.join(""), { tone: "lo", className: "sc-tube" }));
  out.push(D(posts.flatMap(([x, y]) => lifts.map((z) => at([x, y, z]))), { size: 0.55, tone: "lo" }));
  return `<g data-floor="${FLOORS + 1}" class="fl fl-scaffold">${out.join("")}</g>`;
}

// The lift tower on the +x face. The car travels to the selected floor.
function towerBack() {
  const out = [];
  const posts = k.corners(TOWER, 1.6);
  for (const [x, y] of byDepth(posts).slice(0, 2)) out.push(S(k.slabOf({ x: x - 1.4, y: y - 1.4, w: 2.8, d: 2.8, r: 0.4 }, PLINTH_H, TOWER_TOP - PLINTH_H, P, 2), { tone: "mid" }));
  // guide rails on the building face
  for (const y of [CAR.y - 1.5, CAR.y + CAR.d + 0.5]) out.push(S(k.slabOf({ x: TOWER.x + 0.4, y, w: 1.6, d: 1, r: 0.2 }, PLINTH_H, TOWER_TOP - PLINTH_H - 6, P, 2), { tone: "lo", crease: "none" }));
  // counterweight on the far side
  out.push(`<g data-part="counterweight">${S(k.slabOf({ x: TOWER.x + 2.4, y: TOWER.y + 1.2, w: 5, d: 3, r: 0.4 }, 0, 16, P, 2, 0.3), { tone: "mid" })}</g>`);
  return out.join("");
}

function car() {
  const out = [];
  out.push(S(k.slabOf(CAR, 0, CAR_H, P, 3, 0.6), {
    tone: "hi", lit: true,
    inner: L([seg([xFace(CAR), CAR.y + CAR.d / 2, 0], [xFace(CAR), CAR.y + CAR.d / 2, CAR_H - 2]), seg([xFace(CAR), CAR.y + 3, CAR_H - 2], [xFace(CAR), CAR.y + CAR.d - 3, CAR_H - 2])].join(""), { tone: "lo" }),
  }));
  out.push(S(k.slabOf({ x: CAR.x + 6, y: CAR.y + 8, w: 6, d: 6, r: 0.6 }, CAR_H, 2, P, 2), { tone: "mid" }));
  return out.join("");
}

function towerFront() {
  const out = [];
  const posts = byDepth(k.corners(TOWER, 1.6)).slice(2);
  for (const [x, y] of posts) out.push(S(k.slabOf({ x: x - 1.4, y: y - 1.4, w: 2.8, d: 2.8, r: 0.4 }, PLINTH_H, TOWER_TOP - PLINTH_H, P, 2), { tone: "mid" }));
  // ties at each landing on the two visible faces, ending on the posts
  const ties = [];
  for (let n = 1; n <= FLOORS + 1; n++) {
    const z = n === FLOORS + 1 ? ROOF_Z : floorZ(n);
    ties.push(seg([xFace(TOWER) - 1.6, TOWER.y + 1.6, z], [xFace(TOWER) - 1.6, yFace(TOWER) - 1.6, z]));
    ties.push(seg([TOWER.x + 1.6, yFace(TOWER) - 1.6, z], [xFace(TOWER) - 1.6, yFace(TOWER) - 1.6, z]));
  }
  out.push(L(ties.join(""), { tone: "mid" }));
  out.push(D(byDepth(k.corners(TOWER, 1.6)).flatMap(([x, y]) => [floorZ(1), floorZ(5), ROOF_Z].map((z) => at([x, y, z]))), { size: 0.45 }));
  // machine room and sheave on top
  const room = { x: TOWER.x - 1, y: TOWER.y - 1, w: TOWER.w + 2, d: TOWER.d + 2, r: 1 };
  out.push(S(k.slabOf(room, TOWER_TOP, 9, P, 3, 0.5), { tone: "mid", inner: L(k.sideSeam(room, TOWER_TOP + 3, P, 3), { tone: "faint" }) }));
  out.push(L(k.planOutline(k.insetPlan(room, 2.5), TOWER_TOP + 9, P), { tone: "faint" }));
  const vent = { x: xFace(room), y: room.y + 8, w: 0, d: 16 };
  out.push(L([0, 1, 2].map((i) => seg([vent.x, vent.y + i * 6, TOWER_TOP + 5], [vent.x, vent.y + i * 6 + 3, TOWER_TOP + 5])).join(""), { tone: "lo" }));
  return out.join("");
}

const body = [
  site(),
  plinth(),
  storey(GROUND_Z, GROUND_H, { id: 0, ground: true }),
  ...Array.from({ length: FLOORS }, (_, i) => storey(floorZ(i + 1), FH, { id: i + 1 })),
  roof(),
  scaffold(),
  towerBack(),
  `<g data-part="car" transform="${k.translateAlong(P, [0, 0, carZ(4)])}">${car()}</g>`,
  `<path data-part="cable" class="iso-line" data-tone="lo" d=""/>`,
  towerFront(),
];

const svg = k.figureSvg({
  width: WIDTH,
  height: HEIGHT,
  className: "building",
  label: "An office building on a site plate. A plinth, a ground floor with an entrance (your application), nine glazed floors, one per question of the solo architecture, and unbuilt scaffolding on the roof for the team layer the standard skips. A lift on the right travels to the selected floor.",
  body,
});

const live = `
const BUILDING = ${JSON.stringify({ P, carZ: [0, ...Array.from({ length: FLOORS }, (_, i) => i + 1)].map(carZ), CAR, CAR_H, TOWER_TOP, sheave: [CAR.x + CAR.w / 2, CAR.y + CAR.d / 2], floors: FLOORS })};
`;

writeFileSync(join(HERE, "building.svg"), svg + "\n");
writeFileSync(join(HERE, "iso.css"), "/* Generated from the anatomy kit (MIT, wheresryan22/anatomy). */\n" + k.ISO_CSS);
writeFileSync(join(HERE, "building.js"), "// Generated by site-src/building.mjs. Contains the anatomy kit (MIT, wheresryan22/anatomy).\n" + (kitScript() + live).replace(/<\/(script)/gi, "<\\/$1"));
console.log(`wrote building.svg (${svg.length} bytes) and building.js`);
