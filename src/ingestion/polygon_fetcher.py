"""
Polygon.io (Massive.com) data fetcher - professional-grade stock data.
Free tier: 5 API calls per minute
Get API key: https://polygon.io/ (now https://massive.com/)
"""

import os
from datetime import datetime, timedelta
from typing import List, Optional
import pandas as pd
import requests
import time
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


class PolygonFetcher:
    """Fetches stock data from Polygon.io API."""

    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize Polygon fetcher.

        Args:
            api_key: Polygon.io API key. If not provided, reads from env variable.
        """
        self.api_key = api_key or os.getenv("POLYGON_API_KEY")
        if not self.api_key:
            raise ValueError(
                "Polygon API key required. "
                "Set POLYGON_API_KEY environment variable or pass api_key parameter. "
                "Get free key at: https://polygon.io/"
            )
        self.base_url = "https://api.polygon.io"
        self.logger = logger
        self.rate_limit_delay = 12  # 5 calls/minute = 12 seconds between calls

    def fetch_ticker_data(
        self,
        ticker: str,
        start_date: str,
        end_date: str,
        limit: int = 50000
    ) -> Optional[pd.DataFrame]:
        """
        Fetch historical aggregated bars (OHLCV) for a ticker.

        Args:
            ticker: Stock ticker symbol
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)
            limit: Maximum number of results (default 50000)

        Returns:
            DataFrame with stock data or None if failed
        """
        try:
            self.logger.info(f"Fetching {ticker} from Polygon.io")

            # Polygon endpoint: /v2/aggs/ticker/{ticker}/range/{multiplier}/{timespan}/{from}/{to}
            url = f"{self.base_url}/v2/aggs/ticker/{ticker}/range/1/day/{start_date}/{end_date}"

            params = {
                "adjusted": "true",
                "sort": "asc",
                "limit": limit,
                "apiKey": self.api_key
            }

            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()

            data = response.json()

            # Check for errors
            if data.get("status") == "ERROR":
                self.logger.error(f"Polygon API error: {data.get('error', 'Unknown error')}")
                return None

            if data.get("status") != "OK":
                self.logger.warning(f"Unexpected status for {ticker}: {data.get('status')}")
                return None

            if "results" not in data or not data["results"]:
                self.logger.warning(f"No data returned for {ticker}")
                return None

            # Parse results
            results = data["results"]

            # Convert to DataFrame
            df = pd.DataFrame(results)

            # Rename columns to match our schema
            df.rename(columns={
                "t": "timestamp",
                "o": "open",
                "h": "high",
                "l": "low",
                "c": "close",
                "v": "volume",
                "vw": "vwap",  # Volume Weighted Average Price
                "n": "transactions"
            }, inplace=True)

            # Convert timestamp (milliseconds) to date
            df["date"] = pd.to_datetime(df["timestamp"], unit="ms").dt.date

            # Add ticker column
            df["ticker"] = ticker

            # Polygon returns adjusted close in 'c' column when adjusted=true
            df["adjusted_close"] = df["close"]

            # Select required columns
            df = df[[
                "ticker", "date", "open", "high",
                "low", "close", "volume", "adjusted_close"
            ]]

            # Sort by date
            df = df.sort_values("date").reset_index(drop=True)

            self.logger.info(f"Fetched {len(df)} records for {ticker}")

            # Rate limiting: wait before next call
            time.sleep(self.rate_limit_delay)

            return df

        except requests.RequestException as e:
            self.logger.error(f"Network error fetching {ticker}: {str(e)}")
            return None
        except KeyError as e:
            self.logger.error(f"Unexpected response format for {ticker}: {str(e)}")
            return None
        except Exception as e:
            self.logger.error(f"Error fetching {ticker}: {str(e)}")
            return None

    def fetch_multiple_tickers(
        self,
        tickers: List[str],
        start_date: str,
        end_date: str
    ) -> pd.DataFrame:
        """
        Fetch data for multiple tickers.

        Note: Free tier allows 5 calls/minute, so this will be slow
        for multiple tickers due to rate limiting.

        Args:
            tickers: List of ticker symbols
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)

        Returns:
            Combined DataFrame with all tickers
        """
        all_data = []

        total = len(tickers)
        for i, ticker in enumerate(tickers, 1):
            ticker = ticker.strip().upper()
            self.logger.info(f"Processing {i}/{total}: {ticker}")

            df = self.fetch_ticker_data(ticker, start_date, end_date)

            if df is not None and not df.empty:
                all_data.append(df)
            else:
                self.logger.warning(f"Skipping {ticker} - no data available")

        if not all_data:
            self.logger.error("No data fetched for any ticker")
            return pd.DataFrame()

        combined_df = pd.concat(all_data, ignore_index=True)
        self.logger.info(f"Total records fetched: {len(combined_df)}")

        return combined_df

    def get_ticker_details(self, ticker: str) -> Optional[dict]:
        """
        Get ticker details (company name, market, etc.).

        Args:
            ticker: Stock ticker symbol

        Returns:
            Dictionary with ticker details or None
        """
        try:
            url = f"{self.base_url}/v3/reference/tickers/{ticker}"
            params = {"apiKey": self.api_key}

            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()

            data = response.json()

            if data.get("status") == "OK" and "results" in data:
                return data["results"]

            return None

        except Exception as e:
            self.logger.error(f"Error fetching details for {ticker}: {str(e)}")
            return None
