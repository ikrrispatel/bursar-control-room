# Reference and Dependency License Review

## External references

- Temporal: MIT, according to the upstream `LICENSE`; architecture ideas only, no code copied.
- ERPNext: GPL-3.0, according to the upstream repository metadata; keep as a separately deployed API/service reference and do not embed source.
- Odoo: LGPL-3.0, according to the upstream `LICENSE`; keep as a separately deployed API/service reference and do not embed source.
- Docling: MIT, according to upstream package metadata and source SPDX headers; use the already-declared package dependency, no source copied.
- EasyOCR: requires exact upstream license review before any reuse; no code/assets copied in this change.
- Tally.Py: requires exact upstream repository/license verification before any reuse; no code copied in this change.
- Public evaluation corpus: Zenodo record `10.5281/zenodo.6371710`, CC BY 4.0, 813 Portuguese invoice/receipt images with field annotations. Evaluation uses a temporary `/tmp` copy; the dataset is not redistributed in this repository. Attribution and source URL are recorded in the evaluation report.

## Repository dependencies

- `uv.lock` is the source of truth for resolved versions; installation completed from the lock on Python 3.13.
- No dependency is vendored into the repository.
- Existing MIT repository license, original authorship, branding, sample documents, and attribution remain preserved.
- Any future ERPNext/Odoo integration must remain process/network separated and document the external service license independently.
