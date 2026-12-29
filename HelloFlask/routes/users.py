from flask import Blueprint, render_template
from datetime import datetime
from flask import render_template, url_for, redirect, request
from HelloFlask.extensions import db
from HelloFlask.models import Game, Match, MatchParticipant, MatchTeam, Season, SeasonParticipantRating, User
from flask_login import login_required, current_user
from zoneinfo import ZoneInfo
from HelloFlask.services.ratings import update_all_ratings


users_bp = Blueprint('users', __name__)

@users_bp.route('/ranking', methods=['GET', 'POST'])
def ranking():
    season_id = request.args.get('season', type=int)
    season = (
        db.session.get(Season, season_id)
        if season_id is not None
        else db.session.execute(
            db.select(Season).where(Season.is_active == True)
        ).scalar_one_or_none()
    )
    seasons = db.session.execute(
        db.select(Season).order_by(Season.started_at.desc())
    ).scalars().all()

    if request.method == 'POST':
        if not current_user.is_admin:
            return redirect(url_for('users.ranking', season=season_id))
        update_all_ratings(season.season_id if season else None)
        return redirect(url_for('users.ranking', season=season.season_id if season else None))

    if season and not season.is_active:
        snapshots = db.session.execute(
            db.select(SeasonParticipantRating)
            .where(SeasonParticipantRating.season_id == season.season_id)
        ).scalars().all()
        ranking = sorted(
            [
                (
                    snapshot.user,
                    100 * (snapshot.mu - 3 * snapshot.sigma),
                    snapshot.mu,
                    snapshot.sigma,
                    snapshot.games,
                )
                for snapshot in snapshots
            ],
            key=lambda item: item[1],
            reverse=True,
        )
    else:
        users = db.session.execute(db.select(User)).scalars().all()
        ranking = sorted(
            [
                (
                    user,
                    100 * (user.mu - 3 * user.sigma),
                    user.mu,
                    user.sigma,
                    user.games,
                )
                for user in users
            ],
            key=lambda item: item[1],
            reverse=True,
        )
    return render_template(
        "ranking.html",
        ranking=ranking,
        seasons=seasons,
        season=season,
        now=datetime.now(ZoneInfo('America/Montreal')),
    )

@users_bp.route('/user/<int:user_id>')
@login_required
def user_profile(user_id):
    profile_user = db.session.get(User, user_id)
    # get all matches this user participated in
    matches = Match.query.join(MatchTeam).join(MatchParticipant)\
        .filter(MatchParticipant.user_id == user_id)\
        .order_by(Match.date_match.desc()).all()
    return render_template('user_profile.html', profile_user=profile_user, matches=matches)

@users_bp.route('/user/<int:user_id>/boost-sigma', methods=['POST'])
@login_required
def boost_sigma(user_id):
    if not current_user.is_admin:
        return redirect(url_for('users.user_profile', user_id=user_id))
    user = db.session.get(User, user_id)
    new_sigma = request.form.get('new_sigma')
    if new_sigma:
        user.sigma = float(new_sigma)
        db.session.commit()
    return redirect(url_for('users.user_profile', user_id=user_id))
