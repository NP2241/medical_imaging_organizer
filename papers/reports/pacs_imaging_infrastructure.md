# PACS & Clinical Imaging Infrastructure — Research Notes

**Source:** [Radsource — What is a PACS Server?](https://radsource.us/what-is-a-pacs-server/)

**Relevance to this project:** Explains where DICOM often *originates* in clinical radiology before research exports. Helps frame UW data-access questions (share vs. PACS export vs. organized research copy) and why our pipeline starts at **files on disk**, not live PACS query.

---

## PACS in one sentence

**Picture Archiving and Communication System** — central server that stores, indexes, and distributes medical images (X-ray, CT, MR, US, etc.) across a healthcare network with access control and EHR integration.

---

## Core functions (maps to our gaps)

| PACS function | Our prototype analog |
| --- | --- |
| Store & organize images for fast retrieval | Symlink layout + SQLite/CSV manifests |
| Distribute to authorized users | N/A — we assume researcher already has files |
| Security / HIPAA compliance | Not implemented — PHI/de-id QA is a known gap |
| EHR integration | Not in scope — we use DICOM headers only |

---

## Deployment models

- **On-premise:** Local storage, full IT control, high upfront cost, limited elastic scale.
- **Cloud:** Scalable, remote access, subscription + bandwidth dependency.
- **Hybrid:** Critical data on-site, cloud backup and multi-site access.

**Implication for UW:** Real data may arrive as PACS export, research NAS, or de-identified dump — folder nesting may not match PACS logical study/series view. Phase 1 “data slice” in [proposal.md](./proposal.md) validates actual layout.

---

## Trends called out

- **AI in PACS** — automated triage/analysis (different from our metadata classifier; we are not diagnostic AI).
- **Interoperability** — DICOM, HL7/FHIR bridges to EHR; relevant if we ever ingest study orders or reports alongside images.
- **Analytics** on imaging metadata — operational insight; philosophically aligned with manifest-first inventory.

---

## Practical takeaways

1. **We are downstream of PACS** — organizing research copies, not replacing clinical archive.
2. **DICOM UIDs** (PatientID, StudyInstanceUID, SeriesInstanceUID) are the stable keys whether data comes from PACS export or scanner — our grouping model is correct.
3. **Access planning** — ask UW how slices are delivered (VPN share, USB, IRB-approved export); affects symlink vs. copy and whether header-only passes are enough on a laptop.
4. **Compliance** — any production use needs de-id verification beyond what the POC does today.
