import sqlalchemy as sa

from sequel.metadata import metadata

MAPPINGS_TABLE_NAME = "mappings"
PROTECTED_MAPPINGS_TABLE_NAME = "protected_mappings"

# The identifiers an edge can leave, which every reader has to name to say which
# side of a mapping it wants. Constants rather than literals because they are the
# one part of the vocabulary spelled out in every consumer.
STOCK_ID_TYPE = "ORTHOGONAL_RESEARCH_STOCK_ID"
TOPIC_ID_TYPE = "ORTHOGONAL_RESEARCH_TOPIC_ID"

# What a thing is called, for the identifiers that have no table of their own: an
# app id, a Linkup company id and the rest are opaque, and the name is what makes
# one legible in a list or findable in a search.
#
# A stock and a topic are not named this way. They have tables, and the name there
# is the entity's own -- saying it twice would leave two answers to the same
# question, which is the confusion topic names are already prone to.
HUMAN_READABLE_NAME_TYPE = "HUMAN_READABLE_NAME"

# The edges that exist, as the type an edge starts at and the types it may end at.
# Both tables below take their check constraints from this, so a kind of edge is
# added in one place and cannot end up legal in mappings while unprotectable in
# protected_mappings.
#
# Most edges leave a stock or a topic, which is what the loaders write. The rest
# leave an identifier those two point at, and say what it is called: the table is
# facts about identifiers rather than only what a stock or topic is known by, which
# ALIAS and KEYWORD already made true. Naming them here rather than in a table
# apiece is what lets one query read a mapping and its label together.
MAPPING_TYPES = {
    STOCK_ID_TYPE: (
        "BLOOMBERG_COMPOSITE_FIGI", "BLOOMBERG_FIGI", "BLOOMBERG_TICKER",
        "GLASSDOOR_EMPLOYER_ID", "GLOBALDATA_CDMS_ID",
        # the path of the company's page, e.g. /cmp/Vera-Bradley, which its reviews
        # are under; Indeed gives no other identifier in its search
        "INDEED_COMPANY_URL", "ISIN", "LINKUP_COMPANY_ID", TOPIC_ID_TYPE),
    TOPIC_ID_TYPE: (
        "APP_STORE_APP_ID", "DOMAIN", "FACEBOOK_USERNAME",
        "INSTAGRAM_USERNAME", "ISO_COUNTRY_CODE",
        "KEYWORD", "PINTEREST_TERM", "PLAY_STORE_APP_ID", "PRIMARY_SUBREDDIT",
        "REDDIT_TERM",
        # an account is stored by id alone, as a channel is below: a handle is only
        # as stable as the name, and two accounts can trade one
        "SUBREDDIT", "TIKTOK_USER_ID", "TWITTER_HANDLE",
        # a channel is stored by id alone. It is linked by handle, by legacy
        # username or by id, and only the id identifies it -- the other two are
        # separate namespaces, since the channel at /user/nextshopping need not be
        # the one at @nextshopping -- so the loader resolves them through the API
        # rather than storing a name that has to be interpreted to be used
        "WIKIPEDIA_PAGE", "YOUTUBE_CHANNEL_ID"),
    "APP_STORE_APP_ID": (HUMAN_READABLE_NAME_TYPE,),
    "GLASSDOOR_EMPLOYER_ID": (HUMAN_READABLE_NAME_TYPE,),
    "INDEED_COMPANY_URL": (HUMAN_READABLE_NAME_TYPE,),
    "LINKUP_COMPANY_ID": (HUMAN_READABLE_NAME_TYPE,),
    "PLAY_STORE_APP_ID": (HUMAN_READABLE_NAME_TYPE,),
    "TIKTOK_USER_ID": (HUMAN_READABLE_NAME_TYPE,),
    "YOUTUBE_CHANNEL_ID": (HUMAN_READABLE_NAME_TYPE,),
}

# alembic renders these into the migration as they stand, so the constant is the
# source of truth for what the schema should be and the migrations remain the source
# of truth for what it is
_PAIRS = " OR ".join(
    "(from_type = '{}' AND to_type IN ({}))".format(
        from_type, ", ".join(f"'{x}'" for x in to_types))
    for from_type, to_types in MAPPING_TYPES.items())
_FROM_TYPES = ", ".join(f"'{x}'" for x in MAPPING_TYPES)

