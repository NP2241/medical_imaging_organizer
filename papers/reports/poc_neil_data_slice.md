# POC Report: First UW MR Data Slice — Header Extraction Walkthrough

**Date:** July 2026  
**Scope:** Run the metadata-first pipeline on the first real UW MR export. No pixel processing, no diagnosis — just parse headers, group series, classify what we can, and flag what we cannot.  
**North star:** [Veena Nair job description](../source_material/Veena%20Nair%20-%20Radiology%20-%20CS%20Marketplace%20Job%20Description.docx.pdf) — parse metadata, classify series, organize by subject/type, build a queryable dataset for stroke imaging research.

---

## Input vs. output at a glance

| | **Input (what we received)** | **Output (what the pipeline produced)** |
| --- | --- | --- |
| **Format** | Nested folders of `.dcm` files | CSV manifests + organized symlink tree |
| **Location** | `data/raw/uw/neil-mr-test/MR/...` | `output/manifest/`, `output/review/`, `data/organized/` |
| **Granularity** | 382 individual DICOM files in 5 series folders | 1 row per file, 1 row per series, symlinks grouped by patient/study/type |
| **Identifiers used** | Folder names (`1`, `2`, … `5`) — **not trusted** | DICOM UIDs from headers (`PatientID`, `StudyInstanceUID`, `SeriesInstanceUID`) |
| **Classification** | None | Inferred series type + confidence score + review flag per series |

---

## Input format — what we received

The UW export arrived as a PACS-style folder tree. Folder names do **not** match DICOM UIDs — they are export conventions only.

```text
data/raw/uw/neil-mr-test/
  MR/
    20260701_111054/              ← scan session timestamp (not a DICOM UID)
      1/  I.00001.dcm … I.00030.dcm   (30 files)   SeriesDescription: 3Plane Loc SSFSE
      2/  I.00001.dcm … I.00032.dcm   (32 files)   SeriesDescription: Bias 48ch
      3/  I.00001.dcm … I.00032.dcm   (32 files)   SeriesDescription: Bias Body MPS
      4/  I.00001.dcm … I.00144.dcm   (144 files)  SeriesDescription: SE Map AP
      5/  I.00001.dcm … I.00144.dcm   (144 files)  SeriesDescription: SE Map PA MPS
```

**Input inventory:**

| Field | Value |
| --- | --- |
| Total DICOM files | 382 |
| Series (by export folder) | 5 |
| PatientID (from headers) | `RMRME051122` |
| Study description | `ABC-PS Phantom` |
| Modality | MR only |
| Scanner | GE SIGNA Premier |
| File naming | `I.NNNNN.dcm` (GE convention) |

**What the input does *not* tell us:** series type (T1, DWI, FLAIR, etc.). That has to be inferred from DICOM header text fields after extraction.

---

## Output format — what the pipeline produced

The pipeline creates three kinds of output: **manifests** (tables), a **review queue** (flagged series), and an **organized folder tree** (symlinks).

### 1. File manifest — one row per DICOM file

**Path:** `output/manifest/file_manifest.csv` (589 rows including public samples; 382 rows are UW)

| Column | What it contains |
| --- | --- |
| `file_path` | Original location of the `.dcm` file |
| `PatientID`, `StudyInstanceUID`, `SeriesInstanceUID` | DICOM identifiers used for grouping |
| `Modality`, `SeriesDescription`, `ProtocolName`, … | Extracted header fields (~20 columns) |
| `inferred_series_type` | Classifier label (e.g. `MR_GENERIC`, `MR_DWI`) |
| `confidence` | Rule-strength score (0.0–1.0) — see scoring section below |
| `needs_review` | `True` if confidence < 0.75 or label is uncertain |
| `reason` | Human-readable explanation of why that label was chosen |

### 2. Series manifest — one row per series (exam-level view)

**Path:** `output/manifest/series_manifest.csv` (7 series total: 5 UW + 2 public)

Same columns as the file manifest, plus `n_files` (slice count per series). This is the **primary table for reviewing what the pipeline thinks each series is.**

**UW slice results:**

