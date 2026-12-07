import sqlalchemy as sa

from sequel.metadata import metadata
from sequel.schemas import AZALEA_SCHEMA_NAME

AZALEA_APP_DOWNLOADS_TABLE_NAME = "app_downloads"

# appmagic_categories/app_downloads_model_params use NULL for "Overall", but
# postgres primary key columns can't be NULL -- this table uses this sentinel
# in store_category_id instead, so the whole row identity can be a plain
# composite primary key with no surrogate id column
OVERALL_CATEGORY_ID = "OVERALL"

# not a hypertable today. If it becomes one later, this needs no change: only
# a UNIQUE/PRIMARY KEY index has to include the partitioning (time) column on
# a hypertable, and the PK below already does -- the plain index further down
# can stay ordered however queries need
azalea_app_downloads_table = sa.Table(
    AZALEA_APP_DOWNLOADS_TABLE_NAME,
    metadata,
    sa.Column("time", sa.DateTime(timezone=False), primary_key=True),
    sa.Column("country", sa.String(), primary_key=True),
    sa.Column("store_id", sa.Integer(), primary_key=True),
    sa.Column("store_app_id", sa.String(), primary_key=True),
    # a store's own native category id, e.g. App Store genre ids are numeric
    # ("6014" for Games), Play Store category ids are string slugs ("GAME",
    # "GAME_ACTION") -- OVERALL_CATEGORY_ID for the store-wide chart, not any
    # single category
    sa.Column("store_category_id", sa.String(), primary_key=True),
    sa.Column("downloads", sa.Float(), nullable=False),
    # store_app_id alone, not (store_id, store_app_id): store_app_id is unique
    # across both stores already (App Store ids are numeric, Play Store ids are
    # reverse-domain package names, so the formats can't collide), and queries
    # filter on it alone -- a composite index leading with store_id forces a
    # separate index descent per possible store_id for every store_app_id
    # (confirmed via EXPLAIN: 2x the index searches for no benefit), where this
    # index does one. time appended for optional range queries. store_category_id
    # is a constant (write_fn always writes OVERALL_CATEGORY_ID; confirmed no
    # other value exists in the live table) so it adds no selectivity as a key
    # column -- it's in INCLUDE instead, alongside every other column both
    # current consumers select (web_traffic.js, graphs/topic/graph/data/
    # appmagic.py's get_downloads), so their store_app_id/time-filtered queries
    # can run as index-only scans instead of a heap fetch per row (confirmed
    # via EXPLAIN ANALYZE: the prior index made this a Bitmap Heap Scan reading
    # ~1 heap block per output row, which dominated the query's cost even
    # though the index probe itself was cheap and fully selective)
    sa.Index(
        None, "store_app_id", "time",
        postgresql_include=["store_category_id", "country", "store_id", "downloads"],
    ),
    schema=AZALEA_SCHEMA_NAME,
)
