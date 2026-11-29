"""Generates notebooks 01-04 from cell definitions (keeps them diff-friendly).
Run:  python scripts/make_notebooks.py && jupyter nbconvert --execute --inplace notebooks/*.ipynb
"""
from pathlib import Path
import nbformat as nbf
import sys; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.insights import INS  # written insight text, kept separate from code

NB_DIR = Path(__file__).resolve().parents[1] / "notebooks"
NB_DIR.mkdir(exist_ok=True)


def md(s): return nbf.v4.new_markdown_cell(s.strip())
def code(s): return nbf.v4.new_code_cell(s.strip())
def ins(key): return md(f"> **💡 Insight / Recommendation** — {INS[key]}")


def save(name, cells):
    nb = nbf.v4.new_notebook()
    nb.cells = cells
    nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
    nbf.write(nb, NB_DIR / name)
    print("wrote", name)


SETUP = """
# --- Project setup: make src/ importable from the notebooks folder ---
import sys, warnings
from pathlib import Path
ROOT = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
sys.path.insert(0, str(ROOT))
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
pd.set_option("display.max_columns", 30)
pd.set_option("display.width", 160)
pd.set_option("display.float_format", "{:,.2f}".format)
DATA = ROOT / "data"
"""

# ============================================================== 01 CLEANING
nb01 = [
    md("""
# 01 · Data Cleaning & Database Load
**Reel Insights — End-to-End EDA of the Global Movie Industry (TMDB)**

Pipeline stage: **raw CSVs → inspect → clean → validate → SQLite**

1. Load the six relational CSVs
2. Inspect shape, dtypes and nulls
3. Clean each table (types, duplicates, placeholders, orphans)
4. Load into SQLite with PK/FK constraints
5. Smoke-test with a 3-table JOIN"""),
    code(SETUP),
    md("## 1. Load the six CSVs"),
    code("""
# Read every provided CSV into a dict of DataFrames and report its shape
TABLES = ["movies", "genres", "movie_genres", "cast", "crew", "movie_keywords"]
raw = {t: pd.read_csv(DATA / f"{t}.csv") for t in TABLES}
for t, df in raw.items():
    print(f"{t:15s} shape={df.shape}")
"""),
    md("## 2. Inspect dtypes and null counts"),
    code("""
# One compact profile per table: dtype, nulls, null %, distinct values
def profile(df):
    return pd.DataFrame({
        "dtype": df.dtypes.astype(str),
        "nulls": df.isna().sum(),
        "null_%": (df.isna().mean() * 100).round(2),
        "distinct": df.nunique(),
    })

for t, df in raw.items():
    print(f"\\n===== {t} =====")
    display(profile(df))
"""),
    code("""
# Placeholder values that are NOT nulls but mean 'unknown' in TMDB
m = raw["movies"]
print("budget == 0       :", (m.budget == 0).sum())
print("revenue == 0      :", (m.revenue == 0).sum())
print("runtime == 0      :", (m.runtime == 0).sum())
print("vote_count == 0   :", (m.vote_count == 0).sum())
print("status values     :", m.status.value_counts().to_dict())
print("exact dup rows    :", {t: int(df.duplicated().sum()) for t, df in raw.items()})
"""),
    ins("01_inspect"),
    md("## 3. Clean each table"),
    md("### 3.1 movies"),
    code("""
movies = raw["movies"].copy()
before = len(movies)

# Exact duplicates, then any remaining duplicate primary keys (keep first)
movies = movies.drop_duplicates()
movies = movies.drop_duplicates(subset="movie_id", keep="first")

# Types
movies["movie_id"] = movies["movie_id"].astype("int64")
movies["release_date"] = pd.to_datetime(movies["release_date"], errors="coerce")
for col in ["budget", "revenue", "vote_count"]:
    movies[col] = movies[col].fillna(0).astype("int64")

# Text tidy-up
for col in ["title", "original_language", "status", "overview"]:
    movies[col] = movies[col].astype("string").str.strip()

# runtime: 0 means 'unknown' -> NULL (a 0-minute film is impossible)
movies["runtime"] = movies["runtime"].replace(0, np.nan).astype("Int64")

# budget / revenue: 0 is kept AS-IS here (TMDB's 'unknown' marker).
# The treatment decision is made explicitly in 03_pandas_analysis (Q2).

print(f"movies: {before:,} -> {len(movies):,} rows  (removed {before-len(movies)} duplicates)")
movies.dtypes
"""),
    md("### 3.2 genres & movie_genres"),
    code("""
genres = raw["genres"].drop_duplicates().copy()
genres["genre_id"] = genres["genre_id"].astype("int64")
genres["genre_name"] = genres["genre_name"].str.strip()

mg = raw["movie_genres"].copy()
b = len(mg)
mg = mg.drop_duplicates().astype("int64")
dup = b - len(mg)
# Orphans: movie or genre that does not exist in the parent table
mask = mg.movie_id.isin(movies.movie_id) & mg.genre_id.isin(genres.genre_id)
movie_genres = mg[mask]
print(f"movie_genres: {b:,} -> {len(movie_genres):,}  (dups={dup}, orphans={(~mask).sum()})")
"""),
    md("### 3.3 cast, crew, movie_keywords (child tables)"),
    code("""
# Shared cleaner for the three child tables (cast, crew, movie_keywords)
def clean_child(df, name, key_cols):
    \"\"\"Drop exact dups (ignoring the surrogate key) and orphan movie_ids.\"\"\"
    b = len(df)
    df = df.drop_duplicates(subset=key_cols).copy()
    dups = b - len(df)
    orphan = ~df["movie_id"].isin(movies["movie_id"])
    df = df[~orphan]
    print(f"{name:15s} {b:>7,} -> {len(df):>7,}  (dups={dups}, orphans={orphan.sum()})")
    return df

cast = clean_child(raw["cast"], "cast",
                   ["movie_id", "person_id", "actor_name", "character_name", "cast_order"])
cast = cast.astype({"movie_id": "int64", "person_id": "int64", "cast_order": "int64"})
cast["actor_name"] = cast["actor_name"].str.strip()
# character_name has a few true nulls (uncredited roles). Keep them as NULL rather than
# inventing a value: the column is descriptive only and is not used in any analysis.
print("cast.character_name nulls kept as NULL:", cast["character_name"].isna().sum())

crew = clean_child(raw["crew"], "crew", ["movie_id", "person_id", "job"])
crew = crew.astype({"movie_id": "int64", "person_id": "int64"})

movie_keywords = clean_child(raw["movie_keywords"], "movie_keywords", ["movie_id", "keyword_id"])
movie_keywords = movie_keywords.astype({"movie_id": "int64", "keyword_id": "int64"})
"""),
    md("## 4. Validate the cleaned model"),
    code("""
# Integrity checks on the cleaned model -- every row should read True
clean = dict(movies=movies, genres=genres, movie_genres=movie_genres,
             cast=cast, crew=crew, movie_keywords=movie_keywords)

checks = {
    "movies PK unique":           movies.movie_id.is_unique,
    "genres PK unique":           genres.genre_id.is_unique,
    "movie_genres PK unique":     not movie_genres.duplicated(["movie_id", "genre_id"]).any(),
    "keywords PK unique":         not movie_keywords.duplicated(["movie_id", "keyword_id"]).any(),
    "no orphan cast":             cast.movie_id.isin(movies.movie_id).all(),
    "no orphan crew":             crew.movie_id.isin(movies.movie_id).all(),
    "no orphan keywords":         movie_keywords.movie_id.isin(movies.movie_id).all(),
    "vote_average within 0-10":   movies.vote_average.between(0, 10).all(),
    "no negative budget/revenue": (movies[["budget", "revenue"]] >= 0).all().all(),
}
pd.Series(checks, name="passed").to_frame()
"""),
    code("""
# Before/after row counts per table, to document exactly what cleaning removed
summary = pd.DataFrame({
    "raw_rows":   {t: len(raw[t]) for t in TABLES},
    "clean_rows": {t: len(clean[t]) for t in TABLES},
})
summary["removed"] = summary.raw_rows - summary.clean_rows
summary
"""),
    ins("01_clean"),
    md("## 5. Load into SQLite\nSchema DDL (PKs, FKs, indexes) lives in `src/db.py`; parents are loaded before children so FK constraints are satisfied."),
    code("""
# Create the schema (PK/FK/indexes) and insert the cleaned tables via sqlite3
from src.db import build_database, DB_PATH
conn = build_database(clean)
print("Database written to", DB_PATH.relative_to(ROOT))
pd.read_sql_query(
    "SELECT name AS table_name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'", conn)
"""),
    code("""
# Row counts in the DB must match the cleaned DataFrames
db_counts = {t: conn.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0] for t in TABLES}
assert db_counts == {t: len(clean[t]) for t in TABLES}, "row-count mismatch!"
print("FK violations:", conn.execute("PRAGMA foreign_key_check").fetchall())
db_counts
"""),
    md("## 6. Smoke test — 3-table JOIN"),
    code("""
# Test query: movies -> movie_genres -> genres JOIN confirms the load worked
pd.read_sql_query(\"\"\"
SELECT g.genre_name, COUNT(*) AS movies
FROM movies m
JOIN movie_genres mg ON mg.movie_id = m.movie_id
JOIN genres g        ON g.genre_id  = mg.genre_id
GROUP BY g.genre_name
ORDER BY movies DESC
LIMIT 5\"\"\", conn)
"""),
    ins("01_db"),
    code("conn.close()"),
]

