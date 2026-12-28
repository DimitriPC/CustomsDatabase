from typing import List

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from HelloFlask.extensions import db


class Game(db.Model):
    __tablename__ = "game"

    game_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    first_to: Mapped[int]
    r6_map: Mapped[str]
    photo_url: Mapped[str | None]
    stats_locked: Mapped[bool] = mapped_column(
        default=False, server_default="false", nullable=False
    )
    ocr_stats_cache: Mapped[dict | None] = mapped_column(db.JSON, nullable=True)
    ocr_status: Mapped[str] = mapped_column(
        db.String(20), default="pending", server_default="pending", nullable=False
    )
    match_id: Mapped[int] = mapped_column(ForeignKey("match.match_id"), nullable=False)
    home_team_id: Mapped[int] = mapped_column(
        ForeignKey("team.match_team_id"), nullable=False
    )
    away_team_id: Mapped[int] = mapped_column(
        ForeignKey("team.match_team_id"), nullable=False
    )
    score_home_team: Mapped[int | None]
    score_away_team: Mapped[int | None]
    winner_team_id: Mapped[int] = mapped_column(
        ForeignKey("team.match_team_id"), nullable=True
    )

    match: Mapped["Match"] = relationship(back_populates="games")
    game_stats: Mapped[List["GameParticipantStats"]] = relationship(
        cascade="all, delete-orphan", back_populates="game"
    )
    home_team: Mapped["MatchTeam"] = relationship(
        back_populates="home_games", foreign_keys=[home_team_id]
    )
    away_team: Mapped["MatchTeam"] = relationship(
        back_populates="away_games", foreign_keys=[away_team_id]
    )
    winner: Mapped["MatchTeam"] = relationship(foreign_keys=[winner_team_id])


class GameParticipantStats(db.Model):
    __tablename__ = "game_participant_stats"

    participant_stats_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    match_participant_id: Mapped[int] = mapped_column(
        ForeignKey("team_player.match_participant_id"), nullable=False
    )
    game_id: Mapped[int] = mapped_column(ForeignKey("game.game_id"), nullable=False)
    kills: Mapped[int | None]
    assists: Mapped[int | None]
    deaths: Mapped[int | None]
    score: Mapped[int | None]
    position: Mapped[int | None]

    game: Mapped["Game"] = relationship(back_populates="game_stats")
    match_participant: Mapped["MatchParticipant"] = relationship(
        back_populates="game_stats"
    )
