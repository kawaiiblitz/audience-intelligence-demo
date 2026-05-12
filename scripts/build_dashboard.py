"""
Construye el dashboard Audience Intelligence usando el helper canónico.
Reemplaza el contenido del dashboard existente y republica.
"""
import json
import sys
import os

sys.path.insert(0, "/Users/raquel.pena/.vibe/marketplace/plugins/fe-databricks-tools/skills/databricks-lakeview-dashboard/resources")
from lakeview_builder import LakeviewDashboard

TABLE = "serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes"

d = LakeviewDashboard("Audience Intelligence · Banca MX")

# === Datasets (raw, sin agregación, dejamos que el widget agregue) ===
d.add_dataset("ds_population", "Population (raw)", f"SELECT * FROM {TABLE}")

# Para charts que usen agregaciones específicas, datasets pre-agregados también
d.add_dataset("ds_intent_counts", "Intent counts", f"""
SELECT 'Intención EV' AS intent, SUM(CASE WHEN ev_intent THEN 1 ELSE 0 END) AS clientes FROM {TABLE}
UNION ALL SELECT 'Compra de casa', SUM(CASE WHEN home_buyer_intent THEN 1 ELSE 0 END) FROM {TABLE}
UNION ALL SELECT 'Educación hijos', SUM(CASE WHEN child_education_planning THEN 1 ELSE 0 END) FROM {TABLE}
UNION ALL SELECT 'Planeación retiro', SUM(CASE WHEN retirement_planning THEN 1 ELSE 0 END) FROM {TABLE}
UNION ALL SELECT 'Crypto investor', SUM(CASE WHEN crypto_investor THEN 1 ELSE 0 END) FROM {TABLE}
UNION ALL SELECT 'Viajero internacional', SUM(CASE WHEN international_traveler THEN 1 ELSE 0 END) FROM {TABLE}
""")

# === KPIs (top row) ===
d.add_counter(dataset_name="ds_population", value_field="consumer_id", value_agg="COUNT",
              title="Total clientes", position={"x": 0, "y": 0, "width": 1, "height": 2})
d.add_counter(dataset_name="ds_population", value_field="income_monthly_mxn", value_agg="AVG",
              title="Ingreso promedio MXN", position={"x": 1, "y": 0, "width": 1, "height": 2})
d.add_counter(dataset_name="ds_population", value_field="credit_score", value_agg="AVG",
              title="Credit score promedio", position={"x": 2, "y": 0, "width": 1, "height": 2})
d.add_counter(dataset_name="ds_population", value_field="ltv_score", value_agg="AVG",
              title="LTV promedio", position={"x": 3, "y": 0, "width": 1, "height": 2})
d.add_counter(dataset_name="ds_population", value_field="churn_risk_score", value_agg="AVG",
              title="Churn risk promedio", position={"x": 4, "y": 0, "width": 1, "height": 2})
d.add_counter(dataset_name="ds_population", value_field="num_products", value_agg="AVG",
              title="Productos promedio", position={"x": 5, "y": 0, "width": 1, "height": 2})

# === Bar: lifecycle stage ===
d.add_bar_chart(dataset_name="ds_population", x_field="lifecycle_stage", y_field="consumer_id",
                y_agg="COUNT", title="Distribución por lifecycle stage",
                position={"x": 0, "y": 2, "width": 3, "height": 4}, sort_descending=True,
                colors=["#FF3621", "#00A972", "#FFAB00", "#8BCAE7", "#AB4057", "#A78BFA"])

# === Bar: persona ===
d.add_bar_chart(dataset_name="ds_population", x_field="persona_tag", y_field="consumer_id",
                y_agg="COUNT", title="Distribución por persona",
                position={"x": 3, "y": 2, "width": 3, "height": 4}, sort_descending=True)

# === Bar: income bracket ===
d.add_bar_chart(dataset_name="ds_population", x_field="income_bracket", y_field="consumer_id",
                y_agg="COUNT", title="Distribución por segmento socioeconómico",
                position={"x": 0, "y": 6, "width": 3, "height": 4}, sort_descending=True,
                colors=["#FF3621", "#FFAB00", "#00A972"])

# === Bar: top estados ===
d.add_bar_chart(dataset_name="ds_population", x_field="state", y_field="consumer_id",
                y_agg="COUNT", title="Top estados por # clientes",
                position={"x": 3, "y": 6, "width": 3, "height": 4}, sort_descending=True)

# === Bar: intent counts (usa dataset pre-agregado) ===
d.add_bar_chart(dataset_name="ds_intent_counts", x_field="intent", y_field="clientes",
                y_agg="SUM", title="Audiencias clave (intent + lifestyle)",
                position={"x": 0, "y": 10, "width": 3, "height": 4}, sort_descending=True)

# === Bar: canal preferido ===
d.add_bar_chart(dataset_name="ds_population", x_field="preferred_channel", y_field="consumer_id",
                y_agg="COUNT", title="Canal preferido",
                position={"x": 3, "y": 10, "width": 3, "height": 4}, sort_descending=True,
                colors=["#FF3621", "#00A972", "#FFAB00", "#8BCAE7", "#919191"])

payload = d.to_json()

# Save locally
out_path = "/Users/raquel.pena/audience-intelligence-demo/dashboard/audience_intelligence.lvdash.json"
with open(out_path, "w") as f:
    f.write(payload)
print(f"Saved: {out_path}")
print(f"Datasets: {len(json.loads(payload).get('datasets', []))}")
print(f"Widgets: {sum(len(p.get('layout',[])) for p in json.loads(payload).get('pages', []))}")
