"""
Reel Insights — TMDB Movie Analytics (Streamlit)
================================================
Multi-page app that reads directly from the SQLite database built in
notebooks/01_data_cleaning.ipynb.

Pages
  1. Filters        – genre / year / rating / language, stored in st.session_state
  2. Dashboard      – KPIs + charts + auto-generated insight for the filtered set
  3. Query Explorer – the 10 saved SQL questions (+ a read-only custom SQL box)

Run:  streamlit run app.py
"""
import sqlite3

import pandas as pd
import plotly.express as px
import streamlit as st

from src.db import DB_PATH
from src.insights import INS
from src.queries import SAVED_QUERIES

st.set_page_config(page_title="Reel Insights · TMDB", page_icon="🎬", layout="wide")


# ----------------------------------------------------------------------------
# Data access
# ----------------------------------------------------------------------------
@st.cache_resource
def get_conn():
    if not DB_PATH.exists():
        st.error("Database not found. Run notebooks/01_data_cleaning.ipynb first "
                 "(or `python scripts/run_pipeline.py`).")
        st.stop()
    # Read-only connection: the app can never modify the database
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True, check_same_thread=False)


@st.cache_data
def q(sql: str, params: tuple | dict = ()) -> pd.DataFrame:
    return pd.read_sql_query(sql, get_conn(), params=params)


@st.cache_data
def filter_options():
    genres = q("SELECT genre_name FROM genres ORDER BY genre_name").genre_name.tolist()
    langs = q("""SELECT original_language, COUNT(*) n FROM movies
                 GROUP BY 1 ORDER BY n DESC""").original_language.tolist()
    yr = q("""SELECT MIN(CAST(substr(release_date,1,4) AS INT)) lo,
                     MAX(CAST(substr(release_date,1,4) AS INT)) hi
              FROM movies WHERE release_date IS NOT NULL""").iloc[0]
    return genres, langs, int(yr.lo), int(yr.hi)


GENRES, LANGS, YEAR_MIN, YEAR_MAX = filter_options()
DEFAULTS = {"genres": [], "years": (YEAR_MIN, YEAR_MAX), "min_rating": 0.0, "language": "All"}

# Persistent filter state (separate from widget keys so it survives page switches)
for k, v in DEFAULTS.items():
    st.session_state.setdefault(f"f_{k}", v)


def current_filters():
    return {k: st.session_state[f"f_{k}"] for k in DEFAULTS}


def filtered_cte(f):
    """Return (CTE sql, params) selecting movie_ids that match the filters."""
    where, params = ["1=1"], []
    y0, y1 = f["years"]
    if (y0, y1) != (YEAR_MIN, YEAR_MAX):
        where.append("CAST(substr(m.release_date,1,4) AS INT) BETWEEN ? AND ?")
        params += [y0, y1]
    if f["min_rating"] > 0:
        where.append("m.vote_average >= ?")
        params.append(f["min_rating"])
    if f["language"] != "All":
        where.append("m.original_language = ?")
        params.append(f["language"])
    if f["genres"]:
        ph = ",".join("?" * len(f["genres"]))
        where.append(f"""m.movie_id IN (SELECT mg.movie_id FROM movie_genres mg
                         JOIN genres g ON g.genre_id = mg.genre_id
                         WHERE g.genre_name IN ({ph}))""")
        params += f["genres"]
    cte = f"WITH fm AS (SELECT m.* FROM movies m WHERE {' AND '.join(where)})\n"
    return cte, tuple(params)


def filter_summary(f):
    parts = [f"Genres: {', '.join(f['genres']) if f['genres'] else 'All'}",
             f"Years: {f['years'][0]}–{f['years'][1]}",
             f"Min rating: {f['min_rating']:.1f}",
             f"Language: {f['language']}"]
    return " · ".join(parts)


def fmt_money(v):
    if pd.isna(v):
        return "n/a"
    return f"${v/1e9:,.2f}B" if abs(v) >= 1e9 else f"${v/1e6:,.1f}M"


