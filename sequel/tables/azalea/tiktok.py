import sqlalchemy as sa

from sequel.metadata import metadata
from sequel.schemas import AZALEA_SCHEMA_NAME

AZALEA_TIKTOK_STATS_TABLE_NAME = "tiktok_stats"

# not a hypertable today. If it becomes one later, this needs no change: only
# a UNIQUE/PRIMARY KEY index has to include the partitioning (time) column on
# a hypertable, and the PK below already does -- the plain index further down
# can stay ordered however queries need
azalea_tiktok_stats_table = sa.Table(
    AZALEA_TIKTOK_STATS_TABLE_NAME,
    metadata,
    sa.Column("time", sa.DateTime(timezone=False), primary_key=True),
    sa.Column("user_id", sa.String(), primary_key=True),
    sa.Column("follower_count", sa.BigInteger(), nullable=False),
    sa.Column("following_count", sa.BigInteger(), nullable=False),
    sa.Column("heart", sa.BigInteger(), nullable=False),
    sa.Column("heart_count", sa.BigInteger(), nullable=False),
    sa.Column("video_count", sa.BigInteger(), nullable=False),
    sa.Column("digg_count", sa.BigInteger(), nullable=False),
    sa.Column("friend_count", sa.BigInteger(), nullable=False),
    # leading column serves plain user_id lookups too, so there's no need
    # for a separate user_id-only index alongside this one
    sa.Index(None, "user_id", "time"),
    schema=AZALEA_SCHEMA_NAME,
)
