import io
from pathlib import Path

import fitz
from docx import Document


def extract_pages(filename: str, content: bytes):
    """Extract page/section text from PDF, DOCX or TXT bytes.

    PDF pages are kept separate for page-level citations. DOCX and TXT are
    represented as one logical page because they do not have stable page layout.
    """
    suffix = Path(filename).suffix.lower()
    if suffix == ".pdf":
        with fitz.open(stream=content, filetype="pdf") as doc:
            return [page.get_text("text") for page in doc]
    if suffix == ".docx":
        doc = Document(io.BytesIO(content))
        # Include table cells as many resumes, reports and notes store key data in tables.
        blocks = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                if cells:
                    blocks.append(" | ".join(cells))
        return ["\n".join(blocks)]
    if suffix == ".txt":
        return [content.decode("utf-8-sig", errors="replace")]
    raise ValueError("Unsupported file type. Use PDF, DOCX or TXT.")


def extract_text(filename: str, content: bytes):
    """Backward-compatible helper returning combined text and page texts."""
    pages = extract_pages(filename, content)
    return "\n".join(pages), pages
