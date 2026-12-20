import * as THREE from "three";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";

/** Every object is modelled here, in centimetres-like units, standing on y = 0. No brand, no borrowed photo. */
export type P = [number, number];
export const V = (p: P[]) => p.map(([x, y]) => new THREE.Vector2(x, y));

export const plastic = (color: string, roughness = 0.28, o: THREE.MeshPhysicalMaterialParameters = {}) =>
  new THREE.MeshPhysicalMaterial({ color, roughness, clearcoat: 0.7, clearcoatRoughness: 0.12, ...o });
export const metal = (color: string, roughness = 0.16) => new THREE.MeshPhysicalMaterial({ color, metalness: 1, roughness });
/** Tinted glass without a transmission pass: cheap enough for a dozen objects at 60 fps. */
export const glass = (color: string, opacity = 0.42) =>
  new THREE.MeshPhysicalMaterial({ color, roughness: 0.04, metalness: 0, transparent: true, opacity, clearcoat: 1, clearcoatRoughness: 0.02, specularIntensity: 1, envMapIntensity: 1.5, side: THREE.DoubleSide, depthWrite: false });
export const liquid = (color: string) => new THREE.MeshPhysicalMaterial({ color, roughness: 0.12, clearcoat: 1, transparent: true, opacity: 0.9 });

/** Round the corners of a profile so every edge catches light. */
export function soft(points: P[], r = 0.06, steps = 5): P[] {
  const out: P[] = [points[0]];
  for (let i = 1; i < points.length - 1; i++) {
    const [a, b, c] = [points[i - 1], points[i], points[i + 1]];
    const la = Math.hypot(a[0] - b[0], a[1] - b[1]), lc = Math.hypot(c[0] - b[0], c[1] - b[1]), k = Math.min(r, la / 2, lc / 2);
    const p: P = [b[0] + ((a[0] - b[0]) / la) * k, b[1] + ((a[1] - b[1]) / la) * k], q: P = [b[0] + ((c[0] - b[0]) / lc) * k, b[1] + ((c[1] - b[1]) / lc) * k];
    for (let s = 0; s <= steps; s++) { const t = s / steps, u = 1 - t; out.push([u * u * p[0] + 2 * u * t * b[0] + t * t * q[0], u * u * p[1] + 2 * u * t * b[1] + t * t * q[1]]); }
  }
  out.push(points.at(-1)!);
  return out;
}
export const turn = (points: P[], mat: THREE.Material, r = 0.06) => new THREE.Mesh(new THREE.LatheGeometry(V(soft(points, r)), 72), mat);
export const can = (r: number, y0: number, y1: number, mat: THREE.Material, e = 0.05, top = r) => turn([[0, y0], [r, y0], [top, y1], [0, y1]], mat, e);
export const at = <T extends THREE.Object3D>(o: T, x = 0, y = 0, z = 0) => { o.position.set(x, y, z); return o; };
export const box = (w: number, h: number, d: number, r: number, mat: THREE.Material) => new THREE.Mesh(new RoundedBoxGeometry(w, h, d, 6, r), mat);
export const set = (...o: THREE.Object3D[]) => { const g = new THREE.Group(); g.add(...o); return g; };

/** A printed label wrapped on the front of a bottle. */
export function label(r: number, y0: number, y1: number, text: string, ink = "#111", paper: string | null = null, arc = 1.9) {
  const cv = document.createElement("canvas"), W = 1024, H = Math.round((W * (y1 - y0)) / (arc * r));
  cv.width = W; cv.height = H;
  const g = cv.getContext("2d")!;
  if (paper) { g.fillStyle = paper; g.fillRect(0, 0, W, H); }
  g.fillStyle = ink; g.textAlign = "center"; g.textBaseline = "middle";
  const lines = text.split("\n");
  let px = 100;
  g.font = `900 100px "Anybody Variable", sans-serif`;
  px = Math.min(260, (W * 0.8 * 100) / Math.max(...lines.map((l) => g.measureText(l).width)), (H * 0.84) / lines.length);
  g.font = `900 ${px}px "Anybody Variable", sans-serif`;
  lines.forEach((l, i) => g.fillText(l, W / 2, H / 2 + (i - (lines.length - 1) / 2) * px * 0.94));
  const map = new THREE.CanvasTexture(cv);
  map.colorSpace = THREE.SRGBColorSpace; map.anisotropy = 8;
  const m = new THREE.Mesh(new THREE.CylinderGeometry(r * 1.004, r * 1.004, y1 - y0, 48, 40, true, -arc / 2, arc), new THREE.MeshPhysicalMaterial({ map, transparent: true, roughness: 0.4, alphaTest: paper ? 0 : 0.02, polygonOffset: true, polygonOffsetFactor: -2 }));
  return at(m, 0, (y0 + y1) / 2, 0);
}


