import sqlalchemy as sa

from sequel.metadata import metadata
from sequel.schemas import AZALEA_SCHEMA_NAME

AZALEA_CIQ_PRICES_TABLE_NAME = "ciq_prices"
AZALEA_CIQ_SPLITS_TABLE_NAME = "ciq_splits"
AZALEA_CIQ_MARKET_CAP_TABLE_NAME = "ciq_market_cap"
AZALEA_CIQ_EXCHANGE_RATE_TABLE_NAME = "ciq_exchange_rate"

azalea_ciq_prices_table = sa.Table(
    AZALEA_CIQ_PRICES_TABLE_NAME,
    metadata,
    sa.Column("time", sa.DateTime(timezone=False), primary_key=True),
    sa.Column("ciq_trading_item_id", sa.Integer(), primary_key=True),
    sa.Column("open", sa.Float(), nullable=True),
    sa.Column("high", sa.Float(), nullable=True),
    sa.Column("low", sa.Float(), nullable=True),
    sa.Column("close", sa.Float(), nullable=True),
    sa.Column("mid", sa.Float(), nullable=True),
    sa.Column("bid", sa.Float(), nullable=True),
    sa.Column("ask", sa.Float(), nullable=True),
    sa.Column("volume", sa.Float(), nullable=True),
    sa.Column("vwap", sa.Float(), nullable=True),
    # covering index: a query for one trading item's full price history was
    # taking ~2.4s, almost entirely disk I/O fetching heap rows -- ciq_prices
    # is clustered by time (its PK leads with time), so one trading item's
    # rows are scattered across nearly the whole 12GB table. INCLUDE puts the
    # columns actual consumers need (prices.js needs close;
    # graphs/universe/graph/data/ciq/market.py needs open/high/low/close/
    # volume) directly in the index, so an index-only scan can skip the heap
    # -- and its scattered I/O -- entirely. Replaces the plain
    # ciq_trading_item_id-only index: this one's leading column already
    # serves single-column lookups just as well.
    sa.Index(
        None, "ciq_trading_item_id", "time",
        postgresql_include=["open", "high", "low", "close", "volume"],
    ),
    schema=AZALEA_SCHEMA_NAME
)

# ---------------------------------------------------------------------------
# CIQ financial statement tables
# ---------------------------------------------------------------------------
# These five tables are a company-scoped mirror of the corresponding Snowflake
# tables (CIQFINPERIOD, CIQFININSTANCE, …).  Only the columns that appear in
# the graphs/universe/graph/data/capiq/financials.py queries are stored; data
# is restricted to the Standard Industrial template and to the period types and
# instance-selection flags used there.
#
# ciq_fin_instance uses filing_date as its temporal axis for incremental loading.
# The other four tables are "stateless" — their data_fn returns a plain DataFrame
# and the framework's per-key span stats are skipped (see _is_ts_data in
# azalea/datasets.py).
# ---------------------------------------------------------------------------

AZALEA_CIQ_FIN_PERIOD_TABLE_NAME = "ciq_fin_period"
AZALEA_CIQ_FIN_INSTANCE_TABLE_NAME = "ciq_fin_instance"
AZALEA_CIQ_FIN_INSTANCE_TO_COLLECTION_TABLE_NAME = "ciq_fin_instance_to_collection"
AZALEA_CIQ_FIN_COLLECTION_TABLE_NAME = "ciq_fin_collection"
AZALEA_CIQ_FIN_COLLECTION_DATA_TABLE_NAME = "ciq_fin_collection_data"

# CIQFINPERIOD — one row per (company, period type, fiscal year/quarter).
azalea_ciq_fin_period_table = sa.Table(
    AZALEA_CIQ_FIN_PERIOD_TABLE_NAME,
    metadata,
    sa.Column("ciq_financial_period_id", sa.Integer(), primary_key=True),  # FINANCIALPERIODID
    sa.Column("ciq_company_id", sa.Integer(), nullable=False),             # COMPANYID
    sa.Column("ciq_period_type_id", sa.Integer(), nullable=False),  # PERIODTYPEID (1=Annual, 2=Q, 4=LTM, 10=Semi)
    sa.Column("fiscal_year", sa.Integer(), nullable=True),          # FISCALYEAR
    sa.Column("fiscal_quarter", sa.Integer(), nullable=True),       # FISCALQUARTER
    sa.Column("calendar_year", sa.Integer(), nullable=True),        # CALENDARYEAR
    sa.Column("calendar_quarter", sa.Integer(), nullable=True),     # CALENDARQUARTER
    # every read starts from a company's periods of some types -- the financials
    # report and the collections loader both -- and with only the PK that was a
    # scan of all ~4M rows, ~200ms of a one-company report's 1.6s
    sa.Index(None, "ciq_company_id", "ciq_period_type_id"),
    schema=AZALEA_SCHEMA_NAME,
)

