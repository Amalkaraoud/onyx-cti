"use client";

import { useEffect, useState } from "react";
import { asset } from "./config";
import { DATASETS, type DatasetName, type DatasetType } from "./schemas";

export type Loaded<T> =
  | { status: "loading" }
  | { status: "error"; error: string }
  | { status: "ready"; data: T };

const cache = new Map<DatasetName, Promise<unknown>>();

export class DatasetError extends Error {}

export async function loadDataset<N extends DatasetName>(
  name: N,
  fetcher: typeof fetch = fetch,
): Promise<DatasetType<N>> {
  const { file, schema } = DATASETS[name];
  const res = await fetcher(asset(`data/${file}`));
  if (!res.ok) throw new DatasetError(`${file}: HTTP ${res.status}`);
  const parsed = schema.safeParse(await res.json());
  if (!parsed.success) {
    const issue = parsed.error.issues[0];
    throw new DatasetError(`${file} does not match the expected schema (${issue?.path.join(".")}: ${issue?.message})`);
  }
  return parsed.data as DatasetType<N>;
}

export function getDataset<N extends DatasetName>(name: N): Promise<DatasetType<N>> {
  let p = cache.get(name) as Promise<DatasetType<N>> | undefined;
  if (!p) {
    p = loadDataset(name);
    cache.set(name, p);
    p.catch(() => cache.delete(name));
  }
  return p;
}

export function useDataset<N extends DatasetName>(name: N): Loaded<DatasetType<N>> {
  const [state, setState] = useState<Loaded<DatasetType<N>>>({ status: "loading" });
  useEffect(() => {
    let alive = true;
    getDataset(name).then(
      (data) => alive && setState({ status: "ready", data }),
      (err: unknown) => alive && setState({ status: "error", error: err instanceof Error ? err.message : String(err) }),
    );
    return () => {
      alive = false;
    };
  }, [name]);
  return state;
}
