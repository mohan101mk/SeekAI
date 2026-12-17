"""
Second-stage claim check: does the cited passage really say this, about the thing asked?

The deterministic verifier (verification.py) proves a quote exists and every number is in
the source. It cannot see a *real* quote used for the wrong situation: a sentence about
'person' cited for 'family', or a general tax clause cited where the passage's next proviso
says the opposite for taxes after the completion date. A separate model judges each claim
against a window of the cited passage around its quote.

The critic only removes claims, it never adds or rewrites them. If it fails (rate limit,
bad JSON) the answer goes out with the deterministic checks alone, and the claims are
marked "critic: unavailable".
"""

import json
import logging
import re

from . import llm

log = logging.getLogger("seekai")

# The app degrades gracefully when the critic is unavailable; evals set STRICT so that a rate
# limit stops the run instead of silently mixing checked and unchecked answers.
STRICT = False

POLICY = """You check answers that were produced from documents. For each CLAIM you get the user's
QUESTION, the claim, and the PASSAGE the claim cites. Passages may come from scanned pages:
OCR slips such as glued words or odd characters are normal and are never a reason to reject.

SUPPORTED = true only if a careful reader of the passage would agree that it states the claim,
or that the claim follows from figures in the passage by simple arithmetic or counting.
SUPPORTED = false if the claim:
- applies a sentence about a different situation, party, defined term or condition to the one asked about;
- drops a condition or exception the passage attaches ("shall not", "except", "after the expiry of", "provided that");
- says something the passage contradicts, or goes beyond what the passage says.

RELEVANT = true if the claim helps answer the question asked, including correcting a false
assumption in the question. RELEVANT = false if it answers a different question.

Reply with JSON only:
{"claims": [{"id": 1, "supported": true, "relevant": true, "reason": "at most 15 words"}]}"""


def _window(block: str, quote: str, size: int = 1600) -> str:
    """The lines of `block` around the line that best matches `quote`, up to ~size characters."""
    lines = [l for l in block.split("\n") if l.strip()]
    if len(block) <= size or not lines:
        return block[:size]
    q = set(re.findall(r"[a-z]{3,}", quote.lower()))
    scores = [len(q & set(re.findall(r"[a-z]{3,}", l.lower()))) for l in lines]
    best = max(range(len(lines)), key=scores.__getitem__)
    lo = hi = best
    text = lines[best]
    while len(text) < size and (lo > 0 or hi < len(lines) - 1):
        if lo > 0:
            lo -= 1
        if hi < len(lines) - 1:
            hi += 1
        text = "\n".join(lines[lo:hi + 1])
    header = lines[0] if lo > 0 and lines[0].startswith("[") else ""  # keep the "[Doc | Section]" header
    return ((header + "\n…\n") if header else "") + text[: size + 200]


_HYPHEN_BREAK = re.compile(r"(\w)- (\w)")  # "sixty- five" (a hyphen split across a line in a scan)


def _clean(text: str) -> str:
    """Undo the OCR slips that change meaning for a reader: glued number words ("ofsixty" ->
    "of sixty") and hyphens split at line ends ("sixty- five" -> "sixty-five")."""
    from .matching import _GLUED
    return _HYPHEN_BREAK.sub(r"\1-\2", _GLUED.sub(r"\1 \2", text))


def review(question: str, claims: list, context_texts: list, model: str) -> list:
    """
    Judge each claim. Returns one dict per claim: {"supported", "relevant", "reason"}, or
    None for every claim if the critic could not run.
    """
    if not claims:
        return []
    parts = [f"QUESTION: {question}"]
    for i, c in enumerate(claims, 1):
        block = context_texts[c.chunk] if c.chunk is not None and 0 <= c.chunk < len(context_texts) else ""
        parts.append(f"CLAIM {i}: {c.text}\nPASSAGE {i}:\n{_clean(_window(block, c.quote))}")
    messages = [{"role": "system", "content": POLICY}, {"role": "user", "content": "\n\n".join(parts)}]
    try:
        out = llm.complete(messages, model, json_mode=True, max_tokens=900).text
        data = json.loads(out[out.find("{"): out.rfind("}") + 1])
        verdicts = {int(v.get("id", 0)): v for v in data.get("claims", []) if isinstance(v, dict)}
    except llm.RateLimited:
        if STRICT:
            raise
        log.warning("critic rate limited; answering with deterministic checks only")
        return [None] * len(claims)
    except Exception as exc:  # the critic is an extra safeguard; never fail the answer because of it
        log.warning("critic unavailable: %s", exc)
        return [None] * len(claims)
    res = []
    for i in range(1, len(claims) + 1):
        v = verdicts.get(i)
        if v is None:
            res.append(None)
            continue
        res.append({"supported": bool(v.get("supported", True)), "relevant": bool(v.get("relevant", True)),
                    "reason": str(v.get("reason", ""))[:160]})
    return res
