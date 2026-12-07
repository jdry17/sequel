import sqlalchemy as sa

from sequel.metadata import metadata
from sequel.schemas import AZALEA_SCHEMA_NAME

AZALEA_GLASSDOOR_REVIEWS_TABLE_NAME = "glassdoor_reviews"

# One row per review, as Glassdoor's employer-reviews endpoint returns it.
#
# not a hypertable today. If it becomes one later, this needs no change: only
# a UNIQUE/PRIMARY KEY index has to include the partitioning (time) column on
# a hypertable, and the PK below already does -- the plain index further down
# can stay ordered however queries need
azalea_glassdoor_reviews_table = sa.Table(
    AZALEA_GLASSDOOR_REVIEWS_TABLE_NAME,
    metadata,
    # Glassdoor gives this without a timezone
    sa.Column("review_date_time", sa.DateTime(timezone=False), primary_key=True),
    sa.Column("employer_id", sa.Integer(), primary_key=True),
    # unique on its own; the two columns above are in the key so it can become a
    # hypertable, and so a write can replace an employer's reviews over a period
    sa.Column("review_id", sa.BigInteger(), primary_key=True),
    sa.Column("summary", sa.Text(), nullable=True),
    sa.Column("pros", sa.Text(), nullable=True),
    sa.Column("cons", sa.Text(), nullable=True),
    sa.Column("advice", sa.Text(), nullable=True),
    sa.Column("job_title", sa.String(), nullable=True),
    sa.Column("location_id", sa.Integer(), nullable=True),
    sa.Column("location", sa.String(), nullable=True),
    # REGULAR, PART_TIME, ...
    sa.Column("employment_status", sa.String(), nullable=True),
    sa.Column("is_current_job", sa.Boolean(), nullable=True),
    # in years
    sa.Column("length_of_employment", sa.Integer(), nullable=True),
    # 1-5, stored as Glassdoor sends them -- including 0, which it sends for a
    # sub-rating the reviewer skipped
    sa.Column("rating_overall", sa.Float(), nullable=True),
    sa.Column("rating_career_opportunities", sa.Float(), nullable=True),
    sa.Column("rating_compensation_and_benefits", sa.Float(), nullable=True),
    sa.Column("rating_culture_and_values", sa.Float(), nullable=True),
    sa.Column("rating_diversity_and_inclusion", sa.Float(), nullable=True),
    sa.Column("rating_senior_leadership", sa.Float(), nullable=True),
    sa.Column("rating_work_life_balance", sa.Float(), nullable=True),
    # POSITIVE, NEUTRAL or NEGATIVE
    sa.Column("rating_business_outlook", sa.String(), nullable=True),
    sa.Column("rating_ceo", sa.String(), nullable=True),
    sa.Column("rating_recommend_to_friend", sa.String(), nullable=True),
    # votes as of the load, so these drift from what the site shows later
    sa.Column("count_helpful", sa.Integer(), nullable=True),
    sa.Column("count_not_helpful", sa.Integer(), nullable=True),
    # leading column serves plain employer lookups too, so there's no need
    # for a separate employer-only index alongside this one
    sa.Index(None, "employer_id", "review_date_time"),
    schema=AZALEA_SCHEMA_NAME,
)
