// Runtime validation of every dataset file. The site never renders data it
// has not validated, and a schema mismatch is shown as an error, not hidden.
import { z } from "zod";

const iso = z.string().max(40);
const isoOrNull = iso.nullable();

export const sourceRunSchema = z.object({
  status: z.enum(["ok", "unavailable", "skipped", "pending"]),
  retrieved_at: isoOrNull,
  raw_sha256: z.string().nullable(),
  raw_bytes: z.number(),
  records: z.number(),
  rejected: z.number(),
  detail: z.string(),
  warnings: z.array(z.string()),
  source: z.object({
    id: z.string(), name: z.string(), publisher: z.string(), url: z.string(), homepage: z.string(),
    license: z.string(), terms_url: z.string(), attribution: z.string(), republish: z.boolean(),
    terms_checked_on: z.string(), notes: z.string(),
  }),
});

export const manifestSchema = z.object({
  schema_version: z.string(),
  algorithm_version: z.string(),
  generated_at: iso,
  edition: z.string(),
  notice: z.string(),
  sources: z.array(sourceRunSchema),
  files: z.record(z.string(), z.object({ sha256: z.string(), bytes: z.number() })),
});

export const factorSchema = z.object({
  name: z.string(), value: z.number(), weight: z.number(), contribution: z.number(), explanation: z.string(),
});

export const scoreSchema = z.object({
  indicator_type: z.string(),
  composite: z.number().min(0).max(1),
  band: z.tuple([z.number(), z.number()]),
  state: z.string(),
  freshness: z.number(),
  time_basis: z.string(),
  reference_time: isoOrNull,
  hours_since_reference: z.number().nullable(),
  independent_lineages: z.array(z.string()),
  copies_ignored: z.array(z.string()),
  contradicting_lineages: z.array(z.string()),
  source_reliability: z.number(),
  best_source: z.string().nullable(),
  contradiction_multiplier: z.number(),
  factors: z.array(factorSchema),
  uncertainty_reasons: z.array(z.string()),
  summary: z.string(),
  inputs_digest: z.string(),
  evaluated_at: iso,
  warnings: z.array(z.string()),
  naive_mentions: z.number().optional(),
});

export const observationSchema = z.object({
  source: z.string(),
  first_seen: isoOrNull.optional(),
  last_seen: isoOrNull.optional(),
  published: isoOrNull.optional(),
  upstream: z.string().nullable().optional(),
  verdict: z.enum(["malicious", "benign", "false_positive", "retracted"]).optional(),
  reference: z.string().nullable().optional(),
});

export const timelinePointSchema = z.object({
  at: iso, composite: z.number(), band: z.tuple([z.number(), z.number()]), freshness: z.number(),
  state: z.string(), independent: z.number(), event: z.string().nullable(), reasons: z.array(z.string()),
});

export const scenariosSchema = z.object({
  synthetic: z.literal(true),
  scenarios: z.array(z.object({
    id: z.string(), title: z.string(), question: z.string(), step_hours: z.number(),
    synthetic: z.literal(true), evaluated_at: iso,
    indicators: z.array(z.object({
      label: z.string(), type: z.string(), story: z.string(), naive_mentions: z.number(),
      observations: z.array(observationSchema), final: scoreSchema, timeline: z.array(timelinePointSchema),
    })),
  })),
});

export const attackSchema = z.object({
  attack_version: z.string().nullable(),
  matrix_modified: isoOrNull,
  copyright: z.string(),
  tactics: z.array(z.object({ id: z.string(), shortname: z.string(), name: z.string() })),
  techniques: z.record(z.string(), z.object({
    id: z.string(), name: z.string(), tactics: z.array(z.string()), subtechnique: z.boolean(), url: z.string().nullable(),
  })),
  groups: z.array(z.object({
    id: z.string(), name: z.string(), aliases: z.array(z.string()), description: z.string(),
    modified: isoOrNull, url: z.string().nullable(), techniques: z.array(z.string()),
  })),
});

export const convergenceSchema = z.object({
  caveat: z.string(),
  min_profile_size: z.number(),
  groups: z.number(),
  idf: z.record(z.string(), z.number()),
  nearest: z.record(z.string(), z.array(z.object({
    id: z.string(), weighted: z.number(), jaccard: z.number(), shared: z.number(),
    distinctive: z.array(z.string()), warnings: z.array(z.string()),
  }))),
});

export const cvesSchema = z.object({
  meta: z.object({ catalog_version: z.string(), date_released: isoOrNull }),
  vulnerabilities: z.array(z.object({
    cve: z.string(), vendor: z.string(), product: z.string(), name: z.string(), date_added: iso,
    due_date: isoOrNull, description: z.string(), required_action: z.string(), ransomware_use: z.boolean(),
    cwes: z.array(z.string()), epss: z.number().nullable(), epss_percentile: z.number().nullable(),
    epss_date: isoOrNull,
  })),
});

export const indicatorsSchema = z.object({
  evaluated_at: iso,
  available: z.boolean(),
  indicators: z.array(z.object({
    type: z.string(), value: z.string(), ports: z.array(z.number()), malware: z.array(z.string()),
    status: z.string(), country: z.string().nullable(), as_number: z.number().nullable(), as_name: z.string().nullable(),
    first_seen: iso, last_online: isoOrNull, observations: z.array(observationSchema), score: scoreSchema,
  })),
});

export type Manifest = z.infer<typeof manifestSchema>;
export type SourceRun = z.infer<typeof sourceRunSchema>;
export type Score = z.infer<typeof scoreSchema>;
export type Factor = z.infer<typeof factorSchema>;
export type Observation = z.infer<typeof observationSchema>;
export type TimelinePoint = z.infer<typeof timelinePointSchema>;
export type Scenarios = z.infer<typeof scenariosSchema>;
export type Scenario = Scenarios["scenarios"][number];
export type Attack = z.infer<typeof attackSchema>;
export type Group = Attack["groups"][number];
export type Convergence = z.infer<typeof convergenceSchema>;
export type Cves = z.infer<typeof cvesSchema>;
export type Vulnerability = Cves["vulnerabilities"][number];
export type Indicators = z.infer<typeof indicatorsSchema>;
export type IndicatorRecord = Indicators["indicators"][number];

export const DATASETS = {
  manifest: { file: "manifest.json", schema: manifestSchema },
  scenarios: { file: "scenarios.json", schema: scenariosSchema },
  attack: { file: "attack.json", schema: attackSchema },
  convergence: { file: "convergence.json", schema: convergenceSchema },
  cves: { file: "cves.json", schema: cvesSchema },
  indicators: { file: "indicators.json", schema: indicatorsSchema },
} as const;

export type DatasetName = keyof typeof DATASETS;
export type DatasetType<N extends DatasetName> = z.infer<(typeof DATASETS)[N]["schema"]>;
