"""
Lint a golden set against its source PDFs.

For every evidence quote, finds the page(s) of the source document that contain it
(using pdfplumber text as the reference transcript) and fails loudly when a quote
cannot be found. With --write, records the page number in the golden file.

  venv/bin/python eval/verify_golden.py eval/golden/rera_v1.json --write
"""

import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from seekai.matching import contains  # noqa: E402

VALID = {"fact", "numeric", "table", "multi_hop", "follow_up",
         "unanswerable_offtopic", "unanswerable_near_miss", "false_premise"}


def page_texts(path: str) -> list:
    if not path.lower().endswith(".pdf"):
        return [Path(path).read_text(encoding="utf-8")]
    import pdfplumber

    with pdfplumber.open(path) as pdf:
        return [p.extract_text(x_tolerance=1.5) or "" for p in pdf.pages]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("golden")
    ap.add_argument("--write", action="store_true", help="store the page number of each quote")
    args = ap.parse_args()

    with open(args.golden, encoding="utf-8") as f:
        golden = json.load(f)
    gdir = os.path.dirname(os.path.abspath(args.golden))
    mpath = os.path.normpath(os.path.join(gdir, golden["corpus"]))
    with open(mpath, encoding="utf-8") as f:
        manifest = json.load(f)
    files = {d["id"]: os.path.join(os.path.dirname(mpath), d["file"]) for d in manifest["docs"]}

    pages = {}
    problems, warnings = [], []
    ids = set()
    for c in golden["cases"]:
        if c["id"] in ids:
            problems.append(f"{c['id']}: duplicate id")
        ids.add(c["id"])
        if c["category"] not in VALID:
            problems.append(f"{c['id']}: unknown category {c['category']}")
        answerable = not c.get("should_refuse", c["category"] in {"unanswerable_offtopic", "unanswerable_near_miss", "false_premise"})
        if answerable and not c.get("evidence"):
            problems.append(f"{c['id']}: answerable but has no evidence")
        if c["category"] == "false_premise" and (not c.get("answer") or not c.get("evidence")):
            problems.append(f"{c['id']}: false-premise correction requires a reference answer and evidence")
        if answerable and not (c.get("numbers") or c.get("must_include")):
            warnings.append(f"{c['id']}: no deterministic answer check (numbers / must_include)")
        for ev in c.get("evidence", []):
            if ev["doc"] not in files:
                problems.append(f"{c['id']}: unknown doc {ev['doc']}")
                continue
            if ev["doc"] not in pages:
                pages[ev["doc"]] = page_texts(files[ev["doc"]])
            hits = [i + 1 for i, t in enumerate(pages[ev["doc"]]) if contains(t, ev["quote"])]
            if not hits:
                problems.append(f"{c['id']}: quote not found in {ev['doc']}: {ev['quote'][:80]!r}")
            else:
                ev["page"] = hits[0]
                if len(hits) > 1:
                    warnings.append(f"{c['id']}: quote appears on pages {hits} of {ev['doc']}")

    n_ev = sum(len(c.get("evidence", [])) for c in golden["cases"])
    print(f"{len(golden['cases'])} cases, {n_ev} evidence quotes, {len(problems)} problems, {len(warnings)} warnings")
    for w in warnings:
        print("  warn:", w)
    for p in problems:
        print("  FAIL:", p)
    if args.write and not problems:
        with open(args.golden, "w", encoding="utf-8") as f:
            json.dump(golden, f, indent=1, ensure_ascii=False)
            f.write("\n")
        print("Wrote page numbers to", args.golden)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
