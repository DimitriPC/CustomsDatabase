"""Add OCR status to games

Revision ID: 8b3c4d5e6f7a
Revises: 7a2b3c4d5e6f
Create Date: 2026-12-28

"""
from alembic import op
import sqlalchemy as sa


revision = '8b3c4d5e6f7a'
down_revision = '7a2b3c4d5e6f'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('game', schema=None) as batch_op:
        batch_op.add_column(
            sa.Column(
                'ocr_status',
                sa.String(length=20),
                nullable=False,
                server_default='pending'
            )
        )


def downgrade():
    with op.batch_alter_table('game', schema=None) as batch_op:
        batch_op.drop_column('ocr_status')
