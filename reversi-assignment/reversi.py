"""Reversi game rules (assignment 3, part A)."""

from typing import NamedTuple

SIZE = 8
BLACK = 'X'
WHITE = 'O'
EMPTY = '-'

VICTORY = 10**20
LOSS = -10**20
TIE = 0


class State(NamedTuple):
    board: tuple    # 8 rows, each row is a tuple of 8 cells
    player: str     # whose turn it is: 'X' or 'O'


def initial_state():
    """Return the opening position, with black to move."""
    board = [[EMPTY] * SIZE for _ in range(SIZE)]
    board[3][3] = board[4][4] = WHITE
    board[3][4] = board[4][3] = BLACK
    return State(tuple(tuple(row) for row in board), BLACK)


def board_to_string(state):
    """Return the board as text, with row and column numbers."""
    lines = ['  ' + ' '.join(str(col) for col in range(SIZE))]
    for row in range(SIZE):
        lines.append(f'{row} ' + ' '.join(state.board[row]))
    lines.append(f'turn: {state.player}')
    return '\n'.join(lines)


# ---------------------------------------------------------------------------
# Part A stubs. Each one is written together, one small step at a time.
# ---------------------------------------------------------------------------

def legal_moves(state):
    """Return the list of (row, col) moves of state.player, sorted by (row, col).

    Return [] when the player has no legal move.
    """
    raise NotImplementedError('legal_moves')


def apply_move(state, move):
    """Return a NEW state after the move: place, flip in all directions, switch turn.

    move is (row, col), or None for a pass. A pass only switches the turn.
    Raise ValueError for an illegal move, for a pass when a legal move exists,
    and for a pass in a finished game.
    """
    raise NotImplementedError('apply_move')


def is_game_over(state):
    """Return True only when BOTH players have no legal move."""
    raise NotImplementedError('is_game_over')


def winner(state):
    """In a finished game return 'X', 'O', or None for a tie."""
    raise NotImplementedError('winner')


def count_sequences(state, depth):
    """Count the legal move sequences of length exactly depth from state."""
    raise NotImplementedError('count_sequences')
