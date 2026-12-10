-- ==========================================
-- BOOKWORLD - REQUETES SQL
-- ==========================================

-- 1. Extraction des pays actifs
-- name: active_countries
SELECT country_code, country_name
FROM countries
WHERE is_active = 1;

-- 2. Extraction du référentiel pour enrichir les ventes
-- name: countries_reference
SELECT country_code, country_name
FROM countries;