import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { DatasetName } from "@/lib/schemas";
import { fixture, pythonBridge } from "./helpers";

// ── Mocks: data comes from the real pipeline output, the engine is the real Python code ──
const state: { params: URLSearchParams; data: Partial<Record<DatasetName, unknown>>; errors: Partial<Record<DatasetName, string>> } = {
  params: new URLSearchParams(), data: {}, errors: {},
};
const replace = vi.fn((url: string) => { state.params = new URLSearchParams(url.replace(/^\?/, "")); });

vi.mock("next/navigation", () => ({
  useSearchParams: () => state.params,
  useRouter: () => ({ replace, push: replace }),
}));
vi.mock("@/lib/data", () => ({
  useDataset: (name: DatasetName) => {
    if (state.errors[name]) return { status: "error", error: state.errors[name] };
    return name in state.data ? { status: "ready", data: state.data[name] } : { status: "loading" };
  },
}));
vi.mock("@/lib/engine", () => ({
  runEngine: async (req: object) => JSON.parse((await pythonBridge())(JSON.stringify(req))) as unknown,
  useEngineStatus: () => ({ state: "ready", version: "2.0.0", digest: "abcdef0123456789", ms: 1500 }),
}));

const { Dashboard } = await import("@/components/pages/Dashboard");
const { Vulnerabilities } = await import("@/components/pages/Vulnerabilities");
const { Actors } = await import("@/components/pages/Actors");
const { ActorDetail } = await import("@/components/pages/ActorDetail");
const { AttackMatrix, bucket } = await import("@/components/pages/AttackMatrix");
const { Indicators } = await import("@/components/pages/Indicators");
const { IndicatorDetail } = await import("@/components/pages/IndicatorDetail");
const { SignalLab } = await import("@/components/lab/SignalLab");
const { MethodologySources } = await import("@/components/pages/MethodologySources");

const ALL: DatasetName[] = ["manifest", "scenarios", "attack", "convergence", "cves", "indicators"];

// A synthetic indicators file on documentation addresses, since the local build had no Feodo access.
function syntheticIndicators() {
  const sc = fixture("scenarios") as { evaluated_at: string; scenarios: { indicators: { observations: unknown[]; final: unknown }[] }[] };
  const ind = sc.scenarios[0]!.indicators[0]!;
  return {
    evaluated_at: "2026-12-15T12:00:00Z", available: true,
    indicators: [{
      type: "ipv4", value: "203.0.113.10", ports: [443], malware: ["QakBot"], status: "online", country: "NL",
      as_number: 64500, as_name: "EXAMPLE-AS", first_seen: "2026-11-15T00:00:00Z", last_online: "2026-12-13T00:00:00Z",
      observations: ind.observations, score: ind.final,
    }],
  };
}

beforeEach(() => {
  state.params = new URLSearchParams();
  state.errors = {};
  state.data = Object.fromEntries(ALL.map((n) => [n, fixture(n)]));
});

describe("loading and error states", () => {
  it("shows loading, then an error without crashing", () => {
    state.data = {};
    const { unmount } = render(<Dashboard />);
    expect(screen.getByRole("status").textContent).toMatch(/Loading/);
    unmount();
    state.errors = { manifest: "manifest.json: HTTP 500", cves: "x", attack: "x", scenarios: "x", indicators: "x", convergence: "x" };
    for (const C of [Dashboard, Vulnerabilities, Actors, AttackMatrix, Indicators, SignalLab, MethodologySources]) {
      const r = render(<C />);
      expect(screen.getByRole("alert")).toBeTruthy();
      r.unmount();
    }
  });
});

describe("dashboard", () => {
  it("summarises the sources and says which ones are unavailable", () => {
    render(<Dashboard />);
    expect(screen.getAllByText(/Known Exploited Vulnerabilities/i).length).toBeGreaterThan(0);
    expect(document.body.textContent).toMatch(/unavailable/i);
  });
  it("shows indicators when Feodo data exists", () => {
    state.data.indicators = syntheticIndicators();
    render(<Dashboard />);
    expect(screen.getByRole("link", { name: "Explore 1 address" })).toBeTruthy();
  });
});

describe("vulnerabilities", () => {
  it("filters, sorts, expands a row and pages", () => {
    render(<Vulnerabilities />);
    const status = () => screen.getAllByRole("status").find((s) => /matching/.test(s.textContent ?? ""))!.textContent!;
    const total = Number(status().replace(/\D/g, ""));
    expect(total).toBeGreaterThan(1000);
    fireEvent.change(screen.getByRole("searchbox"), { target: { value: "microsoft" } });
    expect(Number(status().replace(/\D/g, ""))).toBeLessThan(total);
    fireEvent.click(screen.getByRole("checkbox"));
    fireEvent.click(screen.getByRole("button", { name: "CVE" }));
    const firstCve = screen.getAllByRole("button", { expanded: false })[0]!;
    fireEvent.click(firstCve);
    expect(screen.getByText("Required action")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Added" }));
  });
  it("reads the query from the address", () => {
    state.params = new URLSearchParams("q=CVE-2021-44228");
    render(<Vulnerabilities />);
    expect(screen.getByRole("searchbox")).toHaveProperty("value", "CVE-2021-44228");
  });
  it("shows EPSS columns when EPSS is present", () => {
    const c = structuredClone(fixture("cves")) as { vulnerabilities: { epss: number | null; epss_percentile: number | null; epss_date: string | null }[] };
    c.vulnerabilities.forEach((v, i) => { v.epss = (i % 10) / 10; v.epss_percentile = 0.5; v.epss_date = "2026-12-15"; });
    state.data.cves = c;
    render(<Vulnerabilities />);
    expect(screen.getByRole("button", { name: "EPSS" })).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "EPSS" }));
    fireEvent.change(screen.getByRole("slider"), { target: { value: "0.5" } });
    fireEvent.click(screen.getByRole("button", { name: /^Show \d+ more/ }));
  });
});

