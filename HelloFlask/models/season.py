from datetime import datetime
from typing import List

from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from HelloFlask.extensions import db


class Season(db.Model):
    __tablename__ = "season"

    season_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(db.String(100), nullable=False)
    started_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)
    ended_at: Mapped[datetime | None]
    is_active: Mapped[bool] = mapped_column(default=True)

    matches: Mapped[List["Match"]] = relationship(back_populates="season")
    participant_ratings: Mapped[List["SeasonParticipantRating"]] = relationship(
        cascade="all, delete-orphan",
        back_populates="season",
    )


class SeasonParticipantRating(db.Model):
    __tablename__ = "season_participant_rating"
    __table_args__ = (
        UniqueConstraint("season_id", "user_id", name="uq_season_user_rating"),
    )

    season_rating_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    season_id: Mapped[int] = mapped_column(ForeignKey("season.season_id"), nullable=False)
    user_id: Mapped[int] = mapped_column(ForeignKey("user.user_id"), nullable=False)

    start_mu: Mapped[float]
    start_sigma: Mapped[float]
    mu: Mapped[float]
    sigma: Mapped[float]
    games: Mapped[int] = mapped_column(server_default="0")
    wins: Mapped[int] = mapped_column(server_default="0")
    losses: Mapped[int] = mapped_column(server_default="0")

    season: Mapped["Season"] = relationship(back_populates="participant_ratings")
    user: Mapped["User"] = relationship()
