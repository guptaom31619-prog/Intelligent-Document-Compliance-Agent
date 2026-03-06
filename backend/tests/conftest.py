import os
import sys
from pathlib import Path

import pytest

# Ensure backend root is on sys.path so `from agent.…` etc. resolve.
BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

FIXTURES_DIR = BACKEND_DIR / "tests" / "fixtures" / "ci"


@pytest.fixture(scope="session", autouse=True)
def generate_ci_fixtures():
    """Generate minimal test documents once per test session."""
    FIXTURES_DIR.mkdir(parents=True, exist_ok=True)

    _generate_pdf(FIXTURES_DIR / "sample.pdf")
    _generate_docx(FIXTURES_DIR / "sample.docx")
    _generate_image(FIXTURES_DIR / "sample.png")

    yield

    # Cleanup handled by CI; keeping fixtures aids local debugging.


def _generate_pdf(path: Path) -> None:
    from reportlab.lib.pagesizes import letter
    from reportlab.pdfgen import canvas

    text = _sample_text()
    c = canvas.Canvas(str(path), pagesize=letter)
    _, h = letter
    y = h - 50
    for line in text.splitlines():
        if y < 50:
            c.showPage()
            y = h - 50
        c.drawString(50, y, line.strip())
        y -= 16
    c.save()


def _generate_docx(path: Path) -> None:
    from docx import Document

    doc = Document()
    for para in _sample_text().split("\n\n"):
        doc.add_paragraph(para.strip())
    doc.save(str(path))


def _generate_image(path: Path) -> None:
    from PIL import Image, ImageDraw, ImageFont

    lines = _sample_text().splitlines()
    img = Image.new("RGB", (900, max(600, len(lines) * 22 + 60)), "white")
    draw = ImageDraw.Draw(img)
    font = ImageFont.load_default()
    y = 20
    for line in lines:
        draw.text((30, y), line.strip(), fill="black", font=font)
        y += 22
    img.save(str(path))


def _sample_text() -> str:
    return """CONFIDENTIAL SERVICES AGREEMENT

Contractor: Jane Smith
Email: jane.smith@corpmail.com
Phone: 555-987-6543
SSN: 987-65-4321
Credit Card: 4532-1234-5678-9012

1. GOVERNING LAW
Governed by the laws of California.

2. CONFIDENTIALITY
All data shall be treated as confidential.

3. TERMINATION
May be terminated by either party with 30 days notice.

4. DISPUTE RESOLUTION
Disputes resolved via mediation followed by arbitration.

5. LIMITATION OF LIABILITY
Total liability limited to fees paid in the preceding 12 months.
"""
