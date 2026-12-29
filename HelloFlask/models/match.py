from datetime import datetime
from enum import Enum
from typing import List

from sqlalchemy import ForeignKey, func, select
from sqlalchemy.ext.hybrid import hybrid_property
from sqlalchemy.orm import Mapped, mapped_column, relationship

from HelloFlask.extensions import db
from .game import Game


class Match(db.Model):
    __tablename__ = "match"

    match_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    season_id: Mapped[int | None] = mapped_column(
        ForeignKey("season.season_id"),
        nullable=True,
    )
    creator: Mapped[int] = mapped_column(ForeignKey("user.user_id"), nullable=False)
    first_to: Mapped[int]
    date_match: Mapped[datetime | None]
    status: Mapped[str]
    description: Mapped[str | None]

    match_teams: Mapped[List["MatchTeam"]] = relationship(
        back_populates="match", cascade="all, delete-orphan"
    )
    games: Mapped[List["Game"]] = relationship(
        cascade="all, delete-orphan", back_populates="match"
    )
    season: Mapped["Season | None"] = relationship(back_populates="matches")


class TeamSide(Enum):
    HOME = "home"
    AWAY = "away"


class MatchTeam(db.Model):
    __tablename__ = "team"

    match_team_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    match_id: Mapped[int] = mapped_column(ForeignKey("match.match_id"), nullable=False)
    side: Mapped[TeamSide]

    @hybrid_property
    def score(self):
        return sum(
            1
            for game in self.home_games + self.away_games
            if game.winner_team_id == self.match_team_id
        )

    @score.expression
    def score(cls):
        return (
            select(func.count(Game.game_id))
            .where(Game.winner_team_id == cls.match_team_id)
            .correlate_except(Game)
            .scalar_subquery()
        )

    match: Mapped["Match"] = relationship(back_populates="match_teams")
    home_games: Mapped[List["Game"]] = relationship(
        back_populates="home_team", foreign_keys="[Game.home_team_id]"
    )
    away_games: Mapped[List["Game"]] = relationship(
        back_populates="away_team", foreign_keys="[Game.away_team_id]"
    )
    participants: Mapped[List["MatchParticipant"]] = relationship(
        cascade="all, delete-orphan", back_populates="match_team"
    )

    @property
    def display_name(self):
        if not self.participants:
            return "No players"
        return self.participants[0].display_name


class MatchParticipant(db.Model):
    __tablename__ = "team_player"

    match_participant_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    match_team_id: Mapped[int] = mapped_column(
        ForeignKey("team.match_team_id"), nullable=False
    )
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("user.user_id"), nullable=True
    )
    unregistered_name: Mapped[str | None] = mapped_column(db.String(255), nullable=True)

    user: Mapped["User"] = relationship(back_populates="player_match_participations")
    match_team: Mapped["MatchTeam"] = relationship(back_populates="participants")
    game_stats: Mapped[List["GameParticipantStats"]] = relationship(
        cascade="all, delete-orphan", back_populates="match_participant"
    )

    @property
    def display_name(self):
        if self.user:
            return self.user.username
        return self.unregistered_name or "Unregistered player"
