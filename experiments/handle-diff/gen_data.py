#!/usr/bin/env python3
"""Synthetic data generator for the handle-diff experiment (not product code).

Writes a store export (store.csv), a file to import (import.csv) and the answer key (expected.json).
The answer key plants handle changes and variant-deletion risks plus control cases that must not be flagged.

Usage:
  python3 gen_data.py --out DIR --products 2000 --variants 5 --import-all
  python3 gen_data.py --out DIR --products 8000 --variants 3 --import-products 400
"""
import argparse
import csv
import json
import os
import random

HEADERS = [
    "Handle", "Title", "Body (HTML)", "Vendor", "Option1 Name", "Option1 Value",
    "Option2 Name", "Option2 Value", "Variant SKU", "Variant Barcode",
    "Variant Price", "Variant Inventory Qty", "Image Src", "Image Position",
]
SIZES = ["XS", "S", "M", "L", "X-Large", "XXL"]
COLORS = ["Black", "White", "Navy", "Red", "Green", "Grey"]


def ean13(n):
    body = f"{n:012d}"[-12:]
    s = sum(int(d) * (3 if i % 2 else 1) for i, d in enumerate(body))
    return body + str((10 - s % 10) % 10)


def make_store(rng, n_products, n_variants, extra_images):
    products = []
    bc = 400000000000
    for p in range(n_products):
        handle = f"product-{p:05d}-{rng.choice(['tee', 'hoodie', 'cap', 'sock', 'bag'])}"
        title = f'Product {p}, "Classic" edition'  # commas and quotes exercise the CSV parser
        body = f"<p>Line one, with comma</p>\n<p>Line two for {p}</p>"  # line break inside a cell
        numeric_sku = p % 97 == 0  # numeric SKU with leading zeros (the kind Excel strips)
        variants = []
        for v in range(n_variants):
            size = SIZES[v % len(SIZES)]
            color = COLORS[(v // len(SIZES)) % len(COLORS)]
            sku = f"00{p:05d}{v:02d}" if numeric_sku else f"SKU-{p:05d}-{v:02d}"
            bc += 1
            variants.append({"size": size, "color": color, "sku": sku,
                             "barcode": ean13(bc), "price": f"{19 + v}.00", "qty": str(10 + v)})
        images = [f"https://cdn.example.com/{handle}/{i}.jpg" for i in range(1 + extra_images)]
        products.append({"handle": handle, "title": title, "body": body, "vendor": "Acme",
                         "variants": variants, "images": images})
    return products


def rows_for(prod, option_cols=True):
    out = []
    n = max(len(prod["variants"]), len(prod["images"]))
    for i in range(n):
        r = {h: "" for h in HEADERS}
        r["Handle"] = prod["handle"]
        if i == 0:
            r.update({"Title": prod["title"], "Body (HTML)": prod["body"], "Vendor": prod["vendor"]})
            if option_cols:
                r["Option1 Name"], r["Option2 Name"] = "Size", "Color"
        if i < len(prod["variants"]):
            v = prod["variants"][i]
            if option_cols:
                r["Option1 Value"], r["Option2 Value"] = v["size"], v["color"]
            r.update({"Variant SKU": v["sku"], "Variant Barcode": v["barcode"],
                      "Variant Price": v["price"], "Variant Inventory Qty": v["qty"]})
        if i < len(prod["images"]):
            r["Image Src"], r["Image Position"] = prod["images"][i], str(i + 1)
        out.append(r)
    return out


def clone(p):
    return {**p, "variants": [dict(v) for v in p["variants"]], "images": list(p["images"])}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--products", type=int, default=2000)
    ap.add_argument("--variants", type=int, default=5)
    ap.add_argument("--extra-images", type=int, default=2)
    ap.add_argument("--import-all", action="store_true", help="put every store product in the import file")
    ap.add_argument("--import-products", type=int, default=0, help="number of existing products to put in the import file")
    ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args()
    rng = random.Random(a.seed)
    store = make_store(rng, a.products, a.variants, a.extra_images)

    idx = list(range(a.products))
    rng.shuffle(idx)
    take = idx if a.import_all else idx[: a.import_products]
    # set aside leading-zero SKU products (H4) first so other cases never reuse the same product
    numeric = [i for i in take if store[i]["variants"][0]["sku"].startswith("00")][:5]
    pick = iter([i for i in take if i not in set(numeric)])

    def nxt(k):
        return [next(pick) for _ in range(k)]

    exp = {"handle_change": {}, "handle_change_review": {}, "variant_delete": [],
           "undetectable_handle_change": [], "negative_new_products": [],
           "negative_price_only": []}
    imp = {i: clone(store[i]) for i in take}
    extra = []

    # H1 handle fully changed (SKU and barcode unchanged) - must be detected (SKU match)
    for i in nxt(25):
        imp[i]["handle"] = f"new-name-{i:05d}"
        exp["handle_change"][imp[i]["handle"]] = store[i]["handle"]
    # H2 "-1" suffix (common with suppliers and re-imports) - must be detected
    for i in nxt(15):
        imp[i]["handle"] = store[i]["handle"] + "-1"
        exp["handle_change"][imp[i]["handle"]] = store[i]["handle"]
    # H3 handle changed and SKU changed, barcode unchanged - must be detected by barcode
    for i in nxt(10):
        imp[i]["handle"] = f"supplier-{i:05d}"
        for v in imp[i]["variants"]:
            v["sku"] = "SUP-" + v["sku"]
        exp["handle_change"][imp[i]["handle"]] = store[i]["handle"]
    # H4 handle changed, numeric SKU lost its leading zeros, barcode blank - must be detected via SKU normalization
    for i in numeric:
        imp[i]["handle"] = f"excel-{i:05d}"
        for v in imp[i]["variants"]:
            v["sku"] = v["sku"].lstrip("0")
            v["barcode"] = ""
        exp["handle_change"][imp[i]["handle"]] = store[i]["handle"]
    # H5 handle changed, same SKU but different barcode - must be detected as "needs review"
    for i in nxt(10):
        imp[i]["handle"] = f"rebarcoded-{i:05d}"
        for v in imp[i]["variants"]:
            v["barcode"] = ean13(900000000000 + rng.randint(0, 10**9))
        exp["handle_change_review"][imp[i]["handle"]] = store[i]["handle"]
    # U1 handle, SKU and barcode all changed - undetectable by design (counted separately as expected misses)
    for i in nxt(5):
        imp[i]["handle"] = f"rebrand-{i:05d}"
        for v in imp[i]["variants"]:
            v["sku"], v["barcode"] = "NEW-" + v["sku"], ""
        exp["undetectable_handle_change"].append(imp[i]["handle"])
    # D1 option value changed (X-Large -> XL etc.): same SKU, new option combination -> existing variant deletion risk
    for i in nxt(30):
        v = imp[i]["variants"][rng.randrange(len(imp[i]["variants"]))]
        old = (v["size"], v["color"])
        v["size"] = v["size"] + " (new)" if v["size"] != "X-Large" else "XL"
        exp["variant_delete"].append([store[i]["handle"], "|".join(old), "option_changed"])
    # D2 variant row missing (whether overwrite keeps or deletes the old variant is unverified -> reported as risk)
    for i in nxt(30):
        k = rng.randrange(len(imp[i]["variants"]))
        v = imp[i]["variants"].pop(k)
        exp["variant_delete"].append([store[i]["handle"], f"{v['size']}|{v['color']}", "row_missing"])
    # N1 only price/inventory changed - nothing must be reported
    for i in nxt(200):
        for v in imp[i]["variants"]:
            v["price"] = f"{float(v['price']) + 1:.2f}"
        exp["negative_price_only"].append(imp[i]["handle"])
    # N2 genuinely new product (new handle, SKU and barcode) - must not be reported as a handle change
    for j in range(40):
        p = make_store(random.Random(1000 + j), 1, a.variants, 0)[0]
        p["handle"] = f"brand-new-{j:03d}"
        for k, v in enumerate(p["variants"]):
            v["sku"], v["barcode"] = f"NEWSKU-{j:03d}-{k}", ean13(700000000000 + j * 100 + k)
        extra.append(p)
        exp["negative_new_products"].append(p["handle"])

    os.makedirs(a.out, exist_ok=True)
    order = list(imp.values()) + extra
    rng.shuffle(order)
    for name, prods in (("store.csv", store), ("import.csv", order)):
        with open(os.path.join(a.out, name), "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=HEADERS)
            w.writeheader()
            for p in prods:
                w.writerows(rows_for(p))
    with open(os.path.join(a.out, "expected.json"), "w") as f:
        json.dump(exp, f, indent=1)
    def count(path):
        with open(path, newline="", encoding="utf-8") as f:
            return sum(1 for _ in csv.reader(f)) - 1
    print(json.dumps({
        "store_products": len(store), "store_variants": sum(len(p["variants"]) for p in store),
        "store_rows": count(os.path.join(a.out, "store.csv")),
        "import_products": len(order), "import_rows": count(os.path.join(a.out, "import.csv")),
        "planted": {k: len(v) for k, v in exp.items()},
    }))


if __name__ == "__main__":
    main()
