"""Cache OCR stats on games

Revision ID: 7a2b3c4d5e6f
Revises: 6f1b2c3d4e5a
Create Date: 2026-12-28

"""
from alembic import op
import sqlalchemy as sa


revision = '7a2b3c4d5e6f'
down_revision = '6f1b2c3d4e5a'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('game', schema=None) as batch_op:
        batch_op.add_column(sa.Column('ocr_stats_cache', sa.JSON(), nullable=True))


def downgrade():
    with op.batch_alter_table('game', schema=None) as batch_op:
        batch_op.drop_column('ocr_stats_cache')
