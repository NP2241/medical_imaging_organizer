# NITRC — Research Notes

**Source:** [NITRC — NeuroImaging Tools and Resources Collaboratory](https://www.nitrc.org/) (NIH-funded, Grant 5R24EB029173)

**Relevance to this project:** Registry and community hub for neuroimaging software/data — useful for discovering tools, datasets, and workflows adjacent to our organizer. Not a direct integration target, but a catalog when we extend labels, cite tooling, or need public test data.

---

## What NITRC is

Three linked services:

| Component | Role |
| --- | --- |
| **NITRC-R** (Resources Registry) | 1,300+ registered tools/resources — searchable by domain, software category, diagnosis |
| **NITRC-IR** (Data Repository) | Hosted neuroimaging datasets |
| **NITRC-CE** (Cloud Environment) | Cloud compute for neuroimaging |

~82k registered users; forums, events, tool submission workflow.

---

## Categories useful for radiology / stroke / MR organization

**Domains:** MR (939 entries), CT (92), PET/SPECT, EEG/MEG, diffusion, etc.

**Software categories that overlap our roadmap:**
- **Format conversion** (19) — DICOM→NIfTI, BIDS conversion (complements our future NIfTI/JSON readers)
- **Workflow** (55) — pipeline orchestration patterns
- **Database application** (26) — cohort/query metaphors similar to our SQLite manifests
- **Segmentation / Registration / Spatial transformation** — downstream of organization
- **Visualization** — QA of organized series

**Diagnosis tags:** Stroke (238), Alzheimer (302), MS, epilepsy, etc. — useful if we filter public datasets for stroke-relevant test cases.

---

## Featured / recent items (snapshot)

- **MRIcroGL** — 2D/3D viewing, dcm2nii DICOM→NIfTI GUI
- **NiDB** — Neuroinformatics Database (GitHub releases)
- **Pantheon** — complete fMRI analysis (brain/brainstem/spinal cord)
- Community forums active (CONN, OASIS-3 ASL parameters, etc.)

---

## How we might use NITRC

1. **Find public DICOM/NIfTI samples** with multi-series exams (stroke, multi-contrast MR) beyond our two committed series.
2. **Register our organizer** later if we open-source a metadata/BIDS-adjacent tool (Workflow or Database category).
3. **Cross-check tool citations** when documenting preprocessing options (FSL, ANTs, FreeSurfer all have NITRC entries).
4. **NITRC-CE** — alternative if local laptop cannot handle full UW slice + preprocessing experiments.

---

## Not in scope for organizer v1

- Running analyses on NITRC-CE
- Replacing our manifest/SQLite layer with NiDB or similar
- Tool registration without a stable public release
