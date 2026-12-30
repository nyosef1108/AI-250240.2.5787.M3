"""Part G: the Elo rating."""

import random

from config import ELO_K, ELO_SHUFFLES, ELO_START, SEED


def expected_score(rating_a, rating_b):
    """E_A = 1 / (1 + 10 ** ((R_B - R_A) / 400))."""
    raise NotImplementedError('expected_score')


def update_ratings(rating_a, rating_b, score_a, k=ELO_K):
    """Return the two new ratings. Both use the ratings from before the game."""
    raise NotImplementedError('update_ratings')


def shuffled_ratings(games, agents, repeats=ELO_SHUFFLES, seed=SEED):
    """Shuffle the saved games and rate them again, repeats times.

    games: list of (agent_x, agent_o, score_x) with score_x 1, 0.5 or 0.
    Return a list of repeats dictionaries {agent: final rating}.
    Every repeat starts with all ratings at ELO_START. No game is replayed.
    """
    raise NotImplementedError('shuffled_ratings')
