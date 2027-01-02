"""Add seasons and season rating snapshots

Revision ID: 2d7b9c6e1f4a
Revises: 8b3c4d5e6f7a
Create Date: 2026-12-28

"""
from alembic import op
import sqlalchemy as sa


revision = "2d7b9c6e1f4a"
down_revision = "8b3c4d5e6f7a"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "season",
        sa.Column("season_id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("started_at", sa.DateTime(), nullable=False),
        sa.Column("ended_at", sa.DateTime(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
    )

    op.create_table(
        "season_participant_rating",
        sa.Column("season_rating_id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("season_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("start_mu", sa.Float(), nullable=False),
        sa.Column("start_sigma", sa.Float(), nullable=False),
        sa.Column("mu", sa.Float(), nullable=False),
        sa.Column("sigma", sa.Float(), nullable=False),
        sa.Column("games", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("wins", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("losses", sa.Integer(), nullable=False, server_default="0"),
        sa.ForeignKeyConstraint(["season_id"], ["season.season_id"]),
        sa.ForeignKeyConstraint(["user_id"], ["user.user_id"]),
        sa.UniqueConstraint("season_id", "user_id", name="uq_season_user_rating"),
    )

    with op.batch_alter_table("match", schema=None) as batch_op:
        batch_op.add_column(sa.Column("season_id", sa.Integer(), nullable=True))
        batch_op.create_foreign_key(
            "fk_match_season_id",
            "season",
            ["season_id"],
            ["season_id"],
        )

    season = sa.table(
        "season",
        sa.column("season_id", sa.Integer()),
        sa.column("name", sa.String()),
        sa.column("started_at", sa.DateTime()),
        sa.column("ended_at", sa.DateTime()),
        sa.column("is_active", sa.Boolean()),
    )
    op.execute(
        season.insert().values(
            season_id=1,
            name="Season 01",
            started_at=sa.func.now(),
            ended_at=None,
            is_active=True,
        )
    )
    if op.get_bind().dialect.name == "postgresql":
        op.execute(sa.text(
            "SELECT setval("
            "pg_get_serial_sequence('season', 'season_id'), "
            "COALESCE((SELECT MAX(season_id) FROM season), 1), true"
            ")"
        ))
    op.execute(sa.text("UPDATE match SET season_id = 1"))

    user = sa.table(
        "user",
        sa.column("user_id", sa.Integer()),
        sa.column("mu", sa.Float()),
        sa.column("sigma", sa.Float()),
        sa.column("games", sa.Integer()),
        sa.column("wins", sa.Integer()),
        sa.column("losses", sa.Integer()),
    )
    snapshot = sa.table(
        "season_participant_rating",
        sa.column("season_id", sa.Integer()),
        sa.column("user_id", sa.Integer()),
        sa.column("start_mu", sa.Float()),
        sa.column("start_sigma", sa.Float()),
        sa.column("mu", sa.Float()),
        sa.column("sigma", sa.Float()),
        sa.column("games", sa.Integer()),
        sa.column("wins", sa.Integer()),
        sa.column("losses", sa.Integer()),
    )

    connection = op.get_bind()
    for row in connection.execute(
        sa.select(
            user.c.user_id,
            user.c.mu,
            user.c.sigma,
            user.c.games,
            user.c.wins,
            user.c.losses,
        )
    ):
        connection.execute(
            snapshot.insert().values(
                season_id=1,
                user_id=row.user_id,
                start_mu=25.0,
                start_sigma=8.333,
                mu=row.mu,
                sigma=row.sigma,
                games=row.games or 0,
                wins=row.wins or 0,
                losses=row.losses or 0,
            )
        )


def downgrade():
    with op.batch_alter_table("match", schema=None) as batch_op:
        batch_op.drop_constraint("fk_match_season_id", type_="foreignkey")
        batch_op.drop_column("season_id")
    op.drop_table("season_participant_rating")
    op.drop_table("season")