# ----------------------------------------------------------------------------
# Page 1 — Filters
# ----------------------------------------------------------------------------
def page_filters():
    st.title("🎛️ Filters")
    st.caption("Selections are saved in session state and applied on the Dashboard.")

    def sync(key):  # copy widget value -> persistent state
        st.session_state[f"f_{key}"] = st.session_state[f"w_{key}"]

    c1, c2 = st.columns(2)
    with c1:
        st.multiselect("Genre(s)", GENRES, default=st.session_state.f_genres,
                       key="w_genres", on_change=sync, args=("genres",),
                       help="A movie matches if it is tagged with ANY selected genre.")
        st.slider("Release year range", YEAR_MIN, YEAR_MAX, value=st.session_state.f_years,
                  key="w_years", on_change=sync, args=("years",))
    with c2:
        st.slider("Minimum rating (vote_average)", 0.0, 10.0, value=st.session_state.f_min_rating,
                  step=0.5, key="w_min_rating", on_change=sync, args=("min_rating",))
        opts = ["All"] + LANGS
        st.selectbox("Original language", opts, index=opts.index(st.session_state.f_language),
                     key="w_language", on_change=sync, args=("language",))

    if st.button("Reset filters"):
        for k, v in DEFAULTS.items():
            st.session_state[f"f_{k}"] = v
            st.session_state.pop(f"w_{k}", None)
        st.rerun()

    f = current_filters()
    cte, params = filtered_cte(f)
    n = q(cte + "SELECT COUNT(*) n FROM fm", params).n[0]
    st.divider()
    m1, m2 = st.columns([1, 3])
    total = q("SELECT COUNT(*) n FROM movies").n[0]
    m1.metric("Movies matching", f"{n:,}", help=f"Out of {total:,} movies in the database")
    m1.caption(f"{n / total:.0%} of {total:,}")
    m2.info(filter_summary(f))
    if n:
        st.dataframe(q(cte + """SELECT title, release_date, original_language AS lang,
                                     vote_average AS rating, vote_count, popularity
                              FROM fm ORDER BY popularity DESC LIMIT 200""", params),
                     width="stretch", hide_index=True, height=320)
    else:
        st.warning("No movies match. Try widening the filters.")


