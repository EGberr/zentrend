import * as THREE from "three";
import { at, ball, blob, box, can, glass, label, liquid, metal, type P, plastic, poly, print, puff, ring, rod, set, soft, spin, turn, type, V, wire } from "./kit";

const PI = Math.PI, dull = { clearcoat: 0.08 } as const;
/** Deterministic scatter, so an object looks the same every time. */
const seeded = (s: number) => () => { s = (s * 16807) % 2147483647; return (s - 1) / 2147483646; };
const inst = (geo: THREE.BufferGeometry, mat: THREE.Material, ms: THREE.Matrix4[]) => { const m = new THREE.InstancedMesh(geo, mat, ms.length); ms.forEach((x, i) => m.setMatrixAt(i, x)); return m; };
const mat4 = (p: THREE.Vector3, q = new THREE.Quaternion(), s = new THREE.Vector3(1, 1, 1)) => new THREE.Matrix4().compose(p, q, s);

/* ── beauty ── */
export function toothbrush(c: string, c2: string) {
  const g = new THREE.Group(), m = plastic(c, 0.16), head = at(box(0.42, 0.95, 0.18, 0.08, m), 0, 3.1, 0);
  g.add(wire([[0, 0.1, 0], [0.03, 0.8, 0.05], [0, 1.6, 0], [0, 2.4, 0.02], [0, 2.8, 0]], 0.17, m), at(ball(0.17, m), 0, 0.1, 0), head, wire([[0, 0.5, 0.06], [0.03, 0.9, 0.1], [0, 1.5, 0.06]], 0.14, plastic(c2, 0.5, dull)));
  const b = [plastic("#ffffff", 0.6, dull), plastic(c2, 0.6, dull)];
  for (let y = 0; y < 7; y++) for (let x = 0; x < 3; x++) g.add(at(spin(rod(0.052, 0.36, b[(x + y) % 2], 0.052, 14), PI / 2), (x - 1) * 0.125, 2.74 + y * 0.12, 0.24));
  // Toothpaste wave on top.
  g.add(wire([[0, 2.7, 0.47], [0.06, 2.86, 0.52], [-0.05, 3.04, 0.5], [0.05, 3.22, 0.52], [-0.02, 3.4, 0.5], [0, 3.54, 0.44]], 0.1, plastic("#3fd3ff", 0.1)));
  g.rotation.z = -0.32;
  return set(g);
}
export function razor(c: string) {
  const m = metal("#e8e8ee", 0.14), g = set(wire([[0, 0, 0.1], [0, 0.8, 0.02], [0, 1.6, 0], [0, 2.2, 0.06]], 0.2, plastic(c, 0.3)), at(ball(0.2, plastic(c, 0.3)), 0, 0, 0.1), at(rod(0.11, 0.5, m), 0, 2.35, 0.08));
  for (let i = 0; i < 6; i++) g.add(at(spin(ring(0.205, 0.024, m), PI / 2), 0, 0.5 + i * 0.2, 0.03));
  const head = set(at(box(1.5, 0.52, 0.2, 0.08, m), 0, 0, 0), at(box(1.4, 0.1, 0.08, 0.03, plastic("#37e0a0", 0.5)), 0, 0.2, 0.1));
  for (let i = 0; i < 4; i++) head.add(at(box(1.36, 0.035, 0.05, 0.012, metal("#ffffff", 0.05)), 0, 0.06 - i * 0.085, 0.11));
  head.position.set(0, 2.66, 0.12); head.rotation.x = -0.3;
  g.add(head);
  return g;
}

/* ── fashion ── */
export function tee(c: string, ink: string, text: string) {
  const s = blobby([[-0.42, 1.28], [0, 1.08], [0.42, 1.28], [0.95, 1.1], [1.5, 0.45], [1.02, 0.12], [0.8, 0.42], [0.82, -1.2], [-0.82, -1.2], [-0.8, 0.42], [-1.02, 0.12], [-1.5, 0.45], [-0.95, 1.1]], 0.16);
  const p = at(print(1.1, 0.9, (g, W, H) => { type(g, text.split("\n")[0], W / 2, H * 0.3, 250, ink); type(g, text.split("\n")[1], W / 2, H * 0.72, 250, ink); }), 0, 0.1, 0.345);
  return set(at(set(puff(s, 0.26, 0.2, plastic(c, 0.62, { clearcoat: 0.12, sheen: 0.5 })), p), 0, 1.4, 0));
}
const blobby = (p: P[], r: number) => poly(p, r);
export function hanger(c: string, tag: string) {
  const m = metal("#f2f2f6", 0.1), g = set(wire([[0, 2.05, 0], [0.02, 2.3, 0], [0.26, 2.48, 0], [0.28, 2.78, 0], [0, 2.92, 0], [-0.24, 2.76, 0]], 0.06, m), wire([[0, 2.05, 0], [0.9, 1.5, 0], [1.5, 1.12, 0], [1.4, 0.95, 0], [0, 0.95, 0], [-1.4, 0.95, 0], [-1.5, 1.12, 0], [-0.9, 1.5, 0]], 0.12, plastic(c, 0.2), true, 200));
  const t = set(puff(poly([[-0.5, 0.55], [-0.2, 0.9], [0.2, 0.9], [0.5, 0.55], [0.5, -0.9], [-0.5, -0.9]], 0.12), 0.04, 0.05, plastic(tag, 0.35)), at(print(0.86, 1.1, (x, W, H) => { type(x, "2ND", W / 2, H * 0.3, 290, "#111"); type(x, "HAND", W / 2, H * 0.62, 235, "#111"); }), 0, -0.18, 0.085), at(ring(0.11, 0.035, m), 0, 0.66, 0.06));
  t.position.set(0.5, 0.22, 0.12); t.rotation.z = -0.16;
  g.add(t, wire([[0.6, 0.95, 0.02], [0.66, 0.92, 0.14], [0.6, 0.86, 0.17]], 0.02, m));
  return g;
}
export function sneaker(c: string, sole: string, accent: string) {
  const upper = blob([[-1.5, 0.35], [-1.55, 1.1], [-1.4, 1.62], [-0.95, 1.5], [-0.45, 1.42], [0.05, 1.12], [0.7, 0.86], [1.4, 0.7], [1.68, 0.4], [1.5, 0.22], [0, 0.2], [-1.3, 0.2]]);
  const under = blob([[-1.62, 0.1], [-1.66, 0.42], [-1.1, 0.4], [0, 0.34], [1.2, 0.34], [1.82, 0.42], [1.84, 0.16], [1.5, 0.0], [0, -0.04], [-1.2, -0.04]]);
  const g = set(puff(upper, 0.36, 0.3, plastic(c, 0.34)), puff(under, 0.62, 0.22, plastic(sole, 0.4)));
  const a = plastic(accent, 0.2);
  for (const z of [-1, 1]) {
    // A wave on the side: no brand mark.
    g.add(wire([[-1.2, 0.95, 0.48 * z], [-0.7, 0.68, 0.5 * z], [-0.2, 0.92, 0.49 * z], [0.3, 0.66, 0.48 * z], [0.85, 0.66, 0.46 * z]], 0.07, a));
  }
  for (let i = 0; i < 5; i++) { const t = i / 4, x = -0.5 + t * 0.95, y = 1.5 - t * 0.48; g.add(wire([[x - 0.06, y - 0.12, 0.34], [x, y + 0.03, 0], [x - 0.06, y - 0.12, -0.34]], 0.06, plastic("#ffffff", 0.5, dull))); }
  g.add(wire([[-1.42, 1.74, 0.2], [-0.95, 1.63, 0.3], [-0.6, 1.58, 0.2], [-0.55, 1.58, -0.2], [-0.95, 1.63, -0.3], [-1.42, 1.74, -0.2]], 0.11, a, true));
  g.rotation.z = 0.06;
  return set(g);
}
export function clog(c: string) {
  const g = set(puff(blob([[-1.5, 0.2], [-1.55, 0.75], [-1.2, 0.72], [-0.3, 0.78], [0.1, 1.15], [0.75, 1.12], [1.4, 0.78], [1.66, 0.4], [1.5, 0.2], [0, 0.22]]), 0.5, 0.3, plastic(c, 0.4)), puff(blob([[-1.6, 0.02], [-1.64, 0.4], [0, 0.34], [1.7, 0.42], [1.74, 0.1], [1.4, -0.12], [0.5, -0.06], [-0.4, -0.06], [-1.3, -0.12]]), 0.68, 0.2, plastic("#ffffff", 0.45)));
  g.add(wire([[0.05, 0.98, 0.56], [-0.7, 1.3, 0.6], [-1.45, 1.12, 0.45], [-1.72, 1.02, 0], [-1.45, 1.12, -0.45], [-0.7, 1.3, -0.6], [0.05, 0.98, -0.56]], 0.1, plastic(c, 0.4)));
  const hole = plastic("#1b1b1f", 0.6, dull), charms = ["#ffd21f", "#2b3bff", "#ff4f9a", "#17c37b"];
  let k = 0;
  for (const [x, y, z] of [[0.35, 1.36, 0.2], [0.35, 1.36, -0.2], [0.75, 1.27, 0.32], [0.75, 1.3, 0], [0.75, 1.27, -0.32], [1.12, 1.1, 0.2], [1.12, 1.1, -0.2]]) g.add(k % 2 ? at(ball(0.13, plastic(charms[(k >> 1) % 4], 0.12), 1, 0.7, 1), x, y + 0.03, z) : at(ball(0.1, hole, 1, 0.35, 1), x, y, z)), k++;
  return g;
}
export function shorts(c: string, stripe: string) {
  const s = poly([[-1.05, 1.1], [1.05, 1.1], [1.5, -1.0], [0.3, -1.1], [0, 0.05], [-0.3, -1.1], [-1.5, -1.0]], 0.14), m = plastic(c, 0.4, { clearcoat: 0.3, sheen: 0.7 });
  const g = set(puff(s, 0.34, 0.22, m), at(box(2.36, 0.36, 0.86, 0.15, plastic(stripe, 0.5)), 0, 1.16, 0));
  for (const k of [-1, 1]) g.add(wire([[k * 1.16, 0.9, 0.39], [k * 1.32, 0, 0.39], [k * 1.48, -0.95, 0.38]], 0.06, plastic(stripe, 0.4)), wire([[k * 0.06, 1.1, 0.46], [k * 0.16, 0.78, 0.48], [k * 0.1, 0.42, 0.46]], 0.035, plastic("#ffffff", 0.4)));
  return set(at(g, 0, 1.2, 0));
}
export function diamond(band: string, gem: string) {
  const p: P[] = [[0.001, 0], [0.62, 0.62], [0.66, 0.68], [0.42, 0.92], [0.001, 0.92]];
  const geo = new THREE.LatheGeometry(V(p), 10).toNonIndexed(); geo.computeVertexNormals();
  const stone = new THREE.Mesh(geo, new THREE.MeshPhysicalMaterial({ color: gem, roughness: 0, metalness: 0.15, clearcoat: 1, envMapIntensity: 2.2, iridescence: 1, iridescenceIOR: 1.7, flatShading: true }));
  const m = metal(band, 0.08), g = set(at(ring(0.92, 0.12, m), 0, 1, 0), at(stone, 0, 1.94, 0));
  for (let i = 0; i < 4; i++) { const a = (i + 0.5) * (PI / 2); g.add(wire([[Math.cos(a) * 0.14, 1.9, Math.sin(a) * 0.14], [Math.cos(a) * 0.46, 2.32, Math.sin(a) * 0.46], [Math.cos(a) * 0.6, 2.66, Math.sin(a) * 0.6]], 0.055, m)); }
  return g;
}
export function handbag(c: string, hard: string) {
  const s = blob([[-1.25, 0.1], [-1.5, 0.9], [-1.15, 1.7], [0, 1.82], [1.15, 1.7], [1.5, 0.9], [1.25, 0.1], [0, -0.02]]), m = plastic(c, 0.18), h = metal(hard, 0.1);
  const g = set(puff(s, 0.42, 0.28, m), wire([[-0.95, 1.6, 0], [-0.82, 2.4, 0], [0, 2.85, 0], [0.82, 2.4, 0], [0.95, 1.6, 0]], 0.12, m));
  g.add(puff(blob([[-1.22, 1.75], [0, 1.95], [1.22, 1.75], [0.8, 0.95], [0, 0.78], [-0.8, 0.95]]), 0.62, 0.2, m), at(box(0.42, 0.34, 0.14, 0.05, h), 0, 0.92, 0.56));
  for (const k of [-1, 1]) g.add(at(spin(ring(0.17, 0.05, h), 0, PI / 2), k * 0.95, 1.68, 0));
  // A chain of beads, charm culture.
  for (let i = 0; i < 9; i++) g.add(at(ball(0.085, plastic(["#ffd21f", "#ffffff", "#ff4f9a"][i % 3], 0.1)), 0.96 + Math.sin(i * 0.4) * 0.12, 1.5 - i * 0.15, 0.5));
  return g;
}
export function shades(c: string, lens: string) {
  const g = new THREE.Group(), m = plastic(c, 0.12);
  for (const k of [-1, 1]) {
    const o: P[] = [[k * 0.16, 0.42], [k * 0.85, 0.56], [k * 1.52, 0.5], [k * 1.6, 0.1], [k * 1.3, -0.42], [k * 0.72, -0.52], [k * 0.26, -0.28]], i = o.map(([x, y]): P => [(x - k * 0.86) * 0.74 + k * 0.86, y * 0.7]);
    g.add(puff(blob(o, [i]), 0.1, 0.1, m), at(puff(blob(i.map(([x, y]): P => [(x - k * 0.86) * 1.04 + k * 0.86, y * 1.04])), 0.02, 0.03, new THREE.MeshPhysicalMaterial({ color: lens, roughness: 0.03, metalness: 0.55, clearcoat: 1, iridescence: 0.8 })), 0, 0, 0.02));
    g.add(wire([[k * 1.6, 0.34, 0], [k * 1.68, 0.34, -0.5], [k * 1.64, 0.3, -1.5], [k * 1.56, 0, -1.95]], 0.08, m));
  }
  g.add(wire([[-0.24, 0.2, 0.04], [0, 0.28, 0.07], [0.24, 0.2, 0.04]], 0.09, m));
  g.rotation.set(0.16, 0, 0);
  return set(at(g, 0, 0.8, 0.6));
}

