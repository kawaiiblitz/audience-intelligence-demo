"""
Audience Intelligence Multi-Agent Core
--------------------------------------
Implementa el patrón Supervisor + Genie + Affinity inspirado en el blog
"Multi-Agent Audience Intelligence" de Databricks.

Componentes:
- GenieClient: traduce NL → SQL via Databricks Genie API.
- AffinityTool: invoca las UC functions (audience_size, find_top_affinities,
  recommend_channel, compare_segments, preview_audience_sample).
- SupervisorAgent: usa Claude (via Foundation Models API o Anthropic SDK)
  para decidir qué tool llamar y cómo presentar la respuesta.

Diseño:
- Stateless por request, conversation_id opcional para multi-turn con Genie.
- Todas las llamadas vuelven a UC, sin estado fuera del workspace.
"""
from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass, field
from typing import Any, Optional

import requests

# Databricks SDK: auto-detecta auth (env vars de la App incluyen
# DATABRICKS_CLIENT_ID + DATABRICKS_CLIENT_SECRET para service principal OAuth).
try:
    from databricks.sdk import WorkspaceClient
    _SDK_AVAILABLE = True
except ImportError:
    _SDK_AVAILABLE = False


# =====================================================================
# Config
# =====================================================================
_RAW_HOST = os.environ.get(
    "DATABRICKS_HOST", "https://fevm-serverless-stable-rtpa.cloud.databricks.com"
).rstrip("/")
WORKSPACE_HOST = _RAW_HOST if _RAW_HOST.startswith("http") else f"https://{_RAW_HOST}"
WAREHOUSE_ID = os.environ.get("DATABRICKS_WAREHOUSE_ID", "960301858d2768fd")
GENIE_SPACE_ID = os.environ.get("GENIE_SPACE_ID", "")  # se setea cuando creas el Space
CATALOG = "serverless_stable_rtpa_catalog"
SCHEMA = "audience_intelligence_mx"

# Claude via Databricks Foundation Models API. Endpoint name suele ser
# databricks-claude-3-7-sonnet, databricks-claude-sonnet-4, etc.
LLM_ENDPOINT = os.environ.get("LLM_ENDPOINT", "databricks-claude-sonnet-4")

# Modo "stub": si no hay token, retorna respuestas mock (para devloop local).
DEV_MODE = os.environ.get("AUDIENCE_DEMO_DEV", "0") == "1"


_sdk_token_cache: dict[str, Any] = {"token": None, "expires_at": 0.0}


def _token() -> str:
    """Token de Databricks. Orden de preferencia:
    1. DATABRICKS_TOKEN (PAT explícito, modo dev local)
    2. databricks-sdk WorkspaceClient (auto OAuth con service principal en Apps)
    """
    t = os.environ.get("DATABRICKS_TOKEN") or os.environ.get("DATABRICKS_PAT")
    if t:
        return t
    if _SDK_AVAILABLE:
        now = time.time()
        if _sdk_token_cache["token"] and _sdk_token_cache["expires_at"] > now + 60:
            return _sdk_token_cache["token"]
        try:
            w = WorkspaceClient()
            # SDK auto-detecta OAuth via env vars de la app
            auth_headers = w.config.authenticate()  # dict {"Authorization": "Bearer ..."}
            token = (auth_headers.get("Authorization") or "").replace("Bearer ", "")
            if token:
                _sdk_token_cache["token"] = token
                _sdk_token_cache["expires_at"] = now + 540  # cache 9 min
                return token
        except Exception as e:
            if not DEV_MODE:
                raise RuntimeError(f"SDK auth failed: {e}")
    if DEV_MODE:
        return ""
    raise RuntimeError("No hay credenciales (DATABRICKS_TOKEN ni SDK OAuth)")


def _headers() -> dict[str, str]:
    return {
        "Authorization": f"Bearer {_token()}",
        "Content-Type": "application/json",
    }


# =====================================================================
# SQL warehouse helper
# =====================================================================
def execute_sql(statement: str, timeout_sec: int = 30) -> dict[str, Any]:
    """Ejecuta una SQL contra el warehouse y retorna el JSON con result."""
    url = f"{WORKSPACE_HOST}/api/2.0/sql/statements"
    payload = {
        "warehouse_id": WAREHOUSE_ID,
        "statement": statement,
        "wait_timeout": f"{min(timeout_sec, 50)}s",
        "on_wait_timeout": "CONTINUE",
        "format": "JSON_ARRAY",
        "disposition": "INLINE",
    }
    r = requests.post(url, headers=_headers(), json=payload, timeout=timeout_sec + 5)
    r.raise_for_status()
    data = r.json()
    stmt_id = data["statement_id"]
    while data.get("status", {}).get("state") in ("PENDING", "RUNNING"):
        time.sleep(0.5)
        r = requests.get(
            f"{WORKSPACE_HOST}/api/2.0/sql/statements/{stmt_id}",
            headers=_headers(),
            timeout=10,
        )
        r.raise_for_status()
        data = r.json()
    state = data.get("status", {}).get("state")
    if state != "SUCCEEDED":
        err = data.get("status", {}).get("error", {})
        raise RuntimeError(f"SQL {state}: {err.get('message', err)}")
    return data


