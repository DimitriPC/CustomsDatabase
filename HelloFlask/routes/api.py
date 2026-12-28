import os

import trueskill
from flask import Blueprint, current_app, jsonify, request, send_from_directory
from flask_login import login_required
from sqlalchemy import select

from HelloFlask.extensions import db
from HelloFlask.models import User
from HelloFlask.services.team_balancing import find_balanced_teams, win_probability

api_bp = Blueprint('api', __name__)

def get_users():
    users = db.session.execute(select(User)).scalars().all()
    return users

@api_bp.route('/api/users', methods=['GET'])
def users():
    users = get_users()
    return jsonify([u.to_json() for u in users])

@api_bp.route('/api/maketeams', methods=['POST'])
def make_teams():
    data = request.get_json()

    if not data:
        return jsonify({"error":"no data provided"}), 400


    usernames = data.get('players', [])

    if not usernames:
        return jsonify({"error": "players list is empty"}), 400
    
    if len(usernames) < 2:
        return jsonify({"error": "need at least two players"}), 400

    users = db.session.execute(
        select(User).where(User.username.in_(usernames))
    ).scalars().all()

    players = [{'username': u.username, 'rating': trueskill.Rating(mu=u.mu, sigma=u.sigma)} for u in users]

    best_split = find_balanced_teams(players)

    return jsonify({
        'teamA': [p['username'] for p in best_split['team1']],
        'teamB': [p['username'] for p in best_split['team2']],
        'quality': round(best_split['probability'] * 100, 1)
    })

@api_bp.route('/api/winchance', methods=['POST'])
def win_chance():
    data = request.get_json()
    teamA_data = data["teamA"]
    teamB_data = data["teamB"]

    teamA = [{'username': p["username"], 'rating': trueskill.Rating(mu=p["mu"], sigma=p["sigma"])} for p in teamA_data]
    teamB = [{'username': p["username"], 'rating': trueskill.Rating(mu=p["mu"], sigma=p["sigma"])} for p in teamB_data]

    win_prob = win_probability(teamA, teamB) * 100
    return jsonify({'quality': win_prob})
    

@api_bp.route('/quick-teams')
@login_required
def quick_teams():
    return send_from_directory(os.path.join(current_app.root_path, '..', 'static', 'dist'), 'index.html')
    
@api_bp.route('/assets/<path:filename>')
def react_assets(filename):
    return send_from_directory(os.path.join(current_app.root_path, '..', 'static', 'dist', 'assets'), filename)