/* ── food ── */
export function tin(c: string, ink: string, text: string, slim = true) {
  const r = slim ? 0.5 : 0.62, h = slim ? 2.5 : 2.2, m = metal("#eceef2", 0.2);
  const g = set(turn([[0, 0], [r * 0.78, 0], [r, 0.2], [r, h - 0.22], [r * 0.82, h], [0, h]], new THREE.MeshPhysicalMaterial({ color: c, metalness: 0.55, roughness: 0.22, clearcoat: 1 }), 0.08), label(r, 0.35, h - 0.35, text, ink, null, 2.1), at(spin(ring(r * 0.8, 0.045, m), PI / 2), 0, h, 0), can(r * 0.76, h - 0.06, h - 0.02, m, 0.01));
  g.add(at(box(0.3, 0.03, 0.2, 0.012, m), 0, h + 0.02, 0.06));
  return g;
}
export function avocado() {
  const skin = plastic("#2f5a1f", 0.5, dull), flesh = plastic("#dcea7a", 0.35), pit = plastic("#8a4a1c", 0.16);
  const o: P[] = [[0, 1.35], [0.42, 1.12], [0.62, 0.45], [0.95, -0.15], [0.9, -0.85], [0.35, -1.25], [-0.35, -1.25], [-0.9, -0.85], [-0.95, -0.15], [-0.62, 0.45], [-0.42, 1.12]], i = o.map(([x, y]): P => [x * 0.84, y * 0.87]);
  const g = set(at(puff(blob(o), 0.25, 0.34, skin), 0, 0, -0.3), at(puff(blob(i), 0.12, 0.12, flesh), 0, 0, 0.12), at(ball(0.48, pit, 1, 1, 0.8), 0, -0.42, 0.3));
  return set(at(g, 0, 1.4, 0));
}
export function chips(c: string, ink: string) {
  const geo = new THREE.BoxGeometry(2, 2.7, 0.9, 50, 60, 12), p = geo.attributes.position;
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i), y = p.getY(i), u = Math.abs(y) / 1.35, v = Math.abs(x), k = Math.pow(Math.max(0, 1 - Math.pow(u, 5)), 0.6) * Math.pow(Math.max(0, 1 - Math.pow(v, 5)), 0.45);
    p.setZ(i, p.getZ(i) * Math.max(k, 0.04) + (u > 0.93 ? Math.sin(x * 26) * 0.02 : Math.sin(x * 5 + y * 7) * 0.018 * k)); p.setX(i, x * (1 - 0.05 * (1 - u)));
  }
  geo.computeVertexNormals();
  const g = set(new THREE.Mesh(geo, new THREE.MeshPhysicalMaterial({ color: c, metalness: 0.35, roughness: 0.26, clearcoat: 1 })), at(print(1.5, 1.5, (x, W, H) => { type(x, "CRUN", W / 2, H * 0.34, 235, ink); type(x, "CHY", W / 2, H * 0.64, 280, ink); }), 0, 0.15, 0.475));
  const chip = plastic("#ffb52e", 0.5, dull);
  for (const [x, y, z, r] of [[0.95, -1.2, 0.5, 0.4], [0.35, -1.45, 0.66, -0.5]]) { const q = at(puff(poly([[-0.42, -0.34], [0.42, -0.34], [0, 0.46]], 0.12), 0.05, 0.05, chip), x, y, z); q.rotation.z = r; g.add(q); }
  return set(at(g, 0, 1.5, 0));
}
export function lolly(a: string, b: string) {
  const disc = new THREE.Group(), ma = plastic(a, 0.06), mb = plastic(b, 0.06);
  for (const [k, m] of [[0, ma], [PI, mb]] as const) { const pts: [number, number, number][] = []; for (let i = 0; i <= 120; i++) { const t = (i / 120) * PI * 5.2, r = 0.06 + t * 0.063; pts.push([Math.cos(t + k) * r, Math.sin(t + k) * r, 0]); } disc.add(wire(pts, 0.115, m, false, 420)); }
  disc.position.y = 2.2;
  return set(disc, at(rod(0.075, 2.1, plastic("#ffffff", 0.5, dull)), 0, 0.55, 0), at(puff(blob([[0, 0], [0.5, 0.3], [0.55, -0.28], [0, -0.04], [-0.55, -0.28], [-0.5, 0.3]]), 0.04, 0.07, plastic(a, 0.2)), 0, 1.0, 0.1));
}
export function ramen(c: string) {
  const g = set(turn([[0, 0], [0.6, 0], [0.66, 0.16], [1.3, 0.62], [1.5, 1.15], [1.42, 1.16], [1.2, 0.72], [0, 0.55]], plastic(c, 0.12), 0.05), turn([[0, 0.98], [1.36, 0.98], [1.36, 1.0], [0, 1.0]], liquid("#e5691b"), 0.01)), nood = plastic("#ffdf8a", 0.4), R = seeded(7);
  for (let i = 0; i < 16; i++) { const a = R() * PI * 2, r = 0.25 + R() * 0.55, cx = Math.cos(a) * 0.2, cz = Math.sin(a) * 0.2; g.add(wire([0, 1, 2, 3, 4].map((k): [number, number, number] => [cx + Math.cos(a + k * 0.9) * r, 1.04 + Math.sin(k * 2 + i) * 0.04 + i * 0.006, cz + Math.sin(a + k * 0.9) * r]), 0.05, nood, true, 70)); }
  for (const [x, z] of [[0.62, 0.5], [0.85, 0.12]]) { const e = set(ball(0.34, plastic("#ffffff", 0.2), 1, 0.45, 0.8), at(ball(0.19, plastic("#ff9a1f", 0.1), 1, 0.4, 1), 0, 0.12, 0)); e.position.set(x, 1.12, z); g.add(e); }
  g.add(at(spin(box(0.62, 0.9, 0.04, 0.015, plastic("#153b24", 0.4)), -0.35, 0.3, 0.12), -0.72, 1.42, -0.5));
  for (const k of [0, 1]) g.add(spin(at(rod(0.05, 3, plastic("#c9202a", 0.2), 0.032), -0.1 + k * 0.2, 1.62, -0.1), 0.2, 0, 1.12 + k * 0.07));
  for (let i = 0; i < 8; i++) g.add(at(spin(ring(0.07, 0.025, plastic("#55c234", 0.3)), PI / 2 - 0.2), -0.35 + R() * 0.7, 1.14, 0.35 + R() * 0.5));
  return g;
}
export function cocktail(c: string) {
  const g = set(can(0.62, 0, 0.07, glass("#ffffff", 0.45), 0.03), at(rod(0.05, 1.5, glass("#ffffff", 0.5)), 0, 0.8, 0), turn([[0, 1.5], [1.2, 2.65], [1.17, 2.67], [0, 1.56]], glass("#ffffff", 0.3), 0.02), turn([[0, 1.58], [0.98, 2.48], [0, 2.5]], liquid(c), 0.01));
  g.add(spin(at(rod(0.025, 2, metal("#f2f2f6")), 0.28, 2.5, 0), 0, 0, 1.05), at(ball(0.16, plastic("#8fbf2a", 0.15), 1.15, 1, 1), 0.05, 2.5, 0.05), at(ball(0.06, plastic("#e3202d", 0.2)), 0.22, 2.56, 0.07));
  const l = at(rod(0.46, 0.08, plastic("#ffd21f", 0.35)), -1.08, 2.66, 0); l.rotation.set(PI / 2, 0, 0.2); const l2 = at(rod(0.4, 0.09, plastic("#fff6b8", 0.35)), -1.08, 2.66, 0); l2.rotation.copy(l.rotation);
  g.add(l, l2);
  return g;
}
export function burger() {
  const bun = plastic("#e0913a", 0.3), R = seeded(11), g = set(turn([[0, 0], [1.2, 0], [1.28, 0.4], [0, 0.44]], bun, 0.16), turn([[0, 0.74], [1.3, 0.74], [1.3, 1.12], [0, 1.12]], plastic("#5a2a14", 0.55, dull), 0.17), at(new THREE.Mesh(new THREE.SphereGeometry(1.27, 70, 30, 0, PI * 2, 0, PI / 2), bun), 0, 1.5, 0), can(1.24, 1.43, 1.52, bun, 0.04));
  const wave = (y: number, r: number, amp: number, n: number, t: number, m: THREE.Material) => { const geo = new THREE.TorusGeometry(r, t, 14, 180), p = geo.attributes.position; for (let i = 0; i < p.count; i++) { const a = Math.atan2(p.getY(i), p.getX(i)); p.setZ(i, p.getZ(i) + Math.sin(a * n) * amp); } geo.computeVertexNormals(); const o = at(new THREE.Mesh(geo, m), 0, y, 0); o.rotation.x = PI / 2; o.scale.z = 0.8; return o; };
  g.add(wave(0.58, 1.18, 0.07, 11, 0.16, plastic("#7ed321", 0.3)), at(spin(box(2.15, 2.15, 0.07, 0.03, plastic("#ffc21a", 0.2)), PI / 2, 0, PI / 4), 0, 1.16, 0), wave(1.3, 1.14, 0.03, 7, 0.12, plastic("#e3202d", 0.15)));
  const ms: THREE.Matrix4[] = [];
  for (let i = 0; i < 46; i++) { const a = i * 2.4, t = Math.sqrt((i + 0.5) / 46) * 1.15, n = new THREE.Vector3(Math.sin(t) * Math.cos(a), Math.cos(t), Math.sin(t) * Math.sin(a)), q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), n); q.multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), R() * 6)); ms.push(mat4(n.multiplyScalar(1.275).add(new THREE.Vector3(0, 1.5, 0)), q, new THREE.Vector3(1.6, 0.6, 1))); }
  g.add(inst(new THREE.SphereGeometry(0.05, 14, 10), plastic("#fff0cf", 0.4, dull), ms));
  return g;
}
export function bottle(c: string, juice: string, cap: string, text: string) {
  return set(turn([[0, 0.05], [0.5, 0.05], [0.5, 1.7], [0.3, 2.05], [0, 2.05]], liquid(juice), 0.14), turn([[0, 0], [0.56, 0], [0.56, 1.75], [0.25, 2.2], [0.25, 2.5]], glass("#ffffff", 0.22), 0.16), label(0.565, 0.4, 1.5, text, "#ffffff", c, 2.6), can(0.3, 2.44, 2.8, plastic(cap, 0.18), 0.05), at(ball(0.09, glass("#ffffff", 0.5)), 0.1, 1.85, 0.2));
}

