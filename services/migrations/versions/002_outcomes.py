"""Record delivery pending in the same transaction as the protected write."""

from alembic import op

revision = "002_outcomes"
down_revision = "001_documents"


def upgrade():
    op.execute(
        "create table pending_outcomes(id text primary key, created_at timestamptz not null default now())"
    )
    op.execute("create index pending_by_age on pending_outcomes(created_at)")


def downgrade():
    raise RuntimeError("Drain pending outcomes before manual downgrade")
