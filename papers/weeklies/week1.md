# Week 1 — First UW Data Slice & Header Extraction POC (Jun 29 – Jul 3)

**Status:** Complete  
**Parent context:** [Veena Nair job description](../source_material/Veena%20Nair%20-%20Radiology%20-%20CS%20Marketplace%20Job%20Description.docx.pdf) · [Integrated proposal](../reports/proposal.md) · [POC report](../reports/poc_neil_data_slice.md)

Week 1 took the first real UW MR export, ran it through the metadata-first pipeline (header extraction → series grouping → classification → organization), and documented what the input looked like, what the output looks like, and where the classifier needs human review.

**Materials for meetings** (also in `~/Downloads/medical_imaging_organizer_week1/`):

| File | Use |
| --- | --- |
| `poc_neil_data_slice.pdf` | Narrative walkthrough (share as PDF) |
| `series_manifest.csv` | Main results table (import to Google Sheets) |
| `needs_review.csv` | Series flagged for human review |
| `series_level_summary.csv` | Optional — extra scanner parameters |

---

## What we accomplished

| Deliverable | Status | Where it lives |
| --- | --- | --- |
| Ingest first UW MR export (382 files, 5 series) | Done | `data/raw/uw/neil-mr-test/` |
| DICOM header extraction (no pixels) | Done | `src/metadata/dicom_reader.py` |
| File + series manifests | Done | `output/manifest/` |
| Rule-based series classification + confidence scores | Done | `src/classify/series_type.py` |
| Review queue for low-confidence series | Done | `output/review/needs_review.csv` |
| Organized symlink layout | Done | `data/organized/RMRME051122/` |
| POC write-up | Done | `papers/reports/poc_neil_data_slice.md` |

---

## How to walk someone through Week 1

Use this order in a meeting or async review. Each step says **what to open**, **what part to focus on**, and **what point to make**.

### Part 1 — Frame the goal (2 min)

**Open:** `poc_neil_data_slice.pdf` → **Summary** (last page) and **North star** (top of page 1)

**Say:** We are not building diagnostic AI. Week 1 proves we can take a messy PACS export, read DICOM headers only, group files into series, assign provisional labels with confidence scores, and organize them into a clean folder tree — the first step toward the job-description goal of a queryable stroke imaging dataset.

**Optional context:** `papers/reports/proposal.md` → section **"What we have so far"** if they want the bigger phased plan.

---

### Part 2 — Show what we received (input) (3 min)

**Open:** `poc_neil_data_slice.pdf` → section **"Input format — what we received"**

**Point at:**
- The folder tree diagram (`MR/20260701_111054/1..5/I.*.dcm`)
- The input inventory table (382 files, 5 series, GE SIGNA Premier, phantom study)

**Say:** The export uses timestamp + numeric folder names — not DICOM UIDs. We cannot trust folder names for grouping; everything keys off header fields (`PatientID`, `StudyInstanceUID`, `SeriesInstanceUID`).

**If they want to see raw files:** `data/raw/uw/neil-mr-test/MR/20260701_111054/` (local only — do not upload to cloud).

---

### Part 3 — Show what the pipeline produced (output) (5 min)

**Open:** `poc_neil_data_slice.pdf` → section **"Output format — what the pipeline produced"**

Walk the four output types in order:

| Output type | POC section | On-disk path |
| --- | --- | --- |
| File manifest | § "1. File manifest" | `output/manifest/file_manifest.csv` |
| Series manifest | § "2. Series manifest" | `output/manifest/series_manifest.csv` |
| Review queue | § "3. Review queue" | `output/review/needs_review.csv` |
| Organized symlinks | § "4. Organized symlink tree" | `data/organized/RMRME051122/` |

**Say:** Source DICOM files were never moved. The organized tree is symlinks grouped as `{PatientID}/{StudyInstanceUID}/{series_type}/{SeriesInstanceUID}/`.

**Open in Google Sheets:** `series_manifest.csv` (from `~/Downloads/medical_imaging_organizer_week1/`)

**Columns to walk through (left to right):**

1. `SeriesDescription` — what the scanner called each series (**input vocabulary**)
2. `ProtocolName` — scanner protocol name
3. `n_files` — slice count per series
4. `inferred_series_type` — what our rules guessed (**output label**)
5. `confidence` — how strong the match was
6. `needs_review` — whether a human must confirm
7. `reason` — plain-text explanation of the decision

**Filter tip:** Sort or filter `source_folder` to `uw/neil-mr-test` to show only the 5 UW series (hide the 2 public demo rows).

---

### Part 4 — Explain confidence scoring (5 min)

