import { describe, expect, it } from "vitest";
import { ageInDays, formatAge, formatBytes, formatDate, formatDateTime, percent, plural, score100 } from "@/lib/format";

describe("format", () => {
  it("formats dates in UTC whatever the local zone", () => {
    expect(formatDate("2026-12-15T23:30:00Z")).toBe("15 Dec 2026");
    expect(formatDate("2026-01-01T00:30:00+01:00")).toBe("31 Dec 2025");
    expect(formatDateTime("2026-12-15T09:05:00Z")).toBe("15 Dec 2026, 09:05 UTC");
  });
  it("says unknown or invalid instead of printing NaN", () => {
    expect(formatDate(null)).toBe("unknown");
    expect(formatDate("not a date")).toBe("invalid date");
    expect(formatDateTime(undefined)).toBe("unknown");
    expect(formatDateTime("nope")).toBe("invalid date");
  });
  it("prints scores and percentages", () => {
    expect(score100(0.7052)).toBe("71");
    expect(percent(0.12345)).toBe("12.3%");
    expect(percent(0.5, 0)).toBe("50%");
    expect(percent(null)).toBe("n/a");
    expect(percent(Number.NaN)).toBe("n/a");
  });
  it("computes and prints ages", () => {
    expect(ageInDays("2026-12-14T12:00:00Z", "2026-12-15T12:00:00Z")).toBe(1);
    expect(ageInDays("2026-12-16T00:00:00Z", "2026-12-15T00:00:00Z")).toBe(0);
    expect(ageInDays(null, "2026-12-15T00:00:00Z")).toBeNull();
    expect(ageInDays("bad", "2026-12-15T00:00:00Z")).toBeNull();
    expect(formatAge(null)).toBe("unknown");
    expect(formatAge(0.25)).toBe("6 h");
    expect(formatAge(10)).toBe("10 d");
    expect(formatAge(365)).toBe("12 mo");
    expect(formatAge(1000)).toBe("2.7 y");
  });
  it("prints sizes and plurals", () => {
    expect(formatBytes(512)).toBe("512 B");
    expect(formatBytes(2048)).toBe("2.0 KB");
    expect(formatBytes(3 * 1024 ** 2)).toBe("3.0 MB");
    expect(plural(1, "source")).toBe("1 source");
    expect(plural(1826, "entry", "entries")).toBe("1,826 entries");
  });
});
