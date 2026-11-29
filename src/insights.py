"""Written insights for every analysis block (rendered as markdown in the notebooks).
Each one is based on the executed output of the cell above it, using the course-provided dataset."""

INS = {
    # ------------------------------------------------------------------ 01
    "01_inspect": (
        "The provided files are in good shape: there are no true nulls in key columns, every film is 'Released', "
        "and every film has at least 475 votes. That vote floor means this is a curated set of well-known titles, "
        "not the whole TMDB catalogue. The issues are **exact duplicate rows in every child table** (6 movies, "
        "10 genre links, 15 cast, 8 crew, 20 keywords) and **placeholder zeros**: 90 budgets and 102 revenues are 0. "
        "The cast and crew duplicates also repeat their `cast_row_id`/`crew_row_id`, so the surrogate keys are "
        "not unique as delivered and can't be loaded as a primary key without de-duplication."
    ),
    "01_clean": (
        "Cleaning removed 59 duplicate rows across five tables. There were **no orphaned rows**: every "
        "child row points to a real movie and every genre link to a real genre. All integrity checks pass. "
        "**Recommendation:** keep the de-duplication and orphan checks as automated gates before any reload. "
        "Duplicated cast rows would otherwise inflate actor appearance counts (Q4) and keyword frequencies (Q6)."
    ),
    "01_db": (
        "All six tables loaded with matching row counts and zero foreign-key violations. The 3-table JOIN "
        "confirms the bridge table resolves correctly. The database is now the single source of truth for "
        "notebooks 02–04 and the Streamlit app."
    ),
    # ------------------------------------------------------------------ 02
    "02_q1": (
        "268 Action titles were released after 2015, running from *The 5th Wave* (Jan 2016) through 2026 "
        "releases. Action remains a steady pipeline genre, but annual counts drop after 2019 "
        "(COVID, plus recent films not yet reaching the 475-vote floor). Treat 2024–26 as incomplete."
    ),
    "02_q2": (
        "**Nine of the top 10 are Adventure-tagged**, and six share the exact Adventure + Action + Sci-Fi franchise "
        "formula (Avatar ×2, Avengers ×2, Star Wars, Spider-Man). *Titanic* is the only "
        "drama/romance entry. Animation now reaches the same tier: *Zootopia 2* ($1.87B) and *Inside Out 2* "
        "($1.70B). **Recommendation:** the $2B ceiling is reached through IP-driven spectacle or "
        "family animation sequels."
    ),
    "02_q3": (
        "Adventure leads average revenue (≈$400M on a ≈$111M budget), followed by Animation (≈$372M) and Family "
        "(≈$353M). Animation and Family average about **4×** their average budget, more than Action (≈3.3×) or Sci-Fi "
        "(≈3.4×). Drama is the most common genre but averages only ≈$144M. Big-revenue genres are also "
        "big-budget genres, but animation earns the most per dollar of the blockbuster genres."
    ),
    "02_q4": (
        "Samuel L. Jackson (39), Brad Pitt and Robert De Niro (38 each) and Johnny Depp (37) lead. All are long, "
        "genre-spanning careers. Appearance count measures volume, not box-office pull. Pair it with the "
        "rating analysis in notebook 03 (Q8) before using it for casting decisions."
    ),
    "02_q5": (
        "217 directors have more than 3 films. **Steven Spielberg leads with 27**, followed by Ridley Scott and "
        "Tim Burton (19 each). Most directors appear only 1–3 times, so a statistically meaningful track record "
        "exists only for this group of 217."
    ),
    "02_q6": (
        "`based on novel or book` (449) and `sequel` (416) are the most-used tags, and `duringcreditsstinger` / "
        "`aftercreditsstinger` (538 combined) and `based on comic` (154) follow. Adapted and franchise IP is the "
        "dominant pattern in this catalogue. **Recommendation:** for a recommender, down-weight structural tags "
        "(stingers, sequel) and keep thematic ones (murder, villain, true story)."
    ),
    "02_q7": (
        "273 films had an above-average budget but below-average revenue, and **54 lost money outright "
        "(≈$3.1B combined)**. Several are streaming-first releases whose 'revenue' is a token figure "
        "(*The Gray Man* $0.45M, *The Tomorrow War* $14M, *Wake Up Dead Man* $4M), so they are not true "
        "box-office flops. Clear theatrical misses include *The Marvels* and *Red One*. "
        "**Recommendation:** add a release-channel flag before judging profitability."
    ),
    "02_q8": (
        "84 actors have worked with Christopher Nolan. **Michael Caine (6 films)**, Cillian Murphy (5) and "
        "Christian Bale (4) form his core repertory, and Gary Oldman, Kenneth Branagh and Tom Hardy have 3 each. "
        "A small trusted core with a rotating supporting cast is a clear pattern for talent-network analysis."
    ),
    "02_q9": (
        "**War (7.36)** is the highest-rated genre with at least 20 films, essentially tied with History (7.34) "
        "and Music (7.32). Horror (6.62) and Action (6.73) are lowest. The genres that rate best are mostly "
        "not the ones that earn most (Q3). Rating and revenue are different goals."
    ),
    "02_q10": (
        "*Smile 2* carries 98 keywords, well ahead of *Taken 3* (70) and *Silent Hill* (63). The median film has "
        "16. Horror and franchise titles are tagged most heavily, which reflects community curation effort "
        "rather than film size. Normalise keyword counts before using them as a model feature."
    ),
    "02_summary": (
        "SQL alone answers the who, what and how much: Adventure/Sci-Fi franchises and family animation set "
        "the revenue ceiling, War/History/Drama set the rating ceiling, and an above-average budget still "
        "under-earns in 273 cases. All 10 queries are reused unchanged in the Streamlit Query Explorer."
    ),
    # ------------------------------------------------------------------ 03
    "03_q1": (
        "2,503 movies, all 19 genres in use, **11,300 distinct actors** and 2,848 distinct crew "
        "(1,123 directors). 188 people appear in both cast and crew (actor-directors and actor-writers). "
        "Count by `person_id`, not by name."
    ),
    "03_q2": (
        "Only **133 films (5.3%)** lack a usable budget or revenue, and one more has an implausible value "
        "(*The Emoji Movie* revenue = $216). The missing-finance films are mostly classics and foreign titles "
        "(*The 400 Blows*, *8½*, *Stalker*) and rate slightly *higher* (7.09 vs 6.95). **Decision:** treat 0 "
        "and values below $1,000 as unknown (NaN). Financial metrics use the 2,369 films with both figures, and "
        "every non-financial analysis keeps all 2,503. The database keeps the raw values."
    ),
    "03_q3": (
        "Of 2,369 films with valid financials, **92% are profitable** and the median film earns 2.4× its budget "
        "in profit. Treat this as optimistic, because the 475-vote floor keeps mainly films audiences noticed. "
        "ROI is extremely skewed (mean 13×, max 12,889× for *Paranormal Activity* on a $15K budget), so medians "
        "are the honest summary. Absolute profit is concentrated in franchises (Avatar ≈$2.69B)."
    ),
    "03_q4": (
        "The ROI leaders (budget ≥ $1M) are classic Disney animation (*Snow White*, *The Jungle Book*, "
        "*Cinderella*, *101 Dalmatians*), cult and anime hits (*Rocky Horror*, *Dragon Ball Super: Broly*) and "
        "low-budget horror (*Saw*, *Insidious*). Median ROI falls steadily with budget, from **8.2× under $5M to "
        "1.8× at $100M+**, while the profitable share rises from 91% to 94%. **Recommendation:** small films "
        "give the best return per dollar, and tentpoles are the safer bet on absolute profit."
    ),
    "03_q5": (
        "**2016 is the peak year (121 films)**, and 2013–2019 all exceed 95. The 2010s contribute 1,013 films "
        "(40%). Output falls from 2020 (52), reflecting COVID plus the vote-count floor, because newer films have "
        "had less time to collect 475 votes. Exclude 2020+ from any growth-trend claims."
    ),
    "03_q6": (
        "With the IQR rule (normal range 58–166 min), 60 films are outliers: 58 long and 2 short. The long films "
        "(*Zack Snyder's Justice League*, *Once Upon a Time in America*, *Lawrence of Arabia*) average **7.80 "
        "vs 6.92** for normal-length films. Epic length marks prestige productions, so these outliers should be "
        "kept, not removed."
    ),
    "03_q7": (
        "By median popularity, **Animation (13.7), Sci-Fi (12.7), Family and Action (≈12)** lead, and Romance, "
        "Music, Comedy and Crime trail (≈8–9). Medians are used because a few current hits inflate the means "
        "(Sci-Fi mean 21 vs median 12.7). For streaming acquisition, animation and genre spectacle "
        "attract the most current attention."
    ),
    "03_q8": (
        "Tom Hanks (7.29), Brad Pitt (7.26) and Robert De Niro (7.23) combine volume with above-average "
        "quality (dataset mean 6.94). Samuel L. Jackson, the most prolific, sits exactly at the mean, and Mark "
        "Wahlberg (6.63) is the only top-10 actor clearly below it. Volume and quality are separate signals "
        "in a casting scorecard."
    ),
    "03_q9": (
        "**51 titles appear more than once (104 rows), and none in the same year**, so there are no hidden "
        "duplicates left after cleaning. Most are deliberate remakes or reboots, notably Disney's live-action "
        "cycle (*Aladdin*, *The Lion King*, *The Little Mermaid*, *Lilo & Stitch*) and horror re-imaginings "
        "(*Halloween*, *Suspiria*, *Nosferatu*). A few are unrelated films that share a name (*The Host* "
        "2006/2013, *The Hunt* 2012/2020). Use `movie_id`, never title, as the join key."
    ),
    "03_q10": (
        "Popularity and vote count are only moderately linked here (log-log r = 0.58). **High popularity / low "
        "votes** are almost all **2026 releases** trending at snapshot time (*Disclosure Day*, *Project Hail "
        "Mary*, *Mortal Kombat II*). **Low popularity / high votes** are older franchise entries (*X-Men*, "
        "*Jurassic Park III*, *Fast & Furious 6*) with large historical vote counts but little current interest. "
        "Popularity measures *current attention*, while vote count is *cumulative*."
    ),
    # ------------------------------------------------------------------ 04
    "04_u1": (
        "Budgets are right-skewed: the median is $40M, the mean is $61M, and the maximum is $659M. On a log "
        "scale the distribution is roughly normal and centred near $30–50M. Use log(budget) in any model, "
        "and medians in any summary."
    ),
    "04_u2": (
        "Most films run 99–126 minutes, and a long right tail extends to 242. By primary genre, Drama and "
        "Adventure are the longest and widest, and Animation (≈95 min), Horror and Comedy are the shortest "
        "and tightest. Runtime norms are genre-specific, so outlier rules are better applied per genre."
    ),
    "04_u3": (
        "Every film clears the 475-vote floor, so the ≥ 50-vote filter removes nothing here. Ratings are "
        "bell-shaped around **6.94**, and 69% fall between 6 and 7.5. A score of 7.9 or higher puts a film "
        "in the top 10%. The curated sample rates higher than TMDB overall, so compare films within this "
        "set, not against the wider catalogue."
    ),
    "04_u4": (
        "Drama (937), Action (808), Comedy (762), Adventure (674) and Thriller (673) dominate, and each film "
        "carries about 2.75 genres. Because films are multi-genre, genre counts sum to more than the number "
        "of movies. Use the bridge table for 'tagged with' questions and primary genre for "
        "one-genre-per-film comparisons."
    ),
    "04_b1": (
        "Budget and revenue are strongly related (Pearson r ≈ 0.68, Spearman ≈ 0.70), and on log axes the trend "
        "is close to linear. The large majority of points sit above the break-even line, and the spread is "
        "widest at low budgets. Budget sets the revenue *scale*, and cheap films have the widest range of outcomes."
    ),
    "04_b2": (
        "Popularity and vote count are only moderately correlated (Spearman ρ ≈ 0.63). The fan shape shows "
        "recent releases sitting high on popularity with few votes, and older hits the reverse. "
        "Both carry distinct information, current buzz versus accumulated audience."
    ),
    "04_b3": (
        "War (7.36), History (7.34) and Music (7.32) rate highest, and Horror (6.62) rates lowest. The whole "
        "range is under 0.8 points, so genre shifts ratings only modestly. The top-rated genres are not the "
        "top-grossing ones, which is a clear prestige-versus-commercial trade-off."
    ),
    "04_b4": (
        "Releases climb steeply from the 1980s, peak at about 100–120 per year in 2013–2019, then fall from "
        "2020. The decline reflects COVID and the vote-count threshold, not a collapse in production, so "
        "exclude the 2020s tail from growth calculations."
    ),
    "04_m1": (
        "Revenue tracks budget most closely (0.70), then vote count (0.54) and popularity (0.48). Rating has "
        "a slightly **negative** relationship with budget (−0.22) and none with revenue (−0.07). Spending "
        "more does not buy better reviews, and good reviews do not translate into box office."
    ),
    "04_m2": (
        "In log space Adventure and Action cluster at the high-budget, high-revenue corner, Comedy sits in "
        "the middle, and Drama spreads furthest into low budgets while shifting right on rating. The genre "
        "clusters overlap heavily, so genre alone is a weak predictor and should be combined with budget "
        "and reach features."
    ),
    "04_m3": (
        "The biggest bubbles (most votes) concentrate in the top-right among high-budget Adventure and Action "
        "titles that out-earn their budgets. Horror and Animation points sit well above the break-even line "
        "at modest budgets, consistent with their high median ROI. Audience engagement and commercial success "
        "reinforce each other."
    ),
    "04_m4": (
        "Drama's distribution is clearly shifted right of the overall mean (6.94), and Action and Comedy peak "
        "slightly left of it. Crime, Romance and Sci-Fi centre on the mean. Genre moves ratings by only a few "
        "tenths of a point, so the overlap between genres is much larger than the difference."
    ),
    "04_m5": (
        "Spectacle and family genres captured nearly all the revenue growth. Animation went from $77M (1980s) "
        "to $502M (2010s), Family to $489M in the 2020s, and Adventure and Sci-Fi exceed $400M. Drama, Horror "
        "and Thriller stayed roughly flat at $100–200M across five decades. Comedy is the one mid-tier genre "
        "rising in the 2020s ($322M)."
    ),
    "04_summary": (
        "1) Budget sets revenue scale but not ratings, and the budget-rating relationship is slightly negative. "
        "2) Animation, Family and Adventure captured the revenue growth. 3) Small budgets give the highest ROI, "
        "and big budgets are the most reliably profitable. 4) Prestige genres and long films win ratings, not box "
        "office. 5) Popularity is a current-attention signal (dominated by 2026 releases), distinct from "
        "cumulative vote count."
    ),
}
