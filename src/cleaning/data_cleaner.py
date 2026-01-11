"""
Data cleaning and validation module for the financial data pipeline.
Handles missing data, outliers, and data quality issues.
"""

from typing import Tuple, List, Dict
import pandas as pd
import numpy as np
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


class StockDataCleaner:
    """Cleans and validates stock market data."""

    def __init__(self):
        """Initialize the StockDataCleaner."""
        self.logger = logger
        self.quality_issues: List[Dict] = []

    def clean_data(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, List[Dict]]:
        """
        Main cleaning pipeline for stock data.

        Args:
            df: Raw stock data DataFrame

        Returns:
            Tuple containing:
                - Cleaned DataFrame
                - List of data quality issues found
        """
        if df.empty:
            self.logger.warning("Empty DataFrame provided for cleaning")
            return df, []

        self.logger.info(f"Starting data cleaning for {len(df)} records")
        self.quality_issues = []

        # Make a copy to avoid modifying original
        cleaned_df = df.copy()

        # Step 1: Handle missing values
        cleaned_df = self._handle_missing_values(cleaned_df)

        # Step 2: Detect and handle outliers
        cleaned_df = self._detect_outliers(cleaned_df)

        # Step 3: Validate data integrity
        cleaned_df = self._validate_data(cleaned_df)

        # Step 4: Remove duplicates
        cleaned_df = self._remove_duplicates(cleaned_df)

        # Step 5: Sort by ticker and date
        cleaned_df = cleaned_df.sort_values(["ticker", "date"]).reset_index(drop=True)

        self.logger.info(
            f"Cleaning complete. {len(cleaned_df)} records remaining. "
            f"{len(self.quality_issues)} issues detected."
        )

        return cleaned_df, self.quality_issues

    def _handle_missing_values(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Handle missing values in the dataset.

        Args:
            df: Input DataFrame

        Returns:
            DataFrame with missing values handled
        """
        initial_count = len(df)

        # Check for missing values in critical columns
        price_columns = ["open", "high", "low", "close", "adjusted_close"]

        for col in price_columns:
            missing_count = df[col].isna().sum()
            if missing_count > 0:
                self.logger.warning(f"Found {missing_count} missing values in '{col}'")
                self.quality_issues.append({
                    "issue_type": "missing_value",
                    "column": col,
                    "count": int(missing_count),
                    "severity": "WARNING"
                })

        # Remove rows where all price columns are missing
        df = df.dropna(subset=price_columns, how="all")

        # Forward fill remaining missing values (common for stock data)
        df[price_columns] = df.groupby("ticker")[price_columns].fillna(method="ffill")

        # Backward fill any remaining NaNs at the start of the series
        df[price_columns] = df.groupby("ticker")[price_columns].fillna(method="bfill")

        # Handle missing volume (fill with 0)
        if df["volume"].isna().sum() > 0:
            df["volume"] = df["volume"].fillna(0)

        removed_count = initial_count - len(df)
        if removed_count > 0:
            self.logger.info(f"Removed {removed_count} rows due to missing values")

        return df

    def _detect_outliers(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Detect and flag outliers in stock prices.

        Args:
            df: Input DataFrame

        Returns:
            DataFrame with outliers handled
        """
        for ticker in df["ticker"].unique():
            ticker_data = df[df["ticker"] == ticker].copy()

            # Check for extreme price changes (possible stock splits or errors)
            ticker_data["price_change"] = ticker_data["close"].pct_change()

            # Flag changes > 50% as potential outliers (might be stock splits)
            outliers = ticker_data[abs(ticker_data["price_change"]) > 0.5]

            if len(outliers) > 0:
                self.logger.warning(
                    f"Detected {len(outliers)} potential outliers for {ticker}"
                )
                for idx, row in outliers.iterrows():
                    self.quality_issues.append({
                        "ticker": ticker,
                        "date": str(row["date"]),
                        "issue_type": "outlier",
                        "description": f"Price change: {row['price_change']:.2%}",
                        "severity": "INFO"
                    })

        return df

    def _validate_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Validate data integrity and logical consistency.

        Args:
            df: Input DataFrame

        Returns:
            DataFrame with invalid records removed
        """
        initial_count = len(df)

        # Check 1: High should be >= Low
        invalid_high_low = df[df["high"] < df["low"]]
        if len(invalid_high_low) > 0:
            self.logger.warning(f"Found {len(invalid_high_low)} records where high < low")
            df = df[df["high"] >= df["low"]]
            self.quality_issues.append({
                "issue_type": "invalid_data",
                "description": "High price < Low price",
                "count": len(invalid_high_low),
                "severity": "ERROR"
            })

        # Check 2: High should be >= Open, Close
        invalid_high = df[(df["high"] < df["open"]) | (df["high"] < df["close"])]
        if len(invalid_high) > 0:
            self.logger.warning(f"Found {len(invalid_high)} records with invalid high prices")
            df = df[~((df["high"] < df["open"]) | (df["high"] < df["close"]))]

        # Check 3: Low should be <= Open, Close
        invalid_low = df[(df["low"] > df["open"]) | (df["low"] > df["close"])]
        if len(invalid_low) > 0:
            self.logger.warning(f"Found {len(invalid_low)} records with invalid low prices")
            df = df[~((df["low"] > df["open"]) | (df["low"] > df["close"]))]

        # Check 4: Prices should be positive
        negative_prices = df[
            (df["open"] <= 0) | (df["high"] <= 0) |
            (df["low"] <= 0) | (df["close"] <= 0)
        ]
        if len(negative_prices) > 0:
            self.logger.warning(f"Found {len(negative_prices)} records with non-positive prices")
            df = df[
                (df["open"] > 0) & (df["high"] > 0) &
                (df["low"] > 0) & (df["close"] > 0)
            ]

        # Check 5: Volume should be non-negative
        negative_volume = df[df["volume"] < 0]
        if len(negative_volume) > 0:
            self.logger.warning(f"Found {len(negative_volume)} records with negative volume")
            df = df[df["volume"] >= 0]

        removed_count = initial_count - len(df)
        if removed_count > 0:
            self.logger.info(f"Removed {removed_count} invalid records")

        return df

    def _remove_duplicates(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Remove duplicate records based on ticker and date.

        Args:
            df: Input DataFrame

        Returns:
            DataFrame with duplicates removed
        """
        initial_count = len(df)
        df = df.drop_duplicates(subset=["ticker", "date"], keep="last")
        removed_count = initial_count - len(df)

        if removed_count > 0:
            self.logger.warning(f"Removed {removed_count} duplicate records")
            self.quality_issues.append({
                "issue_type": "duplicate",
                "count": removed_count,
                "severity": "WARNING"
            })

        return df

    def get_data_quality_summary(self) -> Dict:
        """
        Generate a summary of data quality issues.

        Returns:
            Dictionary with quality metrics
        """
        summary = {
            "total_issues": len(self.quality_issues),
            "issues_by_type": {},
            "issues_by_severity": {}
        }

        for issue in self.quality_issues:
            issue_type = issue.get("issue_type", "unknown")
            severity = issue.get("severity", "INFO")

            summary["issues_by_type"][issue_type] = \
                summary["issues_by_type"].get(issue_type, 0) + 1
            summary["issues_by_severity"][severity] = \
                summary["issues_by_severity"].get(severity, 0) + 1

        return summary
