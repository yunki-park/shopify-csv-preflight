# Reading CSV Preflight results

Run with `--format text` for a readable summary, or leave the default JSON for scripts. Both formats carry the same findings and exit code.

`rows` counts scanned records, including image-only rows. The `line` of a finding is the physical line where the record starts, counting the header as line 1. File-wide findings use `null`. `first_line` points to the earlier record, and `slot` refers to option 1, 2 or 3.

Exit code 0 can include informational findings and orphan image warnings. Code 1 means other warnings or errors need review before import. Code 2 means the file could not be fully checked. The checker reads the input without changing it. Make edits to a copy and keep a backup.

| Code | Meaning and next step |
| --- | --- |
| `cannot_read` | Recheck the file path and permissions. |
| `file_too_large` | Keep the file at or below 15,000,000 bytes. Split by complete product groups and keep the header in each file. |
| `utf8_bom` | The checker skipped an optional UTF-8 signature. |
| `non_lf_newlines` | The checker read CR or CRLF. The platform documentation recommends LF for imports. |
| `utf16_encoding` | A UTF-16 signature was found. Re-save a copy as CSV UTF-8. |
| `possible_cp949` | The file could be read as CP949. Re-export a copy as CSV UTF-8. |
| `invalid_encoding` | The input isn't valid UTF-8. Re-save a copy as CSV UTF-8. |
| `nul_character` | The file contains a NUL character. Re-export the source as a text CSV in UTF-8. |
| `missing_headers` | Restore the exact names in `columns` and follow `hints`. |
| `invalid_headers` | Each column needs a unique, nonempty header. |
| `legacy_headers` | Warning. The file uses older column names such as `Handle` or `Variant SKU`. `columns` shows how each was read (older name -> name used by the checker), and every other check still ran. Shopify's CSV help says older column names remain importable but doesn't publish a mapping table, so this reading is the checker's own. Don't rename columns by hand from it, because some older columns also used different value formats. Re-export from Shopify to get current names. |
| `legacy_header_conflict` | Two columns hold the same field under different names, for example `Handle` and `URL handle`, or two barcode columns such as `Barcode` and `Variant Barcodes`. Shopify says a file with two barcode columns fails to import. `columns` lists the clashing headers. Keep one and check the values it holds. |
| `unsupported_option_column` | The checker supports option slots 1 through 3. |
| `unpaired_option_headers` | Restore both the name and value columns in the indicated slot. |
| `malformed_csv` | Check delimiters and quoted fields near the reported line. Re-export as CSV if needed. |
| `column_count` | The row has more or fewer fields than the header. Check separators and quoted commas. |
| `no_data_rows` | Select a CSV containing a header and at least one nonblank record. |
| `blank_rows` | Warning. `count` rows contained only separators or spaces (often left by a spreadsheet). `line` is the first one. They were skipped; delete them from your copy before import. |
| `missing_handle` | Restore the original product URL handle on the row. |
| `handle_format` | The handle contains characters outside ASCII letters, digits, or hyphens. Compare it with your original export before editing. |
| `missing_product_title` | Restore the title on the first product row. Later variant rows may leave it blank. |
| `noncontiguous_handle` | Keep a product's variant and image rows together and preserve their order. |
| `duplicate_product_heading` | A later row repeats a product heading. Check that the handle belongs to one product. Reported once per handle. |
| `inconsistent_option_names` | An explicit name differs from the first product row. Restore the original name or leave the name blank on the later row to inherit it. |
| `incomplete_option` | Check the existing name and value for the indicated slot. Later rows inherit names, and each variant needs its own values. |
| `option_slot_gap` | Slot 3 has data while slot 2 is incomplete. Compare the slot order with the original export. |
| `duplicate_option_name` | Multiple slots use the same option name. Check the source product before changing its option columns. |
| `duplicate_variant` | Two rows have the same product handle and exact option values. Compare both lines with the original export. |
| `case_variant_match` | Two option combinations differ only in letter case. Confirm that this is intentional. Import behavior is unknown. |
| `missing_sku` | The SKU is blank. Check whether that is intentional. |
| `duplicate_sku` | The same SKU appears earlier in the file. Confirm whether reuse is intentional. |
| `orphan_image_row` | The image row's handle has no matching product row in this file. Check the handle against the original export. This warning does not affect the exit code. |
| `image_rows_skipped` | `count` rows contained a handle and product image information, with blank product title and variant fields used for detection. Other fields can contain defaults such as `FALSE` or `0`. These rows were omitted from variant checks. |
