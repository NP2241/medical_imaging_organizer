# July 10 — Series Manifest Feedback

**Scope:** Notes from reviewing `series_manifest.csv`. Field names below match current headers; column letters will shift as the manifest schema evolves — always refer to headers, not positions.

---

## `StudyDescription` and `SeriesDescription`

These text fields are primary signals for understanding what was acquired — beyond the hard `Modality` tag.

- **Modality hints in free text.** Descriptions sometimes say the exam was done on CT (or otherwise name the modality) even when we already have a modality column. Worth catching when present.
- **Stroke / protocol context.** Study or series text may note a stroke protocol. Other times the protocol name does **not** contain “stroke,” but still carries useful clinical or acquisition context — keep that information.
- **Always capture description.** Pull description fields every time; do not drop them from the manifest or treat them as optional noise.

### `SeriesDescription` specifically

This is the type of sequence that was run — what we actually look at clinically (e.g. localizer, DWI, FLAIR, bias map).

**Downstream goal:** use `SeriesDescription` (normalized) as part of organized **file / folder naming**, not only as a classifier input.

---

## `SliceThickness`

Reported in **mm**. Thickness is clinically and technically meaningful — e.g. **8 mm vs 2 mm** is a large difference.

| Implication | Why it matters |
| --- | --- |
| Signal / noise | Thicker slices often have different SNR characteristics; thinner slices generally better detail but different noise tradeoffs |
| File count | Higher thickness → fewer slices (files) per series; lower thickness → more files |
| Preprocessing | Keep thickness in mind when designing any pixel pipeline |
| Isotropic resampling | Especially important later when making isotropic volumes — thick-slice series behave differently under resampling |

---

## `Rows` (image matrix size)

Matrix dimensions matter for later deep learning. Naively **downsizing** these sizes for model input often does **not** work well — preserve awareness of native `Rows` / `Columns` when planning any DL preprocessing or training crop/resize strategy.

---

## Takeaways for the organizer

1. Treat `StudyDescription` and `SeriesDescription` as first-class, always-on extract fields.
2. Use description (and related protocol text) for stroke/protocol and modality cues — not only keyword matches on sequence type.
3. Plan organized naming around `SeriesDescription`.
4. Carry `SliceThickness` and matrix size (`Rows` / `Columns`) forward so preprocessing and DL stages can respect acquisition geometry.

---

## Follow-up (Jul 16): audit found more gaps — pulled from source but never reached the sheets

While tracing "what column did we miss when we presented," we found the underlying bug: `src/metadata/dicom_reader.py` (`METADATA_FIELDS`) already parsed a bunch of header fields, but `src/manifest/schema.py` (`FILE_MANIFEST_COLUMNS` / `SERIES_MANIFEST_COLUMNS`) only forwarded a hand-picked subset into `series_manifest.csv` / `needs_review.csv`, and the audit script's `series_level_summary.csv` had its own separate hand-picked subset. Anything extracted but left off both lists silently never made it into a sheet.

**Root-cause fix:** `schema.py` now derives its column lists directly from `METADATA_FIELDS`, and the audit script's series summary loops over `METADATA_FIELDS` instead of a hardcoded field list. Any field added to the extractor from now on automatically appears in every manifest/audit CSV — no more manual re-sync, no more silent drops.

**Where to see it:** `output/manifest/series_manifest.csv`, `output/review/needs_review.csv`, and `output/audit/series_level_summary.csv` were all regenerated via `scripts/build_manifest.py` and `scripts/audit_dicom_metadata.py` and now carry the full field set end to end.

---

### What we added

All of these are standard DICOM tags already present in the source headers — we were either not reading them, or reading them and then dropping them before the sheets. They now appear in every manifest/audit CSV.

