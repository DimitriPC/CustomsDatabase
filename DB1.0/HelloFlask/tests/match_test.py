from HelloFlask.models import *
import pytest
from datetime import date, datetime, timezone
from HelloFlask.routes.matches import competition_positions


def test_competition_positions_with_ties():
    positions = competition_positions({
        1: 100,
        2: 90,
        3: 90,
        4: 80,
        5: 70,
    })
    assert positions == {1: 1, 2: 2, 3: 2, 4: 4, 5: 5}

@pytest.fixture
def setup_match(test_users):
    user1 = test_users[0]
    user2 = test_users[1]
    new_match = Match(
            creator = user1.user_id,
            date_match = datetime.now(timezone.utc),    #timezone ?
            status     = 'ongoing',
            first_to   = 1,
            description = 'Describing'
        )
    db.session.add(new_match)
    db.session.flush()  # get new_match.match_id before committing

    # 2. Create the two teams linked to this match
    team1 = MatchTeam(match_id=new_match.match_id, side=TeamSide.HOME)
    team2 = MatchTeam(match_id=new_match.match_id, side=TeamSide.AWAY)
    db.session.add_all([team1, team2])
    db.session.flush()  # get team IDs

    # 3. Create participants for each team
    db.session.add(MatchParticipant(
                match_team_id=team1.match_team_id,
                user_id=user1.user_id
            ))
    db.session.add(MatchParticipant(
                match_team_id=team2.match_team_id,
                user_id=user2.user_id
            ))
    
    db.session.commit()
    return new_match
@pytest.fixture
def setup_game(test_users, setup_match):
    new_game = Game(
        first_to = 4,
        r6_map = "Chalet",
        match_id = setup_match.match_id,
        home_team_id = setup_match.match_teams[0].match_team_id,
        away_team_id = setup_match.match_teams[1].match_team_id,
        score_home_team = 4,
        score_away_team = 2,
        winner_team_id = setup_match.match_teams[0].match_team_id
    )

    db.session.add(new_game)
    db.session.commit()
    return new_game

@pytest.fixture
def setup_stats(setup_game, test):
    game = setup_game
    home_stats =  GameParticipantStats(
        match_participant_id = game.home_team.participants[0],
        game_id  = game.game_id,
        kills    = 5,
        assists  = 1,
        deaths   = 4,
        score    = 2000,
        position = 2
    )
    away_stats =  GameParticipantStats(
        match_participant_id = game.away_team.participants[0],
        game_id  = game.game_id,
        kills    = 9,
        assists  = 3,
        deaths   = 4,
        score    = 5000,
        position = 1
    )
    db.session.add(home_stats)
    db.session.add(away_stats)
    db.session.commit()
    return game
    
# code 200: render_template code 302: redirect

