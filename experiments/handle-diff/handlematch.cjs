// Handle-diff prototype in plain JS (experimental, not product code).
// Parses CSV and compares without external libraries so it can run in a browser. Same rules as handlematch.py.
// Node: node handlematch.cjs import.csv store.csv [--json out.json]
// Browser: bench.html passes the two CSV strings to compare(importText, storeText).

function parseCSV(text) {
  if (text.charCodeAt(0) === 0xfeff) text = text.slice(1);
  const rows = [];
  let row = [], field = "", i = 0, q = false;
  const n = text.length;
  while (i < n) {
    const c = text[i];
    if (q) {
      if (c === '"') {
        if (text[i + 1] === '"') { field += '"'; i += 2; continue; }
        q = false; i++; continue;
      }
      const j = text.indexOf('"', i);
      if (j === -1) { field += text.slice(i); break; }
      field += text.slice(i, j); i = j; continue;
    }
    if (c === '"') { q = true; i++; continue; }
    if (c === ",") { row.push(field); field = ""; i++; continue; }
    if (c === "\n" || c === "\r") {
      row.push(field); rows.push(row); row = []; field = "";
      if (c === "\r" && text[i + 1] === "\n") i++;
      i++; continue;
    }
    field += c; i++;
  }
  if (field !== "" || row.length) { row.push(field); rows.push(row); }
  return rows;
}

const ALIASES = {
  handle: ["Handle", "URL handle"],
  o1n: ["Option1 Name", "Option1 name"], o1v: ["Option1 Value", "Option1 value"],
  o2n: ["Option2 Name", "Option2 name"], o2v: ["Option2 Value", "Option2 value"],
  o3n: ["Option3 Name", "Option3 name"], o3v: ["Option3 Value", "Option3 value"],
  sku: ["Variant SKU", "SKU"], barcode: ["Variant Barcode", "Barcode"],
};
const normSku = (s) => { s = s.trim().toUpperCase(); return s.replace(/^0+/, "") || s; };
const normBc = (s) => s.replace(/\D/g, "").replace(/^0+/, "");

function load(text) {
  const rows = parseCSV(text);
  const header = rows[0];
  const col = {};
  for (const [k, names] of Object.entries(ALIASES)) {
    for (const nm of names) { const ix = header.indexOf(nm); if (ix >= 0) { col[k] = ix; break; } }
  }
  const g = (r, k) => (k in col && col[k] < r.length ? r[col[k]].trim() : "");
  const products = new Map();
  for (let ri = 1; ri < rows.length; ri++) {
    const r = rows[ri];
    const h = g(r, "handle");
    if (!h) continue;
    let p = products.get(h);
    if (!p) { p = { variants: [] }; products.set(h, p); }
    const opts = [g(r, "o1v"), g(r, "o2v"), g(r, "o3v")];
    const sku = g(r, "sku"), bc = g(r, "barcode");
    if (opts.some(Boolean) || sku || bc) p.variants.push({ opts: opts.join("\u0001"), optsArr: opts, sku, bc });
  }
  return { products, hasOpts: "o1n" in col && "o1v" in col, hasSku: "sku" in col };
}

function compare(importText, storeText) {
  const store = load(storeText).products;
  const { products: imp, hasOpts, hasSku } = load(importText);
  const bySku = new Map(), byBc = new Map();
  for (const [h, p] of store) for (const v of p.variants) {
    if (v.sku) { const k = normSku(v.sku); if (!bySku.has(k)) bySku.set(k, new Set()); bySku.get(k).add(h); }
    const bk = normBc(v.bc); // placeholder barcodes such as "none", "N/A", "0000" are not used as keys
    if (bk) { if (!byBc.has(bk)) byBc.set(bk, new Set()); byBc.get(bk).add(h); }
  }
  const findings = [];
  if (hasSku && !hasOpts) findings.push({ type: "FILE_NO_OPTIONS" });
  for (const [h, p] of imp) {
    if (!store.has(h)) {
      const matched = new Set(); let review = false; const evidence = [];
      for (const v of p.variants) {
        const sHits = v.sku ? bySku.get(normSku(v.sku)) || new Set() : new Set();
        const bk = normBc(v.bc);
        const bHits = bk ? byBc.get(bk) || new Set() : new Set();
        for (const sh of sHits) { evidence.push(`SKU ${v.sku}`); if (bk && !bHits.has(sh)) review = true; matched.add(sh); }
        for (const bh of bHits) { if (!sHits.has(bh)) evidence.push(`barcode ${v.bc}`); matched.add(bh); }
      }
      if (matched.size) findings.push({ type: review ? "HANDLE_REVIEW" : "HANDLE_CHANGE", import_handle: h,
        store_handles: [...matched].sort(), evidence: evidence.slice(0, 3) });
      continue;
    }
    if (!hasOpts) continue;
    const impOpts = new Set(p.variants.map((v) => v.opts));
    const impSkuOpts = new Map(p.variants.filter((v) => v.sku).map((v) => [normSku(v.sku), v.optsArr]));
    for (const v of store.get(h).variants) {
      if (impOpts.has(v.opts)) continue;
      const now = v.sku ? impSkuOpts.get(normSku(v.sku)) : undefined;
      findings.push({ type: "VARIANT_DELETE", handle: h, options: v.optsArr.filter(Boolean).join("|"),
        reason: now ? "option_changed" : "row_missing", now: now ? now.filter(Boolean).join("|") : "" });
    }
  }
  return findings;
}

if (typeof require !== "undefined" && typeof module !== "undefined" && require.main === module) {
  const fs = require("fs");
  const [a, b] = process.argv.slice(2);
  const t0 = performance.now(), c0 = process.cpuUsage();
  const ia = fs.readFileSync(a, "utf8"), sb = fs.readFileSync(b, "utf8");
  const t1 = performance.now();
  const f = compare(ia, sb);
  const t2 = performance.now(), c = process.cpuUsage(c0);
  const ji = process.argv.indexOf("--json");
  if (ji > 0) fs.writeFileSync(process.argv[ji + 1], JSON.stringify(f));
  const counts = {};
  for (const x of f) counts[x.type] = (counts[x.type] || 0) + 1;
  // wall_s: wall clock from reading files to end of comparison (varies with machine load), cpu_s: this process's CPU time (user+sys)
  console.log(JSON.stringify({ wall_s: +((t2 - t0) / 1000).toFixed(3), read_s: +((t1 - t0) / 1000).toFixed(3),
    compare_s: +((t2 - t1) / 1000).toFixed(3), cpu_s: +((c.user + c.system) / 1e6).toFixed(3), counts }));
}
if (typeof module !== "undefined") module.exports = { compare, parseCSV };
