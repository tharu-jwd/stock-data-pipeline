"""
Main pipeline orchestration script.
Coordinates data fetching, cleaning, and storage.
"""

import argparse
import sys
import uuid
from datetime import datetime
from typing import List

from src.ingestion.polygon_fetcher import PolygonFetcher
from src.cleaning.data_cleaner import StockDataCleaner
from src.storage.database import DatabaseManager
from src.utils.config import config
from src.utils.logger import setup_logger

logger = setup_logger(__name__, level=config.LOG_LEVEL)


class StockDataPipeline:
    """Main pipeline for stock data ETL process using Polygon.io."""

    def __init__(self, api_key: str = None):
        """
        Initialize the pipeline.

        Args:
            api_key: Polygon.io API key (optional, reads from env if not provided)
        """
        self.logger = logger
        self.fetcher = PolygonFetcher(api_key=api_key)
        self.cleaner = StockDataCleaner()
        self.db = DatabaseManager()
        self.run_id = str(uuid.uuid4())[:8]

    def run(
        self,
        tickers: List[str],
        start_date: str,
        end_date: str
    ) -> bool:
        """
        Execute the complete ETL pipeline.

        Args:
            tickers: List of stock ticker symbols
            start_date: Start date in YYYY-MM-DD format
            end_date: End date in YYYY-MM-DD format

        Returns:
            True if successful, False otherwise
        """
        self.logger.info("="*60)
        self.logger.info(f"Starting Stock Data Pipeline - Run ID: {self.run_id}")
        self.logger.info(f"Data Source: Polygon.io")
        self.logger.info(f"Tickers: {', '.join(tickers)}")
        self.logger.info(f"Date Range: {start_date} to {end_date}")
        if len(tickers) > 1:
            self.logger.info(f"Note: Fetching {len(tickers)} tickers will take ~{len(tickers) * 12} seconds (rate limit: 5/min)")
        self.logger.info("="*60)

        try:
            # Step 1: Connect to database
            self.logger.info("Step 1: Connecting to database...")
            self.db.connect()

            # Log pipeline start
            self.db.log_pipeline_run(
                run_id=self.run_id,
                tickers=tickers,
                start_date=start_date,
                end_date=end_date,
                status="RUNNING"
            )

            # Step 2: Fetch data
            self.logger.info("Step 2: Fetching stock data...")
            raw_data = self.fetcher.fetch_multiple_tickers(
                tickers=tickers,
                start_date=start_date,
                end_date=end_date
            )

            if raw_data.empty:
                self.logger.error("No data fetched. Pipeline terminated.")
                self.db.log_pipeline_run(
                    run_id=self.run_id,
                    tickers=tickers,
                    start_date=start_date,
                    end_date=end_date,
                    status="FAILED",
                    errors="No data fetched from source"
                )
                return False

            self.logger.info(f"Fetched {len(raw_data)} total records")

            # Step 3: Clean data
            self.logger.info("Step 3: Cleaning and validating data...")
            cleaned_data, quality_issues = self.cleaner.clean_data(raw_data)

            if cleaned_data.empty:
                self.logger.error("No data remaining after cleaning. Pipeline terminated.")
                self.db.log_pipeline_run(
                    run_id=self.run_id,
                    tickers=tickers,
                    start_date=start_date,
                    end_date=end_date,
                    status="FAILED",
                    errors="All data removed during cleaning"
                )
                return False

            self.logger.info(f"Cleaned data: {len(cleaned_data)} records remaining")

            # Log quality issues
            if quality_issues:
                self.logger.info(f"Found {len(quality_issues)} data quality issues")
                quality_summary = self.cleaner.get_data_quality_summary()
                self.logger.info(f"Quality summary: {quality_summary}")
                self.db.log_quality_issues(quality_issues)

            # Step 4: Store data
            self.logger.info("Step 4: Storing data in database...")
            inserted, updated = self.db.insert_stock_data(cleaned_data)

            self.logger.info(f"Inserted: {inserted} records, Updated: {updated} records")

            # Log pipeline success
            self.db.log_pipeline_run(
                run_id=self.run_id,
                tickers=tickers,
                start_date=start_date,
                end_date=end_date,
                status="SUCCESS",
                records_inserted=inserted,
                records_updated=updated
            )

            self.logger.info("Pipeline completed successfully!")
            self.db.close()
            self.logger.info("="*60)
            self.logger.info("")
            self.logger.info("")
            self.logger.info("")

            return True

        except Exception as e:
            self.logger.error(f"Pipeline failed with error: {str(e)}")

            try:
                self.db.log_pipeline_run(
                    run_id=self.run_id,
                    tickers=tickers,
                    start_date=start_date,
                    end_date=end_date,
                    status="FAILED",
                    errors=str(e)
                )
            except:
                pass

            self.db.close()
            self.logger.info("="*60)
            self.logger.info("")
            self.logger.info("")
            self.logger.info("")

            return False


def parse_arguments():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="Stock Data Pipeline - ETL for stock market data using Polygon.io"
    )

    parser.add_argument(
        "--tickers",
        type=str,
        help=f"Comma-separated list of stock tickers (default: {','.join(config.DEFAULT_TICKERS)})",
        default=",".join(config.DEFAULT_TICKERS)
    )

    parser.add_argument(
        "--start-date",
        type=str,
        help=f"Start date in YYYY-MM-DD format (default: {config.DEFAULT_START_DATE})",
        default=config.DEFAULT_START_DATE
    )

    parser.add_argument(
        "--end-date",
        type=str,
        help=f"End date in YYYY-MM-DD format (default: {config.DEFAULT_END_DATE})",
        default=config.DEFAULT_END_DATE
    )

    return parser.parse_args()


def main():
    """Main entry point for the pipeline."""
    args = parse_arguments()

    # Parse tickers
    tickers = [t.strip().upper() for t in args.tickers.split(",")]

    # Validate dates
    try:
        datetime.strptime(args.start_date, "%Y-%m-%d")
        datetime.strptime(args.end_date, "%Y-%m-%d")
    except ValueError:
        logger.error("Invalid date format. Use YYYY-MM-DD")
        sys.exit(1)

    # Run pipeline
    pipeline = StockDataPipeline()
    success = pipeline.run(
        tickers=tickers,
        start_date=args.start_date,
        end_date=args.end_date
    )

    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
