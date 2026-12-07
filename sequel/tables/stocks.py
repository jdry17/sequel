import sqlalchemy as sa

from sequel.metadata import metadata
from sequel.tables.ciq import ciq_simple_industry_table
from sequel.tables.openfigi import exchanges_table as openfigi_exchanges_table

UNIVERSES_TABLE_NAME = "universes"
MIC_CODES_TABLE_NAME = "mic_codes"
MIC_EXCHANGES_TABLE_NAME = "mic_exchanges"

mic_codes_table = sa.Table(
    MIC_CODES_TABLE_NAME,
    metadata,
    sa.Column("code", sa.String(), primary_key=True),
    sa.Column("operating_code", sa.String(), nullable=False)
)

# there's a many to many mapping between mic and exchange codes
mic_exchanges_table = sa.Table(
    MIC_EXCHANGES_TABLE_NAME,
    metadata,
    sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
    sa.Column("mic_code", sa.ForeignKey(mic_codes_table.c.code, ondelete="CASCADE"),
              nullable=False),
    sa.Column("exchange_code", sa.ForeignKey(openfigi_exchanges_table.c.code),
              nullable=False),
)

universes_table = sa.Table(
    UNIVERSES_TABLE_NAME,
    metadata,
    sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
    sa.Column("name", sa.String(), unique=True),
)

# the tables below are part of an effort to migrate towards using CIQ identifiers
# as a more integral part of our own system

STOCKS_V2_TABLE_NAME = "stocks_v2"
EXCHANGES_V2_TABLE_NAME = "exchanges_v2"
STOCK_MAPPINGS_V2_TABLE_NAME = "stock_mappings_v2"
PROTECTED_STOCK_MAPPINGS_TABLE_NAME = "protected_stock_mappings"
UNIVERSE_EXCHANGES_V2_TABLE_NAME = "universe_exchanges_v2"
STOCK_TOPIC_WEIGHTS_TABLE_NAME = "stock_topic_weights"

exchanges_v2_table = sa.Table(
    EXCHANGES_V2_TABLE_NAME,
    metadata,
    sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
    sa.Column("ciq_exchange_id", sa.Integer(), nullable=False, unique=True),
    sa.Column("name", sa.String(), nullable=False),
    sa.Column("iso_currency_code", sa.String(), nullable=True),
    sa.Column("iso_country_code", sa.String(), nullable=True),
    sa.Column("symbol", sa.String(), nullable=True),
    sa.Column("operating_mic", sa.String(), nullable=True),
    sa.Column("segment_mic", sa.String(), nullable=True),
    sa.Column("published_mic", sa.String(), nullable=True),
)

stocks_v2_table = sa.Table(
    STOCKS_V2_TABLE_NAME,
    metadata,
    # id is internal integer ID
    sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
    sa.Column("company_name", sa.String(), nullable=False),
    sa.Column("security_name", sa.String(), nullable=False),
    sa.Column("ciq_security_id", sa.Integer(), nullable=False),
    sa.Column("ciq_trading_item_id", sa.Integer(), nullable=False, unique=True),
    sa.Column("ciq_company_id", sa.Integer(), nullable=False),
    sa.Column("ciq_simple_industry_id", sa.ForeignKey(ciq_simple_industry_table.c.simple_industry_id), nullable=True),
    sa.Column("exchange_id", sa.ForeignKey(exchanges_v2_table.c.id), nullable=False),
    sa.Index(None, "exchange_id"),
)

universe_exchanges_v2_table = sa.Table(
    UNIVERSE_EXCHANGES_V2_TABLE_NAME,
    metadata,
    sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
    sa.Column("universe_id", sa.ForeignKey(universes_table.c.id)),
    sa.Column("exchange_id", sa.ForeignKey(exchanges_v2_table.c.id)),
    sa.Index(None, "universe_id"),
    sa.Index(None, "exchange_id"),
)

# each stock's topic weights, as computed by a universe graph run
stock_topic_weights_table = sa.Table(
    STOCK_TOPIC_WEIGHTS_TABLE_NAME,
    metadata,
    sa.Column("time", sa.DateTime(timezone=False), primary_key=True),
    sa.Column("stock_id", sa.Integer(), primary_key=True),
    sa.Column("topic_id", sa.Integer(), primary_key=True),
    sa.Column("graph_run_id", sa.ForeignKey("graph_runs.id", ondelete="CASCADE"), primary_key=True),
    sa.Column("weight", sa.Float(), nullable=True),
    sa.Index(None, "graph_run_id"),
    sa.Index(None, "stock_id", "graph_run_id"),
)
