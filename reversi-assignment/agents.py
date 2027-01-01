"""The agents. Every agent has choose_move(state) and last_nodes.

Random and Greedy are part C. The search agents only call the functions
of search.py (parts D, E) and mcts.py (part F).
"""

import random

import config
import mcts
import search
from heuristics import HEURISTICS
from reversi import flipped_discs, legal_moves


class RandomAgent:
    last_nodes = 0

    def __init__(self, seed=None):
        self.rng = random.Random(seed)

    def choose_move(self, state):
        """Return a uniformly random legal move, or None if there is none."""
        moves = legal_moves(state)
        return self.rng.choice(moves) if moves else None


class GreedyAgent:
    last_nodes = 0

    def choose_move(self, state):
        """Return the move that flips the most discs (the new disc not counted).

        Tie: the first move in (row, col) order. max() keeps the first maximum,
        and legal_moves is sorted. Return None if there is no legal move.
        """
        return max(legal_moves(state), default=None,
                   key=lambda move: len(flipped_discs(state, move)))


class MinimaxAgent:
    def __init__(self, depth, heuristic):
        self.depth = depth
        self.heuristic = heuristic
        self.last_nodes = 0

    def choose_move(self, state):
        result = search.minimax_search(state, self.depth, self.heuristic)
        self.last_nodes = result.nodes
        return result.move


class AlphaBetaAgent:
    def __init__(self, depth, heuristic, ordering=True):
        self.depth = depth
        self.heuristic = heuristic
        self.ordering = ordering
        self.last_nodes = 0

    def choose_move(self, state):
        result = search.alphabeta_search(state, self.depth, self.heuristic, self.ordering)
        self.last_nodes = result.nodes
        return result.move


class MCTSAgent:
    last_nodes = 0      # MCTS is measured in iterations, not in search nodes

    def __init__(self, iterations, c, seed=None):
        self.iterations = iterations
        self.c = c
        self.rng = random.Random(seed)

    def choose_move(self, state):
        return mcts.mcts_search(state, self.iterations, self.c, self.rng).move


def make_agent(name, seed=None):
    """Build a new agent from its name in config.AGENTS."""
    spec = config.AGENTS[name]
    kind = spec['type']
    if kind == 'random':
        return RandomAgent(seed)
    if kind == 'greedy':
        return GreedyAgent()
    if kind == 'mcts':
        return MCTSAgent(spec['iterations'], spec['c'], seed)
    heuristic = HEURISTICS[spec['heuristic']]
    if kind == 'minimax':
        return MinimaxAgent(spec['depth'], heuristic)
    if kind == 'alphabeta':
        return AlphaBetaAgent(spec['depth'], heuristic, spec['ordering'])
    raise ValueError(f'unknown agent type: {kind}')
