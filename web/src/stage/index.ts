import * as THREE from "three";
import * as B from "./beauty";
import * as G from "./goods";

/** One modelled object per purchase category (by category id) and for the beauty subjects (by trend id). */
export const GOODS: Record<string, () => THREE.Object3D> = {
  /* beauty */
  skincare: () => B.dropper("#ffffff", "#ffe9a8", "#101014", "GLOW"),
  makeup: () => B.lipstick("#d4102f"),
  fragrance: () => B.perfume("#ffb21a", "#101014"),
  haircare: () => B.spray("#2b3bff", "#ffd21f", "HAIR\nMIST", "#ffffff"),
  "mens-grooming": () => G.razor("#2b3bff"),
  "nail-care": () => B.nails("#e0245e"),
  "oral-care": () => G.toothbrush("#ffffff", "#2b3bff"),
  /* fashion */
  clothing: () => G.tee("#ffffff", "#ff3b30", "NEW\nDROP"),
  secondhand: () => G.hanger("#ff4f9a", "#c8f52a"),
  sneakers: () => G.sneaker("#ff5a1f", "#ffffff", "#c8f52a"),
  shoes: () => G.clog("#c8f52a"),
  activewear: () => G.shorts("#ff4f9a", "#101014"),
  jewelry: () => G.diamond("#ffd76a", "#e9f4ff"),
  bags: () => G.handbag("#ff3b30", "#ffd76a"),
  eyewear: () => G.shades("#ffd21f", "#ff4f9a"),
  /* food */
  "energy-drinks": () => G.tin("#ff3b30", "#ffffff", "ZAP!"),
  "plant-based": () => G.avocado(),
  "coffee-matcha": () => B.drink("#ff3d6e", "#c98f5a"),
  snacks: () => G.chips("#ff5a1f", "#ffffff"),
  sweets: () => G.lolly("#ff3d8b", "#ffffff"),
  "asian-food": () => G.ramen("#ff3b30"),
  alcohol: () => G.cocktail("#ff5a8a"),
  "food-delivery": () => G.burger(),
  "functional-drinks": () => G.bottle("#7b4dff", "#ff7ab8", "#101014", "FOCUS"),
  /* wellness */
  gym: () => B.kettlebell("#2b3bff"),
  sports: () => G.racket("#2b3bff", "#ffffff"),
  supplements: () => G.capsule("#2b3bff", "#ffffff"),
  "mental-wellness": () => G.smiley("#ffd21f"),
  recovery: () => G.massager("#ffffff", "#2b3bff"),
  sleep: () => G.moon("#ffe98a", "#2b3bff"),
  "period-care": () => G.cup("#ff9ccb"),
  /* tech */
  smartphones: () => B.phone("#c8f52a", "#ff4f9a"),
  audio: () => B.headphones("#c8f52a", "#101014"),
  "gaming-hardware": () => G.handheld("#ff3b30", "#2ee6ff", "#5bb8ff"),
  wearables: () => G.watch("#ff5a1f", "#ffffff"),
  "creator-gear": () => G.camera("#ffd21f", "#ff4f9a"),
  "smart-home": () => G.bulb("#ffe14a"),
  "ai-tools": () => G.robot("#ffffff"),
  /* play */
  music: () => G.vinyl("#ffffff", "#ff3d6e"),
  "video-streaming": () => G.tv("#ff3b30"),
  "video-games": () => G.arcade("#2b3bff", "#ff4f9a"),
  "live-events": () => G.disco(),
  books: () => G.books(),
  collectibles: () => G.bear("#8b5cff", "#f3e6ff"),
  hobbies: () => G.yarn("#ff4f9a"),
  travel: () => G.suitcase("#12b5a5", "#ff3b30"),
  /* home */
  "home-decor": () => B.lamp("#ff6a1a"),
  plants: () => G.cactus("#1fae4b", "#ff6a1a"),
  candles: () => G.candle("#ffb3d1", "FIG"),
  kitchen: () => G.airfryer("#ffffff"),
  furniture: () => G.armchair("#2b3bff"),
  "pet-care": () => G.bowl("#ff3b30"),
  /* mobility */
  "electric-cars": () => G.car("#ffffff", undefined, true),
  "used-cars": () => G.carkey("#ffd21f"),
  "ride-hailing": () => G.car("#ffd21f", "TAXI"),
  micromobility: () => G.scooter("#ffffff"),
  /* apps and money */
  "shopping-apps": () => G.tote("#ff3b30", "#ffffff"),
  "social-apps": () => G.bubbles("#ff3d6e"),
  bnpl: () => G.cards("#ffd21f", "#ff3b30", "#c8f52a"),
  investing: () => G.coins("#ffc93a"),
  "online-learning": () => G.cap("#101014", "#ffd21f"),
  /* beauty subjects */
  pdrn: () => B.jar("#ff8f7a", "m#f2f2f5", "PDRN", "#5b0f1c"),
  "hair-oiling": () => B.dropper("#c4661a", "#d98a1e", "#141414", "HAIR\nOIL"),
  "body-mist": () => B.spray("#ffe14a", "#ffffff", "BODY\nMIST", "#e0245e"),
  minoxidil: () => B.dropper("#8fb7ff", "#dfeaff", "#1a3bd8", "MINOX\nIDIL"),
  "hypochlorous-acid": () => B.spray("#f6fbff", "#2f6bff", "HOCl", "#1a3bd8"),
  looksmaxxing: () => B.comb("#111214"),
  bakuchiol: () => B.dropper("#3f8f4c", "#7cc04f", "#f3efe4", "BAKU\nCHIOL"),
  "lip-oil": () => B.gloss("#ff3d6e"),
  niacinamide: () => B.dropper("#ffffff", "#e8f0ff", "#f5f5f7", "NIACI\nNAMIDE"),
  oud: () => B.perfume("#d97a10", "#1a0d06"),
  "azelaic-acid": () => B.tube("#ffffff", "#8a5bff", "AZELAIC", "#5a2bd8"),
  "snail-mucin": () => B.jar("#fff1c9", "#e0245e", "SNAIL", "#e0245e"),
  "k-beauty": () => B.compact("#ffffff"),
  "press-on-nails": () => B.nails("#e0245e"),
  "red-light-therapy": () => B.mask("#ffffff"),
  retinol: () => B.tube("#f3c21a", "#111214", "RETINOL", "#111214"),
  "tallow-skincare": () => B.jar("#f7f2df", "m#d9b15f", "TALLOW", "#3b2a10"),
  "gua-sha": () => B.stone("#37b98a"),
  sunscreen: () => B.tube("#ff8a1f", "#ffffff", "SPF 50", "#ffffff"),
};

