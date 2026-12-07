import sqlalchemy as sa

from sequel.metadata import metadata
from sequel.schemas import AZALEA_SCHEMA_NAME

AZALEA_SOCIAL_BLADE_YOUTUBE_TABLE_NAME = "social_blade_youtube"
AZALEA_SOCIAL_BLADE_INSTAGRAM_TABLE_NAME = "social_blade_instagram"
AZALEA_SOCIAL_BLADE_TIKTOK_TABLE_NAME = "social_blade_tiktok"

# none of the three tables below are hypertables today. If any becomes one
# later, this needs no change: only a UNIQUE/PRIMARY KEY index has to include
# the partitioning (time) column on a hypertable, and each PK below already
# does -- the plain indexes further down can stay ordered however queries need
azalea_social_blade_youtube_table = sa.Table(
    AZALEA_SOCIAL_BLADE_YOUTUBE_TABLE_NAME,
    metadata,
    sa.Column("time", sa.DateTime(timezone=False), primary_key=True),
    sa.Column("channel_id", sa.String(), primary_key=True),
    sa.Column("subscribers", sa.BigInteger(), nullable=True),
    sa.Column("views", sa.BigInteger(), nullable=True),
    sa.Column("videos", sa.BigInteger(), nullable=True),
    # leading column serves plain channel_id lookups too, so there's no need
    # for a separate channel_id-only index alongside this one
    sa.Index(None, "channel_id", "time"),
    schema=AZALEA_SCHEMA_NAME,
)

azalea_social_blade_instagram_table = sa.Table(
    AZALEA_SOCIAL_BLADE_INSTAGRAM_TABLE_NAME,
    metadata,
    sa.Column("time", sa.DateTime(timezone=False), primary_key=True),
    sa.Column("username", sa.String(), primary_key=True),
    sa.Column("followers", sa.BigInteger(), nullable=True),
    sa.Column("following", sa.BigInteger(), nullable=True),
    sa.Column("media_count", sa.BigInteger(), nullable=True),
    # leading column serves plain username lookups too, so there's no need
    # for a separate username-only index alongside this one
    sa.Index(None, "username", "time"),
    schema=AZALEA_SCHEMA_NAME,
)

azalea_social_blade_tiktok_table = sa.Table(
    AZALEA_SOCIAL_BLADE_TIKTOK_TABLE_NAME,
    metadata,
    sa.Column("time", sa.DateTime(timezone=False), primary_key=True),
    sa.Column("user_id", sa.String(), primary_key=True),
    sa.Column("followers", sa.BigInteger(), nullable=True),
    sa.Column("following", sa.BigInteger(), nullable=True),
    sa.Column("likes", sa.BigInteger(), nullable=True),
    sa.Column("videos", sa.BigInteger(), nullable=True),
    # leading column serves plain user_id lookups too, so there's no need
    # for a separate user_id-only index alongside this one
    sa.Index(None, "user_id", "time"),
    schema=AZALEA_SCHEMA_NAME,
)
