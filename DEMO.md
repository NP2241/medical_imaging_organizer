# Medical Imaging Organizer Demo

Interview-ready walkthrough for the UW Health Radiology medical imaging data organization proof of concept.

---

## 1. Why this prototype exists

This repository was built as a **proof of concept** for a UW Health Radiology project focused on organizing large imaging datasets for downstream research — not on diagnosing disease from pixels.

The target production project involves:

- A large dataset of **>6,000 stroke imaging studies**
- **CT and MR** scans from heterogeneous sources
- **Multiple series per exam** (T1, T2, FLAIR, DWI, perfusion, CT variants, and more)
- **Heterogeneous naming conventions** across vendors, sites, and protocols
- Parsing **DICOM headers, NIfTI headers, and JSON sidecars**
- Identifying and classifying **series types** from metadata
- Organizing data systematically by **subject ID and series type**
- Creating a **structured, queryable dataset** for research pipelines

This prototype is **not diagnostic AI**. It focuses on **metadata engineering and dataset organization**: parsing headers, grouping files, classifying series from auditable rules, routing uncertain labels for human review, and publishing queryable manifests.

---

## 2. Design decisions we made

| Decision | Rationale |
| --- | --- |
| **Small public DICOM samples** | Reproducible for anyone who clones the repo; no confidential UW data required to demo the workflow. |
| **Both CT and MR included** | Modality-aware classification logic is a core requirement of the target stroke dataset. |
| **`stop_before_pixels=True`** | Header-only parsing is fast, safe, and sufficient for organization — no pixel loading needed. |
| **Transparent rule-based classification first** | Clinical and research data organization needs **auditable** behavior before any ML assist. |
| **Confidence + `needs_review` flags** | The classifier does not pretend to be perfect; low-confidence rows are explicitly flagged. |
| **Symlinks for organization** | Original sample data stays untouched; organized layout is reproducible from manifests. |
| **SQLite database** | Downstream researchers need **queryable manifests**, not just folders on disk. |
| **Streamlit dashboard** | Lightweight human-review interface for correcting labels without editing CSVs by hand. |

---

## 3. What data is included

Two **public** DICOM sample folders are committed intentionally so the project is fully reproducible:

| Folder | Files | Modality | PatientID | Inferred type |
| --- | ---: | --- | --- | --- |
| `ct-lung-screening-nlst-series/` | 150 | CT | 112516 | `CT_LUNG_SCREENING` |
| `mr-prostate-prostatex-series/` | 57 | MR | ProstateX-0204 | `MR_DWI` |

These are **not stroke studies**, but they match the **engineering shape** of the target problem:

- Real DICOM files with real vendor metadata
- CT vs MR modality contrast
- Standard **PatientID → StudyInstanceUID → SeriesInstanceUID** hierarchy
- Metadata-based series classification from text fields and tags

See `CITATION.txt` in each folder for data attribution.

---

## 4. What the pipeline does

```text
public DICOM folders
  → header-only metadata extraction
  → file-level manifest
  → group by PatientID / StudyInstanceUID / SeriesInstanceUID
  → series-level manifest
  → metadata-based series classification
  → organized subject/study/type layout
  → needs_review.csv
  → SQLite query database
  → Streamlit review dashboard
```

### Main outputs

| Output | Path | Committed? |
| --- | --- | --- |
| File manifest | `output/manifest/file_manifest.csv` | Generated (run pipeline) |
| Series manifest | `output/manifest/series_manifest.csv` | Yes (sample result) |
| Organized manifest | `output/manifest/organized_file_manifest.csv` | Generated |
| Review queue | `output/review/needs_review.csv` | Yes (sample result) |
| SQLite database | `output/database/imaging_manifest.sqlite` | Generated |
| Audit report | `output/audit/metadata_audit_report.md` | Yes |
| Organized layout | `data/organized/{PatientID}/{StudyInstanceUID}/{type}/{SeriesInstanceUID}/` | Generated (symlinks) |

---

## 5. How well it worked on the included sample

Measured results from the committed public data:

| Metric | Result |
| --- | --- |
| Total DICOM files parsed | **207** |
| Patients | **2** |
| Studies | **2** |
| Unique series | **2** |
| Modalities | **CT, MR** |

**100% field coverage** for: PatientID, StudyInstanceUID, SeriesInstanceUID, Modality, BodyPartExamined, StudyDescription, SeriesDescription, ImageType, Manufacturer, ManufacturerModelName, SliceThickness, Rows, Columns.

**Classification results:**

