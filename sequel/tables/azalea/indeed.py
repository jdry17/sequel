import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

from sequel.metadata import metadata
from sequel.schemas import AZALEA_SCHEMA_NAME

AZALEA_INDEED_REVIEWS_TABLE_NAME = "indeed_reviews"

# One row per review, as the data embedded in Indeed's company reviews pages gives
# it. Left out: the review's links other than its own (sharing, job title and
# location filters, DSA reporting), its page header, and flags about how the page
# shows it (type, indexable, isDeletable, spotlightMetadata).
#
# not a hypertable today. If it becomes one later, this needs no change: the PK
# already includes the partitioning (time) column
azalea_indeed_reviews_table = sa.Table(
    AZALEA_INDEED_REVIEWS_TABLE_NAME,
    metadata,
    # Indeed gives a date only, so this is always midnight
    sa.Column("submission_date", sa.DateTime(timezone=False), primary_key=True),
    # the path of the company's page the loader was keyed by, e.g.
    # /cmp/Vera-Bradley, so rows join back to INDEED_COMPANY_URL mappings
    sa.Column("company_url", sa.String(), primary_key=True),
    # encryptedReviewId; unique on its own -- the two columns above are in the key
    # so it can become a hypertable, and so a write can replace a company's
    # reviews over a period
    sa.Column("encrypted_review_id", sa.String(), primary_key=True),
    # reviewUid, a second id Indeed gives, in the review's url alongside the first
    sa.Column("review_uid", sa.String(), nullable=True),
    sa.Column("review_url", sa.String(), nullable=True),
    sa.Column("title", sa.Text(), nullable=True),
    sa.Column("text", sa.Text(), nullable=True),
    sa.Column("pros", sa.Text(), nullable=True),
    sa.Column("cons", sa.Text(), nullable=True),
    # as the reviewer wrote it, e.g. Key Holder
    sa.Column("job_title", sa.String(), nullable=True),
    # Indeed's standard title for it, e.g. Retail Assistant Manager
    sa.Column("norm_job_title", sa.String(), nullable=True),
    # as the reviewer gave it, e.g. Fort Wayne, IN or Missouri
    sa.Column("location", sa.String(), nullable=True),
    # ISO 3166-1 alpha-2, e.g. US
    sa.Column("country", sa.String(), nullable=True),
    sa.Column("current_employee", sa.Boolean(), nullable=True),
    # 1-5, stored as Indeed sends them -- including 0, which it sends for a
    # sub-rating the reviewer skipped
    sa.Column("overall_rating", sa.Integer(), nullable=True),
    sa.Column("work_and_life_balance_rating", sa.Integer(), nullable=True),
    sa.Column("compensation_and_benefits_rating", sa.Integer(), nullable=True),
    sa.Column("job_security_and_advancement_rating", sa.Integer(), nullable=True),
    sa.Column("management_rating", sa.Integer(), nullable=True),
    sa.Column("culture_and_values_rating", sa.Integer(), nullable=True),
    # votes as of the load, so these drift from what the site shows later
    sa.Column("helpful", sa.Integer(), nullable=True),
    sa.Column("unhelpful", sa.Integer(), nullable=True),
    # e.g. APPROVED
    sa.Column("review_status", sa.String(), nullable=True),
    sa.Column("redacted", sa.Boolean(), nullable=True),
    # replies to the review, as Indeed gives them: a list, usually empty, of the
    # employer's responses, e.g. [{"date": "February 1, 2021", "isOfficial": true,
    # "commentText": {"text": "We are so sorry to hear..."}}]
    sa.Column("comments", JSONB, nullable=True),
    # leading column serves plain company lookups too
    sa.Index(None, "company_url", "submission_date"),
    schema=AZALEA_SCHEMA_NAME,
)
