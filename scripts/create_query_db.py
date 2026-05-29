#!/usr/bin/env python3
"""Create SQLite database from manifest CSVs."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.query.build_sqlite import build_sqlite_db, run_demo_queries  # noqa: E402

MANIFEST_DIR = REPO_ROOT / "output" / "manifest"
DB_DIR = REPO_ROOT / "output" / "database"


def main() -> int:
    parser = argparse.ArgumentParser(description="Build SQLite database from manifests.")
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=REPO_ROOT,
        help="Repository root",
    )
    args = parser.parse_args()
    repo_root = args.repo_root.resolve()

    file_manifest = MANIFEST_DIR / "file_manifest.csv"
    series_manifest = MANIFEST_DIR / "series_manifest.csv"
    db_path = DB_DIR / "imaging_manifest.sqlite"

    if not file_manifest.is_file() or not series_manifest.is_file():
        print("Run scripts/build_manifest.py first.", file=sys.stderr)
        return 1

    build_sqlite_db(file_manifest, series_manifest, db_path)
    print(f"Wrote {db_path}")
    run_demo_queries(db_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
