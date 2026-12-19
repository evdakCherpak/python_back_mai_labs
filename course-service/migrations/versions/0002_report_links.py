import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("runs", sa.Column("artifact_urls", postgresql.JSONB(), nullable=True))


def downgrade():
    op.drop_column("runs", "artifact_urls")