# CIQFININSTANCE — a specific filing of a period (10-K, 10-Q, restatement, …).
# Every version of a period that changed its figures, for point-in-time history:
# see datasets/loaders/ciq/financials/instances.py for the filter. CIQ's LATEST*
# flags aren't stored -- they change as new filings arrive, so would go stale.
# filing_date is the temporal axis for incremental windowed loading.
azalea_ciq_fin_instance_table = sa.Table(
    AZALEA_CIQ_FIN_INSTANCE_TABLE_NAME,
    metadata,
    sa.Column("ciq_financial_instance_id", sa.Integer(), primary_key=True),  # FINANCIALINSTANCEID
    sa.Column("ciq_financial_period_id", sa.Integer(), nullable=False),       # FINANCIALPERIODID → ciq_fin_period
    sa.Column("period_end_date", sa.DateTime(), nullable=False),               # PERIODENDDATE
    sa.Column("filing_date", sa.DateTime(), nullable=False),                   # FILINGDATE (temporal axis)
    sa.Column("ciq_currency_id", sa.Integer(), nullable=True),                         # CURRENCYID
    sa.Column("ciq_instance_type_id", sa.Integer(), nullable=True),                    # INSTANCETYPEID
    sa.Column("ciq_restatement_type_id", sa.Integer(), nullable=True),                 # RESTATEMENTTYPEID
    # the join from a company's periods to their instances -- without it that was
    # a scan of all ~4M rows, ~600ms of a one-company report's 1.6s
    sa.Index(None, "ciq_financial_period_id"),
    schema=AZALEA_SCHEMA_NAME,
)

# CIQFININSTANCETOCOLLECTION — links an instance to its financial-statement collections.
# All collection types are stored (As Reported, LTM, Q4-BS, YTD, etc.);
# no filter on INSTANCETOCOLLECTIONTYPEID is applied.
azalea_ciq_fin_instance_to_collection_table = sa.Table(
    AZALEA_CIQ_FIN_INSTANCE_TO_COLLECTION_TABLE_NAME,
    metadata,
    sa.Column("ciq_financial_instance_id", sa.Integer(), primary_key=True),    # FINANCIALINSTANCEID
    sa.Column("ciq_financial_collection_id", sa.Integer(), primary_key=True),  # FINANCIALCOLLECTIONID
    sa.Column("ciq_instance_to_collection_type_id", sa.Integer(), nullable=False),  # INSTANCETOCOLLECTIONTYPEID
    schema=AZALEA_SCHEMA_NAME,
)

# CIQFINCOLLECTION — one collection per statement type (IS/BS/CF, plus
# TEV/Capital and EPS) per instance.
azalea_ciq_fin_collection_table = sa.Table(
    AZALEA_CIQ_FIN_COLLECTION_TABLE_NAME,
    metadata,
    sa.Column("ciq_financial_collection_id", sa.Integer(), primary_key=True),  # FINANCIALCOLLECTIONID
    sa.Column("ciq_financial_instance_id", sa.Integer(), nullable=False),    # FINANCIALINSTANCEID (native FK on ciqFinCollection)
    sa.Column("ciq_data_collection_type_id", sa.Integer(), nullable=False),  # DATACOLLECTIONTYPEID (1=IS, 2=BS, 3=CF, 5=TEV/Capital, 15=EPS)
    sa.Column("ciq_currency_id", sa.Integer(), nullable=True),               # CURRENCYID
    schema=AZALEA_SCHEMA_NAME,
)

