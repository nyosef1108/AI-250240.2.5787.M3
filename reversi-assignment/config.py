"""All experiment parameters in one place.

Do not change them in the middle of a run: the runner refuses to continue
a results file that was started with other parameters.
"""

SEED = 2026

# --- Part G: the eight tournament agents ------------------------------------
AGENTS = {
    'Random':       {'type': 'random'},
    'Greedy':       {'type': 'greedy'},
    'Minimax-d2':   {'type': 'minimax', 'depth': 2, 'heuristic': 'own'},
    'AlphaBeta-d2': {'type': 'alphabeta', 'depth': 2, 'heuristic': 'own', 'ordering': True},
    'AlphaBeta-d4': {'type': 'alphabeta', 'depth': 4, 'heuristic': 'own', 'ordering': True},
    'MCTS-50':      {'type': 'mcts', 'iterations': 50, 'c': 1.4},
    'MCTS-200':     {'type': 'mcts', 'iterations': 200, 'c': 1.4},
    'MCTS-500':     {'type': 'mcts', 'iterations': 500, 'c': 1.4},
}
TOURNAMENT_AGENTS = list(AGENTS)      # the 8 names above, fixed order

OPENINGS_PER_PAIR = 10                # each one is played twice: 28 * 20 = 560 games
OPENING_PLIES = 4                     # random legal moves in every opening

ELO_START = 1500
ELO_K = 32
ELO_SHUFFLES = 10

# --- Parts D and E: nodes and time on the same fixed positions --------------
SEARCH_DEPTHS = [2, 3, 4]
POSITION_PLIES = [4, 12, 20, 28, 36, 44]   # how far into the game
POSITIONS_PER_PLY = 5                      # 6 * 5 = 30 positions

# --- Report question 4: heuristic experiment (same depth, rivals, openings) -
AGENTS['AlphaBeta-d2-disc'] = {
    'type': 'alphabeta', 'depth': 2, 'heuristic': 'disc', 'ordering': True}
HEURISTIC_VARIANTS = ['AlphaBeta-d2-disc', 'AlphaBeta-d2']
HEURISTIC_RIVALS = ['Random', 'Greedy', 'MCTS-50', 'MCTS-200']
HEURISTIC_OPENINGS = 10

# --- Report question 4: exploration constant experiment ---------------------
C_VALUES = [0.5, 1.0, 1.4, 2.0]
C_ITERATIONS = 200
C_RIVALS = ['AlphaBeta-d2']
C_OPENINGS = 10
C_VARIANTS = []
for _c in C_VALUES:
    _name = f'MCTS-{C_ITERATIONS}-c{_c}'
    AGENTS[_name] = {'type': 'mcts', 'iterations': C_ITERATIONS, 'c': _c}
    C_VARIANTS.append(_name)
