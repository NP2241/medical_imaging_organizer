"""Build file- and series-level manifests from DICOM source folders."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from src.classify.series_type import classify_series
from src.manifest.schema import (
    FILE_MANIFEST_COLUMNS,
    REVIEW_THRESHOLD,
    SERIES_MANIFEST_COLUMNS,
)
from src.metadata.dicom_reader import iter_dicom_files, read_dicom_metadata

DEFAULT_SOURCE_FOLDERS = (
    "ct-lung-screening-nlst-series",
    "mr-prostate-prostatex-series",
)


def _file_row(source_folder: str, meta: dict[str, Any], classification: dict[str, Any]) -> dict[str, Any]:
    row: dict[str, Any] = {
        "source_folder": source_folder,
        "file_path": meta.get("file_path"),
    }
    for col in FILE_MANIFEST_COLUMNS:
        if col in row:
            continue
        if col in classification:
            row[col] = classification[col]
        elif col in meta:
            row[col] = meta[col]
        else:
            row[col] = None
    return row


def _series_rep(group: pd.DataFrame) -> dict[str, Any]:
    """Pick representative metadata for series-level classification."""
    rep = group.sort_values("file_path").iloc[0].to_dict()
    has_b = group["DiffusionBValue"].notna().any() if "DiffusionBValue" in group.columns else False
    if has_b:
        bvals = group["DiffusionBValue"].dropna()
        if not bvals.empty:
            rep["DiffusionBValue"] = bvals.iloc[0]
    return rep


def build_manifests(
    repo_root: Path,
    source_folder_names: tuple[str, ...] = DEFAULT_SOURCE_FOLDERS,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Scan source folders and return (file_df, series_df, review_df)."""
    file_rows: list[dict[str, Any]] = []
    raw_by_series: dict[str, list[dict[str, Any]]] = {}

    for folder_name in source_folder_names:
        folder = repo_root / folder_name
        if not folder.is_dir():
            continue
        for dcm_path in iter_dicom_files(folder):
            meta = read_dicom_metadata(dcm_path)
            meta["source_folder"] = folder_name
            series_uid = meta.get("SeriesInstanceUID") or f"unknown-{dcm_path}"
            raw_by_series.setdefault(series_uid, []).append(meta)

    series_classifications: dict[str, dict[str, Any]] = {}
    for series_uid, metas in raw_by_series.items():
        group_df = pd.DataFrame(metas)
        rep = _series_rep(group_df)
        series_classifications[series_uid] = classify_series(rep)

    for series_uid, metas in raw_by_series.items():
        classification = series_classifications[series_uid]
        source_folder = metas[0].get("source_folder", "")
        for meta in metas:
            file_rows.append(_file_row(source_folder, meta, classification))

    file_df = pd.DataFrame(file_rows)
    if not file_df.empty:
        file_df = file_df[FILE_MANIFEST_COLUMNS]

    series_rows: list[dict[str, Any]] = []
    if not file_df.empty:
        for series_uid, group in file_df.groupby("SeriesInstanceUID", dropna=False):
            rep = group.iloc[0].to_dict()
            row = {col: rep.get(col) for col in SERIES_MANIFEST_COLUMNS if col != "n_files"}
            row["n_files"] = len(group)
            series_rows.append(row)

    series_df = pd.DataFrame(series_rows)
    if not series_df.empty:
        series_df = series_df[SERIES_MANIFEST_COLUMNS]

    review_df = _build_review_df(series_df)
    return file_df, series_df, review_df


def _build_review_df(series_df: pd.DataFrame) -> pd.DataFrame:
    """Series needing human review (needs_review or confidence below threshold)."""
    if series_df.empty:
        return pd.DataFrame(columns=SERIES_MANIFEST_COLUMNS)

    mask = series_df["needs_review"].astype(bool) | (series_df["confidence"] < REVIEW_THRESHOLD)
    review = series_df.loc[mask].copy()
    return review[SERIES_MANIFEST_COLUMNS]
