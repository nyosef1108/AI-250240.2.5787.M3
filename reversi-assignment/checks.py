"""Checks of the assignment requirements, for the app and for the command line.

Run: python checks.py        or: python checks.py A
A check that meets a function that is not written yet is reported as TODO.
"""

import random
import sys
import traceback
from typing import NamedTuple

import agents
import bitboard
import config
import elo
import experiments
import game
import heuristics
import mcts
import reversi
import search
import tournament

CHECKS = []


class Outcome(NamedTuple):
    part: str
    title: str
    status: str      # 'pass', 'fail' or 'todo'
    detail: str


def check(part, title):
    def register(function):
        CHECKS.append((part, title, function))
        return function
    return register


def expect(condition, message):
    """Like assert, but also works under python -O."""
    if not condition:
        raise AssertionError(message)


def make_state(rows, player):
    """rows: the first rows of the board as strings; the rest is empty."""
    full = [row.ljust(8, '-') for row in rows] + ['-' * 8] * (8 - len(rows))
    return reversi.State(tuple(tuple(row) for row in full), player)


PASS_STATE = make_state(['XO'], 'O')          # O has no move, X can play (0, 2)
X_WON = make_state(['XX'], 'O')
TIED = make_state(['X'] + [''] * 6 + ['-------O'], 'X')


def random_states(count, seed, max_plies=50):
    rng = random.Random(seed)
    states = []
    while len(states) < count:
        state = reversi.initial_state()
        for _ in range(rng.randrange(max_plies)):
            if reversi.is_game_over(state):
                break
            moves = reversi.legal_moves(state)
            state = reversi.apply_move(state, rng.choice(moves) if moves else None)
        if not reversi.is_game_over(state):
            states.append(state)
    return states


# --- Part A -----------------------------------------------------------------

@check('A', 'ארבעת מהלכי הפתיחה')
def opening_moves():
    found = reversi.legal_moves(reversi.initial_state())
    expect(sorted(found) == [(2, 3), (3, 2), (4, 5), (5, 4)], f'התקבל {found}')


@check('A', 'היפוך והחלפת תור, בלי לשנות את הקלט')
def flipping():
    start = reversi.initial_state()
    state = reversi.apply_move(start, (4, 5))
    expect(start == reversi.initial_state(), 'המצב המקורי השתנה')
    expect(state.board[4][3:6] == ('X', 'X', 'X') and state.player == 'O',
           'אחרי (4,5) שורה 4 צריכה להכיל שלוש דיסקיות שחורות והתור של הלבן')
    expect(sorted(reversi.legal_moves(state)) == [(3, 5), (5, 3), (5, 5)],
           'המהלכים של הלבן אינם כמו באיור 1')


@check('A', 'דילוג כפוי וסיום משחק')
def passing():
    expect(reversi.legal_moves(PASS_STATE) == [], 'ללבן אין מהלך חוקי כאן')
    expect(not reversi.is_game_over(PASS_STATE), 'המשחק לא נגמר: לשחור יש מהלך')
    after = reversi.apply_move(PASS_STATE, None)
    expect(after.board == PASS_STATE.board and after.player == 'X', 'דילוג מחליף רק את התור')
    expect(reversi.is_game_over(X_WON), 'לשני השחקנים אין מהלך, המשחק נגמר')
    try:
        reversi.apply_move(X_WON, None)
    except ValueError:
        pass
    else:
        raise AssertionError('דילוג במצב סופי צריך להיות שגיאה')


@check('A', 'קביעת המנצח ותיקו')
def winners():
    expect(reversi.winner(X_WON) == 'X', 'השחור ניצח')
    expect(reversi.winner(TIED) is None, 'מספר דיסקיות שווה הוא תיקו')


@check('A', 'מספרי הרצפים 4, 12, 56, 244, 1396')
def sequences():
    for depth, expected in experiments.EXPECTED_SEQUENCES.items():
        found = reversi.count_sequences(reversi.initial_state(), depth)
        expect(found == expected, f'עומק {depth}: התקבל {found}, צפוי {expected}')


# --- Part B -----------------------------------------------------------------

