# Raw imaging data

All source DICOM folders live here. The pipeline discovers datasets automatically — no hard-coded folder names in code.

## Layout

```text
data/raw/
  public/     # Small public samples (committed to git for reproducibility)
  uw/         # Confidential UW research slices (gitignored; local only)
```

## Adding a dataset

1. Place files under `public/<name>/` (public) or `uw/<name>/` (confidential).
2. Run `python scripts/build_manifest.py` — the folder is picked up automatically.

Preserve the original export nesting when possible; the manifest records full file paths for audit.
