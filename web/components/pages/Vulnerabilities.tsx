"use client";

import { useSearchParams } from "next/navigation";
import { Fragment, useMemo, useState } from "react";
import { ErrorState, Loading } from "@/components/Status";
import { useDataset } from "@/lib/data";
import { filterCves, sortCves, type CveSort, type SortDir } from "@/lib/filters";
import { formatDate, percent } from "@/lib/format";
import type { Vulnerability } from "@/lib/schemas";
import { ScrollRegion } from "@/components/ScrollRegion";

const NONE: Vulnerability[] = [];

const PAGE = 50;

export function Vulnerabilities() {
  const data = useDataset("cves");
  const params = useSearchParams();
  const [query, setQuery] = useState(params.get("q") ?? "");
  const [ransomwareOnly, setRansomwareOnly] = useState(false);
  const [minEpss, setMinEpss] = useState(0);
  const [sort, setSort] = useState<{ key: CveSort; dir: SortDir }>({ key: "date_added", dir: "desc" });
  const [limit, setLimit] = useState(PAGE);
  const [open, setOpen] = useState<string | null>(params.get("q"));

  const rows = data.status === "ready" ? data.data.vulnerabilities : NONE;
  const hasEpss = rows.some((v) => v.epss !== null);
  const filtered = useMemo(() => sortCves(filterCves(rows, { query, ransomwareOnly, minEpss }), sort.key, sort.dir), [rows, query, ransomwareOnly, minEpss, sort]);

  if (data.status === "loading") return <Loading what="vulnerabilities" />;
  if (data.status === "error") return <ErrorState error={data.error} />;

  const header = (key: CveSort, label: string, num = false) => (
    <th scope="col" className={num ? "num" : undefined} aria-sort={sort.key === key ? (sort.dir === "asc" ? "ascending" : "descending") : "none"}>
      <button type="button" className="sort-btn" onClick={() => setSort((s) => ({ key, dir: s.key === key && s.dir === "desc" ? "asc" : "desc" }))}>
        {label} <span aria-hidden="true">{sort.key === key ? (sort.dir === "asc" ? "▲" : "▼") : "↕"}</span>
      </button>
    </th>
  );

  return (
    <div className="stack">
      <p>
        The {rows.length.toLocaleString("en-GB")} vulnerabilities that CISA has confirmed as exploited in the wild (catalog {data.data.meta.catalog_version}),
        {hasEpss ? " with the FIRST EPSS probability of exploitation in the next 30 days." : " EPSS was not collected for this build, so no probability is shown."}
      </p>
      <form className="filters" role="search" onSubmit={(e) => e.preventDefault()}>
        <label className="field">Search CVE, vendor or product
          <input type="search" value={query} onChange={(e) => { setQuery(e.target.value); setLimit(PAGE); }} placeholder="e.g. Ivanti" />
        </label>
        <label className="row" style={{ gap: "0.4rem", fontWeight: 600 }}>
          <input type="checkbox" checked={ransomwareOnly} onChange={(e) => setRansomwareOnly(e.target.checked)} />
          Known ransomware use only
        </label>
        {hasEpss && (
          <label className="field">Minimum EPSS: {percent(minEpss, 0)}
            <input type="range" min={0} max={1} step={0.05} value={minEpss} onChange={(e) => setMinEpss(Number(e.target.value))} />
          </label>
        )}
      </form>
      <p role="status" aria-live="polite" className="small">{filtered.length.toLocaleString("en-GB")} matching vulnerabilities.</p>
      <ScrollRegion label="Vulnerabilities table">
        <table>
          <caption className="sr-only">Known exploited vulnerabilities</caption>
          <thead>
            <tr>{header("cve", "CVE")}<th scope="col">Vendor and product</th>{header("date_added", "Added")}{hasEpss && header("epss", "EPSS", true)}<th scope="col">Ransomware</th></tr>
          </thead>
          <tbody>
            {filtered.slice(0, limit).map((v) => (
              <Fragment key={v.cve}>
                <tr>
                  <td>
                    <button type="button" className="sort-btn mono" aria-expanded={open === v.cve} onClick={() => setOpen(open === v.cve ? null : v.cve)}>{v.cve}</button>
                  </td>
                  <td>{v.vendor} {v.product}<div className="small">{v.name}</div></td>
                  <td>{formatDate(v.date_added)}</td>
                  {hasEpss && <td className="num">{percent(v.epss, 1)}</td>}
                  <td>{v.ransomware_use ? "Known" : "Not known"}</td>
                </tr>
                {open === v.cve && (
                  <tr>
                    <td colSpan={hasEpss ? 5 : 4}>
                      <dl className="kv small">
                        <dt>Description</dt><dd>{v.description}</dd>
                        <dt>Required action</dt><dd>{v.required_action || "–"}</dd>
                        <dt>Federal due date</dt><dd>{formatDate(v.due_date)}</dd>
                        <dt>Weaknesses</dt><dd>{v.cwes.join(", ") || "–"}</dd>
                        {v.epss !== null && <><dt>EPSS percentile</dt><dd>{percent(v.epss_percentile, 1)} (scores of {formatDate(v.epss_date)})</dd></>}
                        <dt>Reference</dt><dd><a href={`https://www.cve.org/CVERecord?id=${v.cve}`} rel="noopener noreferrer">CVE record</a></dd>
                      </dl>
                    </td>
                  </tr>
                )}
              </Fragment>
            ))}
          </tbody>
        </table>
      </ScrollRegion>
      {filtered.length > limit && <button type="button" className="btn btn-quiet" onClick={() => setLimit((l) => l + PAGE)}>Show {Math.min(PAGE, filtered.length - limit)} more</button>}
    </div>
  );
}
