export const BASE_PATH = process.env.NEXT_PUBLIC_BASE_PATH ?? "";
export const REPO_URL = "https://github.com/Amalkaraoud/onyx-cti-community";

/** Base URL of the ONYX CTI Community API, set at build time. Empty: the workspace explains how to run it. */
export const API_URL = (process.env.NEXT_PUBLIC_API_URL ?? "").replace(/\/+$/, "");

/** Absolute path to a file in public/, with the deployment base path. */
export function asset(path: string): string {
  return `${BASE_PATH}/${path.replace(/^\/+/, "")}`;
}