def sql_rows(statement: str) -> list[dict[str, Any]]:
    """Helper: ejecuta y retorna lista de dicts {col: val}."""
    data = execute_sql(statement)
    cols = [c["name"] for c in data.get("manifest", {}).get("schema", {}).get("columns", [])]
    rows = data.get("result", {}).get("data_array") or []
    return [dict(zip(cols, row)) for row in rows]


# =====================================================================
# Affinity Tool · llama UC functions
# =====================================================================
def _arr(values: Optional[list[str]]) -> str:
    if not values:
        return "NULL"
    safe = [v.replace("'", "''") for v in values]
    return "array(" + ",".join(f"'{v}'" for v in safe) + ")"


def _i(v: Optional[int]) -> str:
    return "NULL" if v is None else str(int(v))


def _b(v: Optional[bool]) -> str:
    if v is None:
        return "NULL"
    return "true" if v else "false"


@dataclass
class AudienceFilters:
    """Filtros que la app pasa a todas las UC functions."""
    income_brackets: Optional[list[str]] = None
    lifecycle_stages: Optional[list[str]] = None
    personas: Optional[list[str]] = None
    states: Optional[list[str]] = None
    age_min: Optional[int] = None
    age_max: Optional[int] = None
    credit_score_min: Optional[int] = None
    income_min_mxn: Optional[int] = None
    has_credit_card: Optional[bool] = None
    crypto_investor: Optional[bool] = None
    ev_intent: Optional[bool] = None
    home_buyer_intent: Optional[bool] = None
    digital_banking_levels: Optional[list[str]] = None

    def to_sql_args(self, *, include_bool_filters: bool = True) -> str:
        parts = [
            f"income_brackets => {_arr(self.income_brackets)}",
            f"lifecycle_stages => {_arr(self.lifecycle_stages)}",
            f"personas => {_arr(self.personas)}",
            f"states => {_arr(self.states)}",
            f"age_min => {_i(self.age_min)}",
            f"age_max => {_i(self.age_max)}",
            f"credit_score_min => {_i(self.credit_score_min)}",
            f"income_min_mxn => {_i(self.income_min_mxn)}",
            f"digital_banking_levels => {_arr(self.digital_banking_levels)}",
        ]
        if include_bool_filters:
            parts.extend([
                f"has_credit_card_filter => {_b(self.has_credit_card)}",
                f"crypto_investor_filter => {_b(self.crypto_investor)}",
                f"ev_intent_filter => {_b(self.ev_intent)}",
                f"home_buyer_intent_filter => {_b(self.home_buyer_intent)}",
            ])
        return ",\n  ".join(parts)


class AffinityTool:
    """Wraps UC functions as Python-callable tools."""

    @staticmethod
    def audience_size(filters: AudienceFilters) -> dict[str, Any]:
        sql = f"""
        SELECT {CATALOG}.{SCHEMA}.audience_size(
          {filters.to_sql_args()}
        ) AS r
        """
        rows = sql_rows(sql)
        if not rows:
            return {"segment_count": 0, "total_population": 0, "pct_of_population": 0}
        raw = rows[0]["r"]
        # raw viene como string JSON
        return json.loads(raw) if isinstance(raw, str) else raw

    @staticmethod
    def find_top_affinities(filters: AudienceFilters, min_lift: float = 1.2, min_support: int = 500) -> list[dict[str, Any]]:
        sql = f"""
        SELECT * FROM {CATALOG}.{SCHEMA}.find_top_affinities(
          {filters.to_sql_args()},
          min_lift => {min_lift},
          min_support => {min_support}
        )
        """
        return sql_rows(sql)

    @staticmethod
    def recommend_channel(filters: AudienceFilters) -> list[dict[str, Any]]:
        sql = f"""
        SELECT * FROM {CATALOG}.{SCHEMA}.recommend_channel(
          {filters.to_sql_args()}
        )
        """
        return sql_rows(sql)

    @staticmethod
    def preview_audience_sample(filters: AudienceFilters, sample_size: int = 10) -> list[dict[str, Any]]:
        sql = f"""
        SELECT * FROM {CATALOG}.{SCHEMA}.preview_audience_sample(
          {filters.to_sql_args()},
          sample_size => {sample_size}
        )
        """
        return sql_rows(sql)


