import pandas as pd

INVALID_PERIODS_DTYPES = {
    "group": str,
    "query": str,
    "start_time": "datetime64[ns]",
    "end_time": "datetime64[ns]",
}


def get_invalid_periods(conn, library: str) -> pd.DataFrame:
    return pd.read_sql(
        """
        SELECT id, "group", query, start_time, end_time FROM 
        google_trends.invalid_periods m WHERE library = %(library)s;
        """,
        con=conn.connection, params={"library": library},
        columns=list(INVALID_PERIODS_DTYPES.keys()),
        dtype=INVALID_PERIODS_DTYPES,
        index_col="id"
    )
