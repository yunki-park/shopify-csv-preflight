# CSV Preflight

A read-only, local check for Shopify product CSVs before you import them. It is aimed at one job: editing SKUs (or other variant fields) of **existing** products in an export, then importing the file back without accidentally deleting or duplicating variants.

One Python file, standard library only, Python 3.9+. No account, no network, no install step.

> Not affiliated with or endorsed by Shopify Inc. "Shopify" is used only to describe the file format this tool reads.

## What it catches

Shopify's CSV import treats some columns as a group. If an SKU edit arrives without the option name and value columns, or with option values changed, Shopify can create a default variant, remove existing variants or replace variant IDs. Spreadsheets also introduce quieter problems. CSV Preflight reports, with the exact line number:

- **Option problems** – missing option names or values, option names that change between rows, a gap between option slots, the same option name used twice.
- **Duplicates** – two rows with the same handle and option values, combinations that differ only in letter case, SKUs reused within the file.
- **Row grouping** – a product's rows split apart in the file, a repeated product title on a later row, image rows whose handle has no product.
- **Headers** – missing required columns (with hints for spacing, capitalisation and semicolon delimiters), duplicate or empty headers, unpaired option columns, older export names such as `Handle` / `Variant SKU` (read and mapped, with a warning), two columns for the same field.
- **File format** – non-UTF-8 encodings (UTF-16, CP949, Windows-1252), NUL bytes, malformed quoting, rows with the wrong number of fields, blank rows, CRLF line endings, a UTF-8 BOM, files over 15,000,000 bytes.

All 33 diagnostic codes, with a suggested next step for each, are in **[DIAGNOSTICS.md](DIAGNOSTICS.md)**. A 10-page printable walkthrough is in [guide/Guide.pdf](guide/Guide.pdf) (source: [guide/Guide.md](guide/Guide.md)).

## Install

Install Python 3.9 or newer from <https://www.python.org/downloads/> if you don't have it. Then clone the repository or download it as a ZIP and extract it. Nothing else is required.

```sh
git clone https://github.com/yunki-park/shopify-csv-preflight.git
cd shopify-csv-preflight
```

## Usage

Run the checker from the folder that contains `preflight.py`. Quote paths that contain spaces.

| OS | Command |
| --- | --- |
| macOS / Linux | `python3 preflight.py --format text "products_export.csv"` |
| Windows (PowerShell) | `py -3 preflight.py --format text "C:\path\to\products_export.csv"` |

If Windows has no `py` launcher, use `python` after checking that `python --version` reports 3.9 or newer.

- `--format text` prints a readable summary that ends with `CLEAR`, `REVIEW` or `NOT CHECKED`.
- The default output is JSON for scripts: `{"rows": N, "issues": [...]}`. Each issue has `code`, `severity` (`error`, `warning`, `info`) and `line` (the physical line where the record starts, header = line 1; `null` for file-wide findings). Some issues add `first_line`, `slot`, `count`, `columns` or `hints`.
- `--version` prints the version. Running with no arguments prints usage.

Exit codes:

| Code | Meaning |
| --- | --- |
| `0` | Check finished with nothing to review (info messages and orphan image warnings may still appear). |
| `1` | Check finished with errors or warnings to review. |
| `2` | The file could not be checked fully (unreadable, wrong encoding, broken header, parse error). |

Try the included examples first:

```sh
python3 preflight.py examples/catalog-valid.csv      # 40 rows, no issues, exit 0
python3 preflight.py examples/catalog-invalid.csv    # 12 rows, 18 findings, exit 1
```

The exact JSON for both is in [examples/expected-valid.json](examples/expected-valid.json) and [examples/expected-invalid.json](examples/expected-invalid.json).

### Example output

```text
$ python3 preflight.py --format text examples/catalog-invalid.csv
CSV Preflight 1.1.0
12 rows checked: 9 errors, 6 warnings, 3 info

file  INFO  utf8_bom
    UTF-8 signature (BOM) found and skipped.
file  INFO  non_lf_newlines
    CR or CRLF line endings found. Shopify recommends LF; the check continued.
line 3  WARNING  duplicate_product_heading
    A later row of this product repeats a Title. Check it belongs to one product.
line 3  ERROR  inconsistent_option_names
    Option name differs from the product's first row.
line 3  ERROR  duplicate_variant
    Same handle and option values as an earlier row.
    first seen on line 2
...
Result: REVIEW (exit 1). Check each finding against your original export.
```

## Your data stays where it is

- The checker opens the CSV read-only and never writes to it. Results go to standard output only.
- It makes no network connections and does not talk to any store or API. Everything runs on your machine.
- It reads the whole file into memory (up to the 15,000,000-byte limit).

Keep an untouched copy of your original export anyway, and import a small batch first.

## Limitations

- **Not verified against real store imports.** The rules come from Shopify's public help pages (checked 2026-12-06) and were tested on synthetic catalogs and Shopify's public sample template. Nobody has yet confirmed against a live store that every finding matches what the importer does. A clean result does not guarantee a successful import or that store data is preserved.
- **Windows has not been tested on a real machine.** CI no longer runs on Windows (see below), and the PowerShell instructions have not been followed end to end by a person.
- Duplicate SKUs are only detected within the file, not against your store.
- Out of scope: creating new products, image URL availability, prices, inventory, other Shopify CSV types (customers, orders, inventory) and other platforms.
- The mapping from older column names (`Handle`, `Variant SKU`, …) to current ones is this tool's own; Shopify does not publish one.
- How the importer treats option values that differ only in letter case is unknown, so that is reported as a warning.

## Development

Tests use only the standard library:

```sh
python3 -B -m unittest -v          # macOS / Linux
py -3 -B -m unittest -v            # Windows
```

One test runs against Shopify's official product template, which is not included in this repository. It is skipped unless you download the file; see [fixtures/README.md](fixtures/README.md).

CI runs the suite on Linux (Ubuntu) only, with Python 3.9 and 3.12 ([.github/workflows/test.yml](.github/workflows/test.yml)). Windows and macOS are not tested automatically; the suite last passed on both in [the CI run of 2026-12-06](https://github.com/yunki-park/shopify-csv-preflight/actions/runs/47665532276).

Other scripts:

- `python3 make_fixtures.py` regenerates the synthetic store-export-like catalogs in `fixtures/` (all data fictional).
- `python3 build_guide.py` rebuilds `guide/Guide.pdf` and `guide/Test-Report.pdf` from the Markdown in `guide/`. It needs `pip install reportlab==4.4.10` (build only; the checker itself has no dependencies). Output is byte-for-byte reproducible.

`experiments/handle-diff/` holds an unrelated, unfinished experiment that compares an import file against a store export to spot changed handles. It is not part of the checker; read its [README](experiments/handle-diff/README.md) before using it.

## Contributing

Bug reports and pull requests are welcome.

- **Never attach a real store export.** Reduce the problem to a few synthetic rows (fictional handles, titles and SKUs) that reproduce it.
- For a false positive or a missed problem, include the command, the output, your OS and Python version, and ideally a link to the Shopify help page that describes the expected behaviour.
- Keep the checker dependency-free and read-only. A new diagnostic code needs a message in `preflight.py`, a row in `DIAGNOSTICS.md` and a test (`test_every_code_has_text_message` enforces the first two).
- Run the test suite before opening a pull request.

## License

[MIT](LICENSE). Changes are listed in [CHANGELOG.md](CHANGELOG.md).
