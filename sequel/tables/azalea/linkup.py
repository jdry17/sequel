import sqlalchemy as sa

from sequel.metadata import metadata
from sequel.schemas import AZALEA_SCHEMA_NAME

AZALEA_LINKUP_ANALYTICS_TABLE_NAME = "linkup_analytics"
AZALEA_LINKUP_SOC_TABLE_NAME = "linkup_soc"

# not a hypertable today. If it becomes one later, this needs no change: only
# a UNIQUE/PRIMARY KEY index has to include the partitioning (time) column on
# a hypertable, and the PK below already does -- the plain index further down
# can stay ordered however queries need
azalea_linkup_analytics_table = sa.Table(
    AZALEA_LINKUP_ANALYTICS_TABLE_NAME,
    metadata,
    sa.Column("jobsdate", sa.DateTime(timezone=False), primary_key=True),
    sa.Column("bucketid", sa.String(), nullable=False, primary_key=True),
    sa.Column("blevel", sa.String(), nullable=False, primary_key=True),
    sa.Column("jobsactive", sa.Integer(), nullable=True),
    sa.Column("jobscreated", sa.Integer(), nullable=True),
    sa.Column("jobsremoved", sa.Integer(), nullable=True),
    sa.Column("duration_active", sa.Float(), nullable=True),
    sa.Column("duration_closed", sa.Float(), nullable=True),
    # bucketid isn't in this index: the loader only ever writes one fixed
    # bucketid (LinkUp's company_id-level bucket, see
    # datasets/loaders/linkup/analytics/main.py), so it never narrows
    # anything. leading column serves plain blevel lookups too, so there's no
    # need for a separate blevel-only index alongside this one
    sa.Index(None, "blevel", "jobsdate"),
    schema=AZALEA_SCHEMA_NAME,
)

# not a hypertable today. If it becomes one later, this needs no change: only
# a UNIQUE/PRIMARY KEY index has to include the partitioning (time) column on
# a hypertable, and the PK below already does -- the plain index further down
# can stay ordered however queries need
azalea_linkup_soc_table = sa.Table(
    AZALEA_LINKUP_SOC_TABLE_NAME,
    metadata,
    sa.Column("thrudate", sa.DateTime(timezone=False), primary_key=True),
    # TODO: store company ID as integer?
    sa.Column("company_id", sa.String(), primary_key=True),
    sa.Column("soc_code", sa.String(), primary_key=True),
    sa.Column("count", sa.Integer(), nullable=True),
    # leading column serves plain company_id lookups too, so there's no need
    # for a separate company_id-only index alongside this one
    sa.Index(None, "company_id", "thrudate"),
    schema=AZALEA_SCHEMA_NAME,
)
