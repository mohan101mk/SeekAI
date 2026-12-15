"""
Run the retrieval ablation grid (no LLM calls, ~1 minute per row) and write
eval/reports/ablations.md: one row per configuration, each feature switched off in turn,
plus robustness rows (paraphrased questions, simulated OCR noise).

  venv/bin/python eval/ablations.py            # run missing rows, rebuild the table
  venv/bin/python eval/ablations.py --force    # re-run every row
"""

import argparse
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPORTS = os.path.join(ROOT, "eval", "reports")
GOLD = "eval/golden/rera_v1.json"
PARA = "eval/golden/rera_v1_paraphrase.json"

# (label, golden, pipeline, overrides, what it tests)
GRID = [
    ("legacy", GOLD, "legacy", [], "original pipeline: pypdf text, 512-token windows, dense top-3, cut-off 0.4"),
    ("v2", GOLD, "v2", [], "all v2 retrieval features on"),
    ("v2-basic-parser", GOLD, "v2", ["parser=basic"], "v2 without the layout-aware parser"),
    ("v2-sentence-chunks", GOLD, "v2", ["chunker=sentence"], "v2 with 512-token windows instead of section chunks"),
    ("v2-dense-only", GOLD, "v2", ["retrieval=dense"], "v2 without BM25 fusion"),
    ("v2-no-router", GOLD, "v2", ["router=false"], "v2 without the question router"),
    ("v2-top3", GOLD, "v2", ["top_k=3", "router=false"], "v2 with the legacy context size"),
    ("v2-ocr-forced", GOLD, "v2", ["ocr=force"], "re-OCR every page with RapidOCR instead of using the text layer"),
    ("v2-noise-3", GOLD, "v2", ["noise=0.03"], "robustness: 3% simulated OCR character noise"),
    ("v2-noise-8", GOLD, "v2", ["noise=0.08"], "robustness: 8% simulated OCR character noise"),
    ("v2-dense-noise-8", GOLD, "v2", ["noise=0.08", "retrieval=dense"], "robustness: 8% noise, dense only"),
    ("legacy-paraphrase", PARA, "legacy", [], "robustness: paraphrased questions, legacy"),
    ("v2-paraphrase", PARA, "v2", [], "robustness: paraphrased questions, v2"),
]

METRICS = ["evidence_recall@context (what the LLM saw)", "evidence_recall@10", "MRR@10"]


def report_path(golden: str, label: str) -> str:
    name = json.load(open(os.path.join(ROOT, golden)))["name"]
    return os.path.join(REPORTS, f"{name}-{label}-retrieval.json")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--only", action="append", help="run just these labels")
    args = ap.parse_args()

    for label, golden, pipeline, sets, _ in GRID:
        if args.only and label not in args.only:
            continue
        if os.path.exists(report_path(golden, label)) and not args.force:
            continue
        cmd = [sys.executable, "eval.py", "--golden", golden, "--pipeline", pipeline, "--retrieval-only",
               "--label", f"{label}-retrieval"]
        for s in sets:
            cmd += ["--set", s]
        print("→", " ".join(cmd[1:]), flush=True)
        subprocess.run(cmd, cwd=ROOT, check=True, stdout=subprocess.DEVNULL, env=dict(os.environ, HF_HUB_OFFLINE="1"))

    def pct(m):
        v, (lo, hi) = m["value"], m["ci95"]
        return f"{v * 100:.1f}% <sub>[{lo * 100:.0f}–{hi * 100:.0f}]</sub>" if v is not None else "–"

    lines = ["# Retrieval ablations", "",
             "Retrieval-only runs (no LLM calls) over every answerable question of the golden set. "
             "Each row switches one v2 feature off, or stresses the pipeline. Values are point estimates with "
             "95% bootstrap CIs. `evidence@context` = the evidence quote was in what the LLM would see.", "",
             "| Run | What it tests | n | evidence@context | evidence@10 | MRR@10 | parse loss | chunk split | retrieval miss | ranking/cut-off |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for label, golden, _, _, what in GRID:
        path = report_path(golden, label)
        if not os.path.exists(path):
            continue
        rep = json.load(open(path))["summary"]
        f = rep["failures"]
        m = rep["metrics"]
        lines.append(f"| `{label}` | {what} | {rep['n_answerable']} | " + " | ".join(pct(m[k]) for k in METRICS) +
                     f" | {f.get('parse_loss', 0)} | {f.get('chunk_split', 0)} | {f.get('retrieval_miss', 0)} | "
                     f"{f.get('ranking_miss', 0) + f.get('cutoff_drop', 0)} |")
    out = os.path.join(REPORTS, "ablations.md")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