# ----------------------------------------------------------------------------
# Page 2 — Dashboard
# ----------------------------------------------------------------------------
def page_dashboard():
    st.title("📊 Dashboard")
    f = current_filters()
    st.caption(f"Filtered view → {filter_summary(f)}")
    cte, p = filtered_cte(f)

    kpi = q(cte + """
        SELECT (SELECT COUNT(*) FROM fm)                                         AS movies,
               (SELECT COUNT(DISTINCT mg.genre_id) FROM movie_genres mg
                  WHERE mg.movie_id IN (SELECT movie_id FROM fm))               AS genres,
               (SELECT COUNT(DISTINCT c.person_id) FROM "cast" c
                  WHERE c.movie_id IN (SELECT movie_id FROM fm))                AS actors,
               (SELECT AVG(vote_average) FROM fm WHERE vote_count > 0)          AS avg_rating
    """, p).iloc[0]

    if kpi.movies == 0:
        st.warning("No movies match the current filters — adjust them on the Filters page.")
        return

    k = st.columns(4)
    k[0].metric("🎬 Total movies", f"{int(kpi.movies):,}")
    k[1].metric("🏷️ Genres represented", int(kpi.genres))
    k[2].metric("🎭 Total actors", f"{int(kpi.actors):,}")
    k[3].metric("⭐ Average rating", f"{kpi.avg_rating:.2f}" if pd.notna(kpi.avg_rating) else "n/a")

    top = q(cte + """SELECT title, revenue FROM fm WHERE revenue > 0
                     ORDER BY revenue DESC LIMIT 10""", p)
    gd = q(cte + """SELECT g.genre_name, COUNT(*) movies,
                           SUM(NULLIF(m.revenue,0)) total_revenue,
                           AVG(CASE WHEN m.vote_count >= 20 THEN m.vote_average END) avg_rating
                    FROM fm m JOIN movie_genres mg ON mg.movie_id = m.movie_id
                    JOIN genres g ON g.genre_id = mg.genre_id
                    GROUP BY g.genre_name ORDER BY movies DESC""", p)
    sc = q(cte + """SELECT fm.title, fm.budget, fm.revenue, fm.vote_count,
                           (SELECT g.genre_name FROM movie_genres mg JOIN genres g USING(genre_id)
                             WHERE mg.movie_id = fm.movie_id ORDER BY mg.rowid LIMIT 1) primary_genre
                    FROM fm WHERE budget >= 1000 AND revenue >= 1000""", p)

    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Top 10 movies by revenue")
        if top.empty:
            st.info("No revenue figures in this selection.")
        else:
            fig = px.bar(top.sort_values("revenue"), x="revenue", y="title", orientation="h",
                         labels={"revenue": "Revenue (USD)", "title": ""}, color_discrete_sequence=["#4C72B0"])
            fig.update_layout(height=420, margin=dict(l=0, r=10, t=10, b=0))
            st.plotly_chart(fig, width="stretch")
    with c2:
        st.subheader("Genre distribution")
        g = gd.copy()
        if len(g) > 10:  # keep the donut readable
            other = pd.DataFrame([{"genre_name": "Other", "movies": g.movies.iloc[10:].sum()}])
            g = pd.concat([g.head(10), other])
        fig = px.pie(g, names="genre_name", values="movies", hole=.5)
        fig.update_layout(height=420, margin=dict(l=0, r=0, t=10, b=0))
        st.plotly_chart(fig, width="stretch")

    st.subheader("Budget vs revenue")
    if sc.empty:
        st.info("No movies with known budget and revenue in this selection.")
    else:
        fig = px.scatter(sc, x="budget", y="revenue", color="primary_genre", size="vote_count",
                         size_max=30, hover_name="title", log_x=True, log_y=True, opacity=.65,
                         labels={"budget": "Budget (USD, log)", "revenue": "Revenue (USD, log)"})
        lo, hi = sc[["budget", "revenue"]].min().min(), sc[["budget", "revenue"]].max().max()
        fig.add_shape(type="line", x0=lo, y0=lo, x1=hi, y1=hi, line=dict(dash="dot", color="grey"))
        fig.update_layout(height=480, margin=dict(l=0, r=0, t=10, b=0))
        st.plotly_chart(fig, width="stretch")
        st.caption(f"{len(sc):,} movies with known budget & revenue (TMDB zeros = unknown, excluded). "
                   "Dotted line = break-even.")

    # ---- auto-generated insight ---------------------------------------------
    lines = []
    if gd.total_revenue.notna().any():
        best = gd.loc[gd.total_revenue.idxmax()]
        lines.append(f"The **highest-grossing genre** in this selection is **{best.genre_name}** "
                     f"({fmt_money(best.total_revenue)} total across {best.movies} films).")
    rated = gd[gd.movies >= 5].dropna(subset=["avg_rating"])
    if not rated.empty:
        r = rated.loc[rated.avg_rating.idxmax()]
        lines.append(f"The **best-rated genre** (≥ 5 films) is **{r.genre_name}** at {r.avg_rating:.2f}.")
    if not top.empty:
        lines.append(f"The top earner is **{top.title.iloc[0]}** ({fmt_money(top.revenue.iloc[0])}).")
    if len(sc) >= 5:
        roi = (sc.revenue - sc.budget) / sc.budget
        lines.append(f"Of {len(sc):,} films with known finances, **{(roi > 0).mean():.0%} were profitable** "
                     f"with a median ROI of {roi.median():.2f}×.")
    st.success("💡 **Insight** — " + " ".join(lines))


