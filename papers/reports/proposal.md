# Proposal: UW Radiology Organizer — Integrated Research Plan

**Context:** This proposal pulls together what I think we should borrow from several references — [NeuroAgent](../source_material/neuroagent.pdf) ([notes](./neuroagent.md)), [skull-stripping / preprocessing tools](./brain_extraction_skull_stripping.md), [NITRC](./nitrc_resources.md), and [PACS infrastructure](./pacs_imaging_infrastructure.md) — and maps each to a specific part of our project. It also states what the prototype already covers and how I want to approach real UW data before locking in a full integration plan.

---

## What we borrow from each source (and where it lands)

| Source | What to take | Project part | Phase |
| --- | --- | --- | --- |
| **[NeuroAgent](./neuroagent.md)** | Header-first intake; staged pipeline; GEV suggest→validate→retry; HITL for edge cases; queryable manifests before deep analysis | Core architecture: metadata extraction → classify → organize → review → SQLite | **Now–4** (GEV/orchestrator in **5**) |
| **[PACS](./pacs_imaging_infrastructure.md)** | We operate on research exports, not live PACS; DICOM UIDs are stable keys; delivery model (share/export/de-id dump) drives access and compliance questions | Data access planning; PHI/de-id QA; symlink vs. copy; meeting asks on how slices arrive | **1** (slice), ongoing compliance |
| **[NITRC](./nitrc_resources.md)** | Public multi-series test data (stroke-tagged sets); format-conversion / BIDS tools as references for NIfTI readers; NITRC-CE as fallback compute | Supplement public samples; extend classifier labels; scale decision if laptop is insufficient | **1–2** (test data), **4** (compute) |
| **[Skull stripping / preprocessing](./brain_extraction_skull_stripping.md)** | Vocabulary for structural MR labels (`MR_T1`, `MR_FLAIR`); downstream tool expectations (NIfTI in, mask out); SynthStrip as default if we add preprocessing; Pydra/Nipype orchestration pattern | Classifier label set; future NIfTI reader; optional post-organization preprocessing layer | **2** (labels), **6+** (preprocessing, out of scope v1) |

**Cross-cutting guardrail:** NeuroAgent and the preprocessing ecosystem both assume FSL/ANTs/FreeSurfer-style pixel pipelines. We stay **metadata-first** through Phase 4. Skull stripping, registration, and diagnostic classifiers are a separate layer that consumes organized manifests — not a replacement for them.

---

## NeuroAgent — architectural patterns

NeuroAgent is not a template to copy end-to-end. Their scope is multimodal neuro preprocessing through downstream AD classification. Our scope is metadata-first organization and reviewable series labeling. The transferable ideas:

| NeuroAgent pattern | What it means for us |
| --- | --- |
| **Header-first intake** | Infer what you have from metadata before touching pixels or running heavy tooling. |
| **Staged pipeline** | Separate extraction, classification, organization, query, and review instead of one monolithic script. |
| **Generate-Execute-Validate (GEV)** | Suggest a label or path → run checks → accept or retry / escalate. Future pattern for AI-assisted classification. |
| **Human-in-the-loop (HITL)** | Automation handles clear cases; humans review edge cases. |
| **Queryable outputs** | Manifests and database first so downstream search, QA, and agent tooling have stable inputs. |

**Near-term borrow:** validation gates after classify/organize (missing UIDs, empty fields, duplicate series). Later, GEV for ambiguous series labels routed to `needs_review.csv`.

---

## PACS — where clinical data comes from

PACS is the hospital archive; we are **downstream** — organizing research copies on disk.

| PACS concept | How it applies |
| --- | --- |
| Store & index images | Our analog: symlink layout + CSV/SQLite manifests (research-scale, not clinical archive) |
| Access control / HIPAA | Gap today: no PHI/de-id QA — must clarify before production use |
| EHR integration | Out of scope; we use DICOM headers only |
| Export vs. on-prem vs. cloud | Phase 1 must answer: VPN share, IRB export, NAS path? Affects symlink policy and whether header-only passes suffice on a laptop |

**Take for Phase 1:** confirm how UW delivers the data slice and whether folder nesting matches PACS logical study/series view or a custom export layout.

---

## NITRC — test data, tools, and compute fallback

