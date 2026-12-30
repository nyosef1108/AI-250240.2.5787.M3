"""Turns the saved result files into the tables of the report.

Nothing here invents a number: without a results file, MissingResults is raised.
"""

import json

import pandas as pd

import config
import elo
from runner import DRAW, RESULTS


class MissingResults(Exception):
    def __init__(self, filename, command):
        super().__init__(filename)
        self.filename = filename
        self.command = f'python experiments.py {command}'


def load_games(name, command, expected=None):
    """Load NAME_games.csv. expected: how many games a full run has."""
    path = RESULTS / f'{name}_games.csv'
    if not path.exists():
        raise MissingResults(path.name, command)
    games = pd.read_csv(path)
    if games.empty or (expected and len(games) != expected):
        raise MissingResults(f'{path.name} (נשמרו {len(games)} מתוך {expected} משחקים)', command)
    return games


def load_tournament():
    pairs = len(config.TOURNAMENT_AGENTS) * (len(config.TOURNAMENT_AGENTS) - 1) // 2
    return load_games('tournament', 'tournament', pairs * config.OPENINGS_PER_PAIR * 2)


def load_heuristic():
    return load_games('heuristic', 'heuristic', len(config.HEURISTIC_VARIANTS)
                      * len(config.HEURISTIC_RIVALS) * config.HEURISTIC_OPENINGS * 2)


def load_mcts_c():
    return load_games('mcts_c', 'mcts-c',
                      len(config.C_VARIANTS) * len(config.C_RIVALS) * config.C_OPENINGS * 2)


def load_table(filename, command):
    path = RESULTS / filename
    if not path.exists():
        raise MissingResults(filename, command)
    return pd.read_csv(path, dtype={'value': str})      # VICTORY does not fit in a float


def load_meta(name):
    path = RESULTS / f'{name}_meta.json'
    return json.loads(path.read_text(encoding='utf-8')) if path.exists() else None


def by_agent(games):
    """Two rows per game, one from the side of each agent."""
    sides = []
    for mine, other in (('x', 'o'), ('o', 'x')):
        side = pd.DataFrame({
            'agent': games[f'agent_{mine}'], 'opponent': games[f'agent_{other}'],
            'seconds': games[f'seconds_{mine}'], 'decisions': games[f'decisions_{mine}'],
            'nodes': games[f'nodes_{mine}'], 'passes': games[f'passes_{mine}']})
        side['win'] = (games['winner'] == mine.upper()).astype(int)
        side['draw'] = (games['winner'] == DRAW).astype(int)
        side['loss'] = 1 - side['win'] - side['draw']
        sides.append(side)
    table = pd.concat(sides, ignore_index=True)
    table['score'] = table['win'] + table['draw'] / 2
    return table


def record_text(rows):
    """'wins-draws-losses' of the given by_agent rows."""
    return f"{rows['win'].sum()}-{rows['draw'].sum()}-{rows['loss'].sum()}"


def win_matrix(games, agents):
    """Row agent against column agent, as wins-draws-losses."""
    rows = by_agent(games)
    table = {column: [
        '' if row == column else record_text(rows[(rows.agent == row) & (rows.opponent == column)])
        for row in agents] for column in agents}
    return pd.DataFrame(table, index=agents)


def agent_table(games, agents):
    """Totals per agent, with mean time and nodes per decision."""
    total = by_agent(games).groupby('agent')[
        ['win', 'draw', 'loss', 'score', 'seconds', 'decisions', 'nodes', 'passes']].sum()
    total = total.loc[agents]
    total['score_pct'] = 100 * total.score / (total.win + total.draw + total.loss)
    total['ms'] = 1000 * total.seconds / total.decisions
    total['nodes_mean'] = total.nodes / total.decisions
    return total


def elo_table(games, agents):
    """Mean and standard deviation (of the shuffles themselves, ddof=0), best first."""
    scores = games['winner'].map({'X': 1, 'O': 0, DRAW: 0.5})
    records = list(zip(games.agent_x, games.agent_o, scores))
    ratings = pd.DataFrame(elo.shuffled_ratings(records, list(agents)))
    table = pd.DataFrame({'elo': ratings.mean(), 'std': ratings.std(ddof=0)})
    return table.sort_values('elo', ascending=False)


def versus(games, agent, opponent):
    """(wins-draws-losses, score percent) of agent in the direct games."""
    rows = by_agent(games)
    rows = rows[(rows.agent == agent) & (rows.opponent == opponent)]
    return record_text(rows), 100 * rows['score'].mean()


def nodes_table(nodes):
    """Mean nodes and mean milliseconds per algorithm and depth."""
    means = nodes.groupby(['algorithm', 'depth'], sort=False)[['nodes', 'seconds']].mean()
    return means.reset_index()


def nodes_agree(nodes):
    """How many (position, depth) groups got one single root value, out of all."""
    distinct = nodes.groupby(['position_id', 'depth'])['value'].nunique()
    return int((distinct == 1).sum()), len(distinct)
