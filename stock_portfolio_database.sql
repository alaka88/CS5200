-- Filename: stock_portfolio_final_project.sql
-- Purpose: Full dump for Stock & Portfolio DB 
-- PostgreSQL compatible (tested syntax for PG >= 12)
-- --------------------------------------------------
-- Set search path to ensure all objects are created in the stock_portfolio schema
SET search_path TO stock_portfolio;

ROLLBACK; 
DROP SCHEMA IF EXISTS stock_portfolio CASCADE;

-- Create schema
CREATE SCHEMA stock_portfolio;

-- ===========
-- 1) USERS table (system users / owners of portfolios)
-- ===========
CREATE TABLE users (
    user_id SERIAL PRIMARY KEY,
    username TEXT NOT NULL UNIQUE,
    email TEXT NOT NULL UNIQUE,
    full_name TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now()
);

-- ===========
-- 2) STOCKS table (master list of stocks)
-- ===========
CREATE TABLE stocks (
    stock_id SERIAL PRIMARY KEY,
    ticker VARCHAR(16) NOT NULL UNIQUE,
    stock_name TEXT NOT NULL,
    industry TEXT,
    exchange TEXT,
    market_cap BIGINT, -- in USD cents or whole USD (choose one)
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now()
);

-- ===========
-- 3) DAILY_PRICES table (historical price series)
--    price_id PK, references stocks(stock_id)
--    Includes computed daily_return (nullable if previous day price missing)
-- ===========
CREATE TABLE daily_prices (
    price_id SERIAL PRIMARY KEY,
    stock_id INTEGER NOT NULL REFERENCES stocks(stock_id) 
        ON UPDATE CASCADE ON DELETE CASCADE,
    price_date DATE NOT NULL,
    open NUMERIC(18,6) NOT NULL CHECK (open >= 0),
    high NUMERIC(18,6) NOT NULL CHECK (high >= 0),
    low NUMERIC(18,6) NOT NULL CHECK (low >= 0),
    close NUMERIC(18,6) NOT NULL CHECK (close >= 0),
    volume BIGINT DEFAULT 0 CHECK (volume >= 0),
    daily_return NUMERIC(12,8), -- (close / prev_close - 1) computed by trigger
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now(),
    UNIQUE (stock_id, price_date)
);

-- Index: frequent queries filter by stock_id and date range -> composite index
CREATE INDEX idx_daily_prices_stock_date ON daily_prices (stock_id, price_date);
-- Reason: support range queries like "prices for stock X between dates" and joins on stock+date.

-- ===========
-- 4) PORTFOLIOS table
-- ===========
CREATE TABLE portfolios (
    portfolio_id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(user_id)
        ON UPDATE CASCADE ON DELETE CASCADE,
    name TEXT NOT NULL,
    description TEXT,
    base_currency CHAR(3) DEFAULT 'USD',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now()
);

CREATE INDEX idx_portfolios_user ON portfolios (user_id);
-- Reason: quick lookup of portfolios by user

