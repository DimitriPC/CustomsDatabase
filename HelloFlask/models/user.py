from typing import List

from flask_login import UserMixin
from sqlalchemy.orm import Mapped, mapped_column, relationship

from HelloFlask.extensions import db


class User(db.Model, UserMixin):
    __tablename__ = "user"

    user_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(unique=True, nullable=False)
    real_name: Mapped[str] = mapped_column(unique=True, nullable=False)
    password: Mapped[str] = mapped_column(db.String(255), nullable=True)
    is_admin: Mapped[bool] = mapped_column(default=False)
    mu: Mapped[float] = mapped_column(server_default="25.0")
    sigma: Mapped[float] = mapped_column(server_default="8.333")
    games: Mapped[int | None] = mapped_column(server_default="0")
    wins: Mapped[int | None]
    losses: Mapped[int | None]

    player_match_participations: Mapped[List["MatchParticipant"]] = relationship(
        back_populates="user"
    )

    def get_id(self):
        return str(self.user_id)

    def to_json(self):
        return {
            "userId": self.user_id,
            "username": self.username,
            "realName": self.real_name,
            "isAdmin": self.is_admin,
            "mu": self.mu,
            "sigma": self.sigma,
            "games": self.games,
        }
