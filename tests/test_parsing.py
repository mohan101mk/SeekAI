import zipfile

from pptx import Presentation

from seekai.parsing import parse_file


def test_word_reader_extracts_document_text(tmp_path):
    path = tmp_path / "policy.docx"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("word/document.xml", '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>Employees receive annual leave.</w:t></w:r></w:p></w:body></w:document>')
    assert "Employees receive annual leave." in parse_file(str(path)).text


def test_powerpoint_reader_extracts_slide_text(tmp_path):
    path = tmp_path / "policy.pptx"
    deck = Presentation()
    slide = deck.slides.add_slide(deck.slide_layouts[1])
    slide.shapes.title.text = "Leave Policy"
    slide.placeholders[1].text = "Employees receive annual leave."
    deck.save(path)
    assert "Employees receive annual leave." in parse_file(str(path)).text
