import sqlalchemy as sa

from sequel.metadata import metadata
from sequel.schemas import AZALEA_SCHEMA_NAME

AZALEA_YOUTUBE_STATS_TABLE_NAME = "youtube_stats"

# not a hypertable today. If it becomes one later, this needs no change: only
# a UNIQUE/PRIMARY KEY index has to include the partitioning (time) column on
# a hypertable, and the PK below already does -- the plain index further down
# can stay ordered however queries need
azalea_youtube_stats_table = sa.Table(
    AZALEA_YOUTUBE_STATS_TABLE_NAME,
    metadata,
    sa.Column("time", sa.DateTime(timezone=False), primary_key=True),
    sa.Column("channel_id", sa.String(), primary_key=True),
    sa.Column("view_count", sa.BigInteger(), nullable=False),
    sa.Column("subscriber_count", sa.BigInteger(), nullable=False),
    sa.Column("video_count", sa.BigInteger(), nullable=False),
    # leading column serves plain channel_id lookups too, so there's no need
    # for a separate channel_id-only index alongside this one
    sa.Index(None, "channel_id", "time"),
    schema=AZALEA_SCHEMA_NAME,
)
