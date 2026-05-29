"""Streamlit dashboard for DICOM manifest review."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

REPO_ROOT = Path(__file__).resolve().parent
SERIES_MANIFEST = REPO_ROOT / "output" / "manifest" / "series_manifest.csv"
FILE_MANIFEST = REPO_ROOT / "output" / "manifest" / "file_manifest.csv"
REVIEW_DIR = REPO_ROOT / "output" / "review"
CORRECTED_OUTPUT = REVIEW_DIR / "corrected_series_manifest.csv"

REVIEW_THRESHOLD = 0.75


@st.cache_data
def load_data() -> tuple[pd.DataFrame, pd.DataFrame]:
    if not SERIES_MANIFEST.is_file():
        return pd.DataFrame(), pd.DataFrame()
    series_df = pd.read_csv(SERIES_MANIFEST)
    file_df = pd.read_csv(FILE_MANIFEST) if FILE_MANIFEST.is_file() else pd.DataFrame()
    return series_df, file_df


def main() -> None:
    st.set_page_config(page_title="Medical Imaging Organizer", layout="wide")
    st.title("Medical Imaging Data Organizer")
    st.caption("Metadata-first DICOM proof of concept — UW Radiology research demo")

    series_df, file_df = load_data()

    if series_df.empty:
        st.warning(
            "No manifest found. Run `python scripts/build_manifest.py` first.",
            icon="⚠️",
        )
        return

    n_files = len(file_df) if not file_df.empty else int(series_df["n_files"].sum())
    n_patients = series_df["PatientID"].nunique()
    n_studies = series_df["StudyInstanceUID"].nunique()
    n_series = len(series_df)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total files", n_files)
    c2.metric("Patients", n_patients)
    c3.metric("Studies", n_studies)
    c4.metric("Series", n_series)

    st.subheader("Series counts by inferred type")
    type_counts = (
        series_df.groupby("inferred_series_type")["SeriesInstanceUID"]
        .count()
        .reset_index(name="count")
        .sort_values("count", ascending=False)
    )
    st.dataframe(type_counts, use_container_width=True, hide_index=True)

    st.subheader("Series-level manifest")
    st.dataframe(series_df, use_container_width=True, hide_index=True)

    review_mask = series_df["needs_review"].astype(bool) | (series_df["confidence"] < REVIEW_THRESHOLD)
    review_df = series_df.loc[review_mask].copy()

    st.subheader("Series needing review")
    if review_df.empty:
        st.success("All series passed the review threshold.")
    else:
        st.dataframe(review_df, use_container_width=True, hide_index=True)

    st.subheader("Correct labels (human review)")
    st.write(
        "Edit `inferred_series_type` and `needs_review` below, then export a corrected manifest."
    )

    editable_cols = [
        "SeriesInstanceUID",
        "source_folder",
        "Modality",
        "SeriesDescription",
        "inferred_series_type",
        "confidence",
        "needs_review",
        "reason",
    ]
    edit_df = series_df[[c for c in editable_cols if c in series_df.columns]].copy()
    edited = st.data_editor(
        edit_df,
        num_rows="fixed",
        use_container_width=True,
        column_config={
            "inferred_series_type": st.column_config.TextColumn("Inferred type"),
            "needs_review": st.column_config.CheckboxColumn("Needs review"),
        },
        key="series_editor",
    )

    if st.button("Export corrected series manifest"):
        REVIEW_DIR.mkdir(parents=True, exist_ok=True)
        merged = series_df.copy()
        for col in ("inferred_series_type", "needs_review"):
            if col in edited.columns:
                merged[col] = edited[col].values
        merged.to_csv(CORRECTED_OUTPUT, index=False)
        st.success(f"Saved {CORRECTED_OUTPUT}")


if __name__ == "__main__":
    main()
