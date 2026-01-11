"""
Query interface for retrieving and analyzing stock data.
Provides high-level functions for data access and analysis.
"""

from typing import List, Optional, Dict
import pandas as pd
from datetime import datetime, timedelta
from src.storage.database import DatabaseManager
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


class StockDataRetriever:
    """High-level interface for querying stock data."""

    def __init__(self):
        """Initialize the StockDataRetriever."""
        self.logger = logger
        self.db = DatabaseManager()

    def get_stock_data(
        self,
        ticker: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> pd.DataFrame:
        """
        Retrieve historical data for a stock.

        Args:
            ticker: Stock ticker symbol
            start_date: Start date (YYYY-MM-DD format)
            end_date: End date (YYYY-MM-DD format)

        Returns:
            DataFrame with stock data
        """
        try:
            self.db.connect()
            df = self.db.get_ticker_data(ticker, start_date, end_date)

            # Convert Decimal types to float for pandas/numpy compatibility
            if not df.empty:
                numeric_cols = ['open', 'high', 'low', 'close', 'adjusted_close']
                for col in numeric_cols:
                    if col in df.columns:
                        df[col] = df[col].astype(float)
                if 'volume' in df.columns:
                    df['volume'] = df['volume'].astype(int)

            return df

        except Exception as e:
            self.logger.error(f"Error retrieving data for {ticker}: {str(e)}")
            return pd.DataFrame()

        finally:
            self.db.close()

    def get_multiple_stocks(
        self,
        tickers: List[str],
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> pd.DataFrame:
        """
        Retrieve data for multiple stocks.

        Args:
            tickers: List of stock ticker symbols
            start_date: Start date (YYYY-MM-DD format)
            end_date: End date (YYYY-MM-DD format)

        Returns:
            Combined DataFrame with data for all tickers
        """
        all_data = []

        try:
            self.db.connect()

            for ticker in tickers:
                df = self.db.get_ticker_data(ticker, start_date, end_date)
                if not df.empty:
                    # Convert Decimal types to float for pandas/numpy compatibility
                    numeric_cols = ['open', 'high', 'low', 'close', 'adjusted_close']
                    for col in numeric_cols:
                        if col in df.columns:
                            df[col] = df[col].astype(float)
                    if 'volume' in df.columns:
                        df['volume'] = df['volume'].astype(int)
                    all_data.append(df)

            if not all_data:
                return pd.DataFrame()

            combined_df = pd.concat(all_data, ignore_index=True)
            return combined_df

        except Exception as e:
            self.logger.error(f"Error retrieving multiple stocks: {str(e)}")
            return pd.DataFrame()

        finally:
            self.db.close()

    def get_available_tickers(self) -> List[str]:
        """
        Get list of all available tickers in database.

        Returns:
            List of ticker symbols
        """
        try:
            self.db.connect()
            tickers = self.db.get_all_tickers()
            return tickers

        except Exception as e:
            self.logger.error(f"Error retrieving available tickers: {str(e)}")
            return []

        finally:
            self.db.close()

    def get_date_range(self, ticker: str) -> Dict[str, str]:
        """
        Get the available date range for a ticker.

        Args:
            ticker: Stock ticker symbol

        Returns:
            Dictionary with 'earliest' and 'latest' dates
        """
        try:
            self.db.connect()

            query = """
                SELECT MIN(date) as earliest, MAX(date) as latest
                FROM stock_prices
                WHERE ticker = %s
            """

            results = self.db.execute_query(query, (ticker,))

            if results and results[0][0]:
                return {
                    'ticker': ticker,
                    'earliest': str(results[0][0]),
                    'latest': str(results[0][1])
                }

            return {}

        except Exception as e:
            self.logger.error(f"Error getting date range for {ticker}: {str(e)}")
            return {}

        finally:
            self.db.close()

    def calculate_returns(
        self,
        ticker: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> pd.DataFrame:
        """
        Calculate daily returns for a stock.

        Args:
            ticker: Stock ticker symbol
            start_date: Start date
            end_date: End date

        Returns:
            DataFrame with returns calculated
        """
        df = self.get_stock_data(ticker, start_date, end_date)

        if df.empty:
            return df

        # Calculate daily returns
        df['daily_return'] = df['close'].pct_change()
        df['cumulative_return'] = (1 + df['daily_return']).cumprod() - 1

        return df

    def get_summary_statistics(
        self,
        ticker: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> Dict:
        """
        Get summary statistics for a stock.

        Args:
            ticker: Stock ticker symbol
            start_date: Start date
            end_date: End date

        Returns:
            Dictionary with summary statistics
        """
        df = self.get_stock_data(ticker, start_date, end_date)

        if df.empty:
            return {}

        df['daily_return'] = df['close'].pct_change()

        stats = {
            'ticker': ticker,
            'start_date': str(df['date'].min()),
            'end_date': str(df['date'].max()),
            'num_trading_days': len(df),
            'avg_close_price': float(df['close'].mean()),
            'min_price': float(df['low'].min()),
            'max_price': float(df['high'].max()),
            'avg_volume': int(df['volume'].mean()),
            'total_volume': int(df['volume'].sum()),
            'avg_daily_return': float(df['daily_return'].mean()),
            'volatility': float(df['daily_return'].std()),
            'total_return': float(
                (df['close'].iloc[-1] - df['close'].iloc[0]) / df['close'].iloc[0]
            ) if len(df) > 0 else 0
        }

        return stats

    def calculate_moving_averages(
        self,
        ticker: str,
        windows: List[int] = [20, 50, 200],
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> pd.DataFrame:
        """
        Calculate moving averages for a stock.

        Args:
            ticker: Stock ticker symbol
            windows: List of window sizes for moving averages
            start_date: Start date
            end_date: End date

        Returns:
            DataFrame with moving averages
        """
        df = self.get_stock_data(ticker, start_date, end_date)

        if df.empty:
            return df

        for window in windows:
            df[f'ma_{window}'] = df['close'].rolling(window=window).mean()

        return df

    def export_to_csv(
        self,
        ticker: str,
        output_path: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> bool:
        """
        Export stock data to CSV file.

        Args:
            ticker: Stock ticker symbol
            output_path: Path to output CSV file
            start_date: Start date
            end_date: End date

        Returns:
            True if successful, False otherwise
        """
        try:
            df = self.get_stock_data(ticker, start_date, end_date)

            if df.empty:
                self.logger.warning(f"No data to export for {ticker}")
                return False

            df.to_csv(output_path, index=False)
            self.logger.info(f"Data exported to {output_path}")
            return True

        except Exception as e:
            self.logger.error(f"Error exporting to CSV: {str(e)}")
            return False

    def compare_stocks(
        self,
        tickers: List[str],
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> pd.DataFrame:
        """
        Compare performance of multiple stocks.

        Args:
            tickers: List of ticker symbols
            start_date: Start date
            end_date: End date

        Returns:
            DataFrame with normalized prices for comparison
        """
        df = self.get_multiple_stocks(tickers, start_date, end_date)

        if df.empty:
            return df

        # Pivot to get each ticker as a column
        pivot_df = df.pivot(index='date', columns='ticker', values='close')

        # Normalize to starting price (base 100)
        normalized = (pivot_df / pivot_df.iloc[0]) * 100

        return normalized.reset_index()