# CIQFINCOLLECTIONDATA — the actual line-item values.
# data_item_value is DATAITEMVALUE scaled to absolute units via UNITTYPEVALUE.
# A hypertable partitioned by collection id, with columnstore -- see
# infrastructure/alembic/ad_hoc/11_convert_ciq_fin_collection_data_to_hypertable.md
azalea_ciq_fin_collection_data_table = sa.Table(
    AZALEA_CIQ_FIN_COLLECTION_DATA_TABLE_NAME,
    metadata,
    sa.Column("ciq_financial_collection_id", sa.Integer(), primary_key=True),  # FINANCIALCOLLECTIONID
    sa.Column("ciq_data_item_id", sa.Integer(), primary_key=True),              # DATAITEMID
    sa.Column("data_item_value", sa.Float(), nullable=True),                    # DATAITEMVALUE * UNITTYPEVALUE
    sa.Column("ciq_unit_type_id", sa.Integer(), nullable=True),            # UNITTYPEID (kept for traceability)
    schema=AZALEA_SCHEMA_NAME,
)

azalea_ciq_splits_table = sa.Table(
    AZALEA_CIQ_SPLITS_TABLE_NAME,
    metadata,
    # split time
    sa.Column("split_time", sa.DateTime(timezone=False), primary_key=True),
    sa.Column("ciq_trading_item_id", sa.Integer(), primary_key=True),
    sa.Column("split_factor", sa.Float(), nullable=False),
    sa.Column("next_split_time", sa.DateTime(timezone=False), nullable=False),
    sa.Index(None, "ciq_trading_item_id"),
    schema=AZALEA_SCHEMA_NAME
)

# CIQMARKETCAP — daily company-level market cap, stored as S&P deliver it.
# marketCap and TEV are in millions of the currency of the company's primary
# trading item -- which is the trading item stocks_v2 holds, so it is the same
# currency as its prices. S&P carry values forward over non-trading days,
# weekends included.
azalea_ciq_market_cap_table = sa.Table(
    AZALEA_CIQ_MARKET_CAP_TABLE_NAME,
    metadata,
    sa.Column("pricing_date", sa.DateTime(timezone=False), primary_key=True),  # PRICINGDATE
    sa.Column("ciq_company_id", sa.Integer(), primary_key=True),              # COMPANYID
    sa.Column("market_cap", sa.Float(), nullable=True),                       # MARKETCAP
    sa.Column("tev", sa.Float(), nullable=True),                              # TEV
    sa.Column("shares_outstanding", sa.BigInteger(), nullable=True),          # SHARESOUTSTANDING
    # covering index, as on ciq_prices: the PK leads with time, so one
    # company's rows are scattered across the table. This serves both the
    # latest value for a company and its full history index-only.
    sa.Index(
        None, "ciq_company_id", "pricing_date",
        postgresql_include=["market_cap"],
    ),
    schema=AZALEA_SCHEMA_NAME
)

# CIQEXCHANGERATE: price_close is units of the currency per USD, so a
# local-currency amount divided by it is in USD. One rate per market snapshot
# (CIQEXCHANGERATESNAP): 6 = London Close is the only one going back before
# 2016; the others (3-5, 7, 8 -- Sydney/Tokyo close, London/New York midday,
# New York close) start 2016-08-26. Rates are carried forward over weekends
# and holidays; best_price_date is the date the value actually comes from.
# LATESTSNAPFLAG isn't stored: snap IDs run in time-of-day order, so the
# latest snapshot for a date is its highest ciq_snap_id.
azalea_ciq_exchange_rate_table = sa.Table(
    AZALEA_CIQ_EXCHANGE_RATE_TABLE_NAME,
    metadata,
    sa.Column("price_date", sa.DateTime(timezone=False), primary_key=True),  # PRICEDATE
    sa.Column("ciq_currency_id", sa.Integer(), primary_key=True),            # CURRENCYID
    sa.Column("ciq_snap_id", sa.Integer(), primary_key=True),                # SNAPID
    sa.Column("price_close", sa.Float(), nullable=True),                     # PRICECLOSE
    sa.Column("best_price_date", sa.DateTime(timezone=False), nullable=True),  # BESTPRICEDATE
    sa.Column("carry_forward_flag", sa.Integer(), nullable=True),            # CARRYFORWARDFLAG
    schema=AZALEA_SCHEMA_NAME
)