/* ── small vocabulary shared by every object ── */
export const ball = (r: number, mat: THREE.Material, sx = 1, sy = 1, sz = 1) => { const m = new THREE.Mesh(new THREE.SphereGeometry(r, 56, 40), mat); m.scale.set(sx, sy, sz); return m; };
export const rod = (r: number, h: number, mat: THREE.Material, r2 = r, seg = 48) => new THREE.Mesh(new THREE.CylinderGeometry(r2, r, h, seg), mat);
export const ring = (R: number, r: number, mat: THREE.Material, arc = Math.PI * 2) => new THREE.Mesh(new THREE.TorusGeometry(R, r, 28, 110, arc), mat);
export const spin = <T extends THREE.Object3D>(o: T, x = 0, y = 0, z = 0) => { o.rotation.set(x, y, z); return o; };
export const wire = (pts: [number, number, number][], r: number, mat: THREE.Material, closed = false, seg = 120) => new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts.map((p) => new THREE.Vector3(...p)), closed), seg, r, 22, closed), mat);
/** An inflated silhouette: an outline pushed out with a wide round bevel. */
export function puff(s: THREE.Shape, depth: number, bevel: number, mat: THREE.Material | THREE.Material[], segments = 14) {
  const g = new THREE.ExtrudeGeometry(s, { depth, bevelEnabled: true, bevelThickness: bevel, bevelSize: bevel, bevelOffset: -bevel * 0.4, bevelSegments: segments, curveSegments: 40 });
  g.translate(0, 0, -depth / 2);
  return new THREE.Mesh(g, mat);
}
/** A closed smooth outline through points. */
export function blob(p: P[], holes: P[][] = []) {
  const line = (q: P[]) => new THREE.CatmullRomCurve3(q.map(([x, y]) => new THREE.Vector3(x, y, 0)), true, "centripetal").getPoints(160).map((v) => new THREE.Vector2(v.x, v.y));
  const s = new THREE.Shape(line(p));
  s.holes = holes.map((h) => new THREE.Path(line(h)));
  return s;
}
/** Same, with straight edges and rounded corners. */
export function poly(p: P[], r = 0.1) {
  const s = new THREE.Shape(), n = p.length;
  for (let i = 0; i < n; i++) {
    const [a, b, c] = [p[(i + n - 1) % n], p[i], p[(i + 1) % n]], la = Math.hypot(a[0] - b[0], a[1] - b[1]), lc = Math.hypot(c[0] - b[0], c[1] - b[1]), k = Math.min(r, la / 2, lc / 2);
    const u: P = [b[0] + ((a[0] - b[0]) / la) * k, b[1] + ((a[1] - b[1]) / la) * k], v: P = [b[0] + ((c[0] - b[0]) / lc) * k, b[1] + ((c[1] - b[1]) / lc) * k];
    if (i) s.lineTo(...u); else s.moveTo(...u);
    s.quadraticCurveTo(...b, ...v);
  }
  s.closePath();
  return s;
}
/** A flat printed face. */
export function print(w: number, h: number, draw: (g: CanvasRenderingContext2D, W: number, H: number) => void, o: THREE.MeshPhysicalMaterialParameters = {}) {
  const c = document.createElement("canvas"); c.width = 768; c.height = Math.round((768 * h) / w);
  draw(c.getContext("2d")!, c.width, c.height);
  const map = new THREE.CanvasTexture(c); map.colorSpace = THREE.SRGBColorSpace; map.anisotropy = 8;
  return new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshPhysicalMaterial({ map, roughness: 0.35, transparent: true, ...o }));
}
export const type = (g: CanvasRenderingContext2D, t: string, x: number, y: number, px: number, fill: string) => { g.fillStyle = fill; g.textAlign = "center"; g.textBaseline = "middle"; g.font = `900 ${px}px "Anybody Variable", sans-serif`; g.fillText(t, x, y); };
