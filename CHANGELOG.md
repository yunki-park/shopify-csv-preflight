# Changelog

## Unreleased

- Published as open source under the MIT License. The guide now describes downloading from the repository.
- The test for Shopify's official product template is skipped unless you download the file yourself (see `fixtures/README.md`).
- Added GitHub Actions tests on Ubuntu, Windows and macOS with Python 3.9 and 3.12.
- No change to the checker's behaviour.

## 1.1.0 (2026-12-06)

- Older Shopify export headers (`Handle`, `Variant SKU`, `Option1 Name`, `Image Src` and others) are now read with a `legacy_headers` warning that shows how each older name was interpreted. Previously they stopped the check. Two columns for the same field (for example `Handle` and `URL handle`, or two barcode columns) report `legacy_header_conflict`.
- Rows containing only separators are skipped and reported once as `blank_rows` instead of producing several findings per row.
- New `--format text` option prints a readable summary; JSON stays default.
- New `--version` option. Running with no file prints usage and examples.
- Added regression tests with three synthetic store-export-like catalogs (market and metafield columns, three options, several images, older headers).

## 1.0.0 (2026-12-05)

- First release: 30 diagnostic codes, JSON output, two example catalogs.
