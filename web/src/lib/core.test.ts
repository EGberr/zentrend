import { describe, expect, it } from "vitest";
import { pc, signed, STAGES, stageHelp, stageName, whyText } from "./core";

describe("formatting", () => {
  it("shows missing figures as missing, never as zero", () => {
    expect(pc(null, "fr")).toBe("n/a");
    expect(signed(null, "en")).toBe("n/a");
  });
  it("follows the locale", () => {
    expect(pc(21.22, "fr")).toBe("21,2\u202f%");
    expect(pc(21.22, "en")).toBe("21.2%");
    expect(signed(48, "en")).toContain("+48");
  });
});

describe("vocabulary", () => {
  it("names and explains every stage in both languages", () => {
    for (const s of STAGES) for (const l of ["fr", "en"] as const) expect(stageName(s, l) && stageHelp(s, l)).toBeTruthy();
  });
  it("explains every reason the backend can send", async () => {
    const fs = await import("node:fs");
    const py = fs.readFileSync(new URL("../../../backend/app/intelligence/stages.py", import.meta.url), "utf8");
    const body = py.slice(py.indexOf("def lifecycle"), py.indexOf("def market"));
    const codes = [...body.matchAll(/"([a-z0-9]+(?:_[a-z0-9]+)+|stable)"/g)].map((m) => m[1]).filter((c) => !/_adj$|^g\d|since_peak|half_width|from_zero/.test(c));
    expect(codes.length).toBeGreaterThan(8);
    for (const c of codes) expect(whyText([c], "fr"), c).not.toBe("");
  });
});
