-- =====================================================================
-- UC Functions (Tools) para Multi-Agent Audience Intelligence
-- =====================================================================
-- Todas las funciones están en serverless_stable_rtpa_catalog.audience_intelligence_mx
-- Filtros tipados (ARRAY<STRING>, INT, BOOLEAN) para que el LLM pueda
-- invocarlas con type safety. Cada función está pensada para ser
-- registrada como tool en el agente.

-- ---------------------------------------------------------------------
-- TOOL 1: audience_size
-- Calcula el tamaño de la audiencia para un set de filtros.
-- ---------------------------------------------------------------------
CREATE OR REPLACE FUNCTION serverless_stable_rtpa_catalog.audience_intelligence_mx.audience_size(
  income_brackets ARRAY<STRING> DEFAULT NULL  COMMENT 'Filtra por segmento socioeconómico. Valores: Bajo, Medio Bajo, Medio, Medio Alto, Alto, Premium',
  lifecycle_stages ARRAY<STRING> DEFAULT NULL  COMMENT 'Filtra por etapa de ciclo de vida: Adquisición, Activación, Engagement, Retención, Reactivación, Fuga',
  personas ARRAY<STRING> DEFAULT NULL  COMMENT 'Filtra por persona: Joven Digital, Premium Wealth, Familia Establecida, Senior Conservador, Base Pyramid, Mainstream',
  states ARRAY<STRING> DEFAULT NULL  COMMENT 'Filtra por estado mexicano, ej. ["Ciudad de México", "Nuevo León"]',
  age_min INT DEFAULT NULL  COMMENT 'Edad mínima',
  age_max INT DEFAULT NULL  COMMENT 'Edad máxima',
  credit_score_min INT DEFAULT NULL  COMMENT 'Score crediticio mínimo (300-850)',
  income_min_mxn INT DEFAULT NULL  COMMENT 'Ingreso mensual mínimo en MXN',
  has_credit_card_filter BOOLEAN DEFAULT NULL  COMMENT 'Filtra clientes con/sin tarjeta de crédito',
  crypto_investor_filter BOOLEAN DEFAULT NULL  COMMENT 'Filtra inversionistas en cripto',
  ev_intent_filter BOOLEAN DEFAULT NULL  COMMENT 'Filtra con intención de comprar auto eléctrico',
  home_buyer_intent_filter BOOLEAN DEFAULT NULL  COMMENT 'Filtra con intención de comprar casa',
  digital_banking_levels ARRAY<STRING> DEFAULT NULL  COMMENT 'Filtra por uso de banca digital: Alto, Medio, Bajo'
)
RETURNS STRUCT<segment_count: BIGINT, total_population: BIGINT, pct_of_population: DOUBLE>
COMMENT 'Calcula tamaño de audiencia dado un set de filtros. Retorna count absoluto y % de la población. Usar para responder preguntas tipo: "cuántos clientes hay con score > 700 y propensión EV".'
RETURN (
  SELECT STRUCT(
    COUNT(*) AS segment_count,
    (SELECT COUNT(*) FROM serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes) AS total_population,
    COUNT(*) * 1.0 / (SELECT COUNT(*) FROM serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes) AS pct_of_population
  )
  FROM serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes
  WHERE (income_brackets IS NULL OR array_contains(income_brackets, income_bracket))
    AND (lifecycle_stages IS NULL OR array_contains(lifecycle_stages, lifecycle_stage))
    AND (personas IS NULL OR array_contains(personas, persona_tag))
    AND (states IS NULL OR array_contains(states, state))
    AND (age_min IS NULL OR age >= age_min)
    AND (age_max IS NULL OR age <= age_max)
    AND (credit_score_min IS NULL OR credit_score >= credit_score_min)
    AND (income_min_mxn IS NULL OR income_monthly_mxn >= income_min_mxn)
    AND (has_credit_card_filter IS NULL OR has_credit_card = has_credit_card_filter)
    AND (crypto_investor_filter IS NULL OR crypto_investor = crypto_investor_filter)
    AND (ev_intent_filter IS NULL OR ev_intent = ev_intent_filter)
    AND (home_buyer_intent_filter IS NULL OR home_buyer_intent = home_buyer_intent_filter)
    AND (digital_banking_levels IS NULL OR array_contains(digital_banking_levels, digital_banking_usage))
);


