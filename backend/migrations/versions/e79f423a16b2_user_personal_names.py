"""Store personal names without guessing how existing names should be split."""
from alembic import op
import sqlalchemy as sa

revision = 'e79f423a16b2'
down_revision = 'c8e8a1e27401'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('users', sa.Column('first_name', sa.String(100), nullable=True))
    op.add_column('users', sa.Column('last_name', sa.String(100), nullable=True))


def downgrade():
    op.drop_column('users', 'last_name')
    op.drop_column('users', 'first_name')