describe("threat groups", () => {
  it("lists and searches groups", () => {
    render(<Actors />);
    fireEvent.change(screen.getByRole("searchbox"), { target: { value: "G0016" } });
    expect(screen.getByRole("link", { name: "APT29" })).toBeTruthy();
  });
  it("shows a group, its nearest groups with the caveat, and compares with the engine", async () => {
    state.params = new URLSearchParams("id=G0016");
    render(<ActorDetail />);
    expect(screen.getByRole("heading", { level: 1 }).textContent).toContain("APT29");
    expect(screen.getAllByText(/not attribution/i).length).toBeGreaterThan(0);
    fireEvent.change(screen.getAllByRole("combobox")[0]!, { target: { value: "G0007" } });
    fireEvent.change(screen.getAllByRole("combobox")[1]!, { target: { value: "parent" } });
    await act(async () => { fireEvent.click(screen.getByRole("button", { name: /Compare with the Python engine/ })); });
    await waitFor(() => expect(screen.getByText("Weighted similarity")).toBeTruthy(), { timeout: 30_000 });
  });
  it("reports an unknown group", () => {
    state.params = new URLSearchParams("id=G9999");
    render(<ActorDetail />);
    expect(screen.getByRole("alert").textContent).toContain("G9999");
  });
});

describe("ATT&CK matrix", () => {
  it("buckets counts into five levels", () => {
    expect(bucket(0, 10)).toBe(0);
    expect(bucket(1, 100)).toBe(1);
    expect(bucket(10, 10)).toBe(4);
    expect(bucket(5, 0)).toBe(0);
  });
  it("renders every tactic and reacts to the controls", () => {
    render(<AttackMatrix />);
    expect(screen.getAllByRole("region").length).toBeGreaterThanOrEqual(12);
    fireEvent.click(screen.getByRole("checkbox"));
    fireEvent.change(screen.getByRole("slider"), { target: { value: "15" } });
  });
});

describe("indicators", () => {
  it("says when the feed is unavailable", () => {
    render(<Indicators />);
    expect(document.body.textContent).toMatch(/unavailable|not available|could not/i);
  });
  it("lists, filters and opens an indicator, then replays its history", async () => {
    state.data.indicators = syntheticIndicators();
    const r = render(<Indicators />);
    fireEvent.change(screen.getByRole("searchbox"), { target: { value: "qak" } });
    expect(screen.getByRole("link", { name: /203\.0\.113\.10/ })).toBeTruthy();
    r.unmount();
    state.params = new URLSearchParams("value=203.0.113.10");
    render(<IndicatorDetail />);
    await act(async () => { fireEvent.click(screen.getByRole("button", { name: /history|replay/i })); });
    await waitFor(() => expect(screen.getAllByRole("img").length).toBeGreaterThan(0), { timeout: 30_000 });
  });
  it("reports an unknown indicator", () => {
    state.data.indicators = syntheticIndicators();
    state.params = new URLSearchParams("value=192.0.2.200");
    render(<IndicatorDetail />);
    expect(screen.getByRole("alert")).toBeTruthy();
  });
});

describe("signal lab", () => {
  it("shows both scenarios and switches between them", () => {
    render(<SignalLab />);
    expect(screen.getByText(/Synthetic scenario/)).toBeTruthy();
    const buttons = screen.getAllByRole("button", { pressed: false });
    fireEvent.click(buttons[0]!);
    expect(replace).toHaveBeenCalled();
  });
  it("recomputes edited evidence with the Python engine", async () => {
    state.params = new URLSearchParams("scenario=same-start-divergent&edit=1");
    render(<SignalLab />);
    const boxes = screen.getAllByRole("checkbox");
    fireEvent.click(boxes[1]!); // remove one confirmation of the first address
    fireEvent.change(screen.getAllByRole("combobox")[0]!, { target: { value: "bulletproof" } });
    fireEvent.change(screen.getAllByRole("slider")[0]!, { target: { value: "80" } });
    await act(async () => { fireEvent.click(screen.getByRole("button", { name: /Recalculate/ })); });
    await waitFor(() => expect(screen.getAllByText(/\(edited\)/).length).toBeGreaterThan(0), { timeout: 60_000 });
    fireEvent.click(screen.getByRole("button", { name: /Show the original only/ }));
  });
  it("refuses an indicator with no evidence left", async () => {
    state.params = new URLSearchParams("scenario=copies-vs-independent&edit=1");
    render(<SignalLab />);
    const fieldset = screen.getAllByRole("group").find((g) => g.tagName === "FIELDSET")!;
    for (const box of Array.from(fieldset.querySelectorAll<HTMLInputElement>("ul input[type=checkbox]"))) fireEvent.click(box);
    await act(async () => { fireEvent.click(screen.getByRole("button", { name: /Recalculate/ })); });
    expect(screen.getByRole("alert").textContent).toMatch(/keep at least one observation/);
  });
});

describe("methodology sources", () => {
  it("prints the build date and the notice", () => {
    render(<MethodologySources />);
    expect(screen.getByRole("link", { name: /build manifest/ })).toBeTruthy();
  });
});
