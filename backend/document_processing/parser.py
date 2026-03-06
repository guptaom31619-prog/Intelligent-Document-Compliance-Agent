from pathlib import Path


SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".png", ".jpg", ".jpeg"}


class DocumentParser:
    """
    Extracts and normalizes text from documents.

    Uses lightweight, focused libraries instead of Unstructured's ML pipeline
    to avoid the heavy torch/detectron2 dependency chain:
      - PDF  → pypdf  (native text extraction)
      - DOCX → python-docx  (paragraph/table extraction)
      - Image → pytesseract + Pillow  (OCR)

    All methods return a single cleaned string ready for LLM processing.
    """

    def parse_pdf(self, file_path: str) -> str:
        """
        Extracts text from all pages of a native PDF using pypdf.
        Suitable for digitally-created PDFs. For scanned PDFs that need OCR,
        convert to image first and use parse_image().
        """
        from pypdf import PdfReader

        reader = PdfReader(file_path)
        pages = [page.extract_text() or "" for page in reader.pages]
        return self._normalize(pages)

    def parse_docx(self, file_path: str) -> str:
        """
        Extracts text from all paragraphs and table cells in a DOCX file
        using python-docx. Preserves paragraph boundaries as double newlines.
        """
        from docx import Document

        doc = Document(file_path)

        paragraphs = [p.text for p in doc.paragraphs]

        for table in doc.tables:
            for row in table.rows:
                cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                if cells:
                    paragraphs.append(" | ".join(cells))

        return self._normalize(paragraphs)

    def parse_image(self, file_path: str) -> str:
        """
        Runs OCR on an image file (PNG, JPG, JPEG) via pytesseract.
        Requires the tesseract binary to be installed on the host
        (brew install tesseract / apt install tesseract-ocr).
        """
        try:
            import pytesseract
            from PIL import Image

            img = Image.open(file_path)
            text = pytesseract.image_to_string(img)
            return text.strip()
        except ImportError:
            raise RuntimeError(
                "Image parsing requires 'pytesseract' and 'Pillow'. "
                "Install with: pip install pytesseract Pillow"
            )
        except Exception as exc:
            raise RuntimeError(
                f"OCR failed for '{file_path}'. Ensure tesseract is installed "
                f"(brew install tesseract): {exc}"
            ) from exc

    def parse_document(self, file_path: str) -> str:
        """
        Detects the file type by extension and dispatches to the appropriate parser.
        Raises ValueError for unsupported formats.
        """
        ext = Path(file_path).suffix.lower()

        if ext not in SUPPORTED_EXTENSIONS:
            raise ValueError(
                f"Unsupported file type '{ext}'. "
                f"Supported types: {', '.join(sorted(SUPPORTED_EXTENSIONS))}"
            )

        dispatch = {
            ".pdf": self.parse_pdf,
            ".docx": self.parse_docx,
            ".png": self.parse_image,
            ".jpg": self.parse_image,
            ".jpeg": self.parse_image,
        }

        return dispatch[ext](file_path)

    @staticmethod
    def _normalize(chunks: list[str]) -> str:
        """
        Joins text chunks into a single whitespace-normalized string.
        Filters out empty chunks to keep LLM context clean.
        """
        return "\n\n".join(
            chunk.strip() for chunk in chunks if chunk.strip()
        )