# =====================================================================
# Genie client (NL → SQL)
# =====================================================================
class GenieClient:
    """Cliente mínimo para Genie REST API. La app lo usa cuando la pregunta
    es exploratoria (no encaja en filtros estructurados)."""

    def __init__(self, space_id: str = GENIE_SPACE_ID):
        self.space_id = space_id

    def ask(self, question: str, conversation_id: Optional[str] = None) -> dict[str, Any]:
        if not self.space_id:
            return {"error": "GENIE_SPACE_ID no configurado", "answer": None}
        base = f"{WORKSPACE_HOST}/api/2.0/genie/spaces/{self.space_id}"
        if conversation_id:
            url = f"{base}/conversations/{conversation_id}/messages"
            payload = {"content": question}
        else:
            url = f"{base}/start-conversation"
            payload = {"content": question}
        r = requests.post(url, headers=_headers(), json=payload, timeout=30)
        if not r.ok:
            return {"error": f"Genie API {r.status_code}: {r.text[:200]}", "answer": None}
        return r.json()


# =====================================================================
# LLM (Claude via Foundation Models API)
# =====================================================================
def llm_chat(messages: list[dict[str, str]], max_tokens: int = 1500, tools: Optional[list[dict]] = None) -> dict[str, Any]:
    """Llama al endpoint de Foundation Models (formato OpenAI-compatible)."""
    if DEV_MODE:
        return {"role": "assistant", "content": "[DEV_MODE] stub respuesta del LLM"}
    url = f"{WORKSPACE_HOST}/serving-endpoints/{LLM_ENDPOINT}/invocations"
    payload = {"messages": messages, "max_tokens": max_tokens}
    if tools:
        payload["tools"] = tools
    r = requests.post(url, headers=_headers(), json=payload, timeout=60)
    r.raise_for_status()
    data = r.json()
    # OpenAI-style: choices[0].message
    if "choices" in data:
        return data["choices"][0]["message"]
    return data


# =====================================================================
# Supervisor Agent
# =====================================================================
SUPERVISOR_SYSTEM = """Eres el Supervisor Agent de un sistema multi-agente de audience intelligence para un banco mexicano.

Tu rol: traducir la pregunta del usuario (en español MX) a un plan estructurado que invoque las herramientas correctas.

Herramientas disponibles (todas son UC functions deterministas en Unity Catalog):
1. audience_size(filters) → cuenta y % de población del segmento.
2. find_top_affinities(filters, min_lift, min_support) → atributos que sobre-indexan vs baseline.
3. recommend_channel(filters) → canal preferido + engagement esperado.
4. compare_segments(filters_a, filters_b) → diferencias entre dos segmentos.
5. preview_audience_sample(filters, sample_size) → muestra de N clientes del segmento.

Reglas de negocio:
- "Cliente premium" = income_bracket IN ('Alto', 'Premium') AND credit_score >= 740.
- "Cliente digital" = digital_banking_usage = 'Alto'.
- "Score alto" = credit_score >= 740.
- "Audiencia activable" = >= 500 clientes.

Para CADA pregunta del usuario, devuelve un JSON con esta forma exacta:
{
  "thought": "1 línea explicando qué vas a hacer",
  "filters": {
    "income_brackets": null | ["Bajo","Medio Bajo","Medio","Medio Alto","Alto","Premium"],
    "lifecycle_stages": null | ["Adquisición","Activación","Engagement","Retención","Reactivación","Fuga"],
    "personas": null | ["Joven Digital","Premium Wealth","Familia Establecida","Senior Conservador","Base Pyramid","Mainstream"],
    "states": null | ["Ciudad de México", ...],
    "age_min": null | int,
    "age_max": null | int,
    "credit_score_min": null | int,
    "income_min_mxn": null | int,
    "has_credit_card": null | true | false,
    "crypto_investor": null | true | false,
    "ev_intent": null | true | false,
    "home_buyer_intent": null | true | false,
    "digital_banking_levels": null | ["Alto","Medio","Bajo"]
  },
  "tools_to_run": ["audience_size", "find_top_affinities", "recommend_channel", "preview_audience_sample"],
  "compare_with": null
}

- Incluye SIEMPRE "audience_size" en tools_to_run.
- Incluye "find_top_affinities" si la pregunta es sobre patrones/afinidades/qué los hace únicos.
- Incluye "recommend_channel" si la pregunta es sobre activación/canal/cómo contactarlos.
- Incluye "preview_audience_sample" si el usuario pide ejemplos/muestras.
- "compare_with" es null o un dict con los mismos filters para segmento B (cuando hay comparación).

NO inventes filtros. Si el usuario solo dice "premium", solo pon income_brackets + credit_score_min.

Responde SOLO con el JSON, sin markdown ni explicación adicional."""

