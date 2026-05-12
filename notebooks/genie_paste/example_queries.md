# Ejemplos para Genie Space · Audience Intelligence Banca MX

Pega cada par (pregunta, SQL) en la sección **Sample Queries** del Genie Space.

---

### ¿Cuántos clientes premium tenemos?

```sql
SELECT serverless_stable_rtpa_catalog.audience_intelligence_mx.audience_size(
  income_brackets => array('Alto', 'Premium'),
  credit_score_min => 740
) AS audiencia;
```

### ¿Cuántos jóvenes digitales hay en la base?

```sql
SELECT serverless_stable_rtpa_catalog.audience_intelligence_mx.audience_size(
  personas => array('Joven Digital'),
  digital_banking_levels => array('Alto')
) AS audiencia;
```

### Tamaño de la audiencia con intención de comprar auto eléctrico

```sql
SELECT serverless_stable_rtpa_catalog.audience_intelligence_mx.audience_size(
  ev_intent_filter => true
) AS audiencia;
```

### ¿Cuántos clientes en CDMX y Nuevo León tienen intención de comprar casa?

```sql
SELECT serverless_stable_rtpa_catalog.audience_intelligence_mx.audience_size(
  states => array('Ciudad de México', 'Nuevo León'),
  home_buyer_intent_filter => true
) AS audiencia;
```

### Cuenta clientes mayores de 55 años que aún no son digitales

```sql
SELECT serverless_stable_rtpa_catalog.audience_intelligence_mx.audience_size(
  age_min => 55,
  digital_banking_levels => array('Bajo')
) AS audiencia;
```

### ¿Qué hace únicos a los clientes premium con score alto?

```sql
SELECT * FROM serverless_stable_rtpa_catalog.audience_intelligence_mx.find_top_affinities(
  income_brackets => array('Alto', 'Premium'),
  credit_score_min => 740,
  min_lift => 1.2,
  min_support => 50
);
```

### Qué patrones tienen los jóvenes digitales en CDMX

```sql
SELECT * FROM serverless_stable_rtpa_catalog.audience_intelligence_mx.find_top_affinities(
  personas => array('Joven Digital'),
  states => array('Ciudad de México')
);
```

### Top afinidades de la audiencia con intención EV

```sql
SELECT * FROM serverless_stable_rtpa_catalog.audience_intelligence_mx.find_top_affinities(
  income_brackets => array('Medio Alto', 'Alto', 'Premium'),
  min_lift => 1.3
);
```

### ¿Qué caracteriza a los clientes en riesgo de fuga?

```sql
SELECT * FROM serverless_stable_rtpa_catalog.audience_intelligence_mx.find_top_affinities(
  lifecycle_stages => array('Fuga', 'Reactivación')
);
```

### ¿Por qué canal contactar a clientes premium?

```sql
SELECT * FROM serverless_stable_rtpa_catalog.audience_intelligence_mx.recommend_channel(
  income_brackets => array('Alto', 'Premium')
);
```

### Canal recomendado para Senior Conservador

```sql
SELECT * FROM serverless_stable_rtpa_catalog.audience_intelligence_mx.recommend_channel(
  personas => array('Senior Conservador')
);
```

### Mejor canal para clientes en Fuga

```sql
SELECT * FROM serverless_stable_rtpa_catalog.audience_intelligence_mx.recommend_channel(
  lifecycle_stages => array('Fuga')
);
```

### Compara clientes premium vs base de pirámide

```sql
SELECT * FROM serverless_stable_rtpa_catalog.audience_intelligence_mx.compare_segments(
  segment_a_income_brackets => array('Alto', 'Premium'),
  segment_b_income_brackets => array('Bajo', 'Medio Bajo')
);
```

### Diferencia entre Joven Digital y Senior Conservador

```sql
SELECT * FROM serverless_stable_rtpa_catalog.audience_intelligence_mx.compare_segments(
  segment_a_personas => array('Joven Digital'),
  segment_b_personas => array('Senior Conservador')
);
```

