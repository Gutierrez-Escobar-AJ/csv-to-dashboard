"""
src/builder.py
Builds a standalone, zero-dependency single-file HTML dashboard from a profile report.
"""

from __future__ import annotations

import argparse
import csv
import html
import json
from pathlib import Path
from typing import Any

THEMES: dict[str, dict[str, str]] = {
    "swiss-light": {
        "bg": "#f6f7f9",
        "surface": "#ffffff",
        "border": "#e2e6ec",
        "text": "#0f172a",
        "muted": "#64748b",
        "accent": "#0f172a",
        "palette": '["#0f172a","#2563eb","#0d9488","#d97706","#dc2626","#7c3aed","#475569"]',
    },
    "obsidian-bi": {
        "bg": "#0b0f17",
        "surface": "#131a26",
        "border": "#222d40",
        "text": "#f1f5f9",
        "muted": "#94a3b8",
        "accent": "#38bdf8",
        "palette": '["#38bdf8","#34d399","#fbbf24","#f87171","#a78bfa","#2dd4bf","#94a3b8"]',
    },
    "ft-editorial": {
        "bg": "#fff1e5",
        "surface": "#fff9f5",
        "border": "#e6d2c1",
        "text": "#1f1610",
        "muted": "#6e5a4f",
        "accent": "#990f3d",
        "palette": '["#990f3d","#0d7680","#0f5499","#c25900","#5c6b73","#7a3e65","#a67c52"]',
    },
}

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>__TITLE__ — Panel de datos</title>
  <style>
    :root {
      --bg: __BG__;
      --surface: __SURFACE__;
      --border: __BORDER__;
      --text: __TEXT__;
      --muted: __MUTED__;
      --accent: __ACCENT__;

      --font-display: "Iowan Old Style", "Palatino Linotype", "Book Antiqua", Palatino, Charter, Georgia, serif;
      --font-ui: ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;

      --radius-lg: 18px;
      --radius-md: 12px;
      --radius-sm: 9px;

      --shadow-card: 0 1px 2px rgba(15, 23, 42, .04), 0 18px 40px -32px rgba(15, 23, 42, .45);
      --shadow-bar: 0 10px 30px -22px rgba(15, 23, 42, .5);

      --tint: rgba(15, 23, 42, .06);
      --tint: color-mix(in srgb, var(--accent) 7%, transparent);
      --tint-strong: rgba(15, 23, 42, .12);
      --tint-strong: color-mix(in srgb, var(--accent) 14%, transparent);
      --focus: rgba(15, 23, 42, .45);
      --focus: color-mix(in srgb, var(--accent) 45%, transparent);
    }

    * { box-sizing: border-box; }

    html { -webkit-text-size-adjust: 100%; }

    body {
      margin: 0;
      padding: clamp(20px, 4vw, 52px) clamp(16px, 3.5vw, 40px) 72px;
      background: var(--bg);
      color: var(--text);
      font-family: var(--font-ui);
      font-size: 16px;
      line-height: 1.5;
      -webkit-font-smoothing: antialiased;
      transition: background-color .2s ease, color .2s ease;
    }

    ::selection { background: var(--tint-strong); }

    .wrap { max-width: 1200px; margin: 0 auto; }

    .masthead {
      display: grid;
      grid-template-columns: minmax(0, 1fr) auto;
      align-items: end;
      gap: 24px 40px;
      padding-bottom: 28px;
      margin-bottom: 28px;
      border-bottom: 1px solid var(--border);
    }

    .title-group { display: grid; gap: 12px; min-width: 0; }

    .title-group h1 {
      margin: 0;
      max-width: 22ch;
      font-family: var(--font-display);
      font-size: clamp(2rem, 1.3rem + 2.6vw, 3.05rem);
      font-weight: 600;
      line-height: 1.06;
      letter-spacing: -.018em;
      text-wrap: balance;
    }

    .dek {
      margin: 0;
      max-width: 54ch;
      color: var(--muted);
      font-size: .95rem;
      line-height: 1.55;
      font-variant-numeric: tabular-nums;
      text-wrap: pretty;
    }

    .controls {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 2px;
      justify-self: end;
      padding: 5px;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius-md);
      box-shadow: var(--shadow-bar);
    }

    .control-label {
      padding: 0 9px 0 11px;
      color: var(--muted);
      font-size: .78rem;
      font-weight: 500;
    }

    .filters {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 4px 2px;
      margin-bottom: 18px;
      padding: 8px 10px;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius-md);
      box-shadow: var(--shadow-bar);
    }

    .filters[hidden] { display: none; }

    .filter-badge {
      margin-left: auto;
      padding: 0 6px;
      color: var(--muted);
      font-size: .78rem;
      font-weight: 500;
      font-variant-numeric: tabular-nums;
    }

    .select-wrap { position: relative; display: inline-flex; }

    .select-wrap::after {
      content: "";
      position: absolute;
      top: 50%;
      right: 13px;
      width: 6px;
      height: 6px;
      margin-top: -5px;
      border-right: 1.5px solid var(--muted);
      border-bottom: 1.5px solid var(--muted);
      transform: rotate(45deg);
      pointer-events: none;
    }

    select {
      appearance: none;
      -webkit-appearance: none;
      height: 36px;
      padding: 0 34px 0 10px;
      border: 0;
      border-radius: var(--radius-sm);
      background-color: var(--surface);
      color: var(--text);
      font: inherit;
      font-size: .84rem;
      font-weight: 500;
      cursor: pointer;
      transition: background-color .15s ease;
    }

    option { background: var(--surface); color: var(--text); }

    select:hover { background-color: var(--tint); }

    .ctrl-btn {
      height: 36px;
      padding: 0 12px;
      border: 0;
      border-radius: var(--radius-sm);
      background: transparent;
      color: var(--text);
      font: inherit;
      font-size: .84rem;
      font-weight: 500;
      cursor: pointer;
      transition: background-color .15s ease, color .15s ease;
    }

    button.ctrl-btn:hover { background: var(--tint); }

    button.ctrl-btn.active {
      background: var(--accent);
      color: var(--bg);
    }

    .controls .rule {
      width: 1px;
      height: 20px;
      margin: 0 3px;
      background: var(--border);
    }

    :where(select, button, a):focus-visible {
      outline: 2px solid var(--focus);
      outline-offset: 2px;
    }

    .slide-bar {
      display: none;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
      position: sticky;
      top: 16px;
      z-index: 30;
      margin: 0 0 20px;
      padding: 8px 8px 8px 18px;
      background: var(--surface);
      background: color-mix(in srgb, var(--surface) 90%, transparent);
      border: 1px solid var(--border);
      border-radius: var(--radius-md);
      box-shadow: var(--shadow-bar);
      backdrop-filter: blur(14px);
    }

    body.slide-mode .slide-bar { display: flex; }
    body.slide-mode .section-block { display: none; }
    body.slide-mode .section-block.active-slide { display: block; }

    #slide-title {
      font-family: var(--font-display);
      font-size: 1.05rem;
      font-weight: 600;
      letter-spacing: -.01em;
    }

    .slide-nav { display: flex; align-items: center; gap: 6px; }

    .slide-nav .ctrl-btn {
      border: 1px solid var(--border);
      background: var(--surface);
    }

    .slide-nav .ctrl-btn:hover { background: var(--tint); }

    .slide-counter {
      padding: 0 10px;
      color: var(--muted);
      font-size: .8rem;
      font-variant-numeric: tabular-nums;
    }

    .kpis {
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      margin: 0 0 28px;
      overflow: hidden;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius-lg);
      box-shadow: var(--shadow-card);
    }

    .kpi {
      padding: 22px 24px 24px;
      border-left: 1px solid var(--border);
    }

    .kpi:first-child { border-left: 0; }

    .kpi-label {
      color: var(--muted);
      font-size: .8rem;
      font-weight: 500;
    }

    .kpi-value {
      margin-top: 6px;
      font-family: var(--font-display);
      font-size: clamp(1.75rem, 1.2rem + 1.5vw, 2.35rem);
      font-weight: 600;
      line-height: 1.05;
      letter-spacing: -.015em;
      font-variant-numeric: lining-nums tabular-nums;
    }

    .grid {
      display: grid;
      grid-template-columns: repeat(12, minmax(0, 1fr));
      gap: 20px;
      margin-bottom: 32px;
    }

    .card {
      grid-column: span 6;
      display: flex;
      flex-direction: column;
      gap: 14px;
      padding: 22px 22px 18px;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius-lg);
      box-shadow: var(--shadow-card);
    }

    .card:only-child,
    .card:nth-child(odd):last-child { grid-column: span 12; }

    .card-title {
      font-family: var(--font-display);
      font-size: 1.12rem;
      font-weight: 600;
      line-height: 1.25;
      letter-spacing: -.012em;
    }

    canvas.chart-canvas {
      display: block;
      width: 100%;
      height: 296px;
      cursor: crosshair;
    }

    .tooltip {
      position: fixed;
      z-index: 60;
      max-width: 320px;
      padding: 8px 11px;
      background: var(--text);
      color: var(--bg);
      border-radius: 8px;
      box-shadow: 0 16px 32px -16px rgba(2, 6, 23, .55);
      font-size: .8rem;
      font-variant-numeric: tabular-nums;
      line-height: 1.35;
      white-space: nowrap;
      opacity: 0;
      pointer-events: none;
      transition: opacity .12s ease;
    }

    .schema-box {
      padding: 24px;
      overflow-x: auto;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius-lg);
      box-shadow: var(--shadow-card);
    }

    .schema-box h2 {
      margin: 0 0 14px;
      font-family: var(--font-display);
      font-size: 1.15rem;
      font-weight: 600;
      letter-spacing: -.01em;
    }

    table {
      width: 100%;
      border-collapse: collapse;
      font-size: .86rem;
    }

    th, td {
      padding: 11px 12px;
      text-align: left;
      vertical-align: top;
      border-bottom: 1px solid var(--border);
    }

    thead th {
      color: var(--muted);
      font-size: .78rem;
      font-weight: 600;
      white-space: nowrap;
    }

    tbody tr:last-child td { border-bottom: 0; }
    tbody tr:hover td { background: var(--tint); }

    .pill {
      display: inline-block;
      padding: 2px 8px;
      border-radius: 999px;
      background: var(--tint-strong);
      color: var(--accent);
      font-size: .74rem;
      font-weight: 600;
      letter-spacing: .01em;
      white-space: nowrap;
    }

    @media (max-width: 900px) {
      .masthead {
        grid-template-columns: minmax(0, 1fr);
        align-items: start;
      }
      .title-group h1 { max-width: none; }
      .controls { justify-self: stretch; }
    }

    @media (max-width: 860px) {
      .card,
      .card:only-child,
      .card:nth-child(odd):last-child { grid-column: span 12; }
      canvas.chart-canvas { height: 260px; }
    }

    @media (max-width: 720px) {
      .kpis { grid-template-columns: repeat(2, minmax(0, 1fr)); }
      .kpi { border-left: 1px solid var(--border); }
      .kpi:nth-child(odd) { border-left: 0; }
      .kpi:nth-child(n+3) { border-top: 1px solid var(--border); }

      .control-label { display: none; }
      .controls {
        display: grid;
        grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
        gap: 4px;
        padding: 6px;
      }
      .select-wrap { grid-column: 1 / -1; width: 100%; }
      select { width: 100%; padding-right: 30px; }
      .controls .rule { display: none; }
      .ctrl-btn { width: 100%; }
    }

    @media (prefers-reduced-motion: reduce) {
      *, *::before, *::after {
        transition-duration: .001ms !important;
        animation-duration: .001ms !important;
      }
    }

    @media print {
      @page { margin: 12mm; }

      body { padding: 0; background: #fff; color: #000; }
      .controls, .slide-bar, .tooltip { display: none !important; }
      body.slide-mode .section-block { display: block !important; }

      .masthead {
        padding-bottom: 16px;
        margin-bottom: 20px;
        border-color: #d9d9d9;
      }
      .title-group h1 { font-size: 26pt; }
      .dek { color: #555; font-size: 10pt; }

      .kpis {
        grid-template-columns: repeat(2, minmax(0, 1fr));
        border-color: #d9d9d9;
        box-shadow: none;
      }
      .kpi { border-color: #d9d9d9; }
      .kpi:nth-child(odd) { border-left: 0; }
      .kpi:nth-child(n+3) { border-top: 1px solid #d9d9d9; }
      .kpi-value { font-size: 20pt; }

      .grid { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px; }
      .card,
      .card:only-child,
      .card:nth-child(odd):last-child {
        grid-column: span 1 !important;
        border-color: #d9d9d9;
        box-shadow: none;
        break-inside: avoid;
      }
      .card:only-child,
      .card:nth-child(odd):last-child { grid-column: span 2 !important; }
      canvas.chart-canvas { height: 225px; }

      .schema-box {
        overflow: visible;
        border-color: #d9d9d9;
        box-shadow: none;
      }
      table { font-size: 8.5pt; }
      thead { display: table-header-group; }
    }
  </style>
</head>
<body>
  <div class="wrap">
    <header class="masthead">
      <div class="title-group">
        <h1>__TITLE__</h1>
        <p class="dek">__DEK__</p>
      </div>
      <div class="controls" role="group" aria-label="Controles del panel">
        <label class="control-label" for="theme-select">Tema</label>
        <span class="select-wrap">
          <select id="theme-select" aria-label="Tema visual">
            <option value="swiss-light">Swiss Light</option>
            <option value="obsidian-bi">Obsidian BI</option>
            <option value="ft-editorial">FT Editorial</option>
          </select>
        </span>
        <span class="rule" aria-hidden="true"></span>
        <button type="button" class="ctrl-btn" id="mode-toggle">Modo presentación</button>
        <button type="button" class="ctrl-btn" id="print-btn">Imprimir / PDF</button>
      </div>
    </header>

    <div class="slide-bar" id="slide-bar">
      <strong id="slide-title">Sección</strong>
      <div class="slide-nav">
        <button type="button" class="ctrl-btn" id="prev-slide">← Anterior</button>
        <span class="slide-counter" id="slide-counter">1 / 3</span>
        <button type="button" class="ctrl-btn" id="next-slide">Siguiente →</button>
      </div>
    </div>

    <section class="filters" id="filters" hidden aria-label="Filtros de datos"></section>

    <section class="section-block active-slide" data-slide-title="1. Resumen y KPIs">
      <section class="kpis" id="kpis"></section>
    </section>

    <section class="section-block" data-slide-title="2. Gráficos analíticos">
      <section class="grid" id="charts"></section>
    </section>

    <section class="section-block" data-slide-title="3. Perfil de columnas">
      <section class="schema-box">
        <h2>Perfil de columnas</h2>
        <table>
          <thead>
            <tr>
              <th>Columna</th>
              <th>Tipo</th>
              <th>Nulos %</th>
              <th>Únicos</th>
              <th>Resumen estadístico</th>
            </tr>
          </thead>
          <tbody id="schema-body"></tbody>
        </table>
      </section>
    </section>
  </div>
  <div class="tooltip" id="tooltip"></div>

  <script id="profile-data" type="application/json">__PROFILE_JSON__</script>
  <script id="themes-data" type="application/json">__THEMES_JSON__</script>
  <script id="rows-data" type="application/json">__ROWS_JSON__</script>
  <script id="filters-data" type="application/json">__FILTERS_JSON__</script>
  <script>
    const THEMES_MAP = JSON.parse(document.getElementById("themes-data").textContent);
    const profile = JSON.parse(document.getElementById("profile-data").textContent);
    const RAW = JSON.parse(document.getElementById("rows-data").textContent || "{}");
    const FILTER_COLS = JSON.parse(document.getElementById("filters-data").textContent || "[]");
    const rowsTable = RAW.rows || [];
    const colIndex = Object.fromEntries((RAW.cols || []).map((c, i) => [c, i]));
    let activeCharts = profile.charts || [];
    let shownRows = null;
    const tooltipEl = document.getElementById("tooltip");
    const hitTargetsByChart = new Map();

    let currentTheme = "__INITIAL_THEME__";
    let palette = THEMES_MAP[currentTheme]?.palette || __PALETTE__;
    let slideMode = false;
    let slideIdx = 0;
    const slides = Array.from(document.querySelectorAll(".section-block"));

    function getCss(name) {
      return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
    }

    function fmtNum(n) {
      if (typeof n !== "number" || !Number.isFinite(n)) return String(n);
      if (Math.abs(n) >= 1e6) return (n / 1e6).toFixed(1) + "M";
      if (Math.abs(n) >= 1e3) return (n / 1e3).toFixed(1) + "k";
      return Number.isInteger(n) ? String(n) : n.toFixed(1);
    }

    function showTooltip(clientX, clientY, text) {
      tooltipEl.textContent = text;
      tooltipEl.style.opacity = "1";
      const offset = 12;
      const rect = tooltipEl.getBoundingClientRect();
      let left = clientX + offset;
      let top = clientY + offset;
      if (left + rect.width > window.innerWidth - 8) left = clientX - rect.width - offset;
      if (top + rect.height > window.innerHeight - 8) top = clientY - rect.height - offset;
      tooltipEl.style.left = `${Math.max(8, left)}px`;
      tooltipEl.style.top = `${Math.max(8, top)}px`;
    }

    function hideTooltip() {
      tooltipEl.style.opacity = "0";
    }

    function applyTheme(themeName) {
      const cfg = THEMES_MAP[themeName] || THEMES_MAP["swiss-light"];
      currentTheme = themeName;
      palette = cfg.palette;
      const root = document.documentElement.style;
      root.setProperty("--bg", cfg.bg);
      root.setProperty("--surface", cfg.surface);
      root.setProperty("--border", cfg.border);
      root.setProperty("--text", cfg.text);
      root.setProperty("--muted", cfg.muted);
      root.setProperty("--accent", cfg.accent);
      const sel = document.getElementById("theme-select");
      if (sel && sel.value !== themeName) sel.value = themeName;
      renderCharts();
    }

    function syncSlideUi() {
      slides.forEach((el, idx) => {
        el.classList.toggle("active-slide", idx === slideIdx);
      });
      const activeEl = slides[slideIdx];
      document.getElementById("slide-title").textContent =
        activeEl?.dataset.slideTitle || `Sección ${slideIdx + 1}`;
      document.getElementById("slide-counter").textContent = `${slideIdx + 1} / ${slides.length}`;
      renderCharts();
    }

    function setSlideMode(enabled) {
      slideMode = enabled;
      document.body.classList.toggle("slide-mode", slideMode);
      const btn = document.getElementById("mode-toggle");
      btn.classList.toggle("active", slideMode);
      btn.textContent = slideMode ? "Salir de presentación" : "Modo presentación";
      if (slideMode) {
        slideIdx = 0;
        syncSlideUi();
      } else {
        renderCharts();
      }
    }

    function stepSlide(delta) {
      if (!slideMode) return;
      slideIdx = (slideIdx + delta + slides.length) % slides.length;
      syncSlideUi();
    }

    function renderKpis() {
      const el = document.getElementById("kpis");
      const total = rowsTable.length;
      const shown = shownRows === null ? total : shownRows;
      el.innerHTML = (profile.kpis || []).map(k => {
        const isRows = /^filas|^rows/i.test(k.label);
        const value = isRows && total ? String(shown) : k.value;
        return `
        <div class="kpi">
          <div class="kpi-label">${escapeHtml(k.label)}</div>
          <div class="kpi-value">${escapeHtml(String(value))}</div>
        </div>
      `;
      }).join("");
    }

    const round2 = n => Math.round(n * 100) / 100;
    const round1 = n => Number(n.toFixed(1));

    function toNum(v) {
      if (v === null || v === undefined || v === "") return null;
      const n = Number(v);
      return Number.isFinite(n) ? n : null;
    }

    function bucketOf(iso, gran) {
      if (typeof iso !== "string" || iso.length < 10) return null;
      const y = Number(iso.slice(0, 4));
      const m = Number(iso.slice(5, 7));
      const d = Number(iso.slice(8, 10));
      if (!y || !m || !d) return null;
      if (gran === "month") return `${iso.slice(0, 4)}-${iso.slice(5, 7)}`;
      if (gran === "week") {
        const t = Date.UTC(y, m - 1, d);
        const dow = (new Date(t).getUTCDay() + 6) % 7;
        const thu = new Date(t + (3 - dow) * 864e5);
        const jan1 = Date.UTC(thu.getUTCFullYear(), 0, 1);
        const week = 1 + Math.floor((thu.getTime() - jan1) / 6.048e8);
        return `${thu.getUTCFullYear()}-W${String(week).padStart(2, "0")}`;
      }
      return iso.slice(0, 10);
    }

    function groupRows(rows, column, metric) {
      const idx = colIndex[column];
      const agg = new Map();
      rows.forEach(r => {
        const key = (r[idx] || "").trim();
        if (!key) return;
        let v = 1;
        if (metric) {
          const n = toNum(r[colIndex[metric]]);
          if (n === null) return;
          v = n;
        }
        agg.set(key, (agg.get(key) || 0) + v);
      });
      return agg;
    }

    function chartFromSource(chart, rows) {
      const src = chart.source;
      if (!src) return chart;

      if (src.kind === "timeseries") {
        const agg = new Map();
        rows.forEach(r => {
          const key = bucketOf(r[colIndex[src.column]], src.granularity);
          if (!key) return;
          let v = 1;
          if (src.metric) {
            const n = toNum(r[colIndex[src.metric]]);
            if (n === null) return;
            v = n;
          }
          agg.set(key, (agg.get(key) || 0) + v);
        });
        const labels = [...agg.keys()].sort();
        return { ...chart, labels, values: labels.map(k => round2(agg.get(k))) };
      }

      if (src.kind === "category") {
        const ranked = [...groupRows(rows, src.column, src.metric).entries()]
          .sort((a, b) => b[1] - a[1])
          .slice(0, src.limit || 10);
        return { ...chart, labels: ranked.map(e => e[0]), values: ranked.map(e => round2(e[1])) };
      }

      if (src.kind === "histogram") {
        const bins = src.bins || 15;
        const step = src.hi > src.lo ? (src.hi - src.lo) / bins : 1;
        const counts = new Array(bins).fill(0);
        rows.forEach(r => {
          const v = toNum(r[colIndex[src.column]]);
          if (v === null || v < src.lo || v > src.hi) return;
          counts[Math.min(Math.floor((v - src.lo) / step), bins - 1)] += 1;
        });
        const labels = counts.map((_, i) => `${round1(src.lo + i * step)}–${round1(src.lo + (i + 1) * step)}`);
        return { ...chart, labels, values: counts };
      }

      if (src.kind === "composition") {
        const ranked = [...groupRows(rows, src.column, null).entries()]
          .sort((a, b) => b[1] - a[1])
          .slice(0, src.limit || 7);
        return { ...chart, labels: ranked.map(e => e[0]), values: ranked.map(e => e[1]) };
      }

      if (src.kind === "scatter") {
        const pts = [];
        rows.forEach(r => {
          const x = toNum(r[colIndex[src.x]]);
          const y = toNum(r[colIndex[src.y]]);
          if (x !== null && y !== null) pts.push({ x, y });
        });
        const limit = src.limit || 1200;
        const stride = pts.length > limit ? Math.floor(pts.length / limit) : 1;
        const sampled = stride > 1 ? pts.filter((_, i) => i % stride === 0).slice(0, limit) : pts;
        return { ...chart, points: sampled };
      }

      return chart;
    }

    function filterState() {
      const state = {};
      FILTER_COLS.forEach(c => {
        const el = document.getElementById(`filter-${c}`);
        if (el && el.value) state[c] = el.value;
      });
      return state;
    }

    function visibleRows() {
      if (!rowsTable.length) return rowsTable;
      const state = filterState();
      const keys = Object.keys(state);
      if (!keys.length) return rowsTable;
      return rowsTable.filter(r => keys.every(k => (r[colIndex[k]] || "") === state[k]));
    }

    function labelOf(name) {
      return name.replace(/_/g, " ").replace(/^./, ch => ch.toUpperCase());
    }

    function renderFilters() {
      const host = document.getElementById("filters");
      if (!host || !FILTER_COLS.length || !rowsTable.length) return;
      host.innerHTML = FILTER_COLS.map(name => {
        const idx = colIndex[name];
        if (idx === undefined) return "";
        const vals = [...new Set(rowsTable.map(r => r[idx]).filter(v => v))]
          .sort((a, b) => String(a).localeCompare(String(b), "es"));
        const opts = vals.map(v => `<option value="${escapeHtml(String(v))}">${escapeHtml(String(v))}</option>`).join("");
        return `<label class="control-label" for="filter-${escapeHtml(name)}">${escapeHtml(labelOf(name))}</label>
          <span class="select-wrap">
            <select id="filter-${escapeHtml(name)}" data-filter="${escapeHtml(name)}" aria-label="Filtrar por ${escapeHtml(labelOf(name))}">
              <option value="">Todos</option>${opts}
            </select>
          </span>`;
      }).join("") + `<span class="filter-badge" id="filter-badge"></span>`;
      host.hidden = false;
      host.addEventListener("change", applyFilters);
    }

    function applyFilters() {
      const rows = visibleRows();
      shownRows = rows.length;
      activeCharts = (profile.charts || []).map(c => chartFromSource(c, rows));
      const badge = document.getElementById("filter-badge");
      if (badge) {
        const active = Object.keys(filterState()).length;
        badge.textContent = `${rows.length.toLocaleString()} de ${rowsTable.length.toLocaleString()} registros${active ? " · filtrado" : ""}`;
      }
      renderKpis();
      renderCharts();
    }

    function renderSchema() {
      const tbody = document.getElementById("schema-body");
      tbody.innerHTML = (profile.columns || []).map(c => {
        const stats = [];
        if (c.min !== undefined) stats.push(`min: ${c.min}`);
        if (c.max !== undefined) stats.push(`max: ${c.max}`);
        if (c.median !== undefined) stats.push(`mediana: ${c.median}`);
        if (c.granularity) stats.push(`gran: ${c.granularity}`);
        if (c.outliers_iqr) stats.push(`outliers: ${c.outliers_iqr}`);
        if (!stats.length && c.top_values && c.top_values.length) {
          stats.push(`top: ${c.top_values[0].value} (${c.top_values[0].pct}%)`);
        }
        return `
          <tr>
            <td><strong>${escapeHtml(c.name)}</strong></td>
            <td><span class="pill">${escapeHtml(c.inferred_type)}</span></td>
            <td>${c.null_pct}%</td>
            <td>${c.unique_count}</td>
            <td>${escapeHtml(stats.join(" · ") || "—")}</td>
          </tr>
        `;
      }).join("");
    }

    function prepCanvas(canvas) {
      const dpr = window.devicePixelRatio || 1;
      const rect = canvas.getBoundingClientRect();
      const w = Math.max(280, rect.width || 400);
      const h = rect.height || 296;
      canvas.width = Math.round(w * dpr);
      canvas.height = Math.round(h * dpr);
      const ctx = canvas.getContext("2d");
      ctx.scale(dpr, dpr);
      return { ctx, w, h };
    }

    function drawLine(ctx, w, h, chart) {
      const pad = { top: 16, right: 32, bottom: 38, left: 56 };
      const pw = w - pad.left - pad.right;
      const ph = h - pad.top - pad.bottom;
      const vals = chart.values || [];
      if (!vals.length) return [];
      const maxV = Math.max(...vals, 0) || 1;
      const minV = Math.min(...vals, 0);
      const span = (maxV - minV) || 1;

      const muted = getCss("--muted");
      const border = getCss("--border");
      const color = palette[0];

      ctx.strokeStyle = border;
      ctx.lineWidth = 1;
      for (let i = 0; i <= 4; i++) {
        const y = pad.top + (ph * i) / 4;
        ctx.beginPath(); ctx.moveTo(pad.left, y); ctx.lineTo(w - pad.right, y); ctx.stroke();
        const labelVal = maxV - (span * i) / 4;
        ctx.fillStyle = muted; ctx.font = "11px sans-serif"; ctx.textAlign = "right";
        ctx.fillText(fmtNum(labelVal), pad.left - 8, y + 4);
      }

      const pts = vals.map((v, i) => {
        const x = pad.left + (vals.length === 1 ? pw / 2 : (i / (vals.length - 1)) * pw);
        const y = pad.top + ph - ((v - minV) / span) * ph;
        return [x, y];
      });

      ctx.beginPath();
      pts.forEach(([x, y], idx) => idx === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y));
      ctx.lineTo(pts[pts.length - 1][0], pad.top + ph);
      ctx.lineTo(pts[0][0], pad.top + ph);
      ctx.closePath();
      ctx.fillStyle = color + "24";
      ctx.fill();

      ctx.beginPath();
      pts.forEach(([x, y], idx) => idx === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y));
      ctx.strokeStyle = color; ctx.lineWidth = 2; ctx.stroke();

      const targets = [];
      pts.forEach(([x, y], i) => {
        ctx.beginPath();
        ctx.arc(x, y, 3.5, 0, Math.PI * 2);
        ctx.fillStyle = color;
        ctx.fill();
        targets.push({
          kind: "point",
          x, y, r: 10,
          label: `${chart.labels[i]}: ${Number(vals[i]).toLocaleString()}`
        });
      });

      ctx.fillStyle = muted; ctx.font = "11px sans-serif";
      const maxTicks = Math.max(2, Math.floor(pw / 85));
      const step = Math.max(1, Math.ceil(chart.labels.length / maxTicks));
      chart.labels.forEach((lbl, i) => {
        if (i % step === 0 || i === chart.labels.length - 1) {
          const x = pts[i][0];
          if (i === 0) ctx.textAlign = "left";
          else if (i === chart.labels.length - 1) ctx.textAlign = "right";
          else ctx.textAlign = "center";
          ctx.fillText(String(lbl), x, h - 10);
        }
      });

      return targets;
    }

    function drawBar(ctx, w, h, chart, horizontal) {
      const vals = chart.values || [];
      const labels = chart.labels || [];
      if (!vals.length) return [];
      const maxV = Math.max(...vals, 0) || 1;
      const muted = getCss("--muted");
      const text = getCss("--text");
      const border = getCss("--border");
      const targets = [];

      if (!horizontal) {
        const pad = { top: 16, right: 24, bottom: 44, left: 52 };
        const pw = w - pad.left - pad.right;
        const ph = h - pad.top - pad.bottom;
        const barW = Math.max(4, (pw / vals.length) * 0.72);
        const gap = pw / vals.length;

        ctx.strokeStyle = border;
        ctx.lineWidth = 1;
        for (let g = 0; g <= 3; g++) {
          const y = pad.top + (ph * g) / 3;
          ctx.beginPath(); ctx.moveTo(pad.left, y); ctx.lineTo(w - pad.right, y); ctx.stroke();
          ctx.fillStyle = muted; ctx.font = "10px sans-serif"; ctx.textAlign = "right";
          ctx.fillText(fmtNum(maxV - (maxV * g) / 3), pad.left - 6, y + 3);
        }

        const maxLabels = Math.max(2, Math.floor(pw / 75));
        const step = Math.max(1, Math.ceil(labels.length / maxLabels));

        vals.forEach((v, i) => {
          const bh = (v / maxV) * ph;
          const x = pad.left + i * gap + (gap - barW) / 2;
          const y = pad.top + ph - bh;
          ctx.fillStyle = palette[i % palette.length];
          ctx.fillRect(x, y, barW, bh);

          targets.push({
            kind: "rect",
            x, y, w: barW, h: bh,
            label: `${labels[i]}: ${Number(v).toLocaleString()}`
          });

          if (i % step === 0 || i === labels.length - 1) {
            ctx.fillStyle = muted; ctx.font = "10px sans-serif";
            const cx = x + barW / 2;
            if (i === 0) ctx.textAlign = "left";
            else if (i === labels.length - 1) ctx.textAlign = "right";
            else ctx.textAlign = "center";
            const rawLbl = String(labels[i]);
            const shortLbl = rawLbl.length > 13 ? rawLbl.slice(0, 12) + "…" : rawLbl;
            ctx.fillText(shortLbl, cx, h - 12);
          }
        });
      } else {
        const pad = { top: 10, right: 24, bottom: 18, left: 115 };
        const pw = w - pad.left - pad.right;
        const ph = h - pad.top - pad.bottom;
        const rowH = ph / vals.length;
        const barH = Math.max(6, rowH * 0.65);

        vals.forEach((v, i) => {
          const bw = (v / maxV) * pw;
          const y = pad.top + i * rowH + (rowH - barH) / 2;
          ctx.fillStyle = palette[i % palette.length];
          ctx.fillRect(pad.left, y, bw, barH);

          targets.push({
            kind: "rect",
            x: pad.left, y, w: bw, h: barH,
            label: `${labels[i]}: ${Number(v).toLocaleString()}`
          });

          ctx.fillStyle = text; ctx.font = "11px sans-serif"; ctx.textAlign = "right";
          const rawLbl = String(labels[i]);
          ctx.fillText(rawLbl.length > 18 ? rawLbl.slice(0, 17) + "…" : rawLbl, pad.left - 8, y + barH / 2 + 4);
        });
      }
      return targets;
    }

    function drawDoughnut(ctx, w, h, chart) {
      const vals = chart.values || [];
      const total = vals.reduce((a, b) => a + b, 0) || 1;
      const cx = w * 0.34;
      const cy = h / 2;
      const r = Math.min(cx - 16, cy - 16);
      const innerR = r * 0.55;
      let start = -Math.PI / 2;
      const text = getCss("--text");
      const targets = [];

      vals.forEach((v, i) => {
        const slice = (v / total) * Math.PI * 2;
        const end = start + slice;
        ctx.beginPath();
        ctx.moveTo(cx, cy);
        ctx.arc(cx, cy, r, start, end);
        ctx.closePath();
        ctx.fillStyle = palette[i % palette.length];
        ctx.fill();

        const pct = ((v / total) * 100).toFixed(1);
        targets.push({
          kind: "arc",
          cx, cy, r, innerR, start, end,
          label: `${chart.labels[i]}: ${Number(v).toLocaleString()} (${pct}%)`
        });

        const ly = 26 + i * 24;
        if (ly < h - 10) {
          ctx.fillStyle = palette[i % palette.length];
          ctx.fillRect(w * 0.64, ly - 9, 10, 10);
          ctx.fillStyle = text; ctx.font = "11px sans-serif"; ctx.textAlign = "left";
          const rawLbl = String(chart.labels[i]);
          const shortLbl = rawLbl.length > 15 ? rawLbl.slice(0, 14) + "…" : rawLbl;
          ctx.fillText(`${shortLbl} (${pct}%)`, w * 0.64 + 16, ly);
        }
        start = end;
      });

      ctx.beginPath();
      ctx.arc(cx, cy, innerR, 0, Math.PI * 2);
      ctx.fillStyle = getCss("--surface");
      ctx.fill();
      return targets;
    }

    function drawScatter(ctx, w, h, chart) {
      const pts = chart.points || [];
      if (!pts.length) return [];
      const pad = { top: 16, right: 24, bottom: 38, left: 56 };
      const pw = w - pad.left - pad.right;
      const ph = h - pad.top - pad.bottom;
      const xs = pts.map(p => p.x);
      const ys = pts.map(p => p.y);
      const minX = Math.min(...xs), maxX = Math.max(...xs);
      const minY = Math.min(...ys), maxY = Math.max(...ys);
      const spanX = (maxX - minX) || 1;
      const spanY = (maxY - minY) || 1;

      const muted = getCss("--muted");
      const border = getCss("--border");

      ctx.strokeStyle = border;
      ctx.lineWidth = 1;
      for (let i = 0; i <= 4; i++) {
        const y = pad.top + (ph * i) / 4;
        ctx.beginPath(); ctx.moveTo(pad.left, y); ctx.lineTo(w - pad.right, y); ctx.stroke();
        ctx.fillStyle = muted; ctx.font = "10px sans-serif"; ctx.textAlign = "right";
        ctx.fillText(fmtNum(maxY - (spanY * i) / 4), pad.left - 8, y + 3);
      }
      for (let j = 0; j <= 4; j++) {
        const x = pad.left + (pw * j) / 4;
        ctx.beginPath(); ctx.moveTo(x, pad.top); ctx.lineTo(x, pad.top + ph); ctx.stroke();
        ctx.fillStyle = muted; ctx.font = "10px sans-serif";
        ctx.textAlign = j === 0 ? "left" : (j === 4 ? "right" : "center");
        ctx.fillText(fmtNum(minX + (spanX * j) / 4), x, h - 10);
      }

      const targets = [];
      ctx.fillStyle = palette[1] + "cc";
      pts.forEach(p => {
        const x = pad.left + ((p.x - minX) / spanX) * pw;
        const y = pad.top + ph - ((p.y - minY) / spanY) * ph;
        ctx.beginPath();
        ctx.arc(x, y, 4, 0, Math.PI * 2);
        ctx.fill();
        targets.push({
          kind: "point",
          x, y, r: 9,
          label: `${chart.x_label || "X"}: ${p.x} · ${chart.y_label || "Y"}: ${p.y}`
        });
      });
      return targets;
    }

    function attachHover(canvas, chartId) {
      canvas.onmousemove = (ev) => {
        const rect = canvas.getBoundingClientRect();
        const mx = ev.clientX - rect.left;
        const my = ev.clientY - rect.top;
        const targets = hitTargetsByChart.get(chartId) || [];

        for (let i = targets.length - 1; i >= 0; i--) {
          const t = targets[i];
          if (t.kind === "point") {
            if (Math.hypot(mx - t.x, my - t.y) <= t.r) {
              showTooltip(ev.clientX, ev.clientY, t.label);
              return;
            }
          } else if (t.kind === "rect") {
            if (mx >= t.x - 2 && mx <= t.x + t.w + 2 && my >= t.y - 2 && my <= t.y + t.h + 2) {
              showTooltip(ev.clientX, ev.clientY, t.label);
              return;
            }
          } else if (t.kind === "arc") {
            const dx = mx - t.cx;
            const dy = my - t.cy;
            const dist = Math.hypot(dx, dy);
            if (dist >= t.innerR && dist <= t.r) {
              let angle = Math.atan2(dy, dx);
              let normStart = t.start;
              let normEnd = t.end;
              while (angle < normStart) angle += Math.PI * 2;
              if (angle >= normStart && angle <= normEnd) {
                showTooltip(ev.clientX, ev.clientY, t.label);
                return;
              }
            }
          }
        }
        hideTooltip();
      };
      canvas.onmouseleave = hideTooltip;
    }

    function renderCharts() {
      const charts = activeCharts;
      const grid = document.getElementById("charts");
      grid.innerHTML = charts.map(c => `
        <div class="card">
          <div class="card-title">${escapeHtml(c.title)}</div>
          <canvas class="chart-canvas" id="canvas-${escapeHtml(c.id)}"></canvas>
        </div>
      `).join("");

      charts.forEach(c => {
        const canvas = document.getElementById(`canvas-${c.id}`);
        if (!canvas) return;
        const { ctx, w, h } = prepCanvas(canvas);
        let targets = [];
        if (c.type === "line") targets = drawLine(ctx, w, h, c);
        else if (c.type === "bar") targets = drawBar(ctx, w, h, c, false);
        else if (c.type === "horizontal_bar") targets = drawBar(ctx, w, h, c, true);
        else if (c.type === "doughnut") targets = drawDoughnut(ctx, w, h, c);
        else if (c.type === "scatter") targets = drawScatter(ctx, w, h, c);
        hitTargetsByChart.set(c.id, targets);
        attachHover(canvas, c.id);
      });
    }

    function escapeHtml(str) {
      return str.replace(/[&<>"']/g, m => ({
        "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
      }[m]));
    }

    document.getElementById("theme-select").addEventListener("change", (e) => applyTheme(e.target.value));
    document.getElementById("mode-toggle").addEventListener("click", () => setSlideMode(!slideMode));
    document.getElementById("prev-slide").addEventListener("click", () => stepSlide(-1));
    document.getElementById("next-slide").addEventListener("click", () => stepSlide(1));
    document.getElementById("print-btn").addEventListener("click", () => window.print());
    document.addEventListener("keydown", (e) => {
      if (!slideMode) return;
      if (e.key === "ArrowRight") stepSlide(1);
      else if (e.key === "ArrowLeft") stepSlide(-1);
      else if (e.key === "Escape") setSlideMode(false);
    });

    renderSchema();
    renderFilters();
    applyTheme(currentTheme);
    applyFilters();
    window.addEventListener("resize", renderCharts);
  </script>
</body>
</html>
"""


def _chart_columns(profile: dict[str, Any]) -> list[str]:
    """Columnas necesarias para recomputar los gráficos en el navegador."""
    cols: list[str] = []
    for chart in profile.get("charts", []):
        src = chart.get("source") or {}
        kind = src.get("kind")
        if kind == "timeseries":
            cols += [src.get("column"), src.get("metric")]
        elif kind in {"category", "composition"}:
            cols += [src.get("column"), src.get("metric")]
        elif kind == "histogram":
            cols.append(src.get("column"))
        elif kind == "scatter":
            cols += [src.get("x"), src.get("y")]
    return [c for c in dict.fromkeys(cols) if c]


def load_filter_rows(csv_path: str | Path, profile: dict[str, Any], filters: list[str]) -> dict[str, Any]:
    """Extrae solo las columnas necesarias para filtros y recómputo de gráficos."""
    path = Path(csv_path)
    raw_text = path.read_text(encoding="utf-8-sig", errors="replace")
    sample_lines = "\n".join(raw_text.splitlines()[:20])
    try:
        delimiter = csv.Sniffer().sniff(sample_lines, delimiters=",;\t|").delimiter
    except csv.Error:
        delimiter = ","

    known = {c["name"] for c in profile.get("columns", [])}
    wanted = [c for c in dict.fromkeys(list(filters) + _chart_columns(profile)) if c in known]
    if not wanted:
        return {"cols": [], "rows": []}

    reader = csv.DictReader(raw_text.splitlines(), delimiter=delimiter)
    payload_rows = [[(r.get(c) or "").strip() for c in wanted] for r in reader]
    return {"cols": wanted, "rows": payload_rows}


def build_dashboard_html(
    profile: dict[str, Any],
    theme: str = "swiss-light",
    title: str | None = None,
    dek: str | None = None,
    filters: list[str] | None = None,
    rows_payload: dict[str, Any] | None = None,
) -> str:
    chosen_theme = theme if theme in THEMES else "swiss-light"
    palette_cfg = THEMES[chosen_theme]
    meta = profile.get("meta", {})
    doc_title = title or meta.get("filename") or "CSV Dashboard"
    default_dek = (
        f"Archivo: {meta.get('filename', 'dataset.csv')} · "
        f"Delimitador: \"{meta.get('delimiter', ',')}\" · "
        f"Duplicados: {meta.get('duplicate_rows', 0):,}"
    )
    doc_dek = dek if dek is not None else default_dek
    safe_json = json.dumps(profile, ensure_ascii=False).replace("</", "<\\/")
    active_filters = filters or []
    rows_json = json.dumps(rows_payload or {"cols": [], "rows": []}, ensure_ascii=False).replace("</", "<\\/")
    filters_json = json.dumps(active_filters, ensure_ascii=False).replace("</", "<\\/")

    serializable_themes = {
        k: {**v, "palette": json.loads(v["palette"])}
        for k, v in THEMES.items()
    }
    safe_themes = json.dumps(serializable_themes, ensure_ascii=False).replace("</", "<\\/")

    out = HTML_TEMPLATE
    replacements = {
        "__TITLE__": html.escape(doc_title),
        "__DEK__": html.escape(doc_dek),
        "__BG__": palette_cfg["bg"],
        "__SURFACE__": palette_cfg["surface"],
        "__BORDER__": palette_cfg["border"],
        "__TEXT__": palette_cfg["text"],
        "__MUTED__": palette_cfg["muted"],
        "__ACCENT__": palette_cfg["accent"],
        "__PALETTE__": palette_cfg["palette"],
        "__INITIAL_THEME__": html.escape(chosen_theme),
        "__THEMES_JSON__": safe_themes,
        "__PROFILE_JSON__": safe_json,
        "__ROWS_JSON__": rows_json,
        "__FILTERS_JSON__": filters_json,
    }
    for k, v in replacements.items():
        out = out.replace(k, v)
    return out


def write_dashboard(
    csv_path: str | Path,
    output_html: str | Path,
    theme: str = "swiss-light",
    title: str | None = None,
    dek: str | None = None,
    filters: list[str] | None = None,
) -> Path:
    try:
        from .profiler import profile_csv
    except ImportError:
        from profiler import profile_csv

    report = profile_csv(csv_path)
    active_filters = [f.strip() for f in (filters or []) if f and f.strip()]
    payload = load_filter_rows(csv_path, report, active_filters) if active_filters else {"cols": [], "rows": []}
    html_content = build_dashboard_html(
        report,
        theme=theme,
        title=title,
        dek=dek,
        filters=active_filters,
        rows_payload=payload,
    )
    dest = Path(output_html)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(html_content, encoding="utf-8")
    return dest


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Genera un dashboard HTML standalone de un solo archivo desde un CSV."
    )
    parser.add_argument("csv_file", help="Ruta al archivo CSV")
    parser.add_argument("-o", "--output", default="dashboard.html", help="Ruta de salida .html")
    parser.add_argument(
        "-t",
        "--theme",
        choices=list(THEMES.keys()),
        default="swiss-light",
        help="Tema visual del dashboard",
    )
    parser.add_argument("--title", default=None, help="Título personalizado para el dashboard")
    parser.add_argument("--dek", default=None, help="Subtítulo o descripción ejecutiva bajo el título")
    parser.add_argument(
        "--filters",
        default=None,
        help="Columnas categóricas para filtros interactivos, separadas por coma",
    )
    args = parser.parse_args()

    out_path = write_dashboard(
        args.csv_file,
        args.output,
        theme=args.theme,
        title=args.title,
        dek=args.dek,
        filters=[c for c in (args.filters or "").split(",") if c.strip()],
    )
    print(f"Dashboard generado en: {out_path}")


if __name__ == "__main__":
    main()