-- ===========
-- 5) PORTFOLIO_HOLDINGS table (associative entity for many-to-many)
--    weight: fraction (0..1) defining holding weight in a portfolio
-- ===========
CREATE TABLE portfolio_holdings (
    holding_id SERIAL PRIMARY KEY,
    portfolio_id INTEGER NOT NULL REFERENCES portfolios(portfolio_id)
        ON UPDATE CASCADE ON DELETE CASCADE,
    stock_id INTEGER NOT NULL REFERENCES stocks(stock_id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    weight NUMERIC(8,6) NOT NULL CHECK (weight >= 0 AND weight <= 1),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now(),
    UNIQUE (portfolio_id, stock_id)
);

-- Index: queries that join portfolio->holdings frequently
CREATE INDEX idx_holdings_portfolio ON portfolio_holdings (portfolio_id);
-- Reason: optimizing retrieval of holdings for a portfolio

-- Trigger: update portfolios.updated_at when holdings change (created/updated/deleted)
CREATE OR REPLACE FUNCTION fn_update_portfolio_timestamp()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
    UPDATE portfolios SET updated_at = now() WHERE portfolio_id = COALESCE(NEW.portfolio_id, OLD.portfolio_id);
    RETURN NULL; -- trigger AFTER, no row change
END;
$$;

CREATE TRIGGER trg_portfolio_timestamp_after_insert
AFTER INSERT ON portfolio_holdings
FOR EACH ROW EXECUTE FUNCTION fn_update_portfolio_timestamp();

CREATE TRIGGER trg_portfolio_timestamp_after_update
AFTER UPDATE ON portfolio_holdings
FOR EACH ROW EXECUTE FUNCTION fn_update_portfolio_timestamp();

CREATE TRIGGER trg_portfolio_timestamp_after_delete
AFTER DELETE ON portfolio_holdings
FOR EACH ROW EXECUTE FUNCTION fn_update_portfolio_timestamp();

-- ===========
-- 6) PORTFOLIO_RETURNS table (precomputed or stored summary returns)
--    Stores precomputed daily portfolio return for a portfolio on a given date
-- ===========
CREATE TABLE portfolio_returns (
    return_id SERIAL PRIMARY KEY,
    portfolio_id INTEGER NOT NULL REFERENCES portfolios(portfolio_id)
        ON UPDATE CASCADE ON DELETE CASCADE,
    return_date DATE NOT NULL,
    daily_return NUMERIC(14,8),    -- daily portfolio return
    cumulative_return NUMERIC(14,8), -- from portfolio inception or a base date
    computed_at TIMESTAMP WITH TIME ZONE DEFAULT now(),
    UNIQUE (portfolio_id, return_date)
);

-- Index: fast retrieval of a portfolio's returns (time series)
CREATE INDEX idx_portfolio_returns_pid_date ON portfolio_returns (portfolio_id, return_date);
-- Reason: queries like "get returns for portfolio X between dates Y and Z"

-- ===========
-- Helper: validate weights sum when needed (application-level or scheduled job).
-- We will show a sample function that checks if holdings for a portfolio sum to ~1.
-- ===========
CREATE OR REPLACE FUNCTION fn_check_portfolio_weights(p_portfolio_id INT)
RETURNS BOOLEAN LANGUAGE plpgsql AS $$
DECLARE
    total NUMERIC(10,6);
BEGIN
    SELECT COALESCE(SUM(weight), 0) INTO total FROM portfolio_holdings WHERE portfolio_id = p_portfolio_id;
    -- Allow a small rounding epsilon
    IF total < 0 OR total > 1.0001 THEN
        RETURN FALSE;
    END IF;
    RETURN TRUE;
EXCEPTION WHEN OTHERS THEN
    RETURN FALSE;
END;
$$;

-- ===========
-- Trigger: compute daily_return in daily_prices upon INSERT or UPDATE
-- ===========
CREATE OR REPLACE FUNCTION fn_compute_daily_return()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
DECLARE
    prev_close NUMERIC(18,6);
BEGIN
    -- find latest previous close for same stock strictly before NEW.price_date
    SELECT close INTO prev_close FROM daily_prices 
    WHERE stock_id = NEW.stock_id AND price_date < NEW.price_date
    ORDER BY price_date DESC LIMIT 1;

    IF FOUND AND prev_close IS NOT NULL AND prev_close > 0 THEN
        NEW.daily_return := (NEW.close - prev_close) / prev_close;
    ELSE
        NEW.daily_return := NULL; -- cannot compute (first available price)
    END IF;
    RETURN NEW;
EXCEPTION WHEN OTHERS THEN
    -- In case of unexpected error, log and set daily_return NULL
    RAISE NOTICE 'Error computing daily return for stock % on %: %', NEW.stock_id, NEW.price_date, SQLERRM;
    NEW.daily_return := NULL;
    RETURN NEW;
END;
$$;

