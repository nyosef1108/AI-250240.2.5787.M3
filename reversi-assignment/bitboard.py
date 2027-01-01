"""Fast helpers for part F and for mobility: the board as two integers.

The rules are in reversi.py. This file gives the same answers, only faster:
one integer holds the discs of one color, and bit number 8 * row + col is the
square (row, col). Shifting the integer moves all the discs together, so all
the lines in one direction are checked at once and not square by square.
checks.py compares every function here with reversi.py.
"""

FULL = (1 << 64) - 1
NOT_LEFT = 0xFEFEFEFEFEFEFEFE      # every square except column 0
NOT_RIGHT = 0x7F7F7F7F7F7F7F7F     # every square except column 7

# (shift, mask). A disc that leaves one side of the board must not come back on
# the other side. The mask deletes it: moving right can never end in column 0,
# and moving left can never end in column 7.
FORWARD = [(1, NOT_LEFT), (7, NOT_RIGHT), (8, FULL), (9, NOT_LEFT)]
BACKWARD = [(1, NOT_RIGHT), (7, NOT_LEFT), (8, FULL), (9, NOT_RIGHT)]

ONLY_X = str.maketrans('XO-', '100')
ONLY_O = str.maketrans('XO-', '010')


def to_bits(state):
    """Return (own, rival): the discs of the player to move and of the opponent."""
    cells = ''.join(map(''.join, state.board))[::-1]     # int() reads the top bit first
    black, white = int(cells.translate(ONLY_X), 2), int(cells.translate(ONLY_O), 2)
    return (black, white) if state.player == 'X' else (white, black)


def move_bits(own, rival):
    """Return an integer with one bit for every legal move of own."""
    empty = ~(own | rival) & FULL
    found = 0
    for shift, mask in FORWARD:
        allowed = rival & mask
        line = (own << shift) & allowed              # rival discs next to our discs
        for _ in range(5):                           # a line has at most 6 rival discs
            line |= (line << shift) & allowed
        found |= (line << shift) & mask
    for shift, mask in BACKWARD:
        allowed = rival & mask
        line = (own >> shift) & allowed
        for _ in range(5):
            line |= (line >> shift) & allowed
        found |= (line >> shift) & mask
    return found & empty


def flip_bits(own, rival, move):
    """Return the rival discs that turn over when own plays the single bit move."""
    flipped = 0
    for shift, mask in FORWARD:
        line, square = 0, (move << shift) & mask
        while square & rival:
            line |= square
            square = (square << shift) & mask
        if square & own:                             # the line is closed by our disc
            flipped |= line
    for shift, mask in BACKWARD:
        line, square = 0, (move >> shift) & mask
        while square & rival:
            line |= square
            square = (square >> shift) & mask
        if square & own:
            flipped |= line
    return flipped


def random_playout(state, rng):
    """Play uniformly random legal moves to the end. Return 'X', 'O' or None (tie)."""
    own, rival = to_bits(state)
    player, other = state.player, 'O' if state.player == 'X' else 'X'
    passed = False
    while True:
        moves = move_bits(own, rival)
        if moves:
            passed = False
            for _ in range(rng.randrange(moves.bit_count())):
                moves &= moves - 1                   # delete the lowest move
            move = moves & -moves                    # keep only the lowest move
            flipped = flip_bits(own, rival, move)
            own, rival = own | move | flipped, rival & ~flipped
        elif passed:                                 # nobody can move: the end
            break
        else:
            passed = True                            # a forced pass
        own, rival, player, other = rival, own, other, player
    difference = own.bit_count() - rival.bit_count()
    return None if difference == 0 else player if difference > 0 else other
