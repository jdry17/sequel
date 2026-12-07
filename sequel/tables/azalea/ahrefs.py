import sqlalchemy as sa

from sequel.metadata import metadata
from sequel.schemas import AZALEA_SCHEMA_NAME

AZALEA_AHREFS_TRAFFIC_TABLE_NAME = "ahrefs_traffic"
AZALEA_AHREFS_TRAFFIC_V2_TABLE_NAME = "ahrefs_traffic_v2"

# not a hypertable today. If it becomes one later, this needs no change: only
# a UNIQUE/PRIMARY KEY index has to include the partitioning (time) column on
# a hypertable, and the PK below already does -- the plain index further down
# can stay ordered however queries need
azalea_ahrefs_traffic_table = sa.Table(
    AZALEA_AHREFS_TRAFFIC_TABLE_NAME,
    metadata,
    sa.Column("time", sa.DateTime(timezone=False), primary_key=True),
    sa.Column("domain", sa.String(), primary_key=True),
    sa.Column("traffic", sa.BigInteger(), nullable=False),
    sa.Column("traffic_value", sa.BigInteger(), nullable=False),
    # leading column serves plain domain lookups too, so there's no need
    # for a separate domain-only index alongside this one
    sa.Index(None, "domain", "time"),
    schema=AZALEA_SCHEMA_NAME,
)

# the Ahrefs API's own traffic history, as opposed to the scraped ahrefstop.com
# figures above
azalea_ahrefs_traffic_v2_table = sa.Table(
    AZALEA_AHREFS_TRAFFIC_V2_TABLE_NAME,
    metadata,
    sa.Column("date", sa.DateTime(timezone=False), primary_key=True),
    sa.Column("domain", sa.String(), primary_key=True),
    # when the row was fetched. The adaptive traffic model refits monthly and
    # metrics-history recomputes on request, so the same (date, domain) can
    # restate between pulls -- keying on as_of keeps each vintage instead of
    # overwriting the last
    sa.Column("as_of", sa.DateTime(timezone=False), primary_key=True),
    # model can be adaptive or static
    sa.Column("model", sa.String(), primary_key=True),
    # history_grouping can be daily, weekly or monthly. In the key because a
    # weekly row and a monthly one share a date whenever a week starts on the
    # 1st of a month
    sa.Column("history_grouping", sa.String(), primary_key=True),
    sa.Column("org_traffic", sa.BigInteger(), nullable=False),
    sa.Index(None, "domain", "date"),
    schema=AZALEA_SCHEMA_NAME,
)
