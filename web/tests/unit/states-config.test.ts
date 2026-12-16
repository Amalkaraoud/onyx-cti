import { describe, expect, it } from "vitest";
import { asset, BASE_PATH } from "@/lib/config";
import { confidenceLevel, SERIES_COLORS, stateOf, STATES } from "@/lib/states";

describe("states", () => {
  it("gives every state a distinct shape and a text label", () => {
    const shapes = Object.values(STATES).map((s) => s.shape);
    expect(new Set(shapes).size).toBe(shapes.length);
    expect(Object.values(STATES).every((s) => s.label.length > 0)).toBe(true);
  });
  it("falls back to obsolete for unknown states", () => {
    expect(stateOf("valid").label).toBe("Fresh");
    expect(stateOf("whatever").key).toBe("obsolete");
  });
  it("uses the same thresholds as the engine", () => {
    expect(confidenceLevel(0.7)).toBe("high");
    expect(confidenceLevel(0.69)).toBe("moderate");
    expect(confidenceLevel(0.45)).toBe("moderate");
    expect(confidenceLevel(0.44)).toBe("low");
    expect(SERIES_COLORS[0]).toBe("#0072B2");
  });
});

describe("config", () => {
  it("prefixes asset paths with the base path", () => {
    expect(asset("/data/x.json")).toBe(`${BASE_PATH}/data/x.json`);
    expect(asset("data/x.json")).toBe(`${BASE_PATH}/data/x.json`);
  });
});
