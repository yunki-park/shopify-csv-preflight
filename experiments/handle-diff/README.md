# handle-diff (experiment)

**Experimental. Not part of CSV Preflight, not maintained, not for production use.**

These scripts test one idea: compare a CSV you are about to import with a fresh export of the store, and flag rows where a product's URL handle seems to have changed (which would create a duplicate product on import) or where existing variants would disappear. The experiment was run once on synthetic data and then stopped, so the code is published as-is for reference.

| File | Purpose |
| --- | --- |
| `handlematch.py` | Reference implementation (Python, standard library). Reports `HANDLE_CHANGE`, `HANDLE_REVIEW`, `VARIANT_DELETE` and `FILE_NO_OPTIONS`. |
| `handlematch.cjs` | Same rules in plain JavaScript with its own CSV parser; runs in Node or a browser. |
| `gen_data.py` | Generates a synthetic store export, an import file and an answer key (`expected.json`). Fixed seed. |
| `evaluate.py` | Scores findings against the answer key (hits, wrong links, misses, false positives). |
| `run_bench.sh` | Generates two data sets, runs both implementations 5 times, scores them and checks that both produce the same findings. |
| `bench.html` | Browser timing page. Serve a folder containing it, `handlematch.cjs` and `data/{a,b}/` over local HTTP and open `bench.html?set=a`. |
| `edge/` | Two tiny CSVs with edge cases (see below). |

## Run

```sh
python3 handlematch.py edge/import.csv edge/store.csv --json out.json
sh run_bench.sh /path/to/empty/output-dir      # needs python3 and node
```

`handlematch.py` prints `wall_s` (wall clock, sensitive to machine load), `cpu_s` and counts per finding type. Judge speed by `cpu_s`.

## Limitations (read before relying on anything here)

- **Circular validation.** The same author wrote the data generator, the answer key and the detector. Zero misses and zero false positives on the synthetic sets only show that the code follows its own rules, not that it works on real store files.
- **Known defects, not fixed:**
  - A SKU shared by several store products (for example `GEN`) links a new product to all of them as a `HANDLE_CHANGE`.
  - If the import file has no `Option2` column while the store does, every existing variant is reported as `VARIANT_DELETE option_changed`.
- Whether a missing variant row (`row_missing`) is actually deleted when Shopify overwrites a product was not confirmed in Shopify's documentation.
- SKU normalisation (upper case, leading zeros removed) treats `0012` and `12` as the same SKU, which can cause false positives.
- Synthetic files have 14 columns and short descriptions. Real exports have many more columns and long HTML bodies, so they are larger and slower than measured here.
- Only older header names (`Handle`, `Variant SKU`, `Variant Barcode`, …) and a few current ones are recognised.
- Not tested on Windows, against a real store, or with a real import.
