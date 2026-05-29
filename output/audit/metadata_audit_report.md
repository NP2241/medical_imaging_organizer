# DICOM Metadata Audit Report
## Audited locations
- `/Users/neilpendyala/Downloads/medical_imaging_organizer/ct-lung-screening-nlst-series` — **150** DICOM files
- `/Users/neilpendyala/Downloads/medical_imaging_organizer/mr-prostate-prostatex-series` — **57** DICOM files

## Inventory summary
- **Total DICOM files:** 207
- **Unique patients (PatientID):** 2
- **Unique studies (StudyInstanceUID):** 2
- **Unique series (SeriesInstanceUID):** 2
- **Modalities present:** CT, MR

## Metadata field coverage (file level)
| Field | Populated % | Non-null count |
| --- | ---: | ---: |
| PatientID | 100.0% | 207 |
| StudyInstanceUID | 100.0% | 207 |
| SeriesInstanceUID | 100.0% | 207 |
| Modality | 100.0% | 207 |
| BodyPartExamined | 100.0% | 207 |
| StudyDescription | 100.0% | 207 |
| SeriesDescription | 100.0% | 207 |
| ProtocolName | 27.5% | 57 |
| SequenceName | 27.5% | 57 |
| ScanningSequence | 27.5% | 57 |
| SequenceVariant | 27.5% | 57 |
| ScanOptions | 27.5% | 57 |
| MRAcquisitionType | 27.5% | 57 |
| ImageType | 100.0% | 207 |
| Manufacturer | 100.0% | 207 |
| ManufacturerModelName | 100.0% | 207 |
| MagneticFieldStrength | 27.5% | 57 |
| SliceThickness | 100.0% | 207 |
| RepetitionTime | 27.5% | 57 |
| EchoTime | 27.5% | 57 |
| DiffusionBValue | 0.0% | 0 |
| ContrastBolusAgent | 0.0% | 0 |
| NumberOfFrames | 0.0% | 0 |
| Rows | 100.0% | 207 |
| Columns | 100.0% | 207 |

**Well-populated fields (≥80%):** PatientID, StudyInstanceUID, SeriesInstanceUID, Modality, BodyPartExamined, StudyDescription, SeriesDescription, ImageType, Manufacturer, ManufacturerModelName, SliceThickness, Rows, Columns

**Sparse or missing fields (<50%):** ProtocolName, SequenceName, ScanningSequence, SequenceVariant, ScanOptions, MRAcquisitionType, MagneticFieldStrength, RepetitionTime, EchoTime, DiffusionBValue, ContrastBolusAgent, NumberOfFrames

## Series classification results
- `ct-lung-screening-nlst-series` / `1.2.840.113654.2.55.57669092321627294898588883865157458147`: **CT_LUNG_SCREENING** (confidence 0.85, needs_review=False) — CT with lung-screening cues: chest, nlst
- `mr-prostate-prostatex-series` / `1.3.6.1.4.1.14519.5.2.1.7311.5101.184815022142880568898393767017`: **MR_DWI** (confidence 0.84, needs_review=False) — MR diffusion/DWI cues: diffusion, ep2d

## MR prostate: DWI / diffusion metadata
- Files with `DiffusionBValue` tag: **0** / 57
- Files with diffusion-related keywords in text fields: **57** / 57
- Inferred MR type: **MR_DWI** (MR diffusion/DWI cues: diffusion, ep2d)

## CT lung: screening / variant metadata
- `BodyPartExamined` examples: ['CHEST']
- `StudyDescription` examples: ['NLST-LSS']
- `SeriesDescription` examples: ['0,OPA,SE,VZOOM,B30f,278,2,120,60,30,na']
- `ProtocolName` examples: []
- Inferred CT type: **CT_LUNG_SCREENING** (confidence 0.85)

## What this small dataset demonstrates well
- End-to-end **DICOM header parsing** without loading pixels (`stop_before_pixels=True`).
- **Subject / study / series grouping** via PatientID, StudyInstanceUID, SeriesInstanceUID.
- **Metadata-driven series typing** with explicit confidence and `needs_review` flags.
- A **structured manifest** (CSV) suitable for SQL/pandas queries in downstream research pipelines.
- Contrasting **CT vs MR** metadata conventions on real public samples (NLST lung CT, PROSTATEx MR).

## What this dataset cannot demonstrate (limitations)
- Multi-sequence MR protocols (simultaneous T1, T2, FLAIR, DWI, perfusion) from a single exam.
- **NIfTI** or JSON sidecar ingestion paths.
- Perfusion / dynamic contrast series classification.
- Cross-site harmonization, PHI de-identification QA, or large-scale batch performance.
- Ambiguous-series disambiguation when labels conflict across vendors.
- Full **subject-centric folder reorganization** at scale (only two flat series folders today).

## Recommended proof-of-concept plan (UW Radiology)
1. **Ingest layer** — Watch `data/raw/` for DICOM (and stub NIfTI/JSON readers); normalize paths; write `output/manifest/file_index.parquet` from this audit pattern.
2. **Canonical IDs** — Enforce directory layout `data/organized/{PatientID}/{StudyInstanceUID}/{inferred_series_type}/` using soft links or copies; keep original paths in the manifest.
3. **Classifier v1** — Promote the rules in this audit to a versioned module (`src/classify/series_type.py`) with unit tests on token matching; route low-confidence rows to `needs_review.csv` for radiologist/technologist relabeling.
4. **Queryable dataset** — Publish `series_level_summary` + file index to SQLite or DuckDB; demo queries: list all DWI series, all CT lung screening, studies per PatientID.
5. **Stretch (after PoC)** — Add 1–2 additional public multi-sequence MR studies; implement NIfTI header/sidecar parser; compare rule-based vs embedding-assisted labels.

This PoC directly supports the UW Radiology goal: **parse metadata → classify series → organize by subject/series type → expose a queryable research manifest**, using the two series already in-repo as a credible interview demo.
