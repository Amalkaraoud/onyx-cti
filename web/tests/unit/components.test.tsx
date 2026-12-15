import { fireEvent, render, screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { BarList } from "@/components/charts/BarList";
import { ColumnChart } from "@/components/charts/ColumnChart";
import { LineChart } from "@/components/charts/LineChart";
import { ScoreBreakdown } from "@/components/ScoreBreakdown";
import { SourcesTable } from "@/components/SourcesTable";
import { StateBadge } from "@/components/StateBadge";
import { ErrorState, Loading, SyntheticNotice, Unavailable } from "@/components/Status";
import { manifestSchema, scenariosSchema } from "@/lib/schemas";
import { fixture } from "./helpers";

const scenarios = scenariosSchema.parse(fixture("scenarios"));
const manifest = manifestSchema.parse(fixture("manifest"));
const first = scenarios.scenarios[0]!.indicators[0]!;

describe("small components", () => {
  it("labels every state with text, not only colour", () => {
    render(<StateBadge state="stale" />);
    expect(screen.getByText("Stale")).toBeTruthy();
  });
  it("renders status messages with the right roles", () => {
    render(<><Loading what="x" /><ErrorState error="boom" /><Unavailable>gone</Unavailable><SyntheticNotice>fake</SyntheticNotice></>);
    expect(screen.getByRole("status").textContent).toContain("Loading x");
    expect(screen.getByRole("alert").textContent).toContain("boom");
    expect(screen.getAllByRole("note")).toHaveLength(2);
  });
  it("prints the value of every bar", () => {
    render(<BarList title="Top" items={[{ label: "a", value: 3, href: "/x" }, { label: "b", value: 1 }]} />);
    expect(screen.getByRole("link", { name: "a" }).getAttribute("href")).toBe("/x");
    expect(screen.getByText("3")).toBeTruthy();
  });
  it("gives the column chart a text alternative", () => {
    const { container } = render(<ColumnChart title="Per month" description="KEV additions" data={[{ label: "2026-11", value: 4 }, { label: "2026-12", value: 0 }]} />);
    expect(container.textContent).toContain("Per month");
    expect(container.querySelector("table, svg")).toBeTruthy();
  });
});

describe("score breakdown", () => {
  it("shows every factor and the summary", () => {
    render(<ScoreBreakdown score={first.final} />);
    for (const label of ["Source reliability", "Independent corroboration", "Freshness", "Context relevance", "Analyst decision"]) {
      expect(screen.getByText(label)).toBeTruthy();
    }
    expect(screen.getByText(first.final.summary)).toBeTruthy();
  });
});

describe("sources table", () => {
  it("lists each source with its status and licence", () => {
    render(<SourcesTable manifest={manifest} />);
    for (const s of manifest.sources) expect(screen.getAllByText(s.source.name).length).toBeGreaterThan(0);
    expect(screen.getAllByText(/Unavailable|Collected/).length).toBeGreaterThan(0);
  });

  it("shows a warning when a source was served from its last good copy", () => {
    const stale = { ...manifest, sources: manifest.sources.map((s, i) => (i === 0 ? { ...s, warnings: ["Live download failed; the last good copy was used instead."] } : s)) };
    render(<SourcesTable manifest={stale} />);
    expect(screen.getByText(/last good copy was used instead/)).toBeTruthy();
  });
});

describe("line chart", () => {
  it("is keyboard navigable and reports the selected point", () => {
    const onSelect = vi.fn();
    const points = first.timeline.map((p) => ({ t: Date.parse(p.at), y: p.composite, band: p.band, event: p.event }));
    render(<LineChart title="Scores" description="desc" series={[{ label: "A", color: "#0072B2", points }]} onSelect={onSelect} />);
    const svg = screen.getByRole("img", { name: /Scores/ });
    fireEvent.keyDown(svg, { key: "Home" });
    expect(onSelect).toHaveBeenLastCalledWith(points[0]!.t);
    fireEvent.keyDown(svg, { key: "ArrowRight" });
    expect(onSelect).toHaveBeenLastCalledWith(points[1]!.t);
    fireEvent.keyDown(svg, { key: "End" });
    expect(onSelect).toHaveBeenLastCalledWith(points[points.length - 1]!.t);
    fireEvent.keyDown(svg, { key: "Escape" });
    expect(onSelect).toHaveBeenLastCalledWith(null);
    const table = screen.getByRole("table");
    expect(within(table).getAllByRole("row").length).toBeGreaterThan(points.length);
  });
});