# ============================================================== 02 SQL
nb02 = [
    md("""
# 02 · SQL Analysis — 10 Questions
Connection: **sqlite3** against `data/tmdb.db` (built in notebook 01).

The SQL text for every question is stored once in `src/queries.py`, so the Streamlit
**Query Explorer** runs exactly the same statements shown here.

> **Convention:** TMDB records an unknown budget/revenue as `0`. Financial averages
> use `NULLIF(col, 0)` so unknown values are excluded rather than averaged in as $0."""),
    code(SETUP),
    code("""
# Connect with sqlite3 and pull the 10 saved queries (shared with the Streamlit app)
import sqlite3
from src.db import DB_PATH
from src.queries import SAVED_QUERIES

conn = sqlite3.connect(DB_PATH)
Q = list(SAVED_QUERIES.values())

def ask(i):
    \"\"\"Print the SQL for question i (1-based) and return its result.\"\"\"
    q = Q[i - 1]
    print(f"-- Concept: {q['concept']}{q['sql']}")
    return pd.read_sql_query(q["sql"], conn, params=q.get("params"))
"""),
]
sql_titles = [
    "Q1 · Action movies released after 2015",
    "Q2 · Top 10 highest-grossing movies and their genres",
    "Q3 · Average budget & revenue per genre",
    "Q4 · Top 10 actors by number of movies",
    "Q5 · Directors with more than 3 movies",
    "Q6 · Top 10 most frequent keywords",
    "Q7 · Above-average budget but below-average revenue",
    "Q8 · Actors in movies directed by Christopher Nolan",
    "Q9 · Highest-rated genre (≥ 20 movies)",
    "Q10 · Top 10 movies by keyword count",
]
for i, t in enumerate(sql_titles, 1):
    nb02 += [md(f"## {t}"), code(f"# Run saved query Q{i} and preview the result\nq{i} = ask({i})\nprint(len(q{i}), 'rows')\nq{i}.head(15)")]
    if i == 7:
        nb02.append(code("# Movies in Q7 that lost money outright (revenue below budget)\nloss = q7[q7.profit < 0]\nprint(f'{len(loss)} of {len(q7)} lost money outright; combined loss ${-loss.profit.sum()/1e9:.2f}B')"))
    nb02.append(ins(f"02_q{i}"))
