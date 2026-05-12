-- Setup: schema + volume en catalog existente para Audience Intelligence Demo
-- Workspace: fevm-serverless-stable-rtpa
-- Catalog: serverless_stable_rtpa_catalog (existente, evita issue de default storage)

CREATE SCHEMA IF NOT EXISTS serverless_stable_rtpa_catalog.audience_intelligence_mx
COMMENT 'Multi-Agent Audience Intelligence · Banca/Fintech MX · población sintética + agentes';

CREATE VOLUME IF NOT EXISTS serverless_stable_rtpa_catalog.audience_intelligence_mx.raw
COMMENT 'Landing zone para parquet de población sintética';
