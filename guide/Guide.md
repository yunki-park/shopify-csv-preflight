# CSV Preflight
@ USER GUIDE / PRODUCT VARIANT SKU CHECKS

## Inspect your product CSV before you import it

Run a local check on an edited Shopify product export. This guide takes you from downloading the files to your first check and then through reviewing and rechecking your own file.

## Start with the included examples

Pages 2–3 get you to your first check. Pages 4–5 explain the workflow for your own export. Pages 6–9 explain all 33 diagnostic codes. Page 10 covers scope, troubleshooting and support.

## Three problems to catch before upload

### 1. An SKU edit drops required option values

```
Before   desk-tray,Desk Tray,ML-01-9,Color,
After    desk-tray,Desk Tray,ML-01-9,Color,Clay
```

This excerpt shows handle, title, SKU, option name and option value. Restore Clay from the original export. Shopify documents that omitting the option columns while updating dependent fields such as SKU can remove existing variants. Changing option values can also replace variant IDs.

### 2. Two variants get the same SKU

```
Before   Clay / Small = ML-01-1   Clay / Large = ML-01-1
After    Clay / Small = ML-01-1   Clay / Large = ML-01-2
```

Check the earlier row and confirm the intended SKU against your catalog. The check compares exact SKU strings within this file.

### 3. An extra image points to the wrong product

```
Before   desk-typo   https://example.invalid/tray.png
After    desk-tray   https://example.invalid/tray.png
```

Copy the handle from the product row and place the extra image row with that product. The example URL is illustrative. The checker detects orphaned image rows within the file.

---

# Set up on macOS
@ SETUP / MACOS

## 1. Get the files

Clone the repository with git, or use Code, then Download ZIP on the project page and double-click the downloaded file in Finder. Open the folder and locate preflight.py, guide and examples. Keep their folder structure together.

## 2. Open Terminal and verify Python

Open Terminal via Spotlight. Run the command on the first line. The second line is example output.

```
python3 --version
Python 3.13.5
```

Any Python 3 release at version 3.9 or newer works. If Python is missing or older, open https://www.python.org/downloads/macos/. Choose a stable Python 3 release compatible with your macOS version. Download the macOS installer package, open it and follow the prompts. Open a new Terminal window and repeat the version check.

## 3. Run your first check

Type cd and a space, drag the folder containing preflight.py from Finder into Terminal, then press Return. Run these lines one by one.

```
python3 preflight.py examples/catalog-valid.csv
echo $?
```

Expected result from the checker followed by the shell:

```
{
  "rows": 40,
  "issues": []
}
0
```

Try catalog-invalid.csv in the same command and check the status immediately afterward. It returns 1 and reports 18 findings across 12 records. Both exact JSON outputs are in the examples folder.

---

# Set up on Windows
@ SETUP / WINDOWS POWERSHELL

## 1. Get the files

Clone the repository with git, or use Code, then Download ZIP on the project page. In File Explorer, right-click the downloaded file and choose Extract All. Open the folder that contains preflight.py. Click its address bar, type powershell and press Enter to open PowerShell there.

## 2. Verify or install Python

```
py -3 --version
Python 3.13.5
```

The second line is example output. If the command fails or the version is older than 3.9, visit https://www.python.org/downloads/windows/. Open the Python Install Manager download and follow its installation prompts. Open a new PowerShell window and run py install 3 to install a supported stable Python 3 runtime. Recheck with py -3 --version. If your installation exposes python instead of py, confirm its version with python --version and use python in place of py -3 below.

## 3. Run your first check

Run each command in PowerShell. Run the exit code command immediately after the checker.

```
py -3 preflight.py examples/catalog-valid.csv
$LASTEXITCODE
```

Expected result:

```
{
  "rows": 40,
  "issues": []
}
0
```

Try catalog-invalid.csv next. It returns 1 with 18 findings across 12 records. Compare the output with examples/expected-invalid.json.

---

# Export, edit and check
@ WORKFLOW / BEFORE IMPORT

## 1. Export the products you intend to update

In Shopify admin, open Products, then Export. Choose the selected products, filtered products or another appropriate range. Choose the CSV format for your spreadsheet editor, or Plain CSV for a text editor, then select Export products. Save a dated copy of the untouched export.

## 2. Edit a working copy

For an SKU-only change, preserve the original handles, variant option names and values, and row order. Keep all rows for a product together, including its extra images. Import SKU values into your spreadsheet as text to preserve leading zeros. Save the working copy as comma-delimited UTF-8 CSV with LF line endings. Check the output from the spreadsheet before you import.

## 3. Run the checker

These examples assume your working copy sits next to preflight.py. Quote any file path containing spaces. Confirm the actual file extension if your file manager hides it.

### macOS Terminal

```
python3 preflight.py "sku edit.csv"
echo $?
```

### Windows PowerShell

