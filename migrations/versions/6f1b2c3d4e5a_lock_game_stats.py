"""Lock game participant stats

Revision ID: 6f1b2c3d4e5a
Revises: f3a1c2d4e5b6
Create Date: 2026-12-27

"""
from alembic import op
import sqlalchemy as sa


revision = '6f1b2c3d4e5a'
down_revision = 'f3a1c2d4e5b6'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('game', schema=None) as batch_op:
        batch_op.add_column(
            sa.Column(
                'stats_locked',
                sa.Boolean(),
                nullable=False,
                server_default=sa.text('false')
            )
        )


def downgrade():
    with op.batch_alter_table('game', schema=None) as batch_op:
        batch_op.drop_column('stats_locked')
