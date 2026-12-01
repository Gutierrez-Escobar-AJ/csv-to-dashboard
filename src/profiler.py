"""
src/profiler.py
Zero-dependency CSV profiler and chart planner using Python stdlib.
"""

from __future__ import annotations

import csv
import math
import statistics
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any

DATE_FORMATS = (
    "%Y-%m-%d",
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%dT%H:%M:%S",
    "%d/%m/%Y",
    "%m/%d/%Y",
    "%Y/%m/%d",
)

ID_HINTS = ("id", "uuid", "codigo", "code", "cups", "folio", "sku", "key")
MEASURE_HINTS = (
    "monto", "total", "importe", "valor", "venta", "ingreso", "gasto", "costo",
    "cost", "price", "precio", "amount", "revenue", "sales", "qty", "cantidad",
    "unidades", "count", "score", "pago", "saldo",
)


def _normalize(name: str) -> str:
    return "".join(ch for ch in name.lower() if ch.isalnum())


def _is_measure(name: str) -> bool:
    return any(h in _normalize(name) for h in MEASURE_HINTS)


def _parse_date(val: str) -> datetime | None:
    v = val.strip()
    if len(v) < 8 or len(v) > 26:
        return None
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(v[:19], fmt)
        except ValueError:
            continue
    return None


def _parse_float(val: str) -> float | None:
    v = val.strip().replace("$", "").replace("€", "").replace(" ", "")
    if not v:
        return None
    if "," in v and "." in v:
        v = v.replace(",", "") if v.rfind(".") > v.rfind(",") else v.replace(".", "").replace(",", ".")
    elif "," in v:
        parts = v.split(",")
        v = v.replace(",", ".") if len(parts) == 2 and len(parts[1]) <= 4 else v.replace(",", "")
    try:
        num = float(v)
        return num if math.isfinite(num) else None
    except ValueError:
        return None


def _percentile(sorted_vals: list[float], p: float) -> float:
    if not sorted_vals:
        return 0.0
    k = (len(sorted_vals) - 1) * p
    f = math.floor(k)
    c = math.ceil(k)
    if f == c:
        return sorted_vals[int(k)]
    return sorted_vals[f] * (c - k) + sorted_vals[c] * (k - f)


def _infer_column(name: str, raw_values: list[str]) -> dict[str, Any]:
    total = len(raw_values)
    non_null = [v.strip() for v in raw_values if v is not None and v.strip() != ""]
    null_count = total - len(non_null)
    null_pct = round((null_count / total * 100) if total else 0.0, 2)
    unique_count = len(set(non_null))

    base = {
        "name": name,
        "null_count": null_count,
        "null_pct": null_pct,
        "unique_count": unique_count,
    }
    if not non_null:
        return {**base, "inferred_type": "empty"}

    sample = non_null[:250]

    # 1. Datetime check (>= 80% match)
    parsed_dates = [_parse_date(v) for v in sample]
    valid_dates = [d for d in parsed_dates if d is not None]
    if len(valid_dates) / len(sample) >= 0.80:
        all_dates = sorted(d for v in non_null if (d := _parse_date(v)) is not None)
        span_days = (all_dates[-1] - all_dates[0]).days if len(all_dates) > 1 else 0
        granularity = "month" if span_days > 180 else ("week" if span_days > 45 else "day")
        return {
            **base,
            "inferred_type": "datetime",
            "granularity": granularity,
            "min": all_dates[0].strftime("%Y-%m-%d"),
            "max": all_dates[-1].strftime("%Y-%m-%d"),
        }

    # 2. Numeric vs Identifier check (>= 85% match)
    parsed_nums = [_parse_float(v) for v in sample]
    valid_nums = [n for n in parsed_nums if n is not None]
    if len(valid_nums) / len(sample) >= 0.85:
        all_nums = sorted(n for v in non_null if (n := _parse_float(v)) is not None)
        is_all_int = all(n.is_integer() for n in all_nums)
        unique_ratio = unique_count / len(all_nums)
        norm_name = _normalize(name)
        # Name hints win even when a few values are malformed (e.g. Excel "E-5" corruption).
        looks_like_id = any(norm_name.endswith(h) for h in ID_HINTS) or (
            is_all_int and unique_ratio > 0.95
        )
        if looks_like_id and unique_count > 20:
            return {**base, "inferred_type": "identifier"}

        q1 = _percentile(all_nums, 0.25)
        q3 = _percentile(all_nums, 0.75)
        iqr = q3 - q1
        low, high = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        outliers = sum(1 for n in all_nums if n < low or n > high)

        return {
            **base,
            "inferred_type": "numeric",
            "min": round(all_nums[0], 4),
            "max": round(all_nums[-1], 4),
            "mean": round(statistics.fmean(all_nums), 4),
            "median": round(statistics.median(all_nums), 4),
            "p95": round(_percentile(all_nums, 0.95), 4),
            "outliers_iqr": outliers,
        }

    # 3. Categorical vs Text
    if unique_count <= 50 or (unique_count / len(non_null) <= 0.05 and unique_count <= 100):
        counts = Counter(non_null)
        top = [
            {"value": k, "count": c, "pct": round(c / len(non_null) * 100, 2)}
            for k, c in counts.most_common(10)
        ]
        return {**base, "inferred_type": "categorical", "top_values": top}

    return {**base, "inferred_type": "text"}


