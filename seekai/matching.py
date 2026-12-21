"""
Text matching used by the eval harness and the golden-set verifier.

Evidence quotes are written in clean English; sources are PDFs whose text layers have
curly quotes, hyphenated line breaks and (for scans) the odd OCR slip or glued word
("ofthe"). `contains` tolerates that noise but NOT a parser that has lost word
boundaries wholesale: text whose average "word" is implausibly long is treated as
unreadable, which is exactly the parse failure we want the harness to catch.
"""

import re
from difflib import SequenceMatcher

_TRANS = str.maketrans({
    "‘": "'", "’": "'", "“": '"', "”": '"', "–": "-", "—": "-",
    " ": " ", "₹": " rs ", "­": "",
})


def norm(text: str) -> str:
    """Lower-case, unify quotes/dashes, join hyphenated line breaks, drop punctuation."""
    s = (text or "").translate(_TRANS).lower()
    s = re.sub(r"(\w)-\s*\n\s*(\w)", r"\1\2", s)
    s = re.sub(r"(?<=\d),(?=\d)", "", s)
    s = re.sub(r"(?<![\w.])[-−](?=\d)", "minus ", s)
    s = re.sub(r"[^\w%.$/]+", " ", s)
    s = re.sub(r"(?<!\d)\.|\.(?!\d)", " ", s)  # keep decimal points only
    return re.sub(r"\s+", " ", s).strip()


def word_boundaries_ok(normed: str) -> bool:
    """English averages ~5 characters a word; text averaging 9+ has lost its spaces."""
    tokens = normed.split()
    return bool(tokens) and len(normed) / len(tokens) < 9


def contains(haystack: str, quote: str, fuzzy: float = 0.9) -> bool:
    """
    True when the quote is in the haystack, allowing for:
      * normalisation differences (quotes, dashes, punctuation, line breaks),
      * a few OCR slips (>= 90% of the quote's words found in order),
      * glued words ("ofthe") in otherwise readable text.
    """
    q, h = norm(quote), norm(haystack)
    if not q or not h:
        return False
    for match in re.finditer(r"(?<![\w.])" + re.escape(q) + r"(?![\w.])", h):
        if q[0].isdigit() and h[:match.start()].endswith("minus "):
            continue
        return True
    readable = word_boundaries_ok(h)
    qt, ht = q.split(), h.split()
    q_flat = "".join(qt)
    critical = _critical_signature(q)
    # Glued words are allowed, but never match a fragment of a word or number.
    if readable and len(qt) > 1:
        flat = "".join(ht)
        if q_flat in flat:
            starts = {0: 0}
            pos = 0
            for i, token in enumerate(ht, 1):
                pos += len(token)
                starts[pos] = i
            for match in re.finditer(re.escape(q_flat), flat):
                if match.start() in starts and match.end() in starts:
                    first = starts[match.start()]
                    if q[0].isdigit() and first and ht[first - 1] == "minus":
                        continue
                    candidate = " ".join(ht[first:starts[match.end()]])
                    if _critical_signature(candidate) == critical:
                        return True
    if len(qt) < 4 or not readable:
        return False
    # Anchor on the quote's most distinctive words, then align only a quote-sized window
    # around each anchor (aligning against the whole document would let common words
    # scattered across pages add up to a false match).
    anchors = set(sorted(set(qt), key=len, reverse=True)[:3])
    for i, tok in enumerate(ht):
        if tok not in anchors:
            continue
        a_pos = qt.index(tok)
        lo = max(0, i - a_pos - 4)
        window = ht[lo:i - a_pos + len(qt) + 4]
        flat = "".join(window)
        m = SequenceMatcher(None, qt, window, autojunk=False)
        blocks = [b for b in m.get_matching_blocks() if b.size]
        if not blocks:
            continue
        begin = max(0, blocks[0].b - blocks[0].a)
        end = blocks[-1].b + len(qt) - blocks[-1].a
        starts_after_minus = q[0].isdigit() and begin > 0 and window[begin - 1] == "minus"
        if (sum(b.size for b in blocks) / len(qt) >= fuzzy
                and not starts_after_minus and _critical_signature(" ".join(window[begin:end])) == critical):
            return True
        # Glued words ("ofthe") and OCR slips ("prevrous") break token alignment but not
        # character alignment: compare against a quote-length slice at the anchor's offset.
        base = len("".join(window[: i - lo])) - len("".join(qt[:a_pos]))
        span = int(len(q_flat) * 1.15) + 2  # room for a margin note pasted into the line
        for s in range(max(0, base - 6), max(0, base + 7)):
            sm = SequenceMatcher(None, q_flat, flat[s:s + span], autojunk=False)
            matches = [b for b in sm.get_matching_blocks() if b.size]
            if not matches or sum(b.size for b in matches) / len(q_flat) < 0.93:
                continue
            begin = s + max(0, matches[0].b - matches[0].a)
            end = s + matches[-1].b + len(q_flat) - matches[-1].a
            pos = 0
            candidate = []
            first = None
            for j, token in enumerate(window):
                if pos < end and pos + len(token) > begin:
                    if first is None:
                        first = j
                    candidate.append(token)
                pos += len(token)
            if q[0].isdigit() and first and window[first - 1] == "minus":
                continue
            if _critical_signature(" ".join(candidate)) == critical:
                return True
    return False


