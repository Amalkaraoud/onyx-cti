// Licence gate and notice file for the third-party code shipped by the web build.
//
// What ships: the static export contains the client runtime of the production
// dependencies (Next.js, React, zod and their own dependencies) and the Pyodide
// runtime copied by prepare-assets.mjs. Optional platform binaries (sharp,
// @next/swc-*) are build-time only and never reach the static site, so they are
// left out. Development dependencies are not shipped either.
//
// Usage:
//   node scripts/third-party-notices.mjs --check            fail on a licence outside the allow-list
//   node scripts/third-party-notices.mjs --out <file>       also write the notice file
//   node scripts/third-party-notices.mjs --lock <path>      read another lockfile (tests)
import { existsSync, readFileSync, readdirSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");

// Permissive licences, plus CC-BY-4.0 for browser-support data (caniuse-lite).
const ALLOWED = new Set(["MIT", "ISC", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "0BSD", "CC-BY-4.0", "BlueOak-1.0.0"]);
// Pyodide is a development dependency in package.json but its runtime is copied
// into the site, so it is listed explicitly. MPL-2.0 is file-level copyleft:
// the files are shipped unmodified and the notice says where their source is.
const SHIPPED_EXTRA = { pyodide: { allowed: ["MPL-2.0"] } };

function parseArgs(argv) {
  const args = { check: false, out: null, lock: join(root, "package-lock.json") };
  for (let i = 0; i < argv.length; i++) {
    if (argv[i] === "--check") args.check = true;
    else if (argv[i] === "--out") args.out = argv[++i];
    else if (argv[i] === "--lock") args.lock = argv[++i];
    else throw new Error(`unknown argument: ${argv[i]}`);
  }
  return args;
}

function licenceOf(info, dir) {
  let lic = info.license;
  const pj = join(dir, "package.json");
  if (!lic && existsSync(pj)) lic = JSON.parse(readFileSync(pj, "utf8")).license;
  if (lic && typeof lic === "object") lic = lic.type;
  return lic || "UNKNOWN";
}

// "A OR B" passes when one side is allowed; "A AND B" needs both.
function isAllowed(expr, allowed) {
  const clean = expr.replace(/[()]/g, "").trim();
  if (clean.includes(" OR ")) return clean.split(" OR ").some((p) => isAllowed(p, allowed));
  if (clean.includes(" AND ")) return clean.split(" AND ").every((p) => isAllowed(p, allowed));
  return allowed.has(clean);
}

function licenceText(dir) {
  if (!existsSync(dir)) return null;
  const name = readdirSync(dir).find((f) => /^(licen[cs]e|copying|notice)(\.(md|txt))?$/i.test(f));
  return name ? readFileSync(join(dir, name), "utf8").trim() : null;
}

export function collect(lockPath) {
  const lockDir = dirname(lockPath);
  const lock = JSON.parse(readFileSync(lockPath, "utf8"));
  const shipped = [];
  const refused = [];
  for (const [path, info] of Object.entries(lock.packages ?? {})) {
    if (!path) continue;
    const name = path.replace(/^.*node_modules\//, "");
    const extra = SHIPPED_EXTRA[name];
    if (!extra && (info.dev || info.optional || info.devOptional)) continue;
    const dir = join(lockDir, path);
    const licence = licenceOf(info, dir);
    const allowed = extra ? new Set([...ALLOWED, ...extra.allowed]) : ALLOWED;
    const entry = { name, version: info.version, licence, dir };
    (isAllowed(licence, allowed) ? shipped : refused).push(entry);
  }
  shipped.sort((a, b) => a.name.localeCompare(b.name));
  return { shipped, refused };
}

export function render(shipped) {
  const parts = [
    "Third-party software shipped in this web site",
    "=============================================",
    "",
    "ONYX CTI Community is licensed under the Apache License 2.0. The static site",
    "also contains the code below, each under its own licence. Generated at build",
    "time by web/scripts/third-party-notices.mjs from web/package-lock.json.",
    "",
    "Pyodide (pyodide/): Mozilla Public License 2.0. The files are shipped",
    "unmodified; their source code is available at",
    "https://github.com/pyodide/pyodide (tag matching the version below).",
    "python_stdlib.zip and the interpreter in pyodide.asm.wasm contain CPython",
    "and its standard library, under the Python Software Foundation License",
    "Version 2: https://docs.python.org/3/license.html",
    "",
  ];
  for (const p of shipped) {
    parts.push("-".repeat(78), `${p.name} ${p.version} (${p.licence})`, "-".repeat(78));
    parts.push(licenceText(p.dir) ?? `Licence: ${p.licence}. No licence file is included in the package.`, "");
  }
  return parts.join("\n") + "\n";
}

const isMain = process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1];
if (isMain) {
  const args = parseArgs(process.argv.slice(2));
  const { shipped, refused } = collect(args.lock);
  for (const r of refused) console.error(`refused: ${r.name}@${r.version} is licensed ${r.licence}`);
  if (args.out) writeFileSync(args.out, render(shipped));
  console.warn(`${shipped.length} shipped packages checked, ${refused.length} refused`);
  if (args.check && refused.length) process.exit(1);
}
