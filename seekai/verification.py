"""
Deterministic claim verification.

The LLM answers as a list of claims, each citing a context block and copying the exact
words that support it. Nothing here asks a model whether a claim is true; it checks:

  1. the quote really occurs in the cited block (fuzzy-tolerant of OCR noise, never of
     numbers). If the scan garbled part of the passage and the model quoted it cleanly, the
     longest matching prefix/suffix (at least 60% of the quote) is kept, and the claim must
     rest on that verified span;
  2. every number in the claim occurs in the verified quote, or is the result of a small
     arithmetic expression the model showed ("15+15+15+15=60") whose operands do.

A claim that fails is dropped before the user sees it. If nothing survives, SeekAI
refuses instead of answering.
"""

import ast
import math
import operator
import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Optional

from .matching import contains, longest_matching_span, numbers_in

_ORDINALS = {w: i for i, w in enumerate(
    "zeroth first second third fourth fifth sixth seventh eighth ninth tenth".split())}


@dataclass
class Claim:
    text: str
    chunk: Optional[int]          # index into the context list
    quote: str = ""
    calc: str = ""
    verified: bool = False
    reason: str = ""
    numbers_checked: list = field(default_factory=list)
    partial: bool = False         # only a prefix/suffix of the quote was found (OCR-garbled source)
    anchored: bool = False        # the model's quote was unusable; checked against the source sentence instead


def _source_numbers(text: str) -> set:
    nums = set(numbers_in(text))
    nums.update(float(v) for w, v in _ORDINALS.items() if re.search(rf"\b{w}\b", text.lower()))
    return nums


_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}


def _eval_arith(expr: str):
    """Safely evaluate '15+15+15+15' style arithmetic; returns (value, operands) or None."""
    expr = expr.replace("×", "*").replace("x", "*").replace("%", "").replace(",", "")
    try:
        tree = ast.parse(expr, mode="eval")
    except SyntaxError:
        return None
    operands = []

    def ev(node):
        if isinstance(node, ast.Expression):
            return ev(node.body)
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            operands.append(float(node.value))
            return float(node.value)
        if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
            return _OPS[type(node.op)](ev(node.left), ev(node.right))
        raise ValueError("unsupported")

    try:
        return ev(tree), operands
    except (ValueError, ZeroDivisionError, OverflowError, RecursionError):
        return None


def _close(a: float, b: float) -> bool:
    return math.isclose(a, b, rel_tol=1e-12, abs_tol=1e-9)


_REJECTED_FIGURE = re.compile(r"\b(?:not|rather than|instead of)\s+([^,;:.!?]+?)(?=\s+(?:but|rather|instead)\b|[,;:.!?]|$)", re.I)
_EXPLICIT_NEGATION = re.compile(r"\b(not|no|never|cannot|neither|nor)\b|n['’]t\b", re.I)
_PROHIBITION = re.compile(r"\b(prohibited|forbidden|barred|ineligible|excluded|disallowed)\b", re.I)