nb02 += [md("## Summary"), ins("02_summary"), code("conn.close()")]

# ============================================================== 03 PANDAS
nb03 = [
    md("""
# 03 · Pandas Analysis — 10 Questions
Tables are read from the SQLite database (the single source of truth after cleaning)."""),
    code(SETUP),
    code("""
# Load the cleaned tables from SQLite -- the database is the single source of truth
from src.db import get_conn
conn = get_conn()
movies = pd.read_sql_query("SELECT * FROM movies", conn, parse_dates=["release_date"])
genres = pd.read_sql_query("SELECT * FROM genres", conn)
movie_genres = pd.read_sql_query("SELECT * FROM movie_genres", conn)
cast = pd.read_sql_query('SELECT * FROM "cast"', conn)
crew = pd.read_sql_query("SELECT * FROM crew", conn)
keywords = pd.read_sql_query("SELECT * FROM movie_keywords", conn)
movies["year"] = movies.release_date.dt.year.astype("Int64")
print(movies.shape)
"""),
    # Q1
    md("## Q1 · Unique movies, genres, cast members and crew members"),
    code("""
# Distinct entity counts; people are counted by person_id, not by name
counts = pd.Series({
    "unique movies":          movies.movie_id.nunique(),
    "unique genres":          genres.genre_id.nunique(),
    "genres actually used":   movie_genres.genre_id.nunique(),
    "unique cast members":    cast.person_id.nunique(),
    "unique crew members":    crew.person_id.nunique(),
    "unique directors":       crew.loc[crew.job == "Director", "person_id"].nunique(),
    "people in both cast & crew": len(set(cast.person_id) & set(crew.person_id)),
}, name="count")
counts.to_frame()
"""),
    ins("03_q1"),
    # Q2
    md("## Q2 · Missing / zero budget & revenue — and the treatment decision"),
    code("""
# Flag zero/missing financials and cross-tabulate budget vs revenue gaps
fin = movies.assign(
    budget_missing = movies.budget.isna() | (movies.budget == 0),
    revenue_missing = movies.revenue.isna() | (movies.revenue == 0),
)
crosstab = pd.crosstab(fin.budget_missing, fin.revenue_missing,
                       rownames=["budget missing"], colnames=["revenue missing"], margins=True)
display(crosstab)

missing_any = fin[fin.budget_missing | fin.revenue_missing]
print(f"{len(missing_any):,} of {len(movies):,} movies ({len(missing_any)/len(movies):.1%}) lack a usable budget or revenue")
missing_any[["title", "year", "budget", "revenue", "vote_count"]].head(10)
"""),
    code("""
# Are the 'missing finance' movies different?  Compare their profile to complete ones.
fin.groupby(fin.budget_missing | fin.revenue_missing)[["vote_count", "popularity", "vote_average"]].median() \\
   .rename(index={False: "complete finance", True: "missing finance"})
"""),
    code("""
# Second issue: implausibly tiny non-zero values (e.g. budget = $1 or $7).
# These are data-entry errors (figures typed in $ millions) and would explode ROI.
tiny = movies[((movies.budget > 0) & (movies.budget < 1_000)) |
              ((movies.revenue > 0) & (movies.revenue < 1_000))]
print(f"{len(tiny)} movies have a budget or revenue below $1,000:")
display(tiny[["title", "year", "budget", "revenue"]])
"""),
    code("""
# DECISION: in an analysis copy, treat 0 AND values < $1,000 as unknown (NaN).
#  * financial metrics (profit, ROI, budget/revenue charts) use only rows with BOTH figures known
#  * non-financial analysis (ratings, genres, cast, runtime) keeps ALL movies
#  * the database keeps the original values untouched (raw fidelity)
movies["budget_clean"]  = movies.budget.where(movies.budget >= 1_000)
movies["revenue_clean"] = movies.revenue.where(movies.revenue >= 1_000)
movies["has_financials"] = movies.budget_clean.notna() & movies.revenue_clean.notna()
print("Movies usable for financial analysis:", movies.has_financials.sum())
"""),
    ins("03_q2"),
    # Q3
    md("## Q3 · Profit and ROI for every movie with valid financials"),
    code("""
finv = movies[movies.has_financials].copy()
finv["profit"] = finv.revenue_clean - finv.budget_clean
finv["roi"] = finv.profit / finv.budget_clean          # 1.0 = 100% return
print(f"{len(finv):,} movies | median ROI {finv.roi.median():.2f}x | "
      f"{(finv.profit > 0).mean():.1%} profitable")
finv.sort_values("profit", ascending=False)[["title", "year", "budget", "revenue", "profit", "roi"]].head(10)
"""),
    code("""
# Distribution of ROI -- heavily right-skewed, so medians are the honest summary
finv.roi.describe(percentiles=[.1, .25, .5, .75, .9]).to_frame("roi").T
"""),
    ins("03_q3"),
    # Q4
    md("## Q4 · Top 15 movies by ROI (budget ≥ $1M)"),
    code("""
# Rank by ROI, restricted to budgets of at least $1M to avoid tiny-budget noise
top_roi = (finv[finv.budget_clean >= 1_000_000]
           .nlargest(15, "roi")[["title", "year", "budget", "revenue", "profit", "roi"]])
top_roi
"""),
    code("""
# ROI by budget band -- does spending more buy a better return?
finv["budget_band"] = pd.cut(finv.budget_clean, [0, 5e6, 20e6, 50e6, 100e6, 1e10],
                             labels=["<$5M", "$5-20M", "$20-50M", "$50-100M", "$100M+"])
finv.groupby("budget_band", observed=True).agg(
    movies=("roi", "size"), median_roi=("roi", "median"),
    pct_profitable=("profit", lambda s: (s > 0).mean()),
    median_revenue=("revenue_clean", "median")).round(2)
"""),
    ins("03_q4"),
    # Q5
    md("## Q5 · Movies released per year — peak year"),
    code("""
# Count releases per year and find the peak year
per_year = movies.dropna(subset=["year"]).groupby("year").size().rename("movies")
peak = per_year.idxmax()
print(f"Peak year: {int(peak)} with {per_year.max()} movies")
print(f"Range: {int(per_year.index.min())}–{int(per_year.index.max())}")
per_year.sort_values(ascending=False).head(10).to_frame()
"""),
    code("""
# Decade view smooths year-to-year noise
(movies.dropna(subset=["year"])
       .assign(decade=lambda d: (d.year // 10 * 10).astype(int))
       .groupby("decade").size().rename("movies").to_frame().T)
"""),
    ins("03_q5"),
    # Q6
    md("## Q6 · Runtime outliers (IQR method)"),
    code("""
# IQR rule: outlier if runtime < Q1 - 1.5*IQR or > Q3 + 1.5*IQR
rt = movies.runtime.dropna()
q1, q3 = rt.quantile([.25, .75])
iqr = q3 - q1
lo, hi = q1 - 1.5 * iqr, q3 + 1.5 * iqr
print(f"Q1={q1:.0f}, Q3={q3:.0f}, IQR={iqr:.0f} -> normal range {lo:.0f}–{hi:.0f} min")

outliers = movies[(movies.runtime < lo) | (movies.runtime > hi)].copy()
outliers["side"] = np.where(outliers.runtime > hi, "long", "short")
print(outliers.side.value_counts().to_dict())
outliers.sort_values("runtime", ascending=False)[["title", "year", "runtime", "side", "vote_average"]].head(15)
"""),
    code("""
# Do long films rate differently?
movies.assign(band=np.select([movies.runtime < lo, movies.runtime > hi], ["short outlier", "long outlier"], "normal")) \\
      .query("vote_count >= 50").groupby("band").vote_average.agg(["count", "mean"]).round(2)
"""),
    ins("03_q6"),
    # Q7
    md("## Q7 · Primary genre and average popularity\n`movie_genres` has no ordering column, so the **first genre listed** = the first row for each movie in the source file order (preserved by SQLite rowid)."),
    code("""
# Keep the first listed genre per movie (source order = SQLite rowid)
mg_ordered = pd.read_sql_query(
    "SELECT movie_id, genre_id FROM movie_genres ORDER BY rowid", conn)
primary = (mg_ordered.drop_duplicates("movie_id", keep="first")
                     .merge(genres, on="genre_id")
                     .rename(columns={"genre_name": "primary_genre"})[["movie_id", "primary_genre"]])
movies = movies.merge(primary, on="movie_id", how="left")
movies["primary_genre"] = movies.primary_genre.fillna("Unknown")

pop = (movies.groupby("primary_genre")
             .agg(movies=("movie_id", "count"),
                  mean_popularity=("popularity", "mean"),
                  median_popularity=("popularity", "median"))
             .sort_values("median_popularity", ascending=False))
pop
"""),
    ins("03_q7"),
    # Q8
    md("## Q8 · Top 10 most prolific actors and their average rating"),
    code("""
# Movie count and mean rating per actor (one row per actor-movie pair)
rated = movies.loc[movies.vote_count > 0, ["movie_id", "vote_average"]]
actor = (cast.drop_duplicates(["person_id", "movie_id"])
             .merge(rated, on="movie_id", how="left")
             .groupby(["person_id", "actor_name"])
             .agg(movies=("movie_id", "nunique"), avg_rating=("vote_average", "mean"))
             .reset_index()
             .sort_values(["movies", "avg_rating"], ascending=False)
             .head(10))
print("Dataset avg rating:", round(rated.vote_average.mean(), 2))
actor[["actor_name", "movies", "avg_rating"]]
"""),
    ins("03_q8"),
    # Q9
    md("## Q9 · Titles appearing more than once — duplicates or remakes?"),
    code("""
# Normalise titles (case, punctuation, whitespace) so near-identical titles are caught too
movies["title_norm"] = movies.title.str.lower().str.replace(r"[^a-z0-9 ]", "", regex=True).str.strip()
dupe_titles = (movies[movies.duplicated("title_norm", keep=False)]
               .sort_values(["title_norm", "year"])[["title", "title_norm", "year", "movie_id", "vote_average", "budget"]])
print(f"{dupe_titles.title_norm.nunique()} titles appear more than once ({len(dupe_titles)} rows)")
grouped = (dupe_titles.groupby("title_norm")
           .agg(times=("movie_id", "size"),
                years=("year", lambda s: ", ".join(str(int(y)) for y in s.dropna())),
                year_gap=("year", lambda s: s.max() - s.min())))
grouped["verdict"] = np.where(grouped.year_gap == 0, "same year → check", "different films (remake, reboot or same-title)")
grouped
"""),
    ins("03_q9"),
    # Q10
    md("## Q10 · Popularity vs vote count — movies that break the pattern\nFit log(popularity) ~ log(vote_count) and flag residuals beyond ±2σ."),
    code("""
# Fit log(popularity) ~ log(vote_count); flag residuals beyond +/- 2 standard deviations
d = movies[(movies.vote_count > 0) & (movies.popularity > 0)].copy()
x, y = np.log1p(d.vote_count), np.log1p(d.popularity)
slope, intercept = np.polyfit(x, y, 1)
d["resid"] = y - (slope * x + intercept)
sd = d.resid.std()
print(f"log-log fit: slope={slope:.2f}, r={np.corrcoef(x, y)[0,1]:.2f}, resid σ={sd:.2f}")

d["anomaly"] = np.select([d.resid > 2*sd, d.resid < -2*sd],
                         ["high popularity / low votes", "low popularity / high votes"], "")
anom = d[d.anomaly != ""].sort_values("resid", ascending=False)
print(anom.anomaly.value_counts().to_dict())
anom[["title", "year", "popularity", "vote_count", "anomaly"]].head(8)
"""),
    code("anom[['title', 'year', 'popularity', 'vote_count', 'anomaly']].tail(8)"),
    ins("03_q10"),
    md("## Save analysis-ready table for notebook 04"),
    code("""
# Persist the analysis-ready table (with cleaned financials + primary genre) for notebook 04
cols = ["movie_id", "title", "year", "original_language", "runtime", "budget_clean", "revenue_clean",
        "has_financials", "popularity", "vote_average", "vote_count", "primary_genre"]
movies[cols].to_csv(DATA / "movies_analysis.csv", index=False)
conn.close()
print("Saved data/movies_analysis.csv")
"""),
]

