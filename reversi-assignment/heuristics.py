"""Part B: the evaluation function and two heuristics."""

from bitboard import move_bits, to_bits
from reversi import (EMPTY, LOSS, SIZE, TIE, VICTORY, is_game_over, opponent, winner)

# The factors of my_heuristic and their weights. Every factor is a difference:
# the count of player minus the count of the opponent.
#   discs          discs on the board. Small weight: discs turn over all the time.
#   mobility       legal moves on this board. More moves mean more freedom.
#   corners        corners held. A corner can never be turned over.
#   corner_danger  discs next to an EMPTY corner. They help the rival take it,
#                  so the weight is negative.
WEIGHTS = {'discs': 1, 'mobility': 5, 'corners': 50, 'corner_danger': -10}

LAST = SIZE - 1
# Every corner with its three neighbours.
CORNERS = {
    (0, 0): [(0, 1), (1, 0), (1, 1)],
    (0, LAST): [(0, LAST - 1), (1, LAST), (1, LAST - 1)],
    (LAST, 0): [(LAST, 1), (LAST - 1, 0), (LAST - 1, 1)],
    (LAST, LAST): [(LAST, LAST - 1), (LAST - 1, LAST), (LAST - 1, LAST - 1)],
}


def disc_difference(state, player):
    """Heuristic 1: discs of player minus discs of the opponent."""
    own = sum(row.count(player) for row in state.board)
    rival = sum(row.count(opponent(player)) for row in state.board)
    return own - rival


def mobility_difference(state, player):
    """Legal moves of player minus legal moves of the opponent, on the same board."""
    mover, other = to_bits(state)
    difference = move_bits(mover, other).bit_count() - move_bits(other, mover).bit_count()
    return difference if player == state.player else -difference


def corner_differences(state, player):
    """Return the two differences: (corners held, discs next to an empty corner)."""
    sign = {player: 1, opponent(player): -1, EMPTY: 0}
    corners = danger = 0
    for (row, col), neighbours in CORNERS.items():
        if state.board[row][col] == EMPTY:
            danger += sum(sign[state.board[r][c]] for r, c in neighbours)
        else:
            corners += sign[state.board[row][col]]
    return corners, danger


def my_heuristic(state, player):
    """Heuristic 2: a weighted sum of our own factors, using WEIGHTS."""
    corners, danger = corner_differences(state, player)
    return (WEIGHTS['discs'] * disc_difference(state, player)
            + WEIGHTS['mobility'] * mobility_difference(state, player)
            + WEIGHTS['corners'] * corners
            + WEIGHTS['corner_danger'] * danger)


def value(state, player, heuristic=my_heuristic):
    """Return VICTORY / LOSS / TIE in a finished game, from player's side.

    Otherwise return heuristic(state, player), strictly between LOSS and VICTORY.
    """
    if is_game_over(state):
        result = winner(state)
        if result is None:
            return TIE
        return VICTORY if result == player else LOSS
    return heuristic(state, player)


HEURISTICS = {'own': my_heuristic, 'disc': disc_difference}