-- Use BEFORE INSERT OR UPDATE to set NEW.daily_return before row is stored
CREATE TRIGGER trg_compute_daily_return
BEFORE INSERT OR UPDATE ON daily_prices
FOR EACH ROW EXECUTE FUNCTION fn_compute_daily_return();

-- ===========
-- Function: compute portfolio return for a single date (on-the-fly)
--   Weighted sum of stock daily_returns available for that date.
--   Returns NULL if insufficient data (i.e., no holdings returns available).
-- ===========
CREATE OR REPLACE FUNCTION fn_compute_portfolio_daily_return(p_portfolio_id INT, p_date DATE)
RETURNS NUMERIC LANGUAGE plpgsql AS $$
DECLARE
    rec RECORD;
    weighted_sum NUMERIC(20,10) := 0;
    total_weight_present NUMERIC(20,10) := 0;
BEGIN
    -- iterate holdings and sum weight * stock daily_return for that date
    FOR rec IN
        SELECT h.weight, dp.daily_return
        FROM portfolio_holdings h
        JOIN daily_prices dp ON dp.stock_id = h.stock_id AND dp.price_date = p_date
        WHERE h.portfolio_id = p_portfolio_id
    LOOP
        IF rec.daily_return IS NOT NULL THEN
            weighted_sum := weighted_sum + (rec.weight * rec.daily_return);
            total_weight_present := total_weight_present + rec.weight;
        END IF;
    END LOOP;

    IF total_weight_present = 0 THEN
        RETURN NULL; -- no data to compute
    END IF;

    -- If total weight present < 1 because some holdings have no price data,
    -- we scale the weighted sum to reflect only present holdings (optional policy).
    -- Here we return the weighted_sum / total_weight_present to normalize,
    -- then multiply by total_weight_present to reflect actual portfolio exposure,
    -- i.e., effectively: weighted_sum  (this is a design decision).
    RETURN weighted_sum;
EXCEPTION WHEN OTHERS THEN
    RAISE NOTICE 'Error computing portfolio daily return for % on %: %', p_portfolio_id, p_date, SQLERRM;
    RETURN NULL;
END;
$$;

-- ===========
-- Sample data 
-- ===========
-- Users
INSERT INTO users (username, email, full_name) VALUES
('mango', 'mango@gmail.com', 'Mango Chen'),
('banana', 'banana@gmail.com', 'Banana Johnson'),
('cabbage', 'cabbage@gmail.com', 'Cabbage Smith');

-- Stocks (10 stocks: demonstrates uniqueness & index use)
INSERT INTO stocks (ticker, stock_name, industry, exchange, market_cap) VALUES
('AAPL', 'Apple Inc.', 'Technology', 'NASDAQ', 2500000000000),
('MSFT', 'Microsoft Corp.', 'Technology', 'NASDAQ', 2200000000000),
('GOOGL', 'Alphabet Inc.', 'Communication Services', 'NASDAQ', 1500000000000),
('AMZN', 'Amazon.com, Inc.', 'Consumer Discretionary', 'NASDAQ', 1700000000000),
('TSLA', 'Tesla, Inc.', 'Automotive', 'NASDAQ', 800000000000),
('JPM', 'JPMorgan Chase & Co.', 'Financials', 'NYSE', 450000000000),
('V', 'Visa Inc.', 'Financials', 'NYSE', 450000000000),
('WMT', 'Walmart Inc.', 'Consumer Staples', 'NYSE', 400000000000),
('DIS', 'Walt Disney Co.', 'Communication Services', 'NYSE', 200000000000),
('NFLX', 'Netflix, Inc.', 'Communication Services', 'NASDAQ', 150000000000);

