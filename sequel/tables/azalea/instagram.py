import sqlalchemy as sa

from sequel.metadata import metadata
from sequel.schemas import AZALEA_SCHEMA_NAME

AZALEA_INSTAGRAM_STATS_TABLE_NAME = "instagram_stats"

# not a hypertable today. If it becomes one later, this needs no change: only
# a UNIQUE/PRIMARY KEY index has to include the partitioning (time) column on
# a hypertable, and the PK below already does -- the plain index further down
# can stay ordered however queries need
azalea_instagram_stats_table = sa.Table(
    AZALEA_INSTAGRAM_STATS_TABLE_NAME,
    metadata,
    sa.Column("time", sa.DateTime(timezone=False), primary_key=True),
    sa.Column("username", sa.String(), primary_key=True),
    sa.Column("followers_count", sa.BigInteger(), nullable=True),
    sa.Column("media_count", sa.BigInteger(), nullable=True),
    sa.Column("follows_count", sa.BigInteger(), nullable=True),
    # leading column serves plain username lookups too, so there's no need
    # for a separate username-only index alongside this one
    sa.Index(None, "username", "time"),
    schema=AZALEA_SCHEMA_NAME,
)
