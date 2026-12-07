import sqlalchemy as sa

from sequel.metadata import metadata
from sequel.schemas import AZALEA_SCHEMA_NAME

AZALEA_CISCO_RANKINGS_TABLE_NAME = "cisco_rankings"
AZALEA_CISCO_TRAFFIC_TABLE_NAME = "cisco_traffic"

# neither table below is a hypertable today. If either becomes one later,
# this needs no change: only a UNIQUE/PRIMARY KEY index has to include the
# partitioning (time) column on a hypertable, and each PK below already does
# -- the plain indexes further down can stay ordered however queries need
azalea_cisco_rankings_table = sa.Table(
    AZALEA_CISCO_RANKINGS_TABLE_NAME,
    metadata,
    sa.Column("time", sa.DateTime(timezone=False), primary_key=True),
    sa.Column("rank", sa.Integer(), primary_key=True),
    sa.Column("domain", sa.String(), nullable=False),
    # leading column serves plain domain lookups too, so there's no need
    # for a separate domain-only index alongside this one
    sa.Index(None, "domain", "time"),
    schema=AZALEA_SCHEMA_NAME,
)

azalea_cisco_traffic_table = sa.Table(
    AZALEA_CISCO_TRAFFIC_TABLE_NAME,
    metadata,
    sa.Column("time", sa.DateTime(timezone=False), primary_key=True),
    sa.Column("domain", sa.String(), primary_key=True),
    # NULL where the Covid correction has masked out untrustworthy values
    sa.Column("volume", sa.Float(), nullable=True),
    # leading column serves plain domain lookups too, so there's no need
    # for a separate domain-only index alongside this one
    sa.Index(None, "domain", "time"),
    schema=AZALEA_SCHEMA_NAME,
)
