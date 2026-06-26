# Brain Extraction / Skull Stripping — Research Notes

**Sources:** [Neurodesk brain extraction notebook](https://neurodesk.github.io/example-notebooks/structural_imaging/brain_extraction_different_tools.html), [SynthStrip](https://surfer.nmr.mgh.harvard.edu/docs/synthstrip/), [SynthMorph](https://synthmorph.voxelmorph.net/), tool docs and primary papers cited below.

**Relevance to this project:** Skull stripping is **pixel-level preprocessing**, explicitly out of scope for the current metadata-first organizer (see [proposal.md](./proposal.md)). These notes matter for (a) understanding what downstream neuro pipelines expect after organization, (b) future optional preprocessing layer, and (c) vocabulary when classifying structural MR series (T1, FLAIR, etc.) that feed these tools.

---

## What skull stripping is

Remove skull and non-brain tissue from structural MRI so downstream steps (registration, segmentation, fMRI analysis) operate on brain voxels only. First step in most structural/fMRI pipelines per the Neurodesk tutorial.

---

## Tools compared (Neurodesk workflow)

All four run on the same OpenNeuro T1w sample (`ds000102`, sub-08). Notebook overlays edge masks from each method for visual QA.

| Tool | Command | Approach | Key inputs / flags |
| --- | --- | --- | --- |
| **ANTs** | `antsBrainExtraction.sh` | Template-based: register T1 to population template + brain prior mask; Atropos tissue seg refines edges | `-d 3 -a T1 -e template -m prior -o prefix`; OASIS MICCAI2012 templates; optional `-c` for T2/FLAIR class ordering |
| **AFNI** | `3dSkullStrip` | Modified BET algorithm; nonlinear warp to MNI optional | `-input`, `-prefix`, `-push_to_edge`, `-mask_vol`; many tuning knobs (`-shrink_fac`, `-ld`, `-exp_frac`) |
| **FreeSurfer SynthStrip** | `mri_synthstrip` | Deep learning; synthetic training → modality/resolution/population agnostic | `-i`, `-o`, `-m` (mask); GPU `-g`; optional `--no-csf`, `-b` border |
| **FSL BET** | `bet` | Classic intensity/contour brain extraction | `bet input output -m`; robust `-R`, small FOV `-Z` |

**Citations (from notebook):**
- ANTs ecosystem: Tustison et al., Sci Rep 2021
- AFNI: Cox 1996; Cox & Hyde 1997
- SynthStrip: Hoopes et al., NeuroImage 2022
- FSL/BET: Jenkinson et al., NeuroImage 2012; Smith 2002

---

## SynthStrip (FreeSurfer) — extra detail

- **Why it stands out:** Learning-based, trained on *synthetic* images from segmentation maps → robust across modality, contrast, resolution, pediatric/adult (see also Kelley et al. ISBI 2024 for pediatric).
- **Distribution:** Built into FreeSurfer ≥7.3 as `mri_synthstrip`; also standalone Docker/Singularity; **Python/PyTorch implementation** with downloadable weights (MIT or CC BY 4.0) for custom environments.
- **Python integration:** Not a native Python API in the notebook sense — wrap CLI via **Pydra**, **Nipype**, or `subprocess`. Neurodesk [Pydra + ANTs workflow](https://neurodesk.github.io/example-notebooks/workflows/pydra_preproc_ants.html) shows `mri_synthstrip` as a shell task before ANTs registration.
- **Internal behavior:** Conforms to 1 mm isotropic at inference; outputs mask resampled to original space.

---

## SynthMorph (FreeSurfer) — related but different

- **Purpose:** Registration (rigid/affine/deformable), not skull stripping — but **anatomy-aware and does not require skull-stripping first**.
- **CLI:** `mri_synthmorph register` (also `apply` for transforms).
- **Idea:** Train on synthetic label maps + arbitrary contrasts → contrast-invariant registration without acquired training pairs (Hoffmann & Dalca, TMI 2022).
- **FreeSurfer integration:** Modern `recon-all` uses SynthSeg + SynthStrip + SynthMorph; SynthMorph can replace slower classical nonlinear registration for MNI mapping.
- **Python:** Scripts and weights in FreeSurfer repo; same wrap-via-Pydra/Nipype pattern as SynthStrip.

---

## ANTs (broader than brain extraction)

- **Brain extraction:** `antsBrainExtraction.sh` — multi-step (N4 bias correction, registration to template, Atropos segmentation).
- **Registration / templates:** ANTs/ANTsPy widely used for structural normalization; public templates on figshare (IXI, OASIS, etc.).
- **Python:** ANTsPy for registration workflows; often chained: SynthStrip → register to MNI.

---

## Practical takeaways for our organizer

1. **Stay metadata-first for now** — these tools need NIfTI volumes and compute; our DICOM header pipeline is upstream.
2. **When we add NIfTI readers**, structural series labels (`MR_T1`, `MR_FLAIR`) map directly to preprocessing inputs; BET/ANTs need T1-like contrast; SynthStrip is the most modality-flexible choice.
3. **Tool choice if we ever add preprocessing:** SynthStrip for robust default; ANTs template-based when a specific atlas pipeline is required; BET fastest/simplest but oldest; AFNI `3dSkullStrip` common in AFNI-centric fMRI stacks.
4. **NeuroAgent alignment:** Their agents orchestrate FSL/ANTs/FreeSurfer — same ecosystem; our GEV/HITL pattern could wrap tool runs + mask QA later.
5. **Neurodesk** bundles these in containerized modules (`ants/2.3.1`, `fsl`, `freesurfer`, `afni`) — useful reference for reproducible dev environments, not for the organizer core.

---

## Quick command reference

```bash
# ANTs
antsBrainExtraction.sh -d 3 -a t1.nii.gz -e template.nii.gz -m prior.nii.gz -o out_

# AFNI
3dSkullStrip -input t1.nii.gz -prefix brain.nii.gz -push_to_edge -mask_vol

# SynthStrip
mri_synthstrip -i t1.nii.gz -o stripped.nii.gz -m mask.nii.gz

# FSL BET
bet t1.nii.gz brain.nii.gz -m

# SynthMorph (registration)
mri_synthmorph register -o aligned.nii.gz moving.nii.gz fixed.nii.gz
```
