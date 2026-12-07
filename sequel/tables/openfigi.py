import sqlalchemy as sa
from sequel.metadata import metadata
from sequel.schemas import OPENFIGI_SCHEMA_NAME

EXCHANGES_TABLE_NAME = "exchanges"

exchanges_table = sa.Table(
    EXCHANGES_TABLE_NAME,
    metadata,
    sa.Column("code", sa.String(), primary_key=True),
    # name may be same for two codes, so mustn't set unique below
    sa.Column("name", sa.String()),
    sa.Column("composite_code", sa.String()),
    sa.Column("composite_name", sa.String()),
    sa.Column("iso_country_code", sa.String()),
    sa.Column("is_true_composite", sa.String()),
    sa.Column("full_name", sa.String()),
    schema=OPENFIGI_SCHEMA_NAME
)