```
py -3 preflight.py "sku edit.csv"
$LASTEXITCODE
```

To save the output for review, append > findings.json to the checker command. This writes a separate report. Run the exit code command immediately afterward. Check the result even if the output was redirected.

---

# Read, fix and recheck
@ WORKFLOW / BEFORE IMPORT

## Read the output in your terminal

Add --format text before the file name for a plain-English summary with one message per finding and a final CLEAR, REVIEW or NOT CHECKED line. The default JSON suits scripts. Each object in issues is one finding. For example, the invalid sample produces this entry:

```
{
  "code": "duplicate_sku",
  "severity": "warning",
  "line": 3,
  "first_line": 2
}
```

Read it as “The SKU on line 3 repeats the SKU on line 2.” The header is line 1. For quoted records containing line breaks, line points to the physical line where the record starts. A null line applies to the file. The slot field identifies an option number. The rows count includes image rows and records with the wrong field count. An early stop can leave the count at zero or partial.

### Exit codes

0 means the scan completed without a finding that changes the exit status. Review any information messages and orphan-image warnings before upload. 1 means the scan completed with errors or other warnings to review. 2 means the scan could not finish. Fix the reported read, encoding, header or parse problem and rerun.

## Fix the working copy

Use the original export to verify intended values before correcting a flagged cell. For duplicates, review both lines. Save as UTF-8 CSV and rerun the same command. After reviewing findings, compare the working copy against the original to confirm that only intended fields changed.

## Import a small verified batch

In Shopify admin, go to Products, then Import, then Add file. For an intentional update to existing products, review Overwrite products with matching handles carefully. Included blank columns can clear existing values. Select Upload and continue, review the preview, then select Import products when the scope is correct. Review Shopify's confirmation and verify the resulting variants, SKUs and images before a wider import.

---

# File and encoding diagnostics
@ DIAGNOSTICS / 1 OF 4

Examples on pages 6–7 show minimal repro inputs. Byte values are hexadecimal and apply to the file before any spreadsheet conversion. Use a disposable copy for experiments.

### cannot_read

Running the checker on missing.csv when that path does not exist returns this code. Verify the quoted path, extension and permission to read the file.

### file_too_large

A file of 15,000,001 bytes exceeds the limit. Split at product boundaries, keep complete variant and image groups together and copy the header into each file. Review SKU reuse across batches separately.

### utf8_bom

The invalid sample starts with EF BB BF before URL handle. The checker skips the UTF-8 signature. Re-export as UTF-8 if your downstream workflow requires a file without the signature.

### non_lf_newlines

The invalid sample header ends with 0D 0A (CRLF). The checker can read it and reports it as information. Save with LF line endings before upload.

### utf16_encoding

A header beginning FF FE 55 00 (UTF-16LE signature and the U of URL) stops the scan. Open the file using its source encoding and export as CSV UTF-8.

### possible_cp949

A title with the Korean character encoded as B0 A1 in CP949 may trigger this report. Confirm the source encoding in your editor and export as CSV UTF-8.

### invalid_encoding

A file with an isolated FF byte at the end cannot decode as UTF-8 or CP949. Recover from the source export, or open using the confirmed input encoding and re-export as CSV UTF-8.

### nul_character

Example title bytes 54 72 00 61 79 contain an embedded NUL. Re-export from the original source as plain UTF-8 CSV.

---

# Header and record diagnostics
@ DIAGNOSTICS / 2 OF 4

The required header fields are URL handle, Title, SKU, Option1 name and Option1 value. Examples below show the whole record where short and the relevant cells where longer.

### missing_headers

Header: URL handle,Title,sku,Option1 name,Option1 value. Names are case-sensitive, so SKU is reported in columns and hints suggests matching capitalization.

A header such as URL handle;Title;SKU;Option1 name;Option1 value is read as one field. Select comma as the delimiter when you re-export.

### legacy_headers

Header: Handle,Title,Variant SKU,Option1 Name,Option1 Value. The warning shows how each older name was read, such as Handle -> URL handle, and all row checks still run. Shopify says older names stay importable. Re-export rather than renaming by hand.

### legacy_header_conflict

Header suffix: ...,Variant Barcodes,Barcode. Two columns hold one field. Shopify says a file with two barcode columns fails to import. Keep one.

### invalid_headers

Example header suffix: ...,SKU,SKU. A header is repeated or empty. Restore unique, nonempty labels from an untouched export.

### unsupported_option_column

Example extra cell on the header: Option4 name. This checker supports three option slots. Confirm the source format and use a workflow that supports your catalog if it genuinely needs more.

### unpaired_option_headers

Example header suffix: ...,Option1 value,Option2 name. Option2 value is missing. Restore the missing paired header and its original data.

### malformed_csv

Example line: desk-tray,"Desk Tray,ML-01-1,Color,Clay with no closing quote by end of file. Correct the quoted field or re-export with your CSV editor.