/* ── tech ── */
export function handheld(l: string, r: string, screen: string) {
  const g = set(box(2.5, 1.5, 0.22, 0.09, plastic("#17171b", 0.22)), at(print(2.25, 1.28, (x, W, H) => { x.fillStyle = screen; x.fillRect(0, 0, W, H); x.fillStyle = "#17c37b"; x.fillRect(0, H * 0.78, W, H * 0.22); x.fillStyle = "#ffffff"; for (const [a, b, s] of [[0.2, 0.25, 60], [0.28, 0.21, 84], [0.72, 0.36, 52]]) { x.beginPath(); x.arc(W * a, H * b, s, 0, 7); x.fill(); } x.fillStyle = "#e3202d"; x.fillRect(W * 0.44, H * 0.5, 92, 120); x.fillStyle = "#ffd21f"; for (let i = 0; i < 4; i++) { x.beginPath(); x.arc(W * (0.62 + i * 0.09), H * 0.62, 24, 0, 7); x.fill(); } }, { emissive: new THREE.Color("#ffffff"), emissiveIntensity: 0.12 }), 0, 0, 0.115));
  for (const k of [-1, 1]) {
    const m = plastic(k < 0 ? l : r, 0.22), dark = plastic("#17171b", 0.4);
    g.add(at(puff(poly(k < 0 ? [[-0.34, 0.75], [0.34, 0.75], [0.34, -0.75], [-0.34, -0.75]] : [[-0.34, 0.75], [0.34, 0.75], [0.34, -0.75], [-0.34, -0.75]], 0.32), 0.12, 0.08, m), k * 1.62, 0, 0), at(spin(rod(0.2, 0.2, dark, 0.22), PI / 2), k * 1.62, k < 0 ? 0.36 : -0.24, 0.2));
    for (let i = 0; i < 4; i++) g.add(at(spin(rod(0.075, 0.1, dark), PI / 2), k * 1.62 + [0, 0.17, 0, -0.17][i], (k < 0 ? -0.28 : 0.36) + [0.17, 0, -0.17, 0][i], 0.16));
  }
  g.rotation.x = -0.12;
  return set(at(g, 0, 1, 0));
}
export function watch(strap: string, screen: string) {
  const m = plastic(strap, 0.42, { clearcoat: 0.2 }), g = set(puff(poly([[-0.62, 0.72], [0.62, 0.72], [0.62, -0.72], [-0.62, -0.72]], 0.3), 0.22, 0.12, metal("#eceef2", 0.14)));
  g.add(at(print(1.14, 1.36, (x, W, H) => { x.fillStyle = "#050506"; x.beginPath(); x.roundRect(0, 0, W, H, 190); x.fill(); x.lineCap = "round"; x.lineWidth = 58; [["#ff2d6b", 270, 0.82], ["#b6ff2e", 200, 0.62], ["#2ee6ff", 130, 0.4]].forEach(([c, r, t]) => { x.strokeStyle = c as string; x.globalAlpha = 0.25; x.beginPath(); x.arc(W / 2, H / 2, r as number, 0, 7); x.stroke(); x.globalAlpha = 1; x.beginPath(); x.arc(W / 2, H / 2, r as number, -PI / 2, -PI / 2 + PI * 2 * (t as number)); x.stroke(); }); }, { emissive: new THREE.Color(screen), emissiveIntensity: 0.06 }), 0, 0, 0.245));
  for (const k of [-1, 1]) {
    const geo = new THREE.BoxGeometry(0.98, 1.7, 0.16, 12, 30, 2), p = geo.attributes.position;
    for (let i = 0; i < p.count; i++) { const t = k * p.getY(i) + 0.85; p.setZ(i, p.getZ(i) - 0.34 * t * t); p.setX(i, p.getX(i) * (1 - 0.1 * t)); }
    geo.computeVertexNormals(); g.add(at(new THREE.Mesh(geo, m), 0, k * 1.55, 0));
  }
  g.add(at(spin(rod(0.12, 0.16, metal(strap, 0.2)), 0, 0, PI / 2), 0.78, 0.22, 0));
  return set(at(g, 0, 2.3, 0.6));
}
export function camera(c: string, c2: string) {
  const g = set(at(box(2.1, 1.75, 0.95, 0.24, plastic(c, 0.24)), 0, 1, 0), at(box(2.12, 0.2, 0.97, 0.08, plastic(c2, 0.2)), 0, 0.42, 0), at(box(1.6, 0.1, 0.3, 0.03, plastic("#17171b", 0.4)), 0, 0.14, 0.38));
  const lens = set(spin(rod(0.6, 0.34, plastic("#17171b", 0.3)), PI / 2), at(ring(0.56, 0.06, metal("#eceef2")), 0, 0, 0.17), at(spin(rod(0.42, 0.3, plastic("#0b0b10", 0.1)), PI / 2), 0, 0, 0.14), at(ball(0.34, new THREE.MeshPhysicalMaterial({ color: "#2a1a6b", roughness: 0, clearcoat: 1, iridescence: 1, metalness: 0.4 }), 1, 1, 0.35), 0, 0, 0.28));
  g.add(at(lens, 0, 1.08, 0.56), at(box(0.42, 0.3, 0.1, 0.05, plastic("#fffbe0", 0.08)), -0.68, 1.6, 0.46), at(box(0.32, 0.26, 0.1, 0.05, plastic("#17171b", 0.1)), 0.7, 1.6, 0.46), at(rod(0.15, 0.14, plastic("#ff3b30", 0.15)), 0.66, 1.93, 0));
  g.add(at(set(box(1.36, 0.95, 0.03, 0.012, plastic("#ffffff", 0.4)), at(print(1.14, 0.62, (x, W, H) => { const q = x.createLinearGradient(0, 0, 0, H); q.addColorStop(0, "#ff8a1f"); q.addColorStop(1, "#ff4f9a"); x.fillStyle = q; x.fillRect(0, 0, W, H); x.fillStyle = "#ffe14a"; x.beginPath(); x.arc(W * 0.5, H * 0.62, 120, 0, 7); x.fill(); }), 0, 0.08, 0.02)), 0, -0.32, 0.42));
  return g;
}
export function bulb(c: string) {
  const g = set(turn([[0.42, 0.9], [0.46, 1.2], [0.95, 1.9], [0.92, 2.5], [0.5, 2.98], [0, 3.06]], new THREE.MeshPhysicalMaterial({ color: c, emissive: new THREE.Color(c), emissiveIntensity: 0.28, roughness: 0.08, clearcoat: 1 }), 0.35), turn([[0, 0.1], [0.2, 0.1], [0.36, 0.3], [0.42, 0.95], [0, 0.95]], metal("#eceef2", 0.16), 0.05));
  for (let i = 0; i < 4; i++) g.add(at(spin(ring(0.39, 0.05, metal("#d7d9df", 0.18)), PI / 2 + 0.06), 0, 0.36 + i * 0.15, 0));
  // Wi-Fi arcs printed on the glass.
  for (let i = 1; i < 4; i++) g.add(at(spin(ring(i * 0.17, 0.035, plastic("#111114", 0.3), PI / 2), 0, 0, PI / 4), 0, 1.75, 0.97 - i * 0.028));
  g.add(at(ball(0.07, plastic("#111114", 0.3), 1, 1, 0.5), 0, 1.75, 0.95));
  return g;
}
export function robot(c: string) {
  const m = plastic(c, 0.14), dark = plastic("#101014", 0.05), eye = new THREE.MeshBasicMaterial({ color: "#c8ff2e" }), chrome = metal("#f1f1f6", 0.06);
  const g = set(at(box(2.1, 1.6, 1.5, 0.55, m), 0, 1.3, 0), at(box(1.66, 1.02, 0.3, 0.14, dark), 0, 1.3, 0.68), at(rod(0.05, 0.5, chrome), 0, 2.3, 0), at(ball(0.17, plastic("#ff4f9a", 0.08)), 0, 2.62, 0));
  for (const k of [-1, 1]) g.add(at(ball(0.19, eye, 1, 1.35, 0.3), k * 0.42, 1.4, 0.83), at(spin(rod(0.34, 0.26, chrome), 0, 0, PI / 2), k * 1.12, 1.3, 0));
  g.add(wire([[-0.2, 1.06, 0.84], [0, 0.98, 0.86], [0.2, 1.06, 0.84]], 0.04, eye), at(turn([[0, 0], [0.75, 0], [0.5, 0.42], [0, 0.42]], chrome, 0.1), 0, 0.08, 0));
  return g;
}

