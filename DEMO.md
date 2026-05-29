# Medical Imaging Organizer Demo

This repository demonstrates a metadata-first pipeline for organizing small public CT/MR DICOM series into structured, queryable research manifests. It focuses on DICOM metadata parsing, series-level grouping, metadata-based classification, reproducible organization, and human-review routing. It does not perform diagnosis or pixel-level image interpretation.

## 1. Included sample data

| Folder | Files | Modality | PatientID | Inferred type |
| --- | ---: | --- | --- | --- |
| `ct-lung-screening-nlst-series/` | 150 | CT | 112516 | `CT_LUNG_SCREENING` |
| `mr-prostate-prostatex-series/` | 57 | MR | ProstateX-0204 | `MR_DWI` |

These are small public DICOM samples committed for reproducibility. They are not stroke studies, but they preserve the relevant engineering structure: real DICOM headers, CT/MR modality contrast, PatientID / StudyInstanceUID / SeriesInstanceUID hierarchy, and metadata-driven series classification.

Attribution: `CITATION.txt` in each folder.

## 2. Pipeline overview

```text
DICOM folders
  → header-only metadata extraction
  → file-level manifest
  → PatientID / StudyInstanceUID / SeriesInstanceUID grouping
  → series-level manifest
  → metadata-based series classification
  → organized subject/study/type layout
  → review queue
  → SQLite query database
  → Streamlit review dashboard
```

- **Header extraction** uses `pydicom.dcmread(..., stop_before_pixels=True, force=True)`.
- **File-level manifest** stores one row per DICOM file.
- **Series-level manifest** groups files by DICOM UID hierarchy.
- **Classifier** assigns a canonical series label plus confidence and reason.
- **Organization** creates a symlink layout without modifying source files.
- **SQLite** enables downstream queries over files and series.
- **Streamlit** provides a simple correction and review interface.

## 3. Series classifier

The classifier is a transparent metadata classifier, not a trained imaging model. It combines fields such as `Modality`, `BodyPartExamined`, `StudyDescription`, `SeriesDescription`, `ProtocolName`, `SequenceName`, and `ImageType`, then applies auditable token rules defined in `src/classify/series_type.py`.

| Series | Metadata cues | Output |
| --- | --- | --- |
| CT sample | `Modality=CT`, `BodyPartExamined=CHEST`, `StudyDescription=NLST-LSS` | `CT_LUNG_SCREENING`, confidence 0.85 |
| MR sample | `Modality=MR`, `SeriesDescription=ep2d_diff_tra_DYNDIST`, `ProtocolName=ep2d_diff_tra` | `MR_DWI`, confidence 0.84 |

Confidence is a rule-strength score, not a learned probability. Low-confidence or unknown series are routed to `output/review/needs_review.csv`. Current rules are intentionally readable and easy to modify.

The rule table is structured so additional labels such as `MR_T1`, `MR_T2`, `MR_FLAIR`, `MR_ADC`, `MR_PERFUSION`, `CTA`, `NCCT`, and `CT_PERFUSION` can be added as more representative series are introduced.

## 4. Outputs

| Output | Path | Purpose |
| --- | --- | --- |
| File manifest | `output/manifest/file_manifest.csv` | One row per DICOM file |
| Series manifest | `output/manifest/series_manifest.csv` | One row per DICOM series |
| Organized manifest | `output/manifest/organized_file_manifest.csv` | Original path plus organized path |
| Review queue | `output/review/needs_review.csv` | Low-confidence or unknown series |
| SQLite database | `output/database/imaging_manifest.sqlite` | Queryable `files` and `series` tables |
| Organized layout | `data/organized/{PatientID}/{StudyInstanceUID}/{type}/{SeriesInstanceUID}/` | Reproducible symlink organization |

## 5. Results on included data

When the pipeline runs on the two included sample folders, it processes **207 DICOM files** across **2 patients**, **2 imaging studies**, and **2 distinct series**. In DICOM terms, a *patient* can have one or more *studies* (individual exam sessions), each study can contain one or more *series* (a consistent acquisition such as a CT chest scan or an MR diffusion sequence), and each series is made up of individual *image files* (slices or volumes). The pipeline reads only the header metadata from each file — not the pixel data — and uses standard DICOM identifiers to group and classify the data.

### Inventory

| Source folder | PatientID | Modality | Body part | Files in series | Canonical label |
| --- | --- | --- | --- | ---: | --- |
| `ct-lung-screening-nlst-series/` | 112516 | CT | CHEST | 150 | `CT_LUNG_SCREENING` |
| `mr-prostate-prostatex-series/` | ProstateX-0204 | MR | PROSTATE | 57 | `MR_DWI` |

Both series were parsed without read errors. Every file retained its original path in the manifest; organization added symlink paths under `data/organized/` without modifying the source folders.

### Metadata extraction

The pipeline extracted header fields needed for grouping and classification. Core identifiers and descriptive fields were present on all 207 files:

