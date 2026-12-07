import sqlalchemy as sa

from sequel.metadata import metadata
from sequel.schemas import AZALEA_SCHEMA_NAME

# One row per (comment or submission, keyword it mentions), as loaded by
# datasets/loaders/reddit/mentions.  Submissions and comments share this table, the
# loader mapping the two lake schemas onto the columns below.  A row that mentions
# two keywords appears twice, once per keyword, since (subreddit, keyword) is the
# loader's key and spans are tracked per key.
#
# Each column's comment ends with an example, submission | comment, taken from one
# r/AbercrombieandFitch thread in Jan 2025.  Older dumps carry fewer fields than that
# example suggests: permalink, ups and downs are only reliably populated from ~2015.

AZALEA_REDDIT_MENTIONS_TABLE_NAME = "reddit_mentions"
AZALEA_REDDIT_MENTION_COUNTS_TABLE_NAME = "reddit_mention_counts"
AZALEA_REDDIT_SENTIMENT_TABLE_NAME = "reddit_sentiment"

azalea_reddit_mentions_table = sa.Table(
    AZALEA_REDDIT_MENTIONS_TABLE_NAME,
    metadata,
    # posted at -- 2025-01-01 21:43:00 | 2025-01-02 01:31:19
    sa.Column("created_utc", sa.DateTime(timezone=False), nullable=False),
    # no leading r/ -- abercrombieandfitch | abercrombieandfitch
    sa.Column("subreddit", sa.String(), nullable=False),
    # the topic name or alias that matched -- abercrombie | abercrombie
    sa.Column("keyword", sa.String(), nullable=False),
    # submission | comment
    sa.Column("kind", sa.String(), nullable=False),
    # base36, unique within a kind -- 1hrdcmf | m4xwne6
    sa.Column("id", sa.String(), nullable=False),
    # fullname, always t3_/t1_ + id, and null on submissions before ~2015 -- prefer
    # id when you need an identifier -- t3_1hrdcmf | t1_m4xwne6
    sa.Column("name", sa.String(), nullable=True),
    # thread root, a submission's own fullname -- t3_1hrdcmf | t3_1hrdcmf
    sa.Column("link_id", sa.String(), nullable=True),
    # parent comment, or link_id when top level -- null | t3_1hrdcmf
    sa.Column("parent_id", sa.String(), nullable=True),
    # Alternative-Bake-134 | sapphiresnail
    sa.Column("author", sa.String(), nullable=True),
    # t2_12fgvznktd | t2_bvwcc6h5
    sa.Column("author_fullname", sa.String(), nullable=True),
    # "Abercrombie Kids" | null
    sa.Column("title", sa.Text(), nullable=True),
    # selftext or body; matched on together with title --
    # "I just got an interview through harver for..." | "You can use your ANF kids..."
    sa.Column("body", sa.Text(), nullable=True),
    # /r/AbercrombieandFitch/comments/1hrdcmf/abercrombie_kids/ (+ m4xwne6/ on a comment)
    sa.Column("permalink", sa.String(), nullable=True),
    # 2 | 2
    sa.Column("score", sa.Integer(), nullable=True),
    # 2 | 2
    sa.Column("ups", sa.Integer(), nullable=True),
    # 0 | 0
    sa.Column("downs", sa.Integer(), nullable=True),
    # comments on the submission, not on the mention -- 2 | null
    sa.Column("num_comments", sa.Integer(), nullable=True),
    # the anti-join in datasets/loaders/reddit/sentiment (data_fn) needs, for a
    # key, the mentions not yet in reddit_sentiment -- created_utc is a real key
    # column so a narrow (non-sentinel) window can be searched directly rather
    # than always scanning a key's whole history; kind and id are only ever
    # payload here (never a search predicate on this table, unlike on
    # reddit_sentiment below), so they're INCLUDEd rather than keyed on, letting
    # the anti-join's per-row existence check be answered without a heap fetch
    sa.Index(None, "subreddit", "keyword", "created_utc",
            postgresql_include=["kind", "id"]),
    schema=AZALEA_SCHEMA_NAME,
)

