"""
Layout-aware document parsing.

Why not just SimpleDirectoryReader? On a scanned statute (gazette copy with an OCR text
layer) pypdf returns words with no spaces between them ("Providedthatdifferentdates"),
which no embedding model can use. This parser rebuilds the page from word boxes:

  * lines are rebuilt from word positions, following the slant of skewed scans;
  * marginal notes (the side headings statutes print in the margin) are lifted out of
    the body text, where they would otherwise be spliced mid-sentence, and kept as
    section titles;
  * running headers/footers repeated across pages ("THE GAZETTE OF INDIA ...",
    "Scanned by CamScanner") are dropped;
  * ruled tables are extracted as rows (and later stored as Markdown chunks);
  * pages without a usable text layer are OCR'd (RapidOCR), when ocr="auto".
"""

import logging
import os
import re
import statistics
import time
from dataclasses import dataclass, field
from difflib import SequenceMatcher
from typing import Optional

from .config import MAX_DOCUMENT_CHARS, MAX_DOCUMENT_PAGES

log = logging.getLogger("seekai.parsing")


@dataclass
class Line:
    text: str
    top: float = 0.0
    x0: float = 0.0


@dataclass
class Table:
    rows: list  # list[list[str]]
    top: float = 0.0

    def markdown(self) -> str:
        rows = [[(c or "").replace("\n", " ").strip() for c in r] for r in self.rows]
        width = max(len(r) for r in rows)
        rows = [r + [""] * (width - len(r)) for r in rows]
        out = ["| " + " | ".join(rows[0]) + " |", "|" + "---|" * width]
        out += ["| " + " | ".join(r) + " |" for r in rows[1:]]
        return "\n".join(out)


@dataclass
class Page:
    number: int
    lines: list = field(default_factory=list)          # list[Line], reading order
    margin_notes: list = field(default_factory=list)   # list[Line]
    tables: list = field(default_factory=list)         # list[Table]
    method: str = "text"                               # text | ocr | reader

    @property
    def text(self) -> str:
        return "\n".join(l.text for l in self.lines)


@dataclass
class ParsedDoc:
    file_name: str
    pages: list
    seconds: float = 0.0
    ocr_pages: int = 0

    @property
    def text(self) -> str:
        parts = []
        for p in self.pages:
            parts.append(p.text)
            parts += [t.markdown() for t in p.tables]
        return "\n".join(parts)


def readable(text: str) -> bool:
    """Enough text, and words of plausible length (lost spaces make giant 'words')."""
    words = re.findall(r"\S+", text)
    if len(words) < 8:
        return False
    alpha = sum(ch.isalpha() for ch in text) / max(1, len(text.replace(" ", "")))
    return statistics.mean(len(w) for w in words) < 9 and alpha > 0.5


# --------------------------------------------------------------------------- PDF
def _group_lines(words: list) -> list:
    """Words -> lines. Process left to right so each line follows its own slant."""
    lines = []  # each: list of words
    for w in sorted(words, key=lambda w: w["x0"]):
        h = max(4.0, w["bottom"] - w["top"])
        best, best_d = None, None
        for ln in lines:
            last = ln[-1]
            if last["x1"] > w["x0"] + 2:
                continue
            d = abs(last["top"] - w["top"])
            if d <= 0.6 * h and (best_d is None or d < best_d):
                best, best_d = ln, d
        if best is None:
            lines.append([w])
        else:
            best.append(w)
    lines.sort(key=lambda ln: min(x["top"] for x in ln))
    return lines


def _segments(line: list, gap: float = 12.0) -> list:
    segs = [[line[0]]]
    for w in line[1:]:
        if w["x0"] - segs[-1][-1]["x1"] > gap:
            segs.append([w])
        else:
            segs[-1].append(w)
    return segs


def _join(words: list) -> str:
    return " ".join(w["text"] for w in words)


_CLAUSE_NO = re.compile(r"^\(?(\d{1,3}(\.\d{1,2})?|[ivxIVX]{1,4}|[a-z])[.)]?$")