# Everything one identifier is known by another as, in one table, replacing
# stock_mappings_v2 and topic_mappings. A row is an edge between two identifiers,
# each named by the type it is drawn from rather than by the table it lives in:
#
#     ORTHOGONAL_RESEARCH_STOCK_ID  193155  ->  ORTHOGONAL_RESEARCH_TOPIC_ID  40
#     ORTHOGONAL_RESEARCH_TOPIC_ID  40      ->  DOMAIN  bathandbodyworks.com
#     ORTHOGONAL_RESEARCH_STOCK_ID  193155  ->  ISIN    US0708301041
#
# An edge is directed, which is what the column names say: it leaves the from side
# and arrives at the to side, so a stock has a topic and a topic has a domain, never
# the reverse. The check constraint below is what enforces that, so only one of the
# two directions is storable. A reader after every edge touching one identifier
# still has to look at both sides, which is what the index on the to columns is for.
#
# Neither side is a foreign key, since an edge can name a stock, a topic or an
# external identifier that has no table at all. That is the cost of the merge:
# deleting a topic no longer cascades to the rows naming it, where topic_mappings
# used to, and orphans have to be found by a periodic sweep instead. stock_mappings_v2
# already worked this way -- its value was a varchar rather than a reference -- so
# half of the integrity in question was never there.
#
# The period is the period the edge held, and most edges have none: a stock has
# owned a brand between two dates, but a topic simply has a domain. Null reads as
# unbounded at that end.
mappings_table = sa.Table(
    MAPPINGS_TABLE_NAME,
    metadata,
    sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
    sa.Column("from_type", sa.String(), nullable=False),
    sa.Column("from_value", sa.String(), nullable=False),
    sa.Column("to_type", sa.String(), nullable=False),
    sa.Column("to_value", sa.String(), nullable=False),
    sa.Column("start_time", sa.DateTime()),
    sa.Column("end_time", sa.DateTime()),
    # most mappings are undated, and null defaults to comparing unequal to itself,
    # so without this the constraint would let the same undated mapping be written
    # again on every load and only catch a duplicate that had both dates set
    # named rather than left to the convention, which derives a name from the
    # columns and overruns the 63 character limit once they are spelled out --
    # leaving a hash on the end of it
    sa.UniqueConstraint("from_type", "from_value", "to_type", "to_value",
                        "start_time", "end_time", name="uq_mappings_identity",
                        postgresql_nulls_not_distinct=True),
    # the pairs that exist, which is what makes an edge directed: there is no
    # ('DOMAIN', 'ORTHOGONAL_RESEARCH_TOPIC_ID') to write a mapping backwards into.
    # Listing them here rather than in a table of their own keeps the vocabulary
    # where the columns are, at the price of a migration per new kind of edge --
    # which at this size revalidates in well under a second, and is a deliberate
    # enough act to be worth one
    sa.CheckConstraint(_PAIRS, name="types"),
    # the unique constraint's leading columns already serve a lookup from the from
    # side, so only the reverse needs an index of its own
    sa.Index(None, "to_type", "to_value"),
)


# Mappings that are maintained by hand. Nothing but an admin may create, change or
# delete a mapping whose identity is listed here, enforced by row level security on
# mappings. Listing an identity covers both keeping a correction and keeping a
# mapping absent -- whether a row exists in mappings is what separates the two.
# Keyed on the identity rather than on a row, since one identity can hold several
# periods and they stand or fall together.
#
# Protection widens as the columns are left out, so a run of hand-maintained
# mappings is listed once rather than a row per mapping:
#
#     STOCK 193155                    every mapping the stock has
#     STOCK 193155, TOPIC             every topic the stock maps to
#     STOCK 193155, TOPIC 40          that one mapping
#
# Both columns of the to side are nullable to express that, and a to_value without
# a to_type is meaningless -- a value belongs to a type -- so the two are filled in
# that order.
#
# The unique constraint treats null as a value like any other, so each of those
# three rows can only be written once. It also means the three do not conflict with
# one another: a stock can be protected wholesale and still name a single mapping,
# which is redundant rather than an error.
#
# The edge a protection names has to be one that could exist, or it silently
# protects nothing: a pair written backwards, or a mistyped type, would never match
# a row and the mapping it was meant to hold would be rewritten by the next run. The
# pair is only checked once to_type names one, since leaving it out is what widens
# the protection rather than a row half filled in.
protected_mappings_table = sa.Table(
    PROTECTED_MAPPINGS_TABLE_NAME,
    metadata,
    sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
    sa.Column("from_type", sa.String(), nullable=False),
    sa.Column("from_value", sa.String(), nullable=False),
    sa.Column("to_type", sa.String(), nullable=True),
    sa.Column("to_value", sa.String(), nullable=True),
    sa.UniqueConstraint("from_type", "from_value", "to_type", "to_value",
                        postgresql_nulls_not_distinct=True),
    sa.CheckConstraint(f"from_type IN ({_FROM_TYPES})"
                       f" AND (to_type IS NULL OR {_PAIRS})", name="types"),
    # the constraint above never reads to_value, so on its own it admits a value with
    # no type to belong to -- a row that looks like it names one mapping and in fact
    # protects every mapping the identifier has
    sa.CheckConstraint("to_type IS NOT NULL OR to_value IS NULL",
                       name="to_value_needs_to_type"),
)
