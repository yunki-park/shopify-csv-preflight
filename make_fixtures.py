"""Generate synthetic store-export-like catalogs for false-positive regression tests.

All data is fictional. Run: python3 make_fixtures.py
"""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent / "fixtures"

CURRENT = [
    "Title", "URL handle", "Description", "Vendor", "Product category", "Type", "Tags",
    "Published on online store", "Status", "SKU", "Barcodes",
    "Option1 name", "Option1 value", "Option1 LinkedTo",
    "Option2 name", "Option2 value", "Option2 LinkedTo",
    "Option3 name", "Option3 value", "Option3 LinkedTo",
    "Price", "Price / International", "Compare-at price", "Compare-at price / International",
    "Cost per item", "Charge tax", "Inventory tracker", "Inventory quantity",
    "Continue selling when out of stock", "Weight value (grams)", "Weight unit for display",
    "Requires shipping", "Fulfillment service", "Included / Korea", "Included / International",
    "Product image URL", "Image position", "Image alt text", "Variant image URL", "Gift card",
    "SEO title", "SEO description", "Google Shopping / Google Product Category",
    "Fabric (product.metafields.custom.fabric)", "Color (product.metafields.shopify.color-pattern)",
    "Status note (product.metafields.custom.note)",
]


def write(name, header, rows):
    with (ROOT / name).open("w", newline="", encoding="utf-8") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(header)
        for row in rows:
            writer.writerow([row.get(column, "") for column in header])


def apparel():
    rows = []
    for p in range(1, 13):
        handle = f"field-shirt-{p:02d}"
        first = True
        for size in ("S", "M", "L"):
            for color in ("Sand", "Moss"):
                for fit in ("Regular", "Relaxed"):
                    sku = f"FS{p:02d}-{size}-{color[:2].upper()}-{fit[:3].upper()}"
                    row = {
                        "URL handle": handle, "SKU": sku, "Barcodes": f"ean:40{p:02d}{len(rows):08d}",
                        "Option1 value": size, "Option2 value": color, "Option3 value": fit,
                        "Price": "32.00", "Price / International": "36.00",
                        "Compare-at price": "40.00", "Compare-at price / International": "44.00",
                        "Cost per item": "11.50", "Charge tax": "TRUE", "Inventory tracker": "shopify",
                        "Inventory quantity": str((p * 7 + len(rows)) % 40),
                        "Continue selling when out of stock": "DENY", "Weight value (grams)": "220",
                        "Weight unit for display": "g", "Requires shipping": "TRUE",
                        "Fulfillment service": "manual",
                        "Variant image URL": f"https://cdn.example.com/fs{p:02d}-{color.lower()}.jpg",
                    }
                    if first:
                        row.update({
                            "Title": f"Field Shirt No. {p}", "Description": "<p>Cotton twill shirt,\n\"garment dyed\".</p>",
                            "Vendor": "Example Supply", "Product category": "Apparel & Accessories > Clothing > Shirts & Tops",
                            "Type": "Shirt", "Tags": "cotton, field, unisex", "Published on online store": "TRUE",
                            "Status": "Active", "Option1 name": "Size", "Option2 name": "Color",
                            "Option2 LinkedTo": "product.metafields.shopify.color-pattern", "Option3 name": "Fit",
                            "Included / Korea": "TRUE", "Included / International": "TRUE",
                            "Product image URL": f"https://cdn.example.com/fs{p:02d}-1.jpg", "Image position": "1",
                            "Image alt text": "Front view", "Gift card": "FALSE",
                            "SEO title": f"Field Shirt No. {p}", "SEO description": "A sturdy everyday shirt.",
                            "Google Shopping / Google Product Category": "Apparel & Accessories > Clothing",
                            "Fabric (product.metafields.custom.fabric)": "Cotton",
                            "Color (product.metafields.shopify.color-pattern)": "sand; moss",
                            "Status note (product.metafields.custom.note)": "Line one\nLine two",
                        })
                        first = False
                    rows.append(row)
        for position in (2, 3, 4):
            rows.append({"URL handle": handle, "Product image URL": f"https://cdn.example.com/fs{p:02d}-{position}.jpg",
                         "Image position": str(position), "Image alt text": f"Detail {position}"})
    write("synthetic-apparel-export.csv", CURRENT, rows)