-- ---------------------------------------------------------------------
-- TOOL 2: find_top_affinities
-- Identifica top atributos que sobre-indexan (lift > 1) en el segmento
-- vs baseline poblacional. Inspirado en el Affinity Agent del blog.
-- ---------------------------------------------------------------------
CREATE OR REPLACE FUNCTION serverless_stable_rtpa_catalog.audience_intelligence_mx.find_top_affinities(
  income_brackets ARRAY<STRING> DEFAULT NULL,
  lifecycle_stages ARRAY<STRING> DEFAULT NULL,
  personas ARRAY<STRING> DEFAULT NULL,
  states ARRAY<STRING> DEFAULT NULL,
  age_min INT DEFAULT NULL,
  age_max INT DEFAULT NULL,
  credit_score_min INT DEFAULT NULL,
  income_min_mxn INT DEFAULT NULL,
  digital_banking_levels ARRAY<STRING> DEFAULT NULL,
  has_credit_card_filter BOOLEAN DEFAULT NULL,
  crypto_investor_filter BOOLEAN DEFAULT NULL,
  ev_intent_filter BOOLEAN DEFAULT NULL,
  home_buyer_intent_filter BOOLEAN DEFAULT NULL,
  min_lift DOUBLE DEFAULT 1.2  COMMENT 'Umbral mínimo de lift para reportar (default 1.2 = 20% sobre baseline)',
  min_support BIGINT DEFAULT 500  COMMENT 'Tamaño mínimo del segmento para considerar el resultado estadísticamente útil'
)
RETURNS TABLE(
  attribute_name STRING,
  segment_rate DOUBLE,
  baseline_rate DOUBLE,
  lift DOUBLE,
  segment_size BIGINT,
  interpretation STRING
)
COMMENT 'Encuentra atributos donde el segmento sobre-indexa vs baseline. Lift = segment_rate / baseline_rate. Lift de 2.5 significa que el atributo aparece 2.5x más en el segmento que en la población general. Equivalente al Affinity Agent del blog Databricks.'
RETURN (
  WITH segment AS (
    SELECT *
    FROM serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes
    WHERE (income_brackets IS NULL OR array_contains(income_brackets, income_bracket))
      AND (lifecycle_stages IS NULL OR array_contains(lifecycle_stages, lifecycle_stage))
      AND (personas IS NULL OR array_contains(personas, persona_tag))
      AND (states IS NULL OR array_contains(states, state))
      AND (age_min IS NULL OR age >= age_min)
      AND (age_max IS NULL OR age <= age_max)
      AND (credit_score_min IS NULL OR credit_score >= credit_score_min)
      AND (income_min_mxn IS NULL OR income_monthly_mxn >= income_min_mxn)
      AND (digital_banking_levels IS NULL OR array_contains(digital_banking_levels, digital_banking_usage))
      AND (has_credit_card_filter IS NULL OR has_credit_card = has_credit_card_filter)
      AND (crypto_investor_filter IS NULL OR crypto_investor = crypto_investor_filter)
      AND (ev_intent_filter IS NULL OR ev_intent = ev_intent_filter)
      AND (home_buyer_intent_filter IS NULL OR home_buyer_intent = home_buyer_intent_filter)
  ),
  segment_size_cte AS (
    SELECT COUNT(*) AS n FROM segment
  ),
  baseline AS (
    SELECT * FROM serverless_stable_rtpa_catalog.audience_intelligence_mx.population_baseline_rates
  ),
  segment_rates AS (
    SELECT
      AVG(CAST(has_credit_card AS DOUBLE)) AS rate_credit_card,
      AVG(CAST(has_mortgage AS DOUBLE)) AS rate_mortgage,
      AVG(CAST(has_auto_loan AS DOUBLE)) AS rate_auto_loan,
      AVG(CAST(has_investment_account AS DOUBLE)) AS rate_investment_account,
      AVG(CAST(crypto_investor AS DOUBLE)) AS rate_crypto,
      AVG(CAST(ev_intent AS DOUBLE)) AS rate_ev_intent,
      AVG(CAST(home_buyer_intent AS DOUBLE)) AS rate_home_buyer_intent,
      AVG(CAST(international_traveler AS DOUBLE)) AS rate_international_traveler,
      AVG(CAST(early_tech_adopter AS DOUBLE)) AS rate_early_tech_adopter,
      AVG(CAST(sustainability_conscious AS DOUBLE)) AS rate_sustainability,
      AVG(CAST(retirement_planning AS DOUBLE)) AS rate_retirement_planning,
      AVG(CAST(child_education_planning AS DOUBLE)) AS rate_child_education
    FROM segment
  ),
  unioned AS (
    SELECT 'has_credit_card' AS attr, s.rate_credit_card AS sr, b.rate_credit_card AS br FROM segment_rates s, baseline b
    UNION ALL SELECT 'has_mortgage', s.rate_mortgage, b.rate_mortgage FROM segment_rates s, baseline b
    UNION ALL SELECT 'has_auto_loan', s.rate_auto_loan, b.rate_auto_loan FROM segment_rates s, baseline b
    UNION ALL SELECT 'has_investment_account', s.rate_investment_account, b.rate_investment_account FROM segment_rates s, baseline b
    UNION ALL SELECT 'crypto_investor', s.rate_crypto, b.rate_crypto FROM segment_rates s, baseline b
    UNION ALL SELECT 'ev_intent', s.rate_ev_intent, b.rate_ev_intent FROM segment_rates s, baseline b
    UNION ALL SELECT 'home_buyer_intent', s.rate_home_buyer_intent, b.rate_home_buyer_intent FROM segment_rates s, baseline b
    UNION ALL SELECT 'international_traveler', s.rate_international_traveler, b.rate_international_traveler FROM segment_rates s, baseline b
    UNION ALL SELECT 'early_tech_adopter', s.rate_early_tech_adopter, b.rate_early_tech_adopter FROM segment_rates s, baseline b
    UNION ALL SELECT 'sustainability_conscious', s.rate_sustainability, b.rate_sustainability FROM segment_rates s, baseline b
    UNION ALL SELECT 'retirement_planning', s.rate_retirement_planning, b.rate_retirement_planning FROM segment_rates s, baseline b
    UNION ALL SELECT 'child_education_planning', s.rate_child_education, b.rate_child_education FROM segment_rates s, baseline b
  )
  SELECT
    attr AS attribute_name,
    ROUND(sr, 4) AS segment_rate,
    ROUND(br, 4) AS baseline_rate,
    ROUND(sr / NULLIF(br, 0), 2) AS lift,
    (SELECT n FROM segment_size_cte) AS segment_size,
    CASE
      WHEN sr / NULLIF(br, 0) >= 2 THEN CONCAT('Sobre-indexa fuerte: ', CAST(ROUND((sr/br - 1) * 100, 0) AS STRING), '% más que población general')
      WHEN sr / NULLIF(br, 0) >= 1.3 THEN CONCAT('Sobre-indexa: ', CAST(ROUND((sr/br - 1) * 100, 0) AS STRING), '% más que población general')
      WHEN sr / NULLIF(br, 0) >= 1.1 THEN CONCAT('Ligeramente sobre-indexado: +', CAST(ROUND((sr/br - 1) * 100, 0) AS STRING), '%')
      WHEN sr / NULLIF(br, 0) <= 0.7 THEN CONCAT('Sub-indexa: ', CAST(ROUND((1 - sr/br) * 100, 0) AS STRING), '% menos que población general')
      ELSE 'En línea con baseline'
    END AS interpretation
  FROM unioned
  WHERE br > 0
    AND sr / br >= min_lift
    AND (SELECT n FROM segment_size_cte) >= min_support
  ORDER BY lift DESC
);


