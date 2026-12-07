import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

from sequel.metadata import metadata

GRAPHS_TABLE_NAME = "graphs"
GRAPH_RUNS_TABLE_NAME = "graph_runs"

graphs_table = sa.Table(
    GRAPHS_TABLE_NAME,
    metadata,
    sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
    sa.Column("name", sa.String(), unique=True)
)

graph_runs_table = sa.Table(
    GRAPH_RUNS_TABLE_NAME,
    metadata,
    sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
    sa.Column("graph_id", sa.ForeignKey(graphs_table.c.id, ondelete="CASCADE")),
    sa.Column("snap", sa.String(), nullable=False),
    sa.Column("metadata", JSONB, nullable=True),
    sa.UniqueConstraint("graph_id", "snap"),
    # Supports latest-run lookup: DISTINCT ON (graph_id) ORDER BY snap DESC
    sa.Index(None, "graph_id", "snap"),
)
