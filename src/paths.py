"""Repository path conventions and raw dataset discovery."""

from __future__ import annotations

from pathlib import Path

RAW_DATA_ROOT = Path("data") / "raw"
ORGANIZED_DATA_ROOT = Path("data") / "organized"
OUTPUT_ROOT = Path("output")

# Tier folders under data/raw/: public samples vs. confidential UW slices.
RAW_DATA_TIERS = ("public", "uw")


def raw_data_root(repo_root: Path) -> Path:
    return repo_root / RAW_DATA_ROOT


def discover_raw_datasets(repo_root: Path) -> list[tuple[str, Path]]:
    """Return (source_label, folder) pairs for each dataset under data/raw/.

    Labels use tier-relative paths, e.g. ``public/ct-lung-screening-nlst-series``
    or ``uw/neil-mr-test``.
    """
    root = raw_data_root(repo_root)
    if not root.is_dir():
        return []

    datasets: list[tuple[str, Path]] = []
    for tier in RAW_DATA_TIERS:
        tier_dir = root / tier
        if not tier_dir.is_dir():
            continue
        for dataset_dir in sorted(tier_dir.iterdir()):
            if not dataset_dir.is_dir() or dataset_dir.name.startswith("."):
                continue
            datasets.append((f"{tier}/{dataset_dir.name}", dataset_dir))
    return datasets