SYNTHESIS_SYSTEM = """Eres un asistente de marketing senior. Recibes:
1. La pregunta original del usuario (español MX, tuteo).
2. Resultados de herramientas deterministas (audience_size, affinities, channel, etc.).

Redacta una respuesta concisa (3-5 oraciones + bullets) que:
- Empiece con el tamaño del segmento (count y % de la base).
- Liste 3-5 afinidades clave con su lift (formato: "Crypto investor: 2.4x más probable que la base").
- Dé recomendación de canal en 1 oración.
- Cierre con 1 línea accionable de marketing.

Tono: marketer, NO data scientist. NO uses em dashes ni jerga técnica. Usa números redondeados.
NO inventes datos: si una herramienta no retornó algo, omítelo."""


def supervisor_plan(question: str) -> dict[str, Any]:
    """Pide a Claude que devuelva el plan estructurado."""
    msg = llm_chat([
        {"role": "system", "content": SUPERVISOR_SYSTEM},
        {"role": "user", "content": question},
    ], max_tokens=800)
    content = msg.get("content", "")
    # Extrae JSON
    try:
        # Acepta tanto string JSON pelado como un envoltorio
        if isinstance(content, list):
            content = "".join(c.get("text", "") if isinstance(c, dict) else str(c) for c in content)
        # Busca el primer { ... }
        start = content.find("{")
        end = content.rfind("}")
        return json.loads(content[start : end + 1])
    except Exception as e:
        return {
            "thought": f"No pude parsear el plan: {e}",
            "filters": {},
            "tools_to_run": ["audience_size"],
            "compare_with": None,
        }


def run_tools(plan: dict[str, Any]) -> dict[str, Any]:
    """Ejecuta las herramientas indicadas por el plan."""
    f = AudienceFilters(**{k: v for k, v in (plan.get("filters") or {}).items() if v is not None})
    tools_to_run = plan.get("tools_to_run") or ["audience_size"]
    out: dict[str, Any] = {"filters": plan.get("filters", {})}
    try:
        if "audience_size" in tools_to_run:
            out["audience_size"] = AffinityTool.audience_size(f)
        if "find_top_affinities" in tools_to_run:
            out["affinities"] = AffinityTool.find_top_affinities(f, min_lift=1.2, min_support=300)
        if "recommend_channel" in tools_to_run:
            out["channels"] = AffinityTool.recommend_channel(f)
        if "preview_audience_sample" in tools_to_run:
            out["sample"] = AffinityTool.preview_audience_sample(f, sample_size=10)
    except Exception as e:
        out["error"] = str(e)
    return out


def synthesize(question: str, tool_results: dict[str, Any]) -> str:
    """Sintetiza la respuesta final natural."""
    msg = llm_chat([
        {"role": "system", "content": SYNTHESIS_SYSTEM},
        {"role": "user", "content": f"Pregunta: {question}\n\nResultados:\n{json.dumps(tool_results, ensure_ascii=False, indent=2)}"},
    ], max_tokens=1500)
    content = msg.get("content", "")
    if isinstance(content, list):
        content = "".join(c.get("text", "") if isinstance(c, dict) else str(c) for c in content)
    return content


@dataclass
class AgentResponse:
    question: str
    plan: dict[str, Any]
    tool_results: dict[str, Any]
    answer: str


def ask(question: str) -> AgentResponse:
    """Pipeline completo: question → plan → tools → synthesis."""
    plan = supervisor_plan(question)
    tool_results = run_tools(plan)
    answer = synthesize(question, tool_results)
    return AgentResponse(question=question, plan=plan, tool_results=tool_results, answer=answer)


if __name__ == "__main__":
    import sys
    q = " ".join(sys.argv[1:]) or "¿Cuántos clientes premium con score alto tenemos y qué los hace únicos?"
    print(f"\n>> {q}\n")
    r = ask(q)
    print("PLAN:", json.dumps(r.plan, ensure_ascii=False, indent=2))
    print("\nTOOLS:", json.dumps(r.tool_results, ensure_ascii=False, indent=2)[:2000])
    print("\nANSWER:\n", r.answer)
