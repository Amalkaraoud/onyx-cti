# Legacy dashboard and original Signal Lab

The original analyst dashboard (`onyx-dashboard/`, Next.js 14) and the original Signal Lab (`demo/`) are kept as part of the end-of-studies project. They are not deployed publicly. The public edition (`onyx-web/`) replaces them for demonstrations.

## What was changed

| Problem found | Change | Commit |
|---|---|---|
| Random numbers shown as real data: attacker countries on map events, model scores, response times, a ThreatFox count, an IoC counter starting at 12,543, radar dimensions, an activity heatmap, IoC-to-actor links in PDF reports | Each now shows the real value, an empty value, or an explicit label. Scripted demonstration reports are titled as fictional. | `37d000f` |
| The API served the bundled seed file as live, verified intelligence when feeds failed | Seed fallback off by default (`ONYX_SEED_FALLBACK=false`); when on, records are labelled `static_seed_unverified` | `958862a` |
| Real third-party addresses used as fake threat infrastructure in samples and components | Replaced by RFC 5737 documentation addresses and `.example` domains | `4442c94`, and one more address in `LaboratoireIA.tsx` whose attribution could not be verified |
| The engines' formulas changed (decay clamp, effective weights), so the committed Signal Lab HTML was stale | `demo/ONYX_Signal_Lab.html` rebuilt; CI rebuilds it on every run | `4442c94`, CI |

## What remains

| Item | Detail | Recommendation |
|---|---|---|
| Unused components in `src/components/omega/` | `AILabWorkspace`, `ActorProfileCard`, `DetectionSplitEditor`, `DynamicReportingEngine`, `ExecutiveDashboard`, `SciBERTPipeline`, `StixExportWizard`, `TelemetryDashboard`, `ThreatGraph2D` are imported nowhere. `AILabWorkspace` and `TelemetryDashboard` generate placeholder telemetry with `Math.random`. | Delete after review (not done here, to leave the decision to the author) |
| Remaining `Math.random` uses | Fallback identifiers for records without an id; small position jitter so overlapping map markers stay visible; choice of a scripted (labelled) demonstration report; `CVE-UKN-…` placeholder ids for malformed records | Acceptable; the placeholder CVE id could be replaced by an explicit "unknown" label |
| No tests | Type check only (`tsc --noEmit` passes) | Cover the `/intelligence` page if the dashboard is developed further |
| Zod validation of API responses | Not added | See the original known limitations |

## Original Signal Lab (`demo/`)

A four-part page built on the original engines, with no dependency beyond Python:

```bash
python3 demo/lab_server.py      # http://127.0.0.1:8765  (or: make lab)
```

| Section | What it shows | Works without the server |
|---|---|---|
| 01 Decay | Half-life per indicator family | Yes |
| 02 Workshop | Every setting recomputed by the engines, with the score breakdown | No |
| 03 Board | 16 sample indicators re-ranked as time passes | Yes |
| 04 Convergence | Jaccard similarity between 12 MITRE groups | Yes |

`demo/ONYX_Signal_Lab.html` opens with a double-click and keeps the precomputed sections. The server listens on `127.0.0.1` only. The ages of the sample indicators on the board are simulated and labelled as such.

![Original Signal Lab](assets/signal-lab.png)

## Engines API of the full platform

| Method | Route | Purpose |
|---|---|---|
| GET | `/api/v1/engines/meta` | Accepted parameters |
| POST | `/api/v1/engines/assess` | Freshness, composite confidence and each component's contribution |
| POST | `/api/v1/engines/curve` | Decay over time for an indicator profile |
| GET | `/api/v1/engines/convergence/matrix?level=technique\|parent` | Jaccard matrix over the MITRE export |
| GET | `/api/v1/engines/convergence/pair?a=&b=&level=` | Comparison of two groups |

These routes are read-only, store nothing and bound their inputs; invalid input returns 422. They are not authenticated (see [threat model](threat-model.md)).
