"""
Question router: a cheap, transparent classifier (no LLM call) that decides how much
and what kind of context a question needs.

  numeric    "within how many days", "what percentage", penalties, limits: exact
             figures matter, so lexical (BM25) evidence gets more weight
  table      schedules, payment plans, specifications: wider context so a whole
             schedule fits, lexical weight up
  multi      comparisons and aggregations ("do X and Y agree", "add up to"):
             widest context
  narrative  everything else
"""

import re
from dataclasses import dataclass

_NUMERIC = re.compile(
    r"\b(how (many|much|long|soon|often|high)|within (what|how)|what (percentage|share|rate|fraction|age|size|"
    r"ratio|grade)|maximum|minimum|at most|at least|up to|limit|penalt\w*|days?|months?|years?|per ?cent|"
    r"amount|number of|deadline|age)\b|%", re.I)
_TABLE = re.compile(
    r"\b(schedule|payment plan|instal+ments?|specifi\w*|tiles?|tables?|amenit\w*|flooring|plumbing|windows?|lifts?|"
    r"generator|brick|dado|concrete|structure|balance amount|wall finish|kitchen|meter)\b", re.I)
_MULTI = re.compile(
    r"\b(both|compare|comparison|versus|vs\.?|add up|in total|altogether|sum of|agree|match|differ\w*|"
    r"and who|and how|and what|and when|and under)\b", re.I)


@dataclass(frozen=True)
class Route:
    kind: str
    extra_k: int
    lexical_weight: float


def route_question(question: str) -> Route:
    q = question or ""
    if _MULTI.search(q):
        return Route("multi", 3, 1.0)
    if _TABLE.search(q):
        return Route("table", 2, 1.5)
    if _NUMERIC.search(q):
        return Route("numeric", 1, 1.5)
    return Route("narrative", 0, 1.0)
