#!/bin/bash

# Stock Data Pipeline Runner Script
# Convenience script to run the pipeline with different configurations

set -e

# Default values
TICKERS="${TICKERS:-AAPL,MSFT,GOOGL,AMZN,TSLA}"
START_DATE="${START_DATE:-2020-01-01}"
END_DATE="${END_DATE:-2024-12-31}"

echo "================================================"
echo "Stock Data Pipeline"
echo "================================================"
echo "Tickers: $TICKERS"
echo "Date Range: $START_DATE to $END_DATE"
echo "================================================"

# Run the pipeline
python -m src.main \
    --tickers "$TICKERS" \
    --start-date "$START_DATE" \
    --end-date "$END_DATE"

echo "================================================"
echo "Pipeline execution completed"
echo "================================================"
