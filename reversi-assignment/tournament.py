"""Part G: balanced openings and the tournament schedule.

Playing the schedule and saving it to disk is done by runner.py.
"""

import random
from itertools import combinations
from typing import NamedTuple

from config import OPENING_PLIES
from reversi import State, apply_move, initial_state, legal_moves


class Game(NamedTuple):
    game_id: int        # 1, 2, 3, ...
    pair_id: int        # 1..28
    opening_id: str     # unique per opening, for example 'p03-o07'
    agent_x: str
    agent_o: str
    opening: State


def random_opening(rng, plies=OPENING_PLIES):
    """Return the state after plies random legal moves from the initial state.

    With the 4 plies of the assignment the game can never end or need a pass.
    """
    state = initial_state()
    for _ in range(plies):
        state = apply_move(state, rng.choice(legal_moves(state)))
    return state


def distinct_openings(rng, count):
    """Return count random openings, all different.

    Two agents without randomness would play the same game again on a repeated
    opening, so a repeated opening is drawn again.
    """
    openings = []
    while len(openings) < count:
        opening = random_opening(rng)
        if opening not in openings:
            openings.append(opening)
    return openings


def make_schedule(agents, openings_per_pair, seed):
    """Return the list of Game for all pairs.

    Every pair gets its own openings, and plays each opening twice with the
    agents switched between X and O. The colors on the board do not change.
    """
    rng = random.Random(seed)
    schedule = []
    for pair_id, (first, second) in enumerate(combinations(agents, 2), 1):
        for number, opening in enumerate(distinct_openings(rng, openings_per_pair), 1):
            for agent_x, agent_o in ((first, second), (second, first)):
                schedule.append(Game(len(schedule) + 1, pair_id, f'p{pair_id:02d}-o{number:02d}',
                                     agent_x, agent_o, opening))
    return schedule
