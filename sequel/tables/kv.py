import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

from sequel.metadata import metadata

KV_STORE_TABLE_NAME = "kv_store"

kv_store_table = sa.Table(
    KV_STORE_TABLE_NAME,
    metadata,
    sa.Column("key", sa.String(), primary_key=True),
    sa.Column("value", JSONB(), nullable=False),
    sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
)
