"""Checks for reversi.py. Run: python3 test_reversi.py"""

import random

from reversi import (BLACK, EMPTY, LOSS, SIZE, VICTORY, WHITE, State,
                     apply_move, board_to_string, count_sequences,
                     flipped_discs, initial_state, is_game_over, legal_moves,
                     winner)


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


def test_apply_move():
    start = initial_state()
    after = apply_move(start, (4, 5))
    print('after black plays (4, 5):')
    print(board_to_string(after))
    assert after == make_state({3: '---OX---', 4: '---XXX--'}, WHITE)
    assert start == initial_state()     # the input did not change


def test_pass():
    before = make_state({0: 'XO'}, WHITE)       # white is stuck, black is not
    after = apply_move(before, None)
    assert after.board == before.board and after.player == BLACK


def test_illegal_moves():
    cases = [('illegal cell', initial_state(), (0, 0)),
             ('occupied cell', initial_state(), (3, 3)),
             ('outside the board', initial_state(), (-1, 0)),
             ('pass with a legal move', initial_state(), None),
             ('pass in a finished game', make_state({0: 'XX'}, WHITE), None)]
    for name, state, move in cases:
        try:
            apply_move(state, move)
        except ValueError as error:
            print(f'{name}: {error}')
        else:
            raise AssertionError(f'{name} was accepted')


def test_is_game_over():
    assert not is_game_over(initial_state())
    assert not is_game_over(make_state({0: 'XO'}, WHITE))   # only white is stuck
    assert is_game_over(make_state({0: 'XX'}, WHITE))       # both are stuck


def test_winner():
    assert winner(make_state({0: 'XX'}, WHITE)) == BLACK
    assert winner(make_state({0: 'OO'}, WHITE)) == WHITE
    assert winner(make_state({0: 'X', 7: '-------O'}, BLACK)) is None
    try:
        winner(initial_state())
    except ValueError as error:
        print('winner at the start:', error)
    else:
        raise AssertionError('winner accepted an unfinished game')


def test_count_sequences():
    for depth, expected in ((1, 4), (2, 12), (3, 56), (4, 244), (5, 1396)):
        found = count_sequences(initial_state(), depth)
        print(f'depth {depth}: expected {expected}, found {found}')
        assert found == expected
    stuck = make_state({0: 'XO'}, WHITE)
    assert count_sequences(stuck, 1) == 1       # the pass is one move
    assert count_sequences(stuck, 2) == 1       # pass, then (0, 2)
    assert count_sequences(stuck, 3) == 0       # the game ends after two moves


def test_random_games():
    rng = random.Random(0)
    results = {BLACK: 0, WHITE: 0, None: 0}
    passes = 0
    for _ in range(200):
        state = initial_state()
        while not is_game_over(state):
            moves = legal_moves(state)
            passes += not moves
            state = apply_move(state, rng.choice(moves) if moves else None)
        results[winner(state)] += 1
    print(f'200 random games: {results}, passes: {passes}')
    assert sum(results.values()) == 200 and passes > 0


if __name__ == '__main__':
    print(board_to_string(initial_state()))
    test_initial_state()
    test_state_cannot_be_changed()
    test_constants_are_exact()
    test_opening_moves()
    test_figure_1()
    test_closing_rules()
    test_all_eight_directions()
    test_apply_move()
    test_pass()
    test_illegal_moves()
    test_is_game_over()
    test_winner()
    test_count_sequences()
    test_random_games()
    print('all checks passed')