def _bucket_date(dt: datetime, granularity: str) -> str:
    if granularity == "month":
        return dt.strftime("%Y-%m")
    if granularity == "week":
        iso = dt.isocalendar()
        return f"{iso.year}-W{iso.week:02d}"
    return dt.strftime("%Y-%m-%d")


def _build_charts(rows: list[dict[str, str]], col_profiles: list[dict[str, Any]]) -> list[dict[str, Any]]:
    charts: list[dict[str, Any]] = []
    dt_cols = [c for c in col_profiles if c["inferred_type"] == "datetime"]
    num_cols = [c for c in col_profiles if c["inferred_type"] == "numeric"]
    cat_cols = [c for c in col_profiles if c["inferred_type"] == "categorical" and c["unique_count"] >= 2]

    primary_num = next((c["name"] for c in num_cols if _is_measure(c["name"])), None)

    # Chart 1: Time Series
    if dt_cols:
        dt_col = dt_cols[0]
        gran = dt_col["granularity"]
        agg: dict[str, float] = defaultdict(float)
        for r in rows:
            d = _parse_date(r.get(dt_col["name"], ""))
            if not d:
                continue
            key = _bucket_date(d, gran)
            if primary_num:
                val = _parse_float(r.get(primary_num, ""))
                if val is not None:
                    agg[key] += val
            else:
                agg[key] += 1.0
        labels = sorted(agg.keys())
        charts.append({
            "id": "time_series",
            "type": "line",
            "title": f"{primary_num or 'Registros'} por {'mes' if gran == 'month' else 'semana' if gran == 'week' else 'día'} ({dt_col['name']})",
            "labels": labels,
            "values": [round(agg[k], 2) for k in labels],
            "metric": primary_num or "count",
            "source": {
                "kind": "timeseries",
                "column": dt_col["name"],
                "granularity": gran,
                "metric": primary_num,
            },
        })

    # Chart 2: Top Categories (Horizontal Bar), prefer the richest categorical
    if cat_cols:
        cat_col = max(cat_cols, key=lambda c: c["unique_count"])
        agg_cat: dict[str, float] = defaultdict(float)
        for r in rows:
            k = (r.get(cat_col["name"]) or "").strip()
            if not k:
                continue
            if primary_num:
                val = _parse_float(r.get(primary_num, ""))
                if val is not None:
                    agg_cat[k] += val
            else:
                agg_cat[k] += 1.0
        ranked = sorted(agg_cat.items(), key=lambda x: x[1], reverse=True)
        top10 = ranked[:10]
        scope = f" (10 de {len(ranked)})" if len(ranked) > 10 else ""
        charts.append({
            "id": "top_categories",
            "type": "horizontal_bar",
            "title": f"Top {cat_col['name']}{scope}",
            "labels": [k for k, _ in top10],
            "values": [round(v, 2) for _, v in top10],
            "metric": primary_num or "frecuencia",
            "source": {
                "kind": "category",
                "column": cat_col["name"],
                "metric": primary_num,
                "limit": 10,
            },
        })

    # Chart 3: Numeric Distribution (Histogram), skip binary flag columns
    dist_cols = [c for c in num_cols if c["unique_count"] > 2] or num_cols
    if dist_cols:
        target = dist_cols[0]
        vals = sorted(v for r in rows if (v := _parse_float(r.get(target["name"], ""))) is not None)
        if len(vals) >= 5:
            lo, hi = _percentile(vals, 0.01), _percentile(vals, 0.99)
            if hi <= lo:
                lo, hi = vals[0], vals[-1]
            bins = 15
            step = (hi - lo) / bins if hi > lo else 1.0
            counts = [0] * bins
            for v in vals:
                if v < lo or v > hi:
                    continue
                idx = min(int((v - lo) / step), bins - 1)
                counts[idx] += 1
            labels = [f"{round(lo + i * step, 1)}–{round(lo + (i + 1) * step, 1)}" for i in range(bins)]
            charts.append({
                "id": "distribution",
                "type": "bar",
                "title": f"Distribución de {target['name']} (P1–P99)",
                "labels": labels,
                "values": counts,
                "metric": "frecuencia",
                "source": {
                    "kind": "histogram",
                    "column": target["name"],
                    "lo": round(lo, 4),
                    "hi": round(hi, 4),
                    "bins": bins,
                },
            })

    # Chart 4: Composition (Doughnut for low-cardinality categorical)
    low_card = [c for c in cat_cols if 2 <= c["unique_count"] <= 7]
    comp_col = low_card[1] if len(low_card) > 1 else (low_card[0] if low_card and not cat_cols else None)
    if comp_col is None and len(cat_cols) > 1:
        comp_col = cat_cols[1]
    if comp_col:
        counts = Counter((r.get(comp_col["name"]) or "").strip() for r in rows if (r.get(comp_col["name"]) or "").strip())
        top = counts.most_common(7)
        charts.append({
            "id": "composition",
            "type": "doughnut" if len(top) <= 7 else "horizontal_bar",
            "title": f"Composición por {comp_col['name']}",
            "labels": [k for k, _ in top],
            "values": [v for _, v in top],
            "metric": "registros",
            "source": {
                "kind": "composition",
                "column": comp_col["name"],
                "limit": 7,
            },
        })

    # Chart 5: Bivariate Scatter (2 non-binary numeric columns, max 1200 sampled points)
    scatter_cols = [c for c in num_cols if c["unique_count"] > 5]
    if len(scatter_cols) >= 2:
        x_col, y_col = scatter_cols[0]["name"], scatter_cols[1]["name"]
        pairs = []
        for r in rows:
            xv = _parse_float(r.get(x_col, ""))
            yv = _parse_float(r.get(y_col, ""))
            if xv is not None and yv is not None:
                pairs.append({"x": round(xv, 4), "y": round(yv, 4)})
        if len(pairs) > 1200:
            stride = max(1, len(pairs) // 1200)
            pairs = pairs[::stride][:1200]
        if pairs:
            charts.append({
                "id": "scatter",
                "type": "scatter",
                "title": f"{y_col} vs {x_col}",
                "x_label": x_col,
                "y_label": y_col,
                "points": pairs,
                "source": {
                    "kind": "scatter",
                    "x": x_col,
                    "y": y_col,
                    "limit": 1200,
                },
            })

    return charts[:6]


def profile_csv(csv_path: str | Path) -> dict[str, Any]:
    path = Path(csv_path)
    raw_text = path.read_text(encoding="utf-8-sig", errors="replace")
    sample_lines = "\n".join(raw_text.splitlines()[:20])
    try:
        dialect = csv.Sniffer().sniff(sample_lines, delimiters=",;\t|")
        delimiter = dialect.delimiter
    except csv.Error:
        delimiter = ","

    reader = csv.DictReader(raw_text.splitlines(), delimiter=delimiter)
    fieldnames = reader.fieldnames or []
    rows = list(reader)

    seen_hashes: set[tuple[str, ...]] = set()
    duplicates = 0
    for r in rows:
        sig = tuple(r.get(f, "") for f in fieldnames)
        if sig in seen_hashes:
            duplicates += 1
        else:
            seen_hashes.add(sig)

    col_profiles = [_infer_column(col, [r.get(col, "") for r in rows]) for col in fieldnames]
    avg_null = round(statistics.fmean([c["null_pct"] for c in col_profiles]), 2) if col_profiles else 0.0
    total_outliers = sum(
        c.get("outliers_iqr", 0) for c in col_profiles
        if c["inferred_type"] == "numeric" and c["unique_count"] > 5
    )

    kpis = [
        {"label": "Filas analizadas", "value": f"{len(rows):,}"},
        {"label": "Columnas", "value": str(len(fieldnames))},
        {"label": "Completitud global", "value": f"{round(100 - avg_null, 1)}%"},
        {"label": "Duplicados / Outliers", "value": f"{duplicates:,} / {total_outliers:,}"},
    ]

    return {
        "meta": {
            "filename": path.name,
            "row_count": len(rows),
            "col_count": len(fieldnames),
            "duplicate_rows": duplicates,
            "delimiter": delimiter,
        },
        "kpis": kpis,
        "columns": col_profiles,
        "charts": _build_charts(rows, col_profiles),
    }


if __name__ == "__main__":
    import json
    import sys

    if len(sys.argv) < 2:
        print("Uso: python src/profiler.py <archivo.csv>")
        sys.exit(1)
    print(json.dumps(profile_csv(sys.argv[1]), indent=2, ensure_ascii=False))
