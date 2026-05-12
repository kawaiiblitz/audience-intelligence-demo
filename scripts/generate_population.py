"""
Generador de población sintética para Audience Intelligence Demo.
Banca / Fintech México · 100K consumidores · ~55 atributos.

Output: data/population_attributes.parquet (uploadable a Unity Catalog)
"""
from __future__ import annotations

import numpy as np
import polars as pl
from pathlib import Path
from datetime import datetime, timedelta

SEED = 42
N = 100_000
OUT = Path(__file__).parent.parent / "data" / "population_attributes.parquet"

rng = np.random.default_rng(SEED)


def weighted(values, weights, n=N):
    weights = np.array(weights, dtype=float)
    weights = weights / weights.sum()
    return rng.choice(values, size=n, p=weights)


STATES = {
    "Ciudad de México": ["Coyoacán", "Benito Juárez", "Iztapalapa", "Cuauhtémoc", "Tlalpan", "Miguel Hidalgo"],
    "Estado de México": ["Naucalpan", "Ecatepec", "Toluca", "Tlalnepantla", "Nezahualcóyotl"],
    "Jalisco": ["Guadalajara", "Zapopan", "Tlaquepaque", "Tonalá"],
    "Nuevo León": ["Monterrey", "San Pedro", "San Nicolás", "Apodaca", "Guadalupe"],
    "Puebla": ["Puebla", "Cholula", "Tehuacán"],
    "Guanajuato": ["León", "Irapuato", "Celaya", "Guanajuato"],
    "Querétaro": ["Querétaro", "San Juan del Río"],
    "Yucatán": ["Mérida", "Valladolid"],
    "Veracruz": ["Veracruz", "Xalapa", "Coatzacoalcos"],
    "Baja California": ["Tijuana", "Mexicali", "Ensenada"],
    "Chihuahua": ["Chihuahua", "Ciudad Juárez"],
    "Sonora": ["Hermosillo", "Ciudad Obregón"],
    "Quintana Roo": ["Cancún", "Playa del Carmen"],
    "Coahuila": ["Saltillo", "Torreón"],
}
STATE_WEIGHTS = [22, 18, 9, 8, 5, 5, 4, 3, 4, 5, 4, 3, 5, 5]

# 1. Demographics
print("Generando demografía...")
state = weighted(list(STATES.keys()), STATE_WEIGHTS)
city = np.array([rng.choice(STATES[s]) for s in state])

age = rng.choice(
    list(range(18, 76)),
    size=N,
    p=np.array([3 if 25 <= a <= 45 else 2 if a < 60 else 1 for a in range(18, 76)])
    / sum(3 if 25 <= a <= 45 else 2 if a < 60 else 1 for a in range(18, 76)),
)
age_range = pl.Series(age).map_elements(
    lambda a: "18-24" if a < 25 else "25-34" if a < 35 else "35-44" if a < 45 else "45-54" if a < 55 else "55-64" if a < 65 else "65+",
    return_dtype=pl.Utf8,
).to_numpy()

gender = weighted(["F", "M", "Otro"], [49, 49, 2])
education = weighted(
    ["Preparatoria", "Licenciatura", "Posgrado", "Secundaria", "Doctorado"],
    [30, 45, 15, 8, 2],
)
marital_status = weighted(["Soltero", "Casado", "Unión libre", "Divorciado", "Viudo"], [38, 42, 12, 6, 2])
household_size = rng.integers(1, 7, size=N)
dependents = np.minimum(household_size - 1, rng.integers(0, 5, size=N))
employment_status = weighted(
    ["Empleado", "Independiente", "Empresario", "Pensionado", "Estudiante", "Desempleado"],
    [55, 18, 8, 8, 6, 5],
)
occupation_sector = weighted(
    ["Servicios", "Comercio", "Manufactura", "Tecnología", "Salud", "Educación", "Gobierno", "Finanzas", "Construcción", "Agro"],
    [25, 18, 12, 10, 8, 8, 7, 6, 4, 2],
)
urban_rural = np.where(rng.random(N) < 0.82, "Urbano", "Rural")

