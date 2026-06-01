# Imaging Data Organization Flowcharts

## 1. Purpose

This repository demonstrates the core architecture for turning messy imaging folders into labeled, organized, queryable research manifests. It uses public DICOM samples so the workflow can be reproduced without confidential clinical data.

The current sample includes:

* `ct-lung-screening-nlst-series/` with 150 CT files, inferred as `CT_LUNG_SCREENING`
* `mr-prostate-prostatex-series/` with 57 MR files, inferred as `MR_DWI`
* 207 total DICOM files
* 2 patients
* 2 studies
* 2 series

These samples are **not** stroke studies, but they preserve the relevant engineering structure:

* real DICOM headers
* CT/MR modality contrast
* PatientID / StudyInstanceUID / SeriesInstanceUID hierarchy
* metadata-driven series classification

This document maps the proof-of-concept implementation onto the UW stroke imaging project requirements. The current repo is a small, metadata-first prototype on public data—not the final pipeline for 6,000+ clinical stroke studies.

---

## 2. High-Level Pipeline

```mermaid
flowchart TD
    A[Raw public DICOM folders] --> B[Header-only DICOM parsing with pydicom]
    B --> C[File-level metadata manifest]
    C --> D[Group by PatientID / StudyInstanceUID / SeriesInstanceUID]
    D --> E[Series-level manifest]
    E --> F[Metadata-based series classification]
    F --> G[Labeled series/file manifests]
    G --> H[Organized subject/study/type symlink layout]
    G --> I[Review queue for low-confidence/unknown series]
    G --> J[SQLite query database]
    I --> K[Streamlit review dashboard]
```

| Stage            | Current prototype                    | Full UW dataset extension                                    |
| ---------------- | ------------------------------------ | ------------------------------------------------------------ |
| Input            | Public CT/MR DICOM samples           | 6,000+ CT/MR stroke studies                                  |
| Metadata parsing | DICOM headers with pydicom           | DICOM + NIfTI + JSON sidecars                                |
| Classification   | Transparent token/rule matching      | Rules + bag-of-words + embeddings + ontology-constrained LLM |
| Organization     | Symlink layout by patient/study/type | Same structure at clinical scale                             |
| Query layer      | CSV + SQLite                         | CSV/SQLite or database-backed research index                 |
| Review           | needs_review.csv + Streamlit         | Human-in-the-loop validation and correction                  |

---

## 3. Requirement 1: Parse Imaging Metadata

### Current implementation

* Uses `pydicom.dcmread(..., stop_before_pixels=True, force=True)` (`src/metadata/dicom_reader.py`)
* Reads DICOM headers only—not image pixels
* Extracts metadata into a file-level manifest (`output/manifest/file_manifest.csv`)
* Keeps original file paths for auditability
* Does not modify source files

Key extracted fields:

* `PatientID`
* `StudyInstanceUID`
* `SeriesInstanceUID`
* `Modality`
* `BodyPartExamined`
* `StudyDescription`
* `SeriesDescription`
* `ProtocolName`
* `SequenceName`
* `ImageType`
* `Manufacturer`
* `ManufacturerModelName`
* `SliceThickness`
* `Rows`
* `Columns`

Additional fields are captured when present (e.g. `DiffusionBValue`, `RepetitionTime`, `EchoTime`) for MR-specific context.

```mermaid
flowchart TD
    A[DICOM file] --> B[pydicom header read]
    B --> C[Extract identifiers]
    B --> D[Extract exam context]
    B --> E[Extract acquisition fields]
    C --> F[file_manifest.csv]
    D --> F
    E --> F
```

### Future UW extension

* Add NIfTI header reader using `nibabel`
* Add JSON sidecar parser
* Normalize metadata into the same manifest schema
* Track missing fields and parse failures
* Add PHI/de-identification QA checks before clinical use

---

## 4. Requirement 2: Identify and Classify Series Types

This section is the most detailed because heterogeneous series naming is the central challenge for the UW dataset.

### What “series classification” means

* Each exam/study can contain multiple imaging series.
* A **series** is one acquisition or derived output within the study (identified by `SeriesInstanceUID`).
* The goal is to map messy scanner/protocol metadata to a canonical label such as `MR_DWI`, `MR_FLAIR`, `CTA`, or `CT_PERFUSION`.

### Current prototype

* Classification happens at the **series level**, not per individual slice.
* Files are first grouped by `PatientID`, `StudyInstanceUID`, and `SeriesInstanceUID`.
* The classifier examines aggregated metadata fields for each series.
* It combines fields such as:

  * `Modality`
  * `BodyPartExamined`
  * `StudyDescription`
  * `SeriesDescription`
  * `ProtocolName`
  * `SequenceName`
  * `ImageType`
* Current rules are defined in `src/classify/series_type.py`.
* The classifier is **transparent and rule-based**—not a trained ML model and **not** an LLM.
* It outputs:

  * canonical label (`inferred_series_type`)
  * confidence score (rule strength, not a learned probability)
  * reason string (auditable token hits)
  * `needs_review` flag (when confidence is below threshold)

