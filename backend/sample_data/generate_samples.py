"""Generate realistic student sample resumes (PDF and DOCX) for testing and demos."""

from pathlib import Path

from docx import Document
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas

OUT_DIR = Path(__file__).resolve().parent

RESUME_LINES = [
    ("heading", "Aarav Sharma"),
    ("meta", "B.Tech Computer Science and Engineering (3rd Year) | Pune, India"),
    ("meta", "Email: aarav.sharma@example.edu | GitHub: github.com/aarav-sharma | LinkedIn: linkedin.com/in/aarav-sharma"),
    ("section", "EDUCATION"),
    ("text", "B.Tech in Computer Science and Engineering, Pune Institute of Technology, 2023 - 2027"),
    ("text", "CGPA: 8.4 / 10 | Relevant Coursework: Data Structures, Web Technologies, DBMS"),
    ("section", "TECHNICAL SKILLS"),
    ("text", "Languages & Web: HTML, CSS, JavaScript, Python, SQL"),
    ("text", "Tools: VS Code, Figma, Chrome DevTools"),
    ("section", "PROJECTS"),
    ("subhead", "1. Campus Event Portal (Mini Project)"),
    ("bullet", "- Built a responsive event listing and registration website using HTML, CSS, and JavaScript."),
    ("bullet", "- Designed mobile-friendly cards and a client-side category filter form."),
    ("bullet", "- Deployed the static site for our college tech fest."),
    ("subhead", "2. Personal Expense Tracker"),
    ("bullet", "- Created a web app to log daily expenses with localStorage persistence using JavaScript and CSS."),
    ("bullet", "- Added monthly summary totals and category filters used by 15 classmates."),
    ("section", "ACTIVITIES"),
    ("bullet", "- Volunteer web coordinator for CSI Student Chapter, 2024."),
    ("bullet", "- Attended a 2-day university workshop on responsive web design."),
]


def generate_pdf(path: Path) -> None:
    c = canvas.Canvas(str(path), pagesize=LETTER)
    width, height = LETTER
    x = 0.75 * inch
    y = height - 0.75 * inch

    for kind, text in RESUME_LINES:
        if kind == "heading":
            c.setFont("Helvetica-Bold", 18)
            c.drawString(x, y, text)
            y -= 20
        elif kind == "meta":
            c.setFont("Helvetica", 9.5)
            c.drawString(x, y, text)
            y -= 14
        elif kind == "section":
            y -= 8
            c.setFont("Helvetica-Bold", 11)
            c.drawString(x, y, text)
            y -= 4
            c.line(x, y, width - x, y)
            y -= 14
        elif kind == "subhead":
            c.setFont("Helvetica-Bold", 10)
            c.drawString(x, y, text)
            y -= 14
        elif kind == "bullet":
            c.setFont("Helvetica", 9.5)
            c.drawString(x + 10, y, text)
            y -= 14
        else:
            c.setFont("Helvetica", 9.5)
            c.drawString(x, y, text)
            y -= 14

    c.save()


def generate_docx(path: Path) -> None:
    doc = Document()
    for kind, text in RESUME_LINES:
        if kind == "heading":
            doc.add_heading(text, level=1)
        elif kind == "section":
            doc.add_heading(text, level=2)
        elif kind == "subhead":
            p = doc.add_paragraph()
            run = p.add_run(text)
            run.bold = True
        else:
            doc.add_paragraph(text)
    doc.save(str(path))


if __name__ == "__main__":
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    pdf_path = OUT_DIR / "sample_resume.pdf"
    docx_path = OUT_DIR / "sample_resume.docx"
    generate_pdf(pdf_path)
    generate_docx(docx_path)
    print(f"Generated: {pdf_path}")
    print(f"Generated: {docx_path}")
