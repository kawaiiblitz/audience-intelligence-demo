# Audience Intelligence Multi-Agent Demo · Banca MX

Emulación del blog Databricks [**Multi-Agent Approach to Audience Intelligence**](https://www.databricks.com/blog/multi-agent-approach-audience-intelligence) aplicado a un caso de **banca / fintech mexicana**.

Entregables vista cliente:
- **Lakeview Dashboard** (dark theme): https://fevm-serverless-stable-rtpa.cloud.databricks.com/dashboardsv3/01f14d5cee0810c59d13f1ed7707ff79/published
- **Databricks App** (chat con NL): https://audience-intelligence-7474652974231713.aws.databricksapps.com

## Stack

| Capa | Tecnología | Qué hace |
|---|---|---|
| Data | UC Delta · `serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes` | 100K consumidores sintéticos · 59 atributos |
| Tools | 5 UC SQL Functions tipadas | `audience_size`, `find_top_affinities`, `recommend_channel`, `compare_segments`, `preview_audience_sample` |
| Genie Space | Curated metadata + 25 example queries | Traduce NL → SQL contra `population_attributes` |
| Supervisor Agent | Claude Sonnet via Foundation Models API | Decide qué tool llamar, sintetiza respuesta marketer-friendly |
| Dashboard | Lakeview · paleta dark Databricks | KPIs, segmentación, mapa LTV vs churn, oportunidad cross-sell |
| App | FastAPI + HTML único (estilo `gepp-finanzas-chatbot`) | Chat + presets + 3 tabs (respuesta, plan, datos crudos) |

## Estructura

```
audience-intelligence-demo/
├── scripts/
│   ├── generate_population.py   # Polars + numpy · 100K filas sintéticas
│   ├── run_sql.sh               # Helper para ejecutar SQL contra el warehouse
│   ├── test_backend.py          # Smoke test sin levantar FastAPI
│   ├── provision_genie.py       # Crea Genie Space via API (con fallback manual)
│   └── deploy_dashboard.py      # Crea/actualiza Lakeview dashboard
├── data/
│   └── population_attributes.parquet
├── sql/
│   ├── 00_setup_catalog.sql     # schema + volume
│   ├── 01_create_population_table.sql   # tabla Delta + comments + baseline view
│   └── 02_uc_functions.sql      # 5 tools registradas como SQL functions
├── notebooks/
│   ├── genie_space_config.yaml  # config completa Genie
│   └── genie_paste/             # markdown listo para pegar en Genie UI
├── dashboard/
│   └── audience_intelligence.lvdash.json
├── app/
│   ├── app.yaml                 # config Databricks App
│   ├── main.py                  # FastAPI · sirve /, /api/ask, /api/preset/{id}
│   ├── requirements.txt
│   ├── backend/agent_core.py    # Supervisor + Genie + Affinity + LLM
│   └── frontend/index.html      # HTML único · dark theme · paleta Databricks
└── docs/
    └── demo_script.md           # Talking points + flujo demo
```

## Cómo levantarlo (rápido)

```bash
# 1. Generar la data
PYTHONPATH=/Users/raquel.pena/.cache/uv/archive-v0/PWbrUUap1vu8s_h0ibn8y/lib/python3.14/site-packages \
  python3 scripts/generate_population.py

# 2. Schema, volume, tabla
scripts/run_sql.sh sql/00_setup_catalog.sql
databricks fs cp data/population_attributes.parquet \
  dbfs:/Volumes/serverless_stable_rtpa_catalog/audience_intelligence_mx/raw/population_attributes.parquet --overwrite
scripts/run_sql.sh sql/01_create_population_table.sql

# 3. UC Functions (tools)
scripts/run_sql.sh sql/02_uc_functions.sql

# 4. Genie Space (manual desde UI usando notebooks/genie_paste/)

# 5. Dashboard
python3 scripts/deploy_dashboard.py
python3 ~/.claude/skills/lakeview-prettier/scripts/prettify.py --dashboard-id 01f14d5cee0810c59d13f1ed7707ff79 --apply

# 6. App
databricks sync app /Workspace/Users/raquel.pena@databricks.com/audience-intelligence-demo/app --full
databricks apps deploy audience-intelligence \
  --source-code-path /Workspace/Users/raquel.pena@databricks.com/audience-intelligence-demo/app
```

## Arquitectura multi-agente

```
┌──────────────────────────────────────────────────────────────┐
│  Usuario marketing (texto en español MX)                    │
└─────────────────────────────┬────────────────────────────────┘
                              │
                       ┌──────▼──────┐
                       │ Supervisor  │  Claude Sonnet
                       │ Agent       │  decide ruteo
                       └──────┬──────┘
              ┌───────────────┼───────────────┐
              ▼               ▼               ▼
         ┌────────┐   ┌──────────────┐   ┌──────────┐
         │ Genie  │   │ Affinity     │   │ Sample / │
         │ Space  │   │ Tool         │   │ Compare  │
         │ NL→SQL │   │ lift vs base │   │ tools    │
         └───┬────┘   └──────┬───────┘   └────┬─────┘
             │               │                │
             └───────────────┼────────────────┘
                             ▼
              Unity Catalog · governed UC functions
              ┌─────────────────────────────────────┐
              │ population_attributes (100K rows)   │
              │ population_baseline_rates (view)    │
              └─────────────────────────────────────┘
                             │
                       ┌─────▼─────┐
                       │ Synthesis │  Claude Sonnet
                       │ Agent     │  redacta marketer-friendly
                       └─────┬─────┘
                             ▼
                  Respuesta + KPIs + tablas en la app
```

## Notas de diseño

- **Filtros tipados**: cada UC function usa `ARRAY<STRING>` / `INT` / `BOOLEAN` con `DEFAULT NULL` y `array_contains` en lugar de SQL dinámico. Esto evita inyección y permite que Genie / el LLM las invoquen con type safety.
- **Lift = segment_rate / baseline_rate**: la view `population_baseline_rates` precalcula los baselines, así `find_top_affinities` se mantiene como una sola UC function sin necesidad de joins externos.
- **Determinismo + LLM**: las herramientas son SQL puro (deterministas, gobernadas en UC). El LLM solo decide qué tool llamar y cómo redactar. Cero alucinación de números.
- **Sin lift por boolean filter cuando el segmento se define por ese atributo**: `find_top_affinities` retorna `ev_intent` con lift 5.6x si filtras por `ev_intent=true`, lo cual es esperado y útil para que el cliente vea que el agente está cuando sí.

## Limitaciones conocidas

- Genie Space se crea desde la UI (la API REST de Genie spaces no expone create vía SDK estable). El archivo `notebooks/genie_paste/example_queries.md` está listo para copiar.
- El segmento "Premium con score alto" da apenas 64 personas en 100K. Para una demo más rica con ese segmento, sube `N` en `generate_population.py` a 1M o sube los pesos de la distribución de income.
- La función `compare_segments` no se incluye en los presets del frontend (solo está disponible vía chat o llamada directa al agente).

## Bug fixes aplicados al diseño original

1. UC functions con default NULL requieren `array_contains` en vez de `IN UNNEST` (corregido en `02_uc_functions.sql`).
2. `LIMIT` no acepta expresiones con parámetros; reemplazamos con `ROW_NUMBER() OVER ... WHERE rn <= COALESCE(sample_size, 10)`.
3. Delta clustering por columnas más allá de la col 32 requiere `delta.dataSkippingNumIndexedCols = 64` en TBLPROPERTIES.
4. Cada statement del SQL Statements API corre en sesión nueva; los `USE CATALOG` / `USE SCHEMA` se pierden. Solución: nombres totalmente calificados en todos los CREATE/ALTER.
