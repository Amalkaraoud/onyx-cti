"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import { ErrorState, Loading } from "@/components/Status";
import { useDataset } from "@/lib/data";
import { normaliseQuery } from "@/lib/filters";
import type { Group } from "@/lib/schemas";
import { ScrollRegion } from "@/components/ScrollRegion";

const NONE: Group[] = [];

export function Actors() {
  const attack = useDataset("attack");
  const [query, setQuery] = useState("");
  const groups = attack.status === "ready" ? attack.data.groups : NONE;
  const filtered = useMemo(() => {
    const q = normaliseQuery(query);
    return groups.filter((g) => !q || g.name.toLowerCase().includes(q) || g.id.toLowerCase() === q || g.aliases.some((a) => a.toLowerCase().includes(q)));
  }, [groups, query]);

  if (attack.status === "loading") return <Loading what="groups" />;
  if (attack.status === "error") return <ErrorState error={attack.error} />;

  return (
    <div className="stack">
      <p>{groups.length} groups documented in MITRE ATT&amp;CK Enterprise, with the techniques public reporting links to them. Open a group to see which others behave most alike.</p>
      <form className="filters" role="search" onSubmit={(e) => e.preventDefault()}>
        <label className="field">Search name, alias or ID
          <input type="search" value={query} onChange={(e) => setQuery(e.target.value)} placeholder="e.g. APT29 or G0016" />
        </label>
      </form>
      <p role="status" aria-live="polite" className="small">{filtered.length} matching groups.</p>
      <ScrollRegion label="Threat groups table">
        <table>
          <caption className="sr-only">Threat groups</caption>
          <thead><tr><th scope="col">Group</th><th scope="col">Also known as</th><th scope="col" className="num">Techniques</th></tr></thead>
          <tbody>
            {filtered.map((g) => (
              <tr key={g.id}>
                <td><Link href={`/actors/view/?id=${g.id}`}>{g.name}</Link> <span className="small mono">{g.id}</span></td>
                <td className="small">{g.aliases.slice(0, 5).join(", ")}{g.aliases.length > 5 ? "…" : ""}</td>
                <td className="num">{g.techniques.length}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </ScrollRegion>
    </div>
  );
}
