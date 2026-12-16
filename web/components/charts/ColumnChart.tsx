import { linearScale, niceTicks } from "@/lib/chart";

/** Vertical bars for a short series (for example, counts per month). */
export function ColumnChart({ title, description, data, color = "#0072B2", height = 220 }: {
  title: string;
  description: string;
  data: { label: string; value: number }[];
  color?: string;
  height?: number;
}) {
  const W = 760;
  const M = { top: 12, right: 10, bottom: 40, left: 40 };
  const max = Math.max(1, ...data.map((d) => d.value));
  const ticks = niceTicks(0, max, 4);
  const top = Math.max(max, ticks[ticks.length - 1] ?? max);
  const y = linearScale([0, top], [height - M.bottom, M.top]);
  const bw = (W - M.left - M.right) / Math.max(1, data.length);
  return (
    <figure>
      <figcaption>{title}</figcaption>
      <svg className="chart" viewBox={`0 0 ${W} ${height}`} role="img" aria-label={`${title}. ${description}`}>
        <g className="grid">{ticks.map((t) => <line key={t} x1={M.left} x2={W - M.right} y1={y(t)} y2={y(t)} />)}</g>
        <g className="axis">
          {ticks.map((t) => <text key={t} x={M.left - 6} y={y(t) + 4} textAnchor="end">{t}</text>)}
          <line x1={M.left} x2={W - M.right} y1={height - M.bottom} y2={height - M.bottom} />
        </g>
        {data.map((d, i) => (
          <g key={d.label}>
            <rect x={M.left + i * bw + 2} y={y(d.value)} width={Math.max(1, bw - 4)} height={height - M.bottom - y(d.value)} fill={color}>
              <title>{`${d.label}: ${d.value}`}</title>
            </rect>
            {(i % Math.ceil(data.length / 12) === 0) && (
              <text x={M.left + i * bw + bw / 2} y={height - M.bottom + 16} textAnchor="middle">{d.label}</text>
            )}
          </g>
        ))}
      </svg>
      <details>
        <summary>Show the data as a table</summary>
        <table><thead><tr><th scope="col">Period</th><th scope="col" className="num">Count</th></tr></thead>
          <tbody>{data.map((d) => <tr key={d.label}><td>{d.label}</td><td className="num">{d.value}</td></tr>)}</tbody></table>
      </details>
    </figure>
  );
}
