"""Part F: Monte Carlo Tree Search with UCT."""

import math
from dataclasses import dataclass, field
from typing import NamedTuple

from reversi import apply_move, is_game_over, legal_moves, winner


@dataclass
class Node:
    """One node of the search tree."""
    state: object
    parent: object = None
    move: tuple = None                             # the move that led here
    children: list = field(default_factory=list)
    untried: list = field(default_factory=list)    # moves without a child yet
    visits: int = 0                                # n
    wins: float = 0.0                              # w, from the side of who moved here


class MCTSResult(NamedTuple):
    move: tuple     # the root child with the most visits
    stats: dict     # {move: (visits, wins)} for every child of the root


def uct_score(wins, visits, parent_visits, c):
    """w/n + c * sqrt(ln N / n). An unvisited child gets math.inf."""
    raise NotImplementedError('uct_score')


def select(node, c):
    """Step 1: go down by uct_score while the node is fully expanded."""
    raise NotImplementedError('select')


def expand(node, rng):
    """Step 2: add at most one new child and return the node to simulate from."""
    raise NotImplementedError('expand')


def simulate(state, rng):
    """Step 3: random legal moves to the end. Return 'X', 'O' or None."""
    raise NotImplementedError('simulate')


def backpropagate(node, result):
    """Step 4: visits += 1, and wins += 1 / 0.5 / 0 for the player who moved here."""
    raise NotImplementedError('backpropagate')


def mcts_search(state, iterations, c, rng):
    """Run the four steps iterations times and return an MCTSResult.

    Document here how a tie in the number of visits is broken.
    """
    raise NotImplementedError('mcts_search')