/** Centred on its own box, with its longest side equal to 1. */
export function fit(inner: THREE.Object3D) {
  inner.updateMatrixWorld(true);
  const b = new THREE.Box3().setFromObject(inner, true), s = b.getSize(new THREE.Vector3()), c = b.getCenter(new THREE.Vector3()), k = 1 / Math.max(s.x, s.y, s.z);
  inner.scale.multiplyScalar(k); inner.position.copy(c.multiplyScalar(-k));
  const root = new THREE.Group();
  root.add(inner);
  return root;
}
export const make = (id: string) => fit(GOODS[id]());

/** The angle that shows each object best. */
const POSE: Record<string, [number, number, number]> = {
  "gua-sha": [0, -0.45, 0.2], looksmaxxing: [0, 0.35, 0.5], "nail-care": [0.1, 0.2, -0.1], "press-on-nails": [0.1, 0.2, -0.1], "red-light-therapy": [0, -0.55, 0], "k-beauty": [0.3, 0.45, 0],
  makeup: [0.1, -0.4, 0.22], "mens-grooming": [0.05, -0.5, 0.3], "oral-care": [0, -0.6, 0.1], clothing: [0.02, -0.35, 0.06], sneakers: [0.22, -0.42, 0.06], shoes: [0.36, -0.42, 0.08], jewelry: [0.12, -0.5, 0.2], eyewear: [0.2, -0.5, 0.08],
  "asian-food": [0.42, 0.3, 0], "food-delivery": [0.16, 0.3, 0.04], "gaming-hardware": [0.05, -0.4, 0.14], audio: [0, -0.6, 0.06], smartphones: [0, -0.5, 0.1], wearables: [0.1, -0.5, 0.12], "creator-gear": [0.1, -0.42, 0.06], "ai-tools": [0.1, -0.4, 0.06],
  music: [0.04, -0.42, 0.06], "video-streaming": [0.08, -0.4, 0.03], "video-games": [0.1, -0.5, 0], books: [0.3, -0.42, 0], collectibles: [0.08, -0.35, 0.04], travel: [0.08, -0.5, 0.06], kitchen: [0.2, -0.42, 0], furniture: [0.28, -0.5, 0], "pet-care": [0.34, -0.2, 0],
  "electric-cars": [0.28, -0.62, 0], "ride-hailing": [0.28, -0.62, 0], "used-cars": [0, -0.4, 0.06], micromobility: [0.16, -0.55, 0], "shopping-apps": [0.14, -0.45, 0.04], bnpl: [0.1, -0.5, 0.1], investing: [0.24, -0.35, 0], "online-learning": [0.3, -0.4, 0], candles: [0.16, 0, 0], secondhand: [0, -0.35, 0.06], sleep: [0, -0.35, 0.1],
};
export const pose = (id: string): [number, number, number] => POSE[id] ?? [0.08, -0.34, 0.08];
