"""The Streamlit app. Run: streamlit run app.py

One sidebar page for every part of the report and for every part of the code.
The app only shows saved results; long experiments run with experiments.py.
"""

import html
import importlib
import inspect
import io
import random
import sys
import threading
import zipfile
from pathlib import Path
from urllib.parse import urlparse

import pandas as pd
import streamlit as st

ROOT = Path(__file__).parent


def source_version():
    """Changes when any source file changes, so modules and checks are refreshed."""
    return tuple((p.name, p.stat().st_mtime_ns) for p in sorted(ROOT.glob('*.py')))


@st.cache_resource
def loaded_version():
    """One record for the whole server process: the version of the loaded modules."""
    return {'lock': threading.Lock()}


def forget_old_modules():
    """After an upload the running server may keep old modules. Import them again.

    The lock makes a second visitor wait until the first one has finished.
    """
    loaded = loaded_version()
    with loaded['lock']:
        version = source_version()
        if loaded.get('files') != version:
            names = [p.stem for p in ROOT.glob('*.py')
                     if p.stem != 'app' and not p.stem.startswith('test_')]
            for name in names:
                sys.modules.pop(name, None)
            for name in names:
                importlib.import_module(name)
            loaded['files'] = version


forget_old_modules()

import agents
import bitboard
import checks
import config
import elo
import experiments
import game
import heuristics
import mcts
import report
import reversi
import search
import stats
import tournament

ICONS = {'pass': '✅', 'fail': '❌', 'todo': '⬜'}
STATUS = {'pass': 'עבר', 'fail': 'נכשל', 'todo': 'טרם מומש'}
DOCX = 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'

# The whole design is here. Streamlit has no right-to-left mode, so the CSS adds it.
CSS = """<style>
@import url('https://fonts.googleapis.com/css2?family=Assistant:wght@400;600;700&display=swap');

/* Hebrew text: right to left, aligned to the right. Code and boards stay left to right. */
.stApp {font-family: "Source Sans", "Assistant", "Segoe UI", Arial, sans-serif;}
[data-testid="stMain"], [data-testid="stSidebarContent"], [data-baseweb="popover"],
[data-testid="stMain"] [data-testid="stMarkdownContainer"], [data-testid="stHeading"],
[data-testid="stMain"] textarea {direction: rtl; text-align: right;}
[data-testid="stMain"] :is(h1, h2, h3, p, th, td) {text-align: right !important;}
[data-testid="stMain"] button p {text-align: center !important;}
pre, code, [data-testid="stCode"], .board {direction: ltr; text-align: left; unicode-bidi: isolate;}
[role="listbox"], [role="option"] {direction: rtl; text-align: right;}
[data-testid="stSelectbox"] input, [role="option"] * {text-align: right; unicode-bidi: plaintext;}
[data-testid="stSlider"] [data-baseweb="slider"] {direction: ltr;}

/* Page: a readable width and calmer headings. */
[data-testid="stMainBlockContainer"] {max-width: 1100px; padding-top: 4rem;}
[data-testid="stMain"] h1 {font-size: 2.1rem; padding: 0 0 .5rem;}
[data-testid="stMain"] h2, [data-testid="stMain"] h3 {font-size: 1.35rem; padding: 1rem 0 .4rem;}

/* Sidebar on the right. It also has to slide out to the right, not to the left. */
[data-testid="stAppViewContainer"] {flex-direction: row-reverse; overflow-x: hidden;}
[data-testid="stSidebar"] {border-left: 1px solid rgba(128, 128, 128, .25);}
[data-testid="stSidebar"]:is([aria-expanded="false"], [data-collapsed="true"]) {transform: translateX(300px) !important;}
[data-testid="stSidebar"] [style*="col-resize"] {display: none;}
[data-testid="stToolbar"] {flex-direction: row-reverse;}
[data-testid="stToolbar"] > div {flex-direction: row-reverse;}
[data-testid="stExpandSidebarButton"], [data-testid="stSidebarCollapseButton"] {transform: scaleX(-1);}
[data-testid="stSidebarCollapseButton"] {visibility: visible !important;}

/* Sidebar contents: app name, group headings, one short line for each page. */
[data-testid="stSidebarHeader"] {height: 3.5rem; margin: 0; padding: 0 1.25rem;}
[data-testid="stSidebarHeader"]::before {content: "⚫ רברסי: תרגיל 3"; font-size: 1.15rem;
    font-weight: 700;}
[data-testid="stSidebarNav"] {padding: 0 0 4rem;}
[data-testid="stSidebarUserContent"] {display: none;}
[data-testid="stNavSectionHeader"] {margin-top: .6rem; padding-top: .6rem;
    border-top: 1px solid rgba(128, 128, 128, .25);}
[data-testid="stNavSectionHeader"] p {font-size: .85rem; font-weight: 700;}
[data-testid="stSidebarNavLinkContainer"] {margin: 0; padding: 0; height: 1.9rem;}
[data-testid="stSidebarNavLink"] {margin: 0; height: 1.8rem; padding: 0 .6rem;
    border-right: 3px solid transparent;}
[data-testid="stSidebarNavLink"] p {font-size: .95rem;}
[data-testid="stSidebarNavLink"]:hover {background: rgba(128, 128, 128, .12);}
[data-testid="stSidebarNavLink"][aria-current="page"] {background: rgba(128, 128, 128, .22);
    border-right-color: #2f7d4f;}
</style>"""


