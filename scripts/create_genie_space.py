"""Crea el Genie Space 'Audience Intelligence · Banca MX' via Databricks SDK."""
import json
import uuid
from databricks.sdk import WorkspaceClient

w = WorkspaceClient(profile="fe-vm-serverless-stable-rtpa")
WAREHOUSE = "960301858d2768fd"
CATALOG = "serverless_stable_rtpa_catalog"
SCHEMA = "audience_intelligence_mx"


def gid() -> str:
    return uuid.uuid4().hex


INSTRUCTIONS = """Eres un asistente de marketing de audiencias para un banco mexicano. Hablas en español de México (tuteo: tú, tienes, puedes), sin em dashes ni jerga técnica.

REGLAS DE NEGOCIO:
- "Cliente premium" = income_bracket IN ('Alto','Premium') AND credit_score >= 740.
- "Cliente digital" = digital_banking_usage = 'Alto' OR preferred_channel IN ('App','Web').
- "Score alto" = credit_score >= 740.
- "Audiencia activable" requiere mínimo 500 clientes.
- "Lift" = tasa del segmento / tasa de la población general. Lift de 2 = atributo es 2x más común en el segmento que en la base.
- "Sobre-indexa" = lift >= 1.3.

CÓMO RESPONDER:
- Empieza con el tamaño del segmento (count + % de población).
- Para afinidades, patrones o qué los hace únicos: usa la función find_top_affinities.
- Para canal o activación: usa recommend_channel.
- Para comparaciones entre dos segmentos: usa compare_segments.
- Si el segmento es < 500, señala que no es activable y sugiere relajar filtros.
- Cierra con una recomendación de marketing accionable de 1-2 líneas.

Habla como marketer, no como data scientist. NO uses em dashes."""


SAMPLE_QUESTIONS = [
    "¿Cuántos clientes premium tenemos?",
    "Tamaño de la audiencia con intención de comprar auto eléctrico",
    "¿Qué hace únicos a los clientes con intención EV?",
    "Top afinidades de los jóvenes digitales",
    "¿Qué caracteriza a los clientes en riesgo de fuga?",
    "¿Por qué canal contactar a clientes premium?",
    "Canal recomendado para clientes en fuga",
    "Compara clientes premium vs base de pirámide",
    "Diferencia entre Joven Digital y Senior Conservador",
    "Muéstrame 10 clientes ejemplo del segmento premium digital",
    "Distribución de clientes por etapa de ciclo de vida",
    "Top 10 estados con más clientes premium",
    "Clientes con intención EV agrupados por estado",
    "Crypto investors por edad e ingreso",
    "Engagement promedio por canal preferido",
    "Clientes con churn alto pero LTV alto",
    "Cuántos clientes en CDMX y Nuevo León tienen intención de comprar casa",
    "Distribución por persona y su LTV promedio",
    "Patrones de Familia Establecida con hipoteca",
    "Oportunidad cross-sell: LTV alto con pocos productos",
]


serialized_space = {
    "version": 2,
    "config": {
        "sample_questions": [
            {"id": gid(), "question": [q]} for q in SAMPLE_QUESTIONS
        ]
    },
    "data_sources": {
        "tables": [
            {"identifier": f"{CATALOG}.{SCHEMA}.population_attributes"},
            {"identifier": f"{CATALOG}.{SCHEMA}.population_baseline_rates"},
        ],
    },
    "instructions": {
        "text_instructions": [
            {"id": gid(), "content": [INSTRUCTIONS]}
        ]
    },
}


space = w.genie.create_space(
    warehouse_id=WAREHOUSE,
    serialized_space=json.dumps(serialized_space, ensure_ascii=False),
    title="Audience Intelligence · Banca MX",
    description="Multi-agent audience intelligence demo · construye audiencias, descubre afinidades y recomienda canales sobre 100K consumidores sintéticos de banca MX.",
    parent_path="/Users/raquel.pena@databricks.com",
)

print(f"\n✓ Genie Space creado")
print(f"  space_id: {space.space_id}")
print(f"  URL: https://fevm-serverless-stable-rtpa.cloud.databricks.com/genie/rooms/{space.space_id}")

# Grant CAN_RUN to the app service principal
APP_SP = "79e954dc-0ea8-4105-a417-bd95bbacbdcb"
try:
    from databricks.sdk.service import iam
    # Permission on Genie space — try via API
    import subprocess, json as _json
    payload = {"access_control_list": [
        {"service_principal_name": APP_SP, "permission_level": "CAN_RUN"}
    ]}
    r = subprocess.run(
        ["databricks", "--profile", "fe-vm-serverless-stable-rtpa",
         "api", "patch", f"/api/2.0/permissions/genie/{space.space_id}",
         "--json", _json.dumps(payload)],
        capture_output=True, text=True
    )
    print(f"  perms: {r.returncode}, {r.stdout[:100]}")
except Exception as e:
    print(f"  perms err (ok if manual): {e}")

print(f"\nSetea GENIE_SPACE_ID={space.space_id} en app.yaml")
