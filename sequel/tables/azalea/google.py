import sqlalchemy as sa

from sequel.metadata import metadata
from sequel.schemas import AZALEA_SCHEMA_NAME

AZALEA_GOOGLE_TRENDS_TABLE_NAME = "google_trends"

# not a hypertable today. If it becomes one later, this needs no change: only
# a UNIQUE/PRIMARY KEY index has to include the partitioning (time) column on
# a hypertable, and the PK below already does -- the plain index further down
# can stay ordered however queries need
azalea_google_trends_table = sa.Table(
    AZALEA_GOOGLE_TRENDS_TABLE_NAME,
    metadata,
    sa.Column("time", sa.DateTime(timezone=False), primary_key=True),
    sa.Column("geo", sa.String(), primary_key=True),
    sa.Column("keywords_hash", sa.String(), primary_key=True),
    # individual keyword within the group, e.g. "apple"
    sa.Column("keyword", sa.String(), primary_key=True),
    sa.Column("value", sa.Float(), nullable=False),
    # geo has very low cardinality (currently just "WW", unlikely to ever be
    # more than a handful) next to keywords_hash, so it's the trailing
    # equality column rather than the leading one; time trails that for
    # optional range queries -- without geo in some index at all, a query
    # for a specific (geo, keywords_hash) pair fetches every geo sharing that
    # hash and filters afterward (a topic collects the same keyword set
    # across WW plus each of its countries, so hashes are routinely shared
    # across geos) -- measured ~49% of fetched rows discarded on a real query.
    # Replaces a prior (keywords_hash, keyword) index: no query anywhere in
    # datasets/, graphs/, website/, or scratch/ ever filters on keyword (only
    # keywords_hash/geo are filtered; keyword is only ever selected as output
    # or used for PK uniqueness) -- confirmed via repo-wide search before
    # dropping it
    sa.Index(None, "keywords_hash", "geo", "time"),
    schema=AZALEA_SCHEMA_NAME,
)
