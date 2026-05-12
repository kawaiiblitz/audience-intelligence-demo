-- Grants para que el service principal de la app pueda leer y ejecutar.
-- Service principal: 79e954dc-0ea8-4105-a417-bd95bbacbdcb (app-5l8ykf audience-intelligence)

GRANT USE CATALOG ON CATALOG serverless_stable_rtpa_catalog TO `79e954dc-0ea8-4105-a417-bd95bbacbdcb`;
GRANT USE SCHEMA ON SCHEMA serverless_stable_rtpa_catalog.audience_intelligence_mx TO `79e954dc-0ea8-4105-a417-bd95bbacbdcb`;
GRANT SELECT ON TABLE serverless_stable_rtpa_catalog.audience_intelligence_mx.population_attributes TO `79e954dc-0ea8-4105-a417-bd95bbacbdcb`;
GRANT SELECT ON VIEW serverless_stable_rtpa_catalog.audience_intelligence_mx.population_baseline_rates TO `79e954dc-0ea8-4105-a417-bd95bbacbdcb`;
GRANT READ VOLUME ON VOLUME serverless_stable_rtpa_catalog.audience_intelligence_mx.raw TO `79e954dc-0ea8-4105-a417-bd95bbacbdcb`;
GRANT EXECUTE ON FUNCTION serverless_stable_rtpa_catalog.audience_intelligence_mx.audience_size TO `79e954dc-0ea8-4105-a417-bd95bbacbdcb`;
GRANT EXECUTE ON FUNCTION serverless_stable_rtpa_catalog.audience_intelligence_mx.find_top_affinities TO `79e954dc-0ea8-4105-a417-bd95bbacbdcb`;
GRANT EXECUTE ON FUNCTION serverless_stable_rtpa_catalog.audience_intelligence_mx.recommend_channel TO `79e954dc-0ea8-4105-a417-bd95bbacbdcb`;
GRANT EXECUTE ON FUNCTION serverless_stable_rtpa_catalog.audience_intelligence_mx.compare_segments TO `79e954dc-0ea8-4105-a417-bd95bbacbdcb`;
GRANT EXECUTE ON FUNCTION serverless_stable_rtpa_catalog.audience_intelligence_mx.preview_audience_sample TO `79e954dc-0ea8-4105-a417-bd95bbacbdcb`;