[NITRC](https://www.nitrc.org/) is a discovery catalog, not a dependency.

| NITRC component | Use for our project |
| --- | --- |
| **NITRC-IR** (data repo) | Find public multi-series exams (stroke-tagged datasets) to stress-test classifier before/at UW slice |
| **NITRC-R** (tool registry) | Reference entries for FSL, ANTs, FreeSurfer when documenting preprocessing options; format-conversion tools inform NIfTI/JSON reader design |
| **NITRC-CE** (cloud) | Fallback if Phase 1 shows laptop cannot handle full runs — not needed for header-only manifesting |

**Do not take:** replacing our manifest/SQLite layer with NiDB or similar; running analyses on NITRC-CE in v1.

---

## Skull stripping & preprocessing — downstream of organization

Skull stripping removes non-brain tissue from structural MRI. It is **pixel-level** and **out of scope for v1**, but it informs labeling and a future optional layer.

| Tool | Take | When |
| --- | --- | --- |
| **SynthStrip** (`mri_synthstrip`) | Default choice if we add preprocessing — modality/resolution agnostic; Python weights + CLI; wrap via Pydra/Nipype | Phase 6+ optional layer |
| **ANTs** (`antsBrainExtraction.sh`, ANTsPy) | Template-based extraction + registration; same stack NeuroAgent orchestrates | Phase 6+ if atlas/MNI pipeline required |
| **FSL BET** | Simple, fast; good baseline reference | Phase 6+ only |
| **AFNI** `3dSkullStrip` | Relevant if team uses AFNI fMRI stacks | Phase 6+ only |
| **SynthMorph** | Registration without prior skull-strip; pairs with SynthStrip in modern FreeSurfer | Phase 6+ only |

**Take for Phase 2 (classifier):** extend labels to `MR_T1`, `MR_FLAIR`, `MR_DWI`, etc. — these are the series types preprocessing tools expect as inputs after DICOM→NIfTI conversion.

**Take for architecture:** organized manifest rows should eventually carry enough metadata (modality, inferred type, file path) for a thin orchestrator to invoke SynthStrip → ANTs registration — same GEV/HITL pattern as NeuroAgent, but only after Phases 1–4 are stable.

**Neurodesk** container modules are a reproducible dev-environment reference, not part of the organizer core.

---

## What we have so far

The prototype is a working metadata-first pipeline on two small public DICOM series (207 files, 2 patients, 2 series). It is not stroke data, but it exercises the same engineering shape we expect on the UW side.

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

**Gaps vs. UW needs:** NIfTI/JSON sidecars, PHI/de-id QA, multi-series-per-exam at scale, larger label set tuned to actual naming conventions, AI-assisted suggestion layer, and any preprocessing toolchain.

---

## How I want to approach the real data

### Wait on the full interface plan

Hold off on a final “how we plug into UW data” design until I know **how I will actually interface with it** — PACS export, research share, de-identified dump, etc. The nesting structure explained to me:

```text
{PatientID} / {StudyInstanceUID} / {series type or folder} / {SeriesInstanceUID} / files
```

**Seeing the nesting on real data and writing a plan based on that are different things.** I need a real slice — folder names, depth, mixed DICOM/NIfTI, how studies are split — before locking organization rules, classifier tokens, or symlink vs. copy behavior.

### Start with a small slice, not the full corpus

**Data size is a practical concern.** Depending on the laptop and whether we copy pixels vs. read headers only, the full dataset may be too heavy to iterate locally at first.

**Proposed first step:** receive **just a slice** — ideally one or a few subjects with multiple series (CT + MR if possible) — and run the existing pipeline in header-only mode. Goals:

1. Confirm actual folder nesting (PACS export vs. custom layout).
2. See how series descriptions and protocol names differ from public samples.
3. Find where the classifier breaks and what lands in `needs_review.csv`.
4. Measure runtime and disk use; decide laptop vs. NITRC-CE/shared compute.

Header-only manifesting keeps pressure low; symlinks avoid duplicating large files.

### What the slice unlocks

- Reliable metadata fields for classification on UW data
- Priority labels (NCCT, CTA, DWI, FLAIR) aligned with preprocessing vocabulary
- Whether NIfTI/JSON readers come before or after DICOM path is stable
- Compute model for scale-up
- HITL review placement (CSV vs. Streamlit vs. team workflow)

---

## Proposed phases

| Phase | Scope | Primary sources |
| --- | --- | --- |
| **0 — Now** | Public samples; document alignment across all reports | NeuroAgent, PACS, NITRC, skull-stripping notes |
| **1 — Data slice** | Small UW subset; map real nesting; audit + manifest + classify; clarify delivery/de-id | PACS notes |
| **2 — Adapt rules** | Extend classifier from observed metadata; optional NITRC public stroke/multi-series tests | NITRC, skull-stripping (label vocabulary) |
| **3 — Validate organize** | Symlink/copy policy and layout on real paths | PACS (access constraints) |
| **4 — Scale cautiously** | Larger batches; disk, runtime, review queue; NITRC-CE if laptop insufficient | NITRC-CE |
| **5 — Optional agent layer** | GEV suggest/validate for ambiguous series; thin orchestrator over scripts | NeuroAgent |
| **6 — Optional preprocessing** | NIfTI readers; SynthStrip/ANTs chain on organized structural MR — only if team prioritizes | Skull-stripping notes, NeuroAgent tool orchestration |

Phases 5–6 are explicitly optional and depend on team scope guardrails.

---

## Ask for the weekly meeting

1. **Alignment:** Does this phased approach (slice first, plan second) match how the team wants to proceed?
2. **Data access (PACS):** What is the smallest useful slice — one multi-series exam or a few subjects — and how is it delivered (export, share, de-id dump)?
3. **Compute:** Is local laptop iteration expected, or should full-dataset runs use shared/NITRC-style compute from the start?
4. **Scope guardrail:** Confirm metadata-first / organization / review through Phase 4; preprocessing (SynthStrip, ANTs, FreeSurfer) stays Phase 6 unless priorities change.
5. **Test data:** Any preference for supplementing public samples with NITRC stroke-tagged datasets while waiting on UW slice?

---

## Summary

NeuroAgent validates our core direction — header-driven intake, modular stages, validation, human review, queryable manifests. PACS framing clarifies that we organize research exports and must nail delivery/de-id in Phase 1. NITRC gives us a path to richer public test data and a compute fallback without changing our manifest architecture. Skull-stripping notes define the downstream preprocessing vocabulary and tool choices if we ever add a pixel layer — but they do not replace metadata-first organization.

The prototype already demonstrates the workflow on public DICOM. The missing piece is **one real UW data slice** so nesting, naming, access, and size constraints become concrete — and so each borrowed idea lands on the right phase instead of pulling us into preprocessing too early.
