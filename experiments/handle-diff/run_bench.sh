#!/bin/sh
# Reproduce: generate 2 synthetic sets -> run Python and JS comparison 5 times each -> score against answer key -> check both implementations agree.
# Usage: sh run_bench.sh OUT_DIR
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
OUT=${1:?OUT_DIR}
python3 "$HERE/gen_data.py" --out "$OUT/a" --products 2000 --variants 5 --extra-images 6 --import-all
python3 "$HERE/gen_data.py" --out "$OUT/b" --products 8000 --variants 3 --extra-images 3 --import-products 400
uptime
for d in a b; do
  echo "== set $d: python (5 runs)"
  for i in 1 2 3 4 5; do python3 "$HERE/handlematch.py" "$OUT/$d/import.csv" "$OUT/$d/store.csv" --json "$OUT/$d/py.json"; done
  echo "== set $d: node (5 runs)"
  for i in 1 2 3 4 5; do node "$HERE/handlematch.cjs" "$OUT/$d/import.csv" "$OUT/$d/store.csv" --json "$OUT/$d/js.json"; done
  echo "== set $d: accuracy (python)"; python3 "$HERE/evaluate.py" "$OUT/$d/expected.json" "$OUT/$d/py.json"
  echo "== set $d: accuracy (node)"; python3 "$HERE/evaluate.py" "$OUT/$d/expected.json" "$OUT/$d/js.json"
  python3 -c "import json,sys;a=json.load(open(sys.argv[1]));b=json.load(open(sys.argv[2]));k=lambda f:json.dumps(f,sort_keys=True);print('python == node findings:', sorted(map(k,a))==sorted(map(k,b)), len(a), len(b))" "$OUT/$d/py.json" "$OUT/$d/js.json"
done
