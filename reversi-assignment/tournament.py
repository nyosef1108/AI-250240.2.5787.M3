"""Part G: balanced openings and the tournament schedule.

Playing the schedule and saving it to disk is done by runner.py.
"""

import random
from typing import NamedTuple

from config import OPENING_PLIES
from reversi import State, apply_move, initial_state, is_game_over, legal_moves


class Game(NamedTuple):
    game_id: int        # 1, 2, 3, ...
    pair_id: int        # 1..28
    opening_id: str     # unique per opening, for example 'p03-o07'
    agent_x: str
    agent_o: str
    opening: State


def random_opening(rng, plies=OPENING_PLIES):
    """Return the state after plies random legal moves from the initial state."""
    raise NotImplementedError('random_opening')


def make_schedule(agents, openings_per_pair, seed):
    """Return the list of Game for all pairs.

    Every pair gets its own openings, and plays each opening twice with the
    agents switched between X and O. The colors on the board do not change.
    """
    raise NotImplementedError('make_schedule')
