-- Financial Data Pipeline Database Schema
-- This script initializes the database with required tables and indexes

-- Create stock_prices table for storing historical OHLCV data
CREATE TABLE IF NOT EXISTS stock_prices (
    id SERIAL PRIMARY KEY,
    ticker VARCHAR(10) NOT NULL,
    date DATE NOT NULL,
    open DECIMAL(12, 4),
    high DECIMAL(12, 4),
    low DECIMAL(12, 4),
    close DECIMAL(12, 4),
    volume BIGINT,
    adjusted_close DECIMAL(12, 4),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT unique_ticker_date UNIQUE(ticker, date)
);

-- Create indexes for efficient querying
CREATE INDEX IF NOT EXISTS idx_ticker ON stock_prices(ticker);
CREATE INDEX IF NOT EXISTS idx_date ON stock_prices(date);
CREATE INDEX IF NOT EXISTS idx_ticker_date ON stock_prices(ticker, date);

-- Create data_quality_log table for tracking data issues
CREATE TABLE IF NOT EXISTS data_quality_log (
    id SERIAL PRIMARY KEY,
    ticker VARCHAR(10) NOT NULL,
    date DATE NOT NULL,
    issue_type VARCHAR(50) NOT NULL,
    issue_description TEXT,
    severity VARCHAR(20) DEFAULT 'INFO',
    detected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_dq_ticker ON data_quality_log(ticker);
CREATE INDEX IF NOT EXISTS idx_dq_severity ON data_quality_log(severity);

-- Create pipeline_runs table for tracking pipeline executions
CREATE TABLE IF NOT EXISTS pipeline_runs (
    id SERIAL PRIMARY KEY,
    run_id VARCHAR(50) UNIQUE NOT NULL,
    tickers TEXT[],
    start_date DATE,
    end_date DATE,
    status VARCHAR(20) NOT NULL,
    records_fetched INTEGER DEFAULT 0,
    records_inserted INTEGER DEFAULT 0,
    records_updated INTEGER DEFAULT 0,
    errors TEXT,
    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_run_status ON pipeline_runs(status);
CREATE INDEX IF NOT EXISTS idx_run_started_at ON pipeline_runs(started_at);

-- Create function to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Create trigger for stock_prices table
DROP TRIGGER IF EXISTS update_stock_prices_updated_at ON stock_prices;
CREATE TRIGGER update_stock_prices_updated_at
    BEFORE UPDATE ON stock_prices
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Insert initial test data (optional - comment out if not needed)
-- This helps verify the database is working correctly
COMMENT ON TABLE stock_prices IS 'Stores historical OHLCV (Open, High, Low, Close, Volume) data for stocks';
COMMENT ON TABLE data_quality_log IS 'Tracks data quality issues detected during pipeline execution';
COMMENT ON TABLE pipeline_runs IS 'Logs pipeline execution metadata for monitoring and debugging';
