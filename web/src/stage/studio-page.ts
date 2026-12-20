/** Development page: photographs the modelled objects on a transparent background (scripts/shoot.py turns them into public/goods). */
import "@fontsource-variable/anybody/standard.css";
import * as THREE from "three";
import { GOODS, make, pose } from ".";
import { softboxes } from "./studio";

const gl = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true });
gl.toneMapping = THREE.NeutralToneMapping; gl.toneMappingExposure = 0.95;
document.body.append(gl.domElement);
const envs = new Map<string, THREE.Texture>();
async function shot(id: string, size: number, tint: string) {
  await document.fonts.load('900 60px "Anybody Variable"');
  gl.setSize(size, size, false);
  const s = new THREE.Scene(), cam = new THREE.PerspectiveCamera(22, 1, 0.1, 20);
  cam.position.set(0, 0.3, 3.1); cam.lookAt(0, 0, 0);
  if (!envs.has(tint)) envs.set(tint, softboxes(gl, tint));
  s.environment = envs.get(tint)!;
  const key = new THREE.DirectionalLight("#fff", 1.6); key.position.set(-2, 3, 3); s.add(key);
  const o = make(id); o.rotation.set(...pose(id)); s.add(o);
  s.environmentIntensity = 0.8;
  gl.render(s, cam);
  return gl.domElement.toDataURL("image/png");
}
Object.assign(window, { shot, ids: Object.keys(GOODS) });
