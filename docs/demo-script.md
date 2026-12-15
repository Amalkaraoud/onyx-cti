# Five-minute demo script

For a recruiter, an interviewer or a reviewer. Everything runs in the browser at <https://amalkaraoud.github.io/CTI-Platform-/>, with no login. Times are targets.

Values quoted below come from a build evaluated on 2026-12-15. The scenarios are built relative to the build date, so the same shape appears every day; exact decimals can move slightly.

## 0:00 to 0:40. The problem (home page)

Open the home page.

> "Threat feeds tell you an address is malicious. They don't tell you whether that is still true, or whether five feeds listing it are five confirmations or one report copied four times. ONYX scores indicators and explains every score."

Point at the three questions on the page: still fresh, really confirmed, contradicted. Click **Explore live demo** (it opens the Overview), then **Signal Lab** in the menu.

## 0:40 to 2:10. Same start, opposite futures (Signal Lab, scenario 1)

In **Signal Lab**, stay on the first scenario.

> "Two addresses enter on the same day with the same score, 0.72. Watch the curves."

- `203.0.113.10`: three more independent sources confirm it and keep seeing it. It stays around **0.72**, high confidence, with four independent sources.
- `203.0.113.20`: nobody sees it again, then a fictional vendor reports a false positive. It ends around **0.31**, low confidence.

Click a point on the chart (or use the arrow keys) to show the reason for the change at that moment: "new independent source", "contradiction", "ageing".

> "Every factor is visible: source grade, corroboration, freshness, context. The score also carries an uncertainty band and a digest of its inputs, so it can be reproduced exactly."

## 2:10 to 3:20. Copies are not confirmations (Signal Lab, scenario 2)

Second scenario.

> "One address is listed by five feeds, the other by three. Which one is better confirmed?"

- `198.51.100.7`: five mentions, but four are aggregators republishing one report. One lineage. Around **0.49**.
- `198.51.100.8`: three sources that each observed it. Around **0.67**.

> "A naive count says five beats three. ONYX groups sources by lineage and counts the copies once. It lists the four ignored copies so the analyst can check."

## 3:20 to 4:10. The real engine, live

Click **Open the editor**. For the first address of scenario 2, untick the four copies and click **Recalculate with the Python engine**: the score does not move, because copies never counted. Then tick **Add a dispute from a fictional vendor two days before the end**, or set the half-life to *Short: 12 hours*, and recalculate again.

> "This is not a JavaScript imitation. The same Python files that build the dataset and pass the tests run here in the browser, through WebAssembly. The status line shows the engine version and the digest of its source files."

The first start takes a couple of seconds; mention it while it loads.

## 4:10 to 5:00. Real data, honest provenance

Open **Vulnerabilities**, search `log4j`: CISA's known exploited catalogue, with EPSS when available. Open **Groups**, pick one, compare it with another: shared techniques, weighted so common techniques count less, and the caveat that similarity is not attribution.

Finish on **Methodology**, section 7.

> "Every source is listed with its licence, the date it was downloaded and the hash of the exact file. Synthetic examples use documentation addresses that can't point to a real host and fictional sources named demo-…. The site is rebuilt and tested every day by CI."

## If there is more time

- Show the repository: tests (378 Python, 56 unit and 30 browser tests for the site), the coverage gate on the engines, the threat model.
- Explain one design choice: why observation time instead of publication time for freshness ([ADR 0004](adr/0004-lineage-corroboration.md)).
- Be ready for the hard question: "Is 0.72 a probability?" No. It is a decision aid whose parameters are judgements, not calibrated against labelled data; calibration is on the [roadmap](roadmap.md).
