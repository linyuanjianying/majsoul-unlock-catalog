# Public Unlock Catalog

This repository serves the versioned unlock catalog consumed by the private Android module. The current catalog uses schema 2, AES-256-GCM and the lyjy-catalog-v1 key identifier; it contains no account allowlist, signing key, or application source.

Runtime endpoints:

- `https://raw.githubusercontent.com/linyuanjianying/majsoul-unlock-catalog/main/catalog/manifest.json`
- `https://raw.githubusercontent.com/linyuanjianying/majsoul-unlock-catalog/main/catalog/unlock-data.json`

The daily GitHub Actions workflow checks the public source `Avenshy/MajsoulMax` at `config/max_data.yaml` (UTC 04:17 / Beijing 12:17). It validates the fixed catalog sections and numeric IDs, updates the version and SHA-256 only when content changes, and commits only the two catalog JSON files. The workflow merges additions only, retaining the extended 528-skin baseline. It requires MAJMAX_CATALOG_KEY_HEX in Actions secrets. Legacy schema 1 clients must upgrade. Earlier public revisions remain in Git history.
