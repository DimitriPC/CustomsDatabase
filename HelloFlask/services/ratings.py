from trueskill import Rating, TrueSkill

from HelloFlask.extensions import db
from HelloFlask.models import Game, Match, Season, SeasonParticipantRating, User


def update_all_ratings(season_id=None):
    users = db.session.execute(db.select(User)).scalars().all()
    season = (
        db.session.get(Season, season_id)
        if season_id is not None
        else db.session.execute(
            db.select(Season).where(Season.is_active == True)
        ).scalar_one_or_none()
    )
    if season is None:
        raise ValueError("No season is available")

    snapshots = {
        snapshot.user_id: snapshot
        for snapshot in season.participant_ratings
    }
    for user in users:
        snapshot = snapshots.get(user.user_id)
        if snapshot:
            user.mu = snapshot.start_mu
            user.sigma = snapshot.start_sigma
        else:
            user.mu = 25.0
            user.sigma = 8.333
        user.games = 0
        user.wins = 0
        user.losses = 0

    user_map = {user.user_id: user for user in users}
    environment = TrueSkill(draw_probability=0)
    games = db.session.execute(
        db.select(Game)
        .join(Match, Game.match_id == Match.match_id)
        .where(Match.season_id == season.season_id)
        .where(Game.winner_team_id.is_not(None))
        .order_by(Game.game_id)
    ).scalars().all()

    for game in games:
        home_participants = list(game.home_team.participants)
        away_participants = list(game.away_team.participants)
        if not home_participants or not away_participants:
            continue
        if any(
            participant.user_id is None
            for participant in home_participants + away_participants
        ):
            continue

        home_ratings = {
            participant.user_id: Rating(
                mu=user_map[participant.user_id].mu,
                sigma=user_map[participant.user_id].sigma,
            )
            for participant in home_participants
        }
        away_ratings = {
            participant.user_id: Rating(
                mu=user_map[participant.user_id].mu,
                sigma=user_map[participant.user_id].sigma,
            )
            for participant in away_participants
        }
        ranks = (
            [0, 1]
            if game.winner_team_id == game.home_team_id
            else [1, 0]
        )
        new_home, new_away = environment.rate(
            [home_ratings, away_ratings], ranks=ranks
        )

        for user_id, new_rating in new_home.items():
            apply_rating(
                user_map[user_id],
                new_rating,
                won=game.winner_team_id == game.home_team_id,
            )
        for user_id, new_rating in new_away.items():
            apply_rating(
                user_map[user_id],
                new_rating,
                won=game.winner_team_id == game.away_team_id,
            )

    for user in users:
        snapshot = snapshots.get(user.user_id)
        if snapshot is None:
            snapshot = SeasonParticipantRating(
                season_id=season.season_id,
                user_id=user.user_id,
                start_mu=25.0,
                start_sigma=8.333,
            )
            db.session.add(snapshot)
        snapshot.mu = user.mu
        snapshot.sigma = user.sigma
        snapshot.games = user.games or 0
        snapshot.wins = user.wins or 0
        snapshot.losses = user.losses or 0

    db.session.commit()


def apply_rating(user, rating, won):
    user.mu = rating.mu
    user.sigma = rating.sigma
    user.games = (user.games or 0) + 1
    user.wins = (user.wins or 0) + (1 if won else 0)
    user.losses = (user.losses or 0) + (0 if won else 1)