def _edits_le1(a: str, b: str) -> bool:
    if a == b:
        return True
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b)) <= 1
    if len(a) > len(b):
        a, b = b, a
    i = 0
    while i < len(a) and a[i] == b[i]:
        i += 1
    return a[i:] == b[i + 1:]


_CRITICAL_WORDS = set(
    "first second third fourth fifth sixth seventh eighth ninth tenth one two three four five six seven "
    "eight nine ten eleven twelve fifteen twenty thirty forty fifty sixty seventy eighty ninety hundred "
    "thousand lakh crore not no never".split())


# --------------------------------------------------------------------------- numbers
_UNITS = {w: i for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
    "fifteen sixteen seventeen eighteen nineteen".split())}
_TENS = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70,
         "eighty": 80, "ninety": 90}
_SCALES = {"hundred": 100, "thousand": 1000, "lakh": 100000, "lakhs": 100000, "crore": 10_000_000, "crores": 10_000_000}
_NUMBER_WORD = re.compile(r"[a-z]+")


_COMPOUND = re.compile(r"\b([a-z]{4,7})-(one|two|three|four|five|six|seven|eight|nine)\b")


def _repair_compound(m: re.Match) -> str:
    """Typo'd tens in a hyphenated compound ("forth-five" in a signed contract) -> "forty-five".
    Only inside an X-unit compound, where the hyphen and the unit make the reading unambiguous."""
    head, unit = m.group(1), m.group(2)
    if head not in _TENS:
        for tens in _TENS:
            if len(head) >= 5 and abs(len(head) - len(tens)) <= 1 and _edits_le1(head, tens):
                head = tens
                break
    return f"{head}-{unit}"


_NUMWORDS = "zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|" \
            "sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|thousand"
# OCR glues short function words onto numbers ("a period ofsixty days", "withinthirty days")
# only number words of 5+ letters, so ordinary words never split ("often" is not "of ten")
_GLUED = re.compile(r"\b(of|in|to|by|for|the|and|within|than|upto|about)("
                    + "|".join(w for w in _NUMWORDS.split("|") if len(w) >= 5) + r")\b")


# single-letter OCR confusions inside a number word ("within thiity days" in a scanned Act).
# Only these pairs, and only words of 5+ letters, so real words never turn into numbers
# ("fifth" is not "fifty": h/y is not an OCR confusion).
_OCR_PAIRS = {("i", "r"), ("r", "i"), ("l", "i"), ("i", "l"), ("1", "i"), ("1", "l"), ("c", "e"), ("e", "c"),
              ("0", "o"), ("n", "u"), ("u", "n"), ("t", "f"), ("f", "t")}