| Field | What it is | Why it matters |
| --- | --- | --- |
| `SOPInstanceUID` | Unique ID for one file/image | Per-file provenance/audit trail (file-level UID, distinct from series/study UIDs) |
| `AccessionNumber` | Exam/order identifier | Links a series back to the originating imaging order |
| `StudyID` | Facility-local study identifier | Secondary grouping key alongside `StudyInstanceUID` |
| `SeriesNumber`, `AcquisitionNumber`, `InstanceNumber` | Scanner-assigned ordering numbers | Reconstruct acquisition order without trusting folder/file names |
| `StudyDate` | Date of the exam | Temporal ordering across a subject's studies; tracks protocol/scanner drift over time |
| `PatientSex`, `PatientAge`, `PatientWeight`, `PatientSize` | Non-identifying demographic covariates | Standard research covariates (not name/DOB — see exclusions below) |
| `AngioFlag` | Whether the acquisition is an angiographic run | Directly relevant for future CTA vs. NCCT distinction in stroke protocols |
| `PatientPosition` | Patient orientation on the table (e.g. `HFS`) | Needed to correctly interpret/align geometry downstream |
| `DeviceSerialNumber`, `SoftwareVersions`, `StationName` | Scanner/equipment identity | Site- and scanner-level grouping for vendor-specific classifier rules |
| `SpacingBetweenSlices` | Gap between slice centers (mm) | Pairs with `SliceThickness` — needed together to know if slices overlap or have gaps |
| `EchoTrainLength`, `FlipAngle`, `NumberOfAverages`, `ImagingFrequency`, `ImagedNucleus`, `PercentSampling`, `PercentPhaseFieldOfView`, `PixelBandwidth`, `InPlanePhaseEncodingDirection`, `AcquisitionMatrix`, `ReceiveCoilName`, `TransmitCoilName`, `SAR` | Standard MR acquisition/sequence parameters | Technical acquisition detail that affects SNR, distortion, and preprocessing |
| `KVP`, `ExposureTime`, `XRayTubeCurrent`, `Exposure`, `ConvolutionKernel`, `ReconstructionDiameter`, `GantryDetectorTilt` | Standard CT acquisition/dose/recon parameters | CT-side equivalent of the MR parameters above |
| `PixelSpacing`, `SliceLocation` | In-plane pixel size (mm) and slice position | Completes the geometry picture alongside `Rows` / `Columns` / `SliceThickness` |

Also surfaced as their own columns (already extracted before, but never on the sheet): `ScanningSequence`, `SequenceVariant`, `ScanOptions`, `MRAcquisitionType`.

Kept for forward-compatibility even though they are **0% populated** in this phantom slice (later stroke/contrast data may fill them): `DiffusionBValue`, `ContrastBolusAgent`, `NumberOfFrames`.

---

### What we specifically chose not to put in

These tags exist in the source DICOM headers. We deliberately left them out of the manifests:

| Left out | Why |
| --- | --- |
| `PatientName`, `PatientBirthDate`, `ReferringPhysicianName`, `OtherPatientIDs` | Direct patient identifiers — not needed for series organization; avoid putting PHI into shared sheets |
| `InstitutionName`, `AdditionalPatientHistory` | Site / free-text clinical notes; not useful for classification or folder layout, and can be identifying |
| Clinical-trial admin fields (`ClinicalTrialSponsorName`, `ClinicalTrialProtocolID`, `ClinicalTrialProtocolName`, `ClinicalTrialSiteID`, `ClinicalTrialSiteName`, `ClinicalTrialSubjectID`, `ClinicalTrialTimePointID`, `ClinicalTrialCoordinatingCenterName`, `PatientIdentityRemoved`, `DeidentificationMethod`, …) | Only appear on the public NLST sample; not part of the UW research export path |
| Private / vendor-specific GE tags (odd group numbers, e.g. `0009,xxxx`, `0043,xxxx`) | Proprietary binary or site-specific blobs; not portable across vendors; not useful for a general research manifest |
| Pixel-data / display-only tags (`WindowCenter`, `WindowWidth`, `BitsAllocated`, `BitsStored`, `HighBit`, `PixelRepresentation`, `PhotometricInterpretation`, `SamplesPerPixel`, `SmallestImagePixelValue`, `LargestImagePixelValue`, …) | Presentation / storage details, not acquisition or series-identity metadata |
| Per-slice geometry that duplicates UIDs we already keep (`ImagePositionPatient`, `ImageOrientationPatient`, `FrameOfReferenceUID`) | Useful later for volume reconstruction, but not needed for series-level sheets today; file-level paths + UIDs already identify each slice |
