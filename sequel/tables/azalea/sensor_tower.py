import sqlalchemy as sa

from sequel.metadata import metadata
from sequel.schemas import AZALEA_SCHEMA_NAME

AZALEA_SENSOR_TOWER_DOWNLOADS_TABLE_NAME = "sensor_tower_downloads"

azalea_sensor_tower_downloads_table = sa.Table(
    AZALEA_SENSOR_TOWER_DOWNLOADS_TABLE_NAME,
    metadata,
    sa.Column("time", sa.DateTime(timezone=False), primary_key=True),
    sa.Column("geo", sa.String(), primary_key=True),
    sa.Column("store_app_id", sa.String(), primary_key=True),
    sa.Column("downloads", sa.BigInteger(), nullable=True),
    sa.Index(None, "store_app_id"),
    schema=AZALEA_SCHEMA_NAME,
)
