"""Phase 1 tests: PDF/DOCX resume parsing and error handling."""

from __future__ import annotations

import io
import sys
from pathlib import Path

import pytest
from docx import Document
from fastapi.testclient import TestClient
from reportlab.pdfgen import canvas

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.main import app  # noqa: E402
from app.services.parser import ResumeParseError, parse_resume_bytes  # noqa: E402


def _make_pdf_bytes(lines: list[str]) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    y = 750
    for line in lines:
        c.drawString(50, y, line)
        y -= 18
    c.save()
    return buf.getvalue()


def _make_docx_bytes(paragraphs: list[str], table_cells: list[list[str]] | None = None) -> bytes:
    doc = Document()
    for p in paragraphs:
        doc.add_paragraph(p)
    if table_cells:
        table = doc.add_table(rows=len(table_cells), cols=len(table_cells[0]))
        for r_idx, row in enumerate(table_cells):
            for c_idx, val in enumerate(row):
                table.cell(r_idx, c_idx).text = val
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def test_parse_valid_pdf():
    pdf_bytes = _make_pdf_bytes(
        [
            "Priya Verma",
            "Skills: HTML, CSS, JavaScript, Python",
            "Project: Built a college portal using HTML and CSS",
        ]
    )
    parsed = parse_resume_bytes("priya.pdf", pdf_bytes)
    assert parsed.file_type == "pdf"
    assert parsed.page_count == 1
    assert parsed.line_count >= 3
    assert any("HTML, CSS, JavaScript" in line for line in parsed.lines)


def test_parse_valid_docx_with_table():
    docx_bytes = _make_docx_bytes(
        paragraphs=["Rohan Patel", "B.Tech CSE 2026"],
        table_cells=[["Skills", "HTML, CSS, SQL, Python"], ["Project", "Quiz web application"]],
    )
    parsed = parse_resume_bytes("rohan.docx", docx_bytes)
    assert parsed.file_type == "docx"
    assert any("HTML, CSS, SQL, Python" in line for line in parsed.lines)
    assert any("Quiz web application" in line for line in parsed.lines)


def test_reject_unsupported_extension():
    with pytest.raises(ResumeParseError, match="Unsupported file type"):
        parse_resume_bytes("resume.txt", b"HTML CSS JavaScript developer")


def test_reject_empty_file():
    with pytest.raises(ResumeParseError, match="empty"):
        parse_resume_bytes("empty.pdf", b"")


def test_reject_corrupt_pdf():
    with pytest.raises(ResumeParseError, match="valid PDF"):
        parse_resume_bytes("fake.pdf", b"not actually a pdf file content")


def test_reject_corrupt_docx():
    with pytest.raises(ResumeParseError, match="valid DOCX"):
        parse_resume_bytes("fake.docx", b"not actually a zip docx")


def test_reject_zero_page_pdf():
    zero_page_pdf = _make_pdf_bytes([])
    with pytest.raises(ResumeParseError, match="no pages"):
        parse_resume_bytes("empty_pages.pdf", zero_page_pdf)


def test_reject_image_only_blank_pdf():
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    c.showPage()
    c.save()
    with pytest.raises(ResumeParseError, match="No readable text"):
        parse_resume_bytes("scanned.pdf", buf.getvalue())


def test_reject_oversized_file():
    with pytest.raises(ResumeParseError) as exc_info:
        parse_resume_bytes("big.pdf", b"%PDF-1.4" + b"0" * 100, max_bytes=50)
    assert exc_info.value.status_code == 413


def test_health_and_parse_endpoint():
    client = TestClient(app)
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    pdf_bytes = _make_pdf_bytes(
        [
            "Ananya Nair",
            "Education: B.Tech IT, 2027, CGPA 8.7",
            "Skills: HTML, CSS, JavaScript, React",
        ]
    )
    resp = client.post(
        "/api/resumes/parse",
        files={"file": ("ananya.pdf", pdf_bytes, "application/pdf")},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["file_type"] == "pdf"
    assert data["line_count"] == 3

    bad = client.post(
        "/api/resumes/parse",
        files={"file": ("notes.txt", b"hello world", "text/plain")},
    )
    assert bad.status_code == 400
    assert "Unsupported file type" in bad.json()["detail"]
