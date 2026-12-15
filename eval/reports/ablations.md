# Retrieval ablations

Retrieval-only runs (no LLM calls) over every answerable question of the golden set. Each row switches one v2 feature off, or stresses the pipeline. Values are point estimates with 95% bootstrap CIs. `evidence@context` = the evidence quote was in what the LLM would see.

| Run | What it tests | n | evidence@context | evidence@10 | MRR@10 | parse loss | chunk split | retrieval miss | ranking/cut-off |
|---|---|---|---|---|---|---|---|---|---|
| `legacy` | original pipeline: pypdf text, 512-token windows, dense top-3, cut-off 0.4 | 149 | 36.2% <sub>[28–44]</sub> | 45.0% <sub>[37–53]</sub> | 31.4% <sub>[25–38]</sub> | 81 | 0 | 1 | 13 |
| `v2` | all v2 retrieval features on | 149 | 95.3% <sub>[92–99]</sub> | 96.0% <sub>[93–99]</sub> | 78.9% <sub>[74–84]</sub> | 0 | 0 | 6 | 1 |
| `v2-basic-parser` | v2 without the layout-aware parser | 149 | 44.3% <sub>[36–52]</sub> | 45.6% <sub>[38–54]</sub> | 40.1% <sub>[33–48]</sub> | 81 | 0 | 0 | 2 |
| `v2-sentence-chunks` | v2 with 512-token windows instead of section chunks | 149 | 86.6% <sub>[81–92]</sub> | 95.3% <sub>[92–99]</sub> | 73.8% <sub>[68–80]</sub> | 0 | 0 | 7 | 13 |
| `v2-dense-only` | v2 without BM25 fusion | 149 | 81.9% <sub>[75–88]</sub> | 94.6% <sub>[91–98]</sub> | 67.9% <sub>[62–74]</sub> | 0 | 0 | 8 | 19 |
| `v2-no-router` | v2 without the question router | 149 | 94.6% <sub>[91–98]</sub> | 96.0% <sub>[93–99]</sub> | 78.5% <sub>[73–84]</sub> | 0 | 0 | 6 | 2 |
| `v2-top3` | v2 with the legacy context size | 149 | 89.9% <sub>[85–95]</sub> | 96.0% <sub>[93–99]</sub> | 78.5% <sub>[73–84]</sub> | 0 | 0 | 6 | 9 |
| `v2-ocr-forced` | re-OCR every page with RapidOCR instead of using the text layer | 149 | 45.6% <sub>[37–54]</sub> | 50.3% <sub>[42–58]</sub> | 41.7% <sub>[34–50]</sub> | 36 | 37 | 1 | 7 |
| `v2-noise-3` | robustness: 3% simulated OCR character noise | 149 | 87.2% <sub>[81–93]</sub> | 91.3% <sub>[87–95]</sub> | 71.6% <sub>[66–77]</sub> | 3 | 0 | 10 | 6 |
| `v2-noise-8` | robustness: 8% simulated OCR character noise | 149 | 63.1% <sub>[55–70]</sub> | 65.1% <sub>[57–72]</sub> | 51.7% <sub>[44–59]</sub> | 44 | 0 | 8 | 3 |
| `v2-dense-noise-8` | robustness: 8% noise, dense only | 149 | 52.3% <sub>[44–60]</sub> | 61.7% <sub>[54–70]</sub> | 38.9% <sub>[32–46]</sub> | 44 | 0 | 13 | 14 |
| `legacy-paraphrase` | robustness: paraphrased questions, legacy | 27 | 37.0% <sub>[19–56]</sub> | 40.7% <sub>[22–59]</sub> | 29.6% <sub>[15–45]</sub> | 15 | 0 | 1 | 1 |
| `v2-paraphrase` | robustness: paraphrased questions, v2 | 27 | 85.2% <sub>[70–96]</sub> | 85.2% <sub>[70–96]</sub> | 55.9% <sub>[41–71]</sub> | 0 | 0 | 4 | 0 |