# ----------------------------------------------------------------------------
# Page 3 — Query Explorer
# ----------------------------------------------------------------------------
def render_chart(df, spec):
    if df.empty or not spec:
        return
    t = spec["type"]
    if spec.get("top"):
        df = df.head(spec["top"])
    if t == "bar" and spec.get("orientation") == "h":
        fig = px.bar(df.iloc[::-1], x=spec["x"], y=spec["y"], orientation="h")
    elif t == "bar":
        fig = px.bar(df, x=spec["x"], y=spec["y"])
        if spec["y"] == "avg_rating":
            fig.update_yaxes(range=[df[spec["y"]].min() - .3, df[spec["y"]].max() + .1])
    elif t == "bar_group":
        long = df.melt(id_vars=spec["x"], value_vars=spec["y"], var_name="metric", value_name="USD")
        fig = px.bar(long, x=spec["x"], y="USD", color="metric", barmode="group")
    elif t == "scatter":
        fig = px.scatter(df, x=spec["x"], y=spec["y"], hover_name=spec.get("hover"))
    elif t == "count_month":
        s = pd.to_datetime(df[spec["x"]]).dt.to_period("M").astype(str).value_counts().sort_index()
        fig = px.bar(x=s.index, y=s.values, labels={"x": "release month", "y": "movies"})
    else:
        return
    fig.update_layout(height=420, margin=dict(l=0, r=0, t=10, b=0), yaxis_title=None)
    st.plotly_chart(fig, width="stretch")


def page_query_explorer():
    st.title("🔎 Query Explorer")
    st.caption("The 10 SQL questions from the analysis, run live against the database (full dataset, "
               "independent of page filters).")
    CUSTOM = "✏️ Custom read-only SQL"
    choice = st.selectbox("Saved query", list(SAVED_QUERIES) + [CUSTOM])

    if choice == CUSTOM:
        sql = st.text_area("SELECT statement", height=160,
                           value='SELECT original_language, COUNT(*) AS movies\nFROM movies\n'
                                 'GROUP BY 1 ORDER BY 2 DESC LIMIT 10;')
        if not sql.strip().lower().startswith(("select", "with")):
            st.warning("Only SELECT / WITH queries are allowed.")
            return
        try:
            df = q(sql)
        except Exception as e:  # show SQL errors to the user instead of crashing
            st.error(f"SQL error: {e}")
            return
        st.dataframe(df, width="stretch", hide_index=True)
        num = df.select_dtypes("number").columns
        if len(df.columns) >= 2 and len(num):
            render_chart(df.head(30), {"type": "bar", "x": df.columns[0], "y": num[-1]})
        return

    meta = SAVED_QUERIES[choice]
    params = dict(meta.get("params", {}))
    if "director" in params:
        dirs = q("""SELECT person_name FROM crew WHERE job='Director'
                    GROUP BY person_id, person_name HAVING COUNT(DISTINCT movie_id) >= 3
                    ORDER BY person_name""").person_name.tolist()
        params["director"] = st.selectbox("Director", dirs, index=dirs.index(params["director"])
                                          if params["director"] in dirs else 0)

    st.markdown(f"**Concept:** {meta['concept']}")
    with st.expander("Show SQL"):
        st.code(meta["sql"].strip(), language="sql")

    df = q(meta["sql"], params)
    c1, c2 = st.columns([1, 1])
    with c1:
        st.markdown(f"**Result** · {len(df):,} rows")
        st.dataframe(df, width="stretch", hide_index=True, height=420)
    with c2:
        st.markdown("**Chart**")
        render_chart(df, meta["chart"])

    idx = list(SAVED_QUERIES).index(choice) + 1
    note = INS.get(f"02_q{idx}", "")
    if "director" in params and params["director"] != "Christopher Nolan":
        note = (f"{len(df)} distinct actors have appeared in films directed by {params['director']} "
                f"in this dataset. Actors with 2+ films form the director's recurring repertory.")
    st.info(f"💡 **Insight** — {note}")


# ----------------------------------------------------------------------------
# Navigation + shared sidebar
# ----------------------------------------------------------------------------
pg = st.navigation([
    st.Page(page_filters, title="Filters", icon="🎛️", url_path="filters"),
    st.Page(page_dashboard, title="Dashboard", icon="📊", url_path="dashboard", default=True),
    st.Page(page_query_explorer, title="Query Explorer", icon="🔎", url_path="query-explorer"),
])
with st.sidebar:
    st.markdown("### 🎬 Reel Insights")
    st.caption("TMDB movie analytics · SQLite-backed")
    _f = current_filters()
    _cte, _p = filtered_cte(_f)
    st.metric("Movies in current filter", f"{q(_cte + 'SELECT COUNT(*) n FROM fm', _p).n[0]:,}")
pg.run()
