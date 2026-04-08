from math import exp
from HelloFlask.models import *
import trueskill

def test_no_data_maketeams(client):
    res = client.post("/api/maketeams", json={})
    assert res.status_code == 400

def test_empty_players_maketeams(client):
    res = client.post("/api/maketeams", json={"players": []})
    assert res.status_code == 400

def test_not_enough_players_maketeams(client):
    res = client.post("/api/maketeams", json={"players": ["alice"]})
    assert res.status_code == 400

def test_maketeams(client, db_session):
    users = [
        User(username="alice", real_name="Alice Smith", mu=42.0, sigma=1.5),
        User(username="mike",  real_name="Mike Jones",  mu=35.5, sigma=2.1),
        User(username="bob",   real_name="Bob Brown",   mu=28.0, sigma=5.8),
        User(username="joe",   real_name="Joe White",   mu=20.0, sigma=7.3),
    ]
    db.session.add_all(users)
    db.session.commit()

    res = client.post("/api/maketeams", json={
        "players": ["alice", "mike", "bob", "joe"]
    })
    
    assert res.status_code == 200
    data = res.get_json()
    teamA = set(data["teamA"])
    teamB = set(data["teamB"])
    expected_team = {"alice", "joe"}
    assert teamA == expected_team or teamB == expected_team

        
    

