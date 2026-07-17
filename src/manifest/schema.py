"""Column definitions for file- and series-level manifests.

Column lists are derived from ``METADATA_FIELDS`` (the single source of truth
for what we pull out of a DICOM header) so that any field added there
automatically flows into every manifest/audit CSV instead of silently being
extracted but never surfaced to the team.
"""

from src.metadata.dicom_reader import METADATA_FIELDS

_CLASSIFICATION_COLUMNS = [
    "inferred_series_type",
    "confidence",
    "needs_review",
    "reason",
]

FILE_MANIFEST_COLUMNS = (
    ["source_folder", "file_path"] + METADATA_FIELDS + _CLASSIFICATION_COLUMNS
)

SERIES_MANIFEST_COLUMNS = (
    ["source_folder", "SeriesInstanceUID", "n_files"]
    + [field for field in METADATA_FIELDS if field != "SeriesInstanceUID"]
    + _CLASSIFICATION_COLUMNS
)

ORGANIZED_FILE_MANIFEST_COLUMNS = FILE_MANIFEST_COLUMNS + ["organized_path"]

REVIEW_THRESHOLD = 0.75
