"""Persist upload jobs independently of the legacy application tables."""
import sqlalchemy as sa
from alembic import op

revision = "001_ingestion"
down_revision = None


def upgrade():
    op.create_table(
        "ingestion_jobs",
        sa.Column("id", sa.String(32), primary_key=True),
        sa.Column("workspace", sa.String(32), nullable=False),
        sa.Column("filename", sa.String(255), nullable=False),
        sa.Column("payload", sa.LargeBinary),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("attempts", sa.Integer, nullable=False),
        sa.Column("created", sa.Float, nullable=False),
        sa.Column("available", sa.Float, nullable=False),
        sa.Column("error", sa.String(200)),
        sa.Column("chunks", sa.Integer),
    )
    op.create_index("ix_jobs_workspace", "ingestion_jobs", ["workspace", "created"])
    op.create_index("ix_jobs_queue", "ingestion_jobs", ["status", "available"])


def downgrade():
    raise RuntimeError("Export jobs before removing the ingestion queue. Automatic deletion is disabled.")