# 2. Financial
print("Generando perfil financiero...")
# Income tied to education + employment
income_base = rng.lognormal(mean=10.0, sigma=0.7, size=N)  # MXN mensual
ed_boost = np.where(education == "Doctorado", 2.8, np.where(education == "Posgrado", 1.8, np.where(education == "Licenciatura", 1.2, 1.0)))
emp_boost = np.where(employment_status == "Empresario", 1.6, np.where(employment_status == "Desempleado", 0.2, 1.0))
income_monthly_mxn = np.round(income_base * ed_boost * emp_boost).astype(int)
income_monthly_mxn = np.clip(income_monthly_mxn, 3000, 800_000)


def bracket_income(x):
    if x < 10_000:
        return "Bajo"
    if x < 25_000:
        return "Medio Bajo"
    if x < 50_000:
        return "Medio"
    if x < 100_000:
        return "Medio Alto"
    if x < 250_000:
        return "Alto"
    return "Premium"


income_bracket = np.array([bracket_income(x) for x in income_monthly_mxn])

# Credit score correlated with income + age + employment
score_base = 550 + (income_monthly_mxn / 800_000) * 250 + (np.clip(age - 18, 0, 40) / 40) * 60
score_noise = rng.normal(0, 40, size=N)
credit_score = np.clip(score_base + score_noise, 300, 850).astype(int)


def band_score(s):
    if s < 580:
        return "Pobre"
    if s < 670:
        return "Regular"
    if s < 740:
        return "Bueno"
    if s < 800:
        return "Muy Bueno"
    return "Excelente"


credit_score_band = np.array([band_score(s) for s in credit_score])

# Products: higher income / score → more products
prod_lambda = 1 + (credit_score - 300) / 200 + (income_monthly_mxn > 50_000).astype(int)
num_products = np.clip(rng.poisson(prod_lambda), 1, 9)

has_credit_card = (credit_score > 620) & (rng.random(N) < 0.85)
has_debit_card = rng.random(N) < 0.96
has_mortgage = (income_monthly_mxn > 25_000) & (age > 28) & (rng.random(N) < 0.22)
has_auto_loan = (income_monthly_mxn > 15_000) & (age > 24) & (rng.random(N) < 0.18)
has_personal_loan = rng.random(N) < 0.14
has_investment_account = (income_monthly_mxn > 30_000) & (rng.random(N) < 0.35)

monthly_avg_balance_mxn = np.round(income_monthly_mxn * rng.uniform(0.05, 1.8, size=N)).astype(int)
debt_to_income_ratio = np.round(rng.beta(2, 5, size=N) * 0.7, 3)
payment_default_history = rng.choice([0, 0, 0, 0, 0, 1, 1, 2, 3], size=N)
savings_rate = np.round(np.clip(rng.beta(2, 6, size=N) * 0.4, 0, 0.6), 3)
investment_appetite = weighted(["Conservador", "Moderado", "Agresivo"], [55, 32, 13])

# 3. Behavioral
print("Generando comportamiento...")
digital_banking_usage = weighted(["Alto", "Medio", "Bajo"], [42, 38, 20])
# Younger people more digital
younger = age < 40
digital_banking_usage = np.where(younger & (rng.random(N) < 0.4), "Alto", digital_banking_usage)

branch_visits_monthly = np.where(
    digital_banking_usage == "Alto",
    rng.integers(0, 2, size=N),
    np.where(digital_banking_usage == "Medio", rng.integers(0, 4, size=N), rng.integers(1, 7, size=N)),
)
app_sessions_monthly = np.where(
    digital_banking_usage == "Alto",
    rng.integers(20, 80, size=N),
    np.where(digital_banking_usage == "Medio", rng.integers(5, 25, size=N), rng.integers(0, 6, size=N)),
)
preferred_channel = np.where(
    digital_banking_usage == "Alto",
    rng.choice(["App", "Web"], size=N, p=[0.75, 0.25]),
    np.where(
        digital_banking_usage == "Medio",
        rng.choice(["App", "Web", "Sucursal", "Cajero"], size=N, p=[0.4, 0.25, 0.2, 0.15]),
        rng.choice(["Sucursal", "Cajero", "Teléfono"], size=N, p=[0.5, 0.35, 0.15]),
    ),
)
customer_tenure_months = rng.integers(1, 240, size=N)
last_transaction_days = np.where(rng.random(N) < 0.7, rng.integers(0, 7, size=N), rng.integers(8, 90, size=N))