/* ── play ── */
export function vinyl(sleeve: string, tag: string) {
  const g = new THREE.Group(), disc = set(spin(rod(1.36, 0.05, new THREE.MeshPhysicalMaterial({ color: "#0b0b0d", roughness: 0.24, clearcoat: 1 }), 1.36, 120), PI / 2));
  for (let i = 0; i < 14; i++) disc.add(at(ring(0.6 + i * 0.053, 0.008, new THREE.MeshPhysicalMaterial({ color: "#3a3a44", roughness: 0.25, metalness: 0.5 })), 0, 0, 0.028));
  disc.add(at(spin(rod(0.46, 0.02, plastic(tag, 0.3)), PI / 2), 0, 0, 0.035), at(spin(rod(0.05, 0.03, plastic("#0b0b0d", 0.5)), PI / 2), 0, 0, 0.04));
  disc.position.set(0.95, 0, -0.02);
  g.add(box(2.7, 2.7, 0.12, 0.03, plastic(sleeve, 0.35)), at(disc, 0.95, 0, 0), at(print(2.6, 2.6, (x, W, H) => { x.fillStyle = sleeve; x.fillRect(0, 0, W, H); ["#ff3d6e", "#ffd21f", "#2b3bff", "#0b0b0d"].forEach((c, i) => { x.fillStyle = c; x.beginPath(); x.arc(W / 2, H / 2, 330 - i * 80, 0, 7); x.fill(); }); type(x, "B", W / 2, H / 2 + 6, 110, "#fff"); }), 0, 0, 0.065));
  return set(at(g, -0.45, 1.4, 0));
}
export function tv(c: string) {
  const g = set(at(box(2.9, 2.1, 1.25, 0.34, plastic(c, 0.16)), 0, 1.35, 0), at(puff(poly([[-0.98, 0.72], [0.98, 0.72], [0.98, -0.72], [-0.98, -0.72]], 0.34), 0.05, 0.09, plastic("#0b0b10", 0.08)), -0.3, 1.38, 0.62), at(print(1.84, 1.34, (x, W, H) => { x.beginPath(); x.roundRect(0, 0, W, H, 120); x.clip(); ["#ffffff", "#ffd21f", "#2ee6ff", "#17c37b", "#ff4f9a", "#e3202d", "#2b3bff"].forEach((k, i) => { x.fillStyle = k; x.fillRect((W / 7) * i, 0, W / 7 + 1, H); }); x.fillStyle = "#0b0b10"; x.beginPath(); x.arc(W / 2, H / 2, 150, 0, 7); x.fill(); x.fillStyle = "#fff"; x.beginPath(); x.moveTo(W / 2 - 46, H / 2 - 74); x.lineTo(W / 2 + 82, H / 2); x.lineTo(W / 2 - 46, H / 2 + 74); x.fill(); }, { emissive: new THREE.Color("#ffffff"), emissiveIntensity: 0.1 }), -0.3, 1.38, 0.742));
  for (const [y, k] of [[1.9, "#ffd21f"], [1.45, "#ffffff"]] as const) g.add(at(spin(rod(0.16, 0.16, plastic(k, 0.14)), PI / 2), 1.1, y, 0.66));
  for (let i = 0; i < 4; i++) g.add(at(box(0.4, 0.04, 0.06, 0.015, plastic("#0b0b10", 0.4)), 1.1, 1.05 - i * 0.12, 0.62));
  for (const k of [-1, 1]) g.add(spin(at(rod(0.035, 1.2, metal("#f1f1f6")), k * 0.42, 2.9, 0), 0, 0, -k * 0.55), at(ball(0.08, plastic("#ffffff", 0.1)), k * 0.73, 3.4, 0), at(rod(0.1, 0.34, plastic("#0b0b10", 0.3)), k * 0.9, 0.16, 0));
  return g;
}
export function arcade(c: string, c2: string) {
  const s = poly([[-0.75, 0], [0.75, 0], [0.8, 1.15], [0.35, 1.45], [0.28, 2.35], [0.72, 2.62], [0.62, 3.1], [-0.75, 3.1]], 0.12), side = spin(puff(s, 1.5, 0.07, plastic(c, 0.18)), 0, -PI / 2);
  const g = set(side, at(spin(print(1.34, 0.86, (x, W, H) => { x.fillStyle = "#0b0b10"; x.fillRect(0, 0, W, H); const px = 40, a = ["0011100", "0111110", "1101011", "1111111", "0100010", "1010101"]; x.fillStyle = "#c8ff2e"; a.forEach((r, j) => [...r].forEach((v, i) => v === "1" && x.fillRect(W / 2 + (i - 3.5) * px, 90 + j * px, px - 3, px - 3))); x.fillStyle = "#ff4f9a"; x.fillRect(W / 2 - 50, H - 90, 100, 30); }, { emissive: new THREE.Color("#ffffff"), emissiveIntensity: 0.2 }), -0.06), 0, 1.93, 0.42), at(spin(print(1.4, 0.36, (x, W, H) => { x.fillStyle = c2; x.fillRect(0, 0, W, H); type(x, "PLAY", W / 2, H / 2 + 6, 150, "#0b0b10"); }, { emissive: new THREE.Color(c2), emissiveIntensity: 0.25 }), -0.1), 0, 2.86, 0.77));
  const deck = set(at(rod(0.05, 0.32, metal("#f1f1f6")), -0.36, 0.16, 0), at(ball(0.13, plastic("#e3202d", 0.08)), -0.36, 0.36, 0));
  ["#ffd21f", "#2ee6ff", "#ffffff"].forEach((k, i) => deck.add(at(rod(0.1, 0.08, plastic(k, 0.1)), 0.08 + i * 0.25, 0.05, 0.02 - i * 0.05)));
  deck.position.set(0, 1.36, 0.65); deck.rotation.x = 0.55;
  g.add(deck);
  return g;
}
export function disco() {
  const ms: THREE.Matrix4[] = [], R = 1.2, up = new THREE.Vector3(0, 0, 1);
  for (let j = 1; j < 24; j++) { const t = (j / 24) * PI, n = Math.max(1, Math.round(Math.sin(t) * 46)); for (let i = 0; i < n; i++) { const a = (i / n) * PI * 2, v = new THREE.Vector3(Math.sin(t) * Math.cos(a), Math.cos(t), Math.sin(t) * Math.sin(a)); ms.push(mat4(v.clone().multiplyScalar(R), new THREE.Quaternion().setFromUnitVectors(up, v))); } }
  const tiles = inst(new THREE.BoxGeometry(0.145, 0.145, 0.05), metal("#ffffff", 0.03), ms), rnd = seeded(3), tint = ["#ffffff", "#ffffff", "#ffd9f0", "#d9f4ff", "#fff3c2"];
  ms.forEach((_, i) => tiles.setColorAt(i, new THREE.Color(tint[Math.floor(rnd() * 5)])));
  return set(at(set(ball(1.18, plastic("#2a2a33", 0.4)), tiles, at(rod(0.18, 0.2, metal("#f1f1f6")), 0, 1.28, 0), at(ring(0.13, 0.04, metal("#f1f1f6")), 0, 1.46, 0)), 0, 1.3, 0));
}
export function books() {
  const g = new THREE.Group(); let y = 0;
  ([["#ff4f9a", 2.3, 0.42, 0.1, "SPICE"], ["#2b3bff", 2.5, 0.52, -0.12, "BOOKTOK"], ["#17c37b", 2.1, 0.38, 0.2, "PART 4"], ["#e3202d", 1.9, 0.46, -0.05, "SLOW BURN"]] as const).forEach(([c, w, h, r, t]) => {
    const b = set(box(w, h, 1.6, 0.05, plastic(c, 0.3)), at(box(w - 0.06, h - 0.12, 1.56, 0.02, plastic("#fff4dc", 0.8, dull)), 0.06, 0, -0.04), at(print(w * 0.86, h * 0.62, (x, W, H) => type(x, t, W / 2, H / 2 + 4, Math.min(H * 0.86, (W / t.length) * 1.25), "#ffffff")), 0, 0, 0.806));
    b.position.y = y + h / 2; b.rotation.y = r; y += h + 0.005; g.add(b);
  });
  return g;
}
export function bear(c: string, belly: string) {
  const m = plastic(c, 0.12), w = plastic(belly, 0.16), k = plastic("#101014", 0.05), g = set(at(ball(0.98, m, 1, 0.92, 0.92), 0, 2.25, 0), at(ball(0.72, m, 1, 1.05, 0.85), 0, 0.98, 0), at(ball(0.5, w, 1, 1.05, 0.5), 0, 0.96, 0.4), at(ball(0.36, w, 1.15, 0.85, 0.6), 0, 2.0, 0.78), at(ball(0.11, k, 1.4, 1, 0.8), 0, 2.16, 1.0));
  for (const s of [-1, 1]) {
    const arm = at(ball(0.27, m, 0.8, 1.7, 0.8), s * 0.82, 1.18, 0.1); arm.rotation.z = s * 0.6;
    g.add(arm, at(ball(0.34, m), s * 0.72, 2.98, 0), at(ball(0.2, w, 1, 1, 0.5), s * 0.72, 2.98, 0.25), at(ball(0.33, m, 1, 0.9, 1.35), s * 0.4, 0.28, 0.22), at(ball(0.22, w, 1, 1, 0.3), s * 0.4, 0.3, 0.6), at(ball(0.1, k, 1, 1.3, 0.6), s * 0.38, 2.42, 0.82), at(ball(0.13, plastic("#ff8fc4", 0.3), 1.2, 0.8, 0.4), s * 0.6, 2.1, 0.76));
  }
  return g;
}
export function yarn(c: string) {
  const g = new THREE.Group(), R = seeded(5), tones = [c, c, "#ffffff"].map((x) => plastic(x, 0.6, { clearcoat: 0.1, sheen: 0.8 }));
  g.add(ball(1.08, plastic(c, 0.8, dull)));
  for (let i = 0; i < 46; i++) { const t = ring(1.09 + R() * 0.06, 0.055, tones[i % 9 === 4 ? 2 : 0]); t.rotation.set(R() * PI, R() * PI, R() * PI); g.add(t); }
  for (const k of [-1, 1]) { const n = set(rod(0.065, 3.3, plastic("#ffd21f", 0.2), 0.05), at(ball(0.15, plastic("#e3202d", 0.1)), 0, 1.68, 0)); n.rotation.z = k * 0.62; n.position.set(0, 0.35, -0.12 + k * 0.1); g.add(n); }
  g.add(wire([[0.5, -0.95, 0.5], [1.1, -1.12, 0.7], [1.6, -1.0, 0.3], [2.0, -1.12, 0.5]], 0.055, tones[0]));
  return set(at(g, 0, 1.15, 0));
}
export function suitcase(c: string, c2: string) {
  const g = set(at(box(1.8, 2.5, 0.85, 0.24, plastic(c, 0.2)), 0, 1.5, 0)), h = metal("#eceef2", 0.12), rib = plastic(c, 0.2);
  for (let i = -3; i <= 3; i++) g.add(at(box(0.1, 2.15, 0.12, 0.05, rib), i * 0.23, 1.5, 0.42));
  g.add(wire([[-0.45, 2.6, -0.1], [-0.45, 3.5, -0.1], [-0.38, 3.6, -0.1], [0.38, 3.6, -0.1], [0.45, 3.5, -0.1], [0.45, 2.6, -0.1]], 0.05, h), at(box(0.9, 0.16, 0.2, 0.07, plastic("#17171b", 0.4)), 0, 3.6, -0.1), at(box(1.82, 0.07, 0.87, 0.03, h), 0, 0.9, 0));
  for (const x of [-0.65, 0.65]) for (const z of [-0.25, 0.25]) g.add(at(spin(rod(0.15, 0.1, plastic("#17171b", 0.4)), 0, 0, PI / 2), x, 0.14, z));
  const st = (t: string, k: string, x: number, y: number, r: number) => { const o = at(print(0.72, 0.72, (q, W, H) => { q.fillStyle = k; q.beginPath(); q.arc(W / 2, H / 2, W / 2, 0, 7); q.fill(); type(q, t, W / 2, H / 2 + 8, 250, "#fff"); }), x, y, 0.492); o.rotation.z = r; g.add(o); };
  st("SEL", c2, -0.36, 2.1, 0.2); st("LIS", "#17171b", 0.34, 1.45, -0.25);
  return g;
}

