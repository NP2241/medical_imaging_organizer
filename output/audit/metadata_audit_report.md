# DICOM Metadata Audit Report
## Audited locations
- `public/ct-lung-screening-nlst-series` (`/Users/neilpendyala/Downloads/medical_imaging_organizer/data/raw/public/ct-lung-screening-nlst-series`) — **150** DICOM files
- `public/mr-prostate-prostatex-series` (`/Users/neilpendyala/Downloads/medical_imaging_organizer/data/raw/public/mr-prostate-prostatex-series`) — **57** DICOM files
- `uw/neil-mr-test` (`/Users/neilpendyala/Downloads/medical_imaging_organizer/data/raw/uw/neil-mr-test`) — **382** DICOM files

## Inventory summary
- **Total DICOM files:** 589
- **Unique patients (PatientID):** 3
- **Unique studies (StudyInstanceUID):** 3
- **Unique series (SeriesInstanceUID):** 7
- **Modalities present:** CT, MR

## Metadata field coverage (file level)
| Field | Populated % | Non-null count |
| --- | ---: | ---: |
| PatientID | 100.0% | 589 |
| StudyInstanceUID | 100.0% | 589 |
| SeriesInstanceUID | 100.0% | 589 |
| SOPInstanceUID | 100.0% | 589 |
| AccessionNumber | 100.0% | 589 |
| StudyID | 64.9% | 382 |
| SeriesNumber | 100.0% | 589 |
| AcquisitionNumber | 100.0% | 589 |
| InstanceNumber | 100.0% | 589 |
| Modality | 100.0% | 589 |
| BodyPartExamined | 100.0% | 589 |
| StudyDescription | 100.0% | 589 |
| SeriesDescription | 100.0% | 589 |
| ProtocolName | 74.5% | 439 |
| StudyDate | 100.0% | 589 |
| PatientSex | 9.7% | 57 |
| PatientAge | 74.5% | 439 |
| PatientWeight | 74.5% | 439 |
| PatientSize | 9.7% | 57 |
| SequenceName | 9.7% | 57 |
| ScanningSequence | 74.5% | 439 |
| SequenceVariant | 74.5% | 439 |
| ScanOptions | 74.5% | 439 |
| MRAcquisitionType | 74.5% | 439 |
| ImageType | 100.0% | 589 |
| AngioFlag | 74.5% | 439 |
| PatientPosition | 74.5% | 439 |
| Manufacturer | 100.0% | 589 |
| ManufacturerModelName | 100.0% | 589 |
| DeviceSerialNumber | 64.9% | 382 |
| SoftwareVersions | 100.0% | 589 |
| StationName | 90.3% | 532 |
| MagneticFieldStrength | 74.5% | 439 |
| SliceThickness | 100.0% | 589 |
| SpacingBetweenSlices | 74.5% | 439 |
| RepetitionTime | 74.5% | 439 |
| EchoTime | 74.5% | 439 |
| EchoTrainLength | 74.5% | 439 |
| FlipAngle | 74.5% | 439 |
| NumberOfAverages | 74.5% | 439 |
| ImagingFrequency | 74.5% | 439 |
| ImagedNucleus | 74.5% | 439 |
| PercentSampling | 74.5% | 439 |
| PercentPhaseFieldOfView | 74.5% | 439 |
| PixelBandwidth | 74.5% | 439 |
| InPlanePhaseEncodingDirection | 74.5% | 439 |
| AcquisitionMatrix | 74.5% | 439 |
| ReceiveCoilName | 64.9% | 382 |
| TransmitCoilName | 9.7% | 57 |
| SAR | 74.5% | 439 |
| DiffusionBValue | 0.0% | 0 |
| ContrastBolusAgent | 0.0% | 0 |
| NumberOfFrames | 0.0% | 0 |
| KVP | 25.5% | 150 |
| ExposureTime | 25.5% | 150 |
| XRayTubeCurrent | 25.5% | 150 |
| Exposure | 25.5% | 150 |
| ConvolutionKernel | 25.5% | 150 |
| ReconstructionDiameter | 90.3% | 532 |
| GantryDetectorTilt | 25.5% | 150 |
| Rows | 100.0% | 589 |
| Columns | 100.0% | 589 |
| PixelSpacing | 100.0% | 589 |
| SliceLocation | 100.0% | 589 |

