"""
Database connection and operations module for PostgreSQL.
Handles database connections, inserts, updates, and queries.
"""

import psycopg2
from psycopg2.extras import execute_batch
from typing import List, Dict, Optional, Tuple
import pandas as pd
from datetime import datetime
from src.utils.config import config
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


class DatabaseManager:
    """Manages database connections and operations for stock data."""

    def __init__(self):
        """Initialize the DatabaseManager."""
        self.logger = logger
        self.connection = None
        self.cursor = None

    def connect(self):
        """Establish database connection."""
        try:
            self.connection = psycopg2.connect(
                host=config.POSTGRES_HOST,
                port=config.POSTGRES_PORT,
                user=config.POSTGRES_USER,
                password=config.POSTGRES_PASSWORD,
                database=config.POSTGRES_DB
            )
            self.cursor = self.connection.cursor()
            self.logger.info("Database connection established successfully")

        except Exception as e:
            self.logger.error(f"Failed to connect to database: {str(e)}")
            raise

    def close(self):
        """Close database connection."""
        if self.cursor:
            self.cursor.close()
        if self.connection:
            self.connection.close()
            self.logger.info("Database connection closed")

    def __enter__(self):
        """Context manager entry."""
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()

    def execute_query(self, query: str, params: tuple = None) -> List[tuple]:
        """
        Execute a SELECT query and return results.

        Args:
            query: SQL query string
            params: Query parameters

        Returns:
            List of result tuples
        """
        try:
            self.cursor.execute(query, params)
            return self.cursor.fetchall()

        except Exception as e:
            self.logger.error(f"Query execution failed: {str(e)}")
            raise

    def insert_stock_data(self, df: pd.DataFrame) -> Tuple[int, int]:
        """
        Insert stock price data into database using UPSERT.

        Args:
            df: DataFrame containing stock data

        Returns:
            Tuple of (inserted_count, updated_count)
        """
        if df.empty:
            self.logger.warning("No data to insert")
            return 0, 0

        try:
            upsert_query = """
                INSERT INTO stock_prices
                (ticker, date, open, high, low, close, volume, adjusted_close)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (ticker, date)
                DO UPDATE SET
                    open = EXCLUDED.open,
                    high = EXCLUDED.high,
                    low = EXCLUDED.low,
                    close = EXCLUDED.close,
                    volume = EXCLUDED.volume,
                    adjusted_close = EXCLUDED.adjusted_close,
                    updated_at = CURRENT_TIMESTAMP
            """

            # Prepare data as list of tuples
            records = []
            for _, row in df.iterrows():
                records.append((
                    row['ticker'],
                    row['date'],
                    float(row['open']) if pd.notna(row['open']) else None,
                    float(row['high']) if pd.notna(row['high']) else None,
                    float(row['low']) if pd.notna(row['low']) else None,
                    float(row['close']) if pd.notna(row['close']) else None,
                    int(row['volume']) if pd.notna(row['volume']) else 0,
                    float(row['adjusted_close']) if pd.notna(row['adjusted_close']) else None
                ))

            # Execute batch insert
            execute_batch(self.cursor, upsert_query, records, page_size=1000)
            self.connection.commit()

            inserted_count = len(records)
            self.logger.info(f"Successfully upserted {inserted_count} records")

            return inserted_count, 0

        except Exception as e:
            self.connection.rollback()
            self.logger.error(f"Error inserting stock data: {str(e)}")
            raise

    def log_quality_issues(self, issues: List[Dict]) -> None:
        """
        Log data quality issues to database.

        Args:
            issues: List of quality issue dictionaries
        """
        if not issues:
            return

        try:
            insert_query = """
                INSERT INTO data_quality_log
                (ticker, date, issue_type, issue_description, severity)
                VALUES (%s, %s, %s, %s, %s)
            """

            records = []
            for issue in issues:
                records.append((
                    issue.get('ticker', ''),
                    issue.get('date'),
                    issue.get('issue_type', 'unknown'),
                    issue.get('description', ''),
                    issue.get('severity', 'INFO')
                ))

            execute_batch(self.cursor, insert_query, records)
            self.connection.commit()
            self.logger.info(f"Logged {len(issues)} data quality issues")

        except Exception as e:
            self.connection.rollback()
            self.logger.error(f"Error logging quality issues: {str(e)}")

    def log_pipeline_run(
        self,
        run_id: str,
        tickers: List[str],
        start_date: str,
        end_date: str,
        status: str,
        records_inserted: int = 0,
        records_updated: int = 0,
        errors: str = None
    ) -> None:
        """
        Log pipeline execution metadata.

        Args:
            run_id: Unique run identifier
            tickers: List of tickers processed
            start_date: Start date of data range
            end_date: End date of data range
            status: Pipeline status (SUCCESS, FAILED, RUNNING)
            records_inserted: Number of records inserted
            records_updated: Number of records updated
            errors: Error messages if any
        """
        try:
            query = """
                INSERT INTO pipeline_runs
                (run_id, tickers, start_date, end_date, status,
                 records_fetched, records_inserted, records_updated, errors, completed_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (run_id)
                DO UPDATE SET
                    status = EXCLUDED.status,
                    records_fetched = EXCLUDED.records_fetched,
                    records_inserted = EXCLUDED.records_inserted,
                    records_updated = EXCLUDED.records_updated,
                    errors = EXCLUDED.errors,
                    completed_at = EXCLUDED.completed_at
            """

            self.cursor.execute(query, (
                run_id,
                tickers,
                start_date,
                end_date,
                status,
                records_inserted + records_updated,
                records_inserted,
                records_updated,
                errors,
                datetime.now() if status in ['SUCCESS', 'FAILED'] else None
            ))

            self.connection.commit()
            self.logger.info(f"Logged pipeline run: {run_id}")

        except Exception as e:
            self.connection.rollback()
            self.logger.error(f"Error logging pipeline run: {str(e)}")

    def get_ticker_data(
        self,
        ticker: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> pd.DataFrame:
        """
        Retrieve stock data for a specific ticker.

        Args:
            ticker: Stock ticker symbol
            start_date: Optional start date filter
            end_date: Optional end date filter

        Returns:
            DataFrame with stock data
        """
        query = """
            SELECT ticker, date, open, high, low, close, volume, adjusted_close
            FROM stock_prices
            WHERE ticker = %s
        """
        params = [ticker]

        if start_date:
            query += " AND date >= %s"
            params.append(start_date)

        if end_date:
            query += " AND date <= %s"
            params.append(end_date)

        query += " ORDER BY date"

        try:
            self.cursor.execute(query, params)
            results = self.cursor.fetchall()

            if not results:
                return pd.DataFrame()

            df = pd.DataFrame(results, columns=[
                'ticker', 'date', 'open', 'high', 'low', 'close', 'volume', 'adjusted_close'
            ])

            return df

        except Exception as e:
            self.logger.error(f"Error retrieving ticker data: {str(e)}")
            return pd.DataFrame()

    def get_all_tickers(self) -> List[str]:
        """
        Get list of all unique tickers in database.

        Returns:
            List of ticker symbols
        """
        try:
            query = "SELECT DISTINCT ticker FROM stock_prices ORDER BY ticker"
            self.cursor.execute(query)
            results = self.cursor.fetchall()
            return [row[0] for row in results]

        except Exception as e:
            self.logger.error(f"Error retrieving tickers: {str(e)}")
            return []
