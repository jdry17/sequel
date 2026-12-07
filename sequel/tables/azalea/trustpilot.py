import sqlalchemy as sa

from sequel.metadata import metadata
from sequel.schemas import AZALEA_SCHEMA_NAME

AZALEA_TRUSTPILOT_REVIEWS_TABLE_NAME = "trustpilot_reviews"
AZALEA_TRUSTPILOT_PARTITION_TREES_TABLE_NAME = "trustpilot_partition_trees"
AZALEA_TRUSTPILOT_PARTITION_TREE_NODES_TABLE_NAME = "trustpilot_partition_tree_nodes"
AZALEA_TRUSTPILOT_FETCHES_TABLE_NAME = "trustpilot_fetches"
AZALEA_TRUSTPILOT_FETCH_REVIEWS_TABLE_NAME = "trustpilot_fetch_reviews"

# One row per review, as the data behind Trustpilot's reviews pages gives it.
#
# not a hypertable today. If it becomes one later, this needs no change: the PK
# already includes the partitioning (time) column
azalea_trustpilot_reviews_table = sa.Table(
    AZALEA_TRUSTPILOT_REVIEWS_TABLE_NAME,
    metadata,
    # UTC; Trustpilot gives times with a timezone, which is dropped
    sa.Column("published_date_time", sa.DateTime(timezone=False), primary_key=True),
    # the domain the loader was keyed by, e.g. tesco.com, rather than Trustpilot's
    # name for it, e.g. www.tesco.com, so rows join back to the domain's mappings
    sa.Column("business_unit", sa.String(), primary_key=True),
    # unique on its own; the two columns above are in the key so it can become a
    # hypertable, and so a write can replace a business unit's reviews over a period
    sa.Column("review_id", sa.String(), primary_key=True),
    sa.Column("title", sa.Text(), nullable=True),
    sa.Column("text", sa.Text(), nullable=True),
    # 1-5
    sa.Column("rating", sa.Integer(), nullable=True),
    # ISO 639-1, e.g. en
    sa.Column("language", sa.String(), nullable=True),
    # Organic, or how the reviewer was invited
    sa.Column("source", sa.String(), nullable=True),
    # the date of the experience reviewed, which the reviewer gives
    sa.Column("experienced_date", sa.DateTime(timezone=False), nullable=True),
    sa.Column("updated_date_time", sa.DateTime(timezone=False), nullable=True),
    # labels.verification.createdDateTime, which has so far always equalled
    # published_date_time; kept in case they ever differ
    sa.Column("created_date_time", sa.DateTime(timezone=False), nullable=True),
    sa.Column("is_verified", sa.Boolean(), nullable=True),
    # e.g. not-verified, verified
    sa.Column("verification_level", sa.String(), nullable=True),
    sa.Column("verification_source", sa.String(), nullable=True),
    sa.Column("consumer_id", sa.String(), nullable=True),
    sa.Column("consumer_name", sa.String(), nullable=True),
    sa.Column("consumer_country_code", sa.String(), nullable=True),
    # whether the reviewer has verified their identity with Trustpilot, e.g. with
    # a photo ID -- unlike is_verified, which is about the review
    sa.Column("consumer_is_verified", sa.Boolean(), nullable=True),
    # reviews and likes as of the load, so these drift from what the site shows later
    sa.Column("consumer_number_of_reviews", sa.Integer(), nullable=True),
    sa.Column("likes", sa.Integer(), nullable=True),
    sa.Column("reply_message", sa.Text(), nullable=True),
    sa.Column("reply_published_date_time", sa.DateTime(timezone=False), nullable=True),
    # leading column serves plain business unit lookups too
    sa.Index(None, "business_unit", "published_date_time"),
    schema=AZALEA_SCHEMA_NAME,
)

# Tables recording how trustpilot_reviews' reviews were got, so what's been got can be
# stated exactly. A business unit's reviews are split into partitions -- subsets, defined
# by the filters Trustpilot's reviews pages take, that its listing can page through:
# logged out, up to 200 reviews. A partition tree is the tree of these splits, each node's
# children splitting it exactly, so its leaves together hold each review once. Each
# leaf's reviews are then fetched, the first 200 logged out and the rest, if any,
# logged in. See pytrade.net.trustpilot.partitions for the assumptions this rests on.
#
# All append-only: each run adds rows, never changing any.

