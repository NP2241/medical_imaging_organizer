"""Organize DICOM files into subject/study/series-type layout."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Literal

import pandas as pd

from src.manifest.schema import ORGANIZED_FILE_MANIFEST_COLUMNS

OrganizeMode = Literal["symlink", "copy", "dry-run"]


def _organized_path(
    repo_root: Path,
    patient_id: str,
    study_uid: str,
    series_type: str,
    series_uid: str,
    filename: str,
) -> Path:
    return (
        repo_root
        / "data"
        / "organized"
        / patient_id
        / study_uid
        / series_type
        / series_uid
        / filename
    )


def _safe_segment(value: str | None, fallback: str) -> str:
    if value is None or str(value).strip() == "":
        return fallback
    return str(value).strip()


def organize_files(
    file_df: pd.DataFrame,
    repo_root: Path,
    mode: OrganizeMode = "symlink",
) -> pd.DataFrame:
    """Create organized layout and return manifest with organized_path column."""
    rows: list[dict] = []

    for _, row in file_df.iterrows():
        src = Path(row["file_path"])
        patient_id = _safe_segment(row.get("PatientID"), "unknown_patient")
        study_uid = _safe_segment(row.get("StudyInstanceUID"), "unknown_study")
        series_type = _safe_segment(row.get("inferred_series_type"), "UNKNOWN")
        series_uid = _safe_segment(row.get("SeriesInstanceUID"), "unknown_series")
        dest = _organized_path(repo_root, patient_id, study_uid, series_type, series_uid, src.name)

        out_row = row.to_dict()
        out_row["organized_path"] = str(dest)

        if mode != "dry-run":
            dest.parent.mkdir(parents=True, exist_ok=True)
            if dest.exists() or dest.is_symlink():
                dest.unlink()
            if mode == "symlink":
                dest.symlink_to(src.resolve())
            elif mode == "copy":
                shutil.copy2(src, dest)

        rows.append(out_row)

    result = pd.DataFrame(rows)
    return result[ORGANIZED_FILE_MANIFEST_COLUMNS]
