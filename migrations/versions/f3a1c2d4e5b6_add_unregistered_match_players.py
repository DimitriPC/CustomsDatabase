"""Add support for unregistered match players

Revision ID: f3a1c2d4e5b6
Revises: ab0799067633
Create Date: 2026-12-27

"""
from alembic import op
import sqlalchemy as sa


revision = 'f3a1c2d4e5b6'
down_revision = 'ab0799067633'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table('team_player', schema=None) as batch_op:
        batch_op.alter_column(
            'user_id',
            existing_type=sa.Integer(),
            nullable=True
        )
        batch_op.add_column(
            sa.Column('unregistered_name', sa.String(length=255), nullable=True)
        )


def downgrade():
    with op.batch_alter_table('team_player', schema=None) as batch_op:
        batch_op.drop_column('unregistered_name')
        batch_op.alter_column(
            'user_id',
            existing_type=sa.Integer(),
            nullable=False
        )