# --- Shared pieces ----------------------------------------------------------

@st.cache_data(show_spinner='מריץ בדיקות...')
def cached_checks(version, part):
    return [tuple(outcome) for outcome in checks.run_checks(part)]


def outcomes_for(part=None):
    return [checks.Outcome(*row) for row in cached_checks(source_version(), part)]


def show_table(data):
    """Show a small table. Signed numbers and moves such as (2, 3) stay left to right."""
    marked = data.astype(str).map(
        lambda v: f'\u2066{v}\u2069' if v.startswith(('-', '+', '(')) else v)
    st.table(marked.set_index(marked.columns[0]))


def show_checks(part):
    outcomes = outcomes_for(part)
    columns = {'בדיקה': [o.title for o in outcomes],
               'מצב': [f'{ICONS[o.status]} {STATUS[o.status]}' for o in outcomes]}
    if any(o.detail for o in outcomes):
        columns['פירוט'] = [o.detail for o in outcomes]
    show_table(pd.DataFrame(columns))


def show_source(*functions):
    with st.expander('הקוד של החלק הזה'):
        for function in functions:
            st.code(inspect.getsource(function), language='python')


def show_problem(problem):
    if isinstance(problem, stats.MissingResults):
        st.info(f'עוד אין תוצאות להצגה. חסר: {problem.filename}. הפקודה שיוצרת אותן:')
        st.code(problem.command, language='bash')
    else:
        st.warning(f'עוד לא מומשה הפונקציה `{problem}`.')


def demo(function):
    """Run a demo; a function that is not written yet becomes a message."""
    try:
        function()
    except NotImplementedError as error:
        show_problem(error)


def board_svg(state, stars=()):
    size, edge = 44, 22
    parts = [f'<svg class="board" width="100%" style="max-width:{8 * size + edge}px" '
             f'viewBox="0 0 {8 * size + edge} {8 * size + edge}" role="img" '
             f'aria-label="{html.escape(reversi.board_to_string(state))}">']
    for i in range(8):
        middle = edge + i * size + size / 2
        parts.append(f'<text x="{middle}" y="15" font-size="13" fill="#666" '
                     f'text-anchor="middle">{i}</text>'
                     f'<text x="10" y="{middle + 5}" font-size="13" fill="#666" '
                     f'text-anchor="middle">{i}</text>')
    for r in range(8):
        for c in range(8):
            x, y = edge + c * size, edge + r * size
            parts.append(f'<rect x="{x}" y="{y}" width="{size}" height="{size}" '
                         'fill="#2f7d4f" stroke="#1d5936"/>')
            center = f'cx="{x + size / 2}" cy="{y + size / 2}"'
            if state.board[r][c] != reversi.EMPTY:
                fill = '#111' if state.board[r][c] == 'X' else '#fafafa'
                parts.append(f'<circle {center} r="17" fill="{fill}" stroke="#111"/>')
            elif (r, c) in stars:
                parts.append(f'<circle {center} r="6" fill="#ffd54a"/>')
    return ''.join(parts) + '</svg>'


def current_state():
    return st.session_state.setdefault('state', reversi.initial_state())


def player_name(player):
    return {'X': 'שחור (X)', 'O': 'לבן (O)', None: 'תיקו'}[player]