@check('B', 'הפרש דיסקיות')
def disc_heuristic():
    state = make_state(['XXXO'], 'X')
    expect(heuristics.disc_difference(state, 'X') == 2, 'לשחור צריך להיות 2')
    expect(heuristics.disc_difference(state, 'O') == -2, 'ללבן צריך להיות 2-')


@check('B', 'ערכים במצב סופי')
def terminal_values():
    for heuristic in heuristics.HEURISTICS.values():
        found = [heuristics.value(X_WON, 'X', heuristic), heuristics.value(X_WON, 'O', heuristic),
                 heuristics.value(TIED, 'X', heuristic)]
        expect(found == [reversi.VICTORY, reversi.LOSS, reversi.TIE], f'התקבל {found}')


@check('B', 'ערך לא סופי נמצא ממש בין LOSS ל-VICTORY')
def value_range():
    for state in random_states(40, seed=1):
        for heuristic in heuristics.HEURISTICS.values():
            for player in 'XO':
                found = heuristics.value(state, player, heuristic)
                expect(reversi.LOSS < found < reversi.VICTORY, f'ערך מחוץ לטווח: {found}')


@check('B', 'המשקלים מתועדים ב-WEIGHTS')
def weights():
    if not heuristics.WEIGHTS:
        raise NotImplementedError('WEIGHTS')


# --- Part C -----------------------------------------------------------------

@check('C', 'סוכן אקראי: חוקי, וחוזר על עצמו עם אותו זרע')
def random_agent():
    states = random_states(20, seed=2)
    first, second = agents.RandomAgent(5), agents.RandomAgent(5)
    for state in states:
        move, again = first.choose_move(state), second.choose_move(state)
        expect(move in (reversi.legal_moves(state) or [None]), f'מהלך לא חוקי: {move}')
        expect(move == again, 'אותו זרע נתן מהלכים שונים')


@check('C', 'סוכן חמדן הופך את המספר הגדול ביותר')
def greedy_agent():
    def flips(state, move):
        def own(s):
            return sum(row.count(state.player) for row in s.board)
        return own(reversi.apply_move(state, move)) - own(state) - 1

    for state in random_states(20, seed=3):
        moves = reversi.legal_moves(state)
        if moves:
            chosen = agents.GreedyAgent().choose_move(state)
            expect(flips(state, chosen) == max(flips(state, m) for m in moves),
                   f'{chosen} אינו מהלך חמדן')


@check('C', 'משחק שלם עם סטטיסטיקה')
def full_game():
    record = game.GameRecord()
    result = game.play_game(agents.RandomAgent(1), agents.RandomAgent(2), record=record)
    expect(reversi.is_game_over(record.final_state), 'המשחק נעצר לפני הסוף')
    expect(result == reversi.winner(record.final_state), 'המנצח שהוחזר שגוי')
    discs = sum(cell != '-' for row in record.final_state.board for cell in row)
    expect(sum(record.decisions.values()) == discs - 4, 'כל החלטה מוסיפה דיסקית אחת')


@check('C', 'מהלך לא חוקי הוא שגיאה')
def illegal_move():
    class Cheater:
        last_nodes = 0

        def choose_move(self, state):
            return (0, 0)

    try:
        game.play_game(Cheater(), Cheater())
    except ValueError:
        return
    raise AssertionError('play_game קיבל מהלך לא חוקי')


# --- Part D -----------------------------------------------------------------

@check('D', 'ספירת צמתים מהפתיחה: 17 בעומק 2, 73 בעומק 3')
def minimax_nodes():
    for depth, expected in ((2, 1 + 4 + 12), (3, 1 + 4 + 12 + 56)):
        found = search.minimax_search(reversi.initial_state(), depth,
                                      heuristics.disc_difference).nodes
        expect(found == expected, f'עומק {depth}: התקבל {found}, צפוי {expected}')


@check('D', 'דילוג צורך רמת עומק אחת')
def minimax_pass():
    result = search.minimax_search(PASS_STATE, 1, heuristics.disc_difference)
    expect(result.nodes == 2 and result.move is None, f'התקבל {result}')


@check('D', 'בעומק 1 נבחר הערך הטוב ביותר לשחקן השורש')
def minimax_depth_one():
    for state in random_states(15, seed=4):
        moves = reversi.legal_moves(state) or [None]
        best = max(heuristics.value(reversi.apply_move(state, m), state.player,
                                    heuristics.disc_difference) for m in moves)
        found = search.minimax_search(state, 1, heuristics.disc_difference).value
        expect(found == best, f'התקבל {found}, צפוי {best}')


