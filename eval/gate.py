"""
Regression gate: fail (exit 1) if an eval report falls below the floors in eval/gate.json.

A floor is checked against the report's point estimate. Floors sit a few points under the
current numbers, so ordinary noise passes and a real regression (a broken parser, a chunker
that splits evidence, a retrieval bug) fails the build.

  venv/bin/python eval/gate.py eval/reports/rera_v1-core-v2-retrieval.json
"""

import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def main(report_path: str, floors_path: str = os.path.join(HERE, "gate.json")) -> int:
    with open(report_path, encoding="utf-8") as f:
        report = json.load(f)
        summary = report["summary"]
    with open(floors_path, encoding="utf-8") as f:
        config = json.load(f)
    floors = config["floors"]

    failed = 0
    print(f"Gate: {os.path.basename(report_path)}")
    if summary.get("incomplete") or summary.get("failures", {}).get("error", 0):
        print("  ✗ evaluation incomplete or contains question errors")
        failed += 1
    rows = report.get("rows")
    expected_count = config.get("expected", {}).get("n_questions")
    if expected_count is not None and (not isinstance(rows, list) or len(rows) != expected_count):
        print(f"  ✗ expected {expected_count} per-question rows")
        failed += 1
    if isinstance(rows, list) and any(row.get("failure") == "error" for row in rows):
        print("  ✗ per-question rows contain errors")
        failed += 1
    if any(doc.get("status") != "indexed" for doc in summary.get("corpus_docs", [])):
        print("  ✗ corpus contains unindexed documents")
        failed += 1
    for field, expected in config.get("expected", {}).items():
        actual = summary.get(field)
        if actual != expected:
            print(f"  ✗ {field}: expected {expected!r}, found {actual!r}")
            failed += 1
    for metric, floor in floors.items():
        m = summary["metrics"].get(metric)
        value = m and m.get("value")
        if type(value) not in (int, float) or not math.isfinite(value):
            print(f"  ?  {metric}: missing or invalid in report")
            failed += 1
            continue
        ok = value >= floor
        failed += not ok
        print(f"  {'✓' if ok else '✗'}  {metric}: {value * 100:.1f}% (floor {floor * 100:.0f}%)")
    for stage, cap in config.get("max_failures", {}).items():
        n = summary["failures"].get(stage, 0)
        ok = n <= cap
        failed += not ok
        print(f"  {'✓' if ok else '✗'}  {stage}: {n} (max {cap})")
    print("PASS" if not failed else f"FAIL: {failed} check(s) below floor")
    return 1 if failed else 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    sys.exit(main(*sys.argv[1:]))