| SeriesDescription | n_files | inferred_series_type | confidence | needs_review |
| --- | ---: | --- | ---: | --- |
| 3Plane Loc SSFSE | 30 | `MR_GENERIC` | 0.45 | yes |
| Bias 48ch | 32 | `MR_GENERIC` | 0.45 | yes |
| Bias Body MPS | 32 | `MR_GENERIC` | 0.45 | yes |
| SE Map AP | 144 | `MR_GENERIC` | 0.45 | yes |
| SE Map PA MPS | 144 | `MR_GENERIC` | 0.45 | yes |

### 3. Review queue — series the pipeline will not auto-label

**Path:** `output/review/needs_review.csv`

Contains the same columns as the series manifest, filtered to rows where `needs_review = True`. For this slice, all 5 UW series are here. These are the rows a radiologist or team member would confirm, correct, or relabel before trusting the organized output.

### 4. Organized symlink tree — clean folder layout

**Path:** `data/organized/{PatientID}/{StudyInstanceUID}/{inferred_series_type}/{SeriesInstanceUID}/`

Original files are **not moved or copied**. Symlinks point back to the raw export.

**UW example:**

```text
data/organized/RMRME051122/
  1.2.840.113619.6.495.269125255363366218850978540869928613505/   ← StudyInstanceUID
    MR_GENERIC/                                                     ← inferred type (placeholder)
      1.2.840.113619.2.495...392/   → 30 symlinks to series folder 1
      1.2.840.113619.2.495...393/   → 32 symlinks to series folder 2
      1.2.840.113619.2.495...395/   → 32 symlinks to series folder 3
      1.2.840.113619.2.495...396/   → 144 symlinks to series folder 4
      1.2.840.113619.2.495...397/   → 144 symlinks to series folder 5
```

**Path mapping table:** `output/manifest/organized_file_manifest.csv` — links every original `file_path` to its `organized_path` (589 rows).

### 5. Audit outputs

**Path:** `output/audit/`

| File | Purpose |
| --- | --- |
| `series_level_summary.csv` | Series manifest plus extra acquisition fields (`RepetitionTime`, `EchoTime`, `MRAcquisitionType`) |
| `file_level_metadata.csv` | Full header dump per file (all 25 extracted fields) |
| `metadata_audit_report.md` | Human-readable summary of field coverage and classification |

---

## Confidence scoring — how labels and review flags work

The classifier is **rule-based, not a trained ML model.** It scans DICOM text fields (`SeriesDescription`, `ProtocolName`, `Modality`, `BodyPartExamined`, `SequenceName`, `ImageType`, etc.), lowercases them into one searchable blob, and looks for keyword matches.

### Review threshold

| Setting | Value |
| --- | --- |
| Auto-accept threshold | **confidence ≥ 0.75** |
| Review queue | **confidence < 0.75** OR label is inherently uncertain |

If `needs_review = True`, the series goes to `output/review/needs_review.csv` and gets organized under a provisional label (currently `MR_GENERIC` for all UW series).

### How confidence is calculated (by modality)

Confidence is a **rule-strength score**, not a learned probability. More matching keywords → higher score, capped at 1.0.

**CT rules:**

| Match | Label | Confidence formula | Example |
| --- | --- | --- | --- |
| Keywords: `chest`, `lung`, `nlst`, `screening`, `thorax`, `low dose`, `ldct` | `CT_LUNG_SCREENING` | `0.55 + 0.15 × (number of distinct keyword hits)`, max 1.0 | Public CT: hits `chest` + `nlst` → **0.85** ✓ auto-accept |
| CT with no lung/screening keywords | `CT_GENERIC` | Fixed **0.50** | Always → review |

**MR rules (checked in order — first match wins):**

| Match | Label | Confidence formula | Example |
| --- | --- | --- | --- |
| DWI keywords (`dwi`, `diffusion`, `adc`, `ep2d`, `bval`, …) or `DiffusionBValue` tag present | `MR_DWI` | `0.60 + 0.12 × (number of distinct matches)`, max 1.0 | Public MR: hits `diffusion` + `ep2d` → **0.84** ✓ auto-accept |
| `flair` | `MR_FLAIR` | Fixed **0.85** | Auto-accept |
| T1 keywords (`t1`, `t1w`, `mprage`, `spgr`) | `MR_T1` | `0.65 + 0.10 × (number of distinct hits)`, max 1.0 | Depends on hit count |
| T2 keywords (`t2`, `t2w`) | `MR_T2` | `0.65 + 0.10 × (number of distinct hits)`, max 1.0 | Depends on hit count |
| MR with no matches above | `MR_GENERIC` | Fixed **0.45** | Always → review |