-- Daily prices (a small timeseries for several stocks)
-- We'll add 10 rows across multiple stocks/dates
INSERT INTO daily_prices (stock_id, price_date, open, high, low, close, volume) VALUES
-- AAPL series
((SELECT stock_id FROM stocks WHERE ticker='AAPL'),'2025-10-01', 170.00,171.50,169.00,171.20, 80000000),
((SELECT stock_id FROM stocks WHERE ticker='AAPL'),'2025-10-02', 171.30,172.00,170.10,170.90, 70000000),
-- MSFT series
((SELECT stock_id FROM stocks WHERE ticker='MSFT'),'2025-10-01', 330.00,333.00,329.00,332.50, 25000000),
((SELECT stock_id FROM stocks WHERE ticker='MSFT'),'2025-10-02', 332.60,334.00,331.50,333.00, 22000000),
-- GOOGL series
((SELECT stock_id FROM stocks WHERE ticker='GOOGL'),'2025-10-01', 135.00,136.00,134.00,135.50, 1500000),
((SELECT stock_id FROM stocks WHERE ticker='GOOGL'),'2025-10-02', 135.60,136.80,135.20,136.10, 1400000),
-- AMZN series
((SELECT stock_id FROM stocks WHERE ticker='AMZN'),'2025-10-01', 140.00,142.00,139.00,141.75, 5000000),
((SELECT stock_id FROM stocks WHERE ticker='AMZN'),'2025-10-02', 141.80,143.00,140.50,142.60, 4800000),
-- TSLA single day (no prev day -> return NULL)
((SELECT stock_id FROM stocks WHERE ticker='TSLA'),'2025-10-02', 220.00,225.00,219.00,224.10, 30000000);

-- Portfolios
INSERT INTO portfolios (user_id, name, description) VALUES
((SELECT user_id FROM users WHERE username='mango'), 'Mango Tech Focus', 'Concentrated tech portfolio'),
((SELECT user_id FROM users WHERE username='banana'), 'Banana Balanced', 'Mixed large caps'),
((SELECT user_id FROM users WHERE username='cabbage'), 'Cabbage Longterm', 'Dividend & growth');

-- Portfolio holdings (weights sum around 1)
-- Alice: AAPL 0.5, MSFT 0.3, GOOGL 0.2
INSERT INTO portfolio_holdings (portfolio_id, stock_id, weight) VALUES
((SELECT portfolio_id FROM portfolios WHERE name='Mango Tech Focus'), (SELECT stock_id FROM stocks WHERE ticker='AAPL'), 0.5),
((SELECT portfolio_id FROM portfolios WHERE name='Mango Tech Focus'), (SELECT stock_id FROM stocks WHERE ticker='MSFT'), 0.3),
((SELECT portfolio_id FROM portfolios WHERE name='Mango Tech Focus'), (SELECT stock_id FROM stocks WHERE ticker='GOOGL'), 0.2);

-- Bob: AMZN 0.4, TSLA 0.2, JPM 0.4
INSERT INTO portfolio_holdings (portfolio_id, stock_id, weight) VALUES
((SELECT portfolio_id FROM portfolios WHERE name='Banana Balanced'), (SELECT stock_id FROM stocks WHERE ticker='AMZN'), 0.4),
((SELECT portfolio_id FROM portfolios WHERE name='Banana Balanced'), (SELECT stock_id FROM stocks WHERE ticker='TSLA'), 0.2),
((SELECT portfolio_id FROM portfolios WHERE name='Banana Balanced'), (SELECT stock_id FROM stocks WHERE ticker='JPM'), 0.4);

-- Carol: V 0.25, WMT 0.25, DIS 0.25, NFLX 0.25
INSERT INTO portfolio_holdings (portfolio_id, stock_id, weight) VALUES
((SELECT portfolio_id FROM portfolios WHERE name='Cabbage Longterm'), (SELECT stock_id FROM stocks WHERE ticker='V'), 0.25),
((SELECT portfolio_id FROM portfolios WHERE name='Cabbage Longterm'), (SELECT stock_id FROM stocks WHERE ticker='WMT'), 0.25),
((SELECT portfolio_id FROM portfolios WHERE name='Cabbage Longterm'), (SELECT stock_id FROM stocks WHERE ticker='DIS'), 0.25),
((SELECT portfolio_id FROM portfolios WHERE name='Cabbage Longterm'), (SELECT stock_id FROM stocks WHERE ticker='NFLX'), 0.25);

