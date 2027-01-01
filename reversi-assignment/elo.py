"""Part G: the Elo rating."""

import random

from config import ELO_K, ELO_SHUFFLES, ELO_START, SEED


def expected_score(rating_a, rating_b):
    """E_A = 1 / (1 + 10 ** ((R_B - R_A) / 400))."""
    return 1 / (1 + 10 ** ((rating_b - rating_a) / 400))


def update_ratings(rating_a, rating_b, score_a, k=ELO_K):
    """Return the two new ratings. Both use the ratings from before the game."""
    change_a = k * (score_a - expected_score(rating_a, rating_b))
    change_b = k * ((1 - score_a) - expected_score(rating_b, rating_a))
    return rating_a + change_a, rating_b + change_b


def shuffled_ratings(games, agents, repeats=ELO_SHUFFLES, seed=SEED):
    """Shuffle the saved games and rate them again, repeats times.

    games: list of (agent_x, agent_o, score_x) with score_x 1, 0.5 or 0.
    Return a list of repeats dictionaries {agent: final rating}.
    Every repeat starts with all ratings at ELO_START. No game is replayed.
    """
    rng = random.Random(seed)
    results = []
    for _ in range(repeats):
        order = list(games)                          # a copy: the input is not changed
        rng.shuffle(order)
        ratings = dict.fromkeys(agents, ELO_START)
        for agent_x, agent_o, score_x in order:
            ratings[agent_x], ratings[agent_o] = update_ratings(
                ratings[agent_x], ratings[agent_o], score_x)
        results.append(ratings)
    return results
