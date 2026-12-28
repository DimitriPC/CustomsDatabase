import itertools
import math
from itertools import combinations

import trueskill


def find_balanced_teams(players):
    half = len(players) // 2
    best_split = None
    best_diff = float("inf")

    for team1 in combinations(players, half):
        team1_usernames = {player["username"] for player in team1}
        team2 = [
            player
            for player in players
            if player["username"] not in team1_usernames
        ]
        probability = win_probability(team1, team2)
        difference = abs(probability - 0.5)

        if difference < best_diff:
            best_diff = difference
            best_split = {
                "team1": list(team1),
                "team2": team2,
                "probability": probability,
            }

    return best_split


def win_probability(team1, team2):
    delta_mu = sum(player["rating"].mu for player in team1) - sum(
        player["rating"].mu for player in team2
    )
    sum_sigma = sum(
        player["rating"].sigma ** 2
        for player in itertools.chain(team1, team2)
    )
    size = len(team1) + len(team2)
    denominator = math.sqrt(
        size * (trueskill.BETA * trueskill.BETA) + sum_sigma
    )
    environment = trueskill.global_env()
    return environment.cdf(delta_mu / denominator)
