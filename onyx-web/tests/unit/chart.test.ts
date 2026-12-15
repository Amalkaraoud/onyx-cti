import { describe, expect, it } from "vitest";
import { bandPath, linePath, linearScale, niceTicks, shortDate, timeTicks } from "@/lib/chart";

describe("chart helpers", () => {
  it("maps a domain linearly, including inverted ranges", () => {
    const s = linearScale([0, 1], [300, 0]);
    expect(s(0)).toBe(300);
    expect(s(1)).toBe(0);
    expect(s(0.5)).toBe(150);
    expect(linearScale([5, 5], [0, 10])(5)).toBe(0); // zero-width domain does not divide by zero
  });
  it("produces nice ticks that cover the domain", () => {
    expect(niceTicks(0, 1, 5)).toEqual([0, 0.2, 0.4, 0.6, 0.8, 1]);
    expect(niceTicks(3, 3)).toEqual([3]);
    expect(niceTicks(Number.NaN, 1)).toEqual([]);
    for (const [a, b] of [[0, 7], [12, 980], [0.01, 0.07], [-5, 5]] as const) {
      const t = niceTicks(a, b, 5);
      expect(t.length).toBeGreaterThan(0);
      expect(t.length).toBeLessThanOrEqual(11);
      expect(t.every((v) => v >= a - 1e-9 && v <= b + 1e-9)).toBe(true);
      expect([...t].sort((x, y) => x - y)).toEqual(t);
    }
  });
  it("aligns time ticks and caps their number", () => {
    const day = 86_400_000;
    const start = Date.UTC(2026, 10, 1);
    for (const span of [0.5, 3, 30, 400]) {
      const t = timeTicks(start, start + span * day, 6);
      expect(t.length).toBeLessThanOrEqual(7);
      expect(t.every((v) => v >= start && v <= start + span * day)).toBe(true);
    }
    expect(timeTicks(5, 5)).toEqual([5]);
  });
  it("builds SVG paths", () => {
    expect(linePath([[0, 0], [10, 5]])).toBe("M0.00,0.00L10.00,5.00");
    expect(bandPath([], [])).toBe("");
    expect(bandPath([[0, 1], [2, 1]], [[0, 3], [2, 3]])).toBe("M0.00,1.00L2.00,1.00L2.00,3.00L0.00,3.00Z");
  });
  it("prints short UTC dates", () => {
    const t = Date.UTC(2026, 11, 15, 7);
    expect(shortDate(t)).toBe("15 Dec");
    expect(shortDate(t, true)).toBe("15 Dec 07h");
  });
});
