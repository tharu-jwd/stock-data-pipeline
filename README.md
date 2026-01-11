# Stock Data Pipeline

A production-ready ETL (Extract, Transform, Load) pipeline for collecting, cleaning, and storing historical stock market data. Built with Python, PostgreSQL, and Docker for fintech portfolio projects.

![Python](https://img.shields.io/badge/Python-3.11-blue)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15-blue)
![Docker](https://img.shields.io/badge/Docker-Ready-green)
![License](https://img.shields.io/badge/License-MIT-yellow)

> **Note**: This pipeline currently focuses on equity/stock market data. Future versions may expand to include other financial instruments (bonds, commodities, forex, cryptocurrencies).

## Features

- **Data Source**: Uses Polygon.io for professional-grade stock market data
- **Data Ingestion**: Fetches historical OHLCV (Open, High, Low, Close, Volume) data
- **Data Cleaning**: Validates data integrity, handles missing values, detects outliers, and removes duplicates
- **Data Storage**: Stores cleaned data in PostgreSQL with optimized time-series schema
- **Query Interface**: Provides high-level API for data retrieval and analysis
- **Data Quality Tracking**: Logs and monitors data quality issues
- **Pipeline Monitoring**: Tracks pipeline execution history and metrics
- **Docker Support**: Fully containerized for easy deployment and reproducibility
- **Jupyter Integration**: Interactive notebooks for data analysis and visualization

## Project Structure

```
stock-data-pipeline/
├── src/
│   ├── ingestion/
│   │   └── polygon_fetcher.py    # Polygon.io API integration
│   ├── cleaning/
│   │   └── data_cleaner.py       # Data validation and cleaning
│   ├── storage/
│   │   └── database.py           # PostgreSQL operations
│   ├── query/
│   │   └── data_retriever.py     # Data retrieval interface
│   ├── utils/
│   │   ├── config.py             # Configuration management
│   │   └── logger.py             # Logging utilities
│   └── main.py                   # Main pipeline orchestrator
├── scripts/
│   ├── init_db.sql               # Database initialization
│   └── run_pipeline.sh           # Pipeline runner script
├── notebooks/
│   └── analysis.ipynb            # Example analysis notebook
├── tests/
│   └── ...                       # Unit tests
├── docs/
│   └── ...                       # Additional documentation
├── Dockerfile                    # Docker image definition
├── docker-compose.yml            # Docker services configuration
├── requirements.txt              # Python dependencies
├── .env.example                  # Environment variables template
└── README.md                     # This file
```

## Tech Stack

- **Python 3.11**: Core programming language
- **PostgreSQL 15**: Relational database for time-series data
- **Docker & Docker Compose**: Containerization and orchestration
- **Polygon.io API**: Professional-grade stock market data (primary source)
- **pandas**: Data manipulation and analysis
- **psycopg2**: PostgreSQL database adapter
- **Jupyter**: Interactive data analysis

## Quick Start

### Prerequisites

- Docker and Docker Compose installed
- Git (for cloning the repository)
- **Polygon.io API Key** (free tier available at https://polygon.io/)

### Installation

1. **Get your free Polygon.io API key**
   - Go to https://polygon.io/
   - Sign up for free (Starter plan)
   - Copy your API key

2. **Clone the repository**

```bash
git clone https://github.com/tharu-jwd/stock-data-pipeline.git
cd stock-data-pipeline
```

3. **Create environment file and add your API key**

```bash
cp .env.example .env
# Edit .env and add your Polygon API key:
# POLYGON_API_KEY=your_key_here
```

4. **Build and start Docker containers**

```bash
docker-compose up -d
```

This will:
- Start PostgreSQL database
- Initialize database schema
- Build the Python application container
- Start Jupyter notebook server

4. **Verify services are running**

```bash
docker-compose ps
```

You should see three containers running:
- `stock-db` (PostgreSQL)
- `stock-pipeline` (Python app)
- `stock-jupyter` (Jupyter notebook)

### Running the Pipeline

**Run with specific tickers:**

```bash
# Single ticker
docker-compose exec app python -m src.main \
    --tickers AAPL \
    --start-date 2024-01-01 \
    --end-date 2024-12-31

# Multiple tickers (note: rate limited to 5 calls/min on free tier)
docker-compose exec app python -m src.main \
    --tickers AAPL,MSFT,GOOGL \
    --start-date 2024-01-01 \
    --end-date 2024-12-31
```

**Interactive Python:**

```bash
# Enter the container
docker-compose exec app bash

# Run Python interactively
python
>>> from src.main import StockDataPipeline
>>> pipeline = StockDataPipeline()
>>> pipeline.run(['AAPL', 'MSFT'], '2024-01-01', '2024-12-31')
```

### Accessing Jupyter Notebook

Once the containers are running, open your browser and navigate to:

```
http://localhost:8888
```

The example notebook at `notebooks/analysis.ipynb` demonstrates:
- Querying stored data
- Calculating returns and statistics
- Visualizing stock prices
- Comparing multiple stocks

## Usage Examples

### Python API Usage

```python
from src.query.data_retriever import StockDataRetriever

# Initialize retriever
retriever = StockDataRetriever()

# Get data for a single stock
df = retriever.get_stock_data('AAPL', '2024-01-01', '2024-12-31')

# Get data for multiple stocks
df = retriever.get_multiple_stocks(
    ['AAPL', 'MSFT', 'GOOGL'],
    '2024-01-01',
    '2024-12-31'
)

# Calculate returns
returns_df = retriever.calculate_returns('AAPL', '2024-01-01', '2024-12-31')

# Get summary statistics
stats = retriever.get_summary_statistics('AAPL', '2024-01-01', '2024-12-31')
print(stats)

# Calculate moving averages
ma_df = retriever.calculate_moving_averages('AAPL', windows=[20, 50, 200])

# Export to CSV
retriever.export_to_csv('AAPL', '/app/data/aapl_data.csv')

# Compare multiple stocks
comparison = retriever.compare_stocks(['AAPL', 'MSFT', 'GOOGL'])
```

### Command Line Interface

```bash
# Run pipeline for specific tickers
python -m src.main --tickers AAPL,MSFT,GOOGL

# Run pipeline for specific date range
python -m src.main \
    --tickers AAPL \
    --start-date 2024-01-01 \
    --end-date 2024-12-31

# View help
python -m src.main --help
```

### Direct Database Access

```bash
# Connect to PostgreSQL
docker-compose exec postgres psql -U fintech -d stock_data

# Query data
SELECT * FROM stock_prices WHERE ticker = 'AAPL' ORDER BY date DESC LIMIT 10;

# Check pipeline runs
SELECT * FROM pipeline_runs ORDER BY started_at DESC LIMIT 5;

# View data quality issues
SELECT * FROM data_quality_log ORDER BY detected_at DESC LIMIT 10;
```

## Database Schema

### stock_prices

Stores historical OHLCV data for stocks.

| Column          | Type         | Description                    |
|-----------------|--------------|--------------------------------|
| id              | SERIAL       | Primary key                    |
| ticker          | VARCHAR(10)  | Stock ticker symbol            |
| date            | DATE         | Trading date                   |
| open            | DECIMAL      | Opening price                  |
| high            | DECIMAL      | Highest price                  |
| low             | DECIMAL      | Lowest price                   |
| close           | DECIMAL      | Closing price                  |
| volume          | BIGINT       | Trading volume                 |
| adjusted_close  | DECIMAL      | Adjusted closing price         |
| created_at      | TIMESTAMP    | Record creation timestamp      |
| updated_at      | TIMESTAMP    | Record update timestamp        |

**Indexes:**
- `(ticker, date)` - Unique constraint
- `ticker` - Fast ticker lookups
- `date` - Fast date range queries

### data_quality_log

Tracks data quality issues detected during pipeline execution.

### pipeline_runs

Logs metadata about pipeline executions for monitoring.

## Configuration

Configuration is managed through environment variables in the `.env` file:

```env
# Database
POSTGRES_USER=fintech
POSTGRES_PASSWORD=fintech123
POSTGRES_DB=stock_data
POSTGRES_HOST=postgres
POSTGRES_PORT=5432

# Application
LOG_LEVEL=INFO

# Data fetching defaults
DEFAULT_TICKERS=AAPL,MSFT,GOOGL,AMZN,TSLA
DEFAULT_START_DATE=2020-01-01
DEFAULT_END_DATE=2024-12-31
```

## Development

### Setting Up Development Environment

```bash
# Clone the repository
git clone https://github.com/tharu-jwd/stock-data-pipeline.git
cd stock-data-pipeline

# Create virtual environment (optional, for local development)
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Start development environment with Docker
docker-compose up -d
```

### Running Tests

```bash
# Run all tests
docker-compose exec app pytest

# Run with coverage
docker-compose exec app pytest --cov=src --cov-report=html

# Run specific test file
docker-compose exec app pytest tests/test_data_fetcher.py
```

### Code Quality

```bash
# Format code with black
docker-compose exec app black src/

# Lint code with flake8
docker-compose exec app flake8 src/

# Type checking with mypy
docker-compose exec app mypy src/
```

## Troubleshooting

### Database Connection Issues

If you encounter database connection errors:

```bash
# Check if PostgreSQL is running
docker-compose ps postgres

# View PostgreSQL logs
docker-compose logs postgres

# Restart database
docker-compose restart postgres
```

### Container Issues

```bash
# Rebuild containers
docker-compose down
docker-compose build --no-cache
docker-compose up -d

# View application logs
docker-compose logs app

# Clear volumes (WARNING: deletes all data)
docker-compose down -v
```

### Data Fetching Issues

If Polygon.io fails to fetch data:
- Check your internet connection
- Verify your API key is correct in `.env`
- Verify ticker symbols are valid
- Polygon.io free tier has rate limits (5 calls/min) - the pipeline automatically handles this
- Historical data access may be limited on free tier (2+ years ago requires paid plan)

## Contributing

Contributions are welcome! Please see [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

## Future Enhancements

- [ ] Add optional support for additional data sources
- [ ] Implement scheduled updates with Apache Airflow
- [ ] Add REST API for data access
- [ ] Create data quality dashboard
- [ ] Implement real-time streaming data
- [ ] Add technical indicators (RSI, MACD, Bollinger Bands)
- [ ] Support for options and futures data
- [ ] Integration with ML models for predictions

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Acknowledgments

- [Polygon.io](https://polygon.io/) - Professional-grade financial market data API
