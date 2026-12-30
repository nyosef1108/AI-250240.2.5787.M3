"""The report. One definition of every section, used by the app and by the Word file."""

import io
import json
import re
from pathlib import Path
from typing import NamedTuple

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

import config
import stats

ANSWERS_PATH = Path(__file__).parent / 'report' / 'answers.json'


class Text(NamedTuple):
    text: str
    in_report: bool = True


class Table(NamedTuple):
    title: str
    data: pd.DataFrame
    in_report: bool = True


class Figure(NamedTuple):
    title: str
    png: bytes
    in_report: bool = True


class Section(NamedTuple):
    key: str
    title: str
    question: str       # what the assignment asks for
    guide: str          # what to write in the answer
    build: object       # function that returns the blocks


# --- Saved answers ----------------------------------------------------------

def load_answers():
    if ANSWERS_PATH.exists():
        return json.loads(ANSWERS_PATH.read_text(encoding='utf-8'))
    return {}


def answers_json(answers):
    ordered = {s.key: answers.get(s.key, '') for s in SECTIONS}
    return json.dumps(ordered, ensure_ascii=False, indent=2) + '\n'


def save_answers(answers):
    ANSWERS_PATH.parent.mkdir(exist_ok=True)
    ANSWERS_PATH.write_text(answers_json(answers), encoding='utf-8')


# --- Sections ---------------------------------------------------------------

def _setup():
    blocks = []
    try:
        data = stats.load_table('sequences.csv', 'sequences')
        blocks.append(Table('בדיקת מספר הרצפים', pd.DataFrame({
            'עומק': data.depth, 'צפוי': data.expected, 'התקבל': data.found,
            'התאמה': ['כן' if ok else 'לא' for ok in data.match]}), in_report=False))
        blocks.append(Text(f'בדיקת מספר הרצפים: התאמה ב-{int(data.match.sum())} '
                           f'מתוך {len(data)} העומקים.'))
    except stats.MissingResults as missing:
        blocks.append(missing)
    meta = stats.load_meta('tournament')
    if meta is None:
        blocks.append(stats.MissingResults('tournament_meta.json', 'tournament'))
        return blocks
    used, machine = meta['parameters'], meta['environment']
    weights = ', '.join(f'{name}={weight}' for name, weight in used['weights'].items())
    blocks.append(Table('סביבה ופרמטרים', pd.DataFrame([
        ('מעבד', machine['cpu']), ('Python', machine['python']),
        ('זרע אקראי', used['seed']), ('משחקים במקביל', meta['workers']),
        ('משקלי היוריסטיקה', weights)], columns=['פרמטר', 'ערך']).astype(str)))
    return blocks


def _results():
    games = stats.load_tournament()
    agents = config.TOURNAMENT_AGENTS
    matrix = stats.win_matrix(games, agents)
    totals = stats.agent_table(games, agents)
    matrix['% נקודות'] = totals.score_pct.map('{:.1f}'.format)
    matrix.insert(0, 'סוכן', matrix.index)
    return [Table('ניצחונות-תיקו-הפסדים של הסוכן בשורה מול הסוכן בעמודה', matrix),
            Table('זמן ממוצע להחלטה (ms) לפי זוג, לסוכן בשורה', _pair_times(games, agents),
                  in_report=False)]


def _pair_times(games, agents):
    sums = stats.by_agent(games).groupby(['agent', 'opponent'])[['seconds', 'decisions']].sum()
    mean = (1000 * sums.seconds / sums.decisions).unstack().loc[agents, agents]
    table = mean.map(lambda ms: '' if pd.isna(ms) else f'{ms:.2f}')
    table.insert(0, 'סוכן', table.index)
    return table


def _elo():
    ratings = stats.elo_table(stats.load_tournament(), config.TOURNAMENT_AGENTS)
    return [Figure(f'דירוג Elo ממוצע וסטיית תקן ב-{config.ELO_SHUFFLES} סדרי עדכון',
                   elo_figure(ratings)),
            Table('הדירוגים', pd.DataFrame({
                'סוכן': ratings.index, 'Elo ממוצע': ratings.elo.map('{:.1f}'.format),
                'סטיית תקן': ratings['std'].map('{:.1f}'.format)}), in_report=False)]


