"""Checks for heuristics.py. Run: python3 test_heuristics.py"""

from checks import make_state, random_states
from heuristics import (WEIGHTS, corner_differences, disc_difference, mobility_difference,
                        my_heuristic, value)
from reversi import (LOSS, VICTORY, State, apply_move, board_to_string, initial_state,
                     legal_moves)


def test_disc_difference():
    start = initial_state()
    after = apply_move(start, (4, 5))
    print(board_to_string(after))
    for name, state, black, white in (('start', start, 0, 0),
                                      ('after (4, 5)', after, 3, -3)):
        found = disc_difference(state, 'X'), disc_difference(state, 'O')
        print(f'{name}: X {found[0]}, O {found[1]}')
        assert found == (black, white)
    # the answer depends on player, not on whose turn it is
    assert after.player == 'O' and disc_difference(after, 'X') == 3


def test_corners():
    # X holds the corner (0, 0). O stands on (1, 6), next to the empty corner (0, 7).
    state = make_state(['X-------', '------O-'], 'X')
    assert corner_differences(state, 'X') == (1, -1)
    assert corner_differences(state, 'O') == (-1, 1)


def test_mobility():
    for state in random_states(30, seed=9):
        x_moves = len(legal_moves(State(state.board, 'X')))
        o_moves = len(legal_moves(State(state.board, 'O')))
        assert mobility_difference(state, 'X') == x_moves - o_moves
        assert mobility_difference(state, 'O') == o_moves - x_moves


def test_my_heuristic():
    # after (4, 5): discs 4 - 1, moves 3 - 3, no corners
    after = apply_move(initial_state(), (4, 5))
    assert my_heuristic(after, 'X') == 3 * WEIGHTS['discs']
    for state in random_states(30, seed=10):
        assert my_heuristic(state, 'X') == -my_heuristic(state, 'O')
        found = value(state, 'X')
        assert type(found) is int and LOSS < found < VICTORY


if __name__ == '__main__':
    test_disc_difference()
    test_corners()
    test_mobility()
    test_my_heuristic()
    print('all checks passed')
