import sqlalchemy as sa

from sequel.metadata import metadata
from sequel.schemas import AZALEA_SCHEMA_NAME

AZALEA_VIEWSTATS_TABLE_NAME = "viewstats"

azalea_viewstats_table = sa.Table(
    AZALEA_VIEWSTATS_TABLE_NAME,
    metadata,
    sa.Column("date", sa.DateTime(timezone=False), primary_key=True),
    # not returned by viewstats; it's the handle the stats were requested for
    sa.Column("handle", sa.String(), primary_key=True),
    sa.Column("inserted_at", sa.DateTime(timezone=False), nullable=True),
    sa.Column("id", sa.String(), nullable=True),
    sa.Column("subscriber_count", sa.BigInteger(), nullable=True),
    sa.Column("view_count", sa.BigInteger(), nullable=True),
    sa.Column("video_count", sa.BigInteger(), nullable=True),
    sa.Column("long_views", sa.BigInteger(), nullable=True),
    sa.Column("short_views", sa.BigInteger(), nullable=True),
    # leading column serves plain handle lookups too
    sa.Index(None, "handle", "date"),
    schema=AZALEA_SCHEMA_NAME,
)