-- Portfolio returns (precomputed examples)
INSERT INTO portfolio_returns (portfolio_id, return_date, daily_return, cumulative_return) VALUES
((SELECT portfolio_id FROM portfolios WHERE name='Mango Tech Focus'), '2025-10-01', 0.0120, 0.0120),
((SELECT portfolio_id FROM portfolios WHERE name='Mango Tech Focus'), '2025-10-02', -0.0015, 0.01045),
((SELECT portfolio_id FROM portfolios WHERE name='Banana Balanced'),    '2025-10-02', 0.0072, 0.0072),
((SELECT portfolio_id FROM portfolios WHERE name='Cabbage Longterm'),  '2025-10-02', -0.0020, -0.0020);

-- ===========
-- Index suggestions & rationale 
-- ===========
-- Additional index: unique index on stocks.ticker already exists by UNIQUE constraint.
CREATE INDEX IF NOT EXISTS idx_daily_prices_stock_date_desc ON daily_prices (stock_id, price_date DESC);

-- ===========
-- Example: a stored procedure to refresh portfolio_returns for a specific date range
--    It computes daily returns for portfolios using fn_compute_portfolio_daily_return and
--    upserts into portfolio_returns table.
-- ===========
CREATE OR REPLACE FUNCTION sp_refresh_portfolio_returns(p_start_date DATE, p_end_date DATE)
RETURNS VOID LANGUAGE plpgsql AS $$
DECLARE
    pid INT;
    d DATE;
    computed NUMERIC;
BEGIN
    IF p_start_date IS NULL OR p_end_date IS NULL OR p_start_date > p_end_date THEN
        RAISE EXCEPTION 'Invalid date range for sp_refresh_portfolio_returns: % - %', p_start_date, p_end_date;
    END IF;

    FOR pid IN SELECT portfolio_id FROM portfolios LOOP
        d := p_start_date;
        WHILE d <= p_end_date LOOP
            BEGIN
                computed := fn_compute_portfolio_daily_return(pid, d);
                IF computed IS NOT NULL THEN
                    INSERT INTO portfolio_returns (portfolio_id, return_date, daily_return, computed_at)
                    VALUES (pid, d, computed, now())
                    ON CONFLICT (portfolio_id, return_date) DO UPDATE
                    SET daily_return = EXCLUDED.daily_return, computed_at = EXCLUDED.computed_at;
                END IF;
            EXCEPTION WHEN OTHERS THEN
                RAISE NOTICE 'Error computing return for portfolio % on %: %', pid, d, SQLERRM;
                -- continue with next date/portfolio
            END;
            d := d + INTERVAL '1 day';
        END LOOP;
    END LOOP;
END;
$$;

-- ===========
-- Example error-handling wrapper for import tasks (illustrative)
-- ===========
-- A simple wrapper to insert a stock with basic error-handling and return the id
CREATE OR REPLACE FUNCTION fn_insert_stock_safe(p_ticker TEXT, p_name TEXT, p_industry TEXT, p_exchange TEXT, p_market_cap BIGINT)
RETURNS INTEGER LANGUAGE plpgsql AS $$
DECLARE
    new_id INTEGER;
BEGIN
    INSERT INTO stocks (ticker, name, industry, exchange, market_cap)
    VALUES (upper(trim(p_ticker)), p_name, p_industry, p_exchange, p_market_cap)
    RETURNING stock_id INTO new_id;
    RETURN new_id;
EXCEPTION WHEN unique_violation THEN
    -- If ticker exists, return existing id
    SELECT stock_id INTO new_id FROM stocks WHERE ticker = upper(trim(p_ticker));
    RETURN new_id;
WHEN OTHERS THEN
    RAISE NOTICE 'fn_insert_stock_safe error: %', SQLERRM;
    RETURN NULL;
END;
$$;

-- Check portfolio weight validity
SELECT fn_check_portfolio_weights(portfolio_id), name
FROM portfolios;

COMMIT;

-- End of file