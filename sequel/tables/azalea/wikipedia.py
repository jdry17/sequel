import sqlalchemy as sa

from sequel.metadata import metadata
from sequel.schemas import AZALEA_SCHEMA_NAME

AZALEA_WIKIPEDIA_PAGEVIEWS_TABLE_NAME = "wikipedia_pageviews"

# not a hypertable today. If it becomes one later, this needs no change: only
# a UNIQUE/PRIMARY KEY index has to include the partitioning (time) column on
# a hypertable, and the PK below already does -- the plain index further down
# can stay ordered however queries need
azalea_wikipedia_pageviews_table = sa.Table(
    AZALEA_WIKIPEDIA_PAGEVIEWS_TABLE_NAME,
    metadata,
    sa.Column("time", sa.DateTime(timezone=False), primary_key=True),
    # project refers to specific wikipedia instance (e.g., en.wikipedia.org)
    sa.Column("project", sa.String(), primary_key=True),
    sa.Column("page", sa.String(), primary_key=True),
    sa.Column("views", sa.BigInteger(), nullable=False),
    # (project, page) also serves the write path's delete-by-(project, page)
    # (see datasets/loaders/wikipedia.py), so time is appended here rather
    # than replacing it with a separate page-only index
    sa.Index(None, "project", "page", "time"),
    schema=AZALEA_SCHEMA_NAME,
)
