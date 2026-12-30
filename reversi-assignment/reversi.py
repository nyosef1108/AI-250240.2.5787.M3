"""Reversi game rules (assignment 3, part A)."""

from typing import NamedTuple

SIZE = 8
BLACK = 'X'
WHITE = 'O'
EMPTY = '-'

VICTORY = 10**20
LOSS = -10**20
TIE = 0

DIRECTIONS = [(-1, -1), (-1, 0), (-1, 1),
              (0, -1),           (0, 1),
              (1, -1),  (1, 0),  (1, 1)]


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


def opponent(player):
    """Return the other player."""
    return WHITE if player == BLACK else BLACK


def flipped_discs(state, move):
    """Return the list of opponent discs that state.player flips by playing move."""
    row, col = move
    if state.board[row][col] != EMPTY:
        return []
    rival = opponent(state.player)
    flipped = []
    for d_row, d_col in DIRECTIONS:
        line = []
        r, c = row + d_row, col + d_col
        while 0 <= r < SIZE and 0 <= c < SIZE and state.board[r][c] == rival:
            line.append((r, c))
            r, c = r + d_row, c + d_col
        if 0 <= r < SIZE and 0 <= c < SIZE and state.board[r][c] == state.player:
            flipped.extend(line)
    return flipped


def legal_moves(state):
    """Return the list of (row, col) moves of state.player, sorted by (row, col).

    Return [] when the player has no legal move.
    """
    return [(row, col) for row in range(SIZE) for col in range(SIZE)
            if flipped_discs(state, (row, col))]


def apply_move(state, move):
    """Return a NEW state after the move: place, flip in all directions, switch turn.

    move is (row, col), or None for a pass. A pass only switches the turn.
    Raise ValueError for an illegal move, for a pass when a legal move exists,
    and for a pass in a finished game.
    """
    rival = opponent(state.player)
    if move is None:
        if legal_moves(state):
            raise ValueError('pass is illegal: the player has a legal move')
        after_pass = State(state.board, rival)
        if not legal_moves(after_pass):
            raise ValueError('pass is illegal: the game is over')
        return after_pass

    row, col = move
    if not (0 <= row < SIZE and 0 <= col < SIZE):
        raise ValueError(f'move {move} is outside the board')
    flipped = flipped_discs(state, move)
    if not flipped:
        raise ValueError(f'move {move} is illegal for {state.player}')
    board = [list(line) for line in state.board]
    for r, c in [move] + flipped:
        board[r][c] = state.player
    return State(tuple(tuple(line) for line in board), rival)


def is_game_over(state):
    """Return True only when BOTH players have no legal move."""
    if legal_moves(state):
        return False
    return not legal_moves(State(state.board, opponent(state.player)))


def winner(state):
    """In a finished game return 'X', 'O', or None for a tie.

    Raise ValueError when the game is not finished, so None always means a tie.
    """
    if not is_game_over(state):
        raise ValueError('winner is defined only for a finished game')
    black = sum(row.count(BLACK) for row in state.board)
    white = sum(row.count(WHITE) for row in state.board)
    if black == white:
        return None
    return BLACK if black > white else WHITE


def count_sequences(state, depth):
    """Count the legal move sequences of length exactly depth from state."""
    if depth == 0:
        return 1
    if is_game_over(state):
        return 0
    total = 0
    for move in legal_moves(state) or [None]:
        total += count_sequences(apply_move(state, move), depth - 1)
    return total