-- ---------------------------------------------------------------------
-- TOOL 3: recommend_channel
-- Recomienda el canal y el momento óptimo para activar el segmento.
-- ---------------------------------------------------------------------
CREATE OR REPLACE FUNCTION serverless_stable_rtpa_catalog.audience_intelligence_mx.recommend_channel(
  income_brackets ARRAY<STRING> DEFAULT NULL,
  lifecycle_stages ARRAY<STRING> DEFAULT NULL,
  personas ARRAY<STRING> DEFAULT NULL,
  states ARRAY<STRING> DEFAULT NULL,
  age_min INT DEFAULT NULL,
  age_max INT DEFAULT NULL,
  credit_score_min INT DEFAULT NULL,
  income_min_mxn INT DEFAULT NULL,
  digital_banking_levels ARRAY<STRING> DEFAULT NULL,
  has_credit_card_filter BOOLEAN DEFAULT NULL,
  crypto_investor_filter BOOLEAN DEFAULT NULL,
  ev_intent_filter BOOLEAN DEFAULT NULL,
  home_buyer_intent_filter BOOLEAN DEFAULT NULL
)
RETURNS TABLE(
  channel STRING,
  share_of_segment DOUBLE,
  expected_engagement DOUBLE,
  recommendation STRING
)
COMMENT 'Para el segmento dado, retorna canales preferidos y su engagement esperado (compuesto de email open, sms response, push, promo redemption). Usar para definir activación.'
RETURN (
  WITH segment AS (
    SELECT *
    FROM serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes
    WHERE (income_brackets IS NULL OR array_contains(income_brackets, income_bracket))
      AND (lifecycle_stages IS NULL OR array_contains(lifecycle_stages, lifecycle_stage))
      AND (personas IS NULL OR array_contains(personas, persona_tag))
      AND (states IS NULL OR array_contains(states, state))
      AND (age_min IS NULL OR age >= age_min)
      AND (age_max IS NULL OR age <= age_max)
      AND (credit_score_min IS NULL OR credit_score >= credit_score_min)
      AND (income_min_mxn IS NULL OR income_monthly_mxn >= income_min_mxn)
      AND (digital_banking_levels IS NULL OR array_contains(digital_banking_levels, digital_banking_usage))
      AND (has_credit_card_filter IS NULL OR has_credit_card = has_credit_card_filter)
      AND (crypto_investor_filter IS NULL OR crypto_investor = crypto_investor_filter)
      AND (ev_intent_filter IS NULL OR ev_intent = ev_intent_filter)
      AND (home_buyer_intent_filter IS NULL OR home_buyer_intent = home_buyer_intent_filter)
  ),
  by_channel AS (
    SELECT
      preferred_channel,
      COUNT(*) AS n,
      AVG((email_open_rate + sms_response_rate + push_notification_engagement + promo_redemption_rate) / 4.0) AS eng
    FROM segment
    GROUP BY preferred_channel
  ),
  total AS (SELECT COUNT(*) AS n FROM segment)
  SELECT
    preferred_channel AS channel,
    ROUND(n * 1.0 / (SELECT n FROM total), 4) AS share_of_segment,
    ROUND(eng, 4) AS expected_engagement,
    CASE
      WHEN preferred_channel = 'App' AND eng > 0.3 THEN 'Push notification + deep link in-app, ventana 19-22 hrs'
      WHEN preferred_channel = 'App' THEN 'Push notification con CTA en app, ventana 19-22 hrs'
      WHEN preferred_channel = 'Web' THEN 'Email + retargeting display, evitar fines de semana'
      WHEN preferred_channel = 'Sucursal' THEN 'Brief a fuerza de venta + impresión PDV en sucursal'
      WHEN preferred_channel = 'Cajero' THEN 'Mensaje pre-roll en pantalla de cajero'
      WHEN preferred_channel = 'Teléfono' THEN 'Outbound call center, ventana 10-13 hrs'
      ELSE 'Canal mixto'
    END AS recommendation
  FROM by_channel
  ORDER BY n DESC
);


