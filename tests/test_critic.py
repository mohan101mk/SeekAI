import json

import pytest

from seekai import critic, llm
from seekai.pipeline import Hit, Pipeline
from seekai.verification import Claim


def fake_completion(payload):
    def complete(messages, model, **kw):
        complete.prompt = messages[-1]["content"]
        return llm.Completion(json.dumps(payload), False, 0, {})
    return complete


def test_critic_verdicts_map_to_claims(monkeypatch):
    fake = fake_completion({"claims": [{"id": 1, "supported": True, "relevant": True},
                                       {"id": 2, "supported": False, "relevant": True, "reason": "other clause"}]})
    monkeypatch.setattr(llm, "complete", fake)
    claims = [Claim("a", 0, "q1"), Claim("b", 1, "q2")]
    out = critic.review("Q?", claims, ["passage one", "passage two"], "m")
    assert out[0]["supported"] and not out[1]["supported"] and out[1]["reason"] == "other clause"
    assert "PASSAGE 2:\npassage two" in fake.prompt


@pytest.mark.parametrize("verdicts", [
    [{"id": 1}],
    [{"id": 1, "supported": "false", "relevant": "false"}],
    [{"id": 1, "supported": True, "relevant": True}, {"id": 1, "supported": False, "relevant": True}],
    [{"id": True, "supported": True, "relevant": True}],
])
def test_invalid_critic_verdict_is_unavailable(monkeypatch, verdicts):
    monkeypatch.setattr(llm, "complete", fake_completion({"claims": verdicts}))
    assert critic.review("Q?", [Claim("a", 0, "q")], ["p"], "m") == [None]


def test_malformed_verdict_fails_strict_evaluation(monkeypatch):
    monkeypatch.setattr(llm, "complete", fake_completion({"claims": [{"id": 1}]}))
    monkeypatch.setattr(critic, "STRICT", True)
    with pytest.raises(ValueError):
        critic.review("Q?", [Claim("a", 0, "q")], ["p"], "m")


def test_critic_failure_never_blocks_the_answer(monkeypatch):
    def boom(*a, **k):
        raise ValueError("bad json")
    monkeypatch.setattr(llm, "complete", boom)
    assert critic.review("Q?", [Claim("a", 0, "q")], ["p"], "m") == [None]


def test_critic_rate_limit_stops_strict_runs(monkeypatch):
    def limited(*a, **k):
        raise llm.RateLimited("daily limit")
    monkeypatch.setattr(llm, "complete", limited)
    monkeypatch.setattr(critic, "STRICT", True)
    try:
        critic.review("Q?", [Claim("a", 0, "q")], ["p"], "m")
        raise AssertionError("expected RateLimited")
    except llm.RateLimited:
        pass


def test_continuation_reads_on_to_the_sentence_end():
    p = Pipeline.__new__(Pipeline)
    p._next = {"g": {("upload-1", 8): "[Doc | 1. TERMS]\ngranted to the said project by the Authority\n"
                                       "as per the Act, the same shall not be charged from the allottee.\nNext clause."}}
    hit = Hit("1", "[Doc | 1. TERMS]\nany increase in the taxes after the expiry of the date, which shall include\n"
                   "granted to the said project by the Authority", "doc.pdf", "4", seq=7, document_id="upload-1")
    assert p._continuation(hit, "g") == "\nas per the Act, the same shall not be charged from the allottee."
    done = Hit("2", "a complete sentence.", "doc.pdf", "4", seq=7)
    assert p._continuation(done, "g") == ""


def test_continuation_keeps_same_filename_uploads_separate(monkeypatch):
    p = Pipeline.__new__(Pipeline)
    p._next = None
    chunks = [Hit("1", "Different policy.", "same.pdf", "1", seq=2, document_id="upload-a"),
              Hit("2", "The correct continuation.", "same.pdf", "1", seq=2, document_id="upload-b")]
    monkeypatch.setattr(p, "chunks", lambda _: chunks)
    hit = Hit("3", "A preceding sentence", "same.pdf", "1", seq=1, document_id="upload-b")
    assert p._continuation(hit, "g") == "\nThe correct continuation."


def test_ambiguous_legacy_documents_have_no_continuation(monkeypatch):
    p = Pipeline.__new__(Pipeline)
    p._next = None
    chunks = [Hit("1", "Policy A.", "same.pdf", "1", seq=0, document_id="legacy-id"),
              Hit("2", "Policy B.", "same.pdf", "1", seq=0, document_id="legacy-id"),
              Hit("3", "Next sentence.", "same.pdf", "1", seq=1, document_id="legacy-id")]
    monkeypatch.setattr(p, "chunks", lambda _: chunks)
    assert not p._neighbours("g")


def test_critic_reads_ocr_glued_numbers_cleanly():
    assert critic._clean("until they attain the age ofsixty- five years") == "until they attain the age of sixty-five years"
