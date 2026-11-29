"""
The 10 SQL analysis questions from the brief.

Each entry is used both by 02_sql_analysis.ipynb and the Streamlit
Query Explorer, so the SQL lives in exactly one place.

Convention: TMDB stores unknown budget/revenue as 0, so financial averages use
NULLIF(col, 0) -- an unknown figure is excluded, not averaged in as $0.
"""

SAVED_QUERIES = {
    "Q1 · Action movies released after 2015": {
        "concept": "JOIN (movies ⋈ movie_genres ⋈ genres)",
        "sql": """
SELECT m.title, m.release_date
FROM movies m
JOIN movie_genres mg ON mg.movie_id = m.movie_id
JOIN genres g        ON g.genre_id  = mg.genre_id
WHERE g.genre_name = 'Action'
  AND m.release_date > '2015-12-31'
ORDER BY m.release_date;""",
        "chart": {"type": "count_month", "x": "release_date"},
    },
    "Q2 · Top 10 highest-grossing movies with genres": {
        "concept": "JOIN + ORDER BY + LIMIT",
        "sql": """
SELECT t.title, t.revenue,
       GROUP_CONCAT(g.genre_name, ', ') AS genres
FROM (SELECT movie_id, title, revenue
      FROM movies ORDER BY revenue DESC LIMIT 10) t
LEFT JOIN movie_genres mg ON mg.movie_id = t.movie_id
LEFT JOIN genres g        ON g.genre_id  = mg.genre_id
GROUP BY t.movie_id, t.title, t.revenue
ORDER BY t.revenue DESC;""",
        "chart": {"type": "bar", "x": "revenue", "y": "title", "orientation": "h"},
    },
    "Q3 · Average budget & revenue by genre": {
        "concept": "JOIN + GROUP BY + AVG()",
        "sql": """
SELECT g.genre_name,
       COUNT(*)                          AS movies,
       ROUND(AVG(NULLIF(m.budget, 0)))   AS avg_budget,
       ROUND(AVG(NULLIF(m.revenue, 0)))  AS avg_revenue
FROM genres g
JOIN movie_genres mg ON mg.genre_id = g.genre_id
JOIN movies m        ON m.movie_id  = mg.movie_id
GROUP BY g.genre_name
ORDER BY avg_revenue DESC;""",
        "chart": {"type": "bar_group", "x": "genre_name", "y": ["avg_budget", "avg_revenue"]},
    },
    "Q4 · Top 10 actors by number of movies": {
        "concept": "GROUP BY + COUNT()",
        "sql": """
SELECT actor_name, COUNT(DISTINCT movie_id) AS movie_count
FROM "cast"
GROUP BY person_id, actor_name
ORDER BY movie_count DESC, actor_name
LIMIT 10;""",
        "chart": {"type": "bar", "x": "movie_count", "y": "actor_name", "orientation": "h"},
    },
    "Q5 · Directors with more than 3 movies": {
        "concept": "GROUP BY + HAVING",
        "sql": """
SELECT person_name AS director, COUNT(DISTINCT movie_id) AS movie_count
FROM crew
WHERE job = 'Director'
GROUP BY person_id, person_name
HAVING COUNT(DISTINCT movie_id) > 3
ORDER BY movie_count DESC, director;""",
        "chart": {"type": "bar", "x": "movie_count", "y": "director", "orientation": "h", "top": 20},
    },
    "Q6 · Top 10 most frequent keywords": {
        "concept": "GROUP BY + COUNT()",
        "sql": """
SELECT keyword_name, COUNT(*) AS movie_count
FROM movie_keywords
GROUP BY keyword_id, keyword_name
ORDER BY movie_count DESC
LIMIT 10;""",
        "chart": {"type": "bar", "x": "movie_count", "y": "keyword_name", "orientation": "h"},
    },
    "Q7 · Above-avg budget but below-avg revenue": {
        "concept": "Subquery comparison against AVG()",
        "sql": """
SELECT title, budget, revenue, revenue - budget AS profit
FROM movies
WHERE budget  > (SELECT AVG(NULLIF(budget, 0))  FROM movies)
  AND revenue < (SELECT AVG(NULLIF(revenue, 0)) FROM movies)
  AND revenue > 0                    -- exclude unknown revenue
ORDER BY budget DESC;""",
        "chart": {"type": "scatter", "x": "budget", "y": "revenue", "hover": "title"},
    },
    "Q8 · Actors who worked with Christopher Nolan": {
        "concept": "JOIN (cast ⋈ crew)",
        "params": {"director": "Christopher Nolan"},
        "sql": """
SELECT c.actor_name,
       COUNT(DISTINCT c.movie_id)                   AS nolan_films,
       GROUP_CONCAT(DISTINCT m.title)               AS titles
FROM crew d
JOIN "cast" c ON c.movie_id = d.movie_id
JOIN movies m ON m.movie_id = d.movie_id
WHERE d.job = 'Director' AND d.person_name = :director
GROUP BY c.person_id, c.actor_name
ORDER BY nolan_films DESC, c.actor_name;""",
        "chart": {"type": "bar", "x": "nolan_films", "y": "actor_name", "orientation": "h", "top": 15},
    },
    "Q9 · Highest-rated genre (≥ 20 movies)": {
        "concept": "JOIN + GROUP BY + HAVING + AVG()",
        "sql": """
SELECT g.genre_name,
       COUNT(*)                     AS movies,
       ROUND(AVG(m.vote_average),2) AS avg_rating
FROM genres g
JOIN movie_genres mg ON mg.genre_id = g.genre_id
JOIN movies m        ON m.movie_id  = mg.movie_id
WHERE m.vote_count > 0               -- unrated films carry a 0 score
GROUP BY g.genre_name
HAVING COUNT(*) >= 20
ORDER BY avg_rating DESC;""",
        "chart": {"type": "bar", "x": "genre_name", "y": "avg_rating"},
    },
    "Q10 · Top 10 movies by number of keywords": {
        "concept": "JOIN + GROUP BY",
        "sql": """
SELECT m.title, COUNT(k.keyword_id) AS keyword_count
FROM movies m
JOIN movie_keywords k ON k.movie_id = m.movie_id
GROUP BY m.movie_id, m.title
ORDER BY keyword_count DESC, m.title
LIMIT 10;""",
        "chart": {"type": "bar", "x": "keyword_count", "y": "title", "orientation": "h"},
    },
}
