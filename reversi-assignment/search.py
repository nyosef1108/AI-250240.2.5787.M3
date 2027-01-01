"""Parts D and E: depth-limited Minimax and Alpha-Beta."""

from typing import NamedTuple

from heuristics import CORNERS, my_heuristic, value
from reversi import EMPTY, LOSS, SIZE, VICTORY, apply_move, is_game_over, legal_moves


class SearchResult(NamedTuple):
    move: tuple     # the chosen move, or None for a forced pass
    value: int      # the value of the root, from the side of the root player
    nodes: int      # every entry to the recursive function, root and leaves included


def minimax_search(state, depth, heuristic=my_heuristic):
    """Part D. Return a SearchResult for state.player.

    The root player p stays fixed. Leaves are valued by value(state, p, heuristic).
    A forced pass is a single child and uses one level of depth.
    Tie: the first best move in (row, col) order is chosen.
    """
    if depth < 1:
        raise ValueError('depth must be at least 1')
    player = state.player
    nodes = 0

    def visit(node, left):
        """Return (value, best move) of node, with left levels still to search."""
        nonlocal nodes
        nodes += 1
        if left == 0 or is_game_over(node):
            return value(node, player, heuristic), None
        maximizing = node.player == player
        best, best_move = None, None
        for move in legal_moves(node) or [None]:
            found, _ = visit(apply_move(node, move), left - 1)
            if best is None or (found > best if maximizing else found < best):
                best, best_move = found, move
        return best, best_move

    best, move = visit(state, depth)
    return SearchResult(move, best, nodes)


def order_moves(state, moves):
    """Part E. Return the same moves in a better order.

    Order: corners, other edge squares, inner squares, and last the squares next
    to an empty corner. Inside each group the (row, col) order is kept.
    """
    risky = {square for (row, col), neighbours in CORNERS.items()
             if state.board[row][col] == EMPTY for square in neighbours}

    def group(move):
        if move in CORNERS:
            return 0
        if move in risky:
            return 3
        on_edge = move[0] in (0, SIZE - 1) or move[1] in (0, SIZE - 1)
        return 1 if on_edge else 2

    return sorted(moves, key=group)      # sorted keeps the order of equal keys


def alphabeta_search(state, depth, heuristic=my_heuristic, ordering=False):
    """Part E. Same value as minimax_search, with fewer nodes.

    Start with alpha = LOSS - 1 and beta = VICTORY + 1 (integers, not float).
    ordering=False keeps the base (row, col) order; True uses order_moves.
    Detect the end of the game with is_game_over, not by the value.
    Tie: the first best move in the order of the search is chosen. A later move
    must be strictly better, because after pruning its value is only a bound.
    """
    if depth < 1:
        raise ValueError('depth must be at least 1')
    player = state.player
    nodes = 0

    def visit(node, left, alpha, beta):
        """Return (value, best move). alpha and beta: what MAX and MIN already have."""
        nonlocal nodes
        nodes += 1
        if left == 0 or is_game_over(node):
            return value(node, player, heuristic), None
        moves = legal_moves(node) or [None]
        if ordering and len(moves) > 1:
            moves = order_moves(node, moves)
        best_move = None
        if node.player == player:                    # MAX
            best = LOSS - 1
            for move in moves:
                found, _ = visit(apply_move(node, move), left - 1, alpha, beta)
                if found > best:
                    best, best_move = found, move
                alpha = max(alpha, best)
                if alpha >= beta:                    # MIN above will not come here
                    break
        else:                                        # MIN
            best = VICTORY + 1
            for move in moves:
                found, _ = visit(apply_move(node, move), left - 1, alpha, beta)
                if found < best:
                    best, best_move = found, move
                beta = min(beta, best)
                if alpha >= beta:                    # MAX above will not come here
                    break
        return best, best_move

    best, move = visit(state, depth, LOSS - 1, VICTORY + 1)
    return SearchResult(move, best, nodes)
