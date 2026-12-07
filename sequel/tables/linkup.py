import sqlalchemy as sa

from sequel.metadata import metadata
from sequel.schemas import LINKUP_SCHEMA_NAME

LINKUP_AUXILIARY_TABLE_NAME = "auxiliary"

auxiliary_table = sa.Table(
    LINKUP_AUXILIARY_TABLE_NAME,
    metadata,
    sa.Column("code", sa.String(), primary_key=True),
    sa.Column("group", sa.String(), nullable=False),
    sa.Column("title", sa.String(), nullable=False),
    sa.Column("definition", sa.String(), nullable=True),
    schema=LINKUP_SCHEMA_NAME
)