def verify_claim(claim: Claim, context_texts: list, question: str = "") -> Claim:
    claim.verified = False
    claim.reason = ""
    if claim.chunk is None or not (0 <= claim.chunk < len(context_texts)):
        claim.reason = "cites no context block"
        return claim
    source = context_texts[claim.chunk]
    quoted = claim.quote  # the part of the quote that is verifiably in the source
    if claim.quote and _ELLIPSIS.search(claim.quote):
        # an elided quote ("shall hold office ... not be eligible"): every substantial fragment
        # must be in the cited block; the verified quote is those fragments only
        frags = [f.strip(" ,;:") for f in _ELLIPSIS.split(claim.quote)]
        frags = [f for f in frags if len(f.split()) >= 4]
        if frags and max(len(f.split()) for f in frags) >= 6 and all(contains(source, f) for f in frags):
            quoted = " ".join(frags)
    if quoted is not claim.quote:
        pass  # elided quote: every fragment already verified in the cited block
    elif not claim.quote or not contains(source, claim.quote):
        # the model sometimes cites the wrong block: accept the quote if another block has it
        alt = next((i for i, t in enumerate(context_texts) if claim.quote and contains(t, claim.quote)), None)
        if alt is not None:
            claim.chunk, source = alt, context_texts[alt]
        else:
            # the model may have quoted clean text over a garbled OCR stretch: keep the longest
            # prefix/suffix (>= 60% of the quote) that is in the cited block, and nothing else
            span = longest_matching_span(source, claim.quote) if claim.quote else ""
            if span and _claim_supported_by(claim.text, span, claim.quote):
                quoted = span
                claim.partial = True
            else:
                # last resort: the model's quote is unusable (stitched fragments, paraphrase). Check the
                # claim against the source sentence that carries all of its numbers and most of its words.
                anchor = reanchor(claim.text, source)
                if not anchor:  # like exact quotes, accept the sentence from another retrieved block
                    for i, t in enumerate(context_texts):
                        if i != claim.chunk and (anchor := reanchor(claim.text, t)):
                            claim.chunk, source = i, t
                            break
                if not anchor:
                    claim.reason = "quote not found in the cited text"
                    return claim
                quoted = anchor
                claim.anchored = True

    available = _source_numbers(quoted)
    derived = set()
    if claim.calc:
        expression = claim.calc.split("=")[0]
        res = _eval_arith(expression)
        operands = set(numbers_in(quoted))  # operands must come from the verified quote itself
        source_numbers = numbers_in(source)
        if (res and all(any(_close(o, a) for a in operands) for o in res[1])
                and all(sum(_close(o, n) for n in source_numbers) >= count
                        for o, count in Counter(res[1]).items())):
            derived.add(res[0])
            derived.update(res[1])
            if len(res[1]) > 1 and re.fullmatch(r"[\d.,%+\s]+", expression):
                derived.add(float(len(res[1])))
    # A correction may restate the question's (wrong) figure to refute it: "not 25% but ten per cent".
    # Allowed only in a negating claim that also states a figure the source supports.
    claim_nums = numbers_in(claim.text)
    from_question = set()
    if question and any(any(_close(n, a) for a in available) for n in claim_nums):
        negated_numbers = [n for phrase in _REJECTED_FIGURE.findall(claim.text) for n in numbers_in(phrase)]
        from_question = {n for n in numbers_in(question) if any(_close(n, negated) for negated in negated_numbers)}
    for n in claim_nums:
        claim.numbers_checked.append(n)
        if not any(_close(n, a) for a in available | derived | from_question):
            claim.reason = f"number {n:g} is not in the cited text"
            return claim
    if (_EXPLICIT_NEGATION.search(claim.text) and not (_EXPLICIT_NEGATION.search(quoted) or _PROHIBITION.search(quoted))
            and not from_question):
        claim.reason = "negation is not supported by the verified quote"
        return claim
    claim.quote = quoted
    claim.verified = True
    return claim


_ELLIPSIS = re.compile(r"\s*(?:\.\s?\.\s?\.|…)\s*")

_STOP = set("the a an of to in on for by and or is are be been was were with as at that this which who "
             "it its under any such shall may must can from".split())


def _content(text: str) -> set:
    return {w for w in re.findall(r"[a-z]{4,}", text.lower()) if w not in _STOP}


def _claim_supported_by(claim: str, span: str, full_quote: str) -> bool:
    """For a partial quote: the claim's content words that the quote covers at all must mostly
    come from the verified span, not from the unmatched remainder."""
    covered = _content(claim) & _content(full_quote)
    if not covered:
        return False
    return len(covered & _content(span)) / len(covered) >= 0.75


def _stems(text: str) -> set:
    return {w[:5] for w in _content(text)}


def reanchor(claim: str, source: str, min_cover: float = 0.6) -> str:
    """
    The source sentence (or two adjacent sentences) that contains every number in the claim
    and at least `min_cover` of its content words (5-letter stems, so 'adjudged' matches
    'adjudging'), or "" if none does.
    """
    want = _stems(claim)
    nums = numbers_in(claim)
    if len(want) < 3:
        return ""
    sents = [x.strip() for x in re.split(r"(?<=[.;:])\s+|\n(?=\S)", source) if len(x.strip()) > 20]
    cands = sents + [a + " " + b for a, b in zip(sents, sents[1:])]
    best, best_cover = "", 0.0
    for sent in cands:
        cover = len(want & _stems(sent)) / len(want)
        if cover < min_cover or cover <= best_cover:
            continue
        have = numbers_in(sent) + [v for v in _ORDINALS_IN(sent)]
        if all(any(_close(n, h) for h in have) for n in nums):
            best, best_cover = sent, cover
    return best


def _ORDINALS_IN(text: str) -> list:
    return [float(_ORDINALS[w]) for w in re.findall(r"[a-z]+", text.lower()) if w in _ORDINALS]


def verify(claims: list, context_texts: list, question: str = "") -> list:
    return [verify_claim(c, context_texts, question) for c in claims]
