from pathlib import Path

import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"

files = [
    RAW_DIR / "poi1.csv",
    RAW_DIR / "poi2.csv",
]

dfs = [
    pd.read_csv(file_path, encoding="utf-8", encoding_errors="ignore")
    for file_path in files
]

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
pd.concat(dfs, ignore_index=True).to_csv(
    PROCESSED_DIR / "poi.csv",
    index=False,
    encoding="utf-8-sig",
)
