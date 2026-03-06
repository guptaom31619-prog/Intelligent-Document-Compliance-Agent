import pytest

from document_processing.parser import DocumentParser, SUPPORTED_EXTENSIONS

FIXTURES_DIR = None


@pytest.fixture(autouse=True)
def _set_fixtures_dir(generate_ci_fixtures):
    global FIXTURES_DIR
    from pathlib import Path
    FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures" / "ci"


class TestDocumentParser:
    def setup_method(self):
        self.parser = DocumentParser()

    def test_parse_pdf_returns_text(self):
        text = self.parser.parse_pdf(str(FIXTURES_DIR / "sample.pdf"))
        assert isinstance(text, str)
        assert len(text) > 50

    def test_parse_pdf_contains_expected_content(self):
        text = self.parser.parse_pdf(str(FIXTURES_DIR / "sample.pdf"))
        assert "GOVERNING LAW" in text.upper()
        assert "CONFIDENTIALITY" in text.upper()

    def test_parse_docx_returns_text(self):
        text = self.parser.parse_docx(str(FIXTURES_DIR / "sample.docx"))
        assert isinstance(text, str)
        assert len(text) > 50

    def test_parse_docx_contains_expected_content(self):
        text = self.parser.parse_docx(str(FIXTURES_DIR / "sample.docx"))
        assert "GOVERNING LAW" in text.upper()
        assert "TERMINATION" in text.upper()

    def test_parse_image_returns_text(self):
        text = self.parser.parse_image(str(FIXTURES_DIR / "sample.png"))
        assert isinstance(text, str)
        assert len(text) > 20

    def test_parse_document_auto_detects_pdf(self):
        text = self.parser.parse_document(str(FIXTURES_DIR / "sample.pdf"))
        assert "CONFIDENTIALITY" in text.upper()

    def test_parse_document_auto_detects_docx(self):
        text = self.parser.parse_document(str(FIXTURES_DIR / "sample.docx"))
        assert "CONFIDENTIALITY" in text.upper()

    def test_parse_document_auto_detects_png(self):
        text = self.parser.parse_document(str(FIXTURES_DIR / "sample.png"))
        assert isinstance(text, str)

    def test_unsupported_extension_raises(self):
        with pytest.raises(ValueError, match="Unsupported file type"):
            self.parser.parse_document("document.txt")

    def test_supported_extensions_complete(self):
        assert ".pdf" in SUPPORTED_EXTENSIONS
        assert ".docx" in SUPPORTED_EXTENSIONS
        assert ".png" in SUPPORTED_EXTENSIONS
        assert ".jpg" in SUPPORTED_EXTENSIONS
        assert ".jpeg" in SUPPORTED_EXTENSIONS
