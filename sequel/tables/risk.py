"""Risk model outputs, written by the risk graph (graphs/risk) once per graph run.

Every table but factors holds each run's full history, keyed by graph_run_id
first: readers use the latest successful run, and graph-cleanup deletes old runs
whole, so a run's rows are always read and deleted together. Times are the
graph's trade times, naive UTC.
"""
import sqlalchemy as sa

from sequel.metadata import metadata
from sequel.schemas import RISK_SCHEMA_NAME
from sequel.tables.graph import graph_runs_table

FACTORS_TABLE_NAME = "factors"
FACTOR_RETURNS_TABLE_NAME = "factor_returns"
FACTOR_COV_TABLE_NAME = "factor_cov"
LOADINGS_TABLE_NAME = "loadings"
SPECIFIC_RETURNS_TABLE_NAME = "specific_returns"
SPECIFIC_VAR_TABLE_NAME = "specific_var"


# one row per risk model factor, named by its signal path (e.g. "size/v1")
risk_factors_table = sa.Table(
    FACTORS_TABLE_NAME,
    metadata,
    sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
    sa.Column("name", sa.String(), nullable=False, unique=True),
    sa.Column("description", sa.String(), nullable=True),
    schema=RISK_SCHEMA_NAME,
)

# daily factor returns
risk_factor_returns_table = sa.Table(
    FACTOR_RETURNS_TABLE_NAME,
    metadata,
    sa.Column("graph_run_id", sa.ForeignKey(graph_runs_table.c.id, ondelete="CASCADE"), primary_key=True),
    sa.Column("time", sa.DateTime(timezone=False), primary_key=True),
    sa.Column("factor_id", sa.ForeignKey(risk_factors_table.c.id, ondelete="CASCADE"), primary_key=True),
    sa.Column("value", sa.Float(), nullable=True),
    # one factor's history, index-only and in time order
    sa.Index(None, "graph_run_id", "factor_id", "time", postgresql_include=["value"]),
    schema=RISK_SCHEMA_NAME,
)

# daily factor covariance, upper triangle only (factor_1_id <= factor_2_id): the
# diagonal is each factor's variance, from which its vol and correlations follow
risk_factor_cov_table = sa.Table(
    FACTOR_COV_TABLE_NAME,
    metadata,
    sa.Column("graph_run_id", sa.ForeignKey(graph_runs_table.c.id, ondelete="CASCADE"), primary_key=True),
    sa.Column("time", sa.DateTime(timezone=False), primary_key=True),
    sa.Column("factor_1_id", sa.ForeignKey(risk_factors_table.c.id, ondelete="CASCADE"), primary_key=True),
    sa.Column("factor_2_id", sa.ForeignKey(risk_factors_table.c.id, ondelete="CASCADE"), primary_key=True),
    sa.Column("value", sa.Float(), nullable=True),
    sa.CheckConstraint("factor_1_id <= factor_2_id", name="upper_triangle"),
    # one pair's history (a correlation over time reads three: both variances
    # and the covariance), which the PK would scan every pair of the run for
    sa.Index(None, "graph_run_id", "factor_1_id", "factor_2_id", "time",
             postgresql_include=["value"]),
    schema=RISK_SCHEMA_NAME,
)

# each stock's exposure to each factor
risk_loadings_table = sa.Table(
    LOADINGS_TABLE_NAME,
    metadata,
    sa.Column("graph_run_id", sa.ForeignKey(graph_runs_table.c.id, ondelete="CASCADE"), primary_key=True),
    sa.Column("time", sa.DateTime(timezone=False), primary_key=True),
    sa.Column("stock_id", sa.Integer(), primary_key=True),
    sa.Column("factor_id", sa.ForeignKey(risk_factors_table.c.id, ondelete="CASCADE"), primary_key=True),
    sa.Column("value", sa.Float(), nullable=True),
    # one stock's history, which the PK (led by time) would scan the run for;
    # covering, so it reads in time order without visiting the table
    sa.Index(None, "graph_run_id", "stock_id", "factor_id", "time",
             postgresql_include=["value"]),
    schema=RISK_SCHEMA_NAME,
)

# daily stock returns not explained by the factors
risk_specific_returns_table = sa.Table(
    SPECIFIC_RETURNS_TABLE_NAME,
    metadata,
    sa.Column("graph_run_id", sa.ForeignKey(graph_runs_table.c.id, ondelete="CASCADE"), primary_key=True),
    sa.Column("time", sa.DateTime(timezone=False), primary_key=True),
    sa.Column("stock_id", sa.Integer(), primary_key=True),
    sa.Column("value", sa.Float(), nullable=True),
    sa.Index(None, "graph_run_id", "stock_id", "time", postgresql_include=["value"]),
    schema=RISK_SCHEMA_NAME,
)

# daily variance of each stock's specific returns
risk_specific_var_table = sa.Table(
    SPECIFIC_VAR_TABLE_NAME,
    metadata,
    sa.Column("graph_run_id", sa.ForeignKey(graph_runs_table.c.id, ondelete="CASCADE"), primary_key=True),
    sa.Column("time", sa.DateTime(timezone=False), primary_key=True),
    sa.Column("stock_id", sa.Integer(), primary_key=True),
    sa.Column("value", sa.Float(), nullable=True),
    sa.Index(None, "graph_run_id", "stock_id", "time", postgresql_include=["value"]),
    schema=RISK_SCHEMA_NAME,
)
