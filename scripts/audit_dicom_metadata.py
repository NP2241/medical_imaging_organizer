#!/usr/bin/env python3
"""Audit DICOM metadata for CT/MR proof-of-concept datasets."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Any

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.classify.series_type import classify_series, metadata_text_blob  # noqa: E402
from src.metadata.dicom_reader import METADATA_FIELDS, iter_dicom_files, read_dicom_metadata  # noqa: E402

OUTPUT_DIR = REPO_ROOT / "output" / "audit"

FOLDER_HINTS = (
    "ct",
    "lung",
    "nlst",
    "mr",
    "prostate",
    "prostatex",
    "series",
)


def discover_source_folders(search_roots: list[Path]) -> list[Path]:
    """Find CT/MR series folders under search roots."""
    found: dict[Path, None] = {}

    for root in search_roots:
        if not root.exists():
            continue
        root = root.resolve()

        if root == REPO_ROOT.resolve():
            for child in root.iterdir():
                if not child.is_dir() or child.name.startswith("."):
                    continue
                name = child.name.lower()
                if any(h in name for h in FOLDER_HINTS) and _folder_has_dicom(child):
                    found[child] = None

        if root.name == "Downloads" or "Downloads" in str(root):
            for path in root.rglob("*"):
                if not path.is_dir():
                    continue
                if path.name.startswith("."):
                    continue
                try:
                    rel_depth = len(path.relative_to(root).parts)
                except ValueError:
                    continue
                if rel_depth > 4:
                    continue
                name = path.name.lower()
                if any(h in name for h in FOLDER_HINTS) and _folder_has_dicom(path):
                    found[path] = None

    ordered = sorted(found.keys(), key=lambda p: (p != REPO_ROOT.resolve() / p.name, str(p)))
    unique: list[Path] = []
    seen_labels: set[str] = set()
    for path in ordered:
        label = path.name
        if label in seen_labels and REPO_ROOT.resolve() in path.parents:
            continue
        if label in seen_labels:
            repo_copy = REPO_ROOT / label
            if repo_copy in found and repo_copy not in unique:
                continue
        seen_labels.add(label)
        unique.append(path)
    return unique


def _folder_has_dicom(folder: Path) -> bool:
    for path in folder.rglob("*"):
        if path.is_file() and path.suffix.lower() in {".dcm", ".dicom"}:
            return True
        if path.is_file() and path.suffix == "" and path.name.startswith("instance-"):
            return True
    return False


def read_metadata(path: Path, source_label: str) -> dict[str, Any]:
    row = read_dicom_metadata(path)
    row["source_folder_label"] = source_label
    return row


def build_series_summary(file_df: pd.DataFrame) -> pd.DataFrame:
    if file_df.empty:
        return pd.DataFrame()

    group_cols = ["source_folder_label", "SeriesInstanceUID"]
    rows: list[dict[str, Any]] = []

    for (source_label, series_uid), group in file_df.groupby(group_cols, dropna=False):
        group = group.sort_values("file_path")
        rep = group.iloc[0].to_dict()
        if group["DiffusionBValue"].notna().any():
            rep["DiffusionBValue"] = group["DiffusionBValue"].dropna().iloc[0]
        classification = classify_series(rep)
        row = {
            "source_folder_label": source_label,
            "SeriesInstanceUID": series_uid,
            "n_files": len(group),
            "first_file_path": group.iloc[0]["file_path"],
            "PatientID": rep.get("PatientID"),
            "StudyInstanceUID": rep.get("StudyInstanceUID"),
            "Modality": rep.get("Modality"),
            "BodyPartExamined": rep.get("BodyPartExamined"),
            "StudyDescription": rep.get("StudyDescription"),
            "SeriesDescription": rep.get("SeriesDescription"),
            "ProtocolName": rep.get("ProtocolName"),
            "SequenceName": rep.get("SequenceName"),
            "MRAcquisitionType": rep.get("MRAcquisitionType"),
            "Manufacturer": rep.get("Manufacturer"),
            "MagneticFieldStrength": rep.get("MagneticFieldStrength"),
            "SliceThickness": rep.get("SliceThickness"),
            "RepetitionTime": rep.get("RepetitionTime"),
            "EchoTime": rep.get("EchoTime"),
            "DiffusionBValue": rep.get("DiffusionBValue"),
            "inferred_series_type": classification["inferred_series_type"],
            "classification_confidence": classification["confidence"],
            "needs_review": classification["needs_review"],
            "classification_reason": classification["reason"],
        }
        rows.append(row)

    return pd.DataFrame(rows)


def _field_population_stats(df: pd.DataFrame, fields: list[str]) -> list[tuple[str, float, int]]:
    stats: list[tuple[str, float, int]] = []
    n = len(df)
    for field in fields:
        if field not in df.columns:
            stats.append((field, 0.0, 0))
            continue
        populated = df[field].notna() & (df[field].astype(str).str.strip() != "")
        count = int(populated.sum())
        pct = (count / n * 100) if n else 0.0
        stats.append((field, pct, count))
    return stats


def write_report(
    folders: list[Path],
    file_df: pd.DataFrame,
    series_df: pd.DataFrame,
    out_path: Path,
) -> None:
    lines: list[str] = []
    lines.append("# DICOM Metadata Audit Report\n")
    lines.append("## Audited locations\n")
    for folder in folders:
        n = len(file_df[file_df["source_folder_label"] == folder.name]) if not file_df.empty else 0
        lines.append(f"- `{folder}` — **{n}** DICOM files\n")

    lines.append("\n## Inventory summary\n")
    if file_df.empty:
        lines.append("No DICOM files were found.\n")
    else:
        lines.append(f"- **Total DICOM files:** {len(file_df)}\n")
        lines.append(
            f"- **Unique patients (PatientID):** {file_df['PatientID'].nunique(dropna=True)}\n"
        )
        lines.append(
            f"- **Unique studies (StudyInstanceUID):** "
            f"{file_df['StudyInstanceUID'].nunique(dropna=True)}\n"
        )
        lines.append(
            f"- **Unique series (SeriesInstanceUID):** "
            f"{file_df['SeriesInstanceUID'].nunique(dropna=True)}\n"
        )
        modalities = file_df["Modality"].dropna().unique().tolist()
        lines.append(
            f"- **Modalities present:** {', '.join(sorted(set(str(m) for m in modalities))) or 'none'}\n"
        )

    lines.append("\n## Metadata field coverage (file level)\n")
    lines.append("| Field | Populated % | Non-null count |\n")
    lines.append("| --- | ---: | ---: |\n")
    stats = _field_population_stats(file_df, METADATA_FIELDS)
    sparse = [s for s in stats if s[1] < 50]
    rich = [s for s in stats if s[1] >= 80]
    for field, pct, count in stats:
        lines.append(f"| {field} | {pct:.1f}% | {count} |\n")
    lines.append("\n**Well-populated fields (≥80%):** ")
    lines.append(", ".join(s[0] for s in rich) if rich else "none")
    lines.append("\n\n**Sparse or missing fields (<50%):** ")
    lines.append(", ".join(s[0] for s in sparse) if sparse else "none")
    lines.append("\n")

    lines.append("\n## Series classification results\n")
    if not series_df.empty:
        for _, srow in series_df.iterrows():
            lines.append(
                f"- `{srow['source_folder_label']}` / `{srow['SeriesInstanceUID']}`: "
                f"**{srow['inferred_series_type']}** "
                f"(confidence {srow['classification_confidence']}, "
                f"needs_review={srow['needs_review']}) — {srow['classification_reason']}\n"
            )
    else:
        lines.append("- No series summarized.\n")

    mr_files = file_df[file_df["source_folder_label"].str.contains("prostate", case=False, na=False)]
    ct_files = file_df[file_df["source_folder_label"].str.contains("lung|nlst|ct", case=False, na=False)]

    lines.append("\n## MR prostate: DWI / diffusion metadata\n")
    if mr_files.empty:
        lines.append("MR folder not found in audit.\n")
    else:
        b_pop = mr_files["DiffusionBValue"].notna().sum()
        diffusion_text = mr_files.apply(
            lambda r: bool(
                re.search(r"dwi|diffusion|adc|bval|b-value|ep2d", metadata_text_blob(r.to_dict()), re.I)
            ),
            axis=1,
        ).sum()
        lines.append(f"- Files with `DiffusionBValue` tag: **{b_pop}** / {len(mr_files)}\n")
        lines.append(
            f"- Files with diffusion-related keywords in text fields: **{diffusion_text}** / {len(mr_files)}\n"
        )
        mr_series = series_df[series_df["source_folder_label"].str.contains("prostate", case=False, na=False)]
        if not mr_series.empty:
            lines.append(
                f"- Inferred MR type: **{mr_series.iloc[0]['inferred_series_type']}** "
                f"({mr_series.iloc[0]['classification_reason']})\n"
            )

    lines.append("\n## CT lung: screening / variant metadata\n")
    if ct_files.empty:
        lines.append("CT folder not found in audit.\n")
    else:
        ct_series = series_df[series_df["source_folder_label"].str.contains("lung|nlst|ct", case=False, na=False)]
        for field in ("BodyPartExamined", "StudyDescription", "SeriesDescription", "ProtocolName"):
            sample = ct_files[field].dropna().unique()[:3]
            lines.append(f"- `{field}` examples: {list(sample)}\n")
        if not ct_series.empty:
            lines.append(
                f"- Inferred CT type: **{ct_series.iloc[0]['inferred_series_type']}** "
                f"(confidence {ct_series.iloc[0]['classification_confidence']})\n"
            )

    lines.append("\n## What this small dataset demonstrates well\n")
    lines.append(
        "- End-to-end **DICOM header parsing** without loading pixels (`stop_before_pixels=True`).\n"
        "- **Subject / study / series grouping** via PatientID, StudyInstanceUID, SeriesInstanceUID.\n"
        "- **Metadata-driven series typing** with explicit confidence and `needs_review` flags.\n"
        "- A **structured manifest** (CSV) suitable for SQL/pandas queries in downstream research pipelines.\n"
        "- Contrasting **CT vs MR** metadata conventions on real public samples (NLST lung CT, PROSTATEx MR).\n"
    )

    lines.append("\n## What this dataset cannot demonstrate (limitations)\n")
    lines.append(
        "- Multi-sequence MR protocols (simultaneous T1, T2, FLAIR, DWI, perfusion) from a single exam.\n"
        "- **NIfTI** or JSON sidecar ingestion paths.\n"
        "- Perfusion / dynamic contrast series classification.\n"
        "- Cross-site harmonization, PHI de-identification QA, or large-scale batch performance.\n"
        "- Ambiguous-series disambiguation when labels conflict across vendors.\n"
        "- Full **subject-centric folder reorganization** at scale (only two flat series folders today).\n"
    )

    lines.append("\n## Recommended proof-of-concept plan (UW Radiology)\n")
    lines.append(
        "1. **Ingest layer** — Watch `data/raw/` for DICOM (and stub NIfTI/JSON readers); "
        "normalize paths; write `output/manifest/file_manifest.csv` from this audit pattern.\n"
    )
    lines.append(
        "2. **Canonical IDs** — Enforce directory layout "
        "`data/organized/{PatientID}/{StudyInstanceUID}/{inferred_series_type}/` "
        "using soft links or copies; keep original paths in the manifest.\n"
    )
    lines.append(
        "3. **Classifier v1** — Promote the rules in this audit to a versioned module "
        "(`src/classify/series_type.py`) with unit tests on token matching; "
        "route low-confidence rows to `needs_review.csv` for radiologist/technologist relabeling.\n"
    )
    lines.append(
        "4. **Queryable dataset** — Publish series + file manifests to SQLite; "
        "demo queries: list all DWI series, all CT lung screening, studies per PatientID.\n"
    )
    lines.append(
        "5. **Stretch (after PoC)** — Add 1–2 additional public multi-sequence MR studies; "
        "implement NIfTI header/sidecar parser; compare rule-based vs embedding-assisted labels.\n"
    )
    lines.append(
        "\nThis PoC directly supports the UW Radiology goal: "
        "**parse metadata → classify series → organize by subject/series type → expose a queryable research manifest**, "
        "using the two series already in-repo as a credible interview demo.\n"
    )

    out_path.write_text("".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit DICOM metadata for PoC datasets.")
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=REPO_ROOT,
        help="Repository root (default: parent of scripts/)",
    )
    parser.add_argument(
        "--also-search-downloads",
        action="store_true",
        help="Also scan ~/Downloads for similarly named folders",
    )
    args = parser.parse_args()
    repo_root = args.repo_root.resolve()
    search_roots = [repo_root]
    downloads = Path.home() / "Downloads"
    if args.also_search_downloads and downloads not in search_roots:
        search_roots.append(downloads)

    folders = discover_source_folders(search_roots)
    if not folders:
        print("No DICOM source folders detected.", file=sys.stderr)
        return 1

    print("Detected source folders:")
    for folder in folders:
        print(f"  - {folder}")

    all_rows: list[dict[str, Any]] = []
    for folder in folders:
        label = folder.name
        for dcm_path in iter_dicom_files(folder):
            all_rows.append(read_metadata(dcm_path, label))

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    file_csv = OUTPUT_DIR / "file_level_metadata.csv"
    series_csv = OUTPUT_DIR / "series_level_summary.csv"
    report_md = OUTPUT_DIR / "metadata_audit_report.md"

    file_df = pd.DataFrame(all_rows)
    file_df.to_csv(file_csv, index=False)
    series_df = build_series_summary(file_df)
    series_df.to_csv(series_csv, index=False)
    write_report(folders, file_df, series_df, report_md)

    print(f"\nWrote {file_csv}")
    print(f"Wrote {series_csv}")
    print(f"Wrote {report_md}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
