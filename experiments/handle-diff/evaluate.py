#!/usr/bin/env python3
"""Compare detector findings JSON with the answer key (expected.json). Experimental.

Usage: python3 evaluate.py expected.json findings.json
"""
import json
import sys


def main():
    exp = json.load(open(sys.argv[1]))
    got = json.load(open(sys.argv[2]))
    hc = {f["import_handle"]: f["store_handles"] for f in got if f["type"] == "HANDLE_CHANGE"}
    hr = {f["import_handle"]: f["store_handles"] for f in got if f["type"] == "HANDLE_REVIEW"}
    vd = {(f["handle"], f["options"], f["reason"]) for f in got if f["type"] == "VARIANT_DELETE"}

    def score(name, expected_map, got_map):
        tp = sum(1 for h, s in expected_map.items() if h in got_map and got_map[h] == [s])
        wrong_link = sum(1 for h, s in expected_map.items() if h in got_map and got_map[h] != [s])
        fn = sum(1 for h in expected_map if h not in got_map)
        fp = sum(1 for h in got_map if h not in expected_map)
        return {"check": name, "planted": len(expected_map), "caught_correct_link": tp,
                "caught_wrong_link": wrong_link, "missed": fn, "false_alarm": fp}

    exp_vd = {(h, o, r) for h, o, r in exp["variant_delete"]}
    flagged_handles = set(hc) | set(hr) | {h for h, _, _ in vd}
    out = [
        score("HANDLE_CHANGE", exp["handle_change"], hc),
        score("HANDLE_REVIEW", exp["handle_change_review"], hr),
        {"check": "VARIANT_DELETE (handle+options+reason)", "planted": len(exp_vd),
         "caught": len(exp_vd & vd), "missed": len(exp_vd - vd), "false_alarm": len(vd - exp_vd)},
        {"check": "UNDETECTABLE (handle+SKU+barcode all changed)",
         "planted": len(exp["undetectable_handle_change"]),
         "caught": sum(1 for h in exp["undetectable_handle_change"] if h in flagged_handles)},
        {"check": "NEGATIVE new products flagged",
         "count": sum(1 for h in exp["negative_new_products"] if h in flagged_handles)},
        {"check": "NEGATIVE price-only flagged",
         "count": sum(1 for h in exp["negative_price_only"] if h in flagged_handles)},
    ]
    for r in out:
        print(json.dumps(r, ensure_ascii=False))


if __name__ == "__main__":
    main()