| Field group | Fields | Coverage |
| --- | --- | --- |
| Identifiers | PatientID, StudyInstanceUID, SeriesInstanceUID | 207 / 207 (100%) |
| Exam context | Modality, BodyPartExamined, StudyDescription, SeriesDescription | 207 / 207 (100%) |
| Acquisition details | ImageType, Manufacturer, ManufacturerModelName, SliceThickness, Rows, Columns | 207 / 207 (100%) |

MR-specific sequence fields (`ProtocolName`, `SequenceName`, `DiffusionBValue`, etc.) were populated on the 57 MR files only, as expected. The CT series did not carry those tags. Notably, `DiffusionBValue` was empty on all MR files; the MR series was still classified as `MR_DWI` from text cues in `SeriesDescription` (`ep2d_diff_tra_DYNDIST`) and `ProtocolName` (`ep2d_diff_tra`).

### Classification

Each series received a canonical label, a confidence score, a human-readable reason, and a review flag:

| Label | Confidence | Reason | Needs review |
| --- | ---: | --- | --- |
| `CT_LUNG_SCREENING` | 0.85 | Matched CT lung-screening cues: `chest`, `nlst` | No |
| `MR_DWI` | 0.84 | Matched MR diffusion cues: `diffusion`, `ep2d` | No |

Both series exceeded the 0.75 review threshold, so `output/review/needs_review.csv` contains headers only and no data rows. In a larger dataset, series with weak or conflicting metadata would appear in that file for manual validation.

### Organization and query outputs

After classification, the pipeline produced:

- **File manifest** (`output/manifest/file_manifest.csv`): 207 rows, one per DICOM file, each linked to its patient, study, series, and inferred label.
- **Series manifest** (`output/manifest/series_manifest.csv`): 2 rows, one per series, with file counts and classification results.
- **Organized layout** (`data/organized/`): 207 symlinks arranged as `{PatientID}/{StudyInstanceUID}/{inferred_series_type}/{SeriesInstanceUID}/`.
- **SQLite database** (`output/database/imaging_manifest.sqlite`): `files` table with 207 rows; `series` table with 2 rows. Demo queries (series counts by type, list DWI series, files per patient) run successfully against these tables.

### Validation

Six unit tests cover the classifier on synthetic metadata examples (CT lung screening, MR DWI, MR FLAIR, MR T1, generic CT, and empty metadata). All passed.

Taken together, these results show that the full workflow — parse headers, group by DICOM hierarchy, classify series from metadata, organize into a subject-centric layout, and publish queryable manifests — runs correctly on real DICOM data, even though the sample contains only two series.

## 6. Transfer to the UW Radiology project

| UW Radiology project need | Prototype coverage |
| --- | --- |
| Parse imaging metadata | DICOM header parsing implemented with `pydicom`; NIfTI/JSON sidecars are natural next readers |
| CT and MR scans | Includes one CT series and one MR series |
| Multiple series per exam | Series-level grouping implemented through `SeriesInstanceUID`; current sample has one series per study |
| Heterogeneous naming conventions | Uses metadata token rules over fields like `SeriesDescription`, `ProtocolName`, `StudyDescription`, and `BodyPartExamined` |
| Identify/classify series types | Implements `CT_LUNG_SCREENING` and `MR_DWI`; classifier is extensible to T1, DWI, FLAIR, perfusion, and CT variants |
| Organize by subject ID and series type | Generates `data/organized/{PatientID}/{StudyInstanceUID}/{inferred_series_type}/{SeriesInstanceUID}/` |
| Structured/queryable dataset | Exports CSV manifests and SQLite tables |
| Semi-automated AI-assisted workflow | Current baseline is transparent rules; future AI assist can suggest labels for ambiguous series while retaining confidence/review controls |
| Human review | `needs_review.csv` and Streamlit correction path support manual validation |

The main transfer is architectural: the prototype separates metadata extraction, classification, organization, query, and review into separate components. That makes it easier to replace the sample data with a larger internal dataset, add more labels, add NIfTI/JSON readers, and introduce AI-assisted suggestions without changing the overall workflow.

## 7. Current limitations

- Only two public DICOM series are included.
- The sample does not include a multi-sequence MR exam with T1/T2/FLAIR/perfusion together.
- NIfTI and JSON sidecar parsing are not implemented yet.
- No PHI/de-identification QA is implemented yet.
- No embedding or LLM-based label suggestion is implemented yet.
- Confidence scores are rule-based, not learned probabilities.
- The prototype has not been stress-tested on thousands of studies.

These limitations are intentional for a small proof of concept; the current repo demonstrates the core workflow before scaling the label set, file formats, and dataset size.

## 8. Reproduce the pipeline

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

.venv/bin/python scripts/audit_dicom_metadata.py
.venv/bin/python scripts/build_manifest.py
.venv/bin/python scripts/organize_dataset.py --mode dry-run
.venv/bin/python scripts/organize_dataset.py --mode symlink
.venv/bin/python scripts/create_query_db.py
.venv/bin/pytest -q
.venv/bin/streamlit run app.py
```

For a shorter project overview, see [README.md](README.md).