def _edge(values: list, low: bool, bin_width: float = 6.0) -> float:
    """Most common 6-pt bin of line starts (or ends); its outermost value is the body edge."""
    bins = {}
    for v in values:
        bins.setdefault(int(v // bin_width), []).append(v)
    top = max(bins.values(), key=len)
    # paragraph indents form a second, smaller cluster just inside the edge: take the outer one
    # only when it is reasonably populated
    key = int(top[0] // bin_width)
    for k in sorted(bins, reverse=not low):
        if (k < key if low else k > key) and len(bins[k]) >= max(3, 0.5 * len(top)) and abs(k - key) * bin_width < 40:
            top = bins[k]
            break
    return min(top) if low else max(top)


def _split_margins(words: list, page_width: float):
    """Body column = where the wide segments are; words fully outside it are margin notes."""
    lines = _group_lines(words)
    wide = [s for ln in lines for s in _segments(ln) if s[-1]["x1"] - s[0]["x0"] > 0.3 * page_width]
    if len(wide) < 5:
        return words, []
    # The body's edges are where most wide lines start and end (justified text). Lines that
    # begin with a margin note start further out, but they are the minority on any page.
    body_left = _edge([s[0]["x0"] for s in wide], low=True)
    body_right = _edge([s[-1]["x1"] for s in wide], low=False)
    body, margin = [], []
    for w in words:
        # clause numbers ("12.", "7.1", "(iv)") hang in the margin but belong to the line
        if _CLAUSE_NO.match(w["text"]):
            body.append(w)
        elif w["x1"] < body_left - 1 or w["x0"] > body_right + 1:
            margin.append(w)
        else:
            body.append(w)
    return body, margin


def _pdf_text_page(page, number: int) -> Page:
    words = page.extract_words(x_tolerance=1.5, y_tolerance=2, keep_blank_chars=False)
    if len(words) > 50_000:
        raise ValueError("PDF page contains too many words.")
    tables = []
    try:
        for t in page.find_tables():
            rows = t.extract()
            if rows and len(rows) >= 2 and sum(bool((c or "").strip()) for r in rows for c in r) >= 3:
                tables.append(Table(rows=rows, top=t.bbox[1]))
                x0, top, x1, bottom = t.bbox
                words = [w for w in words if not (x0 - 1 <= w["x0"] and w["x1"] <= x1 + 1
                                                  and top - 1 <= w["top"] and w["bottom"] <= bottom + 1)]
    except Exception as exc:  # malformed drawing ops: keep the text, skip tables
        log.debug("table detection failed on page %s: %s", number, exc)
    if not words:
        return Page(number=number, tables=tables)
    body, margin = _split_margins(words, page.width)
    lines = [Line(_join(ln), min(w["top"] for w in ln), ln[0]["x0"]) for ln in _group_lines(body)]
    notes = [Line(_join(ln), min(w["top"] for w in ln), ln[0]["x0"]) for ln in _group_lines(margin)]
    return Page(number=number, lines=lines, margin_notes=notes, tables=tables)


_ocr_engine = None


def _ocr_page(pdf_path: str, index: int, number: int) -> Page:
    global _ocr_engine
    import pypdfium2 as pdfium

    if _ocr_engine is None:
        from rapidocr_onnxruntime import RapidOCR

        _ocr_engine = RapidOCR()
    pdf = pdfium.PdfDocument(pdf_path)
    try:
        page = pdf[index]
        scale = 2.2
        width = page.get_width() * scale
        if width * page.get_height() * scale > 25_000_000:
            raise ValueError("PDF page is too large to OCR safely.")
        result, _ = _ocr_engine(page.render(scale=scale).to_numpy())
    finally:
        pdf.close()
    words = []
    for box, text, conf in result or []:
        if conf < 0.5:
            continue
        xs, ys = [p[0] for p in box], [p[1] for p in box]
        words.append({"text": text, "x0": min(xs), "x1": max(xs), "top": min(ys), "bottom": max(ys)})
    if not words:
        return Page(number=number, method="ocr")
    body, margin = _split_margins(words, width)
    lines = [Line(_join(ln), min(w["top"] for w in ln) / scale, ln[0]["x0"] / scale) for ln in _group_lines(body)]
    notes = [Line(_join(ln), min(w["top"] for w in ln) / scale, ln[0]["x0"] / scale) for ln in _group_lines(margin)]
    return Page(number=number, lines=lines, margin_notes=notes, method="ocr")


def _letters(s: str) -> str:
    return re.sub(r"[^a-z]", "", s.lower())


def _drop_running_heads(pages: list, heights: dict) -> None:
    """Remove header/footer lines that repeat (fuzzily) on many pages."""
    if len(pages) < 4:
        return
    bands = {}
    for p in pages:
        h = heights.get(p.number) or 842
        bands[p.number] = [l for l in p.lines if (l.top < 0.13 * h or l.top > 0.9 * h) and _letters(l.text)]
    need = max(3, int(0.3 * len(pages)))
    drop = set()
    for p in pages:
        for l in bands[p.number]:
            key = _letters(l.text)
            if len(key) < 3:
                continue
            hits = sum(any(SequenceMatcher(None, key, _letters(o.text)).ratio() >= 0.75 for o in bands[q.number])
                       for q in pages if q.number != p.number)
            if hits >= need:
                drop.add(id(l))
    for p in pages:
        p.lines = [l for l in p.lines if id(l) not in drop and not re.fullmatch(r"[\W\dl|I]{0,6}", l.text.strip())]


def parse_pdf(path: str, ocr: str = "auto") -> ParsedDoc:
    import pdfplumber

    t0 = time.perf_counter()
    pages, heights, n_ocr = [], {}, 0
    extracted_chars = 0
    with pdfplumber.open(path) as pdf:
        if len(pdf.pages) > MAX_DOCUMENT_PAGES:
            raise ValueError("PDF contains too many pages.")
        for i, pg in enumerate(pdf.pages):
            number = i + 1
            heights[number] = pg.height
            page = _pdf_text_page(pg, number) if ocr != "force" else Page(number=number)
            if ocr == "force" or (ocr == "auto" and not readable(page.text) and not page.tables):
                try:
                    ocr_page = _ocr_page(path, i, number)
                    if ocr == "force" or len(ocr_page.text) > len(page.text):
                        page = ocr_page
                        n_ocr += 1
                except Exception as exc:
                    log.warning("OCR failed on page %s: %s", number, exc)
            pages.append(page)
            extracted_chars += len(page.text) + sum(len(t.markdown()) for t in page.tables)
            if extracted_chars > MAX_DOCUMENT_CHARS:
                raise ValueError("PDF contains too much extracted text.")
    _drop_running_heads(pages, heights)
    return ParsedDoc(os.path.basename(path), pages, round(time.perf_counter() - t0, 2), n_ocr)


def parse_file(path: str, ocr: str = "auto") -> ParsedDoc:
    """Layout-aware for PDFs; other formats go through LlamaIndex's readers, one page per document."""
    if path.lower().endswith(".pdf"):
        return parse_pdf(path, ocr=ocr)
    from llama_index.core import SimpleDirectoryReader

    t0 = time.perf_counter()
    docs = SimpleDirectoryReader(input_files=[path]).load_data()
    pages = []
    for i, d in enumerate(docs, 1):
        label = d.metadata.get("page_label")
        number = int(label) if str(label or "").isdigit() else i
        pages.append(Page(number=number, lines=[Line(t) for t in (d.text or "").split("\n")], method="reader"))
    return ParsedDoc(os.path.basename(path), pages, round(time.perf_counter() - t0, 2))


def parse_basic(path: str) -> ParsedDoc:
    """The legacy parser, wrapped in the same shape (for diagnostics and ablations)."""
    from llama_index.core import SimpleDirectoryReader

    t0 = time.perf_counter()
    docs = SimpleDirectoryReader(input_files=[path]).load_data()
    pages = [Page(number=i, lines=[Line(t) for t in (d.text or "").split("\n")], method="reader")
             for i, d in enumerate(docs, 1)]
    return ParsedDoc(os.path.basename(path), pages, round(time.perf_counter() - t0, 2))


def page_of(doc: ParsedDoc, number: int) -> Optional[Page]:
    return next((p for p in doc.pages if p.number == number), None)