**Other:**

| Match | Label | Confidence |
| --- | --- | --- |
| Missing/unrecognized modality | `UNKNOWN` | Fixed **0.20** → review |

### Why all 5 UW series scored 0.45

The classifier concatenated each series' header text and searched for DWI/T1/T2/FLAIR tokens. For the UW phantom data:

- `3Plane Loc SSFSE` — no clinical sequence keywords → falls through to `MR_GENERIC` at **0.45**
- `Bias 48ch`, `Bias Body MPS` — same
- `SE Map AP`, `SE Map PA MPS` — same

None of the text contained `dwi`, `flair`, `t1`, `t2`, etc. The classifier **abstained** rather than guessing. That is intentional: a wrong label (e.g. calling a bias field map `MR_DWI`) would be worse than routing to human review.

### High vs. low confidence in this POC

| Series | Label | Confidence | needs_review | Why |
| --- | --- | ---: | --- | --- |
| Public CT (NLST) | `CT_LUNG_SCREENING` | 0.85 | no | `chest` + `nlst` matched → above 0.75 threshold |
| Public MR (PROSTATEx) | `MR_DWI` | 0.84 | no | `diffusion` + `ep2d` matched → above threshold |
| UW `3Plane Loc SSFSE` | `MR_GENERIC` | 0.45 | yes | No keyword matches → fallback label, below threshold |
| UW `Bias 48ch` | `MR_GENERIC` | 0.45 | yes | Same |
| UW `SE Map AP` | `MR_GENERIC` | 0.45 | yes | Same |

**What happens next for low-confidence series:** A team member reviews `needs_review.csv`, assigns the correct label (e.g. `MR_LOCALIZER`, `MR_BIAS_FIELD`, `MR_FIELD_MAP`), we add matching rules to the classifier, and re-run organization so symlinks land under the right folder name instead of `MR_GENERIC`.

---

## Step-by-step: what we did

### Step 1 — Inspect the raw export

Documented the input folder tree (see Input format above). Confirmed folder names are numeric indices and timestamps, not DICOM UIDs.

### Step 2 — Extract headers (no pixels)

`pydicom.dcmread(path, stop_before_pixels=True)` on all 382 files. Pulled 25 metadata fields per file. Zero read errors. Core identifiers and `SeriesDescription` were 100% populated; `SequenceName` and `DiffusionBValue` were empty on all UW files.

### Step 3 — Build file manifest

One row per file → `output/manifest/file_manifest.csv`. Original paths preserved.

### Step 4 — Group into series

Grouped by `SeriesInstanceUID` → `output/manifest/series_manifest.csv`. Five UW series, one patient, one study.

### Step 5 — Classify and score

Applied rule-based classifier → label + confidence + `needs_review` + `reason` on every series. All 5 UW series → `MR_GENERIC` at 0.45 → review queue.

### Step 6 — Audit

Field coverage report → `output/audit/`. Confirmed GE exports rely on `SeriesDescription` and `ProtocolName`, not `SequenceName`.

### Step 7 — Organize into clean folder tree

Ran symlink organization → `data/organized/RMRME051122/.../MR_GENERIC/{SeriesInstanceUID}/`. 382 symlinks created. Source files untouched.

---

## What we learned — and how it feeds the full pipeline

| What we learned | How we use it at scale |
| --- | --- |
| Input = messy PACS export folders; output = UID-keyed manifests + organized tree | Same transform on every batch of the 6,000-study corpus |
| Folder names are not identifiers | Always group/classify from headers, never from folder names |
| GE naming ≠ Siemens naming | Extend keyword rules per vendor after each new slice |
| Classifier abstains correctly on unknown series | Review queue is the HITL gate before trusting labels |
| Header-only is fast (~3s for 589 files) | Full corpus manifesting can stay on a laptop |
| `MR_GENERIC` is a placeholder, not a final label | Re-organize after human review assigns real types |

