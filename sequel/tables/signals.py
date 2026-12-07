import enum

import sqlalchemy as sa
from sequel.metadata import metadata

SIGNALS_TABLE_NAME = "signals"
SIGNAL_VALUES_TABLE_NAME = "signal_values"


class SignalType(enum.Enum):
    TOPIC = 0
    STOCK = 1


signals_table = sa.Table(
    SIGNALS_TABLE_NAME,
    metadata,
    sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
    sa.Column("name", sa.String(), nullable=False),
    sa.Column("description", sa.String(), nullable=True),
    sa.Column("type", sa.Enum(SignalType), nullable=False),
    # shown to admin users only, e.g. while a new signal is being evaluated
    sa.Column("hidden", sa.Boolean(), nullable=False, server_default=sa.false()),
    # two signals of different type can have same name
    sa.UniqueConstraint("name", "type"),
)

signal_values_table = sa.Table(
    SIGNAL_VALUES_TABLE_NAME,
    metadata,
    sa.Column("time", sa.DateTime(timezone=False), primary_key=True),
    sa.Column("signal_id", sa.ForeignKey("signals.id", ondelete="CASCADE"), primary_key=True),
    sa.Column("stock_id", sa.Integer(), primary_key=True),
    sa.Column("graph_run_id", sa.ForeignKey("graph_runs.id", ondelete="CASCADE"), primary_key=True),
    sa.Column("value", sa.Float(), nullable=True),
    sa.Index(None, "stock_id"),
    sa.Index(None, "signal_id"),
    sa.Index(None, "graph_run_id"),
    sa.Index(None, "stock_id", "graph_run_id"),
    sa.Index(None, "signal_id", "graph_run_id"),
    # Covering index for the dynamic sort/filter query: filters on
    # (graph_run_id, time) and reads stock_id/signal_id/value index-only.
    sa.Index(
        None,
        "graph_run_id", "time",
        postgresql_include=["stock_id", "signal_id", "value"],
    ),
)