-- ---------------------------------------------------------------------
-- TOOL 4: compare_segments
-- Compara dos segmentos (A y B) y retorna atributos diferenciadores.
-- ---------------------------------------------------------------------
CREATE OR REPLACE FUNCTION serverless_stable_rtpa_catalog.audience_intelligence_mx.compare_segments(
  segment_a_income_brackets ARRAY<STRING> DEFAULT NULL,
  segment_a_lifecycle_stages ARRAY<STRING> DEFAULT NULL,
  segment_a_personas ARRAY<STRING> DEFAULT NULL,
  segment_a_age_min INT DEFAULT NULL,
  segment_a_age_max INT DEFAULT NULL,
  segment_b_income_brackets ARRAY<STRING> DEFAULT NULL,
  segment_b_lifecycle_stages ARRAY<STRING> DEFAULT NULL,
  segment_b_personas ARRAY<STRING> DEFAULT NULL,
  segment_b_age_min INT DEFAULT NULL,
  segment_b_age_max INT DEFAULT NULL
)
RETURNS TABLE(metric STRING, segment_a_value DOUBLE, segment_b_value DOUBLE, delta_pct DOUBLE)
COMMENT 'Compara dos segmentos A y B en métricas clave (ingreso, score, productos, churn, LTV, engagement). Retorna delta % B vs A.'
RETURN (
  WITH a AS (
    SELECT * FROM serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes
    WHERE (segment_a_income_brackets IS NULL OR array_contains(segment_a_income_brackets, income_bracket))
      AND (segment_a_lifecycle_stages IS NULL OR array_contains(segment_a_lifecycle_stages, lifecycle_stage))
      AND (segment_a_personas IS NULL OR array_contains(segment_a_personas, persona_tag))
      AND (segment_a_age_min IS NULL OR age >= segment_a_age_min)
      AND (segment_a_age_max IS NULL OR age <= segment_a_age_max)
  ),
  b AS (
    SELECT * FROM serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes
    WHERE (segment_b_income_brackets IS NULL OR array_contains(segment_b_income_brackets, income_bracket))
      AND (segment_b_lifecycle_stages IS NULL OR array_contains(segment_b_lifecycle_stages, lifecycle_stage))
      AND (segment_b_personas IS NULL OR array_contains(segment_b_personas, persona_tag))
      AND (segment_b_age_min IS NULL OR age >= segment_b_age_min)
      AND (segment_b_age_max IS NULL OR age <= segment_b_age_max)
  ),
  metrics_a AS (
    SELECT
      AVG(income_monthly_mxn) AS m_income,
      AVG(credit_score) AS m_score,
      AVG(num_products) AS m_prod,
      AVG(churn_risk_score) AS m_churn,
      AVG(ltv_score) AS m_ltv,
      AVG(email_open_rate) AS m_email,
      AVG(CAST(crypto_investor AS DOUBLE)) AS m_crypto,
      AVG(CAST(ev_intent AS DOUBLE)) AS m_ev
    FROM a
  ),
  metrics_b AS (
    SELECT
      AVG(income_monthly_mxn) AS m_income,
      AVG(credit_score) AS m_score,
      AVG(num_products) AS m_prod,
      AVG(churn_risk_score) AS m_churn,
      AVG(ltv_score) AS m_ltv,
      AVG(email_open_rate) AS m_email,
      AVG(CAST(crypto_investor AS DOUBLE)) AS m_crypto,
      AVG(CAST(ev_intent AS DOUBLE)) AS m_ev
    FROM b
  )
  SELECT * FROM (
    SELECT 'avg_income_mxn' AS metric, a.m_income, b.m_income, ROUND((b.m_income / NULLIF(a.m_income, 0) - 1) * 100, 1) FROM metrics_a a, metrics_b b
    UNION ALL SELECT 'avg_credit_score', a.m_score, b.m_score, ROUND((b.m_score / NULLIF(a.m_score, 0) - 1) * 100, 1) FROM metrics_a a, metrics_b b
    UNION ALL SELECT 'avg_num_products', a.m_prod, b.m_prod, ROUND((b.m_prod / NULLIF(a.m_prod, 0) - 1) * 100, 1) FROM metrics_a a, metrics_b b
    UNION ALL SELECT 'avg_churn_risk', a.m_churn, b.m_churn, ROUND((b.m_churn / NULLIF(a.m_churn, 0) - 1) * 100, 1) FROM metrics_a a, metrics_b b
    UNION ALL SELECT 'avg_ltv', a.m_ltv, b.m_ltv, ROUND((b.m_ltv / NULLIF(a.m_ltv, 0) - 1) * 100, 1) FROM metrics_a a, metrics_b b
    UNION ALL SELECT 'avg_email_open_rate', a.m_email, b.m_email, ROUND((b.m_email / NULLIF(a.m_email, 0) - 1) * 100, 1) FROM metrics_a a, metrics_b b
    UNION ALL SELECT 'crypto_rate', a.m_crypto, b.m_crypto, ROUND((b.m_crypto / NULLIF(a.m_crypto, 0) - 1) * 100, 1) FROM metrics_a a, metrics_b b
    UNION ALL SELECT 'ev_intent_rate', a.m_ev, b.m_ev, ROUND((b.m_ev / NULLIF(a.m_ev, 0) - 1) * 100, 1) FROM metrics_a a, metrics_b b
  )
);