---

## How this maps to the full pipeline

```text
INPUT:  PACS export folders (.dcm files, arbitrary nesting)
          ↓
        Parse DICOM headers (no pixels)
          ↓
OUTPUT: file_manifest.csv          (one row per file)
        series_manifest.csv         (one row per series + label + confidence)
        needs_review.csv            (low-confidence series for human review)
        data/organized/...          (symlinks by patient/study/type/series)
          ↓
        [Human reviews flagged series → correct labels → re-run organize]
          ↓
        SQLite query database → downstream stroke research
```

**What comes next:**

1. Clinical stroke slice (CT + multi-sequence MR) to test NCCT/CTA/DWI/FLAIR rules
2. Add GE/site-specific keywords from observed `SeriesDescription` values
3. Team reviews `needs_review.csv` and assigns correct labels for phantom series
4. Re-run organize so symlinks move from `MR_GENERIC/` to proper type folders
5. Repeat per batch until full corpus is organized and queryable

---

## Files to share in Google Sheets

For conversations with the team, import these CSVs (File → Import in Google Sheets). **Do not share** `file_manifest.csv` or `organized_file_manifest.csv` — they are 589 rows each and too granular for a meeting.

### Sheet 1 — Series results (main talking-point table)

**File:** `output/manifest/series_manifest.csv`

- 7 rows (5 UW + 2 public) — easy to scan
- Shows input metadata (`SeriesDescription`, `ProtocolName`) alongside output (`inferred_series_type`, `confidence`, `needs_review`, `reason`)
- **Tip:** Filter to `source_folder = uw/neil-mr-test` if you only want to discuss the UW slice

**Columns to highlight when presenting:**

| Column | Why show it |
| --- | --- |
| `SeriesDescription` | What the scanner called this series (input) |
| `ProtocolName` | Scanner protocol name (input) |
| `n_files` | How many slices in the series |
| `inferred_series_type` | What the pipeline labeled it (output) |
| `confidence` | How sure the rules were (0.45 = not sure) |
| `needs_review` | Whether a human needs to confirm |
| `reason` | Plain-text explanation of the label decision |

### Sheet 2 — Review queue (for the "what needs human eyes" discussion)

**File:** `output/review/needs_review.csv`

- 5 rows — exactly the UW series that need team input
- Same columns as series manifest; use this when asking "what should these actually be called?"

### Sheet 3 — Audit detail (optional, if they want acquisition parameters)

**File:** `output/audit/series_level_summary.csv`

- Same 7 series but with extra fields: `RepetitionTime`, `EchoTime`, `MRAcquisitionType`, `MagneticFieldStrength`, `first_file_path`
- Useful if someone asks "can we distinguish these by TR/TE or acquisition type?"

### Share separately (not as a sheet)

| File | Format | Purpose |
| --- | --- | --- |
| `papers/reports/poc_neil_data_slice.md` | Google Doc (copy/paste or upload) | Narrative walkthrough of the POC |
| `output/audit/metadata_audit_report.md` | Google Doc | Field coverage summary |

### Do not put in Google Sheets

| File | Why skip |
| --- | --- |
| `output/manifest/file_manifest.csv` | 589 rows, one per slice — too large for a meeting table |
| `output/manifest/organized_file_manifest.csv` | 589 rows with full file paths — use series manifest instead |
| `output/audit/file_level_metadata.csv` | Same — file-level detail, not series-level |
| Raw DICOM files | Confidential; not for Google Drive |

---

## Summary

**Input:** 382 DICOM files in a PACS export layout (`MR/timestamp/1..5/I.*.dcm`) with no series-type labels.

**Output:** Structured CSV manifests (file + series level), a 5-row review queue for low-confidence series, and an organized symlink tree under `data/organized/RMRME051122/`. Every UW series scored **0.45 confidence** and landed in `needs_review.csv` because the classifier found no DWI/T1/T2/FLAIR keywords — correct abstention on phantom calibration data, not a pipeline failure.

The pipeline transformed messy export folders into a queryable, labeled, organized view. The next step is human review of the 5 flagged series, then extending classifier rules before scaling to clinical stroke data.
