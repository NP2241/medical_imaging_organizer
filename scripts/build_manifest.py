#!/usr/bin/env python3
"""Build file- and series-level manifests from DICOM source folders."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.manifest.manifest_builder import build_manifests  # noqa: E402

OUTPUT_DIR = REPO_ROOT / "output" / "manifest"
REVIEW_DIR = REPO_ROOT / "output" / "review"


def main() -> int:
    parser = argparse.ArgumentParser(description="Build DICOM file and series manifests.")
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=REPO_ROOT,
        help="Repository root",
    )
    args = parser.parse_args()
    repo_root = args.repo_root.resolve()

    file_df, series_df, review_df = build_manifests(repo_root)

    if file_df.empty:
        print("No DICOM files found in source folders.", file=sys.stderr)
        return 1

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    REVIEW_DIR.mkdir(parents=True, exist_ok=True)

    file_csv = OUTPUT_DIR / "file_manifest.csv"
    series_csv = OUTPUT_DIR / "series_manifest.csv"
    review_csv = REVIEW_DIR / "needs_review.csv"

    file_df.to_csv(file_csv, index=False)
    series_df.to_csv(series_csv, index=False)
    review_df.to_csv(review_csv, index=False)

    print(f"Wrote {file_csv} ({len(file_df)} files)")
    print(f"Wrote {series_csv} ({len(series_df)} series)")
    print(f"Wrote {review_csv} ({len(review_df)} series needing review)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