# --- Part E -----------------------------------------------------------------

@check('E', 'ערך השורש זהה ל-Minimax והמהלך משיג אותו')
def alphabeta_equal():
    for state in random_states(12, seed=5):
        for depth in (1, 2, 3):
            for heuristic in heuristics.HEURISTICS.values():
                plain = search.minimax_search(state, depth, heuristic)
                for ordering in (False, True):
                    found = search.alphabeta_search(state, depth, heuristic, ordering)
                    expect(found.value == plain.value,
                           f'עומק {depth}: {found.value} במקום {plain.value}')
                    expect(found.nodes <= plain.nodes, 'הגיזום הגדיל את מספר הצמתים')
                    expect(_child_value(state, found.move, depth, heuristic) == plain.value,
                           f'המהלך {found.move} לא משיג את ערך השורש')


def _child_value(state, move, depth, heuristic):
    """Minimax value of one root move, always from the side of the root player."""
    root = state.player

    def visit(node, left):
        if left == 0 or reversi.is_game_over(node):
            return heuristics.value(node, root, heuristic)
        values = [visit(reversi.apply_move(node, m), left - 1)
                  for m in reversi.legal_moves(node) or [None]]
        return max(values) if node.player == root else min(values)

    return visit(reversi.apply_move(state, move), depth - 1)


@check('E', 'סידור המהלכים לא מאבד ולא מוסיף מהלכים')
def ordering_keeps_moves():
    for state in random_states(15, seed=6):
        moves = reversi.legal_moves(state)
        expect(sorted(search.order_moves(state, list(moves))) == sorted(moves),
               'רשימת המהלכים השתנתה')


# --- Part F -----------------------------------------------------------------

@check('F', 'נוסחת UCT')
def uct_formula():
    expect(mcts.uct_score(0, 0, 10, 1.4) == float('inf'), 'בן ללא ביקורים מקבל קדימות')
    found = mcts.uct_score(6, 10, 100, 1.4)
    expect(abs(found - 1.550060) < 1e-5, f'התקבל {found}, צפוי 1.550060')


@check('F', 'סכום הביקורים בבני השורש שווה לתקציב')
def mcts_budget():
    for state in random_states(4, seed=7):
        result = mcts.mcts_search(state, 60, 1.4, random.Random(1))
        expect(result.move in (reversi.legal_moves(state) or [None]), 'מהלך לא חוקי')
        visits = {move: n for move, (n, _) in result.stats.items()}
        expect(sum(visits.values()) == 60, f'סכום הביקורים {sum(visits.values())} ולא 60')
        expect(visits[result.move] == max(visits.values()), 'לא נבחר הבן עם הכי הרבה ביקורים')
        expect(all(0 <= w <= n for n, w in result.stats.values()), 'סכום תגמולים לא אפשרי')


@check('F', 'התגמול הוא של מי שביצע את המהלך')
def mcts_reward():
    root = mcts.Node(PASS_STATE)
    child = mcts.Node(reversi.apply_move(PASS_STATE, None), root, None)
    grandchild = mcts.Node(reversi.apply_move(child.state, (0, 2)), child, (0, 2))
    mcts.backpropagate(grandchild, 'X')
    mcts.backpropagate(grandchild, None)
    expect((root.visits, child.visits, grandchild.visits) == (2, 2, 2), 'מספר ביקורים שגוי')
    expect(grandchild.wins == 1.5, 'צומת שנוצר ממהלך X: 1 על ניצחון ו-0.5 על תיקו')
    expect(child.wins == 0.5, 'צומת שנוצר מדילוג של O: 0 על הפסד ו-0.5 על תיקו')


