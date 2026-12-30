"""Part B: the evaluation function and two heuristics."""

from reversi import LOSS, TIE, VICTORY, is_game_over, legal_moves, winner

# The factors of my_heuristic and their weights, for example {'corners': 25}.
# We choose them together in part B. The report prints this dictionary.
WEIGHTS = {}


def disc_difference(state, player):
    """Heuristic 1: discs of player minus discs of the opponent."""
    raise NotImplementedError('disc_difference')


def my_heuristic(state, player):
    """Heuristic 2: a weighted sum of our own factors, using WEIGHTS."""
    raise NotImplementedError('my_heuristic')


def value(state, player, heuristic=my_heuristic):
    """Return VICTORY / LOSS / TIE in a finished game, from player's side.

    Otherwise return heuristic(state, player), strictly between LOSS and VICTORY.
    """
    raise NotImplementedError('value')


HEURISTICS = {'own': my_heuristic, 'disc': disc_difference}