- `CT_LUNG_SCREENING` — confidence **0.85** (cues: chest, nlst)
- `MR_DWI` — confidence **0.84** (cues: diffusion, ep2d)

**Review queue:** `needs_review.csv` is **empty** (headers only) because both series exceeded the 0.75 confidence threshold.

**SQLite** (after running `create_query_db.py`):

- `files` table: **207** rows
- `series` table: **2** rows

**Tests:** **6 passed**

### Why this is a useful result

Even with only two small public series, the project proves the **core data-engineering workflow** end to end: parse → group → classify → organize → query → review. That skeleton is what matters before touching confidential clinical data at scale.

---

## 6. How this transfers to the UW Radiology project

This prototype does **not** solve the full clinical dataset problem. It demonstrates the skeleton I would use to approach it safely: **metadata extraction, normalization, grouping, transparent classification, review routing, organization, and queryable outputs.**

| UW project requirement | Prototype coverage |
| --- | --- |
| Parse imaging metadata | Parses DICOM headers with pydicom without loading pixels |
| DICOM / NIfTI / JSON support | DICOM implemented; NIfTI/JSON sidecars listed as next extension |
| Identify / classify series types | Transparent metadata rules for CT and MR; extensible to T1, DWI, FLAIR, perfusion, CTA, NCCT |
| Organize by subject and series type | Creates `data/organized/{PatientID}/{StudyInstanceUID}/{inferred_series_type}/{SeriesInstanceUID}/` |
| Queryable dataset | Writes CSV manifests and SQLite tables |
| Semi-automated / AI-assisted workflow | Current version is rule-based and auditable; AI-assisted suggestions would be added for ambiguous names |
| Human review | Low-confidence rows go to `needs_review.csv`; Streamlit allows manual review/correction |
| Large-scale dataset | Current data is small, but structure is batch-oriented and can scale to larger folders |

---

## 7. What this prototype does not do yet

Be direct about scope:

- It does **not** use the actual UW stroke dataset.
- It does **not** diagnose stroke or interpret images.
- It does **not** train a CNN or pixel-based classifier.
- It does **not** yet parse NIfTI headers or JSON sidecars.
- It does **not** yet demonstrate T1/T2/FLAIR/perfusion across a multi-sequence MR exam.
- It does **not** yet handle thousands of studies.
- It does **not** yet perform PHI/de-identification QA.
- It does **not** yet use embedding or LLM-based label suggestions.
- It uses only **two public sample series**, so ambiguous naming coverage is limited.

**Why that is acceptable:** The goal of this demo is not completeness. The goal is to show the **working architecture** and the **practical engineering judgment** needed before touching confidential clinical data.

---

## 8. Where AI assistance would fit

The current pipeline intentionally starts with **transparent rules** as a baseline. AI would augment — not replace — that foundation:

1. **Embeddings or LLM-assisted suggestions** for ambiguous `SeriesDescription` values
2. **Retrieval over a curated label dictionary** (site-specific protocol names → canonical series types)
3. **Confidence scores and human review** retained for every suggestion
4. **Never silently relabel** low-confidence clinical research data
5. **Log classifier reasons** for auditability

Examples where AI assist would help at scale:

- Ambiguous or abbreviated `SeriesDescription` strings
- Vendor-specific protocol names (Siemens `*ep_b400t`, GE `ASSET`, etc.)
- Missing tags (`DiffusionBValue` empty but diffusion implied by text)
- Conflicting metadata fields across files in the same series
- New scanner/site naming conventions not yet in rule tables

---

## 9. Commands to reproduce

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

---

## 10. Five-minute demo script

Use this order in an interview or lab meeting:

1. **Frame the problem** — Messy CT/MR DICOM studies need metadata organization (grouping, typing, querying) before downstream stroke or oncology research can begin. This repo shows that workflow on public sample data.

2. **Show header parsing** — 207 DICOM files parsed with `stop_before_pixels=True`; no pixels loaded. Point to `output/manifest/file_manifest.csv` and the 100% UID coverage.

3. **Show classification** — Open `output/manifest/series_manifest.csv`: CT lung screening (0.85) and MR DWI (0.84) with explicit `reason` strings. Rules live in `src/classify/series_type.py`.

4. **Show organization and query** — Walk `data/organized/{PatientID}/...` symlink tree; run or show SQLite demo queries from `create_query_db.py` (series counts, list DWI, files per patient).

5. **Show governance** — Empty `needs_review.csv` for this clean sample; explain that ambiguous series would land there. Open Streamlit for manual correction path; note future AI suggestions would remain **human-in-the-loop**.

---

For a shorter overview, see [README.md](README.md).
