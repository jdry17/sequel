import sqlalchemy as sa

from sequel.metadata import metadata
from sequel.schemas import APPMAGIC_SCHEMA_NAME

APPMAGIC_CATEGORIES_TABLE_NAME = "appmagic_categories"

# Maps appmagic's own category id (as stored in azalea.appmagic_rankings) to
# the corresponding real store's category id, per appmagic store_id (also
# appmagic's own native numbering, not app_stores.id). store_category_id is
# nullable since appmagic's "overall" category has no equivalent real
# store category.
appmagic_categories_table = sa.Table(
    APPMAGIC_CATEGORIES_TABLE_NAME,
    metadata,
    # don't want autoincrement below since use appmagic internal ID
    sa.Column("id", sa.Integer(), primary_key=True),
    sa.Column("store_id", sa.Integer(), nullable=False),
    sa.Column("name", sa.String(), nullable=False),
    sa.Column("store_category_id", sa.String(), nullable=True),
    schema=APPMAGIC_SCHEMA_NAME
)