#### Current classification examples

| Series    | Metadata cues                                                                          | Inferred label      | Confidence | Reason                                                       |
| --------- | -------------------------------------------------------------------------------------- | ------------------- | ---------: | ------------------------------------------------------------ |
| CT sample | `Modality=CT`, `BodyPartExamined=CHEST`, `StudyDescription=NLST-LSS`                   | `CT_LUNG_SCREENING` |       0.85 | matched CT lung-screening cues such as `chest` and `nlst`    |
| MR sample | `Modality=MR`, `SeriesDescription=ep2d_diff_tra_DYNDIST`, `ProtocolName=ep2d_diff_tra` | `MR_DWI`            |       0.84 | matched diffusion cues such as `diffusion`/`diff` and `ep2d` |

**Important:** The MR example is the best prototype illustration of heterogeneous naming. The series was **not** simply named `DWI`. The useful signal was embedded in scanner-style protocol text: `ep2d_diff_tra_DYNDIST` and `ep2d_diff_tra`. The current prototype recognized those metadata cues and mapped the series to the canonical label `MR_DWI`.

#### Current classifier flowchart

```mermaid
flowchart TD
    A[Grouped DICOM series] --> B[Collect series metadata fields]
    B --> C[Normalize text fields]
    C --> D[Check modality: CT vs MR]
    D --> E[Apply token/rule matches]
    E --> F[Assign canonical series label]
    F --> G[Attach confidence score]
    G --> H[Attach human-readable reason]
    H --> I{Confidence below review threshold?}
    I -->|Yes| J[Route to needs_review.csv]
    I -->|No| K[Write labeled series_manifest.csv]
```

### Future full-UW classification flowchart

```mermaid
flowchart TD
    A[Series metadata from CT/MR stroke studies] --> B[Normalize metadata text]
    B --> C[Deterministic rules for obvious cases]
    B --> D[Bag-of-words/token matching]
    B --> E[Embedding similarity against ontology labels]
    C --> F[Candidate labels + scores]
    D --> F
    E --> F
    F --> G[Ontology-constrained LLM suggestion for ambiguous cases]
    G --> H[Final label + confidence + evidence]
    H --> I{Uncertain or conflicting?}
    I -->|Yes| J[Human review queue]
    I -->|No| K[Labeled series manifest]
    J --> L[Corrected labels improve rules/ontology/examples]
```

**Note:** The full UW pipeline described above is the **planned extension**. The current repo does **not** implement embeddings, LLMs, or bag-of-words scoring—only deterministic token rules.

### Future hybrid approach (UW dataset)

* **Deterministic rules**

  * good for obvious high-precision cases
  * example: `SeriesDescription` contains `adc` → likely `MR_ADC`
* **Bag-of-words/token matching**

  * handles known abbreviation variants
  * examples:

    * DWI: `dwi`, `diff`, `diffusion`, `ep2d`, `b1000`, `trace`
    * FLAIR: `flair`, `t2_flair`, `dark fluid`
    * CTA: `cta`, `angio`, `arterial`, `head neck`
    * CT perfusion: `ctp`, `perfusion`, `cbf`, `cbv`, `mtt`, `tmax`
* **Embeddings**

  * useful when local naming conventions do not share exact tokens
  * compare series metadata text against canonical ontology descriptions
* **Ontology-constrained LLM**

  * only chooses from allowed labels
  * does not invent clinical labels
  * produces evidence from metadata fields
  * routes uncertain outputs to human review
* **Human review**

  * required for low-confidence, conflicting, unknown, or rare series
  * corrections can improve future rules and ontology examples

#### Possible real stroke ontology labels

* `NCCT`
* `CTA`
* `CT_PERFUSION`
* `MR_DWI`
* `MR_ADC`
* `MR_FLAIR`
* `MR_T1`
* `MR_T2`
* `MR_SWI_GRE`
* `MR_PERFUSION`
* `LOCALIZER`
* `DERIVED`
* `OTHER`
* `UNKNOWN`

The prototype already defines rules for some of these (e.g. `MR_FLAIR`, `MR_T1`, `MR_T2`) in code, but only `CT_LUNG_SCREENING` and `MR_DWI` are exercised by the included sample data.

---

## 5. Requirement 3: Organize Data by Subject ID and Series Type

### Current implementation

* After classification, the repo creates an organized symlink layout (`scripts/organize_dataset.py --mode symlink`).
* Symlinks point to the original DICOM files instead of copying them.
* This avoids duplicating large imaging files and preserves the raw source data.
* The organized layout is:

```text
data/organized/{PatientID}/{StudyInstanceUID}/{inferred_series_type}/{SeriesInstanceUID}/
```

Path components:

| Component               | Role                                      |
| ----------------------- | ----------------------------------------- |
| `PatientID`             | subject-level grouping                    |
| `StudyInstanceUID`      | exam/session-level grouping               |
| `inferred_series_type`  | canonical label from the classifier       |
| `SeriesInstanceUID`     | acquisition-level grouping                |