@check('F', 'הסימולציה המהירה זהה לחוקי המשחק ב-reversi.py')
def fast_rules():
    def bits(squares):
        return sum(1 << (8 * row + col) for row, col in squares)

    for number, state in enumerate(random_states(60, seed=8)):
        own, rival = bitboard.to_bits(state)
        moves = reversi.legal_moves(state)
        expect(bitboard.move_bits(own, rival) == bits(moves), 'מהלכים חוקיים שונים')
        for move in moves:
            expect(bitboard.flip_bits(own, rival, bits([move]))
                   == bits(reversi.flipped_discs(state, move)), f'היפוך שונה ב-{move}')
        rng, slow = random.Random(number), state
        while not reversi.is_game_over(slow):
            options = reversi.legal_moves(slow)
            slow = reversi.apply_move(
                slow, options[rng.randrange(len(options))] if options else None)
        expect(bitboard.random_playout(state, random.Random(number)) == reversi.winner(slow),
               'אותו זרע נתן תוצאת סימולציה שונה')


# --- Part G -----------------------------------------------------------------

@check('G', 'נוסחאות Elo מול הדוגמאות בדף')
def elo_formula():
    expect(elo.expected_score(1500, 1500) == 0.5, 'בדירוג שווה E = 0.5')
    expect(abs(elo.expected_score(1900, 1500) - 10 / 11) < 1e-9, 'ביתרון 400 E הוא בערך 0.91')
    expect(tuple(elo.update_ratings(1500, 1500, 1)) == (1516, 1484), 'צפוי 1516 ו-1484')
    expect(tuple(elo.update_ratings(1500, 1500, 0.5)) == (1500, 1500), 'תיקו לא משנה כאן')


@check('G', 'עשרה ערבובים שאפשר לשחזר')
def elo_shuffles():
    games = [('a', 'b', 1), ('b', 'c', 0.5), ('c', 'a', 0), ('a', 'b', 0)] * 5
    first = elo.shuffled_ratings(list(games), ['a', 'b', 'c'])
    expect(len(first) == config.ELO_SHUFFLES, f'התקבלו {len(first)} חזרות')
    expect(all(abs(sum(r.values()) - 3 * config.ELO_START) < 1e-6 for r in first),
           'סכום הדירוגים חייב להישמר')
    expect(first == elo.shuffled_ratings(list(games), ['a', 'b', 'c']), 'אותו זרע נתן תוצאה אחרת')


@check('G', 'לוח המשחקים: 28 זוגות, 560 משחקים, צבעים מאוזנים')
def schedule():
    games = tournament.make_schedule(config.TOURNAMENT_AGENTS, config.OPENINGS_PER_PAIR,
                                     config.SEED)
    expect(len(games) == 560, f'התקבלו {len(games)} משחקים')
    expect(len({g.game_id for g in games}) == 560, 'מזהי משחק חוזרים על עצמם')
    pairs = {}
    for g in games:
        pairs.setdefault(frozenset((g.agent_x, g.agent_o)), []).append(g)
    expect(len(pairs) == 28, f'התקבלו {len(pairs)} זוגות')
    for pair in pairs.values():
        openings = {}
        for g in pair:
            openings.setdefault(g.opening_id, []).append(g)
        expect(len(openings) == config.OPENINGS_PER_PAIR, 'מספר פתיחות שגוי לזוג')
        for played in openings.values():
            expect(len(played) == 2 and played[0].agent_x == played[1].agent_o
                   and played[0].opening == played[1].opening,
                   'כל פתיחה צריכה להיות פעמיים, בהחלפת צבעים')


def run_checks(part=None):
    outcomes = []
    for check_part, title, function in CHECKS:
        if part and check_part != part:
            continue
        try:
            function()
            outcomes.append(Outcome(check_part, title, 'pass', ''))
        except NotImplementedError as error:
            outcomes.append(Outcome(check_part, title, 'todo', str(error)))
        except AssertionError as error:
            outcomes.append(Outcome(check_part, title, 'fail', str(error)))
        except Exception:
            last = traceback.format_exc(limit=-1).strip().splitlines()[-1]
            outcomes.append(Outcome(check_part, title, 'fail', last))
    return outcomes


if __name__ == '__main__':
    results = run_checks(sys.argv[1].upper() if len(sys.argv) > 1 else None)
    for outcome in results:
        print(f'{outcome.status.upper():4}  {outcome.part}  {outcome.title}  {outcome.detail}')
    counts = [sum(r.status == s for r in results) for s in ('pass', 'fail', 'todo')]
    print('pass {}, fail {}, todo {}'.format(*counts))
    sys.exit(1 if counts[1] else 0)