# One row per (time, subreddit, keyword, kind) that had at least one mention, as
# loaded by datasets/loaders/reddit/mention_counts. Unlike reddit_mentions, this
# is a plain aggregate -- a count, not the matching rows themselves -- computed
# across every subreddit in the lake for a keyword list drawn from every topic's
# name and aliases, not just topics already mapped to a subreddit. brand/subreddits
# reads it to pick, per topic, the subreddits its terms are most discussed in.
azalea_reddit_mention_counts_table = sa.Table(
    AZALEA_REDDIT_MENTION_COUNTS_TABLE_NAME,
    metadata,
    # the calendar month the count covers -- 2026-07-01
    sa.Column("time", sa.DateTime(timezone=False), primary_key=True),
    # no leading r/, lower cased to match the lake's own casing being unreliable
    sa.Column("subreddit", sa.String(), primary_key=True),
    # submission | comment
    sa.Column("kind", sa.String(), primary_key=True),
    # the topic name or alias counted, in its natural casing (e.g. "Nike", not
    # "nike") -- matching is case insensitive, but what's stored is only ever the
    # one casing a term was deduplicated to, same as reddit/mention_counts's own
    # _get_keywords
    sa.Column("keyword", sa.String(), primary_key=True),
    # number of submissions/comments in the subreddit that month matching keyword
    sa.Column("count", sa.Integer(), nullable=False),
    # the loader's key is a single static "mention_counts", not one per keyword, so
    # a span delete is by (time) alone rather than by key -- this index instead
    # serves the read side: brand/subreddits looks up a topic's terms across
    # subreddits for a handful of recent months. subreddit, kind and count are
    # included rather than keyed on, so the lookup is answered from the index alone
    sa.Index(None, "keyword", "time",
            postgresql_include=["subreddit", "kind", "count"]),
    schema=AZALEA_SCHEMA_NAME,
)

# One row per (subreddit, keyword, kind, id) already present in reddit_mentions --
# sentiment toward that keyword specifically, as loaded by
# datasets/loaders/reddit/sentiment. A comment or submission naming two of a
# topic's terms gets its own sentiment row per term, same as reddit_mentions
# itself, rather than one collapsed row per topic -- so a topic's terms keep
# their own signal (e.g. "Abercrombie Kids" mentions can carry different
# sentiment to plain "Abercrombie" ones), and adding a new alias to a topic only
# ever needs sentiment computed for its own new mentions, not a recompute of
# every term the topic already had.
azalea_reddit_sentiment_table = sa.Table(
    AZALEA_REDDIT_SENTIMENT_TABLE_NAME,
    metadata,
    sa.Column("created_utc", sa.DateTime(timezone=False), nullable=False),
    sa.Column("subreddit", sa.String(), nullable=False),
    sa.Column("keyword", sa.String(), nullable=False),
    # submission | comment
    sa.Column("kind", sa.String(), nullable=False),
    # base36, unique within a kind -- joins back to reddit_mentions on
    # (subreddit, keyword, kind, id)
    sa.Column("id", sa.String(), nullable=False),
    # positive probability minus negative, in [-1, 1] -- not the raw 3-way
    # label/score, since a single continuous number is what downstream signal
    # computation wants. Dropping the neutral mass means a genuinely
    # neutral/irrelevant mention and an evenly polarized one can both land near
    # 0 -- accepted as a simplification, not something to read too much into for
    # values close to zero
    sa.Column("sentiment", sa.Float(), nullable=False),
    # the anti-join in datasets/loaders/reddit/sentiment (data_fn) probes this
    # table by the full (subreddit, keyword, kind, id) mention identity -- kind
    # and id are real search predicates here (the opposite of reddit_mentions
    # above), so they're keyed on rather than INCLUDEd, letting each probe seek
    # directly rather than fall back to a heap fetch. Supersedes a narrower
    # (subreddit, keyword)-only index, since this is a compatible prefix
    sa.Index(None, "subreddit", "keyword", "kind", "id"),
    schema=AZALEA_SCHEMA_NAME,
)
