"""Adopt existing document storage without changing any persisted row."""

from alembic import op
from sqlalchemy import inspect

revision = "001_documents"
down_revision = None


def upgrade():
    op.execute(
        "CREATE TABLE IF NOT EXISTS documents (id text primary key, body jsonb not null)"
    )
    inspector = inspect(op.get_bind())
    fields = {
        col["name"]: str(col["type"]) for col in inspector.get_columns("documents")
    }
    if (
        fields.get("id") != "TEXT"
        or fields.get("body") != "JSONB"
        or inspector.get_pk_constraint("documents")["constrained_columns"] != ["id"]
    ):
        raise RuntimeError("Unexpected documents schema, no migration applied")


def downgrade():
    raise RuntimeError("Existing application data cannot be dropped automatically")
