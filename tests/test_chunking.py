from seekai.chunking import chunk_document
from seekai.parsing import Line, Page, ParsedDoc, Table, readable


def doc():
    p1 = Page(1, lines=[Line("AGREEMENT FOR SALE", 10), Line("1. TERMS:", 50),
                        Line("1.1 The Promoter agrees to sell the Apartment to the Allottee on these terms.", 60),
                        Line("2. MODE OF PAYMENT:", 120),
                        Line("The Allottee shall pay by cheque or online transfer within the stipulated time.", 130)])
    p2 = Page(2, lines=[Line("SCHEDULE 'C'", 10), Line("1. 20% of the BALANCE AMOUNT - at the time of foundation.", 20),
                        Line("2. 10% of the BALANCE AMOUNT - at the time of possession.", 30)],
              tables=[Table(rows=[["Item", "Price"], ["Garage", "100"]])])
    return ParsedDoc("agreement.pdf", [p1, p2])


def test_chunks_respect_sections_and_carry_headers():
    chunks = chunk_document(doc())
    sections = [c.section for c in chunks]
    assert any(s.startswith("2. MODE OF PAYMENT") for s in sections)
    pay = next(c for c in chunks if c.section.startswith("2. MODE OF PAYMENT"))
    assert pay.text.startswith("[Agreement For Sale | 2. MODE OF PAYMENT")
    assert "cheque" in pay.text and "Promoter agrees" not in pay.text


def test_numbered_list_items_do_not_become_sections():
    chunks = chunk_document(doc())
    sched = [c for c in chunks if c.section.startswith("SCHEDULE") and c.kind == "text"]
    assert len(sched) == 1 and "20%" in sched[0].text and "10%" in sched[0].text


def test_tables_become_their_own_chunks():
    tables = [c for c in chunk_document(doc()) if c.kind == "table"]
    assert len(tables) == 1 and "| Garage | 100 |" in tables[0].text


def test_readable_flags_text_without_spaces():
    assert readable("The promoter shall refund the amount received with interest within forty-five days.")
    assert not readable("Thepromotershallrefundtheamountreceivedwithinterest withinfortyfivedays andmore words here x")


def test_short_and_uppercase_documents_are_indexable():
    for content in ("Fee is $50.", "TOTAL FEES ARE NONREFUNDABLE"):
        chunks = chunk_document(ParsedDoc("short.txt", [Page(1, [Line(content)])]))
        assert len(chunks) == 1 and content in chunks[0].text


def test_long_line_is_split_without_loss_or_duplicate_tail():
    words = [f"word{i}" for i in range(1000)]
    document = ParsedDoc("long.txt", [Page(1, [Line(" ".join(words))])])
    chunks = chunk_document(document, max_tokens=100, overlap_lines=0)
    assert len(chunks) > 1
    assert all(len(c.text.split()) <= 100 for c in chunks)
    assert [w for c in chunks for w in c.text.split("\n", 1)[1].split()] == words


def test_long_unbroken_text_is_not_truncated():
    content = "a" * 1000
    chunks = chunk_document(ParsedDoc("long.txt", [Page(1, [Line(content)])]), max_tokens=30, overlap_lines=0)
    assert "".join(c.text.split("\n", 1)[1] for c in chunks) == content
    assert all(len(c.text) <= 124 for c in chunks)
