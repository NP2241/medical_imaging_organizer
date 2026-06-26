# NeuroAgent: LLM Agents for Multimodal Neuroimaging Analysis and Research

**Source:** [neuroagent.pdf](../source_material/neuroagent.pdf) (Zhong et al., USC / ADNI)

## High-level summary

NeuroAgent is an LLM-driven agent framework that automates multimodal neuroimaging workflows from raw acquisitions through preprocessing, group analysis, and downstream classification. It uses a hierarchical multi-agent design—a central orchestrator plus modality-specific agents for sMRI, fMRI, dMRI, and PET—coordinated by a Generate-Execute-Validate loop that writes code, runs it, checks outputs, and retries after failures. Given natural-language goals and image directories, the system scans headers to infer modalities, builds preprocessing dependency graphs, and executes established toolchains (e.g., FSL, ANTs, FreeSurfer) with automated error recovery. On 1,470 ADNI subjects, the strongest backend reached 84.8% end-to-end preprocessing step correctness, with human-in-the-loop review reserved for edge cases. For four-modality Alzheimer’s classification on automatically preprocessed data, the agent ensemble achieved ROC-AUC 0.9518, outperforming single-modality baselines.

## How this applies to our project

- **Header-first intake:** NeuroAgent identifies modalities by scanning image headers; our pipeline already starts the same way with DICOM header extraction (`pydicom`, `stop_before_pixels=True`) before any organization or classification.
- **Separate planning from execution:** Their orchestrator + specialized agents mirror our modular split—metadata parsing, series classification, organization, SQLite querying, and Streamlit review—so each stage can evolve independently.
- **Human-in-the-loop for low confidence:** NeuroAgent escalates failures to researchers; we route low-confidence or unknown series to `output/review/needs_review.csv` and the Streamlit correction path instead of auto-committing bad labels.
- **Generate-Execute-Validate for future AI assist:** The paper’s closed-loop pattern (suggest → run → validate → retry) is a natural fit for a later LLM-assisted label suggester that proposes series types, runs checks against metadata rules, and only promotes labels above a confidence threshold.
- **Multimodal CT/MR organization:** NeuroAgent handles heterogeneous modality mixes; our classifier and symlink layout (`{PatientID}/{StudyInstanceUID}/{type}/{SeriesInstanceUID}/`) are built to scale from the current CT + MR samples to richer stroke/neuro exams with T1, DWI, FLAIR, perfusion, and CTA variants.
- **Structured, queryable outputs before deep analysis:** NeuroAgent assembles analysis-ready cohorts and supports natural-language downstream queries; our CSV manifests and SQLite database provide the same foundation—structured metadata inventory that downstream search, QA, and (eventually) agent tooling can consume.
- **Validation and auditability:** Their pipeline validates intermediate outputs and logs recovery attempts; our audit scripts, rule-based confidence scores, and explicit classification reasons keep the workflow transparent and reviewable rather than black-box.
