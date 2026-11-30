"""Unique fictional payment aliases, separate from authentication."""
from alembic import op
import sqlalchemy as sa

revision = "0003_demo_phones"
down_revision = "0002_payment_cancellation"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("demo_phones",
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id"), primary_key=True),
        sa.Column("phone", sa.String(10), nullable=False, unique=True))

def downgrade():
    op.drop_table("demo_phones")
