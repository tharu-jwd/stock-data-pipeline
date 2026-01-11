"""
Configuration management for the financial data pipeline.
Loads environment variables and provides configuration constants.
"""

import os
from typing import List
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class Config:
    """Application configuration class."""

    # Database configuration
    POSTGRES_HOST: str = os.getenv("POSTGRES_HOST", "localhost")
    POSTGRES_PORT: int = int(os.getenv("POSTGRES_PORT", "5432"))
    POSTGRES_USER: str = os.getenv("POSTGRES_USER", "fintech")
    POSTGRES_PASSWORD: str = os.getenv("POSTGRES_PASSWORD", "fintech123")
    POSTGRES_DB: str = os.getenv("POSTGRES_DB", "stock_data")

    # Application configuration
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

    # Data fetching defaults
    DEFAULT_TICKERS: List[str] = os.getenv(
        "DEFAULT_TICKERS",
        "AAPL,MSFT,GOOGL,AMZN,TSLA"
    ).split(",")
    DEFAULT_START_DATE: str = os.getenv("DEFAULT_START_DATE", "2020-01-01")
    DEFAULT_END_DATE: str = os.getenv("DEFAULT_END_DATE", "2024-12-31")

    @classmethod
    def get_database_url(cls) -> str:
        """
        Construct PostgreSQL connection URL.

        Returns:
            str: PostgreSQL connection URL
        """
        return (
            f"postgresql://{cls.POSTGRES_USER}:{cls.POSTGRES_PASSWORD}"
            f"@{cls.POSTGRES_HOST}:{cls.POSTGRES_PORT}/{cls.POSTGRES_DB}"
        )

    @classmethod
    def get_database_config(cls) -> dict:
        """
        Get database configuration as dictionary.

        Returns:
            dict: Database configuration parameters
        """
        return {
            "host": cls.POSTGRES_HOST,
            "port": cls.POSTGRES_PORT,
            "user": cls.POSTGRES_USER,
            "password": cls.POSTGRES_PASSWORD,
            "database": cls.POSTGRES_DB,
        }


# Create a singleton instance
config = Config()
