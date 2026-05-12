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
- **Self-reference filter en affinities**: `find_top_affinities` retorna el atributo del filtro con lift alto si filtras por él (ej. `ev_intent=true` retorna `ev_intent` con lift 5.6x). Es matemáticamente correcto y sirve como validación de que el filtro está aplicado. En producción se puede ocultar para enfocar al usuario en los insights no triviales.

## Cómo aplicarlo a tu data

Este repo está diseñado como **plantilla**. Para adaptarlo a tu población real:

1. Reemplaza `scripts/generate_population.py` con un script ETL que lee de tus fuentes y materializa `<tu_catalog>.<tu_schema>.population_attributes`. Ajusta el set de columnas a las que ya tienes.
2. Actualiza `sql/01_create_population_table.sql` y `sql/02_uc_functions.sql` para usar tus columnas reales y tus reglas de negocio (definiciones de "premium", "digital", "activable", etc.).
3. Edita `notebooks/genie_paste/instructions.md` con tu glosario y reglas.
4. Ajusta `app/app.yaml` con tu `WAREHOUSE_ID`, `LLM_ENDPOINT`, `GENIE_SPACE_ID`, catalog y schema.
5. Corre los pasos de "Cómo levantarlo" arriba.

El patrón multi-agente (Supervisor → Tools → Synthesis) y la estructura de UC functions son agnósticos a la industria; lo único que cambia es el set de atributos y las reglas semánticas.
