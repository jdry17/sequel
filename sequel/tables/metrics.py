import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

from sequel.metadata import metadata

METRICS_TABLE_NAME = "metrics"
SERIES_TABLE_NAME = "series"
SERIES_VALUES_TABLE_NAME = "series_values"
SERIES_INVALID_PERIODS_TABLE_NAME = "series_invalid_periods"

# The metrics layer, above the datasets layer: a dataset is keyed by where data came
# from, a metric by what the data is about. Prometheus' convention, so a series is
# identified by a metric plus a label set and labels carry every dimension beyond
# time.

metrics_table = sa.Table(
    METRICS_TABLE_NAME,
    metadata,
    sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
    sa.Column("name", sa.String(), unique=True, nullable=False),
    sa.Column("description", sa.String(), nullable=True)
)


# One row per (metric, label set). Labels are jsonb rather than a child table since a
# plain unique constraint over jsonb is set equality -- keys are stored canonically
# sorted -- and is the only identity check postgres enforces atomically.
series_table = sa.Table(
    SERIES_TABLE_NAME,
    metadata,
    sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
    sa.Column("metric_id", sa.ForeignKey("metrics.id", ondelete="CASCADE"),
              nullable=False),
    sa.Column("labels", JSONB(), nullable=False,
              server_default=sa.text("'{}'::jsonb")),
    # the leading column serves plain metric_id lookups too, so there is no need for
    # a separate metric_id index alongside this one
    sa.UniqueConstraint("metric_id", "labels"),
    # jsonb_ops rather than jsonb_path_ops, which would drop key existence
    # (labels ? 'country') to save an index size that doesn't matter here. A label
    # queried constantly is better served by a btree on (labels->>'name')
    sa.Index(None, "labels", postgresql_using="gin"),
)


# The samples, and the only large table here -- every dimension lives on the series
# row, stored once per series rather than once per sample. The primary key leads with
# series_id, not time, since reads resolve their series first and then fetch a range
# for each.
series_values_table = sa.Table(
    SERIES_VALUES_TABLE_NAME,
    metadata,
    sa.Column("series_id", sa.ForeignKey("series.id", ondelete="CASCADE"),
              primary_key=True),
    sa.Column("time", sa.DateTime(timezone=False), primary_key=True),
    sa.Column("value", sa.Float(), nullable=True),
    # Covering index for the only read this table has: series_id = ANY(...) with an
    # optional time range, selecting all three columns. The primary key already
    # orders on (series_id, time), but value is not in it, so every row costs a heap
    # fetch -- and the heap is ordered by neither, since loaders write a span at a
    # time (every series for one period) while reads want a series at a time (every
    # period for one series). series_id's statistical correlation is 0.63, so one
    # stock's youtube history came back as 166k rows spread over 89k blocks: 100s,
    # of which 99 were random I/O. Including value makes the scan index-only and the
    # heap order stop mattering -- the same query reading only the indexed columns
    # already ran in 1.7s off 1.6k blocks.
    #
    # Index-only needs the visibility map current, so a bulk load should vacuum
    # afterwards or the scan quietly falls back to fetching the heap again.
    sa.Index(None, "series_id", "time", postgresql_include=["value"]),
)


# Periods where a metric is known to be wrong, hand-maintained like mappings and
# applied when series_values is read, so a period added today takes effect at once
# and the raw value stays recoverable. A row is a matcher that widens as it is left
# blank: null labels is every series of the metric, and a null bound is unbounded at
# that end. The period is half-open, [start_time, end_time), as dataset spans and
# pg_upsert's window are.
# TODO: perhaps worth generalizing this? just series_periods with period_type?
series_invalid_periods_table = sa.Table(
    SERIES_INVALID_PERIODS_TABLE_NAME,
    metadata,
    sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
    sa.Column("metric_id", sa.ForeignKey("metrics.id", ondelete="CASCADE"),
              nullable=False),
    # null matches every series of the metric; otherwise matched by containment, so
    # a partial label set widens to every series carrying it
    sa.Column("labels", JSONB(), nullable=True),
    sa.Column("start_time", sa.DateTime(timezone=False), nullable=True),
    sa.Column("end_time", sa.DateTime(timezone=False), nullable=True),
    sa.Column("reason", sa.String(), nullable=False),
)
