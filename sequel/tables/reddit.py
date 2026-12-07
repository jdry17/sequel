import sqlalchemy as sa

from sequel.metadata import metadata

SUBREDDIT_META_TABLE_NAME = "subreddit_meta"

# One row per subreddit, from a point-in-time dump of reddit's own subreddit
# metadata. brand/subreddits reads this to judge whether a candidate subreddit
# (found via reddit_mention_counts) is actually relevant to a brand, rather than
# just a coincidental name match.
subreddit_meta_table = sa.Table(
    SUBREDDIT_META_TABLE_NAME,
    metadata,
    # no leading r/, lower cased to stay joinable with reddit_mention_counts.subreddit,
    # which has the same convention for the same reason (the lake's own casing is
    # unreliable) -- e.g. "nba"
    sa.Column("subreddit", sa.String(), primary_key=True),
    # reddit's own short, plain-text summary, shown in search results -- e.g. "The
    # original subreddit, now archived."
    sa.Column("public_description", sa.Text(), nullable=True),
    # the longer sidebar description; often markdown, with links and formatting
    sa.Column("description", sa.Text(), nullable=True),
    # short human-written tagline, distinct from subreddit/display_name
    sa.Column("title", sa.String(), nullable=True),
    # reddit's own ad-targeting category for the subreddit, e.g. "Fashion",
    # "Sports" -- a coarse topic/industry classification straight from reddit
    sa.Column("advertiser_category", sa.String(), nullable=True),
)
