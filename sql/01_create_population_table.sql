-- Crear tabla Delta population_attributes desde el parquet del volume.
-- Cada statement corre en sesión separada → nombres totalmente calificados.

DROP TABLE IF EXISTS serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes;

CREATE TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes
USING DELTA
TBLPROPERTIES (delta.dataSkippingNumIndexedCols = 64)
COMMENT 'Tabla maestra de población sintética. 100K consumidores mexicanos con atributos demográficos, financieros, comportamentales, lifestyle/intent y engagement. Usar para construir audiencias y análisis de afinidad.'
AS
SELECT * FROM read_files(
  '/Volumes/serverless_stable_rtpa_catalog/audience_intelligence_mx/raw/population_attributes.parquet',
  format => 'parquet'
);

ALTER TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes ALTER COLUMN consumer_id COMMENT 'Identificador único del consumidor';
ALTER TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes ALTER COLUMN age COMMENT 'Edad en años';
ALTER TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes ALTER COLUMN age_range COMMENT 'Rango de edad: 18-24, 25-34, 35-44, 45-54, 55-64, 65+';
ALTER TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes ALTER COLUMN gender COMMENT 'Género: F, M, Otro';
ALTER TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes ALTER COLUMN state COMMENT 'Estado de residencia (México). Valores como Ciudad de México, Nuevo León, Jalisco, etc.';
ALTER TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes ALTER COLUMN city COMMENT 'Ciudad de residencia';
ALTER TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes ALTER COLUMN urban_rural COMMENT 'Zona: Urbano o Rural';
ALTER TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes ALTER COLUMN education_level COMMENT 'Nivel educativo: Secundaria, Preparatoria, Licenciatura, Posgrado, Doctorado';
ALTER TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes ALTER COLUMN marital_status COMMENT 'Estado civil: Soltero, Casado, Unión libre, Divorciado, Viudo';
ALTER TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes ALTER COLUMN household_size COMMENT 'Número de personas en el hogar';
ALTER TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes ALTER COLUMN dependents COMMENT 'Número de dependientes económicos';
ALTER TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes ALTER COLUMN employment_status COMMENT 'Situación laboral: Empleado, Independiente, Empresario, Pensionado, Estudiante, Desempleado';
ALTER TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes ALTER COLUMN occupation_sector COMMENT 'Sector de ocupación: Servicios, Comercio, Manufactura, Tecnología, Salud, Educación, Gobierno, Finanzas, Construcción, Agro';
ALTER TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes ALTER COLUMN income_monthly_mxn COMMENT 'Ingreso mensual en pesos mexicanos (MXN)';
ALTER TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes ALTER COLUMN income_bracket COMMENT 'Segmento socioeconómico por ingreso: Bajo, Medio Bajo, Medio, Medio Alto, Alto, Premium';
ALTER TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes ALTER COLUMN credit_score COMMENT 'Score crediticio (300-850)';
ALTER TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes ALTER COLUMN credit_score_band COMMENT 'Banda del score: Pobre (<580), Regular (580-669), Bueno (670-739), Muy Bueno (740-799), Excelente (800+)';
ALTER TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes ALTER COLUMN num_products COMMENT 'Número de productos bancarios contratados';
ALTER TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes ALTER COLUMN has_credit_card COMMENT 'TRUE si tiene tarjeta de crédito';
ALTER TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes ALTER COLUMN has_debit_card COMMENT 'TRUE si tiene tarjeta de débito';
ALTER TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes ALTER COLUMN has_mortgage COMMENT 'TRUE si tiene crédito hipotecario activo';
ALTER TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes ALTER COLUMN has_auto_loan COMMENT 'TRUE si tiene crédito automotriz';
ALTER TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes ALTER COLUMN has_personal_loan COMMENT 'TRUE si tiene crédito personal';
ALTER TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes ALTER COLUMN has_investment_account COMMENT 'TRUE si tiene cuenta de inversión / wealth';
ALTER TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes ALTER COLUMN monthly_avg_balance_mxn COMMENT 'Saldo promedio mensual en cuenta (MXN)';
ALTER TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes ALTER COLUMN debt_to_income_ratio COMMENT 'Ratio deuda / ingreso (0-1)';
ALTER TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes ALTER COLUMN payment_default_history COMMENT 'Atrasos de pago en últimos 12 meses';
ALTER TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes ALTER COLUMN savings_rate COMMENT 'Tasa de ahorro mensual (% del ingreso, 0-1)';
ALTER TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes ALTER COLUMN investment_appetite COMMENT 'Perfil de inversión: Conservador, Moderado, Agresivo';
ALTER TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes ALTER COLUMN digital_banking_usage COMMENT 'Uso de banca digital: Alto, Medio, Bajo';
ALTER TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes ALTER COLUMN branch_visits_monthly COMMENT 'Visitas mensuales a sucursal';
ALTER TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes ALTER COLUMN app_sessions_monthly COMMENT 'Sesiones mensuales en la app móvil';
ALTER TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes ALTER COLUMN preferred_channel COMMENT 'Canal preferido: App, Web, Sucursal, Cajero, Teléfono';
ALTER TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes ALTER COLUMN customer_tenure_months COMMENT 'Antigüedad como cliente en meses';
ALTER TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes ALTER COLUMN last_transaction_days COMMENT 'Días desde la última transacción';
ALTER TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes ALTER COLUMN travel_frequency COMMENT 'Frecuencia de viaje: Frecuente, Ocasional, Raro, Nunca';
ALTER TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes ALTER COLUMN international_traveler COMMENT 'TRUE si viaja al extranjero';
ALTER TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes ALTER COLUMN online_shopping_propensity COMMENT 'Propensión a compras online (1-10, escala)';
ALTER TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes ALTER COLUMN luxury_affinity COMMENT 'Afinidad a productos de lujo (1-10)';
ALTER TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes ALTER COLUMN fitness_engagement COMMENT 'Engagement con fitness (1-10)';
ALTER TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes ALTER COLUMN wellness_engagement COMMENT 'Engagement con wellness/salud (1-10)';
ALTER TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes ALTER COLUMN crypto_investor COMMENT 'TRUE si invierte en criptomonedas';
ALTER TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes ALTER COLUMN early_tech_adopter COMMENT 'TRUE si adopta tecnología temprano (early adopter)';
ALTER TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes ALTER COLUMN sustainability_conscious COMMENT 'TRUE si tiene conciencia de sustentabilidad';
ALTER TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes ALTER COLUMN ev_intent COMMENT 'TRUE si tiene intención de comprar auto eléctrico (EV)';
ALTER TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes ALTER COLUMN home_buyer_intent COMMENT 'TRUE si tiene intención de comprar casa';
ALTER TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes ALTER COLUMN child_education_planning COMMENT 'TRUE si está planeando educación de hijos';
ALTER TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes ALTER COLUMN retirement_planning COMMENT 'TRUE si está planeando retiro';
ALTER TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes ALTER COLUMN email_open_rate COMMENT 'Tasa de apertura de email (0-1)';
ALTER TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes ALTER COLUMN sms_response_rate COMMENT 'Tasa de respuesta a SMS (0-1)';
ALTER TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes ALTER COLUMN push_notification_engagement COMMENT 'Engagement con push notifications (0-1)';
ALTER TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes ALTER COLUMN promo_redemption_rate COMMENT 'Tasa de redención de promociones (0-1)';
ALTER TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes ALTER COLUMN nps_score COMMENT 'Net Promoter Score (-100 a 100)';
ALTER TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes ALTER COLUMN churn_risk_score COMMENT 'Score de riesgo de fuga (0-1, mayor = más riesgo)';
ALTER TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes ALTER COLUMN ltv_score COMMENT 'Customer Lifetime Value score';
ALTER TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes ALTER COLUMN lifecycle_stage COMMENT 'Etapa del ciclo de vida: Adquisición, Activación, Engagement, Retención, Reactivación, Fuga';
ALTER TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes ALTER COLUMN persona_tag COMMENT 'Persona derivada: Joven Digital, Premium Wealth, Familia Establecida, Senior Conservador, Base Pyramid, Mainstream';
ALTER TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes ALTER COLUMN acquisition_channel COMMENT 'Canal de adquisición original: App, Sucursal, Referido, Web, Tele-marketing, Partner';
ALTER TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes ALTER COLUMN acquisition_date COMMENT 'Fecha de alta como cliente';

CREATE OR REPLACE VIEW serverless_stable_rtpa_catalog.audience_intelligence_mx.population_baseline_rates
COMMENT 'Tasas globales (baseline) de atributos clave. Usado por el Affinity Agent para calcular lift.'
AS
SELECT
  COUNT(*) AS total_population,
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
  AVG(CAST(child_education_planning AS DOUBLE)) AS rate_child_education,
  AVG(income_monthly_mxn) AS avg_income,
  AVG(credit_score) AS avg_credit_score,
  AVG(churn_risk_score) AS avg_churn_risk,
  AVG(ltv_score) AS avg_ltv
FROM serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes;

SELECT * FROM serverless_stable_rtpa_catalog.audience_intelligence_mx.population_baseline_rates;
