"use client";

import { useId, useMemo, useState, type KeyboardEvent } from "react";
import { bandPath, linearScale, linePath, niceTicks, shortDate, timeTicks } from "@/lib/chart";
import { ScrollRegion } from "@/components/ScrollRegion";

export interface SeriesPoint {
  t: number; // ms since epoch
  y: number; // 0..1
  band?: [number, number];
  event?: string | null;
}

export interface Series {
  label: string;
  color: string;
  dash?: string;
  points: SeriesPoint[];
}

interface Props {
  title: string;
  description: string;
  series: Series[];
  height?: number;
  yLabel?: string;
  selected?: number | null;
  onSelect?: (t: number | null) => void;
  formatY?: (y: number) => string;
}

const W = 760;
const M = { top: 16, right: 18, bottom: 34, left: 46 };

/** Accessible SVG line chart: keyboard-navigable points, uncertainty bands, a data table fallback. */
export function LineChart({ title, description, series, height = 300, yLabel = "Confidence", selected, onSelect, formatY = (y) => String(Math.round(y * 100)) }: Props) {
  const id = useId();
  const [hover, setHover] = useState<number | null>(null);
  const times = useMemo(() => [...new Set(series.flatMap((s) => s.points.map((p) => p.t)))].sort((a, b) => a - b), [series]);
  const tMin = times[0] ?? 0;
  const tMax = times[times.length - 1] ?? 1;
  const x = linearScale([tMin, tMax], [M.left, W - M.right]);
  const y = linearScale([0, 1], [height - M.bottom, M.top]);
  const spanHours = (tMax - tMin) / 3_600_000;
  const active = selected ?? hover;

  const pick = (t: number | null) => {
    setHover(t);
    onSelect?.(t);
  };

  const onKey = (e: KeyboardEvent<SVGSVGElement>) => {
    if (!times.length) return;
    const idx = active === null ? -1 : times.indexOf(active);
    const next = e.key === "ArrowRight" ? Math.min(times.length - 1, idx + 1)
      : e.key === "ArrowLeft" ? Math.max(0, idx - 1)
      : e.key === "Home" ? 0 : e.key === "End" ? times.length - 1 : null;
    if (next !== null) {
      e.preventDefault();
      pick(times[next] ?? null);
    } else if (e.key === "Escape") {
      pick(null);
    }
  };

  const nearest = (clientX: number, rect: DOMRect) => {
    const px = ((clientX - rect.left) / rect.width) * W;
    let best: number | null = null;
    let dist = Infinity;
    for (const t of times) {
      const d = Math.abs(x(t) - px);
      if (d < dist) {
        dist = d;
        best = t;
      }
    }
    return best;
  };

  return (
    <figure>
      <figcaption id={`${id}-t`}>{title}</figcaption>
      <p id={`${id}-d`} className="sr-only">{description} Use the left and right arrow keys to move between time points.</p>
      <svg
        className="chart"
        viewBox={`0 0 ${W} ${height}`}
        role="img"
        aria-labelledby={`${id}-t ${id}-d`}
        tabIndex={0}
        onKeyDown={onKey}
        onMouseMove={(e) => pick(nearest(e.clientX, e.currentTarget.getBoundingClientRect()))}
        onMouseLeave={() => !onSelect && setHover(null)}
      >
        <g className="grid">
          {niceTicks(0, 1, 5).map((v) => <line key={v} x1={M.left} x2={W - M.right} y1={y(v)} y2={y(v)} />)}
        </g>
        <g className="axis">
          <line x1={M.left} x2={M.left} y1={M.top} y2={height - M.bottom} />
          <line x1={M.left} x2={W - M.right} y1={height - M.bottom} y2={height - M.bottom} />
          {niceTicks(0, 1, 5).map((v) => (
            <text key={v} x={M.left - 8} y={y(v) + 4} textAnchor="end">{formatY(v)}</text>
          ))}
          {timeTicks(tMin, tMax, 6).map((t) => (
            <g key={t}>
              <line x1={x(t)} x2={x(t)} y1={height - M.bottom} y2={height - M.bottom + 5} />
              <text x={x(t)} y={height - M.bottom + 18} textAnchor="middle">{shortDate(t, spanHours < 72)}</text>
            </g>
          ))}
          <text x={12} y={M.top + (height - M.top - M.bottom) / 2} transform={`rotate(-90 12 ${M.top + (height - M.top - M.bottom) / 2})`} textAnchor="middle">{yLabel}</text>
        </g>
        {series.map((s) => {
          const pts = s.points.map((p) => [x(p.t), y(p.y)] as [number, number]);
          const banded = s.points.filter((p) => p.band);
          return (
            <g key={s.label} className="series">
              {banded.length > 1 && (
                <path d={bandPath(banded.map((p) => [x(p.t), y(p.band![1])]), banded.map((p) => [x(p.t), y(p.band![0])]))}
                  fill={s.color} opacity={0.12} />
              )}
              <path className="line" d={linePath(pts)} fill="none" stroke={s.color} strokeWidth={2.5} strokeDasharray={s.dash} />
              {s.points.filter((p) => p.event).map((p) => (
                <circle key={p.t} cx={x(p.t)} cy={y(p.y)} r={4.5} fill="#fff" stroke={s.color} strokeWidth={2.5} />
              ))}
            </g>
          );
        })}
        {active !== null && (
          <g>
            <line x1={x(active)} x2={x(active)} y1={M.top} y2={height - M.bottom} stroke="#000" strokeDasharray="3 3" />
            {series.map((s) => {
              const p = s.points.find((q) => q.t === active);
              return p ? <circle key={s.label} cx={x(p.t)} cy={y(p.y)} r={5} fill={s.color} stroke="#000" /> : null;
            })}
          </g>
        )}
      </svg>
      <ul className="row small" aria-label="Legend" style={{ listStyle: "none", padding: 0, margin: "0.3rem 0 0" }}>
        {series.map((s) => (
          <li key={s.label} className="row" style={{ gap: "0.35rem" }}>
            <svg width="26" height="10" aria-hidden="true"><line x1="0" x2="26" y1="5" y2="5" stroke={s.color} strokeWidth="3" strokeDasharray={s.dash} /></svg>
            {s.label}
          </li>
        ))}
        <li className="row" style={{ gap: "0.35rem" }}>
          <svg width="12" height="12" aria-hidden="true"><circle cx="6" cy="6" r="4" fill="#fff" stroke="#000" strokeWidth="2" /></svg>
          New statement from a source
        </li>
      </ul>
      <details>
        <summary>Show the data as a table</summary>
        <ScrollRegion label="Chart data">
          <table>
            <thead><tr><th scope="col">Time (UTC)</th>{series.map((s) => <th key={s.label} scope="col" className="num">{s.label}</th>)}</tr></thead>
            <tbody>
              {times.map((t) => (
                <tr key={t}>
                  <td>{new Date(t).toISOString().slice(0, 16).replace("T", " ")}</td>
                  {series.map((s) => {
                    const p = s.points.find((q) => q.t === t);
                    return <td key={s.label} className="num">{p ? formatY(p.y) : "–"}</td>;
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </ScrollRegion>
      </details>
    </figure>
  );
}
