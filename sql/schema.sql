CREATE TABLE IF NOT EXISTS trade_data (
    reporter VARCHAR(100) NOT NULL,
    partner VARCHAR(100) NOT NULL,
    hs_code VARCHAR(4) NOT NULL,
    product VARCHAR(500),
    year INTEGER NOT NULL,
    trade_flow VARCHAR(10) NOT NULL,
    trade_value NUMERIC(20, 4) NOT NULL,
    source VARCHAR(200) NOT NULL,
    retrieved_at TIMESTAMPTZ NOT NULL,
    reporter_code VARCHAR(10) NOT NULL,
    partner_code VARCHAR(100) NOT NULL,
    PRIMARY KEY (reporter, partner, hs_code, year, trade_flow, source)
);

CREATE TABLE IF NOT EXISTS acquisition_log (
    id BIGSERIAL PRIMARY KEY,
    request_key VARCHAR(500) NOT NULL,
    reporter_code VARCHAR(10) NOT NULL,
    partner_code VARCHAR(100) NOT NULL,
    hs_code VARCHAR(20),
    year INTEGER NOT NULL,
    trade_flow VARCHAR(10) NOT NULL,
    status VARCHAR(20) NOT NULL,
    http_status INTEGER,
    record_count INTEGER,
    message TEXT,
    retrieved_at TIMESTAMPTZ NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_acquisition_log_status
    ON acquisition_log(status);

CREATE TABLE IF NOT EXISTS trade_data_processed (
    reporter VARCHAR(100) NOT NULL,
    partner VARCHAR(100) NOT NULL,
    hs_code VARCHAR(4) NOT NULL,
    product VARCHAR(500),
    year INTEGER NOT NULL,
    trade_flow VARCHAR(10) NOT NULL,
    trade_value NUMERIC(20, 4),
    unit VARCHAR(10) NOT NULL,
    source VARCHAR(200) NOT NULL,
    retrieved_at TIMESTAMPTZ,
    quality_status VARCHAR(20) NOT NULL,
    PRIMARY KEY (reporter, partner, hs_code, year, trade_flow, source)
);

CREATE TABLE IF NOT EXISTS data_quality_report (
    metric VARCHAR(100) PRIMARY KEY,
    value TEXT
);
