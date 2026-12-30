"""Checks for reversi.py. Run: python3 test_reversi.py"""

from reversi import (BLACK, EMPTY, LOSS, SIZE, VICTORY, WHITE,
                     board_to_string, initial_state)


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


if __name__ == '__main__':
    print(board_to_string(initial_state()))
    test_initial_state()
    test_state_cannot_be_changed()
    test_constants_are_exact()
    print('all checks passed')
