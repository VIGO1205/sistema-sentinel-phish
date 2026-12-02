"""Versioned exercises, legitimate controls and decisions without captured inputs."""
from alembic import op
import sqlalchemy as sa

revision = 'f12a607be349'
down_revision = 'e79f423a16b2'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('templates', sa.Column('message_type', sa.String(20), server_default='phishing', nullable=False))
    op.add_column('templates', sa.Column('experience_version', sa.Integer(), server_default='1', nullable=False))
    op.add_column('user_results', sa.Column('submitted_at', sa.DateTime(), nullable=True))
    op.add_column('user_results', sa.Column('trusted_at', sa.DateTime(), nullable=True))
    op.add_column('user_results', sa.Column('decision', sa.String(20), nullable=True))
    op.add_column('outbox', sa.Column('html_body', sa.Text(), nullable=True))


def downgrade():
    op.drop_column('outbox', 'html_body')
    for column in ('decision', 'trusted_at', 'submitted_at'):
        op.drop_column('user_results', column)
    op.drop_column('templates', 'experience_version')
    op.drop_column('templates', 'message_type')
