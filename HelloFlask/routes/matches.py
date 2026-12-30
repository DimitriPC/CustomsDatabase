from flask import Blueprint, render_template, jsonify
from datetime import datetime
from HelloFlask.extensions import db
from HelloFlask.models import (
    Game,
    GameParticipantStats,
    Match,
    MatchParticipant,
    MatchTeam,
    TeamSide,
    User,
    Season,
)
from flask_login import login_required, current_user
from flask import render_template, url_for, redirect, request, abort, make_response
from werkzeug.utils import secure_filename
import os
from flask import current_app
from ocr import extract_game_stats, extract_registered_usernames
import threading
import tempfile

matches_bp = Blueprint('matches', __name__)


def competition_positions(score_by_participant):
    ranked_scores = sorted(
        ((participant_id, score) for participant_id, score in score_by_participant.items()
         if score is not None),
        key=lambda item: item[1],
        reverse=True
    )

    positions = {}
    previous_score = None
    previous_position = 0
    for index, (participant_id, score) in enumerate(ranked_scores, start=1):
        if previous_score is None or score != previous_score:
            position = index
        else:
            position = previous_position
        positions[participant_id] = position
        previous_score = score
        previous_position = position

    return positions


def apply_team_positions(game, team, ocr_stats=None, persist=True):
    ocr_stats = ocr_stats or {}
    score_by_participant = {}

    for participant in team.participants:
        stat = next(
            (item for item in participant.game_stats if item.game_id == game.game_id),
            None
        )
        score = stat.score if stat and stat.score is not None else ocr_stats.get(
            participant.display_name,
            {}
        ).get('score')
        if isinstance(score, str):
            try:
                score = int(score)
            except ValueError:
                score = None
        score_by_participant[participant.match_participant_id] = score

    positions = competition_positions(score_by_participant)
    for participant in team.participants:
        position = positions.get(participant.match_participant_id)
        stat = next(
            (item for item in participant.game_stats if item.game_id == game.game_id),
            None
        )
        if persist and stat:
            stat.position = position

    return positions

def start_game_ocr(app, game_id):
    def run():
        with app.app_context():
            game = db.session.get(Game, game_id)
            if game is None or not game.photo_url:
                return

            try:
                photo_path = os.path.join(app.static_folder, 'uploads', game.photo_url)
                expected_usernames = [
                    participant.display_name
                    for participant in game.home_team.participants
                    + game.away_team.participants
                ]
                result = extract_game_stats(photo_path, expected_usernames)
                game.ocr_stats_cache = result
                game.ocr_status = 'complete'
            except Exception:
                app.logger.exception("Game OCR failed for game %s", game_id)
                game.ocr_status = 'failed'
            db.session.commit()

    if app.config.get("TESTING"):
        run()
    else:
        threading.Thread(target=run, daemon=True).start()


def create_match_participant(match_team_id, player_name):
    if player_name.isdigit():
        user = db.session.get(User, int(player_name))
    else:
        user = db.session.execute(
            db.select(User).where(db.func.lower(User.username) == player_name.lower())
        ).scalar_one_or_none()

    if user:
        return MatchParticipant(match_team_id=match_team_id, user_id=user.user_id)

    return MatchParticipant(
        match_team_id=match_team_id,
        unregistered_name=player_name
    )


@matches_bp.route('/matches', methods=['GET'])
@login_required
def matches():
    matches = Match.query.order_by(Match.date_match.desc()).all()
    return render_template("matches.html", matches=matches)
        
@matches_bp.route('/matches/<int:matchId>', methods=['GET'])
@login_required
def games(matchId):
    match = db.session.get(Match, matchId)
    if match is None:
        abort(400, "Match not found")

    users = User.query.order_by(User.username).all() if current_user.is_admin else []
    return render_template("game.html", match=match, users=users)

