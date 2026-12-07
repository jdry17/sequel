import sqlalchemy as sa

from sequel.metadata import metadata
from sequel.schemas import AZALEA_SCHEMA_NAME

AZALEA_APPMAGIC_RANKINGS_TABLE_NAME = "appmagic_rankings"

# not a hypertable today. If it becomes one later, this needs no change: only
# a UNIQUE/PRIMARY KEY index has to include the partitioning (time) column on
# a hypertable, and the PK below already does -- plain indexes like the two
# further down can stay ordered however queries need
azalea_appmagic_rankings_table = sa.Table(
    AZALEA_APPMAGIC_RANKINGS_TABLE_NAME,
    metadata,
    sa.Column("time", sa.DateTime(timezone=False), primary_key=True),
    sa.Column("country", sa.String(), primary_key=True),
    sa.Column("store_id", sa.Integer(), primary_key=True),
    sa.Column("store_app_id", sa.String(), primary_key=True),
    sa.Column("category_id", sa.Integer(), primary_key=True),
    sa.Column("ranking", sa.Integer(), nullable=False),
    sa.Index(None, "store_id", "store_app_id"),
    # store_app_id alone, not (store_id, store_app_id): queries filter on it
    # without country (see azalea/app.py's ix_app_downloads_store_app_id for
    # the same reasoning, confirmed there via benchmark). time appended for
    # optional range queries. category_id is effectively constant for
    # web_traffic.js's filter -- every row in the live table has category_id
    # 88 or 175, the exact pair it filters on -- so it adds no selectivity as
    # a key column. It's in INCLUDE instead, alongside every other column that
    # query selects (country, ranking), so its store_app_id/time-filtered scan
    # can run as an index-only scan instead of a heap fetch per row (confirmed
    # via EXPLAIN ANALYZE: the prior index made this an Index Scan reading
    # ~1 heap block per output row, which dominated the query's cost even
    # though the index probe itself was cheap and fully selective). store_id
    # is also included for an anticipated future reader -- no current query
    # against this index needs it (see azalea/app.py's covering index for a
    # case where a second real reader does)
    sa.Index(
        None, "store_app_id", "time",
        postgresql_include=["category_id", "country", "ranking", "store_id"],
    ),
    schema=AZALEA_SCHEMA_NAME,
)