**Open:** `poc_neil_data_slice.pdf` → section **"Confidence scoring — how labels and review flags work"**

**Cover in this order:**

1. **Review threshold** — auto-accept at **≥ 0.75**; below that → `needs_review.csv`
2. **Not a neural network** — rule-strength score from keyword matches in header text fields
3. **MR rule table** — DWI / FLAIR / T1 / T2 checked in order; no match → `MR_GENERIC` at **0.45**
4. **"Why all 5 UW series scored 0.45"** — phantom names (`3Plane Loc SSFSE`, `Bias 48ch`, `SE Map AP`) do not contain `dwi`, `flair`, `t1`, etc.

**Open:** `needs_review.csv` in Google Sheets (5 rows — same UW series)

**Say:** This is intentional abstention, not a failure. Wrong labels would be worse than asking the team what these series actually are (localizer? bias field? field map?).

**Contrast with public samples** (still in `series_manifest.csv`):

| Series | Label | Confidence | needs_review |
| --- | --- | ---: | --- |
| Public CT (NLST) | `CT_LUNG_SCREENING` | 0.85 | no |
| Public MR (PROSTATEx) | `MR_DWI` | 0.84 | no |
| All 5 UW series | `MR_GENERIC` | 0.45 | yes |

---

### Part 5 — Field coverage & vendor differences (3 min, optional)

**Open:** `poc_neil_data_slice.pdf` → subsection **"Notable coverage gaps on the UW slice"** under Step 6

**Or open:** `series_level_summary.csv` → columns `RepetitionTime`, `EchoTime`, `MRAcquisitionType`, `MagneticFieldStrength`

**Say:** GE exports populate `SeriesDescription` and `ProtocolName` but leave `SequenceName` empty. Our classifier cannot depend on Siemens-style fields that may not exist at UW. Rules must be built from what we actually see per vendor.

---

### Part 6 — Organized output on disk (2 min)

**Open:** `poc_neil_data_slice.pdf` → **"4. Organized symlink tree"** code block

**Or locally:** `data/organized/RMRME051122/`

**Say:** All five UW series currently sit under `MR_GENERIC/` because labels are provisional. After human review, we re-run organization and symlinks move to folders like `MR_LOCALIZER/` or `MR_FIELD_MAP/`.

---

### Part 7 — What this means for the full project (3 min)

**Open:** `poc_neil_data_slice.pdf` → section **"How this maps to the full pipeline"**

**Hit these bullets:**
- Same steps repeat on every batch of the 6,000-study corpus
- Header-only stays laptop-fast; pixels/preprocessing come later
- Review queue is the human-in-the-loop gate before trusting labels
- Next: clinical stroke slice (CT + multi-sequence MR) to test NCCT/CTA/DWI/FLAIR rules

**Optional:** `papers/reports/proposal.md` → **"Proposed phases"** table for the summer roadmap.

---

## Quick reference — which file when

| If the conversation is about… | Open this | Focus on |
| --- | --- | --- |
| Overall goal & outcome | `poc_neil_data_slice.pdf` | Summary + Input vs. output table |
| Messy folders we received | `poc_neil_data_slice.pdf` | Input format section |
| Pipeline artifacts | `poc_neil_data_slice.pdf` | Output format section |
| Results per series | `series_manifest.csv` | All columns; filter `uw/neil-mr-test` |
| What needs human input | `needs_review.csv` | `SeriesDescription`, `reason`, `confidence` |
| Scanner parameters | `series_level_summary.csv` | `RepetitionTime`, `EchoTime`, `MRAcquisitionType` |
| Confidence / scoring rules | `poc_neil_data_slice.pdf` | Confidence scoring section |
| Clean folder layout | `data/organized/RMRME051122/` | `MR_GENERIC/` subfolders |
| Bigger project plan | `proposal.md` | Phases 0–4 |

---

## Commands to reproduce Week 1

From the project root:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

.venv/bin/python scripts/build_manifest.py
.venv/bin/python scripts/audit_dicom_metadata.py
.venv/bin/python scripts/organize_dataset.py --mode symlink
.venv/bin/pytest -q
```

---

## What Week 2 will add

- Receive a **clinical stroke slice** (CT + multi-sequence MR) if available
- Extend classifier rules from observed GE/Site `SeriesDescription` patterns
- Team review of `needs_review.csv` — assign correct labels for phantom series
- Re-run organize after labels are confirmed
- Optional: load SQLite + demo queries (`scripts/create_query_db.py`)

Week 1 proved the pipeline works on real UW data. Week 2 focuses on label accuracy and clinical vocabulary — not rebuilding the ingest path.
