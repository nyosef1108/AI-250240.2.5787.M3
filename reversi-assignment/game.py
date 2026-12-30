"""Part C: the game manager."""

from dataclasses import dataclass, field

from reversi import apply_move, initial_state, is_game_over, legal_moves, winner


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
    raise NotImplementedError('play_game')
