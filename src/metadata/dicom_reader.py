"""Read DICOM header metadata without loading pixel data."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pydicom
from pydicom.dataset import Dataset

METADATA_FIELDS = [
    # Identifiers / grouping
    "PatientID",
    "StudyInstanceUID",
    "SeriesInstanceUID",
    "SOPInstanceUID",
    "AccessionNumber",
    "StudyID",
    "SeriesNumber",
    "AcquisitionNumber",
    "InstanceNumber",
    # Exam-level description and timing
    "Modality",
    "BodyPartExamined",
    "StudyDescription",
    "SeriesDescription",
    "ProtocolName",
    "StudyDate",
    # Non-identifying patient covariates (age/sex/size are standard research
    # covariates; PatientName/PatientBirthDate/ReferringPhysicianName and other
    # direct identifiers are intentionally excluded — see manifest feedback doc)
    "PatientSex",
    "PatientAge",
    "PatientWeight",
    "PatientSize",
    # Sequence / acquisition type (standard MR tags — also used by the classifier)
    "SequenceName",
    "ScanningSequence",
    "SequenceVariant",
    "ScanOptions",
    "MRAcquisitionType",
    "ImageType",
    "AngioFlag",
    "PatientPosition",
    # Equipment
    "Manufacturer",
    "ManufacturerModelName",
    "DeviceSerialNumber",
    "SoftwareVersions",
    "StationName",
    # MR acquisition parameters
    "MagneticFieldStrength",
    "SliceThickness",
    "SpacingBetweenSlices",
    "RepetitionTime",
    "EchoTime",
    "EchoTrainLength",
    "FlipAngle",
    "NumberOfAverages",
    "ImagingFrequency",
    "ImagedNucleus",
    "PercentSampling",
    "PercentPhaseFieldOfView",
    "PixelBandwidth",
    "InPlanePhaseEncodingDirection",
    "AcquisitionMatrix",
    "ReceiveCoilName",
    "TransmitCoilName",
    "SAR",
    "DiffusionBValue",
    "ContrastBolusAgent",
    "NumberOfFrames",
    # CT acquisition parameters
    "KVP",
    "ExposureTime",
    "XRayTubeCurrent",
    "Exposure",
    "ConvolutionKernel",
    "ReconstructionDiameter",
    "GantryDetectorTilt",
    # Image geometry
    "Rows",
    "Columns",
    "PixelSpacing",
    "SliceLocation",
]


def _stringify_value(value: Any) -> Any:
    """Convert DICOM value types to Python primitives or readable strings."""
    if value is None or value == "":
        return None
    if isinstance(value, (list, pydicom.multival.MultiValue)):
        return "\\".join(str(v) for v in value)
    if isinstance(value, pydicom.valuerep.DSfloat):
        return float(value)
    if isinstance(value, pydicom.valuerep.IS):
        return int(value)
    return value


def _safe_value(ds: Dataset, keyword: str) -> Any:
    if not hasattr(ds, keyword):
        return None
    return _stringify_value(getattr(ds, keyword))


def _diffusion_b_value(ds: Dataset) -> Any:
    direct = _safe_value(ds, "DiffusionBValue")
    if direct is not None:
        return direct
    for tag_name in ("DiffusionBValueXX", "DiffusionBValueYY", "DiffusionBValueZZ"):
        val = _safe_value(ds, tag_name)
        if val is not None:
            return val
    elem = ds.get((0x0018, 0x9087))
    if elem is not None and elem.value not in (None, ""):
        return _stringify_value(elem.value)
    return None


def read_dicom_metadata(path: Path) -> dict[str, Any]:
    """Extract standard metadata fields from a DICOM file (no pixels)."""
    row: dict[str, Any] = {"file_path": str(path.resolve())}
    try:
        ds = pydicom.dcmread(path, stop_before_pixels=True, force=True)
    except Exception as exc:  # noqa: BLE001 — caller decides how to handle bad files
        row["read_error"] = str(exc)
        for field in METADATA_FIELDS:
            row[field] = None
        return row

    for field in METADATA_FIELDS:
        if field == "DiffusionBValue":
            row[field] = _diffusion_b_value(ds)
        else:
            row[field] = _safe_value(ds, field)
    return row


def iter_dicom_files(folder: Path) -> list[Path]:
    """Recursively list DICOM files under a folder."""
    files: list[Path] = []
    for path in sorted(folder.rglob("*")):
        if not path.is_file():
            continue
        suffix = path.suffix.lower()
        if suffix in {".dcm", ".dicom"}:
            files.append(path)
        elif suffix == "" and "instance" in path.name.lower():
            files.append(path)
    return files
