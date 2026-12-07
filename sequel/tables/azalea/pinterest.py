import sqlalchemy as sa

from sequel.metadata import metadata
from sequel.schemas import AZALEA_SCHEMA_NAME

AZALEA_PINTEREST_TRENDS_TABLE_NAME = "pinterest_trends"

# Weekly Pinterest Trends interest in a topic's terms, one row per term and week.
# A topic's terms in a region are fetched together, so their values share a scale
# only within that group: terms_hash identifies the group, as keywords_hash does in
# google_trends, and the same term in two groups is two series
azalea_pinterest_trends_table = sa.Table(
    AZALEA_PINTEREST_TRENDS_TABLE_NAME,
    metadata,
    # start of the week, a Monday, as Pinterest dates it
    sa.Column("time", sa.DateTime(timezone=False), primary_key=True),
    # the country param Pinterest takes, e.g. "US" or "GB+IE"
    sa.Column("region", sa.String(), primary_key=True),
    sa.Column("terms_hash", sa.String(), primary_key=True),
    # individual term within the group, e.g. "hollister outfits"
    sa.Column("term", sa.String(), primary_key=True),
    sa.Column("value", sa.Float(), nullable=False),
    sa.Index(None, "terms_hash", "region", "time"),
    schema=AZALEA_SCHEMA_NAME,
)
