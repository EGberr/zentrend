import * as THREE from "three";
import { GOODS, make, pose } from ".";
import { softboxes } from "./studio";

export interface Scene { ids: string[]; index: number; solo: boolean; tint: string }
interface Actor { id: string; root: THREE.Group; shade: THREE.Mesh; x: number; y: number; z: number; s: number; vy: number; turn: number; ready: boolean; fresh: boolean }
export interface Spot { id: string; x: number; y: number; w: number; d: number }

const damp = (a: number, b: number, k: number, dt: number) => a + (b - a) * (1 - Math.exp(-k * dt));

/**
 * The stage: one WebGL canvas shared by the home shelf and every category or trend page.
 * In shelf mode the objects stand on an endless row, each one raised by its own growth. In solo mode one object
 * takes the room and turns under the pointer. Going from one to the other never cuts: the same object travels.
 */
export class Engine {
  private gl: THREE.WebGLRenderer;
  private scene = new THREE.Scene();
  private cam = new THREE.PerspectiveCamera(24, 1, 0.1, 60);
  private actors = new Map<string, Actor>();
  private envs = new Map<string, THREE.Texture>();
  private data: Scene = { ids: [], index: 0, solo: false, tint: "#ffffff" };
  private lift: Record<string, number> = {};
  private pos = 0; private vel = 0; private goal = 0;
  private spin = 0; private spinV = 0; private tilt = 0; private tiltGoal = 0;
  private mouse = { x: 0, y: 0 }; private look = { x: 0, y: 0 };
  private drag: { x: number; y: number; t: number; moved: number; v: number } | null = null;
  private raf = 0; private last = 0; private on = true; private seen = true; private born = performance.now();
  private w = 1; private h = 1;
  private off: (() => void)[] = [];
  private shadeTex: THREE.Texture;
  readonly still: boolean;
  onIndex: (i: number) => void = () => {};
  onOpen: (id: string) => void = () => {};
  onTouch: () => void = () => {};
  onFrame: (spots: Spot[]) => void = () => {};

