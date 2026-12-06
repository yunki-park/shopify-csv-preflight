#!/usr/bin/env python3
"""Handle-diff reference implementation in Python (experimental, not product code).

Compares a file to import against a store export and reports:
  HANDLE_CHANGE   handle not in the store, but SKU or barcode matches an existing product (risk of a new duplicate product)
  HANDLE_REVIEW   as above, but SKU matches while barcode differs (needs review)
  VARIANT_DELETE  an option combination of an existing product with the same handle is absent from the import (deletion risk on overwrite)
                  reason=option_changed (same SKU arrives with other option values) / row_missing (row absent)
  FILE_NO_OPTIONS import file has a SKU column but no Option1 Name/Value columns (whole-file risk)

Usage: python3 handlematch.py import.csv store.csv [--json out.json]
"""
import csv
import json
import sys
import time

ALIASES = {
    "handle": ["Handle", "URL handle"],
    "o1n": ["Option1 Name", "Option1 name"], "o1v": ["Option1 Value", "Option1 value"],
    "o2n": ["Option2 Name", "Option2 name"], "o2v": ["Option2 Value", "Option2 value"],
    "o3n": ["Option3 Name", "Option3 name"], "o3v": ["Option3 Value", "Option3 value"],
    "sku": ["Variant SKU", "SKU"], "barcode": ["Variant Barcode", "Barcode"],
}


def norm_sku(s):
    s = s.strip().upper()
    return s.lstrip("0") or s  # also match numeric SKUs whose leading zeros Excel removed


def norm_bc(s):
    s = "".join(ch for ch in s if ch.isdigit())
    return s.lstrip("0")


def load(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        rd = csv.reader(f)
        header = next(rd)
        col = {}
        for key, names in ALIASES.items():
            for n in names:
                if n in header:
                    col[key] = header.index(n)
                    break
        products = {}  # handle -> {"variants": [(opts, sku, bc)]}
        order = []
        for row in rd:
            g = lambda k: row[col[k]].strip() if k in col and col[k] < len(row) else ""
            h = g("handle")
            if not h:
                continue
            p = products.get(h)
            if p is None:
                p = products[h] = {"variants": []}
                order.append(h)
            opts = tuple(g(k) for k in ("o1v", "o2v", "o3v"))
            sku, bc = g("sku"), g("barcode")
            if any(opts) or sku or bc:  # image-only rows are not variants
                p["variants"].append((opts, sku, bc))
    has_opts = "o1n" in col and "o1v" in col
    return products, order, has_opts, "sku" in col


def compare(imp_path, store_path):
    store, _, _, _ = load(store_path)
    imp, order, imp_has_opts, imp_has_sku = load(imp_path)
    by_sku, by_bc = {}, {}
    for h, p in store.items():
        for opts, sku, bc in p["variants"]:
            if sku:
                by_sku.setdefault(norm_sku(sku), set()).add(h)
            if norm_bc(bc):  # placeholder barcodes such as "none", "N/A", "0000" are not used as keys
                by_bc.setdefault(norm_bc(bc), {})[h] = bc
    findings = []
    if imp_has_sku and not imp_has_opts:
        findings.append({"type": "FILE_NO_OPTIONS"})
    for h in order:
        vs = imp[h]["variants"]
        if h not in store:
            matched, review, evidence = set(), False, []
            for opts, sku, bc in vs:
                s_hits = by_sku.get(norm_sku(sku), set()) if sku else set()
                b_hits = set(by_bc.get(norm_bc(bc), {})) if norm_bc(bc) else set()
                for sh in s_hits:
                    evidence.append(f"SKU {sku}")
                    if norm_bc(bc) and sh not in b_hits:
                        review = True  # same SKU, different barcode
                for bh in b_hits - s_hits:
                    evidence.append(f"barcode {bc}")
                matched |= s_hits | b_hits
            if matched:
                findings.append({"type": "HANDLE_REVIEW" if review else "HANDLE_CHANGE",
                                 "import_handle": h, "store_handles": sorted(matched),
                                 "evidence": evidence[:3]})
            continue
        if not imp_has_opts:
            continue
        imp_opts = {o for o, _, _ in vs}
        imp_sku_opts = {norm_sku(s): o for o, s, _ in vs if s}
        for opts, sku, bc in store[h]["variants"]:
            if opts not in imp_opts:
                new = imp_sku_opts.get(norm_sku(sku)) if sku else None
                findings.append({"type": "VARIANT_DELETE", "handle": h,
                                 "options": "|".join(o for o in opts if o),
                                 "reason": "option_changed" if new else "row_missing",
                                 "now": "|".join(o for o in new if o) if new else ""})
    return findings


def main():
    t0, c0 = time.perf_counter(), time.process_time()
    f = compare(sys.argv[1], sys.argv[2])
    dt, cpu = time.perf_counter() - t0, time.process_time() - c0
    if "--json" in sys.argv:
        with open(sys.argv[sys.argv.index("--json") + 1], "w") as fp:
            json.dump(f, fp, indent=0)
    c = {}
    for x in f:
        c[x["type"]] = c.get(x["type"], 0) + 1
    # wall_s: wall clock from reading files to end of comparison (varies with machine load), cpu_s: this process's CPU time for the same span
    print(json.dumps({"wall_s": round(dt, 3), "cpu_s": round(cpu, 3), "counts": c}))


if __name__ == "__main__":
    main()