_LONG_NUMWORDS = [w for w in _NUMWORDS.split("|") if len(w) >= 5]


def _repair_ocr_number(m: re.Match) -> str:
    w = m.group(0)
    for target in _LONG_NUMWORDS:
        if len(target) == len(w) and w != target:
            diff = [(a, b) for a, b in zip(w, target) if a != b]
            if len(diff) == 1 and diff[0] in _OCR_PAIRS:
                return target
    return w


_OCR_WORD = re.compile(r"\b[a-z01]{5,8}\b")


def _critical_signature(text: str) -> list:
    """Preserve the order of numeric tokens, ordinals and negations in a matched span."""
    text = _GLUED.sub(r"\1 \2", _OCR_WORD.sub(_repair_ocr_number, text))
    tokens = re.findall(r"\d+(?:\.\d+)?|[a-z]+", text)
    return [t for t in tokens if t[0].isdigit() or t in _CRITICAL_WORDS or t in _UNITS
            or t in {"cannot", "neither", "nor", "minus"}]


def _word_numbers(text: str) -> list:
    """'forty-five' -> 45, 'ten thousand' -> 10000, 'sixty-seven' -> 67, 'five' -> 5."""
    out, cur, total, active = [], 0, 0, False
    text = _OCR_WORD.sub(_repair_ocr_number, text.lower())
    text = _GLUED.sub(r"\1 \2", _COMPOUND.sub(_repair_compound, text))
    for w in _NUMBER_WORD.findall(text.replace("-", " ")) + ["<end>"]:
        if w in _UNITS:
            cur += _UNITS[w]
            active = True
        elif w in _TENS:
            cur += _TENS[w]
            active = True
        elif w in _SCALES and active:
            scale = _SCALES[w]
            if scale == 100:
                cur *= 100
            else:
                total += cur * scale
                cur = 0
        elif w == "and" and active and (cur >= 100 or total >= 100):
            continue
        else:
            if active:
                out.append(float(total + cur))
            cur, total, active = 0, 0, False
    return out


def numbers_in(text: str) -> list:
    t = re.sub(r"(?<=\d),(?=\d)", "", text or "")
    t = t.replace("−", "-")
    nums = [float(x) for x in re.findall(r"(?<![\w.])(-?\d+(?:\.\d+)?)", t)]
    # "10k" / "1 lakh" style amounts
    for val, unit in re.findall(r"(?<![\w.])(-?\d+(?:\.\d+)?)\s*(k|lakh|lakhs|crore|crores)\b", t.lower()):
        nums.append(float(val) * {"k": 1000, "lakh": 1e5, "lakhs": 1e5, "crore": 1e7, "crores": 1e7}[unit])
    return nums + _word_numbers(t)


def term_present(answer: str, term: str) -> bool:
    """A must_include term; 'a|b' means either alternative is acceptable."""
    a = norm(answer)
    for alt in term.split("|"):
        token = norm(alt)
        if token and re.search(r"(?<![\w.])" + re.escape(token) + r"(?![\w.])", a):
            return True
    return False


def longest_matching_span(haystack: str, quote: str, min_fraction: float = 0.6) -> str:
    """
    The longest prefix or suffix of `quote` (cut at word boundaries, at least `min_fraction`
    of its words) that `contains` finds in `haystack`, or "" if none.

    Models often quote the clean text where the scan's OCR is garbled ("adjudicating officer"
    vs "a dj u e a tin g o f"). The verified part is the span that really is in the source;
    callers must check claims against that span only, never against the unmatched remainder.
    """
    words = quote.split()
    n = len(words)
    if n < 8:
        return ""
    for k in range(n - 1, max(int(n * min_fraction), 6) - 1, -1):
        for span in (" ".join(words[:k]), " ".join(words[n - k:])):
            if contains(haystack, span):
                return span
    return ""

