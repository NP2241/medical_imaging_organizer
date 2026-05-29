#!/usr/bin/env python3
"""Organize DICOM files into subject/study/series-type layout."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.organize.layout import organize_files  # noqa: E402

MANIFEST_DIR = REPO_ROOT / "output" / "manifest"


def main() -> int:
    parser = argparse.ArgumentParser(description="Organize DICOM files by subject/study/series type.")
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=REPO_ROOT,
        help="Repository root",
    )
    parser.add_argument(
        "--mode",
        choices=("symlink", "copy", "dry-run"),
        default="symlink",
        help="Organization mode (default: symlink)",
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        default=MANIFEST_DIR / "file_manifest.csv",
        help="Input file manifest CSV",
    )
    args = parser.parse_args()

    manifest_path = args.manifest.resolve()
    if not manifest_path.is_file():
        print(f"Manifest not found: {manifest_path}", file=sys.stderr)
        return 1

    file_df = pd.read_csv(manifest_path)
    organized_df = organize_files(file_df, args.repo_root.resolve(), mode=args.mode)

    out_path = MANIFEST_DIR / "organized_file_manifest.csv"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    organized_df.to_csv(out_path, index=False)

    print(f"Mode: {args.mode}")
    print(f"Wrote {out_path} ({len(organized_df)} files)")
    print(f"Organized layout root: {args.repo_root.resolve() / 'data' / 'organized'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
