import sqlalchemy as sa

from sequel.metadata import metadata
from sequel.schemas import AZALEA_SCHEMA_NAME

AZALEA_ARCTIC_SHIFT_TABLE_NAME = "arctic_shift"

# not a hypertable today. If it becomes one later, this needs no change: only
# a UNIQUE/PRIMARY KEY index has to include the partitioning (time) column on
# a hypertable, and the PK below already does -- the plain index further down
# can stay ordered however queries need
azalea_arctic_shift_table = sa.Table(
    AZALEA_ARCTIC_SHIFT_TABLE_NAME,
    metadata,
    sa.Column("time", sa.DateTime(timezone=False), primary_key=True),
    # subreddit doesn't contain leading r/
    sa.Column("subreddit", sa.String(), primary_key=True),
    # metric might be posts/score
    sa.Column("metric", sa.String(), primary_key=True),
    sa.Column("value", sa.Float(), nullable=True),
    # leading column serves plain subreddit lookups too, so there's no need
    # for a separate subreddit-only index alongside this one
    sa.Index(None, "subreddit", "time"),
    schema=AZALEA_SCHEMA_NAME,
)