def _nodes():
    nodes = stats.load_table('nodes.csv', 'nodes')
    means = stats.nodes_table(nodes)
    base = means[means.algorithm == 'Minimax'].set_index('depth').nodes
    blocks = [Table('צמתים וזמן ממוצעים להחלטה, על אותם מצבים', pd.DataFrame({
        'אלגוריתם': means.algorithm, 'עומק': means.depth,
        'צמתים': means.nodes.map('{:,.1f}'.format),
        'זמן (ms)': (1000 * means.seconds).map('{:,.2f}'.format),
        '% מצומתי Minimax': (100 * means.nodes / means.depth.map(base)).map('{:.1f}'.format)}))]
    same, total = stats.nodes_agree(nodes)
    blocks.append(Text(f'ערך השורש היה זהה בשלושת האלגוריתמים ב-{same} מתוך {total} ההשוואות '
                       f'({nodes.position_id.nunique()} מצבים).'))
    try:
        totals = stats.agent_table(stats.load_tournament(), config.TOURNAMENT_AGENTS)
        blocks.append(Table('זמן ממוצע להחלטה בטורניר', pd.DataFrame({
            'סוכן': totals.index, 'זמן (ms)': totals.ms.map('{:,.2f}'.format),
            'צמתים': ['' if n == 0 else f'{n:,.1f}' for n in totals.nodes_mean],
            'דילוגים כפויים': totals.passes})))
    except stats.MissingResults as missing:
        blocks.append(missing)
    return blocks


def _question_1():
    games = stats.load_tournament()
    ratings = stats.elo_table(games, config.TOURNAMENT_AGENTS)
    totals = stats.agent_table(games, config.TOURNAMENT_AGENTS).loc[ratings.index]
    elo_rank = ratings.elo.rank(ascending=False, method='min').astype(int)
    score_rank = totals.score.rank(ascending=False, method='min').astype(int)
    moved = [name for name in ratings.index if elo_rank[name] != score_rank[name]]
    fact = 'שני הסדרים זהים.' if not moved else 'המקום שונה אצל: ' + ', '.join(moved) + '.'
    return [Table('סדר לפי Elo מול סדר לפי נקודות', pd.DataFrame({
        'סוכן': ratings.index, 'מקום לפי Elo': elo_rank, 'מקום לפי נקודות': score_rank,
        'Elo': ratings.elo.map('{:.0f}'.format), 'סטיית תקן': ratings['std'].map('{:.1f}'.format),
        'נקודות': totals.score.map('{:g}'.format)})), Text(fact)]


def _question_2():
    games = stats.load_tournament()
    ratings = stats.elo_table(games, config.TOURNAMENT_AGENTS)
    difference = ratings.elo['AlphaBeta-d4'] - ratings.elo['AlphaBeta-d2']
    record, percent = stats.versus(games, 'AlphaBeta-d4', 'AlphaBeta-d2')
    return [Table('עומק 4 מול עומק 2', pd.DataFrame([
        ('Elo, AlphaBeta-d2', f"{ratings.elo['AlphaBeta-d2']:.1f}"),
        ('Elo, AlphaBeta-d4', f"{ratings.elo['AlphaBeta-d4']:.1f}"),
        ('הפרש Elo (עומק 4 פחות עומק 2)', f'{difference:+.1f}'),
        ('שינוי ממוצע לרמת עומק', f'{difference / 2:+.1f}'),
        ('מפגשים ישירים של עומק 4 (ניצחון-תיקו-הפסד)', record),
        ('% נקודות של עומק 4 במפגשים', f'{percent:.1f}')], columns=['מדד', 'ערך']))]