/* ── wellness ── */
export function racket(c: string, grip: string) {
  const holes: P[][] = [];
  for (let y = -2; y <= 2; y++) for (let x = -2; x <= 2; x++) if (Math.hypot(x, y) < 2.6) { const [cx, cy] = [x * 0.26 + (y % 2 ? 0.13 : 0), y * 0.25]; if (Math.abs(cx) < 0.66) holes.push([[cx + 0.07, cy], [cx, cy + 0.07], [cx - 0.07, cy], [cx, cy - 0.07]]); }
  const head = at(puff(blob([[0, 1.05], [0.75, 0.75], [0.98, 0], [0.62, -0.75], [0.18, -1.05], [-0.18, -1.05], [-0.62, -0.75], [-0.98, 0], [-0.75, 0.75]], holes), 0.14, 0.08, plastic(c, 0.16), 6), 0, 2.35, 0);
  const g = set(head, at(rod(0.14, 1.1, plastic(grip, 0.6, dull)), 0, 0.72, 0), at(rod(0.18, 0.12, plastic("#17171b", 0.3)), 0, 0.15, 0));
  for (let i = 0; i < 7; i++) g.add(at(spin(ring(0.142, 0.018, plastic("#17171b", 0.5)), PI / 2 + 0.22), 0, 0.34 + i * 0.13, 0));
  g.rotation.z = 0.32;
  const b = set(ball(0.42, plastic("#d8ff2e", 0.6, { sheen: 1, clearcoat: 0.05 }))), seam = plastic("#ffffff", 0.5, dull);
  const pts: [number, number, number][] = []; for (let i = 0; i < 60; i++) { const t = (i / 60) * PI * 2, v = new THREE.Vector3(Math.cos(t) + 0.35 * Math.cos(3 * t), Math.sin(t) - 0.35 * Math.sin(3 * t), 0.95 * Math.sin(2 * t)).normalize().multiplyScalar(0.42); pts.push([v.x, v.y, v.z]); }
  b.add(wire(pts, 0.022, seam, true)); b.position.set(0.85, 0.42, 0.5);
  return set(g, b);
}
export function capsule(a: string, b: string) {
  const one = (x: string, y: string) => set(at(new THREE.Mesh(new THREE.CapsuleGeometry(0.48, 0.0001, 24, 48), plastic(x, 0.06)), 0, 0.5, 0), at(rod(0.48, 1, plastic(x, 0.06)), 0, 0, 0), at(rod(0.505, 0.9, plastic(y, 0.06)), 0, -0.46, 0), at(ball(0.505, plastic(y, 0.06)), 0, -0.9, 0));
  const g = one(a, b), h = one("#ffffff", a); g.rotation.z = 0.62; g.position.set(-0.25, 1.2, 0); h.rotation.set(0.3, 0, -1.05); h.position.set(0.55, 0.95, -0.85);
  const k = set(g, h), gum = [["#17c37b", -1.15, 0.28, 0.6], ["#ffd21f", 0.95, 0.24, 0.65], ["#ff4f9a", 0.28, 0.2, 0.95]] as const;
  gum.forEach(([c, x, r, z]) => k.add(at(ball(r, plastic(c, 0.08)), x, r, z)));
  return k;
}
export function smiley(c: string) {
  const k = plastic("#101014", 0.06), g = set(ball(1.2, plastic(c, 0.1)));
  for (const s of [-1, 1]) { const e = at(ball(0.15, k, 1, 1.7, 0.5), s * 0.4, 0.3, 1.1); e.rotation.y = s * 0.34; g.add(e, at(ball(0.2, plastic("#ff8fc4", 0.3), 1.2, 0.8, 0.35), s * 0.76, -0.06, 0.92)); }
  const mouth: [number, number, number][] = []; for (let i = 0; i <= 12; i++) { const a = -0.62 + (i / 12) * 1.24, v = new THREE.Vector3(Math.sin(a) * 0.95, -0.34 - Math.cos(a * 1.25) * 0.28, 0); v.z = Math.sqrt(1.44 - v.x ** 2 - v.y ** 2) + 0.01; mouth.push([v.x, v.y, v.z]); }
  g.add(wire(mouth, 0.07, k));
  // Flower petals around: calm, not corporate.
  const pet = plastic("#ffffff", 0.2);
  for (let i = 0; i < 9; i++) { const a = (i / 9) * PI * 2, p = at(ball(0.58, pet, 1, 1, 0.42), Math.cos(a) * 1.35, Math.sin(a) * 1.35, -0.25); g.add(p); }
  return set(at(g, 0, 1.95, 0));
}
export function massager(c: string, tip: string) {
  const dark = plastic("#17171b", 0.3), g = set(at(spin(puff(poly([[-0.95, 0.42], [0.95, 0.42], [0.95, -0.42], [-0.95, -0.42]], 0.36), 0.3, 0.2, plastic(c, 0.2)), 0), 0, 2.3, 0), at(spin(puff(poly([[-0.3, 1], [0.3, 1], [0.24, -1], [-0.24, -1]], 0.2), 0.12, 0.16, dark), 0, 0, 0.1), 0.42, 1.1, 0), at(spin(rod(0.26, 0.5, metal("#eceef2")), 0, 0, PI / 2), -1.3, 2.3, 0), at(ball(0.46, plastic(tip, 0.4)), -1.75, 2.3, 0));
  for (let i = 0; i < 4; i++) g.add(at(ball(0.05, new THREE.MeshBasicMaterial({ color: i < 3 ? "#c8ff2e" : "#555" })), 0.2 + i * 0.16, 2.3, 0.36));
  for (let i = 0; i < 5; i++) g.add(at(box(0.05, 0.5, 0.06, 0.02, dark), 0.84 + i * 0.085, 2.3, 0.33 - i * 0.02));
  return g;
}
export function moon(c: string, star: string) {
  const s = new THREE.Shape(); s.absarc(0, 0, 1.2, 0.95, 5.3, false); s.absarc(0.62, 0.06, 0.98, 4.75, 1.55, true);
  const g = set(at(puff(s, 0.2, 0.24, plastic(c, 0.2)), 0, 0, 0)), st = (r: number, x: number, y: number, k: string) => { const p: P[] = []; for (let i = 0; i < 10; i++) { const a = (i / 10) * PI * 2 + PI / 2, q = i % 2 ? r * 0.52 : r; p.push([Math.cos(a) * q, Math.sin(a) * q]); } const o = at(puff(poly(p, r * 0.16), 0.08, 0.1, plastic(k, 0.12)), x, y, 0.1); o.rotation.z = 0.2; g.add(o); };
  st(0.36, 0.85, 0.42, star); st(0.2, 1.3, -0.35, "#ffffff"); st(0.15, 0.55, -0.35, star);
  // A sleepy eye.
  g.add(wire([[-0.82, 0.12, 0.35], [-0.68, 0, 0.37], [-0.5, 0.06, 0.34]], 0.04, plastic("#101014", 0.2)));
  return set(at(g, 0, 1.3, 0));
}
export function cup(c: string) {
  const g = set(turn([[0, 0.9], [0.1, 0.92], [0.55, 1.25], [0.86, 2.0], [0.92, 2.5], [0.84, 2.5], [0.78, 2.02], [0.48, 1.35], [0, 1.05]], plastic(c, 0.24, { sheen: 0.6, clearcoat: 0.5 }), 0.1), at(spin(ring(0.89, 0.075, plastic(c, 0.24)), PI / 2), 0, 2.5, 0), at(rod(0.09, 0.8, plastic(c, 0.24), 0.14), 0, 0.55, 0), at(ball(0.13, plastic(c, 0.24)), 0, 0.14, 0));
  for (let i = 0; i < 3; i++) g.add(at(spin(ring(0.12 + i * 0.012, 0.028, plastic(c, 0.24)), PI / 2), 0, 0.36 + i * 0.16, 0));
  const drop = new THREE.Mesh(new THREE.LatheGeometry(V(soft([[0, 0], [0.34, 0.12], [0.4, 0.42], [0.18, 0.86], [0, 1.2]], 0.2)), 48), plastic("#e3202d", 0.05)); drop.position.set(1.15, 0.3, 0.35); drop.scale.setScalar(0.85);
  g.add(drop);
  return g;
}

