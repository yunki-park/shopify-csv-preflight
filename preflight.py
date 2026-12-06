import argparse
import csv
import io
import json
import re
import sys
from pathlib import Path

VERSION = "1.1.0"

REQUIRED = {"URL handle", "Title", "SKU", "Option1 name", "Option1 value"}
IMAGE_COLUMNS = {"URL handle", "Product image URL", "Image position", "Image alt text"}
IMAGE_ROW_DEFAULTS = {"false", "true", "0"}
VARIANT_COLUMNS = {
    "SKU", "Price", "Compare-at price", "Cost per item", "Variant image URL",
}
# Shopify has used several names for the barcode column and says a file with two of them fails to import.
# Which one a current export uses is unconfirmed, so none is renamed and any two together are a conflict.
BARCODE_COLUMNS = ("Barcode", "Barcodes", "Variant Barcode", "Variant Barcodes")
VARIANT_COLUMNS |= set(BARCODE_COLUMNS)
# Older export headers and their current names. Shopify documents that older column names stay
# importable but publishes no mapping table, so this list is the checker's own correspondence.
LEGACY_NAMES = {
    "Handle": "URL handle", "Body (HTML)": "Description", "Product Category": "Product category",
    "Published": "Published on online store", "Variant SKU": "SKU", "Variant Grams": "Weight value (grams)",
    "Variant Inventory Tracker": "Inventory tracker", "Variant Inventory Qty": "Inventory quantity",
    "Variant Inventory Policy": "Continue selling when out of stock",
    "Variant Fulfillment Service": "Fulfillment service", "Variant Price": "Price",
    "Variant Compare At Price": "Compare-at price", "Variant Requires Shipping": "Requires shipping",
    "Variant Taxable": "Charge tax", "Variant Tax Code": "Tax code", "Image Src": "Product image URL", "Image Position": "Image position",
    "Image Alt Text": "Image alt text", "Gift Card": "Gift card", "SEO Title": "SEO title",
    "SEO Description": "SEO description", "Variant Image": "Variant image URL",
    "Variant Weight Unit": "Weight unit for display",
    **{f"Option{i} {old}": f"Option{i} {old.lower()}" for i in (1, 2, 3) for old in ("Name", "Value")},
}
ENCODING_HINT = "Re-save a copy as CSV UTF-8, then run the check again."
MAX_BYTES = 15_000_000


def header_hints(header, missing):
    hints = []
    if len(header) == 1 and ";" in header[0]:
        hints.append("Export a comma-delimited CSV. This header appears semicolon-delimited.")
    if {name.strip().casefold() for name in header} & {name.casefold() for name in missing}:
        hints.append("Match header capitalization and remove extra spaces.")
    return hints or ["Use the exact column names listed in columns."]


