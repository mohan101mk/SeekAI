"""
Offline evaluation for SeekAI's RAG pipeline.

Ingests a document into a throwaway session, runs a labelled question set and reports:
  * Retrieval hit rate  - did the chunk holding the answer make it into the top-k?
  * Answer accuracy     - does the answer contain the expected facts?
  * Refusal accuracy    - for out-of-scope questions, did it say it cannot find the answer?
  * Latency             - p50 / p95 for retrieval and end-to-end answers

Usage:
  python eval.py                                   # sample handbook + questions
  python eval.py --file my.pdf --questions my.json
"""

import argparse
import json
import statistics
import uuid

from backend import (
    NOT_FOUND,
    SIMILARITY_CUTOFF,
    TOP_K,
    answer_question,
    delete_session_documents,
    get_client,
    upsert_documents,
)


def normalize(text: str) -> str:
    return text.lower().replace(",", "").replace(" ", " ")


def percentile(values: list, pct: float) -> float:
    if not values:
        return 0.0
    values = sorted(values)
    k = max(0, min(len(values) - 1, round(pct / 100 * (len(values) - 1))))
    return values[k]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--file", default="eval/sample_doc.md")
    parser.add_argument("--questions", default="eval/questions.json")
    parser.add_argument("--out", help="optional path to write per-question JSON results")
    args = parser.parse_args()

    with open(args.questions) as f:
        cases = json.load(f)

    group_id = f"eval-{uuid.uuid4()}"
    stats = upsert_documents(args.file, group_id)
    print(f"Indexed {stats['file_name']}: {stats['chunks']} chunks in {stats['total_s']} s")
    print(f"Config: top_k={TOP_K}, similarity_cutoff={SIMILARITY_CUTOFF}\n")

    rows, retrieval_ms, total_ms = [], [], []
    hits = answered_ok = refusals_ok = n_answerable = n_refuse = 0
    try:
        for case in cases:
            res = answer_question(case["question"], group_id, history=case.get("history"))
            answer = res.answer
            refused = answer.strip().startswith(NOT_FOUND)
            retrieval_ms.append(res.timings_ms.get("retrieval", 0))
            total_ms.append(res.timings_ms.get("total", 0))

            if case.get("should_refuse"):
                n_refuse += 1
                ok = refused
                refusals_ok += ok
                verdict = "refused ✓" if ok else "answered ✗ (should refuse)"
                hit = None
            else:
                n_answerable += 1
                ctx = normalize(case["expected_context"])
                hit = any(ctx in normalize(s.text) for s in res.sources)
                hits += hit
                ok = (not refused) and all(normalize(k) in normalize(answer) for k in case["expected_keywords"])
                answered_ok += ok
                verdict = f"retrieval {'✓' if hit else '✗'} | answer {'✓' if ok else '✗'}"

            print(f"[{res.timings_ms.get('total', 0):>5} ms] {verdict:<28} {case['question']}")
            if res.standalone_question and res.standalone_question != case["question"]:
                print(f"{'':>10}rewritten -> {res.standalone_question}")
            rows.append(
                {
                    "question": case["question"],
                    "standalone_question": res.standalone_question,
                    "answer": answer,
                    "retrieval_hit": hit,
                    "correct": bool(ok),
                    "top_score": res.sources[0].score if res.sources else None,
                    "timings_ms": res.timings_ms,
                }
            )
    finally:
        delete_session_documents(group_id)
        get_client().close()

    print("\n=== Results ===")
    if n_answerable:
        print(f"Retrieval hit rate @k={TOP_K}: {hits}/{n_answerable} = {hits / n_answerable:.0%}")
        print(f"Answer accuracy:            {answered_ok}/{n_answerable} = {answered_ok / n_answerable:.0%}")
    if n_refuse:
        print(f"Out-of-scope refusal:       {refusals_ok}/{n_refuse} = {refusals_ok / n_refuse:.0%}")
    print(f"Retrieval latency  p50 {percentile(retrieval_ms, 50):.0f} ms | p95 {percentile(retrieval_ms, 95):.0f} ms")
    print(f"End-to-end latency p50 {percentile(total_ms, 50):.0f} ms | p95 {percentile(total_ms, 95):.0f} ms"
          f" | mean {statistics.mean(total_ms):.0f} ms")

    if args.out:
        with open(args.out, "w") as f:
            json.dump(rows, f, indent=2, ensure_ascii=False)
        print(f"\nPer-question results written to {args.out}")


if __name__ == "__main__":
    main()
