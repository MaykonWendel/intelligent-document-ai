from dataclasses import dataclass
from pathlib import Path

from docx import Document as DocxDocument
from pypdf import PdfReader


@dataclass
class ExtractedPage:
    page_number: int | None
    text: str


def extract_text_from_file(file_path: Path, file_type: str) -> tuple[list[ExtractedPage], int]:
    """Extrai o texto de PDF, DOCX ou TXT preservando referência de página."""
    normalized_type = file_type.lower().lstrip(".")

    if normalized_type == "pdf":
        return _extract_pdf(file_path)
    if normalized_type == "docx":
        return _extract_docx(file_path)
    if normalized_type == "txt":
        return _extract_txt(file_path)

    raise ValueError(f"Tipo de arquivo não suportado: {file_type}")


def _extract_pdf(file_path: Path) -> tuple[list[ExtractedPage], int]:
    reader = PdfReader(str(file_path))
    pages: list[ExtractedPage] = []

    for index, page in enumerate(reader.pages, start=1):
        content = (page.extract_text() or "").strip()
        if content:
            pages.append(ExtractedPage(page_number=index, text=content))

    return pages, len(reader.pages)


def _extract_docx(file_path: Path) -> tuple[list[ExtractedPage], int]:
    doc = DocxDocument(str(file_path))
    blocks: list[str] = []

    for paragraph in doc.paragraphs:
        text = paragraph.text.strip()
        if text:
            blocks.append(text)

    for table in doc.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if cells:
                blocks.append(" | ".join(cells))

    full_text = "\n\n".join(blocks).strip()
    if not full_text:
        return [], 0

    # DOCX não possui paginação fixa sem renderização visual
    return [ExtractedPage(page_number=1, text=full_text)], 1


def _extract_txt(file_path: Path) -> tuple[list[ExtractedPage], int]:
    raw_bytes = file_path.read_bytes()
    try:
        text = raw_bytes.decode("utf-8")
    except UnicodeDecodeError:
        text = raw_bytes.decode("latin-1")

    cleaned = text.strip()
    if not cleaned:
        return [], 0

    return [ExtractedPage(page_number=1, text=cleaned)], 1