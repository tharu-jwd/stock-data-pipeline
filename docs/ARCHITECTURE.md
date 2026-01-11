# Stock Data Pipeline Architecture

## Overview

The Stock Data Pipeline is a production-ready ETL (Extract, Transform, Load) system designed to collect, clean, and store historical stock market data. This document describes the system architecture, design decisions, and data flow.

## System Architecture

### High-Level Architecture

```
┌─────────────────┐
│  Yahoo Finance  │
│      API        │
└────────┬────────┘
         │
         │ yfinance
         ▼
┌─────────────────────────────────────────────────────────────┐
│                     Python Application                       │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │  Ingestion   │→ │   Cleaning   │→ │   Storage    │     │
│  │    Layer     │  │    Layer     │  │    Layer     │     │
│  └──────────────┘  └──────────────┘  └──────────────┘     │
│                                             ↓                │
│                    ┌─────────────────────────────┐         │
│                    │     Query Interface         │         │
│                    └─────────────────────────────┘         │
└────────────────────────────────┬────────────────────────────┘
                                 │
                                 ▼
                    ┌─────────────────────┐
                    │    PostgreSQL       │
                    │     Database        │
                    └─────────────────────┘
                                 ▲
                                 │
                    ┌─────────────────────┐
                    │  Jupyter Notebook   │
                    │    (Analysis)       │
                    └─────────────────────┘
```

## Core Components

### 1. Ingestion Layer (`src/ingestion/`)

**Purpose**: Fetch raw stock market data from external sources.

**Key Components**:
- `data_fetcher.py`: Main fetcher class using yfinance

**Responsibilities**:
- Connect to Yahoo Finance API via yfinance
- Fetch OHLCV (Open, High, Low, Close, Volume) data
- Handle API rate limits and retries
- Support multiple tickers and date ranges
- Return data in standardized DataFrame format

**Design Decisions**:
- **Why yfinance?**: Free, reliable, no API key required, good for educational projects
- **Batch processing**: Fetches multiple tickers sequentially to avoid rate limits
- **Error handling**: Returns None for failed fetches, logs errors

### 2. Cleaning Layer (`src/cleaning/`)

**Purpose**: Validate and clean raw data to ensure quality.

**Key Components**:
- `data_cleaner.py`: Data validation and cleaning logic

**Responsibilities**:
- Handle missing values (forward fill, backward fill)
- Detect and flag outliers (e.g., stock splits)
- Validate data integrity (High >= Low, prices > 0)
- Remove duplicates
- Track data quality issues

**Data Quality Checks**:
1. **Missing Value Handling**:
   - Forward fill for time-series continuity
   - Backward fill for starting values
   - Volume: Fill with 0

2. **Outlier Detection**:
   - Flag price changes > 50% (potential stock splits)
   - Log for manual review

3. **Integrity Validation**:
   - High >= Low
   - High >= Open, Close
   - Low <= Open, Close
   - All prices > 0
   - Volume >= 0

4. **Duplicate Removal**:
   - Based on (ticker, date) combination
   - Keep last occurrence

### 3. Storage Layer (`src/storage/`)

**Purpose**: Persist cleaned data to PostgreSQL database.

**Key Components**:
- `database.py`: Database connection and operations

**Responsibilities**:
- Manage database connections
- Execute UPSERT operations (INSERT ... ON CONFLICT)
- Log data quality issues
- Track pipeline execution metadata
- Provide data retrieval methods

**Database Schema**:

#### stock_prices
Primary data table for OHLCV data.

```sql
CREATE TABLE stock_prices (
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
    UNIQUE(ticker, date)
);
```

**Indexes**:
- `(ticker, date)` - Unique constraint, fast queries
- `ticker` - Fast ticker lookups
- `date` - Fast date range queries

#### data_quality_log
Tracks data quality issues.

```sql
CREATE TABLE data_quality_log (
    id SERIAL PRIMARY KEY,
    ticker VARCHAR(10),
    date DATE,
    issue_type VARCHAR(50),
    issue_description TEXT,
    severity VARCHAR(20),
    detected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

#### pipeline_runs
Logs pipeline execution metadata.

```sql
CREATE TABLE pipeline_runs (
    id SERIAL PRIMARY KEY,
    run_id VARCHAR(50) UNIQUE,
    tickers TEXT[],
    start_date DATE,
    end_date DATE,
    status VARCHAR(20),
    records_fetched INTEGER,
    records_inserted INTEGER,
    records_updated INTEGER,
    errors TEXT,
    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP
);
```

### 4. Query Interface (`src/query/`)

**Purpose**: Provide high-level API for data retrieval and analysis.

**Key Components**:
- `data_retriever.py`: Query methods and analytics

**Capabilities**:
- Retrieve data by ticker and date range
- Calculate returns (daily, cumulative)
- Compute summary statistics
- Calculate moving averages
- Compare multiple stocks
- Export to CSV

### 5. Utilities (`src/utils/`)

**Purpose**: Shared utilities and configuration.

**Components**:
- `config.py`: Environment-based configuration
- `logger.py`: Colorized logging setup

## Data Flow

### Pipeline Execution Flow

```
1. Start Pipeline
   └─→ Parse arguments (tickers, start_date, end_date)
   └─→ Generate unique run_id

2. Connect to Database
   └─→ Establish PostgreSQL connection
   └─→ Log pipeline start

