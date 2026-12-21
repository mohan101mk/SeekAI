import sys
from types import SimpleNamespace

from seekai import critic, llm
from seekai.config import V2
from seekai.pipeline import Hit, Pipeline, confidence


def make_pipeline(monkeypatch):
    backend = SimpleNamespace(LLM_MODEL="test", NO_DOCUMENTS="no documents", NOT_FOUND="not found",
                              has_documents=lambda _: True, Source=SimpleNamespace)
    monkeypatch.setitem(sys.modules, "backend", backend)
    pipe = Pipeline(V2)
    hit = Hit("1", "Employees receive five days of leave.", "test.txt", "1", dense=0.6)
    monkeypatch.setattr(pipe, "retrieve", lambda *args, **kwargs: [hit])
    return pipe, hit


def test_critic_unavailability_withholds_answer(monkeypatch):
    pipe, hit = make_pipeline(monkeypatch)
    monkeypatch.setattr(pipe, "_generate_claims", lambda *args: {"answerable": True, "claims": [
        {"text": "Employees receive five days of leave.", "quote": hit.text, "block": 1},
    ]})
    monkeypatch.setattr(critic, "review", lambda *args, **kwargs: [None])
    result = pipe.answer("How many days?", "session")
    assert result.refused and result.refusal_reason == "critic_unavailable"
    assert result.claims[0]["critic"] == "unavailable" and not result.claims[0]["verified"]
    assert not result.sources


def test_confidence_threshold_withholds_mostly_unverified_answer(monkeypatch):
    pipe, hit = make_pipeline(monkeypatch)
    claims = [{"text": "Employees receive five days of leave.", "quote": hit.text, "block": 1}]
    claims += [{"text": f"Employees receive {n} days of leave.", "quote": hit.text, "block": 1}
               for n in (20, 30, 40)]
    monkeypatch.setattr(pipe, "_generate_claims", lambda *args: {"answerable": True, "claims": claims})
    monkeypatch.setattr(critic, "review", lambda *args, **kwargs: [{"supported": True, "relevant": True, "reason": ""}])
    result = pipe.answer("How many days?", "session")
    assert result.refused and result.refusal_reason == "low_confidence"
    assert result.confidence < 0.5
    assert all(c["block"] is None for c in result.claims)
    assert confidence({"verified_fraction": 1, "top_dense": 0.4, "n_verified": 1, "answerable": 1}) > 0.5


def test_claim_block_matches_returned_source_and_answer_citation(monkeypatch):
    pipe, hit = make_pipeline(monkeypatch)
    other = Hit("2", "Unused passage.", "test.txt", "2", dense=0.7, document_id="other-upload")
    hit.document_id = "actual-upload"
    monkeypatch.setattr(pipe, "retrieve", lambda *args, **kwargs: [other, hit])
    monkeypatch.setattr(pipe, "_generate_claims", lambda *args: {"answerable": True, "claims": [
        {"text": hit.text, "quote": hit.text, "block": 2},
    ]})
    monkeypatch.setattr(critic, "review", lambda *args, **kwargs: [{"supported": True, "relevant": True, "reason": ""}])
    result = pipe.answer("How many days?", "session")
    assert not result.refused and result.answer.endswith("[1]")
    assert len(result.sources) == 1 and result.sources[0].document_id == "actual-upload"
    assert result.claims[0]["block"] == 1 and result.claims[0]["context_block"] == 2


def test_application_does_not_keep_document_caches(monkeypatch):
    pipe, hit = make_pipeline(monkeypatch)
    assert pipe._parsed is None and pipe._bm25 is None and pipe._next is None
    monkeypatch.setattr(pipe, "chunks", lambda group_id: [hit])
    assert pipe._lexical("leave", "session", 10)
    monkeypatch.setattr(pipe, "chunks", lambda group_id: [])
    assert not pipe._lexical("leave", "session", 10)


def test_llm_cache_requires_explicit_evaluation_opt_in(monkeypatch, tmp_path):
    monkeypatch.setenv("SEEKAI_LLM_CACHE", "1")
    monkeypatch.setattr(llm, "CACHE_DIR", str(tmp_path))
    response = SimpleNamespace(status_code=200, raise_for_status=lambda: None,
                               json=lambda: {"choices": [{"message": {"content": "answer"}}]})
    monkeypatch.setattr(llm.httpx, "post", lambda *args, **kwargs: response)
    messages = [{"role": "user", "content": "private document"}]
    llm.complete(messages, "test")
    assert not list(tmp_path.rglob("*.json"))
    llm.complete(messages, "test", allow_cache=True)
    assert len(list(tmp_path.rglob("*.json"))) == 1
