"""
Run the whole pipeline end-to-end:
    data/*.csv  ->  01 cleaning + SQLite load  ->  02 SQL  ->  03 Pandas  ->  04 Viz
Each notebook is executed in place, so outputs are refreshed.

Usage:  python scripts/run_pipeline.py
Then:   streamlit run app.py
"""
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOKS = ["01_data_cleaning", "02_sql_analysis", "03_pandas_analysis", "04_visualizations"]
REQUIRED = ["movies", "genres", "movie_genres", "cast", "crew", "movie_keywords"]

missing = [f for f in REQUIRED if not (ROOT / "data" / f"{f}.csv").exists()]
if missing:
    sys.exit(f"Missing CSVs in data/: {missing}. Place the six provided files there first.")

for nb in NOTEBOOKS:
    t = time.time()
    print(f"▶ {nb} ...", end=" ", flush=True)
    subprocess.run([sys.executable, "-m", "jupyter", "nbconvert", "--to", "notebook", "--execute",
                    "--inplace", "--ExecutePreprocessor.timeout=600", f"notebooks/{nb}.ipynb"],
                   cwd=ROOT, check=True, capture_output=True)
    print(f"done ({time.time() - t:.1f}s)")

print("\n✅ Pipeline complete. Launch the app with:  streamlit run app.py")