def inspect_catalog(path):
    issues = []

    def flag(code, line=None, severity="error", **detail):
        issues.append(dict(code=code, severity=severity, line=line, **detail))

    with path.open("rb") as source:
        data = source.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        flag("file_too_large", limit=MAX_BYTES)
        return 2, 0, issues

    if data.startswith((b"\xff\xfe\x00\x00", b"\x00\x00\xfe\xff")):
        flag("invalid_encoding", hint=ENCODING_HINT)
        return 2, 0, issues
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        flag("utf16_encoding", hint=ENCODING_HINT)
        return 2, 0, issues
    try:
        content = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        try:
            data.decode("cp949")
        except UnicodeDecodeError:
            flag("invalid_encoding", hint=ENCODING_HINT)
        else:
            flag("possible_cp949", hint=ENCODING_HINT)
        return 2, 0, issues

    if data.startswith(b"\xef\xbb\xbf"):
        flag("utf8_bom", severity="info")
    if "\r" in content:
        flag("non_lf_newlines", severity="info")
    if "\x00" in content:
        flag("nul_character")
        return 2, 0, issues
    if not content.strip():
        flag("no_data_rows")
        return 2, 0, issues

    csv.field_size_limit(MAX_BYTES)
    reader = csv.reader(io.StringIO(content, newline=""), strict=True)
    rows = 0
    handles = {}
    variants = {}
    folded_variants = {}
    skus = {}
    repeated_headings = set()
    image_rows = 0
    pending_image_rows = []
    previous = None
    blank_rows = []

    line = 1
    try:
        header = next(reader, [])
        legacy = {name: LEGACY_NAMES[name] for name in header if name in LEGACY_NAMES}
        mapped = [LEGACY_NAMES.get(name, name) for name in header]
        barcodes = [name for name in header if name in BARCODE_COLUMNS]
        clashes = [
            original for original, name in zip(header, mapped)
            if mapped.count(name) > 1 and (original in legacy or name in legacy.values())
        ]
        if len(barcodes) > 1 or clashes:
            flag("legacy_header_conflict", 1, columns=barcodes if len(barcodes) > 1 else clashes)
            return 2, 0, issues
        if legacy:
            flag("legacy_headers", 1, "warning", columns=legacy)
            header = mapped
        missing = sorted(REQUIRED - set(header))
        if missing:
            flag("missing_headers", 1, columns=missing, hints=header_hints(header, missing))
        if len(header) != len(set(header)) or "" in header:
            flag("invalid_headers", 1)
        if any(re.match(r"Option(?:[4-9]|[1-9]\d+) ", col, re.I) for col in header):
            flag("unsupported_option_column", 1)
        for slot in (2, 3):
            if (f"Option{slot} name" in header) != (f"Option{slot} value" in header):
                flag("unpaired_option_headers", 1, slot=slot)
        if any(issue["severity"] == "error" for issue in issues):
            return 2, 0, issues

        while True:
            line = reader.line_num + 1
            fields = next(reader, None)
            if fields is None:
                break
            if not fields:
                continue
            if not "".join(fields).strip():
                blank_rows.append(line)
                continue
            rows += 1
            if len(fields) != len(header):
                flag("column_count", line)
                continue
            row = dict(zip(header, fields))
            handle = row["URL handle"].strip()
            sku = row["SKU"].strip()
            names = tuple(row.get(f"Option{i} name", "").strip() for i in (1, 2, 3))
            values = tuple(row.get(f"Option{i} value", "").strip() for i in (1, 2, 3))

            if not handle:
                flag("missing_handle", line)
            else:
                if not re.fullmatch(r"[A-Za-z0-9-]+", handle):
                    flag("handle_format", line, "warning")
                key = handle.lower()
                if (
                    row.get("Product image URL", "").strip()
                    and not row["Title"].strip()
                    and not any(names)
                    and not any(values)
                    and all(
                        column in IMAGE_COLUMNS
                        or not value.strip()
                        or (column not in VARIANT_COLUMNS and value.strip().casefold() in IMAGE_ROW_DEFAULTS)
                        for column, value in row.items()
                    )
                ):
                    image_rows += 1
                    if key in handles:
                        if key != previous:
                            flag("noncontiguous_handle", line)
                        previous = key
                    else:
                        pending_image_rows.append((key, line))
                    continue
                if key not in handles:
                    handles[key] = names
                    if not row["Title"].strip():
                        flag("missing_product_title", line)
                else:
                    if key != previous:
                        flag("noncontiguous_handle", line)
                    if row["Title"].strip() and key not in repeated_headings:
                        flag("duplicate_product_heading", line, "warning")
                        repeated_headings.add(key)
                    if any(name and name != original for name, original in zip(names, handles[key])):
                        flag("inconsistent_option_names", line)
                    names = handles[key]
                previous = key

                if values[0]:
                    variant = (key, values)
                    if variant in variants:
                        flag("duplicate_variant", line, first_line=variants[variant])
                    else:
                        variants[variant] = line
                        folded = (key, tuple(value.casefold() for value in values))
                        if folded in folded_variants:
                            flag("case_variant_match", line, "warning", first_line=folded_variants[folded])
                        else:
                            folded_variants[folded] = line

            if not sku:
                flag("missing_sku", line, "warning")
            elif sku in skus:
                flag("duplicate_sku", line, "warning", first_line=skus[sku])
            else:
                skus[sku] = line

            for slot, (name, value) in enumerate(zip(names, values), 1):
                if bool(name) != bool(value) or (slot == 1 and not value):
                    flag("incomplete_option", line, slot=slot)
            if (names[2] or values[2]) and not (names[1] and values[1]):
                flag("option_slot_gap", line)
            active_names = [name.casefold() for name in names if name]
            if len(active_names) != len(set(active_names)):
                flag("duplicate_option_name", line)
    except csv.Error:
        flag("malformed_csv", line)
        return 2, rows, issues

    if not rows:
        flag("no_data_rows")
        return 2, rows, issues
    if blank_rows:
        flag("blank_rows", blank_rows[0], "warning", count=len(blank_rows))
    for key, line in pending_image_rows:
        if key not in handles:
            flag("orphan_image_row", line, "warning")
    if image_rows:
        flag("image_rows_skipped", severity="info", count=image_rows)
    return int(any(
        issue["severity"] != "info" and issue["code"] != "orphan_image_row" for issue in issues
    )), rows, issues


