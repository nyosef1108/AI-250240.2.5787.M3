"""Part C: the game manager."""

import time
from dataclasses import dataclass, field

from reversi import State, apply_move, initial_state, is_game_over, legal_moves, winner


def _per_color(zero):
    return field(default_factory=lambda: {'X': zero, 'O': zero})


@dataclass
class GameRecord:
    """Statistics of one game. play_game fills it when it receives one."""
    final_state: object = None
    decisions: dict = _per_color(0)    # choose_move calls that had a legal move
    seconds: dict = _per_color(0.0)    # total time of those calls only
    nodes: dict = _per_color(0)        # total agent.last_nodes of those calls
    passes: dict = _per_color(0)       # forced passes


def play_game(agent_x, agent_o, state=None, record=None):
    """Play one full game and return 'X', 'O', or None for a tie.

    state: starting position; None means initial_state().
    record: optional GameRecord to fill (see the fields above).

    The manager checks the end of the game and the legality of every move,
    gives the agent a copy of the state and performs forced passes.
    An illegal move raises ValueError. It is never replaced by another move.
    """
    state = initial_state() if state is None else state
    record = GameRecord() if record is None else record
    agents = {'X': agent_x, 'O': agent_o}
    while not is_game_over(state):
        player = state.player
        moves = legal_moves(state)
        if not moves:
            record.passes[player] += 1
            state = apply_move(state, None)
            continue
        agent = agents[player]
        copy = State(state.board, player)      # the board is a tuple: it cannot change
        start = time.perf_counter()
        move = agent.choose_move(copy)
        record.seconds[player] += time.perf_counter() - start
        record.decisions[player] += 1
        record.nodes[player] += agent.last_nodes
        if move not in moves:
            raise ValueError(f'{type(agent).__name__} ({player}) returned an illegal move: {move}')
        state = apply_move(state, move)
    record.final_state = state
    return winner(state)