def _question_3():
    games = stats.load_tournament()
    ratings = stats.elo_table(games, config.TOURNAMENT_AGENTS).elo
    rows = []
    for name in ('MCTS-50', 'MCTS-200', 'MCTS-500'):
        row = {'סוכן': name, 'Elo': f'{ratings[name]:.0f}'}
        for rival in ('AlphaBeta-d2', 'AlphaBeta-d4'):
            record, percent = stats.versus(games, name, rival)
            row[f'הפרש Elo מ-{rival}'] = f'{ratings[name] - ratings[rival]:+.0f}'
            row[f'מול {rival}'] = f'{record} ({percent:.0f}%)'
        rows.append(row)
    return [Table('MCTS מול Alpha-Beta: מפגשים ישירים (ניצחון-תיקו-הפסד)', pd.DataFrame(rows))]


def _variants_table(games, variants, rivals):
    totals = stats.agent_table(games, variants)
    rows = []
    for name in variants:
        row = {'סוכן': name}
        for rival in rivals:
            row[f'מול {rival}'] = stats.versus(games, name, rival)[0]
        row['% נקודות'] = f'{totals.score_pct[name]:.1f}'
        row['זמן (ms)'] = f'{totals.ms[name]:.2f}'
        rows.append(row)
    return pd.DataFrame(rows)


def _question_4_heuristic():
    return [Table('הפרש דיסקיות (disc) מול היוריסטיקה שלנו, אותו עומק ואותן פתיחות',
                  _variants_table(stats.load_heuristic(), config.HEURISTIC_VARIANTS,
                                  config.HEURISTIC_RIVALS))]


def _question_4_c():
    return [Table(f'השפעת c, MCTS עם {config.C_ITERATIONS} איטרציות, אותן פתיחות',
                  _variants_table(stats.load_mcts_c(), config.C_VARIANTS, config.C_RIVALS))]


SECTIONS = [
    Section('setup', 'הגדרות הניסוי',
            'לפרט את גורמי היוריסטיקה ומשקליהם, מדיניות שבירת השוויון וסידור המהלכים, '
            'ולתעד חומרה, גרסת Python וזרעים. לדווח אם התקבלה התאמה בכל בדיקות הרצפים.',
            'מה כל גורם ביוריסטיקה מודד ולמה נבחר המשקל שלו. איך כל סוכן שובר שוויון. '
            'איך מסודרים המהלכים ב-Alpha-Beta.', _setup),
    Section('results', 'טבלת תוצאות בין הסוכנים',
            'לכל זוג סוכנים: ניצחונות, תיקו והפסדים, וזמן חישוב ממוצע לכל סוכן.',
            'משפט או שניים על מה שבולט בטבלה.', _results),
    Section('elo', 'גרף דירוג Elo ממוצע',
            'דירוג ממוצע על פני 10 ערבובים של סדר המשחקים, ומומלץ גם סטיית תקן.',
            'מה סטיית התקן אומרת, ומה היא לא אומרת (היא אינה רווח סמך).', _elo),
    Section('nodes', 'צמתים וזמני ריצה',
            'מספר צמתים ממוצע להחלטה בעומקים 2, 3, 4, והשוואה בין Minimax, Alpha-Beta '
            'בלי סידור ו-Alpha-Beta עם סידור.',
            'כמה חסך הגיזום, כמה הוסיף הסידור, ואיך זה משתנה עם העומק.', _nodes),
    Section('q1', 'שאלה 1: סדר Elo מול טבלת הניצחונות',
            'האם סדר הסוכנים לפי Elo תואם את טבלת הניצחונות? אם לא, הסבירו כיצד חוזק '
            'היריבים, תיקו וסדר העדכונים עשויים להשפיע.',
            'תשובה ישירה (כן או לא), ואז ההסבר. להשוות את ההפרשים לסטיית התקן.', _question_1),
    Section('q2', 'שאלה 2: Alpha-Beta עומק 2 מול 4',
            'מהו הפרש דירוג Elo בין Alpha-Beta בעומק 2 לעומק 4? שינוי ממוצע לרמה הוא '
            'ההפרש חלקי 2. אין להניח שתוספת עומק מביאה תוספת קבועה.',
            'ההפרש, מה המפגשים הישירים מוסיפים, ולמה אי אפשר להסיק ממנו על עומקים אחרים.',
            _question_2),
    Section('q3', 'שאלה 3: MCTS מול Alpha-Beta',
            'באילו מהתקציבים שנבדקו, אם בכלל, MCTS משתווה ל-Alpha-Beta בעומק 2 ובעומק 4? '
            'הביאו גם מפגשים ישירים. אין להסיק סף מדויק בין תקציבים שלא נבדקו.',
            'לענות בנפרד על עומק 2 ועל עומק 4, לפי Elo ולפי המפגשים הישירים.', _question_3),
    Section('q4a', 'שאלה 4א: השפעת פונקציית ההערכה',
            'השוו Alpha-Beta עם הפרש דיסקיות בלבד ועם היוריסטיקה שלכם, באותו עומק, מול '
            'אותם יריבים ובפתיחות תואמות.',
            'מי הצליחה יותר ומול מי, מה מחיר הזמן, ולמה הפרש דיסקיות מטעה באמצע המשחק.',
            _question_4_heuristic),
    Section('q4b', 'שאלה 4ב: קבוע החקירה c',
            'סכמו את השפעת קבוע החקירה בניסויי MCTS.',
            'איזה c הצליח יותר, האם ההבדל גדול ביחס למספר המשחקים, ומה c משנה בחיפוש.',
            _question_4_c),
]


