import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from preflight import MAX_BYTES

ROOT = Path(__file__).resolve().parent
HEADER = "URL handle,Title,SKU,Option1 name,Option1 value"
ROW = "mug,Mug,M-1,Color,Red"
GOOD = f"{HEADER}\n{ROW}\n"


class PreflightTest(unittest.TestCase):
    def run_case(self, data, status, rows, codes):
        with tempfile.TemporaryDirectory(prefix="CSV preflight ") as folder:
            path = Path(folder) / "test file.csv"
            if data is not None:
                path.write_bytes(data.encode() if isinstance(data, str) else data)
            before = path.read_bytes() if path.exists() else None
            result = subprocess.run(
                [sys.executable, str(ROOT / "preflight.py"), str(path)],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertEqual(result.returncode, status, result.stderr or result.stdout)
            self.assertEqual(result.stderr, "")
            report = json.loads(result.stdout)
            self.assertEqual(report["rows"], rows)
            self.assertEqual([issue["code"] for issue in report["issues"]], codes)
            self.assertEqual(path.read_bytes() if path.exists() else None, before)
            return report["issues"]

    def test_standard(self):
        self.run_case(GOOD, 0, 1, [])

    @unittest.skipUnless((ROOT / "fixtures" / "product_template.csv").exists(),
                         "official Shopify template not downloaded; see fixtures/README.md")
    def test_official_product_template(self):
        template = ROOT / "fixtures" / "product_template.csv"
        issues = self.run_case(template.read_bytes(), 0, 16, ["non_lf_newlines"])
        self.assertEqual(issues[0]["severity"], "info")

    def test_continuation(self):
        self.run_case(GOOD + "mug,,M-2,,Blue\n", 0, 2, [])

    def test_option_names_do_not_cross_products(self):
        self.run_case(GOOD + "cup,Cup,C-1,,Blue\n", 1, 2, ["incomplete_option"])

    def test_first_variant_names_are_required(self):
        self.run_case(GOOD.replace("Color", "") + "mug,,M-2,Color,Blue\n",
                      1, 2, ["incomplete_option", "inconsistent_option_names", "incomplete_option"])

    def test_image_rows(self):
        csv = (f"{HEADER},Product image URL,Image position,Image alt text\n"
               f"{ROW},https://example.com/red.png,1,Red mug\n"
               "mug,,,,,https://example.com/side.png,2,Side view\n"
               "mug,,M-2,,Blue,,,\n")
        issues = self.run_case(csv, 0, 3, ["image_rows_skipped"])
        self.assertEqual(issues[0]["count"], 1)

    def test_image_url_does_not_hide_incomplete_variant(self):
        csv = (f"{HEADER},Product image URL,Price\n"
               f"{ROW},,12.99\n"
               "mug,,,,,https://example.com/side.png,12.99\n")
        self.run_case(csv, 1, 2, ["missing_sku", "incomplete_option"])

    def test_image_row_with_metadata_defaults(self):
        csv = (f"{HEADER},Product image URL,Price,Gift card,Published on online store,Inventory quantity\n"
               f"{ROW},,12.99,FALSE,TRUE,5\n"
               'mug,,,,,https://example.com/side.png,,FALSE,"",0\n')
        issues = self.run_case(csv, 0, 2, ["image_rows_skipped"])
        self.assertEqual(issues[0]["count"], 1)

    def test_orphan_image_row_warns_without_affecting_exit_status(self):
        csv = (f"{HEADER},Product image URL\n"
               "MUG,,,,,https://example.com/front.png\n"
               f"{ROW},\n"
               "cup,,,,,https://example.com/orphan.png\n"
               "mug,,M-2,,Blue,\n")
        issues = self.run_case(csv, 0, 4, ["orphan_image_row", "image_rows_skipped"])
        self.assertEqual(issues[0], {"code": "orphan_image_row", "severity": "warning", "line": 4})
        self.assertEqual(issues[1]["count"], 2)

    def test_multiline_quoted(self):
        self.run_case(f'{HEADER}\nmug,"Red,\nlarge",M-1,Color,Red\n', 0, 1, [])

    def test_bom(self):
        self.run_case(GOOD.encode("utf-8-sig"), 0, 1, ["utf8_bom"])

    def test_crlf(self):
        self.run_case(GOOD.replace("\n", "\r\n"), 0, 1, ["non_lf_newlines"])

    def test_cr(self):
        self.run_case(GOOD.replace("\n", "\r"), 0, 1, ["non_lf_newlines"])

    def test_no_final_newline(self):
        self.run_case(GOOD.rstrip(), 0, 1, [])

    def test_cp949(self):
        self.run_case(GOOD.replace("Mug", "머그").encode("cp949"), 2, 0, ["possible_cp949"])

    def test_undecodable(self):
        issues = self.run_case(b"\xff", 2, 0, ["invalid_encoding"])
        self.assertIn("CSV UTF-8", issues[0]["hint"])

    def test_windows_1252(self):
        issues = self.run_case(GOOD.replace("Mug", "Café Mañana").encode("cp1252"),
                               2, 0, ["invalid_encoding"])
        self.assertIn("CSV UTF-8", issues[0]["hint"])

    def test_utf16_boms(self):
        for bom, encoding in [(b"\xff\xfe", "utf-16-le"), (b"\xfe\xff", "utf-16-be")]:
            with self.subTest(encoding=encoding):
                issues = self.run_case(bom + GOOD.encode(encoding), 2, 0, ["utf16_encoding"])
                self.assertIn("CSV UTF-8", issues[0]["hint"])

    def test_nul(self):
        self.run_case(GOOD + "\0", 2, 0, ["nul_character"])

    def test_legacy_headers_are_mapped_with_warning(self):
        legacy = "Handle,Title,Variant SKU,Option1 Name,Option1 Value,Image Src"
        issues = self.run_case(f"{legacy}\nmug,Mug,M-1,Color,Red,\nmug,,M-2,,Blue,\n", 1, 2, ["legacy_headers"])
        self.assertEqual(issues[0]["severity"], "warning")
        self.assertEqual(issues[0]["columns"], {
            "Handle": "URL handle", "Variant SKU": "SKU", "Option1 Name": "Option1 name",
            "Option1 Value": "Option1 value", "Image Src": "Product image URL",
        })

    def test_legacy_headers_still_run_row_checks(self):
        legacy = "Handle,Title,Variant SKU,Option1 Name,Option1 Value"
        self.run_case(f"{legacy}\nmug,Mug,M-1,Color,Red\nmug,,M-2,,Red\n",
                      1, 2, ["legacy_headers", "duplicate_variant"])

    def test_legacy_and_current_name_conflict(self):
        issues = self.run_case(f"Handle,{HEADER}\nmug,{ROW}\n", 2, 0, ["legacy_header_conflict"])
        self.assertEqual(issues[0]["columns"], ["Handle", "URL handle"])

    def test_conflict_does_not_report_bogus_missing_headers(self):
        legacy = "Handle,Title,Variant SKU,Option1 Name,Option1 Value,Variant Price,Price"
        issues = self.run_case(f"{legacy}\nmug,Mug,M-1,Color,Red,1,1\n", 2, 0, ["legacy_header_conflict"])
        self.assertEqual(issues[0]["columns"], ["Variant Price", "Price"])

    def test_two_barcode_columns_conflict(self):
        for pair in [("Variant Barcodes", "Barcode"), ("Variant Barcodes", "Barcodes"),
                     ("Variant Barcode", "Barcode")]:
            with self.subTest(pair=pair):
                issues = self.run_case(f"{HEADER},{pair[0]},{pair[1]}\n{ROW},1,2\n",
                                       2, 0, ["legacy_header_conflict"])
                self.assertEqual(issues[0]["columns"], list(pair))

    def test_single_barcode_column_names_are_not_flagged(self):
        for name in ("Barcode", "Barcodes", "Variant Barcode", "Variant Barcodes"):
            with self.subTest(name=name):
                self.run_case(f"{HEADER},{name}\n{ROW},123\n", 0, 1, [])

    def test_missing_header(self):
        issues = self.run_case(GOOD.replace("SKU", "Variant Sku"), 2, 0, ["missing_headers"])
        self.assertEqual(issues[0]["columns"], ["SKU"])

    def test_blank_rows_are_reported_once(self):
        issues = self.run_case(f"{GOOD},,,,\n , ,,,\nmug,,M-2,,Blue\n", 1, 2, ["blank_rows"])
        self.assertEqual(issues[0], {"code": "blank_rows", "severity": "warning", "line": 3, "count": 2})

    def test_synthetic_store_exports_have_no_errors(self):
        for name, rows, codes in [
            ("synthetic-apparel-export.csv", 180, ["image_rows_skipped"]),
            ("synthetic-simple-export.csv", 53, ["image_rows_skipped"]),
            ("synthetic-legacy-export.csv", 40, ["legacy_headers", "image_rows_skipped"]),
        ]:
            with self.subTest(name=name):
                data = (ROOT / "fixtures" / name).read_bytes()
                self.run_case(data, 1 if "legacy_headers" in codes else 0, rows, codes)

    def test_text_format(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "c.csv"
            path.write_bytes((GOOD + "Mug,,M-2,Color,Red\n").encode())
            result = subprocess.run([sys.executable, str(ROOT / "preflight.py"), "--format", "text", str(path)],
                                    capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, 1)
        self.assertIn("2 rows checked: 1 error, 0 warnings, 0 info", result.stdout)
        self.assertIn("line 3  ERROR  duplicate_variant", result.stdout)
        self.assertIn("first seen on line 2", result.stdout)
        self.assertTrue(result.stdout.isascii())

    def test_text_format_clean(self):
        result = subprocess.run([sys.executable, str(ROOT / "preflight.py"), "--format", "text",
                                 str(ROOT / "examples" / "catalog-valid.csv")],
                                capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, 0)
        self.assertIn("No findings.", result.stdout)

    def test_text_format_stopped_check(self):
        result = subprocess.run([sys.executable, str(ROOT / "preflight.py"), "--format", "text",
                                 str(ROOT / "no-such-file.csv")], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, 2)
        self.assertIn("Check stopped: 1 error", result.stdout)
        self.assertIn("Fix the ERROR finding", result.stdout)

    def test_every_code_has_text_message(self):
        import preflight
        source = (ROOT / "preflight.py").read_text()
        import re
        codes = set(re.findall(r'flag\("([a-z0-9_]+)"', source)) | {"cannot_read"}
        self.assertEqual(codes, set(preflight.MESSAGES))
        documented = set(re.findall(r"^\| `([a-z0-9_]+)`", (ROOT / "DIAGNOSTICS.md").read_text(), re.M))
        self.assertEqual(codes, documented)

    def test_header_case_and_whitespace_hint(self):
        issues = self.run_case(GOOD.replace("SKU", " sku "), 2, 0, ["missing_headers"])
        self.assertIn("extra spaces", issues[0]["hints"][0])

    def test_semicolon_hint(self):
        issues = self.run_case(GOOD.replace(",", ";"), 2, 0, ["missing_headers"])
        self.assertIn("semicolon-delimited", issues[0]["hints"][0])

    def test_duplicate_header(self):
        self.run_case(f"{HEADER},Title\n{ROW},Mug\n", 2, 0, ["invalid_headers"])

    def test_unpaired_header(self):
        self.run_case(f"{HEADER},Option2 name\n{ROW},Size\n", 2, 0, ["unpaired_option_headers"])

    def test_fourth_option(self):
        self.run_case(f"{HEADER},Option4 name\n", 2, 0, ["unsupported_option_column"])

    def test_no_rows(self):
        self.run_case(HEADER + "\n\n", 2, 0, ["no_data_rows"])

    def test_empty_file(self):
        self.run_case(b"", 2, 0, ["no_data_rows"])

    def test_malformed_csv(self):
        self.run_case(GOOD + '"mug', 2, 1, ["malformed_csv"])

    def test_width_and_line_number(self):
        issues = self.run_case(f'{HEADER}\nmug,"Red\nlarge",M-1,Color,Red\nmug,,M-2\n',
                               1, 2, ["column_count"])
        self.assertEqual(issues[0]["line"], 4)

    def test_missing_handle(self):
        self.run_case(GOOD.replace("mug,", ","), 1, 1, ["missing_handle"])

    def test_bad_handle(self):
        for handle in ["two words", "필드-머그"]:
            with self.subTest(handle=handle):
                issues = self.run_case(GOOD.replace("mug,", handle + ","), 1, 1, ["handle_format"])
                self.assertEqual(issues[0]["severity"], "warning")

    def test_missing_title(self):
        self.run_case(GOOD.replace("Mug", ""), 1, 1, ["missing_product_title"])

    def test_disjoint_handles(self):
        self.run_case(GOOD + "cup,Cup,C-1,Color,Red\nmug,,M-2,Color,Blue\n",
                      1, 3, ["noncontiguous_handle"])

    def test_duplicate_product_heading(self):
        self.run_case(GOOD + "mug,Another mug,M-2,Color,Blue\nmug,Third mug,M-3,,Green\n",
                      1, 3, ["duplicate_product_heading"])

    def test_duplicate_variant(self):
        issues = self.run_case(GOOD + "Mug,,M-2,Color,Red\n", 1, 2, ["duplicate_variant"])
        self.assertEqual(issues[0], dict(code="duplicate_variant", severity="error", line=3, first_line=2))

    def test_variant_case_match(self):
        issues = self.run_case(GOOD + "mug,,M-2,,red\n", 1, 2, ["case_variant_match"])
        self.assertEqual(issues[0]["severity"], "warning")

    def test_duplicate_sku(self):
        issues = self.run_case(GOOD + "cup,Cup,M-1,Color,Blue\n", 1, 2, ["duplicate_sku"])
        self.assertEqual(issues[0]["severity"], "warning")

    def test_empty_sku(self):
        issues = self.run_case(GOOD.replace("M-1", ""), 1, 1, ["missing_sku"])
        self.assertEqual(issues[0]["severity"], "warning")

    def test_missing_option_name(self):
        self.run_case(GOOD.replace(",Color,", ",,"), 1, 1, ["incomplete_option"])

    def test_missing_option_value(self):
        self.run_case(GOOD.replace(",Red", ","), 1, 1, ["incomplete_option"])

    def test_missing_both_first_option(self):
        self.run_case(GOOD.replace("Color,Red", ","), 1, 1, ["incomplete_option"])

    def test_option_names_change(self):
        self.run_case(GOOD + "mug,,M-2,Finish,Matte\n", 1, 2, ["inconsistent_option_names"])

    def test_valid_three_options(self):
        self.run_case(f"{HEADER},Option2 name,Option2 value,Option3 name,Option3 value\n"
                      f"{ROW},Size,L,Finish,Matte\n", 0, 1, [])

    def test_option_gap(self):
        self.run_case(f"{HEADER},Option3 name,Option3 value\n{ROW},Finish,Matte\n",
                      1, 1, ["option_slot_gap"])

    def test_duplicate_option_names(self):
        self.run_case(f"{HEADER},Option2 name,Option2 value\n{ROW},color,Blue\n",
                      1, 1, ["duplicate_option_name"])

    def test_file_boundary(self):
        filler = "x" * (MAX_BYTES - len(GOOD))
        at_limit = GOOD.replace("Mug", "Mug" + filler)
        self.run_case(at_limit, 0, 1, [])
        self.run_case(at_limit + "\n", 2, 0, ["file_too_large"])

    def test_missing_file(self):
        self.run_case(None, 2, 0, ["cannot_read"])

    def test_release_examples(self):
        for kind, code in [("valid", 0), ("invalid", 1)]:
            with self.subTest(kind=kind):
                example = ROOT / "examples" / f"catalog-{kind}.csv"
                expected = ROOT / "examples" / f"expected-{kind}.json"
                result = subprocess.run([sys.executable, str(ROOT / "preflight.py"), str(example)],
                                        capture_output=True, text=True, encoding="utf-8")
                self.assertEqual((result.returncode, result.stdout), (code, expected.read_text()))


if __name__ == "__main__":
    unittest.main()
