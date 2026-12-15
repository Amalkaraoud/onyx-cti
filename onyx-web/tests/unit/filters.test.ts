import { describe, expect, it } from "vitest";
import { filterCves, filterIndicators, monthlyCounts, normaliseQuery, sortCves, topCounts } from "@/lib/filters";
import type { IndicatorRecord, Vulnerability } from "@/lib/schemas";

const vuln = (cve: string, date: string, epss: number | null, extra: Partial<Vulnerability> = {}): Vulnerability => ({
  cve, vendor: "Acme", product: "Gateway", name: "Acme Gateway flaw", date_added: date, due_date: null, description: "",
  required_action: "", ransomware_use: false, cwes: [], epss, epss_percentile: null, epss_date: null, ...extra,
});

const ind = (value: string, state: string, malware: string[]): IndicatorRecord => ({
  type: "ipv4", value, ports: [443], malware, status: "online", country: null, as_number: null, as_name: "EXAMPLE-AS",
  first_seen: "2026-12-01T00:00:00Z", last_online: null, observations: [],
  score: { state } as IndicatorRecord["score"],
});

describe("filters", () => {
  it("normalises queries and bounds their length", () => {
    expect(normaliseQuery("  Ivanti ")).toBe("ivanti");
    expect(normaliseQuery("x".repeat(500))).toHaveLength(100);
  });
  it("filters vulnerabilities by text, ransomware and EPSS", () => {
    const rows = [vuln("CVE-2026-0001", "2026-12-01", 0.9, { ransomware_use: true }), vuln("CVE-2025-1234", "2025-01-01", null, { vendor: "Other" })];
    expect(filterCves(rows, { query: "other", ransomwareOnly: false, minEpss: 0 }).map((v) => v.cve)).toEqual(["CVE-2025-1234"]);
    expect(filterCves(rows, { query: "", ransomwareOnly: true, minEpss: 0 })).toHaveLength(1);
    expect(filterCves(rows, { query: "", ransomwareOnly: false, minEpss: 0.5 }).map((v) => v.cve)).toEqual(["CVE-2026-0001"]);
  });
  it("sorts vulnerabilities, with missing EPSS last in descending order", () => {
    const rows = [vuln("CVE-2026-2", "2026-02-01", null), vuln("CVE-2026-10", "2026-03-01", 0.2), vuln("CVE-2026-1", "2026-01-01", 0.5)];
    expect(sortCves(rows, "epss", "desc").map((v) => v.cve)).toEqual(["CVE-2026-1", "CVE-2026-10", "CVE-2026-2"]);
    expect(sortCves(rows, "cve", "asc").map((v) => v.cve)).toEqual(["CVE-2026-1", "CVE-2026-2", "CVE-2026-10"]);
    expect(sortCves(rows, "date_added", "desc")[0]?.cve).toBe("CVE-2026-10");
    expect(rows[0]?.cve).toBe("CVE-2026-2"); // input not mutated
  });
  it("filters indicators by value, malware, AS name and state", () => {
    const rows = [ind("192.0.2.1", "valid", ["QakBot"]), ind("192.0.2.2", "stale", ["Emotet"])];
    expect(filterIndicators(rows, { query: "qak", state: "", malware: "" })).toHaveLength(1);
    expect(filterIndicators(rows, { query: "example-as", state: "", malware: "" })).toHaveLength(2);
    expect(filterIndicators(rows, { query: "", state: "stale", malware: "" })[0]?.value).toBe("192.0.2.2");
    expect(filterIndicators(rows, { query: "", state: "", malware: "Emotet" })).toHaveLength(1);
  });
  it("counts additions per month and ranks values", () => {
    const m = monthlyCounts([{ date_added: "2026-12-01" }, { date_added: "2026-12-09" }, { date_added: "2026-10-03" }, { date_added: "2020-01-01" }], "2026-12-15T00:00:00Z", 3);
    expect(m).toEqual([{ month: "2026-10", count: 1 }, { month: "2026-11", count: 0 }, { month: "2026-12", count: 2 }]);
    expect(topCounts([{ k: ["a", "b"] }, { k: ["a"] }, { k: [""] }], (x) => x.k, 5)).toEqual([{ key: "a", count: 2 }, { key: "b", count: 1 }]);
  });
});
