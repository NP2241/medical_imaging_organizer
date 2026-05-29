"""DICOM metadata extraction."""

from src.metadata.dicom_reader import (
    METADATA_FIELDS,
    iter_dicom_files,
    read_dicom_metadata,
)

__all__ = ["METADATA_FIELDS", "iter_dicom_files", "read_dicom_metadata"]
