import sqlalchemy as sa

from sequel.metadata import metadata

USERS_TABLE_NAME = "users"
USER_UNIVERSES_TABLE_NAME = "user_universes"
USER_STARRED_TOPICS_TABLE_NAME = "user_starred_topics"
USER_STARRED_STOCKS_V2_TABLE_NAME = "user_starred_stocks_v2"
USER_SESSIONS_TABLE_NAME = "user_sessions"
API_TOKENS_TABLE_NAME = "api_tokens"

users_table = sa.Table(
    USERS_TABLE_NAME,
    metadata,
    sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
    sa.Column("username", sa.String(), unique=True, nullable=True),
    sa.Column("password", sa.String(), nullable=True),
    sa.Column("email", sa.String(), unique=True, nullable=False),
    sa.Column("google_id", sa.String(), unique=True, nullable=True),
    sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
    sa.Column("is_admin", sa.Boolean(), nullable=False, server_default=sa.false()),
)

user_universes_table = sa.Table(
    USER_UNIVERSES_TABLE_NAME,
    metadata,
    sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
    sa.Column("user_id", sa.ForeignKey("users.id"), nullable=False),
    sa.Column("universe_id", sa.ForeignKey("universes.id"), nullable=False),
    sa.UniqueConstraint("user_id", "universe_id"),
)

user_starred_topics = sa.Table(
    USER_STARRED_TOPICS_TABLE_NAME,
    metadata,
    sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
    sa.Column("user_id", sa.ForeignKey("users.id"), nullable=False),
    sa.Column("topic_id", sa.ForeignKey("topics.id", ondelete="CASCADE"), nullable=False),
    sa.UniqueConstraint("user_id", "topic_id"),
)

user_starred_stocks_v2 = sa.Table(
    USER_STARRED_STOCKS_V2_TABLE_NAME,
    metadata,
    sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
    sa.Column("user_id", sa.ForeignKey("users.id"), nullable=False),
    sa.Column("stock_id", sa.ForeignKey("stocks_v2.id", ondelete="CASCADE"),
              nullable=False),
    sa.UniqueConstraint("user_id", "stock_id"),
)

# Session table for express-session with connect-pg-simple
user_sessions_table = sa.Table(
    USER_SESSIONS_TABLE_NAME,
    metadata,
    sa.Column("sid", sa.String(), primary_key=True),
    sa.Column("sess", sa.JSON(), nullable=False),
    sa.Column("expire", sa.DateTime(timezone=False), nullable=False, index=True),
)

# Bearer tokens for programmatic API access, in addition to session login.
# Only a hash of the token is stored; the plaintext is shown to the user once,
# at creation time.
api_tokens_table = sa.Table(
    API_TOKENS_TABLE_NAME,
    metadata,
    sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
    sa.Column("user_id", sa.ForeignKey("users.id"), nullable=False),
    sa.Column("name", sa.String(), nullable=False),
    sa.Column("hash", sa.String(), unique=True, nullable=False),
    sa.Column("last_used_at", sa.DateTime(), nullable=True),
    sa.Column("expires_at", sa.DateTime(), nullable=True),
    sa.Column("revoked_at", sa.DateTime(), nullable=True),
    sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
)