### column_count

Invalid sample line 13: short-row,Too few columns. The row contains two fields where the header defines twelve. Restore the field layout, including empty fields, and check quote placement around commas.

### no_data_rows

Example file: URL handle,Title,SKU,Option1 name,Option1 value followed by end of file. Choose a populated product export.

---

# Product and option diagnostics
@ DIAGNOSTICS / 3 OF 4

Line numbers below refer to examples/catalog-invalid.csv. Blank cells are described explicitly for readability.

### missing_handle

Line 5 begins with a blank handle before Cable Wrap. Restore the handle from the source export.

### handle_format

Line 6 uses bad_handle. The checker expects ASCII letters, digits and hyphens. Compare with the original export before changing any handle.

### missing_product_title

Line 7 starts book-sleeve with a blank title on its first product row. Restore the title there. Subsequent variant rows may leave the title blank.

### noncontiguous_handle

Line 10 returns to desk-tray after other products. Restore the original grouping of variant and image rows.

### duplicate_product_heading

Line 3 sets Title to Repeated title on the second desk-tray row. Confirm the rows belong to one product and restore the exported heading layout.

### inconsistent_option_names

Line 3 says Shade where line 2 defines Color. Use the original name or leave the continuation name blank to inherit it.

### incomplete_option

Line 7 has Color and an empty Option1 value. Restore the original value. Each variant row requires its own option values.

### option_slot_gap

Line 8 sets Option3 to Finish / Matte with slot 2 empty. Restore the original slot 2 pair and confirm the option order.

### duplicate_option_name

Line 9 names slots 1 and 2 Color and color. Restore the distinct original option names.

---

# Variant, SKU and image diagnostics
@ DIAGNOSTICS / 4 OF 4

### duplicate_variant

Lines 2 and 3 of the invalid sample both assign Clay to desk-tray with the same remaining option values. Compare both with the export and restore the correct, distinct option combinations.

### case_variant_match

Line 4 uses clay where line 2 uses Clay. Confirm intended casing against the export before editing. Shopify import behavior for this specific collision has not been tested.

### missing_sku

Line 6 has an empty SKU. Confirm whether this is intentional and restore or assign the intended SKU where needed.

### duplicate_sku

Lines 2 and 3 both have ML-01-1. Verify whether reuse is intentional. The checker trims spaces and compares SKU values case-sensitively within the input.

### orphan_image_row

Line 12 uses desk-typo and https://example.invalid/typo.png. Its handle has no matching product row in this input. Restore the correct handle and keep the image with the product. This warning on its own leaves exit code 0.

### image_rows_skipped

Lines 11 and 12 contain handles and product image URLs, while the title and variant fields are blank. The count includes both rows, which the checker omits from variant checks. Verify the handle, order and actual image URL yourself.

### blank_rows

Example line: ,,,, left by a spreadsheet. One warning gives the first line and the count. Delete those rows from your copy.

## Compare the two examples

The clean catalog contains 10 fictional products with four variants each. The deliberately dirty catalog emits 18 distinct diagnostic codes exactly once each. The other 15 codes need different inputs, such as an unreadable path, unsupported encoding or broken header. The samples are for local practice.

---

# Scope and support
@ REFERENCE / FAQ

### Does the checker send data anywhere or change my CSV?

The checker reads the file locally, opens it in read-only mode and writes results to standard output. No store connection or account is required for the checker. Redirecting output creates a separate report file at the path you choose.

### What about large files and encoding?

The checker accepts up to 15,000,000 bytes and reads the file into memory. Check a smaller product batch when needed. Use UTF-8 and LF for Shopify. See pages 6–7 for BOM, non-UTF-8 and delimiter problems.

### Can I use it with other platforms?

It checks Shopify product CSVs for existing-variant SKU edits. Older headers such as Handle and Variant SKU are read with a legacy_headers warning. Other platforms, new product creation, inventory imports and other Shopify CSV types are outside this scope.

### Does a pass guarantee that Shopify will import successfully?

A pass describes the local checks on this input. It cannot compare against a live store, check availability of image URLs, or validate all import rules or dependencies. Testing used the official sample and synthetic inputs. Real store exports and imports and Windows execution were outside the test scope. See Test-Report.pdf for details.

### How can I report a problem or ask for help?

Open an issue on the project page. Include your OS, Python version, the command you ran and the diagnostic code. Share a small synthetic reproduction, never a real store export. The tool is free, open source under the MIT License and provided as is. CSV Preflight is not affiliated with or endorsed by Shopify Inc.

## Official references

Checked 2026-12-06 KST. Shopify Help Center: https://help.shopify.com/en/manual/products/import-export/export-products

CSV format: https://help.shopify.com/en/manual/products/import-export/using-csv

Import: https://help.shopify.com/en/manual/products/import-export/import-products

Python installers: https://www.python.org/downloads/
