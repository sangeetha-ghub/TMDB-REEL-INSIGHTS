# 🎬 Reel Insights — End-to-End EDA of the Global Movie Industry (TMDB)

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-150458?logo=pandas&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?logo=streamlit&logoColor=white)
![Plotly](https://img.shields.io/badge/Plotly-3F4F75?logo=plotly&logoColor=white)

**SQL • Python (Pandas) • Visualization • Streamlit**: Media & Entertainment / Box-Office Analytics

An end-to-end analytics pipeline that turns six relational TMDB CSVs (~2,500 movies) into a cleaned
SQLite database, 10 SQL analyses, 10 Pandas analyses, 13 visualizations and a 3-page Streamlit app.

```
data/*.csv ──► 01 Clean & validate ──► SQLite (data/tmdb.db) ──┬─► 02 SQL analysis (10 Qs)
                                                              ├─► 03 Pandas analysis (10 Qs)
                                                              ├─► 04 Visualizations (13 charts)
                                                              └─► app.py  Filters · Dashboard · Query Explorer
```

## 📸 App preview

| Dashboard (filtered to Animation + Family) | Query Explorer |
|---|---|
| ![Dashboard](docs/screenshots/dashboard.png) | ![Query Explorer](docs/screenshots/query_explorer.png) |

<details><summary>Filters page</summary>

![Filters](docs/screenshots/filters.png)
</details>

---

## 🚀 Quick start

Requires **Python 3.10+**.

```bash
git clone <your-repo-url>
cd <repo-folder>
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

streamlit run app.py               # opens on http://localhost:8501
```

The repository already includes the executed notebooks and the built database (`data/tmdb.db`), so the app
runs straight away. To rebuild everything from the raw CSVs:

```bash
python scripts/run_pipeline.py     # executes notebooks 01 → 04 in order and rebuilds data/tmdb.db
```

You can also open the notebooks in Jupyter and run them in order (01 must run first, because it builds the database).

> **Data.** `data/` holds the six provided CSVs: 2,509 movie rows (1921–2026), 19 genres, 6.9K genre links,
> 24.9K cast, 7.3K crew and 41.7K keyword rows.

---

## 📁 Project structure

| Path | Purpose |
|---|---|
| `data/` | 6 source CSVs, `tmdb.db` (SQLite), `movies_analysis.csv` (analysis-ready table from nb 03) |
| `notebooks/01_data_cleaning.ipynb` | Profile → clean (types, dups, placeholders, orphans) → validate → load SQLite → JOIN smoke test |
| `notebooks/02_sql_analysis.ipynb` | 10 SQL questions via `sqlite3` (JOINs, GROUP BY/HAVING, subqueries) |
| `notebooks/03_pandas_analysis.ipynb` | 10 Pandas questions: missing financials, ROI, outliers, anomalies |
| `notebooks/04_visualizations.ipynb` | 4 univariate, 4 bivariate, 5 multivariate charts (Matplotlib, Seaborn, Plotly). Plotly charts also embed a static PNG so they display on GitHub |
| `app.py` | Streamlit app: **Filters**, **Dashboard**, **Query Explorer** (reads SQLite, read-only) |
| `.streamlit/config.toml` | Streamlit settings: turns off Streamlit's first-run email sign-up prompt and usage-stats collection |
| `src/db.py` | Schema DDL (PK/FK/indexes), connection and load helpers |
| `src/queries.py` | The 10 SQL queries: single source used by notebook 02 **and** the app |
| `src/insights.py` | Written insight for every analysis block |
| `scripts/run_pipeline.py` | Runs notebooks 01 → 04 end-to-end |
| `scripts/make_notebooks.py` | Builds the notebook cells from one script, so code and insight text stay version-controlled and diff-friendly |
| `reports/figures/` | PNG exports of all 13 charts |
| `docs/screenshots/` | App screenshots used in this README |

## 🧹 Key data decisions

- **Duplicates:** 59 exact duplicate rows were removed (6 movies, 10 genre links, 15 cast, 8 crew, 20 keywords).
  The cast and crew duplicates also repeat their `cast_row_id`/`crew_row_id`, so the surrogate keys are only unique after cleaning.
- **Orphans:** none were found. Orphan checks still run as a gate, and FK checks run after the load.
- **Budget/revenue = 0 means unknown, not free.** The database keeps raw values. For analysis, 0 and implausible
  values below $1,000 (e.g. *The Emoji Movie* revenue = $216) become NaN. Financial metrics use the
  **2,369 films** with both figures, and everything else uses all 2,503.
- **Curated sample:** every film has at least 475 votes, so this is a set of well-known titles. Profitability
  and ratings are higher than for TMDB overall, and 2020+ counts are incomplete.
- SQL averages use `NULLIF(col, 0)`, so unknown figures are excluded rather than averaged in as $0.
- **Database choice:** SQLite (via `sqlite3`), which needs no server, so the project runs anywhere with one command. The DDL in `src/db.py` uses standard types (`VARCHAR`, `BIGINT`, `DATE`) and ports to MySQL or PostgreSQL easily.

---

## 🏆 Top 5 insights & recommendations

**1. Budget buys box-office scale, not quality.**
Budget and revenue correlate strongly (Spearman ≈ 0.70), but budget and rating are slightly *negatively*
related (−0.22), and rating has no link to revenue (−0.07). The 58 long-runtime films rate **7.80 vs 6.92**
for normal-length films.
→ *Use budget for revenue forecasting, never as a proxy for critical reception.*

**2. Animation, Family and Adventure captured the revenue growth.**
Average Animation revenue rose from **$77M (1980s) to $502M (2010s)**, Family reached $489M in the 2020s, and
Drama, Horror and Thriller stayed at about $100–200M for five decades. Nine of the top-10 grossers are
Adventure-tagged, and two of them are family-animation sequels (*Zootopia 2*, *Inside Out 2*).
Animation and Family average about 4× their budget, versus about 3.3× for Action.
→ *For a billion-dollar ceiling, invest in IP-driven spectacle or family animation franchises.*

**3. Small budgets give the best return, big budgets the most reliable one.**
Median ROI falls from **8.2× under $5M to 1.8× at $100M+**, while the profitable share rises from 91% to 94%.
Horror has the highest median ROI by primary genre (**4.4×**), and the top-15 ROI list is classic Disney
animation, cult hits and low-budget horror (*Saw*, *Insidious*).
→ *Portfolio strategy: many cheap genre bets for return, a few tentpoles for absolute profit.*

**4. Prestige and profit are different goals, and "flops" need a channel check.**
War (7.36), History and Music rate highest, and Horror (6.62) and Action rate lowest, the reverse of the revenue
ranking. 273 films had above-average budgets but below-average revenue, and 54 lost about **$3.1B**. Several
of these are streaming-first releases with token revenue (*The Gray Man*, *The Tomorrow War*), not real
box-office failures.
→ *Add a release-channel flag before judging profitability. Streaming platforms seeking acclaim should
license prestige catalogues.*

**5. Popularity measures *now*, vote count measures *lifetime*.**
The two are only moderately linked (ρ ≈ 0.63). The highest popularity-to-votes outliers are almost all
**2026 releases**, and older franchise entries (*X-Men*, *Jurassic Park III*) have huge vote counts but little
current buzz. Separately, the 475-vote floor means figures like "92% profitable" describe well-known films only.
→ *Treat popularity as a trending signal and vote count as a durability signal, and report KPIs with
their sample caveat.*

---

## 🖥️ Streamlit app

| Page | Features |
|---|---|
| **Filters** | Genre multiselect, release-year range, minimum-rating slider, language selectbox. Stored in `st.session_state` and persist across pages. Live match count, preview table, reset button. The sidebar shows the live count on every page. |
| **Dashboard** | 4 KPI cards (movies, genres, actors, avg rating), top 10 by revenue, genre donut, budget-vs-revenue bubble chart (log axes, break-even line), and an auto-generated insight for the current filter. |
| **Query Explorer** | Dropdown of the 10 saved SQL questions, each shown with its SQL, `st.dataframe` result, chart and insight box. Q8 has a director picker. Includes a **custom read-only SQL** box. |

---

## 🛠️ Tech stack

Python · Pandas · NumPy · SQLite (`sqlite3`) · Matplotlib · Seaborn · Plotly · Streamlit · Jupyter

Data source: [TMDB](https://www.themoviedb.org/). This product uses the TMDB API but is not endorsed or certified by TMDB.
