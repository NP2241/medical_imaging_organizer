# Proposal: Applying NeuroAgent Ideas to the UW Radiology Organizer

**Context:** After reading [NeuroAgent](../source_material/neuroagent.pdf) ([notes](./neuroagent.md)), this document outlines what I think we should borrow from the paper, what the prototype already covers, and how I want to approach the real dataset before committing to a full integration plan.

---

## What I think we can take from NeuroAgent

NeuroAgent is not a template to copy end-to-end. Their scope is multimodal neuro preprocessing (FSL, ANTs, FreeSurfer) through downstream AD classification. Our scope is metadata-first organization and reviewable series labeling. The transferable ideas are architectural:

| NeuroAgent pattern | What it means for us |
| --- | --- |
| **Header-first intake** | Infer what you have from metadata before touching pixels or running heavy tooling. |
| **Staged pipeline** | Separate extraction, classification, organization, query, and review instead of one monolithic script. |
| **Generate-Execute-Validate (GEV)** | Suggest a label or path → run checks → accept or retry / escalate. Good future pattern for AI-assisted classification, not something we need on day one. |
| **Human-in-the-loop (HITL)** | Automation handles the clear cases; humans review edge cases instead of trusting everything. |
| **Queryable outputs** | Build manifests and a database first so downstream search, QA, and (eventually) agent tooling have something stable to work on. |

**What I would not take (yet):** full preprocessing toolchains, pixel-level agents, or diagnostic classifiers. That is a different project layer and not what the current organizer is trying to prove.

**Near-term borrow (if we go further):** wrap the existing scripts in a thin orchestration step and add validation gates after classify/organize (missing UIDs, empty fields, duplicate series). Later, a GEV loop could suggest labels for ambiguous series and route low-confidence results to review.

---

## What we have so far

The prototype in this repo is a working metadata-first pipeline on two small public DICOM series (207 files, 2 patients, 2 series). It is not stroke data, but it exercises the same engineering shape we expect on the UW side.

```text
DICOM folders
  → header-only metadata extraction (pydicom, no pixels)
  → file-level manifest
  → PatientID / StudyInstanceUID / SeriesInstanceUID grouping
  → series-level manifest
  → metadata-based series classification (rule-based, auditable)
  → organized layout: data/organized/{PatientID}/{StudyInstanceUID}/{type}/{SeriesInstanceUID}/
  → review queue (needs_review.csv)
  → SQLite query database
  → Streamlit review dashboard
```

**Concrete artifacts today:**

- Transparent classifier in `src/classify/series_type.py` with labels like `CT_LUNG_SCREENING` and `MR_DWI`, extensible to T1, FLAIR, DWI, perfusion, CTA, etc.
- CSV manifests under `output/manifest/`
- Review routing for low-confidence series
- Symlink-based organization that does not modify source files
- Unit tests on classifier rules

**Gap vs. UW project needs (known):** NIfTI/JSON sidecars, PHI/de-id QA, multi-series-per-exam at scale, larger label set tuned to actual naming conventions, and any AI-assisted suggestion layer.

---

## How I want to approach the real data

### Wait on the full interface plan

I want to hold off on a final “how we plug into UW data” design until I know **how I will actually interface with it** — where files live, how access works, whether I pull from a share, a export, or something else. The nesting structure has been explained to me:

```text
{PatientID} / {StudyInstanceUID} / {series type or folder} / {SeriesInstanceUID} / files
```

That makes sense on paper. But **seeing the nesting on real data and writing a plan based on that are different things**. I need to look at a real slice myself — folder names, depth, mixed DICOM/NIfTI, how studies are split — before I lock in organization rules, classifier tokens, or symlink vs. copy behavior.

### Start with a small slice, not the full corpus

**Data size is a practical concern.** Depending on the laptop and whether we are copying pixels vs. reading headers only, the full dataset may be too heavy to iterate on locally at first.

**Proposed first step:** download or receive **just a slice** of the data — ideally one or a few subjects with multiple series (CT + MR if possible) — and run the existing pipeline against it in header-only mode. Goals for that slice:

1. Confirm the actual folder nesting matches what we expect.
2. See how series descriptions and protocol names differ from the public samples.
3. Find where the classifier breaks and what lands in `needs_review.csv`.
4. Measure runtime and disk use on my machine before scaling up.

Header-only manifesting keeps memory and disk pressure low; organization via symlinks avoids duplicating large imaging files while we experiment.

### What the slice unlocks

Once I have worked through a real slice, I can write a concrete plan that covers:

- Which fields are reliable for classification on UW data
- Which labels to add first (e.g. NCCT, CTA, DWI, FLAIR)
- Whether NIfTI/JSON readers need to come before or after DICOM path is stable
- Whether local laptop is viable for ongoing dev or we need remote/shared compute for full runs
- Where HITL review should live (CSV only vs. Streamlit vs. something tied to the team’s workflow)

Until then, the prototype stays the reference implementation; the slice is the spec for adapting it.

---

## Proposed phases

| Phase | Scope | Depends on |
| --- | --- | --- |
| **0 — Now** | Use public samples; document NeuroAgent alignment ([neuroagent.md](./neuroagent.md)); research notes on preprocessing ecosystem ([brain_extraction_skull_stripping.md](./brain_extraction_skull_stripping.md), [nitrc_resources.md](./nitrc_resources.md), [pacs_imaging_infrastructure.md](./pacs_imaging_infrastructure.md)) | Done |
| **1 — Data slice** | Get a small UW subset; map real nesting; run audit + manifest + classify | Data access + slice download |
| **2 — Adapt rules** | Extend classifier and review thresholds from observed metadata | Phase 1 |
| **3 — Validate organize** | Iron out symlink/copy policy and organized layout on real paths | Phase 1–2 |
| **4 — Scale cautiously** | Larger batches; watch disk, runtime, review queue size | Laptop/compute decision from Phase 1 |
| **5 — Optional agent layer** | GEV-style suggest/validate for ambiguous series; thin orchestrator over scripts | Phases 2–4 stable |

---

## Ask for the weekly meeting

1. **Alignment:** Does this phased approach (slice first, plan second) match how the team wants to proceed?
2. **Data access:** What is the smallest useful slice I can get — one multi-series exam, or a few subjects — and how should I download it?
3. **Compute:** Is local laptop iteration expected, or should full-dataset runs happen on a shared machine from the start?
4. **Scope guardrail:** Confirm we stay metadata-first / organization / review for now, and treat NeuroAgent-style preprocessing agents as out of scope unless priorities change.

---

## Summary

NeuroAgent reinforces that our direction — header-driven intake, modular stages, validation, human review, queryable manifests — is sound. The prototype already demonstrates that workflow on public DICOM. The missing piece is not more architecture on paper; it is **one real data slice** so I can see nesting, naming, and size constraints firsthand and turn the explained structure into a plan that fits how I will actually work with the data.