# 4. Intent / Lifestyle
print("Generando intent y lifestyle...")
# These have realistic correlations
high_income = income_monthly_mxn > 50_000
travel_frequency = np.where(
    high_income & (rng.random(N) < 0.5),
    "Frecuente",
    np.where(rng.random(N) < 0.4, "Ocasional", np.where(rng.random(N) < 0.6, "Raro", "Nunca")),
)
international_traveler = (travel_frequency == "Frecuente") & (rng.random(N) < 0.7) | (rng.random(N) < 0.08)

online_shopping_propensity = np.clip(
    rng.normal(loc=np.where(younger, 7, 5), scale=2, size=N).round().astype(int), 1, 10
)
luxury_affinity = np.clip(
    rng.normal(loc=np.where(high_income, 7, 4), scale=2.5, size=N).round().astype(int), 1, 10
)
fitness_engagement = np.clip(rng.normal(loc=5, scale=2.5, size=N).round().astype(int), 1, 10)
wellness_engagement = np.clip(rng.normal(loc=5, scale=2.2, size=N).round().astype(int), 1, 10)

# Crypto: skewed young + high income + agresivo
crypto_prob = 0.05 + (younger * 0.15) + (high_income * 0.12) + ((investment_appetite == "Agresivo") * 0.25)
crypto_investor = rng.random(N) < np.clip(crypto_prob, 0, 0.7)

# EV intent: high income + sustainability + tech adopter
early_tech_adopter = rng.random(N) < (0.15 + younger * 0.15 + (investment_appetite == "Agresivo") * 0.1)
sustainability_conscious = rng.random(N) < (0.25 + (education == "Posgrado") * 0.2 + (age < 40) * 0.1)
ev_intent_prob = 0.05 + high_income * 0.2 + sustainability_conscious * 0.15 + early_tech_adopter * 0.15
ev_intent = rng.random(N) < np.clip(ev_intent_prob, 0, 0.7)

home_buyer_intent = (age >= 25) & (age <= 45) & (has_mortgage == False) & (income_monthly_mxn > 20_000) & (rng.random(N) < 0.35)
child_education_planning = (age >= 28) & (age <= 55) & (dependents >= 1) & (rng.random(N) < 0.55)
retirement_planning = (age >= 35) & (rng.random(N) < 0.4 + (age - 35) / 100)

# 5. Engagement
print("Generando engagement...")
email_open_rate = np.round(rng.beta(2, 4, size=N), 3)
sms_response_rate = np.round(rng.beta(1.5, 5, size=N), 3)
push_notification_engagement = np.where(
    digital_banking_usage == "Alto",
    np.round(rng.beta(3, 3, size=N), 3),
    np.round(rng.beta(1, 4, size=N), 3),
)
promo_redemption_rate = np.round(rng.beta(2, 6, size=N), 3)
nps_score = rng.integers(-20, 100, size=N)

# Churn risk: bigger if low engagement + few products + old last_tx
churn_base = 0.1 + (last_transaction_days / 90) * 0.4 + (num_products == 1) * 0.2 + (digital_banking_usage == "Bajo") * 0.15
churn_risk_score = np.clip(churn_base + rng.normal(0, 0.1, size=N), 0, 1).round(3)

ltv_base = (income_monthly_mxn / 1000) * 0.3 + num_products * 30 + (credit_score - 300) * 0.5
ltv_score = np.clip(ltv_base + rng.normal(0, 50, size=N), 0, 2000).round(1)

# 6. Lifecycle
print("Generando lifecycle...")


def lifecycle(tenure, last_tx, churn, n_prod):
    if tenure < 3:
        return "Adquisición"
    if tenure < 12 and n_prod <= 2:
        return "Activación"
    if last_tx > 60 and churn > 0.6:
        return "Fuga"
    if last_tx > 30:
        return "Reactivación"
    if churn > 0.4:
        return "Retención"
    return "Engagement"


lifecycle_stage = np.array(
    [lifecycle(t, l, c, n) for t, l, c, n in zip(customer_tenure_months, last_transaction_days, churn_risk_score, num_products)]
)

# Persona tag (derivada)
def persona(age, inc, score, digital, prod):
    if age < 30 and digital == "Alto":
        return "Joven Digital"
    if inc > 100_000 and score > 740:
        return "Premium Wealth"
    if 30 <= age <= 45 and prod >= 4:
        return "Familia Establecida"
    if age >= 55:
        return "Senior Conservador"
    if inc < 15_000:
        return "Base Pyramid"
    return "Mainstream"