def show_current_board():
    state = current_state()
    st.caption('המצב מגיע מהדף "חלק א". אפשר לשחק שם מהלכים ולחזור לכאן.')
    st.markdown(board_svg(state), unsafe_allow_html=True)
    st.write(f'בתור: {player_name(state.player)}')
    return state


def part_header(title, goal, part):
    st.title(title)
    st.write(goal)
    st.subheader('בדיקות מול דרישות התרגיל')
    show_checks(part)


# --- Overview ---------------------------------------------------------------

PART_NAMES = {'A': 'א: מימוש המשחק', 'B': 'ב: פונקציית הערכה', 'C': 'ג: ניהול משחק וסוכני בסיס',
              'D': 'ד: Minimax', 'E': 'ה: Alpha-Beta', 'F': 'ו: MCTS', 'G': 'ז: טורניר ו-Elo'}


def overview_page():
    st.title('תרגיל 3: רברסי וטורניר סוכנים')
    st.write('כאן רואים מה כבר מומש, אילו תוצאות נשמרו ומה עוד חסר לדוח.')
    st.subheader('מצב הקוד')
    outcomes = outcomes_for()
    rows = []
    for part, name in PART_NAMES.items():
        mine = [o.status for o in outcomes if o.part == part]
        status = 'fail' if 'fail' in mine else 'pass' if set(mine) == {'pass'} else 'todo'
        label = 'בתהליך' if status == 'todo' and 'pass' in mine else STATUS[status]
        rows.append((name, f'{ICONS[status]} {label}', f"{mine.count('pass')} מתוך {len(mine)}"))
    show_table(pd.DataFrame(rows, columns=['חלק', 'מצב', 'בדיקות שעברו']))

    st.subheader('מצב הדוח')
    missing = report.missing_parts(answers())
    rows = []
    for section in report.SECTIONS:
        mine = [reason for title, reason in missing if title == section.title]
        rows.append((section.title, '⬜ ' + '; '.join(mine) if mine else '✅ מוכן'))
    show_table(pd.DataFrame(rows, columns=['סעיף', 'מצב']))


# --- Report pages -----------------------------------------------------------

def answers():
    """The answers of this visitor: from the file at first, then with their edits."""
    if 'answers' not in st.session_state:
        st.session_state.answers = report.load_answers()
    return st.session_state.answers


def runs_locally():
    return urlparse(st.context.url or '').hostname in ('localhost', '127.0.0.1')


def answer_editor(section):
    st.subheader('הטקסט לדוח')
    st.caption(section.guide)
    text = st.text_area('הטקסט לדוח', answers().get(section.key, ''), height=200,
                        label_visibility='collapsed', key=f'text_{section.key}')
    answers()[section.key] = text
    st.caption(f'{len(text.split())} מילים')
    if runs_locally():
        if st.button('שמירה ל-report/answers.json', type='primary'):
            report.save_answers(answers())
            st.success('נשמר.')
    else:
        st.caption('באפליקציה הפרוסה הטקסט נשמר רק עד לסגירת הדף. '
                   'כדי לשמור אותו, מורידים את הקובץ ומעלים אותו לגיט בתיקייה report.')
        st.download_button('הורדת answers.json', report.answers_json(answers()),
                           'answers.json', 'application/json')


def section_page(section):
    def page():
        st.title(section.title)
        st.markdown(f'**מה נדרש:** {section.question}')
        for number, block in enumerate(report.collect(section)):
            if isinstance(block, Exception):
                show_problem(block)
            elif isinstance(block, report.Text):
                st.write(block.text)
            else:
                note = '' if block.in_report else ' (לעיון, לא נכנס לדוח)'
                st.markdown(f'**{block.title}**{note}')
                if isinstance(block, report.Table):
                    show_table(block.data)
                    st.download_button('הורדת הטבלה (CSV)',
                                       block.data.to_csv(index=False).encode('utf-8-sig'),
                                       f'{section.key}_{number}.csv', 'text/csv',
                                       key=f'{section.key}_{number}')
                else:
                    st.image(block.png, width=760)
                    st.download_button('הורדת הגרף (PNG)', block.png,
                                       f'{section.key}.png', 'image/png')
        answer_editor(section)
    return page


