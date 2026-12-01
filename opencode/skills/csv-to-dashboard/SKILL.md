---
name: csv-to-dashboard
description: Profiles any CSV file using zero-dependency Python stdlib and generates a self-contained single-file HTML dashboard with automatic type inference, data quality metrics, and up to 6 analytical charts. Use when a user wants a quick, offline, zero-config HTML dashboard from a CSV dataset.
---

# csv-to-dashboard

Turn any CSV into a standalone, zero-dependency HTML dashboard (`inline CSS + inline JSON + native canvas JS`) that opens directly in a browser with no server or external CDN requirements.

## Core Principles

1. **Zero runtime dependencies:** The generated `.html` must work offline (`file://`) today and years from now. Do not add external CDN links or heavy runtime libraries.
2. **Profile before plotting:** Always inspect schema, cardinality, missingness, duplicates, and outliers first so charts reflect real analytical structure rather than random columns.
3. **Honest data boundaries:** Surface null rates, duplicate rows, top-N truncation (`Top 10 + Otros`), and date bucketing (`day`, `week`, `month`) explicitly.
4. **Progressive disclosure:** Keep this file lean. Load theme tokens or layout guidance only when customizing visual presentation.

## Workflow

1. **Profile the CSV:** Run `src/profiler.py` on the target `.csv` file to produce a structured JSON report (`meta`, `kpis`, `columns`, `charts`).
2. **Choose the visual theme:** Select the best visual preset based on the domain and tone of the data:
   - `swiss-light`: Clean light neutral surface for general BI, operations, or clinical/service tables.
   - `obsidian-bi`: Dark slate surface for engineering telemetry, latency/volume metrics, or low-light review.
   - `ft-editorial`: Warm parchment surface with editorial accent for financial, economic, or executive summaries.
3. **Build the single-file HTML:** Pass the profile report and chosen theme to `src/builder.py` to output a self-contained `.html` file.
4. **Review & refine:** Verify that KPIs match the dataset domain, chart titles are clear, and no sensitive or unrequested fields are overexposed. If the user asks for a custom title, filtered subset, or different theme, regenerate cleanly.

## Guardrails

- Never embed raw multi-megabyte CSV dumps into the HTML when pre-aggregated series or bounded samples already represent the chart.
- Never treat high-cardinality identifiers (IDs, codes, keys) as continuous metrics for histograms or sums.
- Keep output files self-contained in a single `.html` document unless the user explicitly requests separate assets.
