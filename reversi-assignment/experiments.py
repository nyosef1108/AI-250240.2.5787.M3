"""Runs the experiments of the report. Each command writes files to results/.

    python experiments.py sequences     part A: count_sequences, depths 1-5
    python experiments.py nodes         parts D, E: nodes and time per decision
    python experiments.py trial         56 games and a time estimate
    python experiments.py tournament    the full 560 games
    python experiments.py heuristic     question 4: disc difference or our heuristic
    python experiments.py mcts-c        question 4: the exploration constant

A stopped game run continues from the last saved game. --workers N plays N games
at the same time: faster, but measured times can grow a little.
"""

import argparse
import csv
import json
import random
import time

import config
import heuristics
import reversi
import runner
import search
import tournament

EXPECTED_SEQUENCES = {1: 4, 2: 12, 3: 56, 4: 244, 5: 1396}
ALGORITHMS = {
    'Minimax': lambda s, d, h: search.minimax_search(s, d, h),
    'Alpha-Beta': lambda s, d, h: search.alphabeta_search(s, d, h, False),
    'Alpha-Beta + ordering': lambda s, d, h: search.alphabeta_search(s, d, h, True),
}


def write_rows(name, rows):
    runner.RESULTS.mkdir(exist_ok=True)
    path = runner.RESULTS / name
    with path.open('w', encoding='utf-8', newline='') as handle:
        writer = csv.DictWriter(handle, list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    print('saved', path)


def run_sequences():
    rows = []
    for depth, expected in EXPECTED_SEQUENCES.items():
        found = reversi.count_sequences(reversi.initial_state(), depth)
        rows.append({'depth': depth, 'expected': expected, 'found': found,
                     'match': found == expected})
    write_rows('sequences.csv', rows)


def sample_positions(seed=config.SEED):
    """Fixed positions from random games, where the player has a legal move."""
    rng = random.Random(f'{seed}/positions')
    positions = []
    for plies in config.POSITION_PLIES:
        found = 0
        while found < config.POSITIONS_PER_PLY:
            state = reversi.initial_state()
            for _ in range(plies):
                if reversi.is_game_over(state):
                    break
                moves = reversi.legal_moves(state)
                state = reversi.apply_move(state, rng.choice(moves) if moves else None)
            if reversi.legal_moves(state):
                positions.append((plies, state))
                found += 1
    return positions


def run_nodes():
    rows = []
    positions = sample_positions()
    for number, (plies, state) in enumerate(positions, 1):
        for depth in config.SEARCH_DEPTHS:
            for algorithm, run in ALGORITHMS.items():
                start = time.perf_counter()
                result = run(state, depth, heuristics.my_heuristic)
                seconds = time.perf_counter() - start
                rows.append({
                    'position_id': number, 'plies': plies,
                    'board': '/'.join(''.join(row) for row in state.board),
                    'player': state.player, 'algorithm': algorithm, 'depth': depth,
                    'nodes': result.nodes, 'seconds': f'{seconds:.6f}',
                    'value': result.value, 'move': result.move})
        print(f'position {number}/{len(positions)}', flush=True)
    write_rows('nodes.csv', rows)
    meta = {'parameters': {'seed': config.SEED, 'weights': heuristics.WEIGHTS,
                           'depths': config.SEARCH_DEPTHS,
                           'position_plies': config.POSITION_PLIES,
                           'positions_per_ply': config.POSITIONS_PER_PLY},
            'environment': runner.environment()}
    (runner.RESULTS / 'nodes_meta.json').write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding='utf-8')


def matched_schedule(variants, rivals, openings, seed):
    """Every variant meets every rival on exactly the same openings, in both colors."""
    rng = random.Random(seed)
    states = [tournament.random_opening(rng) for _ in range(openings)]
    schedule = []
    pairs = [(variant, rival) for variant in variants for rival in rivals]
    for pair_id, (variant, rival) in enumerate(pairs, 1):
        for number, state in enumerate(states, 1):
            for agent_x, agent_o in ((variant, rival), (rival, variant)):
                schedule.append(tournament.Game(len(schedule) + 1, pair_id, f'o{number:02d}',
                                                agent_x, agent_o, state))
    return schedule


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('command', choices=['sequences', 'nodes', 'trial', 'tournament',
                                            'heuristic', 'mcts-c'])
    parser.add_argument('--workers', type=int, default=1)
    args = parser.parse_args()

    if args.command == 'sequences':
        run_sequences()
    elif args.command == 'nodes':
        run_nodes()
    elif args.command in ('trial', 'tournament'):
        openings = 1 if args.command == 'trial' else config.OPENINGS_PER_PAIR
        schedule = tournament.make_schedule(config.TOURNAMENT_AGENTS, openings, config.SEED)
        seconds = runner.run_schedule(args.command, schedule, args.workers)
        if args.command == 'trial':
            print(f'trial time: {seconds / 60:.1f} minutes. Estimate for the full tournament: '
                  f'{seconds * config.OPENINGS_PER_PAIR / 3600:.1f} hours '
                  f'(only valid if all 56 games were played now)')
    elif args.command == 'heuristic':
        runner.run_schedule('heuristic', matched_schedule(
            config.HEURISTIC_VARIANTS, config.HEURISTIC_RIVALS,
            config.HEURISTIC_OPENINGS, config.SEED), args.workers)
    else:
        runner.run_schedule('mcts_c', matched_schedule(
            config.C_VARIANTS, config.C_RIVALS, config.C_OPENINGS, config.SEED), args.workers)


if __name__ == '__main__':
    try:
        main()
    except NotImplementedError as error:
        raise SystemExit(f'Not written yet: {error}. See the matching part in the app.')