-- ---------------------------------------------------------------------
-- TOOL 5: persist_audience
-- Materializa el segmento como tabla Delta nueva (para activación).
-- En la demo, retorna el SQL que se ejecutaría (sin escribir realmente).
-- ---------------------------------------------------------------------
CREATE OR REPLACE FUNCTION serverless_stable_rtpa_catalog.audience_intelligence_mx.preview_audience_sample(
  income_brackets ARRAY<STRING> DEFAULT NULL,
  lifecycle_stages ARRAY<STRING> DEFAULT NULL,
  personas ARRAY<STRING> DEFAULT NULL,
  states ARRAY<STRING> DEFAULT NULL,
  age_min INT DEFAULT NULL,
  age_max INT DEFAULT NULL,
  credit_score_min INT DEFAULT NULL,
  income_min_mxn INT DEFAULT NULL,
  digital_banking_levels ARRAY<STRING> DEFAULT NULL,
  has_credit_card_filter BOOLEAN DEFAULT NULL,
  crypto_investor_filter BOOLEAN DEFAULT NULL,
  ev_intent_filter BOOLEAN DEFAULT NULL,
  home_buyer_intent_filter BOOLEAN DEFAULT NULL,
  sample_size INT DEFAULT 10
)
RETURNS TABLE(
  consumer_id STRING,
  age INT,
  state STRING,
  income_bracket STRING,
  credit_score INT,
  persona_tag STRING,
  preferred_channel STRING,
  ltv_score DOUBLE
)
COMMENT 'Retorna sample de hasta N consumidores del segmento. Útil para mostrar al usuario qué tipo de personas hay en el segmento antes de activar.'
RETURN (
  WITH ranked AS (
    SELECT
      consumer_id,
      CAST(age AS INT) AS age,
      state,
      income_bracket,
      CAST(credit_score AS INT) AS credit_score,
      persona_tag,
      preferred_channel,
      ltv_score,
      ROW_NUMBER() OVER (ORDER BY ltv_score DESC) AS rn
    FROM serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes
    WHERE (income_brackets IS NULL OR array_contains(income_brackets, income_bracket))
      AND (lifecycle_stages IS NULL OR array_contains(lifecycle_stages, lifecycle_stage))
      AND (personas IS NULL OR array_contains(personas, persona_tag))
      AND (states IS NULL OR array_contains(states, state))
      AND (age_min IS NULL OR age >= age_min)
      AND (age_max IS NULL OR age <= age_max)
      AND (credit_score_min IS NULL OR credit_score >= credit_score_min)
      AND (income_min_mxn IS NULL OR income_monthly_mxn >= income_min_mxn)
      AND (digital_banking_levels IS NULL OR array_contains(digital_banking_levels, digital_banking_usage))
      AND (has_credit_card_filter IS NULL OR has_credit_card = has_credit_card_filter)
      AND (crypto_investor_filter IS NULL OR crypto_investor = crypto_investor_filter)
      AND (ev_intent_filter IS NULL OR ev_intent = ev_intent_filter)
      AND (home_buyer_intent_filter IS NULL OR home_buyer_intent = home_buyer_intent_filter)
  )
  SELECT consumer_id, age, state, income_bracket, credit_score, persona_tag, preferred_channel, ltv_score
  FROM ranked
  WHERE rn <= COALESCE(sample_size, 10)
);
