"""Part F: Monte Carlo Tree Search with UCT."""

import math
from dataclasses import dataclass, field
from typing import NamedTuple

from bitboard import random_playout
from reversi import apply_move, is_game_over, legal_moves, opponent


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


def make_node(state, parent=None, move=None):
    """Return a new node. A finished game has no untried moves, a pass is [None]."""
    untried = [] if is_game_over(state) else legal_moves(state) or [None]
    return Node(state, parent, move, untried=untried)


class MCTSResult(NamedTuple):
    move: tuple     # the root child with the most visits
    stats: dict     # {move: (visits, wins)} for every child of the root


def uct_score(wins, visits, parent_visits, c):
    """w/n + c * sqrt(ln N / n). An unvisited child gets math.inf."""
    if visits == 0:
        return math.inf
    return wins / visits + c * math.sqrt(math.log(parent_visits) / visits)


def select(node, c):
    """Step 1: go down by uct_score while the node is fully expanded.

    Stops at a node with an untried move, or at a finished game (no children).
    """
    while not node.untried and node.children:
        parent = node
        node = max(parent.children,
                   key=lambda child: uct_score(child.wins, child.visits, parent.visits, c))
    return node


def expand(node, rng):
    """Step 2: add at most one new child and return the node to simulate from.

    The new move is drawn at random from the untried moves. A finished game has
    no untried moves, so the node itself is returned.
    """
    if not node.untried:
        return node
    move = node.untried.pop(rng.randrange(len(node.untried)))
    child = make_node(apply_move(node.state, move), node, move)
    node.children.append(child)
    return child


def simulate(state, rng):
    """Step 3: random legal moves to the end. Return 'X', 'O' or None.

    For a finished game this is simply its result. The loop is in bitboard.py,
    because almost all the time of MCTS is spent here.
    """
    return random_playout(state, rng)


def backpropagate(node, result):
    """Step 4: visits += 1, and wins += 1 / 0.5 / 0 for the player who moved here."""
    while node is not None:
        node.visits += 1
        mover = opponent(node.state.player)          # also after a pass
        if result is None:
            node.wins += 0.5
        elif result == mover:
            node.wins += 1
        node = node.parent


def mcts_search(state, iterations, c, rng):
    """Run the four steps iterations times and return an MCTSResult.

    Tie in the number of visits: the higher mean reward w/n, and if it is equal
    too, the first move in (row, col) order. A finished game gives move None.
    """
    root = make_node(state)
    if not root.untried:
        return MCTSResult(None, {})
    for _ in range(iterations):
        leaf = expand(select(root, c), rng)
        backpropagate(leaf, simulate(leaf.state, rng))
    children = sorted(root.children, key=lambda child: child.move or (0, 0))
    best = max(children, key=lambda child: (child.visits, child.wins / child.visits))
    return MCTSResult(best.move, {child.move: (child.visits, child.wins) for child in children})
