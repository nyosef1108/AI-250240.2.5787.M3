"""Parts D and E: depth-limited Minimax and Alpha-Beta."""

from typing import NamedTuple

from heuristics import my_heuristic, value
from reversi import LOSS, VICTORY, apply_move, is_game_over, legal_moves


class SearchResult(NamedTuple):
    move: tuple     # the chosen move, or None for a forced pass
    value: int      # the value of the root, from the side of the root player
    nodes: int      # every entry to the recursive function, root and leaves included


def minimax_search(state, depth, heuristic=my_heuristic):
    """Part D. Return a SearchResult for state.player.

    The root player p stays fixed. Leaves are valued by value(state, p, heuristic).
    A forced pass is a single child and uses one level of depth.
    """
    raise NotImplementedError('minimax_search')


def order_moves(state, moves):
    """Part E. Return the same moves in a better order, for example corners first."""
    raise NotImplementedError('order_moves')


def alphabeta_search(state, depth, heuristic=my_heuristic, ordering=False):
    """Part E. Same value as minimax_search, with fewer nodes.

    Start with alpha = LOSS - 1 and beta = VICTORY + 1 (integers, not float).
    ordering=False keeps the base (row, col) order; True uses order_moves.
    Detect the end of the game with is_game_over, not by the value.
    """
    raise NotImplementedError('alphabeta_search')