def submission_zip(docx):
    """Code, results, answers, instructions and the report. Only files listed here."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w', zipfile.ZIP_DEFLATED) as archive:
        for pattern in ('*.py', 'README.md', 'requirements.txt', '.streamlit/config.toml',
                        'results/*.csv', 'results/*.json'):
            for path in sorted(ROOT.glob(pattern)):
                archive.write(path, path.relative_to(ROOT))
        archive.writestr('report/answers.json', report.answers_json(answers()))
        archive.writestr('report.docx', docx)
    return buffer.getvalue()


def export_page():
    st.title('הפקת הדוח')
    st.write('הדוח נבנה מאותן טבלאות ומאותם טקסטים שמופיעים בדפי הסעיפים.')
    missing = report.missing_parts(answers())
    if missing:
        st.warning('הדוח עוד לא שלם. מה שחסר מסומן בו באדום.')
        show_table(pd.DataFrame(missing, columns=['סעיף', 'מה חסר']))
    else:
        st.success('כל הסעיפים מלאים.')
    words = sum(len(text.split()) for text in answers().values())
    st.write(f'סך הטקסט: {words} מילים. המגבלה היא 3 עמודים, ולכן כדאי לכוון '
             f'עד {WORD_TARGET} מילים ולבדוק את מספר העמודים ב-Word.')
    docx = report.build_docx(answers())
    st.download_button('הורדת הדוח (Word)', docx, 'report.docx', DOCX, type='primary')
    st.download_button('הורדת חבילת הגשה (ZIP)', submission_zip(docx),
                       'reversi_submission.zip', 'application/zip')


WORD_TARGET = 500


# --- Code pages -------------------------------------------------------------

def part_a():
    part_header('חלק א: מימוש המשחק', 'חוקי המשחק: מהלכים, היפוך, דילוג, סיום ומנצח.', 'A')
    st.subheader('לוח לניסוי')
    state = current_state()
    if st.button('התחלה מחדש'):
        st.session_state.state = reversi.initial_state()
        st.rerun()

    def play():
        try:
            moves = reversi.legal_moves(state)
            over = reversi.is_game_over(state)
        except NotImplementedError:
            st.markdown(board_svg(state), unsafe_allow_html=True)
            raise
        st.markdown(board_svg(state, moves), unsafe_allow_html=True)
        if over:
            st.success(f'המשחק נגמר. תוצאה: {player_name(reversi.winner(state))}')
            return
        st.write(f'בתור: {player_name(state.player)}. הנקודות הצהובות הן המהלכים החוקיים.')
        chosen = st.selectbox('מהלך', moves or [None],
                              format_func=lambda m: 'דילוג' if m is None else str(m))
        one, many = st.columns(2)
        if one.button('ביצוע המהלך', type='primary'):
            st.session_state.state = reversi.apply_move(state, chosen)
            st.rerun()
        if many.button('10 מהלכים אקראיים'):
            after = state
            for _ in range(10):
                if reversi.is_game_over(after):
                    break
                options = reversi.legal_moves(after) or [None]
                after = reversi.apply_move(after, random.choice(options))
            st.session_state.state = after
            st.rerun()

    demo(play)
    st.subheader('ספירת רצפים')

    def sequences():
        rows = [(depth, expected, reversi.count_sequences(reversi.initial_state(), depth))
                for depth, expected in experiments.EXPECTED_SEQUENCES.items()]
        show_table(pd.DataFrame(rows, columns=['אורך', 'צפוי', 'התקבל']))
    demo(sequences)
    show_source(reversi.opponent, reversi.flipped_discs, reversi.legal_moves,
                reversi.apply_move, reversi.is_game_over, reversi.winner,
                reversi.count_sequences)


def part_b():
    part_header('חלק ב: פונקציית ההערכה', 'שתי יוריסטיקות, ו-value שמחזירה '
                'VICTORY, LOSS או TIE רק במצב סופי.', 'B')
    st.subheader('משקלי היוריסטיקה שלנו')
    if heuristics.WEIGHTS:
        show_table(pd.DataFrame(list(heuristics.WEIGHTS.items()), columns=['גורם', 'משקל']))
    else:
        st.info('המשקלים עוד לא נבחרו.')
    st.subheader('ערך המצב הנוכחי')
    state = show_current_board()

    def values():
        rows = [(name, *(str(heuristics.value(state, player, h)) for player in 'XO'))
                for name, h in (('הפרש דיסקיות', heuristics.disc_difference),
                                ('היוריסטיקה שלנו', heuristics.my_heuristic))]
        show_table(pd.DataFrame(rows, columns=['יוריסטיקה', 'לשחור', 'ללבן']))
    demo(values)
    show_source(heuristics.disc_difference, heuristics.mobility_difference,
                heuristics.corner_differences, heuristics.my_heuristic, heuristics.value)


def part_c():
    part_header('חלק ג: ניהול משחק וסוכני בסיס', 'מנהל המשחק, סוכן אקראי וסוכן חמדן.', 'C')
    st.subheader('משחק בין שני סוכנים')
    names = config.TOURNAMENT_AGENTS
    agent_x = st.selectbox('שחור (X), פותח', names, index=0)
    agent_o = st.selectbox('לבן (O)', names, index=1)
    seed = st.number_input('זרע אקראי', value=config.SEED, step=1)
    st.caption('סוכנים איטיים, כמו MCTS-500, עלולים לקחת דקות. למשחק ניסיון עדיף סוכן מהיר.')

    def play():
        record = game.GameRecord()
        with st.spinner('משחקים...'):
            result = game.play_game(agents.make_agent(agent_x, seed),
                                    agents.make_agent(agent_o, seed + 1), record=record)
        st.markdown(board_svg(record.final_state), unsafe_allow_html=True)
        st.success(f'תוצאה: {player_name(result)}')
        rows = [(f'{name} ({p})', record.decisions[p], record.passes[p],
                 f'{1000 * record.seconds[p] / max(1, record.decisions[p]):.2f}')
                for p, name in (('X', agent_x), ('O', agent_o))]
        show_table(pd.DataFrame(rows, columns=['סוכן', 'החלטות', 'דילוגים', 'ms להחלטה']))
    if st.button('הרצת משחק', type='primary'):
        demo(play)
    show_source(game.play_game, agents.RandomAgent, agents.GreedyAgent)


def search_demo(algorithms, depths):
    state = show_current_board()
    depth = st.select_slider('עומק', depths)

    def run():
        rows = []
        for name in algorithms:
            with st.spinner(name):
                result = experiments.ALGORITHMS[name](state, depth, heuristics.my_heuristic)
            rows.append((name, str(result.move), str(result.value), result.nodes))
        show_table(pd.DataFrame(rows, columns=['אלגוריתם', 'מהלך', 'ערך השורש', 'צמתים']))
    if st.button('הרצת החיפוש', type='primary'):
        demo(run)


def part_d():
    part_header('חלק ד: Minimax', 'חיפוש מוגבל עומק. השחקן נקבע בשורש, '
                'וסופרים כל כניסה לפונקציה.', 'D')
    st.subheader('חיפוש מהמצב הנוכחי')
    search_demo(['Minimax'], [1, 2, 3, 4])
    show_source(search.minimax_search)


def part_e():
    part_header('חלק ה: Alpha-Beta', 'אותו ערך כמו Minimax, בפחות צמתים.', 'E')
    st.subheader('שלושת האלגוריתמים על המצב הנוכחי')
    search_demo(list(experiments.ALGORITHMS), [1, 2, 3, 4])
    show_source(search.order_moves, search.alphabeta_search)


def part_f():
    part_header('חלק ו: MCTS', 'בחירה, הרחבה, סימולציה ועדכון לאחור.', 'F')
    st.subheader('חיפוש מהמצב הנוכחי')
    state = show_current_board()
    iterations = st.select_slider('איטרציות', [50, 200, 500])
    c = st.select_slider('קבוע החקירה c', config.C_VALUES, value=1.4)

    def run():
        with st.spinner('מריץ סימולציות...'):
            result = mcts.mcts_search(state, iterations, c, random.Random(config.SEED))
        rows = [(str(move), n, f'{w:g}', f'{w / n:.2f}' if n else '')
                for move, (n, w) in sorted(result.stats.items(), key=lambda i: -i[1][0])]
        st.write(f'המהלך שנבחר: `{result.move}`')
        show_table(pd.DataFrame(rows, columns=['מהלך', 'ביקורים n', 'תגמול w', 'ממוצע w/n']))
    if st.button('הרצת החיפוש', type='primary'):
        demo(run)
    show_source(mcts.Node, mcts.make_node, mcts.uct_score, mcts.select, mcts.expand,
                mcts.simulate, mcts.backpropagate, mcts.mcts_search, bitboard.to_bits,
                bitboard.move_bits, bitboard.flip_bits, bitboard.random_playout)


def part_g():
    part_header('חלק ז: טורניר ו-Elo', '28 זוגות, 20 משחקים לזוג, 560 משחקים.', 'G')
    st.subheader('קובצי התוצאות')
    st.write('הניסויים ארוכים, ולכן מריצים אותם במחשב האישי ומעלים את הקבצים לגיט. '
             'הרצת משחקים שנעצרה ממשיכה מהמשחק האחרון שנשמר.')
    rows = []
    for name, command in (('sequences.csv', 'sequences'), ('nodes.csv', 'nodes'),
                          ('trial_games.csv', 'trial'), ('tournament_games.csv', 'tournament'),
                          ('heuristic_games.csv', 'heuristic'), ('mcts_c_games.csv', 'mcts-c')):
        path = ROOT / 'results' / name
        count = len(pd.read_csv(path)) if path.exists() else 0
        rows.append((name, count or 'חסר', f'python experiments.py {command}'))
    show_table(pd.DataFrame(rows, columns=['קובץ', 'שורות', 'פקודה']).astype(str))
    st.subheader('מחשבון Elo למשחק אחד')
    rating_a = st.number_input('דירוג A לפני המשחק', value=1500)
    rating_b = st.number_input('דירוג B לפני המשחק', value=1500)
    score = st.radio('תוצאה', [1.0, 0.5, 0.0], horizontal=True,
                     format_func={1.0: 'A ניצח', 0.5: 'תיקו', 0.0: 'B ניצח'}.get)

    def calculate():
        new_a, new_b = elo.update_ratings(rating_a, rating_b, score)
        show_table(pd.DataFrame([
            ('A', f'{elo.expected_score(rating_a, rating_b):.3f}', f'{new_a:.1f}'),
            ('B', f'{elo.expected_score(rating_b, rating_a):.3f}', f'{new_b:.1f}')],
            columns=['סוכן', 'ניקוד צפוי E', 'דירוג חדש']))
    demo(calculate)
    show_source(elo.expected_score, elo.update_ratings, elo.shuffled_ratings,
                tournament.random_opening, tournament.distinct_openings, tournament.make_schedule)


# --- Navigation -------------------------------------------------------------

# Short sidebar names, so that every page fits in one line. The full title is on the page.
REPORT_MENU = {
    'setup': ('הגדרות הניסוי', 'tune'), 'results': ('טבלת תוצאות', 'table_chart'),
    'elo': ('גרף Elo', 'bar_chart'), 'nodes': ('צמתים וזמנים', 'timer'),
    'q1': ('שאלה 1: סדר Elo', 'help'), 'q2': ('שאלה 2: עומק 2 מול 4', 'help'),
    'q3': ('שאלה 3: MCTS', 'help'), 'q4a': ('שאלה 4א: פונקציית הערכה', 'help'),
    'q4b': ('שאלה 4ב: הקבוע c', 'help')}
CODE_MENU = [
    (part_a, 'א. חוקי המשחק', 'grid_on'), (part_b, 'ב. פונקציית הערכה', 'balance'),
    (part_c, 'ג. ניהול משחק', 'sports_esports'), (part_d, 'ד. Minimax', 'account_tree'),
    (part_e, 'ה. Alpha-Beta', 'content_cut'), (part_f, 'ו. MCTS', 'casino'),
    (part_g, 'ז. טורניר ו-Elo', 'emoji_events')]


def menu_page(function, title, icon, path, default=False):
    return st.Page(function, title=title, icon=f':material/{icon}:', url_path=path,
                   default=default)


def main():
    st.set_page_config(page_title='רברסי וטורניר סוכנים', page_icon='⚫', layout='wide')
    st.markdown(CSS, unsafe_allow_html=True)
    report_pages = []
    for section in report.SECTIONS:
        title, icon = REPORT_MENU.get(section.key, (section.title, 'article'))
        report_pages.append(menu_page(section_page(section), title, icon,
                                      f'report-{section.key}'))
    st.navigation({
        '': [menu_page(overview_page, 'מצב הפרויקט', 'home', 'overview', default=True)],
        'הקוד: חלקים א עד ז': [
            menu_page(function, title, icon, function.__name__.replace('_', '-'))
            for function, title, icon in CODE_MENU],
        'הדוח: חלק ח': report_pages
        + [menu_page(export_page, 'הפקת הדוח והגשה', 'download', 'export')],
    }, expanded=True).run()


main()
