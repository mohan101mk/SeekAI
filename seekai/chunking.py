"""
Section-aware chunking.

Fixed 512-token windows cut clauses in half and give the embedding model no idea where
a passage sits ("within thirty days" of *what*?). Here chunks never cross a section
boundary, and every chunk starts with a header naming the document and its section
path, e.g.

  [RERA Act, 2016 | Chapter III Functions and duties of promoter > 13. No deposit or
   advance to be taken by promoter without first entering into agreement for sale]

Headings are detected generically: CHAPTER lines, short ALL-CAPS lines ("12. DEFECT
LIABILITY:", "SCHEDULE 'C'"), numbered sections that continue the running sequence
("13. (1) A promoter shall not ..."), and decimal sub-clauses ("7.2 Procedure for
taking possession"). For statutes, the side headings lifted out of the margin by the
parser become the section titles. Tables become their own chunks.
"""

import re
from dataclasses import dataclass
from typing import Optional

from .parsing import ParsedDoc

_CHAPTER = re.compile(r"^\s*CHAP\S{0,3}ER\s*[IVXLCH\d]*", re.I)
_SECTION = re.compile(r"^\W{0,3}(\d{1,3})\s*\.\s*(\((?:\d{1,2}|[IlLi1])\)\s*)?([A-Z(“\"'‘])")
_SUBCLAUSE = re.compile(r"^\s*(\d{1,2})\.(\d{1,2})\s+[A-Z\[(]")
_SCHEDULE = re.compile(r"^\s*SCHEDULE\b")


@dataclass
class Chunk:
    text: str
    page_start: int
    page_end: int
    section: str
    kind: str = "text"  # text | table


def _caps_ratio(s: str) -> float:
    letters = [c for c in s if c.isalpha()]
    return sum(c.isupper() for c in letters) / len(letters) if letters else 0.0


def _is_caps_heading(text: str) -> bool:
    t = text.strip()
    words = t.split()
    return 1 <= len(words) <= 12 and len(re.sub(r"[^A-Za-z]", "", t)) >= 4 and _caps_ratio(t) >= 0.8 \
        and not t.startswith(("|", "[")) and "____" not in t and "PART II" not in t


def _clean_title(s: str) -> str:
    s = re.sub(r"\s+", " ", s).strip(" .:-—")
    return s[:120]


def _doc_title(doc: ParsedDoc) -> str:
    for p in doc.pages[:2]:
        for line in p.lines[:15]:
            t = line.text.strip()
            if len(t.split()) >= 2 and _caps_ratio(t) >= 0.8 and len(t) <= 90 and "GAZETTE" not in t.upper():
                return _clean_title(t.title())
    return re.sub(r"[-_]+", " ", doc.file_name.rsplit(".", 1)[0]).strip().title()


def _margin_title(page, top: float) -> str:
    notes = [m for m in page.margin_notes if top - 8 <= m.top <= top + 75 and len(m.text.strip()) > 1]
    words = " ".join(m.text for m in notes)
    words = re.sub(r"[^\w\s,.()'-]", " ", words)
    words = re.sub(r"\s+", " ", words).strip()
    return words


def chunk_document(doc: ParsedDoc, max_tokens: int = 350, overlap_lines: int = 2,
                   title: Optional[str] = None) -> list:
    title = title or _doc_title(doc)
    chunks = []
    chapter, section, sub = "", "", ""
    last_section = 0
    buf, buf_pages = [], []

    def path() -> str:
        return " > ".join(x for x in (chapter, section, sub) if x)

    def flush(keep_overlap: bool = False):
        nonlocal buf, buf_pages
        body = "\n".join(buf).strip()
        if len(re.sub(r"[\W_]", "", body)) >= 20:
            header = f"[{title} | {path()}]" if path() else f"[{title}]"
            chunks.append(Chunk(f"{header}\n{body}", buf_pages[0], buf_pages[-1], path()))
        if keep_overlap:
            buf = buf[-overlap_lines:]
            buf_pages = buf_pages[-overlap_lines:]
        else:
            buf, buf_pages = [], []

    def tokens() -> int:
        return int(sum(len(l.split()) for l in buf) * 1.35)

    pending_chapter = False
    for page in doc.pages:
        for line in page.lines:
            text = line.text.strip()
            if not text:
                continue
            heading = None
            if _CHAPTER.match(text) and len(text.split()) <= 4:
                flush()
                chapter, section, sub = _clean_title(text.upper().replace("CHAPTER", "Chapter ")), "", ""
                pending_chapter = True
                continue
            if pending_chapter and _is_caps_heading(text):
                chapter = _clean_title(f"{chapter} {text.title()}")
                pending_chapter = False
                continue
            pending_chapter = False

            m = _SECTION.match(text)
            if m:
                n = int(m.group(1))
                # continue the running sequence: guards against numbered list items
                if last_section < n <= last_section + 4 or (n == 1 and last_section == 0):
                    caps = _is_caps_heading(text)
                    margin = _margin_title(page, line.top)
                    label = _clean_title(text) if caps else f"{n}." + (f" {_clean_title(margin)}" if margin else "")
                    heading = ("section", label, n)
            if heading is None and _SCHEDULE.match(text) and len(text.split()) <= 4:
                heading = ("section", _clean_title(text), last_section)
            if heading is None and _is_caps_heading(text) and len(text.split()) <= 6 and not _SECTION.match(text):
                heading = ("section", _clean_title(text), last_section)
            if heading is None:
                sm = _SUBCLAUSE.match(text)
                if sm and section.startswith(f"{sm.group(1)}."):
                    heading = ("sub", _clean_title(" ".join(text.split()[:8])), last_section)

            if heading:
                kind, label, n = heading
                flush()
                if kind == "section":
                    section, sub, last_section = label, "", n
                else:
                    sub = label
                if not _is_caps_heading(text):  # numbered sections start with body text: keep it
                    buf.append(text)
                    buf_pages.append(page.number)
                continue

            # join words hyphenated across a line break
            if buf and buf[-1].endswith("-") and text[:1].islower():
                buf[-1] = buf[-1][:-1] + text
            else:
                buf.append(text)
                buf_pages.append(page.number)
            if tokens() >= max_tokens:
                flush(keep_overlap=True)

        for t in page.tables:
            header = f"[{title} | {path()} | table on page {page.number}]"
            chunks.append(Chunk(f"{header}\n{t.markdown()}", page.number, page.number, path(), "table"))
    flush()
    return chunks
