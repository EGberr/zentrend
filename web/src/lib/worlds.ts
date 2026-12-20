import type { Sector } from "./types";

/** One saturated world per sector: ground, ink on it, and the accent used for marks on it. Contrast checked in worlds.test.ts. */
export const WORLDS: Record<Sector, { bg: string; ink: string; pop: string }> = {
  beauty: { bg: "#ff6fb1", ink: "#0d0d0f", pop: "#ffffff" },
  fashion: { bg: "#2b3bff", ink: "#ffffff", pop: "#c8f52a" },
  food: { bg: "#c8f52a", ink: "#0d0d0f", pop: "#ff3b30" },
  wellness: { bg: "#ff6a1f", ink: "#0d0d0f", pop: "#ffffff" },
  tech: { bg: "#7444ff", ink: "#ffffff", pop: "#c8f52a" },
  play: { bg: "#ffd21f", ink: "#0d0d0f", pop: "#ff3b30" },
  home: { bg: "#1fbf6b", ink: "#0d0d0f", pop: "#ffffff" },
  mobility: { bg: "#ff4a3d", ink: "#0d0d0f", pop: "#ffffff" },
  apps: { bg: "#4cc3ff", ink: "#0d0d0f", pop: "#ffffff" },
};
export const ORDER = Object.keys(WORLDS) as Sector[];
export const world = (s: Sector | undefined) => WORLDS[s ?? "beauty"] ?? WORLDS.beauty;
export const vars = (s: Sector | undefined) => ({ "--bg": world(s).bg, "--ink": world(s).ink, "--pop": world(s).pop }) as React.CSSProperties;