**Well-populated fields (≥80%):** PatientID, StudyInstanceUID, SeriesInstanceUID, SOPInstanceUID, AccessionNumber, SeriesNumber, AcquisitionNumber, InstanceNumber, Modality, BodyPartExamined, StudyDescription, SeriesDescription, StudyDate, ImageType, Manufacturer, ManufacturerModelName, SoftwareVersions, StationName, SliceThickness, ReconstructionDiameter, Rows, Columns, PixelSpacing, SliceLocation

**Sparse or missing fields (<50%):** PatientSex, PatientSize, SequenceName, TransmitCoilName, DiffusionBValue, ContrastBolusAgent, NumberOfFrames, KVP, ExposureTime, XRayTubeCurrent, Exposure, ConvolutionKernel, GantryDetectorTilt

## Series classification results
- `public/ct-lung-screening-nlst-series` / `1.2.840.113654.2.55.57669092321627294898588883865157458147`: **CT_LUNG_SCREENING** (confidence 0.85, needs_review=False) — CT with lung-screening cues: chest, nlst
- `public/mr-prostate-prostatex-series` / `1.3.6.1.4.1.14519.5.2.1.7311.5101.184815022142880568898393767017`: **MR_DWI** (confidence 0.84, needs_review=False) — MR diffusion/DWI cues: diffusion, ep2d
- `uw/neil-mr-test` / `1.2.840.113619.2.495.11554579.117579.28106.1652273566.392`: **MR_GENERIC** (confidence 0.45, needs_review=True) — MR series without confident DWI/T1/T2/FLAIR keyword matches
- `uw/neil-mr-test` / `1.2.840.113619.2.495.11554579.117579.28106.1652273566.393`: **MR_GENERIC** (confidence 0.45, needs_review=True) — MR series without confident DWI/T1/T2/FLAIR keyword matches
- `uw/neil-mr-test` / `1.2.840.113619.2.495.11554579.117579.28106.1652273566.395`: **MR_GENERIC** (confidence 0.45, needs_review=True) — MR series without confident DWI/T1/T2/FLAIR keyword matches
- `uw/neil-mr-test` / `1.2.840.113619.2.495.11554579.117579.28106.1652273566.396`: **MR_GENERIC** (confidence 0.45, needs_review=True) — MR series without confident DWI/T1/T2/FLAIR keyword matches
- `uw/neil-mr-test` / `1.2.840.113619.2.495.11554579.117579.28106.1652273566.397`: **MR_GENERIC** (confidence 0.45, needs_review=True) — MR series without confident DWI/T1/T2/FLAIR keyword matches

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

## UW research slice (if present)
- **Files:** 382
- **Series:** 5
- `3Plane Loc SSFSE` → **MR_GENERIC** (confidence 0.45, needs_review=True)
- `Bias 48ch` → **MR_GENERIC** (confidence 0.45, needs_review=True)
- `Bias Body MPS` → **MR_GENERIC** (confidence 0.45, needs_review=True)
- `SE Map AP` → **MR_GENERIC** (confidence 0.45, needs_review=True)
- `SE Map PA MPS` → **MR_GENERIC** (confidence 0.45, needs_review=True)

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
1. **Ingest layer** — Watch `data/raw/` for DICOM (and stub NIfTI/JSON readers); normalize paths; write `output/manifest/file_manifest.csv` from this audit pattern.
2. **Canonical IDs** — Enforce directory layout `data/organized/{PatientID}/{StudyInstanceUID}/{inferred_series_type}/` using soft links or copies; keep original paths in the manifest.
3. **Classifier v1** — Promote the rules in this audit to a versioned module (`src/classify/series_type.py`) with unit tests on token matching; route low-confidence rows to `needs_review.csv` for radiologist/technologist relabeling.
4. **Queryable dataset** — Publish series + file manifests to SQLite; demo queries: list all DWI series, all CT lung screening, studies per PatientID.
5. **Stretch (after PoC)** — Add 1–2 additional public multi-sequence MR studies; implement NIfTI header/sidecar parser; compare rule-based vs embedding-assisted labels.

This PoC directly supports the UW Radiology goal: **parse metadata → classify series → organize by subject/series type → expose a queryable research manifest**, using the two series already in-repo as a credible interview demo.
