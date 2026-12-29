"""Resume parsing service for PDF and DOCX files.

Extracts clean, ordered text lines suitable for exact evidence-line verification.
Rejects unsupported, oversized, corrupted, empty, and image-only documents cleanly.
"""

from __future__ import annotations

import io
import re
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import List

from docx import Document
from docx.opc.exceptions import PackageNotFoundError
from pypdf import PdfReader
from pypdf.errors import PdfReadError

ALLOWED_EXTENSIONS = {".pdf", ".docx"}
MIN_MEANINGFUL_CHARS = 30

# Map common typography/bullet characters to clean ASCII equivalents so
# line matching stays faithful while remaining readable.
_CHAR_REPLACEMENTS = str.maketrans(
    {
        "\u00a0": " ",
        "\u200b": "",
        "\ufeff": "",
        "\u2013": "-",
        "\u2014": "-",
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2022": "-",
        "\u25cf": "-",
        "\u25aa": "-",
        "\u00b7": "-",
        "\uf0b7": "-",
        "\uf0d8": "-",
    }
)


class ResumeParseError(Exception):
    """Raised when an uploaded resume cannot be safely parsed."""

    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


@dataclass
class ParsedResume:
    filename: str
    file_type: str  # "pdf" | "docx"
    raw_text: str
    lines: List[str]
    page_count: int
    warnings: List[str] = field(default_factory=list)

    @property
    def line_count(self) -> int:
        return len(self.lines)

    @property
    def char_count(self) -> int:
        return len(self.raw_text)


def _normalize_line(line: str) -> str:
    cleaned = line.translate(_CHAR_REPLACEMENTS)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def _split_and_clean_lines(raw_chunks: List[str]) -> List[str]:
    lines: List[str] = []
    for chunk in raw_chunks:
        if not chunk:
            continue
        for raw_line in chunk.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
            cleaned = _normalize_line(raw_line)
            if cleaned:
                lines.append(cleaned)
    return lines


def _extract_pdf(content: bytes) -> tuple[List[str], int, List[str]]:
    if not content.lstrip().startswith(b"%PDF"):
        raise ResumeParseError(
            "This file does not appear to be a valid PDF document."
        )
    warnings: List[str] = []
    try:
        reader = PdfReader(io.BytesIO(content))
    except (PdfReadError, ValueError, Exception) as exc:
        raise ResumeParseError(
            f"Could not open PDF file (it may be corrupted or unsupported): {exc}"
        ) from exc

    if reader.is_encrypted:
        try:
            decrypted = reader.decrypt("")
            if decrypted == 0:
                raise ResumeParseError(
                    "This PDF is password-protected. Please upload an unlocked PDF."
                )
        except ResumeParseError:
            raise
        except Exception as exc:
            raise ResumeParseError(
                "This PDF is encrypted and cannot be read. Please upload an unlocked PDF."
            ) from exc

    page_count = len(reader.pages)
    if page_count == 0:
        raise ResumeParseError("The uploaded PDF has no pages.")

    chunks: List[str] = []
    for idx, page in enumerate(reader.pages, start=1):
        try:
            text = page.extract_text() or ""
        except Exception:
            warnings.append(f"Could not extract text from page {idx}.")
            text = ""
        if text.strip():
            chunks.append(text)

    lines = _split_and_clean_lines(chunks)
    if not lines:
        raise ResumeParseError(
            "No readable text found in this PDF. It may be empty or a scanned image. "
            "Please upload a text-based PDF or DOCX file."
        )
    if page_count > 3:
        warnings.append(
            f"Resume has {page_count} pages. For student roles, 1-2 pages is recommended."
        )
    return lines, page_count, warnings


def _extract_docx(content: bytes) -> tuple[List[str], int, List[str]]:
    if not zipfile.is_zipfile(io.BytesIO(content)):
        raise ResumeParseError(
            "This file does not appear to be a valid DOCX document."
        )
    warnings: List[str] = []
    try:
        doc = Document(io.BytesIO(content))
    except (PackageNotFoundError, zipfile.BadZipFile, Exception) as exc:
        raise ResumeParseError(
            f"Could not read DOCX file (it may be corrupted or invalid): {exc}"
        ) from exc

    chunks: List[str] = []

    # Preserve paragraphs and table cells (common for multi-column student resumes).
    for para in doc.paragraphs:
        if para.text and para.text.strip():
            chunks.append(para.text)

    seen_table_lines: set[str] = set()
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                cell_text = cell.text.strip()
                if cell_text and cell_text not in seen_table_lines:
                    seen_table_lines.add(cell_text)
                    chunks.append(cell_text)

    lines = _split_and_clean_lines(chunks)
    if not lines:
        raise ResumeParseError(
            "No readable text found in this DOCX file. Please upload a non-empty resume."
        )
    return lines, 1, warnings


def parse_resume_bytes(
    filename: str,
    content: bytes,
    max_bytes: int = 5 * 1024 * 1024,
) -> ParsedResume:
    """Validate and parse uploaded PDF or DOCX bytes into clean lines."""
    if not filename or not filename.strip():
        raise ResumeParseError("Uploaded file is missing a filename.")

    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ResumeParseError(
            f"Unsupported file type '{ext or 'unknown'}'. Please upload a PDF or DOCX resume."
        )

    if not content:
        raise ResumeParseError("The uploaded file is empty.")

    if len(content) > max_bytes:
        max_mb = max_bytes / (1024 * 1024)
        raise ResumeParseError(
            f"File is too large ({len(content) / (1024 * 1024):.1f} MB). "
            f"Maximum allowed size is {max_mb:.0f} MB.",
            status_code=413,
        )

    if ext == ".pdf":
        lines, page_count, warnings = _extract_pdf(content)
        file_type = "pdf"
    else:
        lines, page_count, warnings = _extract_docx(content)
        file_type = "docx"

    raw_text = "\n".join(lines)
    if len(raw_text.strip()) < MIN_MEANINGFUL_CHARS:
        raise ResumeParseError(
            "The uploaded resume contains too little text to analyze. "
            "Please upload a complete resume."
        )

    return ParsedResume(
        filename=Path(filename).name,
        file_type=file_type,
        raw_text=raw_text,
        lines=lines,
        page_count=page_count,
        warnings=warnings,
    )
