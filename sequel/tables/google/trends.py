import sqlalchemy as sa

from sequel.metadata import metadata
from sequel.schemas import GOOGLE_TRENDS_SCHEMA_NAME

INVALID_PERIODS_TABLE_NAME = "invalid_periods"

invalid_periods_table = sa.Table(
    INVALID_PERIODS_TABLE_NAME,
    metadata,
    sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
    sa.Column("library", sa.String()),
    sa.Column("group", sa.String()),
    sa.Column("query", sa.String()),
    sa.Column("start_time", sa.DateTime()),
    sa.Column("end_time", sa.DateTime()),
    schema=GOOGLE_TRENDS_SCHEMA_NAME
)
