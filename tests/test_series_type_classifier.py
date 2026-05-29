"""Tests for metadata-based series type classification."""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.classify.series_type import classify_series


def test_ct_lung_screening_nlst():
    meta = {
        "Modality": "CT",
        "BodyPartExamined": "CHEST",
        "StudyDescription": "NLST-LSS",
        "SeriesDescription": "lung screening",
    }
    result = classify_series(meta)
    assert result["inferred_series_type"] == "CT_LUNG_SCREENING"
    assert result["confidence"] >= 0.75
    assert result["needs_review"] is False


def test_mr_dwi_ep2d_diffusion():
    meta = {
        "Modality": "MR",
        "SeriesDescription": "ep2d_diffusion",
        "ProtocolName": "diffusion weighted",
    }
    result = classify_series(meta)
    assert result["inferred_series_type"] == "MR_DWI"
    assert result["confidence"] >= 0.75


def test_mr_flair():
    meta = {
        "Modality": "MR",
        "SeriesDescription": "AX T2 FLAIR",
        "ProtocolName": "flair",
    }
    result = classify_series(meta)
    assert result["inferred_series_type"] == "MR_FLAIR"
    assert result["needs_review"] is False


def test_mr_t1_mprage():
    meta = {
        "Modality": "MR",
        "SeriesDescription": "3D T1 MPRAGE",
    }
    result = classify_series(meta)
    assert result["inferred_series_type"] == "MR_T1"
    assert "t1" in result["reason"].lower() or "mprage" in result["reason"].lower()


def test_ct_generic_unknown_subtype():
    meta = {
        "Modality": "CT",
        "BodyPartExamined": "ABDOMEN",
        "StudyDescription": "Routine CT",
    }
    result = classify_series(meta)
    assert result["inferred_series_type"] == "CT_GENERIC"
    assert result["needs_review"] is True


def test_empty_metadata_unknown():
    result = classify_series({})
    assert result["inferred_series_type"] == "UNKNOWN"
    assert result["needs_review"] is True
    assert result["confidence"] < 0.75
