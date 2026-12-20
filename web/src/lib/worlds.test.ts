import { existsSync } from "node:fs";
import { describe, expect, it } from "vitest";
import { GOODS } from "../stage";
import { fitLines } from "../ui/Fit";
import { GOOD_IDS } from "./goods";
import { ORDER, WORLDS } from "./worlds";

const light = (hex: string) => {
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255).map((v) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4));
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
};
const contrast = (a: string, b: string) => { const [x, y] = [light(a), light(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); };

describe("worlds", () => {
  it("keeps body text readable on every ground", () => {
    for (const s of ORDER) expect(contrast(WORLDS[s].bg, WORLDS[s].ink), s).toBeGreaterThanOrEqual(4.5);
  });
});

describe("objects", () => {
  it("has a picture and a model for every object the pages can ask for", () => {
    for (const id of GOOD_IDS) {
      expect(GOODS[id], id).toBeTypeOf("function");
      expect(existsSync(new URL(`../../public/goods/${id}.webp`, import.meta.url)), id).toBe(true);
    }
  });
  it("gives every category its own object", async () => {
    const { readFileSync } = await import("node:fs");
    const py = readFileSync(new URL("../../../backend/app/catalog/categories.py", import.meta.url), "utf8");
    const ids = [...py.matchAll(/^([a-z0-9-]+)\|[a-z]+\|/gm)].map((m) => m[1]);
    expect(ids.length).toBeGreaterThanOrEqual(50);
    for (const id of ids) expect(GOOD_IDS.has(id), id).toBe(true);
  });
});

describe("fitted titles", () => {
  const m = (t: string): [number, number, number] => [t.length * 0.4, t.length * 0.6, t.length * 0.9];
  it("keeps every word, in order, inside the box", () => {
    for (const t of ["Soins de la peau", "IA", "Applis d'achat et social shopping"]) {
      const lines = fitLines(t, 1200, 420, m as never);
      expect(lines.map((l) => l.text).join(" ").toLowerCase()).toBe(t.toLowerCase());
      for (const l of lines) expect(l.size).toBeGreaterThan(0);
    }
  });
});