class TestAddMatch:
    def test_admin_can_swap_match_sides(self, logged_in_client, setup_match, test_users):
        test_users[0].is_admin = True
        db.session.commit()
        home = next(team for team in setup_match.match_teams if team.side == TeamSide.HOME)
        away = next(team for team in setup_match.match_teams if team.side == TeamSide.AWAY)

        response = logged_in_client.post(
            f"/match/{setup_match.match_id}/swap-sides"
        )

        assert response.status_code == 302
        assert db.session.get(MatchTeam, home.match_team_id).side == TeamSide.AWAY
        assert db.session.get(MatchTeam, away.match_team_id).side == TeamSide.HOME

    def test_add_match_page_has_searchable_registered_players(self, logged_in_client, test_users):
        response = logged_in_client.get("/add-match")
        page = response.get_data(as_text=True)

        assert response.status_code == 200
        assert "Search or enter username" in page
        assert "as placeholder" in page
        assert "registeredPlayers" in page
        assert "Photo to detect players" in page
        assert "match/scan-photo" in page
        assert "validUsername1" in page
        assert "event.key === 'ArrowDown'" in page
        assert "event.key === 'Enter'" in page
        assert "event.key === 'Tab'" in page

    def test_scan_match_photo_only_returns_registered_users(
        self,
        logged_in_client,
        test_users,
        monkeypatch
    ):
        from io import BytesIO
        import HelloFlask.routes.matches as matches_route

        calls = []

        def fake_extract(image_path, registered_names):
            calls.append((image_path, registered_names))
            return [
                {"name": "validUsername1", "team": 1, "slot": 1},
                {"name": "UnknownName", "team": 2, "slot": 1},
                {"name": "validUsername2", "team": 2, "slot": 2},
            ]

        monkeypatch.setattr(
            matches_route,
            "extract_registered_usernames",
            fake_extract
        )
        photo = (BytesIO(b"fake image content"), "test.jpg")

        response = logged_in_client.post(
            "/match/scan-photo",
            data={"photo": photo},
            content_type="multipart/form-data"
        )

        assert response.status_code == 200
        payload = response.get_json()
        assert payload["players"] == [
            {
                "id": test_users[0].user_id,
                "name": "validUsername1",
                "team": 1,
                "slot": 1,
                "side": "home",
            },
            {
                "id": test_users[1].user_id,
                "name": "validUsername2",
                "team": 2,
                "slot": 1,
                "side": "away",
            },
        ]
        assert len(calls) == 1
        assert "UnknownName" not in calls[0][1]

    def test_add_match_accepts_unregistered_username(self, logged_in_client):
        response = logged_in_client.post("/add-match", data={
            "date_match": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
            "status": "ongoing",
            "first_to": "3",
            "description": "Unregistered player test",
            "team1_player_1": "GhostPlayer",
            "team2_player_1": "validUsername1",
        })

        assert response.status_code == 302
        match = Match.query.filter_by(description="Unregistered player test").first()
        assert match is not None
        home_participant = match.match_teams[0].participants[0]
        assert home_participant.user_id is None
        assert home_participant.unregistered_name == "GhostPlayer"
        assert home_participant.display_name == "GhostPlayer"

    def test_add_match_selects_registered_user_id(self, logged_in_client, test_users):
        response = logged_in_client.post("/add-match", data={
            "date_match": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
            "status": "ongoing",
            "first_to": "3",
            "description": "Registered player selection",
            "team1_player_1_name": "Someone typed",
            "team1_player_1_id": str(test_users[0].user_id),
            "team2_player_1_name": "validUsername2",
        })

        assert response.status_code == 302
        match = Match.query.filter_by(description="Registered player selection").first()
        assert match is not None
        assert match.match_teams[0].participants[0].user_id == test_users[0].user_id

    def test_admin_can_link_unregistered_participant(self, logged_in_client, setup_match, test_users):
        setup_match.match_teams[0].participants[0].user_id = None
        setup_match.match_teams[0].participants[0].unregistered_name = "GhostPlayer"
        db.session.commit()

        test_users[0].is_admin = True
        db.session.commit()
        participant_id = setup_match.match_teams[0].participants[0].match_participant_id

        response = logged_in_client.post(
            f"/match-participant/{participant_id}/link",
            data={"user_id": test_users[1].user_id}
        )

        assert response.status_code == 302
        participant = db.session.get(MatchParticipant, participant_id)
        assert participant.user_id == test_users[1].user_id
        assert participant.unregistered_name is None

    def test_all_matches_page(self, client, test_users):
        client.post("/login", data={
            "name": "validName1",
            "password": "validPassword"
        })
        response = client.get("/matches")
        assert response.status_code == 200

    def test_all_matches_page_handles_team_without_participants(
        self, logged_in_client, setup_match
    ):
        setup_match.match_teams[0].participants.clear()
        setup_match.match_teams[1].participants.clear()
        db.session.commit()

        response = logged_in_client.get("/matches")

        assert response.status_code == 200
        assert "No players" in response.get_data(as_text=True)

    def test_admin_can_delete_completed_match(
        self, logged_in_client, setup_match, test_users
    ):
        test_users[0].is_admin = True
        setup_match.status = "completed"
        db.session.commit()

        response = logged_in_client.post(
            f"/match/{setup_match.match_id}/delete"
        )

        assert response.status_code == 302
        assert db.session.get(Match, setup_match.match_id) is None

    def test_match_page(self, setup_match, logged_in_client):
        match = setup_match
        match_id = match.match_id
        response = logged_in_client.get(f"/matches/{match_id}")
        assert response.status_code == 200

    def test_add_match_page_invalid_match_id(self, logged_in_client):
        bad_id = 999999
        response = logged_in_client.get(f"/matches/{bad_id}")
        assert response.status_code == 400

    def test_add_match_page(self, client):
        response = client.get("/add-match")
        assert response.status_code == 200

    def test_missing_fields_add_match(self, logged_in_client):
        response = logged_in_client.post("/add-match", data={})
        assert response.status_code == 400

    def test_add_match_first_to_is_int(self, logged_in_client, test_users):
        response = logged_in_client.post("add-match", data={
            "date_match": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M"),
            "status": "ongoing",
            "first_to": "notanumber",
            "description": "Test match",
            "team1_player_1": test_users[0].user_id,
            "team2_player_1": test_users[1].user_id,
        })
        assert response.status_code == 400

    def test_add_match_date_is_valid(self, logged_in_client, test_users):
        response = logged_in_client.post("add-match", data={
            "date_match": "notadate",
            "status": "ongoing",
            "first_to": 3,
            "description": "Test match",
            "team1_player_1": test_users[0].user_id,
            "team2_player_1": test_users[1].user_id,
        })
        assert response.status_code == 400

