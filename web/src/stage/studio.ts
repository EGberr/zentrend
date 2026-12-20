import * as THREE from "three";

/** Softboxes around the subject: long clean highlights, like a product shoot. `tint` is the colour of the room. */
export function softboxes(gl: THREE.WebGLRenderer, tint: string) {
  const s = new THREE.Scene(), room = new THREE.Color(tint);
  s.backgroundIntensity = 0.62;
  s.background = room.clone().lerp(new THREE.Color("#ffffff"), 0.72);
  const panel = (w: number, h: number, p: [number, number, number], v: number, c = "#ffffff") => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(c).multiplyScalar(v), side: THREE.DoubleSide }));
    m.position.set(...p); m.lookAt(0, 0, 0); s.add(m);
  };
  panel(3, 9, [-7, 2, 3], 7); panel(1.1, 9, [7, 1, 2.4], 6); panel(8, 4, [0, 8, 1], 4.5); panel(5, 2, [2, 3, 8], 1.6);
  panel(2.2, 8, [4.6, 0, -6], 5); panel(14, 14, [0, -8, 0], 0.55, tint);
  panel(1.4, 7, [-3.4, 0, -7], 0.02); panel(0.8, 8, [5.6, 0, 4.6], 0.02); // black flags give the edges their shape
  const pm = new THREE.PMREMGenerator(gl), t = pm.fromScene(s, 0.012).texture;
  pm.dispose();
  return t;
}
