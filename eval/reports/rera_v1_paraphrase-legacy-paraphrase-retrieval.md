# Eval report: rera_v1_paraphrase · legacy-paraphrase-retrieval

2026-12-15 17:26 · retrieval-only · 27 questions (all: 27 answerable, 0 must-refuse) · corpus `rera-v1`

**Pipeline:** name=legacy, parser=basic, ocr=off, chunker=sentence, chunk_tokens=512, retrieval=dense, top_k=3, similarity_cutoff=0.4, router=False, generation=text, verify=False, abstain=cutoff, abstain_threshold=0.5, noise=0.0

**Models:** embeddings `BAAI/bge-small-en-v1.5`, LLM `none (retrieval only)`

## Corpus

| Doc | Kind | Status | Pages | Chunks | OCR pages | Tables | Index time |
|---|---|---|---|---|---|---|---|
| bihar-agreement | born-digital | indexed | 24 | 38 | None | None | 2.16 s |
| rera-act-scan | scanned (CamScanner OCR text layer) | indexed | 39 | 94 | None | None | 3.49 s |

## Metrics (95% bootstrap CI)

| Metric | Value | 95% CI |
|---|---|---|
| evidence_recall@context (what the LLM saw) | **37.0%** | 18.5% – 55.6% |
| evidence_recall@10 | **40.7%** | 22.2% – 59.3% |
| MRR@10 | **29.6%** | 15.4% – 45.1% |

## By category

| Category | n | OK | Rate |
|---|---|---|---|
| fact | 10 | 3 | 30.0% |
| multi_hop | 4 | 1 | 25.0% |
| numeric | 11 | 4 | 36.4% |
| table | 2 | 2 | 100.0% |

## By route

| Route | n | OK | Rate |
|---|---|---|---|
| multi | 4 | 2 | 50.0% |
| narrative | 14 | 4 | 28.6% |
| numeric | 8 | 3 | 37.5% |
| table | 1 | 1 | 100.0% |

## Failure taxonomy

| Class | Count |
|---|---|
| ok | 10 |
| parse_loss | 15 |
| retrieval_miss | 1 |
| ranking_miss | 1 |

## Failed questions

| ID | Class | Question | Answer |
|---|---|---|---|
| ag-022-p | ranking_miss | Handover is late but I still want the flat. What does the developer owe me? |  |
| ag-036-p | retrieval_miss | If I never sign the agreement even after a reminder, do I get my deposit back with interest? |  |
| act-001-p | parse_loss | When did the President sign off on RERA? |  |
| act-004-p | parse_loss | What counts towards carpet area? |  |
| act-013-p | parse_loss | Does a small plot development also have to register? What's the size limit? |  |
| act-017-p | parse_loss | How much of the buyers' money has to be parked in a separate account? |  |
| act-020-p | parse_loss | How long does the regulator have to approve a project registration? |  |
| act-031-p | parse_loss | How big a booking advance can a builder take before a formal agreement? |  |
| act-032-p | parse_loss | Can the builder change the common area plans without asking the buyers? |  |
| act-041-p | parse_loss | The builder failed to deliver and I want out. What am I owed under the law? |  |
| act-052-p | parse_loss | Who is allowed to lodge a complaint with RERA? |  |
| act-056-p | parse_loss | Before a developer can appeal to the tribunal, how much of the fine must they pay up? |  |
| act-061-p | parse_loss | What's the fine for selling flats in an unregistered project? |  |
| act-064-p | parse_loss | What's the per-day fine for an unregistered broker? |  |
| mh-001-p | parse_loss | Is the warranty period for defects the same in the contract and in the law? |  |
| mh-002-p | parse_loss | Handing documents to the residents' association within 30 days: 30 days after which certificate, in the law versus the contract? |  |
| mh-004-p | parse_loss | Who decides disputes under this contract, and who can hold that post? |  |