```mermaid
flowchart TD
    A[file_manifest.csv] --> B[Read PatientID]
    A --> C[Read StudyInstanceUID]
    A --> D[Read SeriesInstanceUID]
    A --> E[Read inferred_series_type]
    B --> F[Build organized path]
    C --> F
    D --> F
    E --> F
    F --> G[Create symlink to original file]
    G --> H[organized_file_manifest.csv]
```

#### Example conceptual path

```text
data/organized/
  ProstateX-0204/
    <StudyInstanceUID>/
      MR_DWI/
        <SeriesInstanceUID>/
          <linked DICOM files>
```

### Future UW extension

* Same structure scales to thousands of studies.
* Could add site/scanner/date layers if needed.
* Could separate raw acquisitions, derived maps, localizers, and review cases.
* Could preserve original paths while giving researchers a clean subject/study/type view.

---

## 6. Requirement 4: Create a Structured, Queryable Dataset

### Current implementation

The repo outputs CSV manifests and a SQLite database. These outputs make the dataset queryable without manually browsing folders.

| Output             | Path                                          | Purpose                                               |
| ------------------ | --------------------------------------------- | ----------------------------------------------------- |
| File manifest      | `output/manifest/file_manifest.csv`           | one row per DICOM file                                |
| Series manifest    | `output/manifest/series_manifest.csv`         | one row per DICOM series with label/confidence/reason |
| Organized manifest | `output/manifest/organized_file_manifest.csv` | original path mapped to organized path                |
| Review queue       | `output/review/needs_review.csv`              | low-confidence or unknown cases                       |
| SQLite database    | `output/database/imaging_manifest.sqlite`     | queryable `files` and `series` tables                 |
| Organized layout   | `data/organized/...`                          | browsable subject/study/type file layout              |

```mermaid
flowchart TD
    A[Labeled file and series manifests] --> B[file_manifest.csv]
    A --> C[series_manifest.csv]
    A --> D[organized_file_manifest.csv]
    A --> E[needs_review.csv]
    A --> F[SQLite database]
    F --> G[Query by patient]
    F --> H[Query by modality]
    F --> I[Query by series type]
    F --> J[Query files per study/series]
```

#### Example query questions

* How many DWI series are present?
* Which patients have a given series type?
* How many files are in each study?
* Which series need manual review?
* Where are the organized files for this subject?

### Future UW extension

* SQLite is sufficient for prototype/demo scale.
* For larger clinical workflows, the same schema could back a larger database or search index.
* The important part is the manifest design: every file and series has traceable metadata, inferred labels, review status, and original/organized paths.

---

## 7. Mapping to UW Project Requirements

| UW project requirement                 | Current prototype implementation                                                               | Real dataset extension                                                                       |
| -------------------------------------- | ---------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------- |
| Parse imaging metadata                 | DICOM header parsing with `pydicom`; no pixels loaded                                          | Add NIfTI via `nibabel`, JSON sidecars, parse-failure logs, PHI/de-ID QA                     |
| Identify/classify series types         | Rule/token metadata classifier for `CT_LUNG_SCREENING` and `MR_DWI`                            | Expanded stroke ontology + rules + bag-of-words + embeddings + LLM-assisted suggestions  |
| Organize by subject ID and series type | Symlink layout by `PatientID`, `StudyInstanceUID`, `inferred_series_type`, `SeriesInstanceUID` | Same layout at scale, with additional clinical/study-specific organization if needed       |
| Create structured/queryable dataset    | CSV manifests + SQLite `files` and `series` tables                                             | Larger database/search layer, review dashboard, corrected labels as training/evaluation data |

---

## 8. What This Proof of Concept Demonstrates

* Able to parse real DICOM headers without loading pixels.
* Able to preserve the DICOM patient/study/series hierarchy.
* Able to classify series from metadata cues (not from image content).
* Able to output canonical labels with confidence and reason strings.
* Able to organize files via symlinks without modifying raw data.
* Able to create queryable manifests and a SQLite database.
* Able to route uncertain cases to a review queue and Streamlit dashboard.
* Provides a clean baseline that can be extended with ML/LLM components for heterogeneous clinical naming.

---

## 9. Current Limitations

* Only two public DICOM series (207 files total).
* Not stroke-specific; samples are lung CT screening and prostate MR.
* No NIfTI or JSON sidecar support yet.
* No embeddings or LLM classification yet.
* Rule-based confidence scores are not learned probabilities.
* No PHI/de-identification QA layer yet.
* Not stress-tested on 6,000+ studies.
* Current sample has one series per study, so multi-series exam complexity is represented **architecturally** but not fully demonstrated in the data.

---

## 10. Final Summary

The current repo demonstrates the baseline metadata-engineering workflow: DICOM header parsing, patient/study/series grouping, metadata-based series classification, organized output, review routing, and queryable manifests. The full UW stroke imaging project would use the same pipeline structure but expand the classification module with a richer stroke ontology, token matching, embeddings, ontology-constrained LLM assistance, and human review to handle heterogeneous naming conventions across thousands of CT/MR studies.
