"""Column definitions for file- and series-level manifests."""

FILE_MANIFEST_COLUMNS = [
    "source_folder",
    "file_path",
    "PatientID",
    "StudyInstanceUID",
    "SeriesInstanceUID",
    "Modality",
    "BodyPartExamined",
    "StudyDescription",
    "SeriesDescription",
    "ProtocolName",
    "SequenceName",
    "ImageType",
    "Manufacturer",
    "ManufacturerModelName",
    "SliceThickness",
    "Rows",
    "Columns",
    "inferred_series_type",
    "confidence",
    "needs_review",
    "reason",
]

SERIES_MANIFEST_COLUMNS = [
    "source_folder",
    "SeriesInstanceUID",
    "n_files",
    "PatientID",
    "StudyInstanceUID",
    "Modality",
    "BodyPartExamined",
    "StudyDescription",
    "SeriesDescription",
    "ProtocolName",
    "SequenceName",
    "ImageType",
    "Manufacturer",
    "ManufacturerModelName",
    "SliceThickness",
    "Rows",
    "Columns",
    "inferred_series_type",
    "confidence",
    "needs_review",
    "reason",
]

ORGANIZED_FILE_MANIFEST_COLUMNS = FILE_MANIFEST_COLUMNS + ["organized_path"]

REVIEW_THRESHOLD = 0.75
