import sqlalchemy as sa

from sequel.metadata import metadata

POSTS_TABLE_NAME = "posts"
POST_VERSIONS_TABLE_NAME = "post_versions"
COMMENTS_TABLE_NAME = "comments"
COMMENT_VERSIONS_TABLE_NAME = "comment_versions"

# posts/comments are the stable identity + owner + original created_at that
# URLs and foreign keys point to. created_at is set once, atomically, in the
# same transaction as the first version row below, so it can never drift -
# it's immutable metadata about the entity (like user_id), not a cache that
# needs to be kept in sync with anything. Keeping it here also means every
# read of "when was this created" (the post list, a post's detail page,
# every comment in a thread) needs only the one join to the latest version,
# not a second one for the earliest.
#
# The actual title/content, and every edit's created_at, live in the
# *_versions tables, one row per edit - the latest version (highest id) is
# the current content and most recent edited_at. No version *number* is
# stored: it would need a read (the current max) before every write to
# compute the next one, which is exactly the kind of race a plain append
# avoids, and the id column already gives a strict, gap-free ordering per
# post/comment. Whether something has been edited at all is just
# `identity.created_at != latest_version.created_at`.

posts_table = sa.Table(
    POSTS_TABLE_NAME,
    metadata,
    sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
    sa.Column("user_id", sa.ForeignKey("users.id"), nullable=False),
    sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
    # soft delete (Reddit-style): the row - and its comments - stay so a
    # reply is never orphaned; deleting just sets this and the API masks the
    # title/content/author as "[deleted]" instead of removing anything.
    sa.Column("deleted_at", sa.DateTime(), nullable=True),
    sa.Index(None, "user_id"),
)

post_versions_table = sa.Table(
    POST_VERSIONS_TABLE_NAME,
    metadata,
    sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
    sa.Column("post_id", sa.ForeignKey("posts.id", ondelete="CASCADE"), nullable=False),
    sa.Column("title", sa.String(), nullable=False),
    sa.Column("content", sa.Text(), nullable=False),
    sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
    sa.Index(None, "post_id"),
)

comments_table = sa.Table(
    COMMENTS_TABLE_NAME,
    metadata,
    sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
    sa.Column("post_id", sa.ForeignKey("posts.id", ondelete="CASCADE"), nullable=False),
    sa.Column("parent_id", sa.ForeignKey("comments.id", ondelete="CASCADE"), nullable=True),
    sa.Column("user_id", sa.ForeignKey("users.id"), nullable=False),
    sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
    # soft delete (Reddit-style): the row - and any replies to it - stay so
    # the thread doesn't lose replies underneath it; the API masks content/
    # author as "[deleted]" instead of removing the row.
    sa.Column("deleted_at", sa.DateTime(), nullable=True),
    sa.Index(None, "post_id"),
    sa.Index(None, "parent_id"),
)

comment_versions_table = sa.Table(
    COMMENT_VERSIONS_TABLE_NAME,
    metadata,
    sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
    sa.Column("comment_id", sa.ForeignKey("comments.id", ondelete="CASCADE"), nullable=False),
    sa.Column("content", sa.Text(), nullable=False),
    sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.func.now()),
    sa.Index(None, "comment_id"),
)
