export interface BarItem {
  label: string;
  value: number;
  href?: string;
  note?: string;
}

/** Horizontal bars as an HTML list: readable by screen readers, value always printed. */
export function BarList({ title, items, color = "#0072B2", format = (v: number) => v.toLocaleString("en-GB") }: {
  title: string;
  items: BarItem[];
  color?: string;
  format?: (v: number) => string;
}) {
  const max = Math.max(1, ...items.map((i) => i.value));
  return (
    <figure>
      <figcaption>{title}</figcaption>
      <ol className="bar-list">
        {items.map((it) => (
          <li key={it.label}>
            <span title={it.note}>{it.href ? <a href={it.href}>{it.label}</a> : it.label}</span>
            <span className="bar-track" aria-hidden="true">
              <span className="bar-fill" style={{ width: `${(it.value / max) * 100}%`, background: color, display: "block" }} />
            </span>
            <span className="num" style={{ textAlign: "right", fontVariantNumeric: "tabular-nums" }}>{format(it.value)}</span>
          </li>
        ))}
      </ol>
    </figure>
  );
}
