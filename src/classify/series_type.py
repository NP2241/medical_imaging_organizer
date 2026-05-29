"""Transparent, rule-based DICOM series type classifier.

Rules are intentionally explicit so radiologists and researchers can audit
labels during clinical review. Future stroke-oriented labels (CTA, NCCT,
CT_PERFUSION, MR_ADC, MR_PERFUSION) can be added as additional rule blocks
without changing the public API.
"""

from __future__ import annotations

from typing import Any

# Text fields scanned for keyword matching.
_TEXT_FIELDS = (
    "Modality",
    "BodyPartExamined",
    "StudyDescription",
    "SeriesDescription",
    "ProtocolName",
    "SequenceName",
    "ScanningSequence",
    "SequenceVariant",
    "ScanOptions",
    "MRAcquisitionType",
    "ImageType",
)

# Future stroke / neuro labels — add rule blocks when datasets are available:
#   CTA            — CT angiography (contrast + angio keywords)
#   NCCT           — non-contrast head CT
#   CT_PERFUSION   — CT perfusion / CTP
#   MR_ADC         — MR ADC map (often paired with DWI)
#   MR_PERFUSION   — MR DSC/ASL perfusion


def metadata_text_blob(metadata: dict[str, Any]) -> str:
    """Concatenate searchable metadata text, lowercased."""
    parts: list[str] = []
    for key in _TEXT_FIELDS:
        val = metadata.get(key)
        if val is not None and str(val).strip():
            parts.append(str(val))
    bval = metadata.get("DiffusionBValue")
    if bval is not None and str(bval).strip():
        parts.append(f"bvalue {bval}")
    return " ".join(parts).lower()


def _has_any(text: str, tokens: tuple[str, ...]) -> list[str]:
    return [t for t in tokens if t in text]


def classify_series(metadata: dict[str, Any]) -> dict[str, Any]:
    """Classify a series from file- or series-level metadata.

    Returns dict with keys: inferred_series_type, confidence, needs_review, reason.
    """
    modality = (metadata.get("Modality") or "").upper()
    text = metadata_text_blob(metadata)
    has_b_value = metadata.get("DiffusionBValue") not in (None, "")

    if modality == "CT":
        lung_tokens = (
            "chest",
            "lung",
            "nlst",
            "screening",
            "thorax",
            "low dose",
            "low-dose",
            "ldct",
        )
        hits = _has_any(text, lung_tokens)
        if hits:
            confidence = min(1.0, 0.55 + 0.15 * len(set(hits)))
            return {
                "inferred_series_type": "CT_LUNG_SCREENING",
                "confidence": round(confidence, 3),
                "needs_review": confidence < 0.75,
                "reason": f"CT with lung-screening cues: {', '.join(sorted(set(hits)))}",
            }
        return {
            "inferred_series_type": "CT_GENERIC",
            "confidence": 0.5,
            "needs_review": True,
            "reason": "CT series without lung/chest/nlst/screening keywords",
        }

    if modality == "MR":
        dwi_tokens = ("dwi", "diffusion", "adc", "ep2d", "bval", "b value", "bvalue", "b-val")
        matched: list[str] = []
        if has_b_value:
            matched.append("DiffusionBValue present")
        matched.extend(_has_any(text, dwi_tokens))
        if matched:
            confidence = min(1.0, 0.6 + 0.12 * len(set(matched)))
            return {
                "inferred_series_type": "MR_DWI",
                "confidence": round(confidence, 3),
                "needs_review": confidence < 0.75,
                "reason": f"MR diffusion/DWI cues: {', '.join(sorted(set(matched)))}",
            }

        flair_hits = _has_any(text, ("flair",))
        if flair_hits:
            return {
                "inferred_series_type": "MR_FLAIR",
                "confidence": 0.85,
                "needs_review": False,
                "reason": f"MR FLAIR cues: {', '.join(sorted(set(flair_hits)))}",
            }

        t1_hits = _has_any(text, ("t1", "t1w", "mprage", "spgr"))
        if t1_hits:
            confidence = min(1.0, 0.65 + 0.1 * len(set(t1_hits)))
            return {
                "inferred_series_type": "MR_T1",
                "confidence": round(confidence, 3),
                "needs_review": confidence < 0.75,
                "reason": f"MR T1 cues: {', '.join(sorted(set(t1_hits)))}",
            }

        t2_hits = _has_any(text, ("t2", "t2w"))
        if t2_hits:
            confidence = min(1.0, 0.65 + 0.1 * len(set(t2_hits)))
            return {
                "inferred_series_type": "MR_T2",
                "confidence": round(confidence, 3),
                "needs_review": confidence < 0.75,
                "reason": f"MR T2 cues: {', '.join(sorted(set(t2_hits)))}",
            }

        return {
            "inferred_series_type": "MR_GENERIC",
            "confidence": 0.45,
            "needs_review": True,
            "reason": "MR series without confident DWI/T1/T2/FLAIR keyword matches",
        }

    return {
        "inferred_series_type": "UNKNOWN",
        "confidence": 0.2,
        "needs_review": True,
        "reason": f"Unrecognized or missing modality: {metadata.get('Modality')!r}",
    }
