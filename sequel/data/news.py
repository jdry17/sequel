from datetime import datetime
from typing import Optional

import pandas as pd
import sqlalchemy as sa
from sequel.tables import ComparableSalesChannel
from sqlalchemy.engine import Connection

from sequel.tables.news import comparable_sales_table


def get_earnings_guidance(conn) -> pd.DataFrame:
    return pd.read_sql(
        """
        SELECT * FROM news.earnings_guidance;
        """,
        con=conn.connection,
        columns=["id", "time", "stock_id", "fiscal_year", "fiscal_period", "metric",
                 "value"],
        index_col="id"
    )


def get_comparable_sales(conn) -> pd.DataFrame:
    return pd.read_sql(
        """
        SELECT * FROM news.comparable_sales;
        """,
        con=conn.connection,
        columns=["id", "time", "stock_id", "fiscal_year", "fiscal_period",
                 "company_id", "channel", "region", "change"],
        index_col="id"
    )


def insert_comparable_sales(
        conn: Connection, time: datetime, stock_id: str,
        fiscal_year: int, fiscal_period: str, company_id: str,
        change: float, channel: Optional[ComparableSalesChannel] = None,
        region: Optional[str] = None
) -> int:
    res = conn.execute(
        sa.insert(comparable_sales_table).values(
            time=time, stock_id=stock_id,
            fiscal_year=fiscal_year, fiscal_period=fiscal_period,
            company_id=company_id, change=change, channel=channel,
            region=region,
        ))
    return res.inserted_primary_key[0]