class TestAddGame:
    def test_admin_can_swap_game_sides(self, logged_in_client, setup_game, test_users):
        test_users[0].is_admin = True
        db.session.commit()
        original_home = setup_game.home_team_id
        original_away = setup_game.away_team_id

        response = logged_in_client.post(
            f"/game/{setup_game.game_id}/swap-sides"
        )

        assert response.status_code == 302
        assert setup_game.home_team_id == original_away
        assert setup_game.away_team_id == original_home
        assert setup_game.score_home_team == 2
        assert setup_game.score_away_team == 4

    def test_add_game_page(self, logged_in_client, setup_match):
        match = setup_match
        match_id = match.match_id
        response = logged_in_client.get(f"/addGame/{match_id}")
        assert response.status_code == 200

    def test_add_game_with_photo(self, logged_in_client, setup_match):
        match = setup_match
        from io import BytesIO
        photo = (BytesIO(b"fake image content"), "test.jpg")

        response = logged_in_client.post(f"/addGame/{match.match_id}", data={
            "winner": "home",
            "home_team_id": match.match_teams[0].match_team_id,
            "away_team_id": match.match_teams[1].match_team_id,
            "first_to": 4,
            "r6map": "Chalet",
            "score1": 5,
            "score2": 3,
            "photo": photo
        }, content_type="multipart/form-data")
        assert response.status_code == 302

    def test_add_game_caches_ocr_results(self, logged_in_client, setup_match, monkeypatch):
        match = setup_match
        from io import BytesIO
        import HelloFlask.routes.matches as matches_route

        calls = []

        def fake_extract(image_path, expected_names):
            calls.append((image_path, expected_names))
            return {"validName1": {"kills": 10}}

        monkeypatch.setattr(matches_route, "extract_game_stats", fake_extract)
        photo = (BytesIO(b"fake image content"), "test.jpg")

        response = logged_in_client.post(f"/addGame/{match.match_id}", data={
            "winner": "home",
            "home_team_id": match.match_teams[0].match_team_id,
            "away_team_id": match.match_teams[1].match_team_id,
            "first_to": 4,
            "r6map": "Chalet",
            "score1": 5,
            "score2": 3,
            "photo": photo
        }, content_type="multipart/form-data")

        assert response.status_code == 302
        assert len(calls) == 1
        game = Game.query.filter_by(match_id=match.match_id).first()
        assert game.ocr_stats_cache == {"validName1": {"kills": 10}}
        assert game.ocr_status == "complete"

    def test_add_game_no_photo(self, logged_in_client, setup_match):
        match = setup_match

        response = logged_in_client.post(f"addGame/{match.match_id}", data={
            "winner": "home",
            "home_team_id": match.match_teams[0].match_team_id,
            "away_team_id": match.match_teams[1].match_team_id,
            "first_to": 4,
            "r6map": "Chalet",
            "score_home_team": 5,
            "score_away_team": 3
        })
        assert response.status_code == 302

    def test_add_game_with_photo_wrong_extension(self, logged_in_client, setup_match):
        match = setup_match
        from io import BytesIO
        photo = (BytesIO(b"fake image content"), "test.xyz")

        response = logged_in_client.post(f"addGame/{match.match_id}", data={
            "winner": "home",
            "home_team_id": match.match_teams[0].match_team_id,
            "away_team_id": match.match_teams[1].match_team_id,
            "first_to": 4,
            "r6map": "Chalet",
            "score_home_team": 5,
            "score_away_team": 3,
            "photo": photo
        }, content_type="multipart/form-data")
        assert response.status_code == 400

    def test_add_game_missing_fields(self, logged_in_client, setup_match):
        match = setup_match
        match_id = match.match_id
        response = logged_in_client.post(f"addGame/{match_id}", data={})
        assert response.status_code == 400

    def test_add_game_match_not_found_post(self, logged_in_client, setup_match):
        bad_id = 99999
        match = setup_match
        response = logged_in_client.post(f"addGame/{bad_id}", data={
            "winner": "home",
            "home_team_id": match.match_teams[0].match_team_id,
            "away_team_id": match.match_teams[1].match_team_id,
            "first_to": 4,
            "r6map": "Chalet",
            "score_home_team": 5,
            "score_away_team": 3,
        })
        assert response.status_code == 404
        assert b"match not found" in response.data

    def test_add_game_match_not_found_get(self, logged_in_client):
        response = logged_in_client.get("/addGame/99999")
        assert response.status_code == 404

    def test_add_game_no_score(self, logged_in_client, setup_match):
        match = setup_match

        response = logged_in_client.post(f"addGame/{match.match_id}", data={
            "winner": "home",
            "home_team_id": match.match_teams[0].match_team_id,
            "away_team_id": match.match_teams[1].match_team_id,
            "first_to": 4,
            "r6map": "Chalet"
        })
        assert response.status_code == 302
        assert b"score missing" in response.data

    def test_add_game_invalid_score(self, logged_in_client, setup_match):
        match = setup_match
        response = logged_in_client.post(f"/addGame/{setup_match.match_id}", data={
            "winner": "home",
            "home_team_id": match.match_teams[0].match_team_id,
            "away_team_id": match.match_teams[1].match_team_id,
            "score1": "abc",  # invalid
            "score2": 4,
        })
        assert response.status_code == 400
        assert b"score invalid" in response.data
    
