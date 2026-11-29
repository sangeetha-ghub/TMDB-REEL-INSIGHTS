"""Shared database helpers for notebooks and the Streamlit app."""
import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
DB_PATH = DATA_DIR / "tmdb.db"

# DDL mirrors the "Table Schema Reference" in the brief.
# NOTE: "cast" is quoted everywhere because CAST is an SQL keyword.
SCHEMA_DDL = """
PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS movie_keywords;
DROP TABLE IF EXISTS crew;
DROP TABLE IF EXISTS "cast";
DROP TABLE IF EXISTS movie_genres;
DROP TABLE IF EXISTS genres;
DROP TABLE IF EXISTS movies;

CREATE TABLE movies (
    movie_id          INTEGER PRIMARY KEY,
    title             VARCHAR(255) NOT NULL,
    original_language VARCHAR(10),
    release_date      DATE,
    runtime           INTEGER,
    budget            BIGINT,
    revenue           BIGINT,
    popularity        FLOAT,
    vote_average      FLOAT,
    vote_count        INTEGER,
    status            VARCHAR(50),
    overview          TEXT
);

CREATE TABLE genres (
    genre_id   INTEGER PRIMARY KEY,
    genre_name VARCHAR(50) NOT NULL
);

CREATE TABLE movie_genres (
    movie_id INTEGER NOT NULL REFERENCES movies(movie_id),
    genre_id INTEGER NOT NULL REFERENCES genres(genre_id),
    PRIMARY KEY (movie_id, genre_id)
);

CREATE TABLE "cast" (
    cast_row_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    movie_id       INTEGER NOT NULL REFERENCES movies(movie_id),
    person_id      INTEGER,
    actor_name     VARCHAR(255),
    character_name TEXT,
    cast_order     INTEGER
);

CREATE TABLE crew (
    crew_row_id INTEGER PRIMARY KEY AUTOINCREMENT,
    movie_id    INTEGER NOT NULL REFERENCES movies(movie_id),
    person_id   INTEGER,
    person_name VARCHAR(255),
    job         VARCHAR(100),
    department  VARCHAR(100)
);

CREATE TABLE movie_keywords (
    movie_id     INTEGER NOT NULL REFERENCES movies(movie_id),
    keyword_id   INTEGER NOT NULL,
    keyword_name VARCHAR(100),
    PRIMARY KEY (movie_id, keyword_id)
);

CREATE INDEX idx_mg_genre   ON movie_genres(genre_id);
CREATE INDEX idx_cast_movie ON "cast"(movie_id);
CREATE INDEX idx_cast_person ON "cast"(person_id);
CREATE INDEX idx_crew_movie ON crew(movie_id);
CREATE INDEX idx_crew_job   ON crew(job);
CREATE INDEX idx_kw_movie   ON movie_keywords(movie_id);
"""

LOAD_ORDER = ["movies", "genres", "movie_genres", "cast", "crew", "movie_keywords"]


def get_conn(db_path=DB_PATH):
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def run_query(sql, conn=None, params=None):
    """Execute a SELECT and return a DataFrame."""
    own = conn is None
    conn = conn or get_conn()
    try:
        return pd.read_sql_query(sql, conn, params=params)
    finally:
        if own:
            conn.close()


def build_database(tables: dict, db_path=DB_PATH):
    """Create the schema and load cleaned DataFrames (parents before children)."""
    conn = get_conn(db_path)
    conn.executescript(SCHEMA_DDL)
    for name in LOAD_ORDER:
        df = tables[name].copy()
        if "release_date" in df:
            df["release_date"] = df["release_date"].dt.strftime("%Y-%m-%d")
        df.to_sql(name, conn, if_exists="append", index=False)
    conn.commit()
    return conn
