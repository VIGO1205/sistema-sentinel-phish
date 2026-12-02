"""Add immutable exercise designs and per-recipient variant assignments."""
from alembic import op
import sqlalchemy as sa

revision = 'a31d86529c07'
down_revision = 'f12a607be349'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('templates', sa.Column('scenario', sa.String(24), server_default='document', nullable=False))
    op.add_column('templates', sa.Column('variant_key', sa.String(8), server_default='a', nullable=False))
    op.add_column('templates', sa.Column('sender_name', sa.String(80), server_default='', nullable=False))
    op.add_column('templates', sa.Column('signature', sa.String(200), server_default='', nullable=False))
    op.add_column('templates', sa.Column('design', sa.JSON(), nullable=True))
    op.add_column('campaigns', sa.Column('template_ids', sa.JSON(), nullable=True))
    with op.batch_alter_table('user_results') as batch:
        batch.add_column(sa.Column('assigned_template_id', sa.String(36), nullable=True))
        batch.create_foreign_key('fk_results_assigned_template', 'templates', ['assigned_template_id'], ['id'])
        batch.add_column(sa.Column('repeated_experience', sa.Boolean(), server_default=sa.false(), nullable=False))
        for name in ('approved_at', 'acknowledged_at', 'declined_at'):
            batch.add_column(sa.Column(name, sa.DateTime(), nullable=True))


def downgrade():
    with op.batch_alter_table('user_results') as batch:
        batch.drop_constraint('fk_results_assigned_template', type_='foreignkey')
        for name in ('assigned_template_id', 'repeated_experience', 'approved_at', 'acknowledged_at', 'declined_at'):
            batch.drop_column(name)
    op.drop_column('campaigns', 'template_ids')
    for name in ('scenario', 'variant_key', 'sender_name', 'signature', 'design'):
        op.drop_column('templates', name)