  constructor(private canvas: HTMLCanvasElement) {
    this.still = matchMedia("(prefers-reduced-motion: reduce)").matches;
    this.gl = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: "high-performance" });
    this.gl.toneMapping = THREE.NeutralToneMapping;
    this.gl.toneMappingExposure = 0.95;
    this.scene.environmentIntensity = 0.82;
    const key = new THREE.DirectionalLight("#fff", 1.5);
    key.position.set(-2, 3, 3);
    this.scene.add(key);
    const c = document.createElement("canvas"); c.width = c.height = 128;
    const g = c.getContext("2d")!, r = g.createRadialGradient(64, 64, 4, 64, 64, 64);
    r.addColorStop(0, "rgba(0,0,0,.5)"); r.addColorStop(0.5, "rgba(0,0,0,.18)"); r.addColorStop(1, "rgba(0,0,0,0)");
    g.fillStyle = r; g.fillRect(0, 0, 128, 128);
    this.shadeTex = new THREE.CanvasTexture(c);
    const ro = new ResizeObserver(() => this.resize());
    ro.observe(canvas);
    const io = new IntersectionObserver(([e]) => { this.on = e.isIntersecting; this.wake(); });
    io.observe(canvas);
    const vis = () => { this.seen = !document.hidden; this.wake(); };
    document.addEventListener("visibilitychange", vis);
    const move = (e: PointerEvent) => { this.mouse.x = (e.clientX / innerWidth) * 2 - 1; this.mouse.y = (e.clientY / innerHeight) * 2 - 1; };
    addEventListener("pointermove", move, { passive: true });
    this.off.push(() => ro.disconnect(), () => io.disconnect(), () => document.removeEventListener("visibilitychange", vis), () => removeEventListener("pointermove", move));
    this.resize();
    this.wake();
  }
  private resize() {
    const { clientWidth: w, clientHeight: h } = this.canvas;
    if (!w || !h) return;
    this.w = w; this.h = h;
    this.gl.setPixelRatio(Math.min(devicePixelRatio, 2));
    this.gl.setSize(w, h, false);
    this.cam.aspect = w / h;
    this.cam.position.set(0, 0, 8);
    this.cam.updateProjectionMatrix();
    this.wake();
  }
  private wake() { if (!this.raf && this.on && this.seen) { this.last = performance.now(); this.raf = requestAnimationFrame(this.tick); } }

  /** World height visible at z = 0. */
  private get tall() { return 2 * 8 * Math.tan((24 * Math.PI) / 360); }
  private get wide() { return this.tall * this.cam.aspect; }

  set(s: Scene, lift: Record<string, number> = this.lift) {
    const was = this.data;
    this.data = s;
    this.lift = lift;
    if (s.solo !== was.solo || s.ids !== was.ids) { this.spin = this.still || !s.solo ? 0 : -4.4; this.spinV = this.still || !s.solo ? 0 : 3; this.tiltGoal = 0; }
    const n = s.ids.length;
    if (n) {
      // Shortest way round the endless row.
      const cur = Math.round(this.goal), d = ((((s.index - cur) % n) + n * 1.5) % n) - n / 2;
      if (s.ids !== was.ids && !was.ids.length) this.pos = this.goal = s.index;
      else if (!this.drag) this.goal = cur + Math.round(d);
      if (s.ids !== was.ids) this.pos = this.goal;
    }
    if (!this.envs.has(s.tint)) this.envs.set(s.tint, softboxes(this.gl, s.tint));
    this.scene.environment = this.envs.get(s.tint)!;
    this.wake();
  }
  private actor(id: string): Actor | null {
    let a = this.actors.get(id);
    if (a || !GOODS[id]) return a ?? null;
    const root = new THREE.Group(), body = make(id);
    body.rotation.set(...pose(id));
    root.add(body);
    const shade = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ map: this.shadeTex, transparent: true, depthWrite: false, toneMapped: false }));
    shade.rotation.x = -Math.PI / 2 + 0.16;
    shade.renderOrder = -1;
    this.scene.add(root, shade);
    a = { id, root, shade, x: 0, y: 4, z: 0, s: 0.4, vy: 0, turn: 0, ready: false, fresh: true };
    this.actors.set(id, a);
    // Shaders and labels are prepared off the frame, so a new object never freezes the ones already moving.
    root.visible = shade.visible = false;
    root.traverse((o) => { const m = (o as THREE.Mesh).material as THREE.MeshPhysicalMaterial | undefined; if (m?.map) this.gl.initTexture(m.map); });
    const made = a;
    this.gl.compileAsync(root, this.cam, this.scene).then(() => { made.ready = true; }, () => { made.ready = true; });
    return a;
  }
  private drop(a: Actor) {
    this.scene.remove(a.root, a.shade);
    a.root.traverse((o) => {
      const m = o as THREE.Mesh;
      m.geometry?.dispose();
      for (const t of [m.material].flat()) if (t) { (t as THREE.MeshPhysicalMaterial).map?.dispose(); t.dispose(); }
    });
    (a.shade.material as THREE.Material).dispose();
    this.actors.delete(a.id);
  }
  private tick = (now: number) => {
    this.raf = 0;
    if (!this.on || !this.seen) return;
    const dt = Math.min(0.05, (now - this.last) / 1000), t = now / 1000, { ids, solo } = this.data, n = ids.length;
    this.last = now;
    const small = this.w < 760;
    if (!this.drag) this.pos = this.still ? this.goal : damp(this.pos, this.goal, 7.5, dt);
    this.vel = damp(this.vel, 0, 5, dt);
    this.spin += this.spinV * dt; this.spinV = damp(this.spinV, 0, 2.1, dt);
    // Once the push is spent the object comes back to face the reader, label first.
    if (!this.drag && Math.abs(this.spinV) < 1.6) this.spin = damp(this.spin, Math.round(this.spin / (Math.PI * 2)) * Math.PI * 2, 2.2, dt);
    this.tilt = damp(this.tilt, this.tiltGoal, 6, dt);
    this.look.x = damp(this.look.x, this.still ? 0 : this.mouse.x, 4, dt); this.look.y = damp(this.look.y, this.still ? 0 : this.mouse.y, 4, dt);

    const reach = solo ? 0 : small ? 2 : 4, H = this.tall, W = this.wide, live = new Set<string>(), spots: Spot[] = [], c = Math.round(this.pos);
    let built = 0;
    // Nearest first: the object in front is ready before its neighbours.
    const order: number[] = [0]; for (let k = 1; k <= reach; k++) order.push(k, -k);
    if (n) for (const k of order) {
      const i = c + k, id = ids[((i % n) + n) % n];
      if (live.has(id)) continue;
      if (!this.actors.has(id)) { if (built) continue; built++; }
      const a = this.actor(id);
      if (!a) continue;
      live.add(id);
      if (!a.ready) continue;
      const d = i - this.pos, m = Math.abs(d), side = Math.sign(d), near = Math.max(0, 1 - m);
      const big = Math.min(H * (small ? 0.4 : solo ? 0.68 : 0.66), W * (small ? 0.78 : solo ? 0.34 : 0.4)), lil = big * (small ? 0.34 : 0.36);
      const gap = small ? W * 0.36 : W * 0.15;
      const tx = solo ? (small ? 0 : W * 0.26) : side * (near < 1 ? (small ? W * 0.3 : W * 0.235) * Math.min(1, m) + Math.max(0, m - 1) * gap : 0) ;
      const up = (this.lift[id] ?? 0) * H * 0.13;
      const ty = solo ? (small ? -H * 0.045 : H * 0.035) : THREE.MathUtils.lerp(-H * (small ? 0.13 : 0.08) + up, H * (small ? -0.045 : 0.035), near * near * (3 - 2 * near));
      const ts = lil + (big - lil) * near * near * (3 - 2 * near), tz = near * 0.9 - m * 0.15;
      if (a.fresh) { a.fresh = false; a.x = tx; a.z = tz; a.s = ts * 0.7; a.y = this.still || now - this.born > 2600 ? ty - 0.5 : H * (0.9 + 0.22 * Math.abs(k)); }
      const K = this.drag || this.still ? 40 : 9;
      a.x = damp(a.x, tx, K, dt); a.z = damp(a.z, tz, K, dt); a.s = damp(a.s, ts, this.still ? 40 : 8, dt);
      // A vertical spring gives the landing its bounce.
      if (this.still) a.y = ty; else { a.vy += ((ty - a.y) * 130 - a.vy * 15) * dt; a.y += a.vy * dt; }
      const bob = this.still ? 0 : Math.sin(t * 1.3 + i) * 0.018 * H * (0.25 + near * 0.75);
      const idle = this.still ? 0 : Math.sin(t * 0.55 + i * 1.7) * 0.26;
      a.turn = damp(a.turn, near > 0.5 ? this.spin + (this.drag && !solo ? 0 : this.look.x * 0.45) : this.pos * 0.5 - d * 0.3, 7, dt);
      a.root.position.set(a.x, a.y + bob, a.z);
      a.root.rotation.set(near * (this.look.y * 0.2 + this.tilt) , a.turn + idle, -d * 0.04);
      a.root.scale.setScalar(Math.max(a.s, 0.001));
      const floor = solo ? -H * (small ? 0.27 : 0.36) : THREE.MathUtils.lerp(-H * (small ? 0.13 : 0.08) + up - lil * 0.62, -H * (small ? 0.27 : 0.34), near);
      a.shade.position.set(a.x, floor, a.z - 0.1);
      const lifted = THREE.MathUtils.clamp((a.y + bob - floor) / (a.s || 1), 0.4, 2);
      a.shade.scale.set(a.s * 0.95, a.s * 0.5, 1);
      (a.shade.material as THREE.MeshBasicMaterial).opacity = THREE.MathUtils.clamp(1.15 - lifted * 0.5, 0, 0.8);
      a.root.visible = a.shade.visible = Math.abs(a.x) < W * 0.5 + a.s;
      const v = new THREE.Vector3(a.x, floor, a.z).project(this.cam);
      spots.push({ id, x: ((v.x + 1) / 2) * this.w, y: ((1 - v.y) / 2) * this.h, w: (a.s / H) * this.h, d });
    }
    // Everyone else leaves through the top, then is freed.
    for (const a of [...this.actors.values()]) if (!live.has(a.id) && a.ready) {
      a.vy += 26 * dt; a.y += a.vy * dt; a.s = damp(a.s, 0.05, 2.4, dt); a.root.rotation.y += dt * 5;
      a.root.position.y = a.y; a.root.scale.setScalar(a.s); a.shade.visible = false;
      if (a.y > H || a.s < 0.08 || this.still || Math.abs(a.x) > W * 0.6) { if (this.actors.size > 18 || solo) this.drop(a); else { a.root.visible = false; a.x = 99; a.vy = 0; } }
    }
    for (const id of live) { const a = this.actors.get(id)!; if (a.x > 90) { a.x = 0; } }
    this.onFrame(spots);
    this.gl.render(this.scene, this.cam);
    this.raf = requestAnimationFrame(this.tick);
  };

  /* ── hands ── */
  down(x: number, y: number) { this.drag = { x, y, t: performance.now(), moved: 0, v: 0 }; this.onTouch(); this.wake(); }
  moveTo(x: number, y: number) {
    const g = this.drag; if (!g) return;
    const dx = x - g.x, dy = y - g.y, now = performance.now(), dt = Math.max(1, now - g.t);
    g.x = x; g.y = y; g.t = now; g.moved += Math.abs(dx) + Math.abs(dy);
    if (this.data.solo) { this.spin += dx * 0.011; g.v = (dx * 0.011) / (dt / 1000); this.tiltGoal = THREE.MathUtils.clamp(this.tiltGoal + dy * 0.006, -0.7, 0.7); }
    else { const u = -dx / (this.w * (this.w < 760 ? 0.4 : 0.19)); this.pos += u; g.v = g.v * 0.6 + (u / (dt / 1000)) * 0.4; const i = Math.round(this.pos); if (i !== Math.round(this.goal)) { this.goal = i; this.tell(); } }
  }
  up(x: number, y: number) {
    const g = this.drag; if (!g) return;
    this.drag = null;
    const { solo, ids } = this.data, n = ids.length;
    if (g.moved < 6) {
      if (solo) { this.spinV = this.still ? 0 : 7; return; }
      const r = this.canvas.getBoundingClientRect(), p = (x - r.left) / r.width - 0.5, hit = this.hit(x - r.left, y - r.top);
      if (hit === 0) this.onOpen(ids[((Math.round(this.pos) % n) + n) % n]);
      else { this.goal = Math.round(this.pos) + (hit ?? Math.sign(p)); this.tell(); }
      return;
    }
    if (solo) { this.spinV = this.still ? 0 : THREE.MathUtils.clamp(g.v, -14, 14); this.tiltGoal = 0; }
    else { this.goal = Math.round(this.pos + THREE.MathUtils.clamp(g.v * 0.22, -4, 4)); this.tell(); }
  }
  private hit(x: number, y: number): number | null {
    const ray = new THREE.Raycaster(); ray.setFromCamera(new THREE.Vector2((x / this.w) * 2 - 1, 1 - (y / this.h) * 2), this.cam);
    const { ids } = this.data, n = ids.length, c = Math.round(this.pos);
    for (let k = 0; k <= 4; k++) for (const s of k ? [k, -k] : [0]) { const a = this.actors.get(ids[(((c + s) % n) + n) % n]); if (a?.root.visible && ray.ray.intersectsSphere(new THREE.Sphere(a.root.position, a.s * 0.5))) return s; }
    return null;
  }
  step(d: number) { this.goal = Math.round(this.goal) + d; this.tell(); this.wake(); }
  private tell() { const n = this.data.ids.length; this.onIndex(((this.goal % n) + n) % n); }
  dispose() { cancelAnimationFrame(this.raf); this.on = false; this.off.forEach((f) => f()); [...this.actors.values()].forEach((a) => this.drop(a)); this.envs.forEach((e) => e.dispose()); this.gl.dispose(); }
}
