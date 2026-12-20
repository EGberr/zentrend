import * as THREE from "three";
import { V, plastic, metal, glass, liquid, soft, turn, can, at, box, set, label } from "./kit";

export function dropper(tint: string, juice: string, cap: string, text: string) {
  const body = turn([[0, 0], [0.62, 0], [0.62, 1.5], [0.26, 1.78], [0.26, 1.95]], glass(tint, 0.5), 0.14);
  const fill = turn([[0, 0.07], [0.55, 0.07], [0.55, 1.18], [0, 1.18]], liquid(juice), 0.1);
  const collar = can(0.33, 1.86, 2.2, plastic(cap, 0.22), 0.04), bulb = turn([[0, 2.18], [0.2, 2.18], [0.23, 2.5], [0.17, 2.86], [0, 2.94]], plastic(cap, 0.55, { clearcoat: 0.1 }), 0.12);
  const pipe = can(0.07, 0.3, 1.9, glass("#ffffff", 0.35), 0.02);
  return set(fill, pipe, body, label(0.62, 0.35, 1.15, text), collar, bulb);
}
export function spray(tint: string, cap: string, text: string, ink = "#111", frosted = true) {
  const body = turn([[0, 0], [0.56, 0], [0.56, 1.95], [0.3, 2.14], [0, 2.14]], frosted ? plastic(tint, 0.34, { clearcoat: 0.25 }) : glass(tint), 0.13);
  const neck = can(0.24, 2.1, 2.3, metal("#e9e9ec"), 0.03), head = can(0.27, 2.28, 2.62, plastic(cap, 0.25), 0.06);
  const nozzle = at(new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.05, 0.06, 24), metal("#cfcfd4")), 0, 2.46, 0.27);
  nozzle.rotation.x = Math.PI / 2;
  return set(body, label(0.56, 0.45, 1.5, text, ink), neck, head, nozzle);
}
export function tube(color: string, cap: string, text: string, ink = "#fff") {
  // A squeezed tube: round at the cap, flat at the seam.
  const geo = new THREE.CylinderGeometry(0.6, 0.6, 2.2, 72, 40, true), p = geo.attributes.position, flat = (y: number) => { const t = THREE.MathUtils.clamp((y + 1.1) / 2.2, 0, 1); return t * t * (3 - 2 * t); };
  for (let i = 0; i < p.count; i++) { const k = flat(p.getY(i)); p.setZ(i, p.getZ(i) * (1 - k * 0.955)); p.setX(i, p.getX(i) * (1 + k * 0.28)); }
  geo.computeVertexNormals();
  const skin = plastic(color, 0.3), body = at(new THREE.Mesh(geo, skin), 0, 1.72, 0);
  skin.side = THREE.DoubleSide;
  const seam = at(box(1.54, 0.24, 0.07, 0.025, skin), 0, 2.88, 0);
  const tag = label(0.6, 0.95, 2.05, text, ink, null, 1.8), q = tag.geometry.attributes.position;
  for (let i = 0; i < q.count; i++) { const k = flat(q.getY(i) + tag.position.y - 1.72); q.setZ(i, q.getZ(i) * (1 - k * 0.955) + 0.02); q.setX(i, q.getX(i) * (1 + k * 0.28)); }
  return set(can(0.56, 0, 0.6, plastic(cap, 0.2), 0.07), body, seam, tag);
}
export function jar(color: string, lid: string, text: string, ink = "#111") {
  return set(turn([[0, 0], [0.92, 0], [0.92, 0.78], [0, 0.78]], plastic(color, 0.2), 0.2), label(0.92, 0.16, 0.66, text, ink, null, 1.6), can(0.95, 0.8, 1.2, lid.startsWith("m") ? metal(lid.slice(1)) : plastic(lid, 0.2), 0.07));
}
export function gloss(color: string) {
  const body = can(0.34, 0, 1.7, glass("#ffffff", 0.2), 0.09), fill = can(0.3, 0.05, 1.6, plastic(color, 0.1), 0.09);
  return set(fill, body, can(0.35, 1.72, 2.85, plastic(color, 0.16), 0.08), can(0.355, 1.7, 1.78, metal("#f3d9c0"), 0.02));
}
export function perfume(juice: string, cap: string) {
  const out = box(1.5, 1.6, 0.66, 0.12, glass("#fff3e2", 0.3)), inn = box(1.28, 1.16, 0.46, 0.07, liquid(juice));
  return set(at(inn, 0, 0.72, 0), at(out, 0, 0.8, 0), can(0.2, 1.58, 1.8, metal("#e2bd74"), 0.03), at(box(0.86, 0.72, 0.6, 0.09, plastic(cap, 0.14)), 0, 2.14, 0));
}
export function lipstick(color: string, shell = "#101012") {
  const base = can(0.42, 0, 1.2, plastic(shell, 0.12), 0.05), ring = can(0.37, 1.16, 1.72, metal("#f0c98a"), 0.04);
  // The bullet is a cylinder cut at an angle, with a soft rim.
  const geo = new THREE.LatheGeometry(V(soft([[0, 0], [0.29, 0], [0.29, 1.15], [0, 1.15]], 0.07)), 72), p = geo.attributes.position;
  for (let i = 0; i < p.count; i++) { const y = p.getY(i); if (y > 0.5) p.setY(i, y - ((p.getZ(i) / 0.29 + 1) / 2) * 0.46 * ((y - 0.5) / 0.65)); }
  geo.computeVertexNormals();
  return set(base, ring, at(new THREE.Mesh(geo, plastic(color, 0.32, { clearcoat: 0.45, sheen: 0.4 })), 0, 1.66, 0));
}
export function compact(color: string) {
  const base = turn([[0, 0], [0.98, 0], [0.98, 0.26], [0, 0.26]], plastic(color, 0.16), 0.1), pad = turn([[0, 0.2], [0.76, 0.24], [0.76, 0.3], [0, 0.34]], plastic("#f0c3a0", 0.8, { clearcoat: 0 }), 0.03), rim = at(new THREE.Mesh(new THREE.TorusGeometry(0.79, 0.035, 20, 90), metal("#ffd9b0")), 0, 0.275, 0);
  rim.rotation.x = Math.PI / 2;
  const shell = turn([[0, 0], [0.98, 0], [0.98, 0.2], [0, 0.2]], plastic(color, 0.16), 0.08), mirror = at(new THREE.Mesh(new THREE.CircleGeometry(0.8, 72), metal("#f4f6ff", 0.02)), 0, -0.004, 0);
  mirror.rotation.x = Math.PI / 2;
  const hinge = new THREE.Group(); hinge.add(at(shell, 0, 0, 0.98), at(mirror, 0, -0.004, 0.98)); hinge.position.set(0, 0.28, -0.98); hinge.rotation.x = -1.75;
  return set(base, pad, rim, hinge);
}
export function stone(color: string) {
  const s = new THREE.Shape();
  s.moveTo(0, -1.05); s.bezierCurveTo(-0.85, -0.75, -1.25, 0.05, -0.98, 0.62); s.bezierCurveTo(-0.74, 1.06, -0.2, 0.98, 0, 0.5); s.bezierCurveTo(0.2, 0.98, 0.74, 1.06, 0.98, 0.62); s.bezierCurveTo(1.25, 0.05, 0.85, -0.75, 0, -1.05);
  const geo = new THREE.ExtrudeGeometry(s, { depth: 0.1, bevelEnabled: true, bevelThickness: 0.11, bevelSize: 0.12, bevelSegments: 10, curveSegments: 48 });
  geo.center();
  return set(at(new THREE.Mesh(geo, plastic(color, 0.1, { clearcoat: 1, sheen: 0.6, sheenColor: new THREE.Color("#ffd6dc") })), 0, 1.17, 0));
}
export function nails(color: string) {
  const g = new THREE.Group(), L = [1.35, 1.75, 1.95, 1.8, 1.3];
  L.forEach((h, i) => {
    const geo = new THREE.CylinderGeometry(0.3, 0.3, h, 40, 40, true, -1.15, 2.3), p = geo.attributes.position;
    for (let k = 0; k < p.count; k++) {
      const t = p.getY(k) / h + 0.5, tip = t > 0.45 ? Math.sqrt(Math.max(0, 1 - ((t - 0.45) / 0.55) ** 2.2)) : 1, root = t < 0.14 ? Math.sqrt(1 - ((0.14 - t) / 0.14) ** 2 * 0.75) : 1, w = tip * root;
      p.setX(k, p.getX(k) * w); p.setZ(k, 0.3 - (0.3 - p.getZ(k)) * w - t * t * 0.12);
    }
    geo.computeVertexNormals();
    const m = at(new THREE.Mesh(geo, plastic(["#111214", color, "#ffffff", color, "#ffc21a"][i], 0.06, { clearcoat: 1, side: THREE.DoubleSide })), (i - 2) * 0.64, 1 + h / 2 - 0.95 + [0, 0.22, 0.3, 0.2, -0.06][i], 0);
    m.rotation.z = (2 - i) * 0.07;
    g.add(m);
  });
  return g;
}
export function mask(color: string) {
  // A light-therapy mask: half an ellipsoid with openings and rows of lamps.
  const s = new THREE.Shape();
  s.moveTo(0, -1.2); s.bezierCurveTo(-0.6, -1.15, -0.95, -0.4, -0.95, 0.25); s.bezierCurveTo(-0.95, 1, -0.5, 1.25, 0, 1.25); s.bezierCurveTo(0.5, 1.25, 0.95, 1, 0.95, 0.25); s.bezierCurveTo(0.95, -0.4, 0.6, -1.15, 0, -1.2);
  for (const k of [-1, 1]) { const h = new THREE.Path(); h.absellipse(k * 0.4, 0.3, 0.23, 0.13, 0, Math.PI * 2, true, 0); s.holes.push(h); }
  const mouth = new THREE.Path(); mouth.absellipse(0, -0.62, 0.25, 0.09, 0, Math.PI * 2, true, 0); s.holes.push(mouth);
  const bend = (g: THREE.BufferGeometry) => { const p = g.attributes.position; for (let i = 0; i < p.count; i++) { const x = p.getX(i), y = p.getY(i); p.setZ(i, p.getZ(i) + 0.62 - 0.6 * x * x - 0.16 * y * y + 0.2 * Math.exp(-(x * x * 26 + (y + 0.08) ** 2 * 7))); } g.computeVertexNormals(); return g; };
  const tri = new THREE.ShapeGeometry(s, 40);
  // ShapeGeometry has no inner vertices: subdivide so the surface can bend.
  let geo: THREE.BufferGeometry = tri.toNonIndexed();
  for (let k = 0; k < 4; k++) {
    const p = geo.attributes.position, v: number[] = [];
    for (let i = 0; i < p.count; i += 3) {
      const [a, b, c] = [0, 1, 2].map((j) => new THREE.Vector3().fromBufferAttribute(p, i + j)), m = [[a, b], [b, c], [c, a]].map(([x, y]) => x.clone().add(y).multiplyScalar(0.5));
      for (const t of [[a, m[0], m[2]], [m[0], b, m[1]], [m[2], m[1], c], [m[0], m[1], m[2]]]) for (const q of t) v.push(q.x, q.y, q.z);
    }
    geo = new THREE.BufferGeometry(); geo.setAttribute("position", new THREE.Float32BufferAttribute(v, 3));
  }
  const shell = new THREE.Mesh(bend(geo), plastic(color, 0.18, { side: THREE.DoubleSide }));
  const n = shell.geometry.attributes.normal, q = shell.geometry.attributes.position;
  for (let i = 0; i < q.count; i++) { // smooth, analytic normals
    const x = q.getX(i), y = q.getY(i), e = Math.exp(-(x * x * 26 + (y + 0.08) ** 2 * 7)) * 0.2, v = new THREE.Vector3(1.2 * x + e * 52 * x, 0.32 * y + e * 14 * (y + 0.08), 1).normalize();
    n.setXYZ(i, v.x, v.y, v.z);
  }
  const lamps = new THREE.InstancedMesh(new THREE.SphereGeometry(0.034, 12, 10), new THREE.MeshStandardMaterial({ color: "#ff2a2a", emissive: "#ff1d2d", emissiveIntensity: 3 }), 90), M = new THREE.Matrix4();
  let c = 0;
  for (let y = -0.95; y < 1.1; y += 0.2) for (let x = -0.8; x <= 0.81; x += 0.2) {
    const inside = (x / 0.82) ** 2 + ((y - 0.08) / 1.08) ** 2 < 0.9, eye = Math.abs(Math.abs(x) - 0.4) < 0.3 && Math.abs(y - 0.3) < 0.2, lip = Math.abs(x) < 0.32 && Math.abs(y + 0.62) < 0.15;
    if (inside && !eye && !lip && c < 90) lamps.setMatrixAt(c++, M.makeTranslation(x, y, 0.63 - 0.6 * x * x - 0.16 * y * y + 0.2 * Math.exp(-(x * x * 26 + (y + 0.08) ** 2 * 7))));
  }
  lamps.count = c;
  return set(at(set(shell, lamps), 0, 1.25, -0.3));
}
export function comb(color: string) {
  const m = plastic(color, 0.16), g = new THREE.Group();
  g.add(at(box(0.5, 2.6, 0.2, 0.09, m), -0.32, 1.3, 0));
  for (let i = 0; i < 17; i++) g.add(at(box(0.66, 0.07, 0.13, 0.03, m), 0.18, 0.18 + i * 0.14, 0));
  return g;
}
export function drink(cup: string, tea: string) {
  const shell = turn([[0, 0], [0.56, 0], [0.78, 2], [0.8, 2.03]], glass("#ffffff", 0.28), 0.06), brew = turn([[0, 0.05], [0.53, 0.05], [0.71, 1.66], [0, 1.66]], new THREE.MeshPhysicalMaterial({ color: tea, roughness: 0.15, transparent: true, opacity: 0.62, depthWrite: false }), 0.05), dome = new THREE.Mesh(new THREE.SphereGeometry(0.79, 60, 24, 0, Math.PI * 2, 0, Math.PI / 2), glass("#ffffff", 0.22));
  const g = set(brew, shell, at(dome, 0, 2.03, 0), can(0.83, 1.97, 2.08, plastic("#ffffff", 0.2), 0.03)), straw = at(new THREE.Mesh(new THREE.CylinderGeometry(0.105, 0.105, 3.2, 36), plastic(cup, 0.2)), 0.16, 2.05, 0);
  straw.rotation.z = -0.14;
  const pearls = plastic("#1b0d08", 0.14);
  for (let i = 0; i < 46; i++) { const a = i * 2.4, r = 0.4; g.add(at(new THREE.Mesh(new THREE.SphereGeometry(0.115, 24, 18), pearls), Math.cos(a) * (r + Math.floor(i / 12) * 0.015), 0.16 + Math.floor(i / 12) * 0.19, Math.sin(a) * (r + Math.floor(i / 12) * 0.015))); }
  g.add(straw);
  return g;
}
export function kettlebell(color: string) {
  const m = plastic(color, 0.3), ball = new THREE.Mesh(new THREE.SphereGeometry(0.95, 80, 60), m);
  ball.scale.y = 0.93;
  const c = new THREE.CatmullRomCurve3([[-0.5, 0.62], [-0.72, 1.15], [-0.6, 1.62], [0, 1.78], [0.6, 1.62], [0.72, 1.15], [0.5, 0.62]].map(([x, y]) => new THREE.Vector3(x, y, 0)));
  return set(at(ball, 0, 0.86, 0), at(new THREE.Mesh(new THREE.TubeGeometry(c, 90, 0.17, 28), m), 0, 0.82, 0), at(new THREE.Mesh(new THREE.CylinderGeometry(0.58, 0.58, 0.08, 60), m), 0, 0.04, 0));
}
export function headphones(color: string, pad: string) {
  const band = new THREE.Mesh(new THREE.TorusGeometry(1.08, 0.13, 30, 110, Math.PI), plastic(color, 0.2)), cushion = new THREE.Mesh(new THREE.TorusGeometry(1.0, 0.1, 20, 90, Math.PI * 0.62), plastic(pad, 0.7, { clearcoat: 0 }));
  cushion.rotation.z = Math.PI * 0.19;
  const g = set(at(band, 0, 1.35, 0), at(cushion, 0, 1.36, 0));
  for (const k of [-1, 1]) {
    const arm = at(box(0.17, 0.62, 0.3, 0.07, metal("#f2f2f5")), k * 1.1, 1.12, 0), cup = at(box(0.42, 1.3, 1.02, 0.2, plastic(color, 0.16)), k * 1.12, 0.66, 0), ear = at(box(0.34, 1.2, 0.94, 0.17, plastic(pad, 0.75, { clearcoat: 0 })), k * 0.86, 0.66, 0);
    g.add(arm, cup, ear);
  }
  return g;
}
export function gamepad(color: string) {
  const s = new THREE.Shape();
  s.moveTo(-0.9, 0.62); s.bezierCurveTo(-1.5, 0.7, -1.72, -0.3, -1.62, -0.88); s.bezierCurveTo(-1.5, -1.3, -1.06, -1.1, -0.72, -0.48); s.lineTo(0.72, -0.48); s.bezierCurveTo(1.06, -1.1, 1.5, -1.3, 1.62, -0.88); s.bezierCurveTo(1.72, -0.3, 1.5, 0.7, 0.9, 0.62); s.closePath();
  const geo = new THREE.ExtrudeGeometry(s, { depth: 0.22, bevelEnabled: true, bevelThickness: 0.2, bevelSize: 0.18, bevelSegments: 12, curveSegments: 40 });
  geo.translate(0, 0, -0.11);
  const g = new THREE.Group(), z = 0.3, knob = (x: number, y: number) => { const r = at(new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.2, 0.2, 48), plastic("#17171a", 0.5)), x, y, z + 0.08); r.rotation.x = Math.PI / 2; return r; };
  g.add(new THREE.Mesh(geo, plastic(color, 0.24)), knob(-0.48, -0.2), knob(0.48, -0.2), at(box(0.46, 0.15, 0.12, 0.04, plastic("#17171a", 0.4)), -0.98, 0.22, z), at(box(0.15, 0.46, 0.12, 0.04, plastic("#17171a", 0.4)), -0.98, 0.22, z));
  [[0, 0.2, "#ff3d6e"], [0.2, 0, "#2f6bff"], [-0.2, 0, "#ffffff"], [0, -0.2, "#17c37b"]].forEach(([x, y, c]) => { const b = at(new THREE.Mesh(new THREE.SphereGeometry(0.1, 28, 20), plastic(c as string, 0.1)), 0.98 + (x as number), 0.22 + (y as number), z); b.scale.z = 0.7; g.add(b); });
  g.position.y = 1.25; g.rotation.x = -0.18;
  return set(g);
}
export function lamp(color: string) {
  const shade = plastic(color, 0.16, { side: THREE.DoubleSide, emissive: new THREE.Color(color), emissiveIntensity: 0.16 });
  const glow = at(new THREE.Mesh(new THREE.SphereGeometry(0.3, 32, 24), new THREE.MeshBasicMaterial({ color: "#fff3cf" })), 0, 1.42, 0);
  return set(turn([[0, 0], [0.62, 0], [0.56, 0.18], [0.24, 0.5], [0.22, 1.2], [0.34, 1.5], [0, 1.5]], shade, 0.14), at(new THREE.Mesh(new THREE.SphereGeometry(1.15, 80, 40, 0, Math.PI * 2, 0, Math.PI * 0.5), shade), 0, 1.42, 0), glow);
}
export function phone(color: string, screen: string) {
  const g = set(box(1.34, 2.7, 0.17, 0.08, metal("#f1f1f4", 0.22)), at(box(1.24, 2.6, 0.02, 0.008, new THREE.MeshPhysicalMaterial({ color: screen, emissive: new THREE.Color(screen), emissiveIntensity: 0.55, roughness: 0.25 })), 0, 0, 0.085), at(box(0.36, 0.1, 0.02, 0.008, plastic("#0c0c0d")), 0, 1.12, 0.098));
  const bubble = (w: number, x: number, y: number, c: string, z: number) => at(box(w, 0.42, 0.2, 0.09, plastic(c, 0.14)), x, y, z);
  g.add(bubble(0.95, 0.42, 0.5, color, 0.42), bubble(1.15, -0.36, -0.12, "#ffffff", 0.34), bubble(0.7, 0.5, -0.72, color, 0.5));
  g.position.y = 1.4;
  return set(g);
}

