---
name: data-storytelling-diagnostics
description: Interprets CSV profile JSON outputs into concise analytical diagnostics, trends, concentration, skew/outliers, and data quality caveats without reading raw CSV rows.
---

# Data Storytelling & Diagnostics

Turn a `src/profiler.py` JSON report into clear, grounded analytical takeaways without inventing external facts or loading raw CSV data into context.

## When to Use

Load this skill only when the user asks for insights, interpretation, findings, or an executive summary of the profiled dataset. Skip it for pure dashboard generation.

## Diagnostic Rules

1. **Temporal trends:** Highlight peaks, troughs, and sharp period-to-period shifts. State the active bucket granularity (`day`, `week`, `month`) so intervals are not misread.
2. **Category concentration:** Note whether the top 1–2 categories account for most of the metric or count, and mention when `"Otros"` groups a long tail.
3. **Skew and outliers:** Compare `mean` vs. `median` (`mean > median` signals right skew or high-value pull) and report `outliers_iqr` counts when non-zero.
4. **Data quality caveats:** Flag `null_pct`, `duplicate_rows`, and `P1–P99` histogram clipping when they affect how metrics should be read.

## Output Discipline

- Keep findings factual, concise, and strictly tied to the JSON profile (`meta`, `kpis`, `columns`, `charts`).
- Do not speculate on causes that are not present in the dataset.