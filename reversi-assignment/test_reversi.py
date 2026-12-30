"""Checks for reversi.py. Run: python3 test_reversi.py"""

from reversi import (BLACK, EMPTY, LOSS, SIZE, VICTORY, WHITE, State,
                     board_to_string, flipped_discs, initial_state, legal_moves)


def make_state(rows, player):
    """rows: {row number: text of that row}; every other row is empty."""
    return State(tuple(tuple(rows.get(r, '').ljust(SIZE, EMPTY))
                       for r in range(SIZE)), player)


def test_initial_state():
    state = initial_state()
    cells = {(r, c): state.board[r][c]
             for r in range(SIZE) for c in range(SIZE)
             if state.board[r][c] != EMPTY}
    assert cells == {(3, 3): WHITE, (4, 4): WHITE,
                     (3, 4): BLACK, (4, 3): BLACK}
    assert len(state.board) == SIZE
    assert all(len(row) == SIZE for row in state.board)
    assert state.player == BLACK


def test_state_cannot_be_changed():
    state = initial_state()
    try:
        state.board[2][3] = BLACK
    except TypeError as error:
        print('blocked:', error)
    else:
        raise AssertionError('the board was changed')


def test_constants_are_exact():
    assert type(VICTORY) is int and type(LOSS) is int
    assert VICTORY + 1 != VICTORY
    assert float(VICTORY) + 1 == float(VICTORY)  # why we avoid float


def test_opening_moves():
    moves = legal_moves(initial_state())
    print('opening moves:', moves)
    assert moves == [(2, 3), (3, 2), (4, 5), (5, 4)]


def test_figure_1():
    state = make_state({3: '---OX---', 4: '---XXX--'}, WHITE)
    print('white moves in figure 1:', legal_moves(state))
    assert legal_moves(state) == [(3, 5), (5, 3), (5, 5)]
    assert flipped_discs(state, (3, 5)) == [(3, 4)]


def test_closing_rules():
    # the row must be closed by our own disc, with no gap and inside the board
    assert flipped_discs(make_state({0: '-OOX'}, BLACK), (0, 0)) == [(0, 1), (0, 2)]
    assert flipped_discs(make_state({0: '-O-X'}, BLACK), (0, 0)) == []
    assert flipped_discs(make_state({0: '-OOOOOOO'}, BLACK), (0, 0)) == []
    assert flipped_discs(make_state({0: '-X'}, BLACK), (0, 0)) == []
    # an occupied cell, and a player with no legal move
    assert flipped_discs(make_state({0: 'XOX'}, BLACK), (0, 0)) == []
    assert legal_moves(make_state({0: 'XO'}, WHITE)) == []


def test_all_eight_directions():
    state = make_state({1: '-X-X-X', 2: '--OOO', 3: '-XO-OX',
                        4: '--OOO', 5: '-X-X-X'}, BLACK)
    assert len(flipped_discs(state, (3, 3))) == 8


if __name__ == '__main__':
    print(board_to_string(initial_state()))
    test_initial_state()
    test_state_cannot_be_changed()
    test_constants_are_exact()
    test_opening_moves()
    test_figure_1()
    test_closing_rules()
    test_all_eight_directions()
    print('all checks passed')