#admin route
@matches_bp.route('/addGame/<int:matchId>', methods=['GET', 'POST'])
@login_required
def addGame(matchId):
    match = db.session.get(Match, matchId)
    if match is None:
        abort(404, "match not found")

    if request.method == 'POST':

        winner_side = request.form.get('winner') 
        home_team_id = request.form.get('home_team_id')
        away_team_id = request.form.get('away_team_id')

        if not winner_side or not home_team_id or not away_team_id:
            abort(400, "Missing required fields")

        score_home_raw = request.form.get('score1') or request.form.get('score_home_team')
        score_away_raw = request.form.get('score2') or request.form.get('score_away_team')
        if not score_home_raw and not score_away_raw:
            score_home = None
            score_away = None
            scores_missing = True
        else:
            if not score_home_raw or not score_away_raw:
                abort(400, "score missing")
            scores_missing = False
            try:
                score_home = int(score_home_raw)
                score_away = int(score_away_raw)
            except (TypeError, ValueError):
                abort(400, "score invalid")
            if score_home < 0 or score_away < 0:
                abort(400, "score invalid")

        winner_team_id = home_team_id if (winner_side == "home") else away_team_id

        photo = request.files.get('photo')
        db_path = None

        if photo and photo.filename:
            filename = secure_filename(photo.filename)
            allowed_extensions = {'.jpg', '.jpeg', '.png', '.webp'}
            extension = os.path.splitext(filename)[1].lower()
            if extension not in allowed_extensions:
                abort(400, "invalid photo extension")
    
            match_folder = os.path.join('HelloFlask/static/uploads', str(match.match_id))
            os.makedirs(match_folder, exist_ok=True)

            save_path = os.path.join('HelloFlask/static/uploads', str(match.match_id), filename)
            photo.save(save_path)

            # store only "2/1234.jpg" in db
            db_path = os.path.join(str(match.match_id), filename)

        first_to_raw = request.form.get('first_to')
        r6_map = request.form.get('r6map')
        if not first_to_raw or not r6_map:
            abort(400, "Missing required fields")
        try:
            first_to = int(first_to_raw)
        except (TypeError, ValueError):
            abort(400, "first_to invalid")

        new_game = Game(
            first_to = first_to,
            r6_map = r6_map,
            match_id = matchId,
            home_team_id = home_team_id,
            away_team_id = away_team_id,
            score_home_team = score_home,
            score_away_team = score_away,
            photo_url = db_path,
            winner_team_id = winner_team_id
        )
        print(request.form)

        db.session.add(new_game)
        db.session.commit()

        if db_path:
            new_game.ocr_status = 'processing'
            db.session.commit()
            start_game_ocr(current_app._get_current_object(), new_game.game_id)

        if scores_missing:
            response = make_response("score missing", 302)
            response.headers["Location"] = url_for('matches.addGame', matchId=match.match_id)
            return response

        return redirect(url_for('matches.addGame', matchId=match.match_id))
    
    return render_template("addGame.html", match=match)

@matches_bp.route('/match/scan-photo', methods=['POST'])
@login_required
def scan_match_photo():
    photo = request.files.get('photo')
    if not photo or not photo.filename:
        return jsonify({"error": "No photo uploaded"}), 400

    filename = secure_filename(photo.filename)
    extension = os.path.splitext(filename)[1].lower()
    if extension not in {'.jpg', '.jpeg', '.png', '.webp'}:
        return jsonify({"error": "Invalid photo extension"}), 400

    fd, temp_path = tempfile.mkstemp(suffix=extension)
    os.close(fd)
    try:
        photo.save(temp_path)
        users = User.query.order_by(User.username).all()
        detected_names = extract_registered_usernames(
            temp_path,
            [user.username for user in users]
        )
        users_by_name = {user.username.lower(): user for user in users}
        players = []
        team_slots = {1: 0, 2: 0}
        for detected in detected_names:
            name = detected["name"] if isinstance(detected, dict) else detected
            team = detected.get("team") if isinstance(detected, dict) else None
            user = users_by_name.get(name.lower())
            if user:
                if team not in (1, 2):
                    team = 1 if team_slots[1] <= team_slots[2] else 2
                requested_slot = detected.get("slot") if isinstance(detected, dict) else None
                if not isinstance(requested_slot, int) or requested_slot < 1 or requested_slot > 5:
                    requested_slot = team_slots[team] + 1
                if requested_slot > 5:
                    continue
                team_slots[team] = max(team_slots[team], requested_slot)
                players.append({
                    "id": user.user_id,
                    "name": user.username,
                    "team": team,
                    "slot": requested_slot
                })
        return jsonify({"players": players})
    except Exception:
        current_app.logger.exception("Match photo OCR failed")
        return jsonify({"error": "Photo scanning failed"}), 500
    finally:
        if os.path.exists(temp_path):
            os.unlink(temp_path)


@matches_bp.route('/add-match', methods=['GET', 'POST'])
def add_match():
    if request.method == 'POST':
        # 1. Create the match
        status = request.form.get('status')
        first_to = request.form.get('first_to')
        creator = current_user.user_id

        if status not in ('ongoing', 'completed') or not first_to or not creator:
            abort(400, "Missing required fields")

        try:
            first_to = int(first_to)
        except ValueError:
            abort(400, "first_to must be an integer")

        date_match_raw = request.form.get('date_match')
        try:
            if date_match_raw:
                try:
                    date_match = datetime.strptime(date_match_raw, "%Y-%m-%d")
                except ValueError:
                    date_match = datetime.strptime(date_match_raw, "%Y-%m-%dT%H:%M")
            else:
                date_match = None
        except ValueError:
            abort(400, "Invalid date format")

        if not status or not first_to or not creator:
            abort(400, "Missing required fields")

        new_match = Match(
            creator=creator,
            date_match=date_match,
            status=status,
            first_to=first_to,
            description=request.form.get('description') or None,
            season_id=db.session.execute(
                db.select(Season.season_id).where(Season.is_active == True)
            ).scalar_one_or_none()
        )
        db.session.add(new_match)
        db.session.flush()  # get new_match.match_id before committing

        # 2. Create the two teams linked to this match
        team1 = MatchTeam(match_id=new_match.match_id, side=TeamSide.HOME)
        team2 = MatchTeam(match_id=new_match.match_id, side=TeamSide.AWAY)
        db.session.add_all([team1, team2])
        db.session.flush()  # get team IDs

        # 3. Create participants for each team
        for i in range(1, 6):
            player_id = request.form.get(f'team1_player_{i}_id')
            player_name = request.form.get(
                f'team1_player_{i}_name',
                request.form.get(f'team1_player_{i}', '')
            ).strip()
            if player_id:
                participant = MatchParticipant(
                    match_team_id=team1.match_team_id,
                    user_id=int(player_id)
                )
            elif player_name:
                participant = create_match_participant(team1.match_team_id, player_name)
            else:
                participant = None
            if participant:
                db.session.add(participant)

        for i in range(1, 6):
            player_id = request.form.get(f'team2_player_{i}_id')
            player_name = request.form.get(
                f'team2_player_{i}_name',
                request.form.get(f'team2_player_{i}', '')
            ).strip()
            if player_id:
                participant = MatchParticipant(
                    match_team_id=team2.match_team_id,
                    user_id=int(player_id)
                )
            elif player_name:
                participant = create_match_participant(team2.match_team_id, player_name)
            else:
                participant = None
            if participant:
                db.session.add(participant)

        db.session.commit()
        return redirect(url_for('matches.add_match'))  # or wherever

    # GET - only players needed
    players = User.query.order_by(User.username).all()
    today   = datetime.now().date()
    return render_template('addMatch2.html', players=players, today=today)

