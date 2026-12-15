// Constants shown on the Methodology page. They mirror the Python engines and a
// test (tests/unit/engine.pyodide.test.ts) reads the same values from the
// engine files, so this page cannot silently drift from the scoring code.

export const DEFAULT_WEIGHTS = { source: 0.3, corroboration: 0.2, freshness: 0.25, context: 0.15, analyst: 0.1 } as const;

export const CONTEXT_PRIOR = 0.4;
export const CONTRADICTION_MAX_PENALTY = 0.6;

export const IP_HALF_LIFE_HOURS = {
  cloud_legitimate: 6,
  shared_hosting: 18,
  residential_proxy: 24,
  default: 36,
  vpn: 36,
  tor_exit: 48,
  bulletproof: 72,
  dedicated_criminal: 96,
} as const;

export const FRESHNESS_THRESHOLDS = [
  { state: "valid", above: 0.8, meaning: "Act on it." },
  { state: "degrading", above: 0.5, meaning: "Validate before acting." },
  { state: "stale", above: 0.15, meaning: "Check an external source first." },
  { state: "obsolete", above: 0, meaning: "Do not block without fresh evidence." },
] as const;

export const SOURCE_RELIABILITY_SAMPLE = {
  mitre_attack: 1,
  cisa_advisory: 0.95,
  microsoft_mstic: 0.89,
  abuse_ch_feodo: 0.82,
  spamhaus: 0.8,
  circl_misp: 0.78,
  emerging_threats: 0.6,
  firehol: 0.52,
  blocklist_de: 0.5,
  unverified_community: 0.2,
  unknown: 0.15,
} as const;

export const CONFIDENCE_LEVELS = { high: 0.7, moderate: 0.45 } as const;
