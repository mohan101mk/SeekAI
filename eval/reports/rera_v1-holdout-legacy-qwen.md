# Eval report: rera_v1 · legacy-qwen

2026-12-15 20:27 · end-to-end · 30 questions (holdout-2027: 27 answerable, 3 must-refuse) · corpus `rera-v1`

**Pipeline:** name=legacy, parser=basic, ocr=off, chunker=sentence, chunk_tokens=512, retrieval=dense, top_k=3, similarity_cutoff=0.4, router=False, generation=text, verify=False, critic=off, abstain=cutoff, abstain_threshold=0.5, noise=0.0

**Models:** embeddings `BAAI/bge-small-en-v1.5`, LLM `qwen/qwen3.8-27b`

## Corpus

| Doc | Kind | Status | Pages | Chunks | OCR pages | Tables | Index time |
|---|---|---|---|---|---|---|---|
| bihar-agreement | born-digital | indexed | 24 | 38 | None | None | 2.89 s |
| rera-act-scan | scanned (CamScanner OCR text layer) | indexed | 39 | 94 | None | None | 3.55 s |

## Metrics (95% bootstrap CI)

| Metric | Value | 95% CI |
|---|---|---|
| overall_ok (every question) | **60.0%** | 43.3% – 76.7% |
| answer_accuracy (answerable) | **55.6%** | 37.0% – 74.1% |
| evidence_recall@context (what the LLM saw) | **44.4%** | 25.9% – 63.0% |
| evidence_recall@10 | **44.4%** | 25.9% – 63.0% |
| MRR@10 | **38.3%** | 21.6% – 55.6% |
| false_refusal_rate | **40.7%** | 22.2% – 60.0% |
| abstention_recall (refused or corrected | should refuse) | **100.0%** | 100.0% – 100.0% |
| abstention_precision (should refuse | refused) | **21.4%** | 0.0% – 46.2% |
| selective_accuracy (right | answered) | **93.8%** | 78.9% – 100.0% |
| coverage (answered / all) | **53.3%** | 36.7% – 70.0% |

## Latency (ms)

| Stage | n | p50 | p95 |
|---|---|---|---|
| condense | 1 | 387 | 387 |
| retrieval | 30 | 60 | 109 |
| generation | 30 | 9965 | 11746 |
| total | 30 | 10022 | 11796 |

Approx. tokens per query (median, chars/4): in 1441, out 17.

## By category

| Category | n | OK | Rate |
|---|---|---|---|
| fact | 15 | 9 | 60.0% |
| false_premise | 1 | 1 | 100.0% |
| follow_up | 1 | 1 | 100.0% |
| multi_hop | 1 | 0 | 0.0% |
| numeric | 7 | 2 | 28.6% |
| table | 3 | 3 | 100.0% |
| unanswerable_near_miss | 1 | 1 | 100.0% |
| unanswerable_offtopic | 1 | 1 | 100.0% |

## By route

| Route | n | OK | Rate |
|---|---|---|---|
| multi | 1 | 0 | 0.0% |
| narrative | 16 | 10 | 62.5% |
| numeric | 10 | 5 | 50.0% |
| table | 3 | 3 | 100.0% |

## Failure taxonomy

| Class | Count |
|---|---|
| ok | 18 |
| parse_loss | 12 |

## Failed questions

| ID | Class | Question | Answer |
|---|---|---|---|
| act-005 | parse_loss | Does carpet area include the area under internal partition walls? | I cannot find the answer in your document. |
| act-014 | parse_loss | Up to how many apartments can a project have and still not need registration? | I cannot find the answer in your document. |
| act-028 | parse_loss | How often must the promoter update the list of apartments booked on the Authority's website? | I cannot find the answer in your document. |
| act-035 | parse_loss | Can a promoter transfer majority rights in a project to a third party on its own? | I cannot find the answer in your document. |
| act-036 | parse_loss | Does a permitted transfer to a new promoter extend the time to complete the project? | I cannot find the answer in your document. |
| act-038 | parse_loss | When is the insurance transferred to the allottee? | I cannot find the answer in your document. |
| act-040 | parse_loss | Under section 17, within how many days must documents and plans be handed to the association absent a local law? | I cannot find the answer in your document. |
| act-047 | parse_loss | What is the term of office of the Authority's Chairperson and Members? | Based on the provided context, the specific term of office (duration) for the Chairperson and Members is not mentioned. The documents only s |
| act-055 | parse_loss | At most how many members represent industry, consumers and others on the Central Advisory Council? | I cannot find the answer in your document. |
| act-063 | parse_loss | What is the maximum penalty for a promoter who gives false information in the registration application? | I cannot find the answer in your document. |
| act-067 | parse_loss | Who can be appointed as an adjudicating officer? | I cannot find the answer in your document. |
| mh-006 | parse_loss | Does the agreement's list of force majeure events match the Act's definition? | I cannot find the answer in your document. |