MESSAGES = {
    "cannot_read": "Could not open the file. Check the path (quote it if it has spaces) and permissions.",
    "file_too_large": "File is over 15,000,000 bytes. Split it by complete product groups, header in each.",
    "utf8_bom": "UTF-8 signature (BOM) found and skipped.",
    "non_lf_newlines": "CR or CRLF line endings found. Shopify recommends LF; the check continued.",
    "utf16_encoding": "File is UTF-16. Re-save a copy as CSV UTF-8.",
    "possible_cp949": "File looks like CP949 (Korean ANSI). Re-save a copy as CSV UTF-8.",
    "invalid_encoding": "File is not valid UTF-8. Re-save a copy as CSV UTF-8.",
    "nul_character": "File contains a NUL character. Re-export it as a UTF-8 text CSV.",
    "missing_headers": "Required column names are missing. See columns and hints.",
    "invalid_headers": "A column header is blank or repeated.",
    "legacy_headers": "Older column names were read as shown in columns (the checker's own reading; Shopify "
                      "publishes no mapping). Re-export instead of renaming columns by hand.",
    "legacy_header_conflict": "Two columns hold the same field under different names (see columns). Keep one.",
    "unsupported_option_column": "Only option slots 1 to 3 are supported.",
    "unpaired_option_headers": "An option slot has a name column without a value column, or the reverse.",
    "malformed_csv": "Quoting is broken near this line. Check quotes and delimiters.",
    "column_count": "This row has more or fewer fields than the header.",
    "no_data_rows": "No data rows found.",
    "blank_rows": "Rows with only separators were skipped (count). Delete them from your copy.",
    "missing_handle": "URL handle is blank. Restore the original handle.",
    "handle_format": "Handle has characters other than ASCII letters, digits or hyphens. Compare with the export.",
    "missing_product_title": "First row of a product has no Title.",
    "noncontiguous_handle": "This product's rows are split up. Keep a product's rows together.",
    "duplicate_product_heading": "A later row of this product repeats a Title. Check it belongs to one product.",
    "inconsistent_option_names": "Option name differs from the product's first row.",
    "incomplete_option": "Option name or value is missing in the slot shown.",
    "option_slot_gap": "Option 3 is used while option 2 is incomplete.",
    "duplicate_option_name": "Two option slots use the same name.",
    "duplicate_variant": "Same handle and option values as an earlier row.",
    "case_variant_match": "Option values match an earlier row except for letter case.",
    "missing_sku": "SKU is blank. Check that this is intended.",
    "duplicate_sku": "SKU appears earlier in the file. Check that reuse is intended.",
    "orphan_image_row": "Image row's handle has no product row in this file. Does not affect the exit code.",
    "image_rows_skipped": "Image-only rows were skipped by the variant checks (count).",
}
RESULTS = {
    0: "Result: CLEAR (exit 0). Still keep a backup and import a copy.",
    1: "Result: REVIEW (exit 1). Check each finding against your original export.",
    2: "Result: NOT CHECKED (exit 2). Fix the ERROR finding and run again.",
}


def text_report(rows, issues, status):
    counts = {kind: sum(issue["severity"] == kind for issue in issues) for kind in ("error", "warning", "info")}
    lines = [
        f"CSV Preflight {VERSION}",
        f"{'Check stopped' if status == 2 else f'{rows} rows checked'}: {counts['error']} error{'s' * (counts['error'] != 1)}, "
        f"{counts['warning']} warning{'s' * (counts['warning'] != 1)}, {counts['info']} info",
        "",
    ]
    for issue in issues:
        where = f"line {issue['line']}" if issue["line"] else "file"
        lines.append(f"{where}  {issue['severity'].upper()}  {issue['code']}")
        lines.append(f"    {MESSAGES[issue['code']]}")
        extra = []
        if "first_line" in issue:
            extra.append(f"first seen on line {issue['first_line']}")
        if "slot" in issue:
            extra.append(f"option slot {issue['slot']}")
        if "count" in issue:
            extra.append(f"count {issue['count']}")
        if "columns" in issue:
            columns = issue["columns"]
            extra.append("columns " + ", ".join(
                f"{old} -> {new}" for old, new in columns.items()) if isinstance(columns, dict)
                else "columns " + ", ".join(columns))
        extra.extend(issue.get("hints", []))
        if "hint" in issue:
            extra.append(issue["hint"])
        lines.extend(f"    {item}" for item in extra)
    if not issues:
        lines.append("No findings.")
    lines += ["", RESULTS[status]]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(
        prog="preflight.py",
        description="Read-only local check of a Shopify product CSV before import. The file is never changed "
                    "and nothing is sent over the network.",
        epilog="Examples:  python3 preflight.py --format text examples/catalog-valid.csv   (macOS)\n"
               "           py -3 preflight.py --format text \"C:\\path\\to\\products.csv\"   (Windows)\n"
               "Exit codes: 0 clear, 1 review findings, 2 file could not be checked.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("csv_file", type=Path, help="path to the product CSV (quote it if it has spaces)")
    parser.add_argument("--format", choices=("json", "text"), default="json",
                        help="json (default, for scripts) or text (readable summary)")
    parser.add_argument("--version", action="version", version=f"CSV Preflight {VERSION}")
    if len(sys.argv) == 1:
        parser.print_help()
        return 2
    args = parser.parse_args()
    try:
        sys.stdout.reconfigure(errors="backslashreplace")
    except (AttributeError, ValueError):
        pass
    try:
        status, rows, issues = inspect_catalog(args.csv_file)
    except OSError:
        status, rows, issues = 2, 0, [dict(code="cannot_read", severity="error", line=None)]
    if args.format == "text":
        print(text_report(rows, issues, status))
    else:
        print(json.dumps(dict(rows=rows, issues=issues), indent=2))
    return status


if __name__ == "__main__":
    raise SystemExit(main())