/* ── home ── */
export function cactus(c: string, pot: string) {
  const ribbed = (r: number, h: number) => { const geo = new THREE.CapsuleGeometry(r, h, 24, 80), p = geo.attributes.position; for (let i = 0; i < p.count; i++) { const a = Math.atan2(p.getZ(i), p.getX(i)), k = 1 + 0.075 * Math.cos(a * 11); p.setX(i, p.getX(i) * k); p.setZ(i, p.getZ(i) * k); } geo.computeVertexNormals(); return new THREE.Mesh(geo, plastic(c, 0.35)); };
  const g = set(turn([[0, 0], [0.62, 0], [0.84, 0.95], [0.92, 0.95], [0.92, 1.2], [0.8, 1.2], [0.76, 1.02], [0, 1.02]], plastic(pot, 0.24), 0.06), at(ribbed(0.46, 1.3), 0, 2.0, 0));
  g.add(wire([[0.4, 1.9, 0], [0.85, 1.92, 0], [0.98, 2.15, 0], [0.98, 2.6, 0]], 0.19, plastic(c, 0.35)), at(ball(0.19, plastic(c, 0.35)), 0.98, 2.6, 0), wire([[-0.4, 2.2, 0], [-0.76, 2.22, 0], [-0.86, 2.42, 0], [-0.86, 2.75, 0]], 0.16, plastic(c, 0.35)), at(ball(0.16, plastic(c, 0.35)), -0.86, 2.75, 0));
  const pink = plastic("#ff4f9a", 0.2); for (let i = 0; i < 7; i++) { const a = (i / 7) * PI * 2; g.add(at(ball(0.13, pink, 1, 0.6, 1), Math.cos(a) * 0.15, 3.12, Math.sin(a) * 0.15)); } g.add(at(ball(0.09, plastic("#ffd21f", 0.2)), 0, 3.2, 0));
  return g;
}
export function candle(c: string, text: string) {
  const flame = new THREE.Mesh(new THREE.LatheGeometry(V(soft([[0, 0], [0.17, 0.16], [0.16, 0.4], [0.04, 0.82], [0, 0.92]], 0.14)), 36), new THREE.MeshBasicMaterial({ color: "#ffb31a" })), core = new THREE.Mesh(flame.geometry, new THREE.MeshBasicMaterial({ color: "#fff7d6" })); core.scale.setScalar(0.55);
  return set(turn([[0, 0.08], [0.92, 0.08], [0.92, 1.5], [0, 1.5]], plastic(c, 0.4, { emissive: new THREE.Color(c), emissiveIntensity: 0.22 }), 0.06), turn([[0, 0], [1, 0], [1, 1.95], [0.95, 1.95]], glass("#ffffff", 0.24), 0.12), label(1.004, 0.4, 1.3, text, "#111", "#ffffff", 1.5), at(rod(0.03, 0.26, plastic("#17171b", 0.7, dull)), 0, 1.6, 0), at(flame, 0, 1.66, 0), at(core, 0, 1.7, 0.1));
}
export function airfryer(c: string) {
  const dark = plastic("#17171b", 0.3), g = set(turn([[0, 0], [1.05, 0], [1.2, 0.5], [1.22, 1.9], [0.85, 2.5], [0, 2.56]], plastic(c, 0.18), 0.35), at(puff(poly([[-0.72, 0.5], [0.72, 0.5], [0.72, -0.5], [-0.72, -0.5]], 0.24), 0.5, 0.07, dark), 0, 0.85, 0.82), at(box(0.34, 0.3, 0.6, 0.1, plastic(c, 0.18)), 0, 0.95, 1.5), at(box(0.46, 0.5, 0.2, 0.09, dark), 0, 0.9, 1.78));
  const dial = at(spin(set(rod(0.3, 0.16, metal("#eceef2")), at(box(0.05, 0.06, 0.24, 0.02, plastic("#ff3b30", 0.2)), 0, 0.1, 0.12)), PI / 2 - 0.36), 0, 1.92, 1.1); g.add(dial);
  const fry = plastic("#ffc62e", 0.4), R = seeded(9); for (let i = 0; i < 7; i++) { const f = at(box(0.13, 0.95, 0.13, 0.03, fry), -0.6 + i * 0.2, 2.75 + R() * 0.2, (R() - 0.5) * 0.3); f.rotation.set(R() - 0.5, 0, (3 - i) * 0.13); g.add(f); }
  return g;
}
export function armchair(c: string) {
  const m = plastic(c, 0.62, { sheen: 1, clearcoat: 0.05 }), g = set(at(box(2.1, 0.7, 1.7, 0.32, m), 0, 0.75, 0.1), at(box(2.3, 1.75, 0.75, 0.36, m), 0, 1.45, -0.7), at(box(1.5, 0.42, 1.4, 0.2, m), 0, 1.22, 0.25));
  for (const k of [-1, 1]) g.add(at(box(0.62, 1.15, 1.9, 0.3, m), k * 1.12, 1.0, 0.05)); for (const x of [-0.95, 0.95]) for (const z of [-0.7, 0.75]) g.add(at(rod(0.09, 0.45, plastic("#ffd21f", 0.2), 0.12), x, 0.22, z));
  const p = at(box(0.95, 0.95, 0.34, 0.16, plastic("#ff4f9a", 0.6, { sheen: 1 })), 0.25, 1.75, 0.02); p.rotation.set(-0.25, 0, 0.35); g.add(p);
  return g;
}
export function bowl(c: string) {
  const bone = (m: THREE.Material, w = 0.5) => { const b = set(spin(rod(0.16, w * 2, m), 0, 0, PI / 2)); for (const k of [-1, 1]) for (const s of [-1, 1]) b.add(at(ball(0.22, m), k * w, s * 0.17, 0)); return b; };
  const g = set(turn([[0, 0], [1.4, 0], [1.1, 0.85], [1.0, 0.88], [0.92, 0.4], [0, 0.36]], plastic(c, 0.14), 0.1), at(bone(plastic("#ffffff", 0.2), 0.36), 0, 0.42, 1.3)), R = seeded(21), k = plastic("#a5562a", 0.6, dull);
  (g.children[1] as THREE.Group).rotation.x = -0.34;
  for (let i = 0; i < 60; i++) { const a = R() * 7, r = Math.sqrt(R()) * 0.86; g.add(at(ball(0.15, i % 5 ? k : plastic("#ffb52e", 0.6, dull), 1, 0.8, 1), Math.cos(a) * r, 0.62 + (1 - r) * 0.42 + R() * 0.1, Math.sin(a) * r)); }
  const b = bone(plastic("#fff4dc", 0.35), 0.75); b.position.set(0.25, 1.5, 0.05); b.rotation.set(0, 0.3, 0.75); g.add(b);
  return g;
}

