# Release test report
@ CSV PREFLIGHT 1.1.0 / 2026-12-06

## 60 automated tests passed

Command: python3 -B -m unittest -v. Run on macOS with Python 3.9.6, with the official template fixture present. The suite covers current and older header names, option pairs, row grouping, SKU and option duplicates, image-only and blank records, malformed CSV, encodings, line numbering, file size boundaries and the text summary.

## Synthetic store-export-like catalogs

Three fictional catalogs shaped like store exports returned no errors: 180 records with three options, four images per product, market price and inclusion columns, metafields and quoted line breaks; 53 records of single-variant products using Default Title; and 40 records with older headers such as Handle and Variant SKU, which returned only the expected legacy_headers warning. The other two returned no warnings. A 14.5 MB catalog of 70,200 records took about 1.6 seconds of CPU time.

## Official Shopify product template

The archived template returned exit 0, counted 16 records and emitted one non_lf_newlines information finding because of CRLF. The fixture was downloaded on 2026-12-05 KST and checked again for this release. It is not redistributed in this repository; fixtures/README.md explains how to download it, and its test is skipped when the file is absent.

Source: https://help.shopify.com/cdn/shopifycloud/product-knowledge/production/csv/product_template.csv

Fixture SHA-256:

```
f41b9562b9d9d951ff8f8184f7fe24e738304339d3e24104fc5c265fa00d28ff
```

## Release files smoke test

Both examples were run from a fresh copy of the release files. The clean catalog returned exit 0 with 40 records and no findings. The dirty catalog returned exit 1 with 12 records and 18 distinct findings. Both stdout reports matched the included expected JSON files byte for byte.

An independent AI reviewer followed the guide's macOS procedure with Python 3.9.6 already installed. From opening the files to the first clean result, the terminal check took 9 seconds. The reviewer also ran the dirty example.

## Scope

Verification covers synthetic examples and the official sample's local inspection. Live store exports and imports, image URL availability, Windows execution, other platforms and merchant-specific import behavior were outside this run. A successful check does not guarantee an import or preservation of store data.