persona_tag = np.array([persona(a, i, s, d, p) for a, i, s, d, p in zip(age, income_monthly_mxn, credit_score, digital_banking_usage, num_products)])

acquisition_channel = weighted(
    ["App", "Sucursal", "Referido", "Web", "Tele-marketing", "Partner"], [35, 25, 15, 12, 8, 5]
)
today = datetime(2026, 5, 11)
acquisition_date = np.array(
    [(today - timedelta(days=int(m * 30 + rng.integers(0, 30)))).date().isoformat() for m in customer_tenure_months]
)

# 7. Consumer ID
consumer_id = np.array([f"MX{1_000_000 + i:08d}" for i in range(N)])

df = pl.DataFrame({
    "consumer_id": consumer_id,
    # Demographics
    "age": age,
    "age_range": age_range,
    "gender": gender,
    "state": state,
    "city": city,
    "urban_rural": urban_rural,
    "education_level": education,
    "marital_status": marital_status,
    "household_size": household_size,
    "dependents": dependents,
    "employment_status": employment_status,
    "occupation_sector": occupation_sector,
    # Financial
    "income_monthly_mxn": income_monthly_mxn,
    "income_bracket": income_bracket,
    "credit_score": credit_score,
    "credit_score_band": credit_score_band,
    "num_products": num_products,
    "has_credit_card": has_credit_card,
    "has_debit_card": has_debit_card,
    "has_mortgage": has_mortgage,
    "has_auto_loan": has_auto_loan,
    "has_personal_loan": has_personal_loan,
    "has_investment_account": has_investment_account,
    "monthly_avg_balance_mxn": monthly_avg_balance_mxn,
    "debt_to_income_ratio": debt_to_income_ratio,
    "payment_default_history": payment_default_history,
    "savings_rate": savings_rate,
    "investment_appetite": investment_appetite,
    # Behavioral
    "digital_banking_usage": digital_banking_usage,
    "branch_visits_monthly": branch_visits_monthly,
    "app_sessions_monthly": app_sessions_monthly,
    "preferred_channel": preferred_channel,
    "customer_tenure_months": customer_tenure_months,
    "last_transaction_days": last_transaction_days,
    # Intent / Lifestyle
    "travel_frequency": travel_frequency,
    "international_traveler": international_traveler,
    "online_shopping_propensity": online_shopping_propensity,
    "luxury_affinity": luxury_affinity,
    "fitness_engagement": fitness_engagement,
    "wellness_engagement": wellness_engagement,
    "crypto_investor": crypto_investor,
    "early_tech_adopter": early_tech_adopter,
    "sustainability_conscious": sustainability_conscious,
    "ev_intent": ev_intent,
    "home_buyer_intent": home_buyer_intent,
    "child_education_planning": child_education_planning,
    "retirement_planning": retirement_planning,
    # Engagement
    "email_open_rate": email_open_rate,
    "sms_response_rate": sms_response_rate,
    "push_notification_engagement": push_notification_engagement,
    "promo_redemption_rate": promo_redemption_rate,
    "nps_score": nps_score,
    "churn_risk_score": churn_risk_score,
    "ltv_score": ltv_score,
    # Lifecycle
    "lifecycle_stage": lifecycle_stage,
    "persona_tag": persona_tag,
    "acquisition_channel": acquisition_channel,
    "acquisition_date": acquisition_date,
})

df = df.with_columns(pl.col("acquisition_date").str.to_date())

OUT.parent.mkdir(parents=True, exist_ok=True)
df.write_parquet(OUT)
print(f"\nGenerado: {OUT} · {df.shape[0]:,} filas · {df.shape[1]} columnas")
print(f"Tamaño: {OUT.stat().st_size / 1024 / 1024:.1f} MB")

# Quick stats sanity check
print("\nDistribuciones rápidas:")
print(df.group_by("income_bracket").len().sort("income_bracket"))
print(df.group_by("lifecycle_stage").len().sort("lifecycle_stage"))
print(df.group_by("persona_tag").len().sort("persona_tag"))
print(f"\nCrypto investors: {df['crypto_investor'].sum():,} ({df['crypto_investor'].mean()*100:.1f}%)")
print(f"EV intent: {df['ev_intent'].sum():,} ({df['ev_intent'].mean()*100:.1f}%)")
print(f"Home buyer intent: {df['home_buyer_intent'].sum():,} ({df['home_buyer_intent'].mean()*100:.1f}%)")