/* ── mobility ── */
const wheel = (r: number, w: number, hub: string) => { const g = set(spin(rod(r, w, plastic("#17171b", 0.5, dull)), PI / 2), at(spin(rod(r * 0.6, 0.04, metal(hub, 0.12)), PI / 2), 0, 0, w / 2 + 0.01), at(spin(rod(r * 0.6, 0.04, metal(hub, 0.12)), PI / 2), 0, 0, -w / 2 - 0.01)); for (let i = 0; i < 5; i++) { const s = at(box(r * 1.0, 0.07, 0.03, 0.012, plastic("#17171b", 0.4)), 0, 0, w / 2 + 0.035); s.rotation.z = (i / 5) * PI; g.add(s); } return g; };
export function car(c: string, sign?: string, plug = false) {
  const body = blob([[-1.95, 0.45], [-1.98, 0.95], [-1.5, 1.12], [-0.4, 1.2], [0.9, 1.18], [1.85, 0.95], [2.02, 0.6], [1.9, 0.4], [0, 0.36]]), top = blob([[-1.4, 1.1], [-1.05, 1.72], [-0.2, 1.92], [0.55, 1.72], [1.1, 1.14], [0, 1.05]]);
  const g = set(puff(body, 1.15, 0.26, plastic(c, 0.1)), puff(top, 0.95, 0.2, plastic("#101018", 0.04)), puff(blob([[-1.0, 1.82], [-0.2, 2.0], [0.48, 1.8], [-0.2, 1.84]]), 0.92, 0.12, plastic(c, 0.1)));
  for (const z of [-1, 1]) for (const x of [-1.2, 1.22]) g.add(at(wheel(0.45, 0.32, "#eceef2"), x, 0.42, z * 0.72));
  for (const z of [-0.48, 0.48]) g.add(at(ball(0.16, new THREE.MeshBasicMaterial({ color: "#fffbe0" }), 0.6, 1, 1.4), 2.14, 0.82, z), at(ball(0.12, new THREE.MeshBasicMaterial({ color: "#ff3b30" }), 0.5, 1, 1.6), -2.14, 0.88, z));
  if (sign) g.add(at(box(0.9, 0.34, 0.5, 0.1, plastic("#ffffff", 0.2, { emissive: new THREE.Color("#ffd21f"), emissiveIntensity: 0.4 })), -0.2, 2.22, 0), at(print(0.8, 0.3, (x, W, H) => type(x, sign, W / 2, H / 2 + 6, 200, "#111")), -0.2, 2.22, 0.256));
  if (plug) { const green = plastic("#c8f52a", 0.15); g.add(wire([[-1.85, 0.95, 0.86], [-2.3, 1.1, 1.05], [-2.6, 0.5, 1.1], [-2.2, 0.12, 1.2], [-1.4, 0.1, 1.35], [-0.6, 0.12, 1.3]], 0.065, green), at(box(0.2, 0.26, 0.16, 0.05, green), -1.78, 0.95, 0.86)); const bolt = at(puff(poly([[0.1, 0.4], [-0.24, -0.04], [-0.02, -0.04], [-0.1, -0.4], [0.24, 0.06], [0.02, 0.06]], 0.02), 0.02, 0.03, green), 0.1, 0.82, 0.9); g.add(bolt); }
  return set(g);
}
export function carkey(c: string) {
  const m = metal("#eceef2", 0.12), g = set(puff(poly([[-0.62, 0.9], [0.62, 0.9], [0.55, -0.9], [-0.55, -0.9]], 0.36), 0.16, 0.14, plastic("#17171b", 0.25)), at(puff(poly([[-0.16, 0.4], [0.16, 0.4], [0.16, -1.1], [0.02, -1.28], [-0.16, -1.1]], 0.05), 0.02, 0.05, m), 0, -1.3, 0), at(ring(0.34, 0.06, m), 0, 1.3, 0));
  for (let i = 0; i < 3; i++) g.add(at(puff(poly([[-0.34, 0.16], [0.34, 0.16], [0.34, -0.16], [-0.34, -0.16]], 0.12), 0.02, 0.05, plastic(["#17c37b", "#ffffff", "#ff3b30"][i], 0.2)), 0, 0.5 - i * 0.46, 0.17));
  for (let i = 0; i < 4; i++) g.add(at(box(0.12, 0.12, 0.1, 0.02, m), 0.2, -1.55 - i * 0.22, 0));
  const tag = at(set(puff(poly([[-0.42, 0.55], [0, 0.85], [0.42, 0.55], [0.42, -0.6], [-0.42, -0.6]], 0.1), 0.04, 0.05, plastic(c, 0.25)), at(print(0.7, 0.7, (x, W, H) => { type(x, "1ST", W / 2, H * 0.32, 250, "#111"); type(x, "CAR", W / 2, H * 0.7, 250, "#111"); }), 0, -0.08, 0.085)), 1.0, 0.75, 0.1); tag.rotation.z = 0.35; g.add(tag);
  g.rotation.z = -0.3;
  return set(at(g, 0, 2.4, 0));
}
export function scooter(c: string) {
  const dark = plastic("#17171b", 0.3), m = plastic(c, 0.16), g = set(at(wheel(0.42, 0.2, "#eceef2"), -1.35, 0.42, 0), at(wheel(0.42, 0.2, "#eceef2"), 1.35, 0.42, 0), at(box(2.0, 0.17, 0.56, 0.07, m), -0.2, 0.5, 0), at(box(1.7, 0.03, 0.46, 0.012, dark), -0.2, 0.6, 0));
  g.add(wire([[0.76, 0.5, 0], [1.1, 0.62, 0], [1.3, 1.0, 0]], 0.1, m), spin(at(rod(0.085, 2.7, m), 1.16, 2.05, 0), 0, 0, 0.1), wire([[-1.75, 0.75, 0], [-1.4, 0.95, 0], [-0.98, 0.72, 0]], 0.06, dark), wire([[1.0, 0.8, 0], [1.36, 0.96, 0], [1.76, 0.72, 0]], 0.06, dark));
  g.add(at(spin(rod(0.06, 1.15, dark), PI / 2), 1.02, 3.4, 0), at(box(0.2, 0.2, 0.3, 0.07, dark), 1.06, 3.44, 0), at(ball(0.11, new THREE.MeshBasicMaterial({ color: "#fffbe0" }), 0.6, 1, 1), 1.24, 3.0, 0)); for (const k of [-1, 1]) g.add(at(spin(rod(0.085, 0.36, plastic("#c8f52a", 0.4)), PI / 2), 1.02, 3.4, k * 0.5));
  return g;
}