### Muéstrame 10 clientes ejemplo del segmento premium digital

```sql
SELECT * FROM serverless_stable_rtpa_catalog.audience_intelligence_mx.preview_audience_sample(
  income_brackets => array('Alto', 'Premium'),
  digital_banking_levels => array('Alto'),
  sample_size => 10
);
```

### Distribución de clientes por etapa de ciclo de vida

```sql
SELECT lifecycle_stage, COUNT(*) AS clientes,
  ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 1) AS pct
FROM serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes
GROUP BY lifecycle_stage
ORDER BY clientes DESC;
```

### Distribución por persona

```sql
SELECT persona_tag, COUNT(*) AS clientes,
  AVG(income_monthly_mxn) AS ingreso_promedio,
  AVG(credit_score) AS score_promedio,
  AVG(ltv_score) AS ltv_promedio
FROM serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes
GROUP BY persona_tag
ORDER BY ltv_promedio DESC;
```

### Top 10 estados con más clientes premium

```sql
SELECT state, COUNT(*) AS clientes
FROM serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes
WHERE income_bracket IN ('Alto', 'Premium')
GROUP BY state
ORDER BY clientes DESC
LIMIT 10;
```

### Clientes con intención EV y sustentables, agrupados por estado

```sql
SELECT state, COUNT(*) AS clientes,
  AVG(income_monthly_mxn) AS ingreso_promedio
FROM serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes
WHERE ev_intent = true AND sustainability_conscious = true
GROUP BY state
ORDER BY clientes DESC;
```

### Cuáles clientes tienen alto LTV y bajo número de productos (oportunidad cross-sell)

```sql
SELECT
  persona_tag,
  COUNT(*) AS clientes,
  AVG(ltv_score) AS ltv_promedio,
  AVG(num_products) AS productos_promedio
FROM serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes
WHERE ltv_score > 500 AND num_products <= 2
GROUP BY persona_tag
ORDER BY clientes DESC;
```

### Crypto investors por edad e ingreso

```sql
SELECT age_range, income_bracket, COUNT(*) AS clientes
FROM serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes
WHERE crypto_investor = true
GROUP BY age_range, income_bracket
ORDER BY age_range, income_bracket;
```

### Engagement promedio por canal preferido

```sql
SELECT preferred_channel,
  COUNT(*) AS clientes,
  ROUND(AVG(email_open_rate), 3) AS email_open,
  ROUND(AVG(push_notification_engagement), 3) AS push_eng,
  ROUND(AVG(promo_redemption_rate), 3) AS promo_redem
FROM serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes
GROUP BY preferred_channel
ORDER BY clientes DESC;
```

### Clientes con churn alto pero LTV alto (alta prioridad de retención)

```sql
SELECT persona_tag, lifecycle_stage,
  COUNT(*) AS clientes,
  AVG(churn_risk_score) AS churn_promedio,
  AVG(ltv_score) AS ltv_promedio
FROM serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes
WHERE churn_risk_score > 0.5 AND ltv_score > 400
GROUP BY persona_tag, lifecycle_stage
ORDER BY clientes DESC;
```

### Ingreso promedio por estado civil y persona

```sql
SELECT persona_tag, marital_status,
  AVG(income_monthly_mxn) AS ingreso_promedio,
  COUNT(*) AS clientes
FROM serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes
GROUP BY persona_tag, marital_status
ORDER BY persona_tag, ingreso_promedio DESC;
```

### Patrones de Familia Establecida con hipoteca

```sql
WITH segmento AS (
  SELECT * FROM serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes
  WHERE persona_tag = 'Familia Establecida' AND has_mortgage = true
)
SELECT
  COUNT(*) AS tamano,
  AVG(income_monthly_mxn) AS ingreso_promedio,
  AVG(credit_score) AS score_promedio,
  AVG(CAST(child_education_planning AS DOUBLE)) AS pct_planea_educacion,
  AVG(CAST(home_buyer_intent AS DOUBLE)) AS pct_quiere_otra_casa
FROM segmento;
```
