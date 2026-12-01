![CSV to Dashboard Logo](assets/logo.jpeg)

# CSV to Dashboard Pipeline

**Demo en vivo:** [Atenciones de salud 2026 (Vercel)](https://salud2026.vercel.app/)

**Demo en vivo:** <a href="https://salud2026.vercel.app/" target="_blank" rel="noopener noreferrer">Atenciones de salud 2026 (Vercel)</a>

**Un framework de auto-servicio para BI autónomo**

Automatiza el perfilado, análisis y visualización de datos desde archivos CSV generando dashboards en HTML autocontenido, offline y con cero dependencias externas.

Desarrollado y mantenido con las capacidades de IA de [OpenCode AI](https://opencode.ai/).

![Status: Alpha](https://img.shields.io/badge/Status-Alpha-orange?style=flat-square&logo=rocket)
![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg?style=flat-square)
![Version: 0.1.0](https://img.shields.io/badge/Version-0.1.0-blue?style=flat-square)
![Dependencies: Zero](https://img.shields.io/badge/Dependencies-Zero-brightgreen?style=flat-square)

---

## Tabla de contenidos

1. [Arquitectura y Filosofía de Diseño](#arquitectura-y-filosofía-de-diseño)
2. [Características Principales](#características-principales)
3. [Estructura del Proyecto](#estructura-del-proyecto)
4. [Requisitos e Instalación](#requisitos-e-instalación)
5. [Uso desde Línea de Comandos (CLI)](#uso-desde-línea-de-comandos-cli)
6. [Uso con el Agente en OpenCode](#uso-con-el-agente-en-opencode)
7. [Sistema de Skills](#sistema-de-skills)
8. [Decisiones Técnicas y Guardrails Estadísticos](#decisiones-técnicas-y-guardrails-estadísticos)
9. [Pruebas y Generadores de Datos Sintéticos](#pruebas-y-generadores-de-datos-sintéticos)
10. [Límites Conocidos y Trade-offs](#límites-conocidos-y-trade-offs)
11. [Licencia](#licencia)

---

## Arquitectura y Filosofía de Diseño

El flujo se divide en tres capas desacopladas para evitar alucinaciones numéricas y saturación de contexto:

```text
  [Archivo CSV]
       │
       ▼
┌─────────────────────┐
│  1. src/profiler.py │  ──▶ Inferencia de esquema, detección de IDs/flags,
│   (Python stdlib)   │      percentiles P1–P99, outliers IQR y series base.
└──────────┬──────────┘
           │ JSON compacto (sin filas crudas)
           ▼
┌─────────────────────┐
│  2. src/builder.py  │  ──▶ Ensambla un único archivo .html offline con
│  (HTML + Canvas JS) │      CSS editorial, temas en vivo y filtros cruzados.
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│ 3. Agente OpenCode  │  ──▶ Orquesta el flujo, negocia filtros categóricos
│   (csv-dashboard)   │      con el usuario y ejecuta diagnóstico ejecutivo.
└─────────────────────┘
```

### Principios clave

* **Cero dependencias externas en el producto final:** El archivo `.html` generado incrusta su propio CSS, los datos JSON perfilados y el motor de renderizado nativo en `<canvas>`. Funciona 100 % *offline*, sin React, sin Chart.js y sin peticiones a CDNs.
* **Disciplina de tokens y escala:** El agente nunca lee archivos `.csv` masivos directamente en su ventana de contexto; trabaja sobre el resumen estadístico estructurado de `profiler.py`, permitiendo procesar datasets de más de 100,000 filas sin degradar la conversación.
* **Rigor de Business Intelligence:** El perfilador distingue identificadores de alta cardinalidad (`identifier`), variables categóricas, fechas con granularidad automática y métricas continuas, evitando errores clásicos como sumar códigos de cliente o graficar correlaciones artificiales contra banderas binarias (`0/1`).

---

## Características Principales

* **Perfilador automático (`src/profiler.py`):**
  * Detección automática de delimitador y codificación.
  * Inferencia robusta de tipos (`identifier`, `categorical`, `datetime`, `numeric`, `text`), protegiendo columnas de ID incluso cuando contienen ruido o notación científica.
  * Cálculo de completitud global, filas duplicadas exactas, valores nulos por columna y detección de *outliers* mediante rango intercuartílico (IQR) sin falsos positivos en variables binarias.
  * Recorte de histogramas al rango `P1–P99` para evitar que valores extremos aplasten la distribución visual.

* **Generador HTML Editorial (`src/builder.py`):**
  * **3 temas visuales intercambiables en vivo:** `swiss-light` (clínico/operativo), `obsidian-bi` (oscuro de alto contraste) y `ft-editorial` (tonos cálidos tipo prensa financiera).
  * **Filtros categóricos cruzados (`--filters`):** Desplegables dinámicos que recalculan KPIs, conteos de registros filtrados y gráficos en `<canvas>` al instante en el navegador.
  * **Interactividad nativa:** *Tooltips* dinámicos al pasar el cursor sobre puntos, barras y sectores; **Modo presentación** navegable por teclado (`←`, `→`, `Esc`); y estilos optimizados para exportación limpia a PDF (`@media print`).

* **Agente conversacional con confirmación de filtros:**
  * Antes de cerrar el dashboard, el agente inspecciona las variables categóricas aptas y consulta al usuario cuáles desea activar como filtros desplegables para mantener una cabecera limpia.

---

## Estructura del Proyecto

```text
csv-to-dashboard/
├── .gitignore
├── README.md
├── SKILL.md                          # Guía maestra de flujo y criterios visuales
├── assets/
│   └── logo.png                      # Logotipo minimalista del proyecto
├── .opencode/
│   └── agents/
│       └── csv-dashboard.md          # Constitución del agente primario en OpenCode
├── skills/
│   └── data-storytelling-diagnostics/
│       └── SKILL.md                  # Reglas de diagnóstico ejecutivo y cautela causal
├── src/
│   ├── profiler.py                   # Motor de perfilado estadístico (stdlib)
│   └── builder.py                    # Generador HTML single-file + motor de filtros
├── scripts/
│   ├── generate_fake_ventas.py       # Generador sintético de comercio/ventas
│   └── generate_fake_salud.py        # Generador sintético clínico (ene–nov)
├── tests/                            # Pruebas unitarias del perfilador y builder
└── examples/                         # Datasets y dashboards HTML de referencia
    ├── salud_2026.csv
    └── salud_2026.html
```

---

## Requisitos e Instalación

* **Core (`profiler.py` y `builder.py`):** Python **3.10+** utilizando exclusivamente la biblioteca estándar (`csv`, `json`, `math`, `statistics`, `datetime`, `argparse`, `pathlib`). No requiere `pip install` para procesar CSVs ni generar dashboards.
* **Opcional (solo para scripts de datos sintéticos):**
  ```bash
  pip install faker
  ```
* **Opcional (para ejecución agéntica):** [OpenCode](https://opencode.ai/) configurado en la raíz del repositorio.

---

## Uso desde Línea de Comandos (CLI)

### 1. Inspeccionar el perfil JSON de un CSV

```bash
python3 src/profiler.py examples/salud_2026.csv
```

### 2. Generar un dashboard HTML básico

```bash
python3 src/builder.py examples/salud_2026.csv -o examples/salud_2026.html -t swiss-light
```

### 3. Generar un dashboard con título editorial y filtros interactivos

```bash
python3 src/builder.py examples/salud_2026.csv \
  -o examples/salud_2026.html \
  -t ft-editorial \
  --title "Atenciones de salud 2026" \
  --dek "Ene–nov 2026: seguimiento operativo por sede, especialidad y estado de cita." \
  --filters sede,especialidad,estado_cita,mes
```

#### Parámetros disponibles en `src/builder.py`

| Flag | Descripción | Valor por defecto |
| :--- | :--- | :--- |
| `csv_file` | Ruta al archivo CSV de entrada | *(obligatorio)* |
| `-o`, `--output` | Ruta del archivo `.html` autocontenido de salida | `dashboard.html` |
| `-t`, `--theme` | Tema inicial (`swiss-light`, `obsidian-bi`, `ft-editorial`) | `swiss-light` |
| `--title` | Título principal en la cabecera editorial | Nombre del archivo CSV |
| `--dek` | Subtítulo o bajada descriptiva bajo el titular | Resumen automático de archivo y duplicados |
| `--filters` | Lista separada por comas de columnas categóricas filtrables | Ninguno |

---

## Uso con el Agente en OpenCode

1. Abre OpenCode en la raíz del proyecto y selecciona el agente primario **`csv-dashboard`**.
2. Pídele analizar un archivo y construir su panel:
   ```text
   Perfila examples/salud_2026.csv, dime qué columnas categóricas recomiendas como filtros y genera examples/salud_2026.html con diagnóstico ejecutivo.
   ```
3. **Flujo interactivo esperado:**
   * El agente ejecuta `src/profiler.py` y presenta las columnas categóricas candidatas con su cardinalidad.
   * Te pregunta qué columnas activar como desplegables (por ejemplo: `sede, especialidad, estado_cita, mes`).
   * Ejecuta `src/builder.py` con `--filters` y entrega el resumen ejecutivo estructurado.

---

## Sistema de Skills

* **`SKILL.md` (Raíz):** Define las reglas base del pipeline, la prohibición de dependencias externas, la jerarquía tipográfica editorial y la selección de tema según el dominio del dataset.
* **`skills/data-storytelling-diagnostics/SKILL.md`:** Activa el modo de análisis crítico bajo demanda. Obliga al agente a:
  * Evaluar estacionalidad, amplitud pico–valle y concentración (Pareto / cola larga).
  * Distinguir sesgo por asimetría (`media` vs. `mediana`) y explicar por qué los *bins* continuos sobre enteros pueden simular huecos visuales.
  * Advertir sobre sesgos de selección y no confundir correlación con causalidad.
  * Reportar anomalías de calidad de datos (duplicados, nulos, tarifas discretas tratadas como continuas o ventanas de extracción incompletas).

---

## Decisiones Técnicas y Guardrails Estadísticos

Este proyecto incorpora varias salvaguardas aprendidas al probar datasets reales y ruidosos (como registros clínicos de >110,000 filas):

1. **Detección prioritaria de identificadores (`identifier`):** Columnas como `PatientId`, `AppointmentID` o `id_orden` se excluyen de sumas y distribuciones aunque contengan valores sucios o en notación científica.
2. **Omisión inteligente de gráficos de dispersión (`scatter`):** Si el dataset solo posee una variable numérica continua y el resto son banderas binarias (`0/1`), el perfilador omite el *scatter* para no fabricar correlaciones visuales engañosas.
3. **Recorte de distribución (`P1–P99`):** Los histogramas acotan valores extremos aislados para preservar la legibilidad de la masa central de datos.
4. **Cifras tabulares (`tabular-nums`):** Tanto los KPIs como las tablas de esquema y *tooltips* emplean números tabulares alineados para evitar saltos visuales al filtrar datos en tiempo real.

---

## Pruebas y Generadores de Datos Sintéticos

### Ejecutar la suite de pruebas unitarias

```bash
python3 -m unittest discover -s tests -v
```

### Generar datasets de prueba con `Faker`

* **Sistema de salud (enero–noviembre, con `mes`, `genero`, `sede`, `especialidad`, `estado_cita`):**
  ```bash
  python3 scripts/generate_fake_salud.py -n 600 -o examples/salud_2026.csv
  ```
* **Operaciones comerciales / ventas (con inyección controlada de nulos, duplicados y *outliers*):**
  ```bash
  python3 scripts/generate_fake_ventas.py -n 300 -o examples/fake_ventas.csv
  ```

---

## Límites Conocidos y Trade-offs

* **Tamaño del archivo HTML con filtros en datasets masivos:** Cuando se activa `--filters`, el generador incrusta datos en el HTML para permitir recálculo instantáneo en el navegador sin servidor backend. En datasets de cientos o miles de filas el archivo resultante pesa ~30–120 KB; en archivos de cientos de miles de filas conviene limitar las columnas filtradas o utilizar pre-agregación por cubos para evitar que el `.html` crezca varios megabytes.
* **Perfil general vs. cruces avanzados:** El dashboard cubre automáticamente series temporales, rankings categóricos, distribuciones, composición y dispersión. Los cruces estadísticos complejos (como tasas condicionales por segmento o pruebas de hipótesis) se delegan al diagnóstico textual del agente para mantener la interfaz limpia y legible.
* **Privacidad en despliegues públicos:** Usa exclusivamente datos sintéticos o anonimizados al publicar dashboards en repositorios o servicios de hosting estático.

---

## Licencia

Este proyecto se distribuye bajo la licencia **MIT**.