/* ── apps and money ── */
export function tote(c: string, ink: string) {
  const g = set(at(box(2, 2.1, 0.9, 0.1, plastic(c, 0.25)), 0, 1.05, 0), at(print(1.6, 1.6, (x, W, H) => { x.fillStyle = ink; x.translate(W / 2, H / 2 + 20); x.scale(2.1, 2.1); x.beginPath(); x.moveTo(0, 110); x.bezierCurveTo(-190, -20, -110, -150, 0, -60); x.bezierCurveTo(110, -150, 190, -20, 0, 110); x.fill(); }), 0, 1.0, 0.456)), m = plastic(ink, 0.3);
  for (const z of [0.28, -0.28]) g.add(wire([[-0.5, 2.0, z], [-0.46, 2.6, z], [0, 2.9, z], [0.46, 2.6, z], [0.5, 2.0, z]], 0.065, m));
  const ptr = at(puff(poly([[0, 0], [0.18, -1.0], [0.42, -0.74], [0.68, -1.14], [0.88, -1.0], [0.62, -0.62], [0.96, -0.56]], 0.05), 0.1, 0.07, plastic("#ffffff", 0.15)), 0.5, 0.95, 0.75); g.add(ptr);
  return g;
}
export function bubbles(c: string) {
  const s = poly([[-1.3, 0.85], [1.3, 0.85], [1.3, -0.75], [0.2, -0.75], [-0.3, -1.3], [-0.4, -0.75], [-1.3, -0.75]], 0.3), heart = new THREE.Shape(); heart.moveTo(0, -0.5); heart.bezierCurveTo(-0.95, 0.12, -0.55, 0.78, 0, 0.32); heart.bezierCurveTo(0.55, 0.78, 0.95, 0.12, 0, -0.5);
  const g = set(puff(s, 0.3, 0.16, plastic(c, 0.1)), at(puff(heart, 0.12, 0.12, plastic("#ffffff", 0.08)), -0.45, 0.06, 0.4)), one = at(print(0.8, 0.9, (x, W, H) => type(x, "99", W / 2, H / 2, 430, "#ffffff")), 0.62, 0.06, 0.32);
  g.add(one, at(set(ball(0.42, plastic("#ffd21f", 0.08)), at(ball(0.05, plastic("#111", 0.1)), -0.13, 0.08, 0.4), at(ball(0.05, plastic("#111", 0.1)), 0.13, 0.08, 0.4), wire([[-0.16, -0.08, 0.385], [0, -0.17, 0.4], [0.16, -0.08, 0.385]], 0.028, plastic("#111", 0.1))), 1.3, 0.98, 0.35));
  return set(at(g, 0, 1.4, 0));
}
export function cards(a: string, b: string, c: string) {
  const g = new THREE.Group();
  [a, b, c].forEach((k, i) => { const d = set(box(2.5, 1.56, 0.07, 0.03, plastic(k, 0.16)), at(box(0.4, 0.3, 0.03, 0.012, metal("#f5d77a", 0.14)), -0.8, 0.16, 0.04), at(print(1.1, 0.5, (x, W, H) => type(x, `${i + 1}/3`, W / 2, H / 2, 290, i === 1 ? "#ffffff" : "#111")), 0.6, -0.42, 0.04)); d.position.set((i - 1) * 0.28, (1 - i) * 0.72, (i - 1) * 0.42); d.rotation.z = (i - 1) * -0.1; g.add(d); });
  g.rotation.x = -0.2;
  return set(at(g, 0, 1.6, 0));
}
export function coins(c: string) {
  const m = metal(c, 0.18), e = metal("#d99a1a", 0.25), one = () => { const o = set(rod(0.62, 0.17, m, 0.62, 80), at(spin(ring(0.55, 0.045, e), PI / 2), 0, 0.085, 0)); return o; }, g = new THREE.Group();
  [2, 4, 7].forEach((n, i) => { for (let k = 0; k < n; k++) { const o = one(); o.position.set((i - 1) * 1.32 + Math.sin(k * 3 + i) * 0.04, 0.09 + k * 0.185, 0); g.add(o); } });
  const up = plastic("#17c37b", 0.14); g.add(wire([[-1.6, 1.15, 0.5], [-0.6, 1.6, 0.5], [0.1, 1.5, 0.5], [1.15, 2.6, 0.5]], 0.1, up)); const tip = at(puff(poly([[0, 0.34], [-0.32, -0.22], [0.32, -0.22]], 0.05), 0.08, 0.06, up), 1.27, 2.74, 0.5); tip.rotation.z = -0.72; g.add(tip);
  return g;
}
export function cap(c: string, tassel: string) {
  const m = plastic(c, 0.22), t = plastic(tassel, 0.25), g = set(turn([[0.8, 0], [0.95, 0.02], [0.98, 0.75], [0, 0.85]], m, 0.06)), top = at(spin(box(2.5, 2.5, 0.14, 0.05, m), PI / 2, 0, PI / 4), 0, 0.9, 0);
  g.add(top, at(ball(0.11, t), 0, 1.02, 0), wire([[0, 1.02, 0], [0.7, 1.04, 0.4], [1.28, 0.98, 0.72], [1.36, 0.6, 0.76], [1.36, 0.1, 0.76]], 0.045, t), at(rod(0.17, 0.5, t, 0.08), 1.36, -0.12, 0.76));
  g.rotation.set(0.3, 0, -0.1);
  return set(at(g, 0, 0.6, 0));
}