class EnterStats:
    def test_enter_stats_page(self, logged_in_client, setup_game):
        game = setup_game
        response = logged_in_client.get(f"/enterStats/{game.game_id}")
        assert response.status_code == 200

    def test_enter_stats_page_reuses_cached_ocr(self, logged_in_client, setup_game, monkeypatch):
        setup_game.photo_url = "2/test.jpg"
        setup_game.ocr_stats_cache = {"validName1": {"kills": 10}}
        db.session.commit()

        import HelloFlask.routes.matches as matches_route

        def fail_extract(*args):
            raise AssertionError("OCR should not run when cache exists")

        monkeypatch.setattr(matches_route, "extract_game_stats", fail_extract)
        response = logged_in_client.get(f"/enterStats/{setup_game.game_id}")

        assert response.status_code == 200

    def test_other_player_cannot_update_another_row(self, logged_in_client, setup_game):
        response = logged_in_client.post(f"/enterStats/{setup_game.game_id}", data={
            "away_1_kills": 99
        })
        assert response.status_code == 302
        stat = GameParticipantStats.query.filter_by(game_id=setup_game.game_id).first()
        assert stat is None

    def test_admin_can_lock_stats(self, logged_in_client, setup_game, test_users):
        test_users[0].is_admin = True
        db.session.commit()

        response = logged_in_client.post(
            f"/game/{setup_game.game_id}/toggle-stats-lock"
        )
        assert response.status_code == 302
        assert db.session.get(Game, setup_game.game_id).stats_locked is True

    def test_locked_stats_are_read_only(self, logged_in_client, setup_game):
        setup_game.stats_locked = True
        db.session.commit()

        response = logged_in_client.post(f"/enterStats/{setup_game.game_id}", data={
            "home_1_kills": 99
        })
        assert response.status_code == 403

    def test_positions_use_competition_ranking_for_tied_scores(
        self, logged_in_client, setup_game, test_users
    ):
        test_users[0].is_admin = True
        for index in range(2, 6):
            db.session.add(MatchParticipant(
                match_team_id=setup_game.home_team_id,
                unregistered_name=f"Placeholder {index}"
            ))
        db.session.commit()

        data = {}
        for index, score in enumerate([100, 90, 90, 80, 70], start=1):
            data[f"home_{index}_score"] = score

        response = logged_in_client.post(
            f"/enterStats/{setup_game.game_id}",
            data=data
        )

        assert response.status_code == 302
        stats = GameParticipantStats.query.filter_by(
            game_id=setup_game.game_id
        ).all()
        positions = {stat.score: stat.position for stat in stats
                     if stat.match_participant_id in {
                         participant.match_participant_id
                         for participant in setup_game.home_team.participants
                     }}
        assert positions == {100: 1, 90: 2, 80: 4, 70: 5}

    def test_add_game_match_not_found_get(self, logged_in_client):
        response = logged_in_client.get("/enterStats/99999")
        assert response.status_code == 404

    def test_enter_stats(self, logged_in_client, setup_game):
        response = logged_in_client.post(f"/enterStats/{setup_game.game_id}", data={
            "home_1_kills": 5,
            "home_1_assists": 2,
            "home_1_deaths": 3,
            "home_1_score": 1200,
            "home_1_position": 1,
            "away_1_kills": 3,
            "away_1_assists": 1,
            "away_1_deaths": 5,
            "away_1_score": 800,
            "away_1_position": 3,
        })
        assert response.status_code == 302  # redirects on success

        # verify stats were actually created in DB
        from HelloFlask.models import GameParticipantStats
        stats = GameParticipantStats.query.filter_by(game_id=setup_game.game_id).all()
        assert len(stats) > 0     
        
    def test_update_existing_stats(self, logged_in_client, setup_game, setup_stats):
        game = setup_stats
        response = logged_in_client.post(f"/enterStats/{game.game_id}", data={
            "home_1_kills": 99
        })
        assert response.status_code == 302

        stat = GameParticipantStats.query.filter_by(game_id=setup_game.game_id).first()
        assert stat.kills == 99  # verify it updated, not duplicated

    def test_empty_stats(self, logged_in_client, setup_game):
        # all fields empty -> should succeed with None values
        response = logged_in_client.post(f"/enterStats/{setup_game.game_id}", data={})
        assert response.status_code == 302


#COMPLETE GAME
#reach page
#complete non existant game id
