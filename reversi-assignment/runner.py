"""Plays a list of games and saves every result at once, so a run can be resumed.

Files for a run called NAME, in results/:
  NAME_games.csv      one row per game
  NAME_openings.json  every opening as a board and the player to move
  NAME_meta.json      parameters, seeds, hardware and Python version
"""

import csv
import json
import os
import platform
import random
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

import config
import game as game_module
import heuristics
import reversi
from agents import make_agent

RESULTS = Path(__file__).parent / 'results'
DRAW = 'draw'
FIELDS = ['game_id', 'pair_id', 'opening_id', 'agent_x', 'agent_o', 'winner',
          'winner_agent', 'discs_x', 'discs_o', 'decisions_x', 'decisions_o',
          'seconds_x', 'seconds_o', 'nodes_x', 'nodes_o', 'passes_x', 'passes_o']


def state_to_dict(state):
    return {'board': [''.join(row) for row in state.board], 'player': state.player}


def state_from_dict(data):
    return reversi.State(tuple(tuple(row) for row in data['board']), data['player'])


def cpu_name():
    try:
        for line in Path('/proc/cpuinfo').read_text().splitlines():
            if line.startswith('model name'):
                return line.split(':', 1)[1].strip()
    except OSError:
        pass
    return platform.processor() or platform.machine()


def environment():
    return {'python': platform.python_version(),
            'implementation': platform.python_implementation(),
            'system': f'{platform.system()} {platform.machine()}',
            'cpu': cpu_name(), 'cpu_count': os.cpu_count()}


def play_scheduled_game(item):
    """Play one Game and return its CSV row. Runs in a worker process."""
    seeds = random.Random(f'{config.SEED}/{item.game_id}')   # same game, same seeds
    agent_x = make_agent(item.agent_x, seeds.getrandbits(64))
    agent_o = make_agent(item.agent_o, seeds.getrandbits(64))
    record = game_module.GameRecord()
    result = game_module.play_game(agent_x, agent_o, item.opening, record)
    cells = [cell for row in record.final_state.board for cell in row]
    return {
        'game_id': item.game_id, 'pair_id': item.pair_id, 'opening_id': item.opening_id,
        'agent_x': item.agent_x, 'agent_o': item.agent_o,
        'winner': result or DRAW,
        'winner_agent': {'X': item.agent_x, 'O': item.agent_o}.get(result, DRAW),
        'discs_x': cells.count('X'), 'discs_o': cells.count('O'),
        'decisions_x': record.decisions['X'], 'decisions_o': record.decisions['O'],
        'seconds_x': f"{record.seconds['X']:.6f}", 'seconds_o': f"{record.seconds['O']:.6f}",
        'nodes_x': record.nodes['X'], 'nodes_o': record.nodes['O'],
        'passes_x': record.passes['X'], 'passes_o': record.passes['O'],
    }


def _parameters(schedule):
    """Everything that must stay the same during one run."""
    names = sorted({name for g in schedule for name in (g.agent_x, g.agent_o)})
    openings = {g.opening_id: state_to_dict(g.opening) for g in schedule}
    return {'seed': config.SEED, 'games': len(schedule),
            'opening_plies': config.OPENING_PLIES,
            'weights': heuristics.WEIGHTS,
            'agents': {name: config.AGENTS[name] for name in names}}, openings


def _finished_ids(path):
    """Ids already saved. Drops a last line that was cut in the middle."""
    if not path.exists():
        return set()
    text = path.read_text(encoding='utf-8')
    if text and not text.endswith('\n'):
        path.write_text(text[:text.rfind('\n') + 1], encoding='utf-8')
    with path.open(encoding='utf-8', newline='') as handle:
        return {int(row['game_id']) for row in csv.DictReader(handle)}


def run_schedule(name, schedule, workers=1):
    """Play every game of schedule that is not saved yet."""
    RESULTS.mkdir(exist_ok=True)
    games_path = RESULTS / f'{name}_games.csv'
    meta_path = RESULTS / f'{name}_meta.json'
    openings_path = RESULTS / f'{name}_openings.json'
    parameters, openings = _parameters(schedule)
    parameters = json.loads(json.dumps(parameters))          # as it looks in the file

    done = _finished_ids(games_path)
    if done:
        saved = json.loads(meta_path.read_text(encoding='utf-8'))['parameters']
        saved_openings = json.loads(openings_path.read_text(encoding='utf-8'))
        if saved != parameters or saved_openings != openings:
            raise SystemExit(f'{games_path.name} was started with other parameters or '
                             f'openings. Move the {name}_* files away to start again.')
    meta = {'parameters': parameters, 'environment': environment(), 'workers': workers,
            'started': datetime.now(timezone.utc).isoformat(timespec='seconds')}
    if not done:
        meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding='utf-8')
        openings_path.write_text(json.dumps(openings, indent=1), encoding='utf-8')

    waiting = [g for g in schedule if g.game_id not in done]
    print(f'{name}: {len(done)} games saved, {len(waiting)} to play, {workers} worker(s)')
    start = time.perf_counter()
    is_new = not games_path.exists() or games_path.stat().st_size == 0
    with games_path.open('a', encoding='utf-8', newline='') as handle:
        writer = csv.DictWriter(handle, FIELDS, lineterminator='\n')
        if is_new:
            writer.writeheader()
        for count, row in enumerate(_results(waiting, workers), 1):
            writer.writerow(row)
            handle.flush()
            elapsed = time.perf_counter() - start
            left = elapsed / count * (len(waiting) - count)
            print(f"[{count}/{len(waiting)}] {row['agent_x']} (X) - {row['agent_o']} (O): "
                  f"{row['winner_agent']} | {elapsed:.0f}s passed, about {left:.0f}s left",
                  flush=True)
    return time.perf_counter() - start


def _results(waiting, workers):
    if workers == 1:
        yield from map(play_scheduled_game, waiting)
        return
    with ProcessPoolExecutor(workers) as pool:
        futures = [pool.submit(play_scheduled_game, g) for g in waiting]
        try:
            for future in as_completed(futures):
                yield future.result()
        except BaseException:
            pool.shutdown(cancel_futures=True)
            raise