# --- Figure -----------------------------------------------------------------

def elo_figure(ratings):
    """Dots with standard deviation. English labels: they are agent names."""
    ink, muted, grid, blue = '#191919', '#666666', '#e7e7e7', '#257de0'
    data = ratings.iloc[::-1]
    fig, ax = plt.subplots(figsize=(6.6, 0.27 * len(data) + 0.65), dpi=200)
    ax.axvline(config.ELO_START, color=muted, linewidth=0.8, linestyle=(0, (4, 3)), zorder=1)
    ax.errorbar(data.elo, range(len(data)), xerr=data['std'], fmt='o', markersize=7,
                color=blue, ecolor=blue, elinewidth=2, capsize=3, zorder=3)
    for y, (mean, std) in enumerate(zip(data.elo, data['std'])):
        ax.annotate(f'{mean:.0f} ± {std:.0f}', (mean + std, y), xytext=(8, 0),
                    textcoords='offset points', va='center', fontsize=8, color=ink,
                    bbox={'facecolor': 'white', 'edgecolor': 'none', 'pad': 1}, zorder=2)
    ax.set_yticks(range(len(data)), data.index, fontsize=8, color=ink)
    ax.tick_params(axis='x', labelsize=8, colors=muted)
    ax.tick_params(length=0)
    ax.set_xlabel(f'Mean Elo ± standard deviation (dashed line: start, {config.ELO_START})',
                  fontsize=8, color=muted)
    ax.grid(axis='x', color=grid, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.margins(x=0.13, y=0.08)
    ax.spines[:].set_visible(False)
    fig.tight_layout(pad=0.4)
    buffer = io.BytesIO()
    fig.savefig(buffer, format='png', facecolor='white')
    plt.close(fig)
    return buffer.getvalue()


# --- Word file --------------------------------------------------------------

HEBREW = re.compile('[\u0590-\u05ff]')
LATIN = re.compile(r'([+\-]?[A-Za-z0-9](?:[A-Za-z0-9 .,+\-*/=%()_×]*[A-Za-z0-9%])?)')


def _write(paragraph, text, size, bold=False, color=None):
    """Add text. In a Hebrew paragraph, English and numbers get their own runs."""
    hebrew = bool(HEBREW.search(text))
    if hebrew:
        paragraph._p.get_or_add_pPr().append(OxmlElement('w:bidi'))
    for piece in LATIN.split(text) if hebrew else [text]:
        if not piece:
            continue
        run = paragraph.add_run(piece)
        run.font.size = Pt(size)
        run.bold = bold
        if color:
            run.font.color.rgb = RGBColor.from_string(color)
        properties = run._r.get_or_add_rPr()
        complex_size = OxmlElement('w:szCs')
        complex_size.set(qn('w:val'), str(int(size * 2)))
        properties.append(complex_size)
        if bold:
            properties.append(OxmlElement('w:bCs'))
        if hebrew and not LATIN.fullmatch(piece):
            properties.append(OxmlElement('w:rtl'))
    return paragraph


def _add_paragraph(document, text, size=10, bold=False, color=None, after=3, keep=False):
    paragraph = document.add_paragraph()
    paragraph.paragraph_format.space_before = Pt(0)
    paragraph.paragraph_format.space_after = Pt(after)
    paragraph.paragraph_format.keep_with_next = keep
    return _write(paragraph, text, size, bold, color)


def _add_table(document, table):
    _add_paragraph(document, table.title, 9, bold=True, after=1, keep=True)
    data = table.data
    grid = document.add_table(rows=1 + len(data), cols=len(data.columns), style='Table Grid')
    grid._tbl.tblPr.append(OxmlElement('w:bidiVisual'))
    size = 7 if len(data.columns) > 7 else 8
    for r, values in enumerate([data.columns, *data.itertuples(index=False)]):
        for c, value in enumerate(values):
            paragraph = grid.cell(r, c).paragraphs[0]
            paragraph.paragraph_format.space_after = Pt(0)
            _write(paragraph, str(value) or '–', size, bold=r == 0)
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _add_paragraph(document, '', 4, after=2)


def collect(section):
    """Return the blocks of a section. Problems come back as exceptions in the list."""
    try:
        return section.build()
    except (stats.MissingResults, NotImplementedError) as problem:
        return [problem]


def missing_parts(answers):
    """What still has to be done before the report is complete."""
    missing = []
    for section in SECTIONS:
        for block in collect(section):
            if isinstance(block, Exception):
                missing.append((section.title, _problem_text(block)))
        if not answers.get(section.key, '').strip():
            missing.append((section.title, 'עוד לא נכתב טקסט'))
    return missing


def _problem_text(problem):
    if isinstance(problem, stats.MissingResults):
        return f'חסר קובץ תוצאות: {problem.filename}'
    return f'עוד לא מומשה הפונקציה {problem}'


def build_docx(answers):
    """Return the Word report as bytes. Missing data is marked in red, never filled in."""
    document = Document()
    page = document.sections[0]
    page.page_width, page.page_height = Cm(21), Cm(29.7)
    page.left_margin = page.right_margin = Cm(1.6)
    page.top_margin = page.bottom_margin = Cm(1.3)
    fonts = document.styles['Normal'].element.get_or_add_rPr().get_or_add_rFonts()
    for script in ('w:ascii', 'w:hAnsi', 'w:cs'):
        fonts.set(qn(script), 'Arial')

    _add_paragraph(document, 'תרגיל 3: רברסי וטורניר סוכנים', 14, bold=True)
    for section in SECTIONS:
        _add_paragraph(document, section.title, 11, bold=True, after=2, keep=True)
        for block in collect(section):
            if isinstance(block, Exception):
                _add_paragraph(document, f'[{_problem_text(block)}]', color='C00000')
            elif not block.in_report:
                continue
            elif isinstance(block, Text):
                _add_paragraph(document, block.text)
            elif isinstance(block, Table):
                _add_table(document, block)
            else:
                _add_paragraph(document, block.title, 9, bold=True, after=1, keep=True)
                document.add_picture(io.BytesIO(block.png), width=Cm(13))
                picture = document.paragraphs[-1]
                picture.alignment = WD_ALIGN_PARAGRAPH.CENTER
                picture.paragraph_format.space_after = Pt(3)
        answer = answers.get(section.key, '').strip()
        if answer:
            for line in filter(str.strip, answer.splitlines()):
                _add_paragraph(document, line.strip())
        else:
            _add_paragraph(document, '[עוד לא נכתב טקסט]', color='C00000')
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()