# ============================================================== 04 VIZ
nb04 = [
    md("""
# 04 · Visualizations — Univariate, Bivariate, Multivariate
Matplotlib + Seaborn for static charts, Plotly for interactive ones.
Uses `movies_analysis.csv` from notebook 03 (budget/revenue zeros already set to NaN)."""),
    code(SETUP),
    code("""
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import seaborn as sns
import plotly.express as px
import plotly.io as pio
from src.db import get_conn

# Interactive Plotly output does not render on GitHub, so also embed a static PNG when
# kaleido (Plotly's image exporter) is available; fall back to interactive-only otherwise.
try:
    pio.to_image(px.bar(x=[0], y=[0]), format="png")
    pio.renderers.default = "notebook_connected+png"
    STATIC_PLOTLY = True
except Exception:
    pio.renderers.default = "notebook_connected"
    STATIC_PLOTLY = False

def show_plotly(fig, name):
    # Display a Plotly figure and, when possible, save a PNG copy to reports/figures
    fig.update_layout(width=1000, height=600)
    if STATIC_PLOTLY:
        fig.write_image(FIG / f"{name}.png", scale=1)
    fig.show()
sns.set_theme(style="whitegrid", context="notebook")
plt.rcParams["savefig.bbox"] = "tight"   # keep axis labels inside saved PNGs
FIG = ROOT / "reports" / "figures"; FIG.mkdir(parents=True, exist_ok=True)
money = mtick.FuncFormatter(lambda v, _: f"${v/1e6:,.0f}M")

m = pd.read_csv(DATA / "movies_analysis.csv")
conn = get_conn()
mg = pd.read_sql_query("SELECT mg.movie_id, g.genre_name FROM movie_genres mg JOIN genres g USING(genre_id)", conn)
fin = m[m.has_financials]
rated = m[m.vote_count >= 50]           # avoid noise from films with a handful of votes
TOP_GENRES = m.primary_genre.value_counts().head(6).index.tolist()
print(len(m), "movies |", len(fin), "with financials |", len(rated), "with ≥50 votes")
"""),
    md("# Univariate"),
    md("## U1 · Distribution of budgets"),
    code("""
fig, axes = plt.subplots(1, 2, figsize=(13, 4))
sns.histplot(fin.budget_clean, bins=40, kde=True, ax=axes[0], color="#4C72B0")
axes[0].xaxis.set_major_formatter(money); axes[0].set_title("Budget (linear)")
sns.histplot(np.log10(fin.budget_clean), bins=40, kde=True, ax=axes[1], color="#55A868")
axes[1].set_title("Budget (log10 USD)"); axes[1].set_xlabel("log10(budget)")
plt.tight_layout(); plt.savefig(FIG / "u1_budget.png", dpi=110); plt.show()
print(fin.budget_clean.describe().apply(lambda v: f"{v:,.0f}"))
"""),
    ins("04_u1"),
    md("## U2 · Distribution of runtimes"),
    code("""
fig, axes = plt.subplots(1, 2, figsize=(13, 4))
sns.boxplot(x=m.runtime, ax=axes[0], color="#DD8452"); axes[0].set_title("Runtime box plot (min)")
sns.violinplot(data=m[m.primary_genre.isin(TOP_GENRES)], x="primary_genre", y="runtime",
               ax=axes[1], palette="Set2", cut=0)
axes[1].set_title("Runtime by primary genre"); axes[1].tick_params(axis="x", rotation=20)
plt.tight_layout(); plt.savefig(FIG / "u2_runtime.png", dpi=110); plt.show()
"""),
    ins("04_u2"),
    md("## U3 · Distribution of vote_average"),
    code("""
fig, ax = plt.subplots(figsize=(10, 4))
sns.histplot(rated.vote_average, bins=30, kde=True, color="#8172B3", ax=ax)
ax.axvline(rated.vote_average.mean(), ls="--", c="k", label=f"mean {rated.vote_average.mean():.2f}")
ax.set_title("Rating distribution (movies with ≥ 50 votes)"); ax.legend()
plt.savefig(FIG / "u3_rating.png", dpi=110); plt.show()
print("Share rated 6–7.5:", f"{rated.vote_average.between(6, 7.5).mean():.0%}")
"""),
    ins("04_u3"),
    md("## U4 · Movies per genre (all tagged genres)"),
    code("""
# Genre tag counts from the bridge table (a movie can count toward several genres)
gc = mg.genre_name.value_counts()
fig, ax = plt.subplots(figsize=(10, 5))
sns.barplot(x=gc.values, y=gc.index, palette="viridis", ax=ax)
ax.set_title("Number of movies tagged with each genre"); ax.set_xlabel("movies")
plt.savefig(FIG / "u4_genre_counts.png", dpi=110); plt.show()
print("Avg genres per movie:", round(mg.groupby('movie_id').size().mean(), 2))
"""),
    ins("04_u4"),
    md("# Bivariate"),
    md("## B1 · Budget vs revenue with trend line (interactive)"),
    code("""
# Interactive log-log scatter with an OLS trend line; dotted red line = break-even
fig = px.scatter(fin, x="budget_clean", y="revenue_clean", hover_name="title", opacity=.55,
                 trendline="ols", log_x=True, log_y=True,
                 labels={"budget_clean": "Budget (USD, log)", "revenue_clean": "Revenue (USD, log)"},
                 title="Budget vs Revenue")
fig.add_shape(type="line", x0=1e5, y0=1e5, x1=4e8, y1=4e8, line=dict(dash="dot", color="red"))
show_plotly(fig, "b1_budget_revenue")
print("Pearson r (raw):", round(fin.budget_clean.corr(fin.revenue_clean), 2),
      "| Spearman:", round(fin.budget_clean.corr(fin.revenue_clean, method="spearman"), 2))
"""),
    ins("04_b1"),
    md("## B2 · Popularity vs vote count"),
    code("""
# Log-log axes because both metrics are heavily right-skewed
fig, ax = plt.subplots(figsize=(9, 5))
sns.scatterplot(data=m[m.vote_count > 0], x="vote_count", y="popularity", alpha=.4, ax=ax)
ax.set(xscale="log", yscale="log", title="Popularity vs vote count (log-log)")
plt.savefig(FIG / "b2_pop_votes.png", dpi=110); plt.show()
v = m[(m.vote_count > 0) & (m.popularity > 0)]
print("Spearman ρ:", round(v.vote_count.corr(v.popularity, method="spearman"), 2))
"""),
    ins("04_b2"),
    md("## B3 · Average rating by genre"),
    code("""
# Mean rating per genre, keeping genres with at least 20 films
gr = (mg.merge(rated[["movie_id", "vote_average"]], on="movie_id")
        .groupby("genre_name").vote_average.agg(["mean", "count"])
        .query("count >= 20").sort_values("mean", ascending=False))
fig, ax = plt.subplots(figsize=(10, 5))
sns.barplot(x=gr["mean"], y=gr.index, palette="coolwarm_r", ax=ax)
ax.set_xlim(5, 7.5); ax.set_title("Average rating by genre (≥ 50 votes per film, ≥ 20 films)")
plt.savefig(FIG / "b3_rating_genre.png", dpi=110); plt.show()
gr.round(2).head(3)
"""),
    ins("04_b3"),
    md("## B4 · Movies released per year"),
    code("""
py = m.dropna(subset=["year"]).groupby("year").size()
fig, ax = plt.subplots(figsize=(13, 4))
ax.bar(py.index, py.values, color="#4C72B0")
ax.set_title("Movies released per year"); ax.set_xlabel("year"); ax.set_ylabel("movies")
plt.savefig(FIG / "b4_per_year.png", dpi=110); plt.show()
"""),
    ins("04_b4"),
    md("# Multivariate"),
    md("## M1 · Correlation heatmap"),
    code("""
# Spearman (rank) correlation is robust to the skewed money and popularity columns
num = fin[["budget_clean", "revenue_clean", "runtime", "popularity", "vote_average", "vote_count"]] \\
        .rename(columns=lambda c: c.replace("_clean", ""))
fig, ax = plt.subplots(figsize=(8, 6))
sns.heatmap(num.corr(method="spearman"), annot=True, fmt=".2f", cmap="RdBu_r", center=0, ax=ax)
ax.set_title("Spearman correlation (movies with valid financials)")
plt.savefig(FIG / "m1_corr.png", dpi=110); plt.show()
"""),
    ins("04_m1"),
    md("## M2 · Pairplot by primary genre"),
    code("""
# Log-transform the skewed variables so the pairplot isn't squashed into one corner
pp = fin[fin.primary_genre.isin(TOP_GENRES[:4])].assign(
        log_budget=lambda d: np.log10(d.budget_clean),
        log_revenue=lambda d: np.log10(d.revenue_clean),
        log_popularity=lambda d: np.log10(d.popularity + 1))
g = sns.pairplot(pp, vars=["log_budget", "log_revenue", "log_popularity", "vote_average"],
                 hue="primary_genre", plot_kws=dict(alpha=.45, s=18), corner=True, palette="Set1")
g.fig.suptitle("Pairplot (log scales) — top 4 primary genres", y=1.02)
g.savefig(FIG / "m2_pairplot.png", dpi=100); plt.show()
"""),
    ins("04_m2"),
    md("## M3 · Budget vs revenue, colour = genre, size = vote_count (interactive)"),
    code("""
# Hue = primary genre, bubble size = vote_count (audience reach)
fig = px.scatter(fin[fin.primary_genre.isin(TOP_GENRES)], x="budget_clean", y="revenue_clean",
                 color="primary_genre", size="vote_count", size_max=40, hover_name="title",
                 log_x=True, log_y=True, opacity=.6,
                 labels={"budget_clean": "Budget (log)", "revenue_clean": "Revenue (log)"},
                 title="Budget vs Revenue by primary genre (bubble = vote count)")
show_plotly(fig, "m3_budget_revenue_genre")
"""),
    ins("04_m3"),
    md("## M4 · Rating distribution per genre (FacetGrid)"),
    code("""
fg_df = mg.merge(rated[["movie_id", "vote_average"]], on="movie_id")
fg_df = fg_df[fg_df.genre_name.isin(gc.head(9).index)]
g = sns.FacetGrid(fg_df, col="genre_name", col_wrap=3, height=2.4, aspect=1.5, sharey=False)
g.map_dataframe(sns.histplot, x="vote_average", bins=20, kde=True, color="#C44E52")
for ax in g.axes.flat:
    ax.axvline(rated.vote_average.mean(), ls="--", c="k", lw=.8)
g.set_titles("{col_name}"); g.fig.suptitle("Rating distribution by genre (dashed = overall mean)", y=1.02)
g.savefig(FIG / "m4_facet.png", dpi=100); plt.show()
"""),
    ins("04_m4"),
    md("## M5 · Average revenue by genre × decade (pivot heatmap)"),
    code("""
gd = (mg.merge(fin[["movie_id", "year", "revenue_clean"]], on="movie_id")
        .assign(decade=lambda d: (d.year // 10 * 10).astype(int)).query("decade >= 1970"))
pivot = gd.pivot_table(index="genre_name", columns="decade", values="revenue_clean", aggfunc="mean") / 1e6
counts = gd.pivot_table(index="genre_name", columns="decade", values="revenue_clean", aggfunc="count")
pivot = pivot.where(counts >= 5)       # hide cells backed by < 5 films
pivot = pivot.dropna(how="all")         # drop genres with no qualifying decade
pivot = pivot.loc[pivot.mean(axis=1).sort_values(ascending=False).index]
fig, ax = plt.subplots(figsize=(10, 7))
sns.heatmap(pivot, annot=True, fmt=".0f", cmap="YlOrRd", ax=ax, cbar_kws={"label": "avg revenue ($M)"})
ax.set_title("Average revenue ($M) by genre and decade (cells with ≥ 5 films)")
plt.savefig(FIG / "m5_genre_decade.png", dpi=110); plt.show()
"""),
    ins("04_m5"),
    md("# Overall takeaways"),
    ins("04_summary"),
    code("conn.close()"),
]

if __name__ == "__main__":
    save("01_data_cleaning.ipynb", nb01)
    save("02_sql_analysis.ipynb", nb02)
    save("03_pandas_analysis.ipynb", nb03)
    save("04_visualizations.ipynb", nb04)
