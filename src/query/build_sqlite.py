"""Build SQLite database from manifest CSVs and run demo queries."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd


def build_sqlite_db(
    file_manifest_path: Path,
    series_manifest_path: Path,
    db_path: Path,
) -> None:
    """Load manifest CSVs into SQLite tables `files` and `series`."""
    file_df = pd.read_csv(file_manifest_path)
    series_df = pd.read_csv(series_manifest_path)

    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()

    with sqlite3.connect(db_path) as conn:
        file_df.to_sql("files", conn, index=False, if_exists="replace")
        series_df.to_sql("series", conn, index=False, if_exists="replace")


def run_demo_queries(db_path: Path) -> None:
    """Print basic demo queries to stdout."""
    with sqlite3.connect(db_path) as conn:
        print("\n=== Count series by inferred_series_type ===")
        df = pd.read_sql(
            """
            SELECT inferred_series_type, COUNT(*) AS n_series
            FROM series
            GROUP BY inferred_series_type
            ORDER BY n_series DESC
            """,
            conn,
        )
        print(df.to_string(index=False))

        print("\n=== All MR_DWI series ===")
        df = pd.read_sql(
            """
            SELECT SeriesInstanceUID, PatientID, SeriesDescription, confidence
            FROM series
            WHERE inferred_series_type = 'MR_DWI'
            """,
            conn,
        )
        print(df.to_string(index=False) if not df.empty else "(none)")

        print("\n=== All CT_LUNG_SCREENING series ===")
        df = pd.read_sql(
            """
            SELECT SeriesInstanceUID, PatientID, BodyPartExamined, confidence
            FROM series
            WHERE inferred_series_type = 'CT_LUNG_SCREENING'
            """,
            conn,
        )
        print(df.to_string(index=False) if not df.empty else "(none)")

        print("\n=== File count per PatientID ===")
        df = pd.read_sql(
            """
            SELECT PatientID, COUNT(*) AS n_files
            FROM files
            GROUP BY PatientID
            ORDER BY PatientID
            """,
            conn,
        )
        print(df.to_string(index=False))

        print("\n=== Series needing review ===")
        df = pd.read_sql(
            """
            SELECT SeriesInstanceUID, inferred_series_type, confidence, needs_review, reason
            FROM series
            WHERE needs_review = 1 OR confidence < 0.75
            """,
            conn,
        )
        print(df.to_string(index=False) if not df.empty else "(none — all series passed review threshold)")