3. Ingestion Phase
   └─→ For each ticker:
       ├─→ Fetch data from Yahoo Finance
       ├─→ Transform to DataFrame
       └─→ Combine all ticker data

4. Cleaning Phase
   └─→ Handle missing values
   └─→ Detect outliers
   └─→ Validate integrity
   └─→ Remove duplicates
   └─→ Collect quality issues

5. Storage Phase
   └─→ UPSERT data to database
   └─→ Log quality issues
   └─→ Update pipeline metadata

6. Complete
   └─→ Log success/failure
   └─→ Close database connection
   └─→ Return status
```

## Docker Architecture

### Services

1. **postgres**: PostgreSQL 15 database
   - Port: 5432
   - Volume: Persistent data storage
   - Healthcheck: pg_isready

2. **app**: Python application
   - Built from Dockerfile
   - Depends on postgres
   - Volume mounts for development

3. **jupyter**: Jupyter notebook server
   - Port: 8888
   - Same image as app
   - For data analysis

### Networking

All services communicate via a bridge network (`stock-network`).

## Design Decisions

### Why PostgreSQL?

- **Mature and reliable**: Industry-standard RDBMS
- **Time-series friendly**: Efficient date-based queries
- **ACID compliance**: Data integrity guarantees
- **Indexing**: Fast query performance
- **Common in fintech**: Shows relevant technology knowledge

**Alternative considered**: TimescaleDB (PostgreSQL extension for time-series) - can be added later for optimization.

### Why Docker?

- **Reproducibility**: Ensures consistent environment
- **Easy setup**: `docker-compose up` and ready
- **Isolation**: No dependency conflicts
- **Professional practice**: Common in industry
- **Portfolio value**: Shows DevOps knowledge

### UPSERT Strategy

Uses PostgreSQL's `INSERT ... ON CONFLICT DO UPDATE`:

**Benefits**:
- Handles both new data and updates
- Idempotent (can rerun pipeline safely)
- Atomic operations
- Efficient bulk loading

### Error Handling

**Philosophy**: Fail gracefully, log extensively

- **Network errors**: Retry with exponential backoff
- **Data errors**: Log and continue (don't fail entire pipeline)
- **Database errors**: Rollback transaction, log error
- **All errors**: Logged with context for debugging

### Logging Strategy

**Levels**:
- **DEBUG**: Detailed technical information
- **INFO**: Pipeline progress and milestones
- **WARNING**: Data quality issues, non-critical problems
- **ERROR**: Failures that don't stop pipeline
- **CRITICAL**: Fatal errors requiring intervention

**Output**:
- Console: Colorized for development
- File: Plain text for production logging

## Performance Considerations

### Current Scale

Designed for:
- Hundreds of tickers
- Years of historical data
- Daily updates
- Single-machine deployment

### Optimization Strategies

1. **Batch Processing**:
   - Insert 1000 records at a time
   - Reduces round-trips to database

2. **Indexing**:
   - Composite index on (ticker, date)
   - Speeds up common queries

3. **Connection Pooling**:
   - Reuse database connections
   - Reduces connection overhead

### Scaling Considerations

For larger scale:
1. **Data Partitioning**: Partition table by date range
2. **TimescaleDB**: For better time-series performance
3. **Airflow**: For scheduled, distributed execution
4. **Caching**: Redis for frequently accessed data
5. **Read Replicas**: For analytics queries

## Security Considerations

### Current Implementation

1. **Environment Variables**: Sensitive config in .env
2. **Docker Network**: Services isolated in private network
3. **No Root User**: App runs as non-root in container

### Production Hardening

For production deployment:
1. **Secrets Management**: Use Vault or AWS Secrets Manager
2. **Database Encryption**: Enable SSL/TLS
3. **Access Control**: Implement role-based access
4. **API Keys**: Rotate regularly
5. **Audit Logging**: Track all data access

## Testing Strategy

### Test Levels

1. **Unit Tests**: Individual function testing
2. **Integration Tests**: Database operations
3. **End-to-End Tests**: Full pipeline execution

### Test Coverage Goals

- Core modules: > 80% coverage
- Critical paths: 100% coverage
- Data quality: Extensive edge cases

## Monitoring and Observability

### Current Logging

- Pipeline execution logs
- Data quality issue tracking
- Performance metrics in pipeline_runs table

### Future Enhancements

1. **Metrics**: Prometheus for time-series metrics
2. **Dashboards**: Grafana for visualization
3. **Alerting**: PagerDuty/Slack notifications
4. **Tracing**: Distributed tracing for debugging

## Extension Points

### Easy to Add

1. **New Data Sources**: Add fetcher classes
2. **New Indicators**: Extend query interface
3. **New Validations**: Add cleaning rules
4. **New Exports**: Add export formats

### Architecture Supports

- Multiple data sources (extensible architecture)
- Real-time streaming (Kafka integration)
- Machine learning pipelines (feature engineering)
- REST API (Flask/FastAPI wrapper)

## References

- [yfinance Documentation](https://github.com/ranaroussi/yfinance)
- [PostgreSQL Time-Series Best Practices](https://www.postgresql.org/docs/)
- [Docker Best Practices](https://docs.docker.com/develop/dev-best-practices/)
- [ETL Design Patterns](https://en.wikipedia.org/wiki/Extract,_transform,_load)

---

**Last Updated**: 2024
**Version**: 1.0.0
