// Constants shown on the Methodology page. They mirror onyx_core/intel/model.py
// (scoring algorithm 3.0.0), and a test (tests/unit/engine.pyodide.test.ts)
// reads the same values from the engine files, so this page cannot silently
// drift from the scoring code.

export const DEFAULT_WEIGHTS = { source: 0.3, corroboration: 0.25, freshness: 0.25, context: 0.1, analyst: 0.1 } as const;

export const CONTEXT_PRIOR = 0.5;
export const CONTRADICTION_MAX_PENALTY = 0.6;

// Default half-life of each indicator family, in hours.
export const HALF_LIFE_HOURS = {
  ipv4: 72,
  ipv6: 72,
  url: 72,
  domain: 336,
  email: 720,
  ja3: 2160,
  sha256: 8760,
  sha1: 8760,
  md5: 8760,
  cve: 8760,
} as const;

export const PERSISTENT_FLOOR = 0.25;
export const HALF_LIFE_BOUNDS = { min: 1, max: 8760 } as const;

// States depend on how many half-lives have passed, so they mean the same
// thing for every family. `above` is the freshness value the state starts from.
export const FRESHNESS_THRESHOLDS = [
  { state: "valid", halfLives: "under 0.5", above: 2 ** -0.5, meaning: "Act on it." },
  { state: "degrading", halfLives: "0.5 to 1.5", above: 2 ** -1.5, meaning: "Validate before acting." },
  { state: "stale", halfLives: "1.5 to 4", above: 2 ** -4, meaning: "Check an external source first." },
  { state: "obsolete", halfLives: "4 or more", above: 0, meaning: "Do not block without fresh evidence." },
] as const;

// Admiralty (NATO) source grades and the reliability ONYX gives each one.
export const GRADE_RELIABILITY = { A: 0.9, B: 0.75, C: 0.6, D: 0.45, E: 0.3, F: 0.2 } as const;

export const GRADE_MEANING = {
  A: "Completely reliable: the authoritative publisher of the data.",
  B: "Usually reliable: an established, curated feed.",
  C: "Fairly reliable.",
  D: "Not usually reliable.",
  E: "Unreliable, for example an aggregator that republishes others.",
  F: "Reliability cannot be judged. Any source ONYX does not know gets this grade.",
} as const;

// Grades of the sources this public edition uses. The demo- sources are
// fictional and exist only in the synthetic Signal Lab scenarios.
export const SOURCE_GRADES = {
  mitre_attack: "A",
  cisa_kev: "A",
  abuse_ch_feodo: "B",
  "demo-national-cert": "A",
  "demo-sector-isac": "B",
  "demo-sandbox-lab": "B",
  "demo-honeypot-net": "C",
  "demo-vendor-review": "B",
  "demo-community-list": "C",
  "demo-aggregator-1": "E",
  "demo-aggregator-2": "E",
  "demo-aggregator-3": "E",
  "demo-aggregator-4": "E",
} as const;

export const CONFIDENCE_LEVELS = { high: 0.7, moderate: 0.45 } as const;
