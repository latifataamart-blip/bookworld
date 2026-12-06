-- ==========================================
-- BOOKWORLD - SCHEMA DE LA BASE FINALE
-- ==========================================

-- Activation des contraintes de clés étrangères

PRAGMA foreign_keys = ON;

-- ==========================================
-- 1. TABLE COUNTRIES
-- ==========================================

CREATE TABLE IF NOT EXISTS countries (
    country_code TEXT PRIMARY KEY NOT NULL,
    country_name TEXT NOT NULL
);

-- ==========================================
-- 2. TABLE EXCHANGE_RATES
-- ==========================================

CREATE TABLE IF NOT EXISTS exchange_rates (
    exchange_rate_id INTEGER PRIMARY KEY,
    base_currency TEXT NOT NULL,
    target_currency TEXT NOT NULL,
    exchange_date TEXT NOT NULL,
    exchange_rate REAL NOT NULL,

    UNIQUE (base_currency, target_currency, exchange_date),
    CHECK (exchange_rate > 0)
);


-- ==========================================
-- 3. TABLE SALES_BY_COUNTRY
-- ==========================================

CREATE TABLE IF NOT EXISTS sales_by_country (
    country_code TEXT PRIMARY KEY NOT NULL,
    country_name TEXT NOT NULL,
    total_orders INTEGER NOT NULL,
    total_quantity INTEGER NOT NULL,
    total_revenue_gbp REAL NOT NULL,
    total_revenue_eur REAL NOT NULL,
    exchange_rate_id INTEGER NOT NULL,

    FOREIGN KEY (country_code)
        REFERENCES countries (country_code),

    FOREIGN KEY (exchange_rate_id)
        REFERENCES exchange_rates (exchange_rate_id),

    CHECK (total_orders >= 0),
    CHECK (total_quantity >= 0),
    CHECK (total_revenue_gbp >= 0),
    CHECK (total_revenue_eur >= 0)
);