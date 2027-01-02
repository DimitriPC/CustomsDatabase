from .game import Game, GameParticipantStats
from .match import Match, MatchParticipant, MatchTeam, TeamSide
from .user import User
from .season import Season, SeasonParticipantRating
from enum import IntEnum
from sqlalchemy import select
from HelloFlask.extensions import db


class Result(IntEnum):
    win_reg = 3
    win_over = 2
    loss_over = 1
    loss_reg = 0

__all__ = [
    "db",
    "select",
    "Result",
    "User",
    "TeamSide",
    "Match",
    "MatchTeam",
    "MatchParticipant",
    "Game",
    "GameParticipantStats",
    "Season",
    "SeasonParticipantRating",
]
