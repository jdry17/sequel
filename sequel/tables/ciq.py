"""CIQ reference / lookup tables in the `ciq` schema.

Small, rarely-changing enumeration and display-metadata tables cloned from
Snowflake.  Column names follow lowercase snake_case convention.
"""
import sqlalchemy as sa

from sequel.metadata import metadata
from sequel.schemas import CIQ_SCHEMA_NAME

# ---------------------------------------------------------------------------
# ciq_data_item — master list of all data items
# ---------------------------------------------------------------------------
ciq_data_item_table = sa.Table(
    "ciq_data_item",
    metadata,
    sa.Column("data_item_id",          sa.Integer(), primary_key=True),
    sa.Column("data_item_name",        sa.String(200), nullable=True),
    sa.Column("data_item_description", sa.Text(),      nullable=True),
    schema=CIQ_SCHEMA_NAME,
)

# ---------------------------------------------------------------------------
# ciq_data_item_financial — data items that appear in financial statements,
# keyed by (data_item_id, data_collection_type_id)
# ---------------------------------------------------------------------------
ciq_data_item_financial_table = sa.Table(
    "ciq_data_item_financial",
    metadata,
    sa.Column("data_item_id",           sa.Integer(), primary_key=True),
    sa.Column("data_collection_type_id", sa.Integer(), primary_key=True),
    schema=CIQ_SCHEMA_NAME,
)

# ---------------------------------------------------------------------------
# ciq_fin_unit_type — unit-type scaling multipliers
# (e.g. Actual = 1, Thousands = 1 000, Millions = 1 000 000)
# ---------------------------------------------------------------------------
ciq_fin_unit_type_table = sa.Table(
    "ciq_fin_unit_type",
    metadata,
    sa.Column("unit_type_id",    sa.Integer(),   primary_key=True),
    sa.Column("unit_type_name",  sa.String(20),  nullable=True),
    sa.Column("unit_type_value", sa.Integer(),   nullable=True),
    schema=CIQ_SCHEMA_NAME,
)

# ---------------------------------------------------------------------------
# ciq_period_type — period types: Annual, Quarterly, LTM, Semi-Annual, …
# ---------------------------------------------------------------------------
ciq_period_type_table = sa.Table(
    "ciq_period_type",
    metadata,
    sa.Column("period_type_id",           sa.Integer(),  primary_key=True),
    sa.Column("period_type_name",         sa.String(50), nullable=True),
    sa.Column("period_type_abbreviation", sa.String(3),  nullable=True),
    schema=CIQ_SCHEMA_NAME,
)

# ---------------------------------------------------------------------------
# ciq_currency — currencies with ISO code
# ---------------------------------------------------------------------------
ciq_currency_table = sa.Table(
    "ciq_currency",
    metadata,
    sa.Column("currency_id",         sa.Integer(),   primary_key=True),
    sa.Column("currency_name",       sa.String(50),  nullable=True),
    sa.Column("country_id",          sa.Integer(),   nullable=True),
    sa.Column("major_currency_flag", sa.Integer(),   nullable=True),
    sa.Column("iso_code",            sa.String(10),  nullable=True),
    schema=CIQ_SCHEMA_NAME,
)

# ---------------------------------------------------------------------------
# ciq_restatement_type — restatement-type labels
# ---------------------------------------------------------------------------
ciq_restatement_type_table = sa.Table(
    "ciq_restatement_type",
    metadata,
    sa.Column("restatement_type_id",   sa.Integer(),   primary_key=True),
    sa.Column("restatement_type_name", sa.String(200), nullable=True),
    schema=CIQ_SCHEMA_NAME,
)

# ---------------------------------------------------------------------------
# ciq_fin_data_collection_type — collection types: IS=1, BS=2, CF=3, …
# ---------------------------------------------------------------------------
ciq_fin_data_collection_type_table = sa.Table(
    "ciq_fin_data_collection_type",
    metadata,
    sa.Column("data_collection_type_id",   sa.Integer(),   primary_key=True),
    sa.Column("data_collection_type_name", sa.String(255), nullable=True),
    schema=CIQ_SCHEMA_NAME,
)

# ---------------------------------------------------------------------------
# ciq_fin_instance_to_collect_type — instance-to-collection link types
# ---------------------------------------------------------------------------
ciq_fin_instance_to_collect_type_table = sa.Table(
    "ciq_fin_instance_to_collect_type",
    metadata,
    sa.Column("instance_to_collection_type_id",   sa.Integer(),   primary_key=True),
    sa.Column("instance_to_collection_type_name", sa.String(100), nullable=True),
    schema=CIQ_SCHEMA_NAME,
)

# ---------------------------------------------------------------------------
# ciq_fin_display — display order and visibility per
# (data_item_id, data_collection_type_id, reporting_template_id)
# ---------------------------------------------------------------------------
ciq_fin_display_table = sa.Table(
    "ciq_fin_display",
    metadata,
    sa.Column("data_item_id",           sa.Integer(), primary_key=True),
    sa.Column("data_collection_type_id", sa.Integer(), primary_key=True),
    sa.Column("reporting_template_id",  sa.Integer(), primary_key=True),
    sa.Column("line_order",             sa.Integer(), nullable=True),
    sa.Column("summary_display",        sa.Integer(), nullable=True),
    sa.Column("detail_display",         sa.Integer(), nullable=True),
    schema=CIQ_SCHEMA_NAME,
)

# ---------------------------------------------------------------------------
# ciq_simple_industry — industry classifications (60+ industries)
# (e.g. Energy Equipment and Services, Metals and Mining, Pharmaceuticals, …)
# ---------------------------------------------------------------------------
ciq_simple_industry_table = sa.Table(
    "ciq_simple_industry",
    metadata,
    sa.Column("simple_industry_id",          sa.Integer(),   primary_key=True),
    sa.Column("simple_industry_description", sa.String(200), nullable=True),
    schema=CIQ_SCHEMA_NAME,
)

# ---------------------------------------------------------------------------
# ref_reporting_template_type — reporting template types
# (Standard=1, REIT=19, Life Insurance=18, …)
# ---------------------------------------------------------------------------
ref_reporting_template_type_table = sa.Table(
    "ref_reporting_template_type",
    metadata,
    sa.Column("template_type_id",   sa.Integer(),  primary_key=True),
    sa.Column("template_type_name", sa.String(50), nullable=True),
    sa.Column("description",        sa.Text(),     nullable=True),
    schema=CIQ_SCHEMA_NAME,
)