def simple_goods():
    rows = []
    for p in range(1, 41):
        handle = f"desk-object-{p:02d}"
        rows.append({
            "Title": f"Desk Object {p}", "URL handle": handle, "Description": "Simple item, 한국어 설명 포함.",
            "Vendor": "Example Studio", "Type": "Stationery", "Tags": "desk", "Published on online store": "FALSE" if p % 5 == 0 else "TRUE",
            "Status": "Draft" if p % 5 == 0 else "Active", "SKU": f"DO-{p:03d}",
            "Option1 name": "Title", "Option1 value": "Default Title",
            "Price": f"{p + 4}.00", "Charge tax": "TRUE", "Inventory tracker": "shopify",
            "Inventory quantity": str(p % 9), "Continue selling when out of stock": "CONTINUE" if p % 7 == 0 else "DENY",
            "Weight value (grams)": "0", "Weight unit for display": "kg", "Requires shipping": "TRUE",
            "Fulfillment service": "manual", "Included / Korea": "TRUE", "Included / International": "FALSE",
            "Product image URL": f"https://cdn.example.com/do{p:02d}-1.jpg", "Image position": "1",
            "Image alt text": "", "Gift card": "FALSE",
        })
        if p % 3 == 0:
            rows.append({"URL handle": handle, "Product image URL": f"https://cdn.example.com/do{p:02d}-2.jpg",
                         "Image position": "2", "Gift card": "FALSE", "Included / Korea": "", "Charge tax": ""})
    write("synthetic-simple-export.csv", CURRENT, rows)


LEGACY = [
    "Handle", "Title", "Body (HTML)", "Vendor", "Product Category", "Type", "Tags", "Published",
    "Option1 Name", "Option1 Value", "Option2 Name", "Option2 Value", "Option3 Name", "Option3 Value",
    "Variant SKU", "Variant Grams", "Variant Inventory Tracker", "Variant Inventory Qty",
    "Variant Inventory Policy", "Variant Fulfillment Service", "Variant Price", "Variant Compare At Price",
    "Variant Requires Shipping", "Variant Taxable", "Variant Barcode", "Image Src", "Image Position",
    "Image Alt Text", "Gift Card", "SEO Title", "SEO Description", "Variant Image", "Variant Weight Unit",
    "Cost per item", "Price / International", "Compare At Price / International", "Status",
]


def legacy():
    rows = []
    for p in range(1, 9):
        handle = f"ceramic-cup-{p}"
        first = True
        for size in ("Small", "Large"):
            for glaze in ("Ash", "Clay"):
                row = {
                    "Handle": handle, "Option1 Value": size, "Option2 Value": glaze,
                    "Variant SKU": f"CC{p}-{size[0]}-{glaze[0]}", "Variant Grams": "300",
                    "Variant Inventory Tracker": "shopify", "Variant Inventory Qty": "4",
                    "Variant Inventory Policy": "deny", "Variant Fulfillment Service": "manual",
                    "Variant Price": "18.00", "Variant Compare At Price": "", "Variant Requires Shipping": "true",
                    "Variant Taxable": "true", "Variant Barcode": "", "Variant Weight Unit": "g",
                    "Cost per item": "6.00", "Price / International": "21.00",
                }
                if first:
                    row.update({"Title": f"Ceramic Cup {p}", "Body (HTML)": "<p>Wheel thrown.</p>",
                                "Vendor": "Example Kiln", "Type": "Cup", "Tags": "ceramic", "Published": "true",
                                "Option1 Name": "Size", "Option2 Name": "Glaze",
                                "Image Src": f"https://cdn.example.com/cc{p}-1.jpg", "Image Position": "1",
                                "Gift Card": "false", "Status": "active"})
                    first = False
                rows.append(row)
        rows.append({"Handle": handle, "Image Src": f"https://cdn.example.com/cc{p}-2.jpg", "Image Position": "2"})
    write("synthetic-legacy-export.csv", LEGACY, rows)


if __name__ == "__main__":
    apparel()
    simple_goods()
    legacy()
