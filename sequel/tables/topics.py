import enum

import sqlalchemy as sa

from sequel.metadata import metadata

TOPICS_TABLE_NAME = "topics"
TOPIC_MAPPINGS_TABLE_NAME = "topic_mappings"
PROTECTED_TOPIC_MAPPINGS_TABLE_NAME = "protected_topic_mappings"
APP_STORES_TABLE_NAME = "app_stores"

# Topics are things which people discuss, and have opinions about, either online or
# in person.


class TopicType(enum.Enum):
    BRAND = 0
    THEME = 1
    COMPANY = 2


topics_table = sa.Table(
    TOPICS_TABLE_NAME,
    metadata,
    sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
    sa.Column("name", sa.String(), nullable=False),
    sa.Column("type", sa.Enum(TopicType), nullable=False),
    # we allow topics of to have same name - all matching is done on domain
)

app_stores_table = sa.Table(
    APP_STORES_TABLE_NAME,
    metadata,
    sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
    sa.Column("name", sa.String(), unique=True, nullable=False),
)
