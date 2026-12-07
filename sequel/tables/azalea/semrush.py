import sqlalchemy as sa

from sequel.metadata import metadata
from sequel.schemas import AZALEA_SCHEMA_NAME

AZALEA_SEMRUSH_TRAFFIC_VISITS_TABLE_NAME = "semrush_traffic_visits"
AZALEA_SEMRUSH_TRAFFIC_VISITS_CLEAN_TABLE_NAME = "semrush_traffic_visits_clean"

azalea_semrush_traffic_visits_table = sa.Table(
    AZALEA_SEMRUSH_TRAFFIC_VISITS_TABLE_NAME,
    metadata,
    sa.Column("time", sa.DateTime(timezone=False), primary_key=True),
    sa.Column("geo", sa.String(), primary_key=True),
    sa.Column("domain", sa.String(), primary_key=True),
    # freq can be 1D or 1W
    sa.Column("freq", sa.String(), primary_key=True),
    sa.Column("visits", sa.BigInteger(), nullable=False),
    sa.Index(None, "domain"),
    schema=AZALEA_SCHEMA_NAME,
)

azalea_semrush_traffic_visits_clean_table = sa.Table(
    AZALEA_SEMRUSH_TRAFFIC_VISITS_CLEAN_TABLE_NAME,
    metadata,
    sa.Column("time", sa.DateTime(timezone=False), primary_key=True),
    sa.Column("geo", sa.String(), primary_key=True),
    sa.Column("domain", sa.String(), primary_key=True),
    sa.Column("visits", sa.BigInteger(), nullable=False),
    sa.Index(None, "domain"),
    schema=AZALEA_SCHEMA_NAME,
)
