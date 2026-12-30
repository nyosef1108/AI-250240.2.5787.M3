<div dir="rtl">

# תרגיל 3: רברסי וטורניר סוכנים

מנוע רברסי, סוכני Minimax, Alpha-Beta ו-MCTS, טורניר עם דירוג Elo, ואפליקציית Streamlit שמציגה את התוצאות ומפיקה את הדוח.

## הרצה

</div>

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python checks.py                 # checks against the assignment
streamlit run app.py             # the app

python experiments.py sequences  # part A
python experiments.py nodes      # parts D, E
python experiments.py trial      # 56 games and a time estimate
python experiments.py tournament # 560 games
python experiments.py heuristic  # question 4
python experiments.py mcts-c     # question 4
```

<div dir="rtl">

הרצת משחקים שנעצרה ממשיכה מהמשחק האחרון שנשמר כשמריצים שוב את אותה פקודה. התוספת `--workers 4` מריצה ארבעה משחקים במקביל. זה מהיר יותר, אבל הזמנים הנמדדים עלולים לגדול מעט.

## הקבצים

| קובץ | תוכן |
|---|---|
| `reversi.py` | חלק א: חוקי המשחק |
| `heuristics.py` | חלק ב: פונקציית ההערכה והמשקלים |
| `game.py`, `agents.py` | חלק ג: ניהול משחק והסוכנים |
| `search.py` | חלקים ד, ה: Minimax ו-Alpha-Beta |
| `mcts.py` | חלק ו: MCTS |
| `tournament.py`, `elo.py` | חלק ז: פתיחות, לוח משחקים ודירוג |
| `config.py` | כל הפרמטרים והזרע האקראי |
| `checks.py`, `test_reversi.py` | בדיקות מול דרישות התרגיל |
| `runner.py`, `experiments.py` | הרצת הניסויים ושמירתם ב-`results/` |
| `stats.py`, `report.py` | הטבלאות, הגרף וקובץ ה-Word |
| `app.py` | האפליקציה |
| `report/answers.json` | הטקסטים שנכתבו לדוח |

## קובצי התוצאות

כל שורה ב-`results/tournament_games.csv` היא משחק אחד: מזהה משחק ופתיחה, הסוכנים וצבעיהם, המנצח או `draw`, מספר הדיסקיות, מספר ההחלטות, זמן החישוב הכולל בשניות, צמתים ודילוגים כפויים. הזמן הממוצע להחלטה הוא `seconds` חלקי `decisions`. הפתיחות עצמן נשמרות ב-`tournament_openings.json`, והפרמטרים, הזרע, החומרה וגרסת Python ב-`tournament_meta.json`.

## העלאה לגיט

יוצרים ב-GitHub מאגר חדש וריק, ומריצים מתוך התיקייה הזו:

</div>

```bash
git init -b main
git add .
git commit -m "Reversi assignment skeleton"
git remote add origin https://github.com/USER/REPO.git
git push -u origin main
```

<div dir="rtl">

## פריסה ב-Streamlit Community Cloud

1. נכנסים ל-[share.streamlit.io](https://share.streamlit.io) עם חשבון GitHub ולוחצים על Create app.
2. בוחרים את המאגר, את הענף `main` ואת הקובץ `app.py`.
3. תחת Advanced settings בוחרים גרסת Python (מומלץ 3.12 ומעלה), ולוחצים על Deploy.

את הניסויים מריצים במחשב האישי ומעלים את `results/` לגיט. טקסט שנכתב באפליקציה הפרוסה לא נשמר בשרת, ולכן כותבים מקומית או מורידים את `answers.json` ומעלים אותו לתיקייה `report`.

</div>