@matches_bp.route('/enterStats/<int:gameId>', methods=['GET', 'POST'])
@login_required
def enter_stats(gameId):
    game = db.session.get(Game, gameId)
    if game is None:
        abort(404, "Game not found")

    if request.method == 'POST':
        if game.stats_locked:
            abort(403, "Stats are locked")

        for i, participant in enumerate(game.home_team.participants, start=1):
            if not current_user.is_admin and participant.user_id != current_user.user_id:
                continue
            kills    = request.form.get(f'home_{i}_kills')
            assists  = request.form.get(f'home_{i}_assists')
            deaths   = request.form.get(f'home_{i}_deaths')
            score    = request.form.get(f'home_{i}_score')
            position = request.form.get(f'home_{i}_position')

            # check if stat already exists
            stat = GameParticipantStats.query.filter_by(
                match_participant_id=participant.match_participant_id,
                game_id=gameId
            ).first()

            if stat:
                # update existing
                stat.kills    = int(kills)   if kills    else None
                stat.assists  = int(assists) if assists  else None
                stat.deaths   = int(deaths)  if deaths   else None
                stat.score    = int(score)   if score    else None
                stat.position = position     if position else None
            else:
                # create new
                db.session.add(GameParticipantStats(
                    match_participant_id = participant.match_participant_id,
                    game_id  = gameId,
                    kills    = int(kills)   if kills    else None,
                    assists  = int(assists) if assists  else None,
                    deaths   = int(deaths)  if deaths   else None,
                    score    = int(score)   if score    else None,
                    position = position     if position else None,
                ))

        # Away team participants
        for i, participant in enumerate(game.away_team.participants, start=1):
            if not current_user.is_admin and participant.user_id != current_user.user_id:
                continue
            kills    = request.form.get(f'away_{i}_kills')
            assists  = request.form.get(f'away_{i}_assists')
            deaths   = request.form.get(f'away_{i}_deaths')
            score    = request.form.get(f'away_{i}_score')
            position = request.form.get(f'away_{i}_position')

            # check if stat already exists
            stat = GameParticipantStats.query.filter_by(
                match_participant_id=participant.match_participant_id,
                game_id=gameId
            ).first()

            if stat:
                # update existing
                stat.kills    = int(kills)   if kills    else None
                stat.assists  = int(assists) if assists  else None
                stat.deaths   = int(deaths)  if deaths   else None
                stat.score    = int(score)   if score    else None
                stat.position = position     if position else None
            else:
                # create new
                db.session.add(GameParticipantStats(
                    match_participant_id = participant.match_participant_id,
                    game_id  = gameId,
                    kills    = int(kills)   if kills    else None,
                    assists  = int(assists) if assists  else None,
                    deaths   = int(deaths)  if deaths   else None,
                    score    = int(score)   if score    else None,
                    position = position     if position else None,
                ))

        db.session.flush()
        apply_team_positions(game, game.home_team, game.ocr_stats_cache)
        apply_team_positions(game, game.away_team, game.ocr_stats_cache)
        db.session.commit()
        return redirect(url_for('matches.games', matchId=game.match_id))

    ocr_stats = game.ocr_stats_cache or {}
    home_positions = apply_team_positions(game, game.home_team, ocr_stats, persist=False)
    away_positions = apply_team_positions(game, game.away_team, ocr_stats, persist=False)
    return render_template(
        'gameStats.html',
        game=game,
        ocr_stats=ocr_stats,
        home_positions=home_positions,
        away_positions=away_positions
    )

@matches_bp.route('/match/<int:match_id>/complete', methods=['POST'])
def complete_match(match_id):
    match = db.session.get(Match, match_id)
    match.status = 'completed'
    db.session.commit()
    return redirect(url_for('matches.games', matchId=match_id))