# One row per partition tree, built for a business unit by trustpilot/reviews
azalea_trustpilot_partition_trees_table = sa.Table(
    AZALEA_TRUSTPILOT_PARTITION_TREES_TABLE_NAME,
    metadata,
    sa.Column("tree_id", sa.BigInteger(), primary_key=True, autoincrement=True),
    # when building it started, UTC. Informational: what's been got is stated by
    # trustpilot_fetches' times
    sa.Column("time", sa.DateTime(timezone=False), nullable=False),
    # as in trustpilot_reviews
    sa.Column("business_unit", sa.String(), nullable=False),
    # the reviews the tree splits, by when they were posted: all, last30days,
    # last3months, last6months or last12months
    sa.Column("date_posted", sa.String(), nullable=False),
    sa.Index(None, "business_unit", "time"),
    schema=AZALEA_SCHEMA_NAME,
)

# One row per node of a partition tree; its leaves are the partitions
azalea_trustpilot_partition_tree_nodes_table = sa.Table(
    AZALEA_TRUSTPILOT_PARTITION_TREE_NODES_TABLE_NAME,
    metadata,
    sa.Column("node_id", sa.BigInteger(), primary_key=True, autoincrement=True),
    sa.Column("tree_id", sa.ForeignKey(azalea_trustpilot_partition_trees_table.c.tree_id),
              nullable=False),
    # the node it splits; NULL for the root, all the tree's reviews
    sa.Column("parent_id", sa.BigInteger(),
              sa.ForeignKey(f"{AZALEA_SCHEMA_NAME}.{AZALEA_TRUSTPILOT_PARTITION_TREE_NODES_TABLE_NAME}"
                            ".node_id"), nullable=True),
    # the filters, as sent to Trustpilot, with the tree's date_posted. Star ratings,
    # e.g. {5}, {} for no filter
    sa.Column("stars", sa.ARRAY(sa.SmallInteger()), nullable=False),
    # e.g. {en}, {all} for no filter
    sa.Column("languages", sa.ARRAY(sa.String()), nullable=False),
    # Trustpilot limits searches to 100 characters; '' for no search
    sa.Column("search", sa.String(100), nullable=False),
    sa.Index(None, "tree_id"),
    schema=AZALEA_SCHEMA_NAME,
)

# One row per fetch of a partition's reviews: its listing from first_page to last_page,
# every page giving the same total and as many distinct reviews as they should hold. So
# its reviews are exactly those on the listing's pages as of time.
#
# trustpilot/reviews fetches each partition from page 1, up to page 10;
# trustpilot/reviews_auth fetches those it couldn't reach to the end, from a page
# including a review it got. A partition's reviews have all been got once a fetch
# reached its listing's end, last_page * 20 >= count
azalea_trustpilot_fetches_table = sa.Table(
    AZALEA_TRUSTPILOT_FETCHES_TABLE_NAME,
    metadata,
    sa.Column("fetch_id", sa.BigInteger(), primary_key=True, autoincrement=True),
    sa.Column("node_id", sa.ForeignKey(azalea_trustpilot_partition_tree_nodes_table.c.node_id),
              nullable=False),
    # when first_page was got, UTC
    sa.Column("time", sa.DateTime(timezone=False), nullable=False),
    # the listing's total at time
    sa.Column("count", sa.Integer(), nullable=False),
    sa.Column("first_page", sa.Integer(), nullable=False),
    sa.Column("last_page", sa.Integer(), nullable=False),
    sa.Index(None, "node_id"),
    schema=AZALEA_SCHEMA_NAME,
)

# The reviews each fetch got, all of them. Only those published in a run's window are
# written to trustpilot_reviews -- and by trustpilot/reviews_auth, only those published
# by the time of the partition's fetch by trustpilot/reviews, newer ones being left to
# its later runs
azalea_trustpilot_fetch_reviews_table = sa.Table(
    AZALEA_TRUSTPILOT_FETCH_REVIEWS_TABLE_NAME,
    metadata,
    sa.Column("fetch_id", sa.ForeignKey(azalea_trustpilot_fetches_table.c.fetch_id),
              primary_key=True),
    sa.Column("review_id", sa.String(), primary_key=True),
    schema=AZALEA_SCHEMA_NAME,
)
