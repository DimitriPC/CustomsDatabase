from flask import Blueprint, render_template
from flask import render_template, url_for, redirect, request, flash, abort, current_app
from HelloFlask.extensions import db
from HelloFlask.models import Game, Match, MatchParticipant, TeamSide, User
from flask_login import login_required, current_user
from flask_bcrypt import bcrypt


admin_bp = Blueprint('admin', __name__)


@admin_bp.route('/match/<int:match_id>/swap-sides', methods=['POST'])
@login_required
def swap_match_sides(match_id):
    if not current_user.is_admin:
        abort(403)

    match = db.session.get(Match, match_id)
    if match is None:
        abort(404, "Match not found")

    for team in match.match_teams:
        team.side = TeamSide.AWAY if team.side == TeamSide.HOME else TeamSide.HOME

    db.session.commit()
    return redirect(url_for('matches.games', matchId=match_id))


@admin_bp.route('/game/<int:game_id>/swap-sides', methods=['POST'])
@login_required
def swap_game_sides(game_id):
    if not current_user.is_admin:
        abort(403)

    game = db.session.get(Game, game_id)
    if game is None:
        abort(404, "Game not found")

    game.home_team_id, game.away_team_id = game.away_team_id, game.home_team_id
    if game.score_home_team is not None and game.score_away_team is not None:
        game.score_home_team, game.score_away_team = game.score_away_team, game.score_home_team

    db.session.commit()
    return redirect(url_for('matches.games', matchId=game.match_id))


@admin_bp.route('/game/<int:game_id>/retry-ocr', methods=['POST'])
@login_required
def retry_game_ocr(game_id):
    if not current_user.is_admin:
        abort(403)

    game = db.session.get(Game, game_id)
    if game is None:
        abort(404, "Game not found")
    if not game.photo_url:
        abort(400, "Game has no photo")

    game.ocr_status = 'processing'
    game.ocr_stats_cache = None
    db.session.commit()

    from HelloFlask.routes.matches import start_game_ocr
    start_game_ocr(current_app._get_current_object(), game.game_id)
    return redirect(url_for('matches.enter_stats', gameId=game.game_id))


@admin_bp.route('/game/<int:game_id>/toggle-stats-lock', methods=['POST'])
@login_required
def toggle_game_stats_lock(game_id):
    if not current_user.is_admin:
        abort(403)

    game = db.session.get(Game, game_id)
    if game is None:
        abort(404, "Game not found")

    game.stats_locked = not game.stats_locked
    db.session.commit()
    return redirect(url_for('matches.enter_stats', gameId=game.game_id))


@admin_bp.route('/match-participant/<int:participant_id>/link', methods=['POST'])
@login_required
def link_match_participant(participant_id):
    if not current_user.is_admin:
        abort(403)

    participant = db.session.get(MatchParticipant, participant_id)
    if participant is None:
        abort(404, "Match participant not found")

    user_id = request.form.get('user_id')
    if not user_id:
        abort(400, "User is required")

    user = db.session.get(User, int(user_id))
    if user is None:
        abort(404, "User not found")

    participant.user_id = user.user_id
    participant.unregistered_name = None

    for game in participant.match_team.match.games:
        if game.photo_url:
            game.ocr_stats_cache = None
            game.ocr_status = 'pending'

    db.session.commit()

    return redirect(url_for(
        'matches.games',
        matchId=participant.match_team.match_id
    ))

@admin_bp.route('/match/<int:match_id>/delete', methods=['POST'])
def delete_match(match_id):  
    match = db.session.get(Match, match_id)
    db.session.delete(match)
    db.session.commit()
    return redirect(url_for('matches.matches'))

@admin_bp.route('/game/<int:game_id>/delete', methods=['POST'])
def delete_game(game_id):  
    game = db.session.get(Game, game_id)
    match_id = game.match_id
    db.session.delete(game)
    db.session.commit()
    return redirect(url_for('matches.games', matchId=match_id))

@admin_bp.route('/admin/user/<int:user_id>/change-password', methods=['POST'])
@login_required
def admin_change_password(user_id):
    
    new_pw = request.form['new_password']
    confirm_pw = request.form['confirm_password']
    if new_pw != confirm_pw:
        flash('Passwords do not match.', 'error')
        return redirect(url_for('users.user_profile', user_id=user_id))

    user = User.query.get(user_id)
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(new_pw.encode("utf-8"), salt)
    user.password = hashed.decode('utf-8')

    db.session.commit()
    flash('Password updated.', 'success')
    return redirect(url_for('users.user_profile', user_id=user_id))