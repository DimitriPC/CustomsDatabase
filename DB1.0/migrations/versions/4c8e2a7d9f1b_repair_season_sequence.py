"""Repair the season primary-key sequence

Revision ID: 4c8e2a7d9f1b
Revises: 2d7b9c6e1f4a
Create Date: 2026-12-29

"""
from alembic import op
import sqlalchemy as sa


revision = "4c8e2a7d9f1b"
down_revision = "2d7b9c6e1f4a"
branch_labels = None
depends_on = None


def upgrade():
    if op.get_bind().dialect.name == "postgresql":
        op.execute(sa.text(
            "SELECT setval("
            "pg_get_serial_sequence('season', 'season_id'), "
            "COALESCE((SELECT MAX(season_id) FROM season), 1), true"
            ")"
        ))


def downgrade():
    pass
